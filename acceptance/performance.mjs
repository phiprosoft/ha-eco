// Measure Recorder history queries on an isolated Home Assistant instance.
import { createHash, randomUUID } from "node:crypto";

const baseUrl = process.env.HA_TEST_URL;
const token = process.env.HA_TEST_TOKEN;
const commit = process.env.HA_TEST_COMMIT;
const packageSha256 = process.env.HA_TEST_PACKAGE_SHA256;
const isolated = process.env.HA_PERFORMANCE_ISOLATED === "1";

if (!baseUrl || !token || !commit || !packageSha256 || !isolated) {
  throw new Error(
    "Set HA_TEST_URL, HA_TEST_TOKEN, HA_TEST_COMMIT, HA_TEST_PACKAGE_SHA256, and HA_PERFORMANCE_ISOLATED=1",
  );
}
const url = new URL(baseUrl);
if (
  !["127.0.0.1", "localhost", "::1"].includes(url.hostname) ||
  !["http:", "https:"].includes(url.protocol)
) {
  throw new Error("Performance probe accepts only a loopback Home Assistant URL");
}
if (!/^[0-9a-f]{7,40}$/i.test(commit) || !/^[0-9a-f]{64}$/i.test(packageSha256)) {
  throw new Error("Commit or package SHA-256 has an invalid format");
}

const runId = randomUUID().replaceAll("-", "");
const statisticIds = [];
const socket = new WebSocket(`${url.protocol === "https:" ? "wss:" : "ws:"}//${url.host}/api/websocket`);
const pending = new Map();
let nextId = 1;

function send(message) {
  const id = nextId++;
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => {
      pending.delete(id);
      reject(new Error(`Home Assistant WebSocket command timed out: ${message.type}`));
    }, 120_000);
    pending.set(id, { resolve, reject, timer });
    socket.send(JSON.stringify({ ...message, id }));
  });
}

socket.addEventListener("message", (event) => {
  const message = JSON.parse(event.data);
  if (message.type !== "result") return;
  const request = pending.get(message.id);
  if (!request) return;
  clearTimeout(request.timer);
  pending.delete(message.id);
  if (message.success) request.resolve(message.result);
  else request.reject(new Error(`${message.error?.code}: ${message.error?.message}`));
});

function percentile(samples, fraction) {
  const sorted = [...samples].sort((a, b) => a - b);
  return sorted[Math.min(sorted.length - 1, Math.ceil(sorted.length * fraction) - 1)];
}

async function main() {
  const helloPromise = new Promise((resolve, reject) => {
    socket.addEventListener("message", (event) => resolve(JSON.parse(event.data)), { once: true });
    socket.addEventListener("error", reject, { once: true });
  });
  await new Promise((resolve, reject) => {
    socket.addEventListener("open", resolve, { once: true });
    socket.addEventListener("error", reject, { once: true });
  });
  const hello = await helloPromise;
  if (hello.type !== "auth_required") throw new Error("Unexpected Home Assistant WebSocket greeting");
  const authPromise = new Promise((resolve, reject) => {
    socket.addEventListener("message", (event) => resolve(JSON.parse(event.data)), { once: true });
    socket.addEventListener("error", reject, { once: true });
  });
  socket.send(JSON.stringify({ type: "auth", access_token: token }));
  const auth = await authPromise;
  if (auth.type !== "auth_ok") throw new Error(`Home Assistant authentication failed: ${auth.message ?? auth.type}`);

  const existing = await send({ type: "recorder/get_statistics_metadata" });
  const abandonedIds = existing
    .map((item) => item.statistic_id)
    .filter((id) => id.startsWith("haeco_performance:history_"));
  for (const id of abandonedIds) {
    await send({ type: "recorder/clear_statistics", statistic_ids: [id] });
  }
  const now = new Date();
  const end = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getDate()));
  const start = new Date(end.getTime() - 10 * 365.25 * 24 * 60 * 60 * 1000);
  const hourMs = 60 * 60 * 1000;
  const count = Math.floor((end.getTime() - start.getTime()) / hourMs);
  const fixture = [];
  for (let index = 0; index < count; index += 1) {
    fixture.push({ start: new Date(start.getTime() + index * hourMs).toISOString(), state: 0.1, sum: (index + 1) * 0.1 });
  }
  const fixtureDigest = createHash("sha256").update(JSON.stringify(fixture)).digest("hex");
  const cases = [];
  let importedMetadata = 0;
  try {
    // External-statistic imports replace an existing ID, so use one ID per time slice.
    const partitionSize = 4500;
    for (let offset = 0; offset < fixture.length; offset += partitionSize) {
      const statisticId = `haeco_performance:history_${runId}_${statisticIds.length}`;
      statisticIds.push(statisticId);
      const partition = fixture.slice(offset, offset + partitionSize).map((stat, index) => ({
        ...stat,
        sum: (index + 1) * 0.1,
      }));
      await send({
        type: "recorder/import_statistics",
        metadata: {
          has_sum: true,
          name: "HA Eco isolated performance fixture",
          source: "haeco_performance",
          statistic_id: statisticId,
          unit_class: "energy",
          unit_of_measurement: "kWh",
        },
        stats: partition,
      });
    }
    const importDeadline = Date.now() + 120_000;
    let visibleIds = [];
    while (Date.now() < importDeadline) {
      const metadata = await send({ type: "recorder/get_statistics_metadata", statistic_ids: statisticIds });
      visibleIds = metadata.map((item) => item.statistic_id);
      importedMetadata = visibleIds.length;
      if (statisticIds.every((id) => visibleIds.includes(id))) break;
      await new Promise((resolve) => setTimeout(resolve, 2000));
    }
    if (!statisticIds.every((id) => visibleIds.includes(id))) {
      throw new Error(`Recorder imported ${importedMetadata} of ${statisticIds.length} test series before timeout`);
    }
    for (const years of [28 / 365.25, 1, 5, 10]) {
      const startTime = new Date(end.getTime() - years * 365.25 * 24 * hourMs);
      const timings = [];
      let rowCount = 0;
      let total = 0;
      for (let repeat = 0; repeat < 3; repeat += 1) {
        const before = performance.now();
        const result = await send({
          type: "recorder/statistics_during_period",
          start_time: startTime.toISOString(),
          end_time: end.toISOString(),
          statistic_ids: statisticIds,
          period: "hour",
          types: ["state", "sum"],
        });
        timings.push(performance.now() - before);
        const series = Object.values(result);
        const rows = series.flat();
        rowCount = rows.length;
        total = rows.reduce((sum, row) => sum + Number(row.state ?? 0), 0);
      }
      const expectedRows = Math.round(years * 365.25 * 24);
      const expectedKwh = expectedRows * 0.1;
      cases.push({ years, rows: rowCount, expected_rows: expectedRows, total_kwh: total, expected_kwh: expectedKwh, passed: rowCount === expectedRows && Math.abs(total - expectedKwh) < 0.01, median_ms: percentile(timings, 0.5), p95_ms: percentile(timings, 0.95), samples_ms: timings });
    }
  } finally {
    if (statisticIds.length) {
      await new Promise((resolve) => setTimeout(resolve, 5000));
      for (const id of statisticIds) {
        await send({ type: "recorder/clear_statistics", statistic_ids: [id] });
      }
    }
    socket.close();
  }

  const output = {
    schema: "ha-eco-performance-v1",
    home_assistant_core: auth.ha_version,
    commit,
    package_sha256: packageSha256,
    fixture: { statistic_ids: statisticIds.length, rows: fixture.length, sha256: fixtureDigest, span_years: 10, resolution: "hourly", synthetic: true },
    previous_probe_cleanup: abandonedIds.length,
    imported_metadata_entries: importedMetadata,
    recorder_query: cases,
    cleanup: "unique synthetic statistic cleared",
    disclaimer: "Measures Recorder query latency only; it is not a full HA Eco forecast, frontend, or whole-system benchmark.",
  };
  process.stdout.write(`${JSON.stringify(output, null, 2)}\n`);
}

main().catch((error) => {
  socket.close();
  console.error(error.message);
  process.exitCode = 1;
});

// Measure HA Eco's live household analytics over increasing PV source counts.
import { createHash, randomUUID } from "node:crypto";

const baseUrl = process.env.HA_TEST_URL;
const token = process.env.HA_TEST_TOKEN;
const commit = process.env.HA_TEST_COMMIT;
const packageSha256 = process.env.HA_TEST_PACKAGE_SHA256;
const isolated = process.env.HA_PERFORMANCE_ISOLATED === "1";
const sourceCounts = (process.env.HA_PERFORMANCE_SOURCE_COUNTS ?? "2,10,50,100,250,500")
  .split(",")
  .map(Number);
if (!baseUrl || !token || !commit || !packageSha256 || !isolated) {
  throw new Error("Set HA_TEST_URL, HA_TEST_TOKEN, HA_TEST_COMMIT, HA_TEST_PACKAGE_SHA256, and HA_PERFORMANCE_ISOLATED=1");
}
const url = new URL(baseUrl);
if (!["127.0.0.1", "localhost", "::1"].includes(url.hostname) || !["http:", "https:"].includes(url.protocol)) {
  throw new Error("Performance probe accepts only a loopback Home Assistant URL");
}
if (!/^[0-9a-f]{7,40}$/i.test(commit) || !/^[0-9a-f]{64}$/i.test(packageSha256)) {
  throw new Error("Commit or package SHA-256 has an invalid format");
}
if (
  sourceCounts.length === 0 ||
  sourceCounts.some((count) => !Number.isInteger(count) || count < 1 || count > 500) ||
  sourceCounts.some((count, index) => index > 0 && count <= sourceCounts[index - 1])
) {
  throw new Error("HA_PERFORMANCE_SOURCE_COUNTS must be ascending integers from 1 to 500");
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

async function waitForCalculation(expectedSolarSources) {
  const deadline = Date.now() + 180_000;
  const expectedSolarAreas =
    expectedSolarSources === 0 ? 0 : expectedSolarSources === 1 ? 1 : expectedSolarSources + 1;
  while (Date.now() < deadline) {
    const figures = await send({ type: "electricity_lens/figures" });
    const solarAreas = (figures.analytics_areas ?? []).filter((area) => area.kind === "solar");
    if (!figures.calculating && solarAreas.length === expectedSolarAreas) return figures;
    await new Promise((resolve) => setTimeout(resolve, 2000));
  }
  throw new Error("HA Eco remained calculating for three minutes");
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

  const originalPrefs = await send({ type: "energy/get_prefs" });
  const originalSources = structuredClone(originalPrefs.energy_sources ?? []);
  const gridSources = originalSources.filter((source) => source.type !== "solar");
  if (!gridSources.some((source) => source.type === "grid")) throw new Error("Test instance has no original grid source");
  const rowCount = 35 * 24;
  const hourMs = 60 * 60 * 1000;
  const end = new Date(Date.now() - (Date.now() % hourMs));
  const start = new Date(end.getTime() - rowCount * hourMs);
  const sources = [];
  const results = [];
  let preferencesChanged = false;
  let restored = false;

  try {
    for (let index = 0; index < sourceCounts.at(-1); index += 1) {
      const statisticId = `sensor.haeco_perf_${runId.slice(0, 10)}_${index}`;
      statisticIds.push(statisticId);
      sources.push({ type: "solar", name: `HA Eco test PV ${index + 1}`, stat_energy_from: statisticId, config_entry_solar_forecast: null });
      const stats = [];
      for (let hour = 0; hour < rowCount; hour += 1) {
        stats.push({ start: new Date(start.getTime() + hour * hourMs).toISOString(), state: 0.1, sum: (hour + 1) * 0.1 });
      }
      await send({
        type: "recorder/import_statistics",
        metadata: { has_sum: true, name: `HA Eco isolated PV performance ${index + 1}`, source: "recorder", statistic_id: statisticId, unit_class: "energy", unit_of_measurement: "kWh" },
        stats,
      });
    }

    const importDeadline = Date.now() + 180_000;
    let visibleIds = [];
    while (Date.now() < importDeadline) {
      const metadata = await send({ type: "recorder/get_statistics_metadata", statistic_ids: statisticIds });
      visibleIds = metadata.map((item) => item.statistic_id);
      if (statisticIds.every((id) => visibleIds.includes(id))) break;
      await new Promise((resolve) => setTimeout(resolve, 2000));
    }
    if (!statisticIds.every((id) => visibleIds.includes(id))) throw new Error(`Recorder imported ${visibleIds.length} of ${statisticIds.length} PV test series before timeout`);

    for (const count of sourceCounts) {
      await send({ type: "energy/save_prefs", energy_sources: [...gridSources, ...sources.slice(0, count)] });
      preferencesChanged = true;
      const figures = await waitForCalculation(count);
      const analyticsAreas = figures.analytics_areas ?? [];
      const individual = analyticsAreas.find((area) => area.kind === "solar" && area.id !== "solar");
      if (!analyticsAreas.some((area) => area.id === "solar" && area.kind === "solar") || !individual) throw new Error(`Solar analytics areas missing at ${count} sources`);

      const measures = [];
      for (const selection of [{ area: "solar", expected: count * 16.8 }, { area: individual.id, expected: 16.8 }]) {
        const samples = [];
        let output;
        for (let repeat = 0; repeat < 3; repeat += 1) {
          const before = performance.now();
          output = await send({ type: "electricity_lens/analytics", area: selection.area, figure: "energy" });
          samples.push(performance.now() - before);
        }
        if (output.valid_hours !== 672 || Math.abs(output.next_week_total - selection.expected) > 0.01) {
          throw new Error(`Unexpected analytics result at ${count} sources: ${JSON.stringify({ area: selection.area, valid_hours: output.valid_hours, actual_kwh: output.next_week_total, expected_kwh: selection.expected })}`);
        }
        measures.push({ area: selection.area, expected_kwh: selection.expected, valid_hours: output.valid_hours, next_week_total_kwh: output.next_week_total, median_ms: percentile(samples, 0.5), p95_ms: percentile(samples, 0.95), samples_ms: samples });
      }
      results.push({ source_count: count, aggregate: measures[0], individual: measures[1] });
    }
  } finally {
    let cleanupError;
    try {
      if (preferencesChanged) {
        await send({ type: "energy/save_prefs", energy_sources: originalSources });
        const restoredPrefs = await send({ type: "energy/get_prefs" });
        restored = JSON.stringify(restoredPrefs.energy_sources) === JSON.stringify(originalSources);
        if (!restored) throw new Error("Original Home Assistant Energy preferences were not restored exactly");
        await waitForCalculation(originalSources.filter((source) => source.type === "solar").length);
      }
    } catch (error) {
      cleanupError = error;
    }
    try {
      if (statisticIds.length) {
        await new Promise((resolve) => setTimeout(resolve, 5000));
        for (let offset = 0; offset < statisticIds.length; offset += 25) {
          await send({ type: "recorder/clear_statistics", statistic_ids: statisticIds.slice(offset, offset + 25) });
        }
      }
    } catch (error) {
      cleanupError ??= error;
    }
    socket.close();
    if (cleanupError) throw cleanupError;
  }

  const fixture = { statistic_ids: statisticIds.length, rows_per_source: rowCount, rows_total: statisticIds.length * rowCount, interval: "hourly", energy_kwh_per_hour_per_source: 0.1, synthetic: true };
  const output = {
    schema: "ha-eco-analytics-performance-v1",
    home_assistant_core: auth.ha_version,
    commit,
    package_sha256: packageSha256,
    fixture: { ...fixture, sha256: createHash("sha256").update(JSON.stringify({ fixture, statisticIds })).digest("hex") },
    results,
    cleanup: { energy_preferences_restored_exactly: restored, unique_test_statistics_cleared: statisticIds.length },
    disclaimer: "Measures electricity_lens/analytics WebSocket round-trip latency on an isolated one-vCPU QEMU instance; results are hardware-specific and exclude browser rendering.",
  };
  process.stdout.write(`${JSON.stringify(output, null, 2)}\n`);
}

main().catch((error) => {
  socket.close();
  console.error(error.message);
  process.exitCode = 1;
});

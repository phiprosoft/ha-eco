import assert from "node:assert/strict";

const endpoint = new URL(process.env.HA_TEST_URL ?? "http://127.0.0.1:8123");
const token = process.env.HA_TEST_TOKEN;
const commit = process.env.HA_TEST_COMMIT;
const archiveSha256 = process.env.HA_TEST_PACKAGE_SHA256;
assert(token, "Set HA_TEST_TOKEN to a token from the isolated test instance");
assert(commit, "Set HA_TEST_COMMIT to the exact candidate commit");
assert.match(archiveSha256 ?? "", /^[a-f0-9]{64}$/, "Set HA_TEST_PACKAGE_SHA256 to the candidate archive SHA-256");
assert(["127.0.0.1", "localhost", "[::1]"].includes(endpoint.hostname),
  "Expose only the isolated test instance on loopback");
assert(["http:", "https:"].includes(endpoint.protocol));
const socketUrl = new URL("/api/websocket", endpoint);
socketUrl.protocol = endpoint.protocol === "https:" ? "wss:" : "ws:";

const inputs = {
  slot_minutes: 15,
  duration_slots: 2,
  energy: 1,
  prices: [0.4, null, -0.2, 0.1, 0.3],
  surplus: [0, 0, 0, 0.5, 0],
  feed_in: 0.05,
};
const expected = {
  slot_minutes: 15,
  valid_windows: 2,
  reference: null,
  saving: null,
  best: { start_slot: 2, end_slot: 4, cost: -0.075, grid_kwh: 0.5, solar_kwh: 0.5 },
};
const evidence = {
  candidate: { commit, archive_sha256: archiveSha256 },
  case: "quarter-hour planning",
  inputs,
  expected,
};
const socket = new WebSocket(socketUrl);
try {
  await new Promise((resolve, reject) => {
    const timeout = setTimeout(() => reject(new Error("No result after 20 seconds")), 20_000);
    const finish = (error) => {
      clearTimeout(timeout);
      if (error) reject(error);
      else resolve();
    };
    socket.addEventListener("error", () => finish(new Error("WebSocket connection failed")));
    socket.addEventListener("close", () => finish(new Error("WebSocket closed before result")));
    socket.addEventListener("message", ({ data }) => {
      try {
        const message = JSON.parse(data);
        switch (message.type) {
          case "auth_required":
            socket.send(JSON.stringify({ type: "auth", access_token: token }));
            break;
          case "auth_ok":
            evidence.home_assistant = message.ha_version;
            socket.send(JSON.stringify({
              id: 1,
              type: "electricity_lens/decision",
              mode: "schedule_intervals",
              payload: JSON.stringify(inputs),
            }));
            break;
          case "auth_invalid":
            finish(new Error("Test instance rejected the token"));
            break;
          case "result":
            if (message.id !== 1) break;
            evidence.observed = message.result ?? message.error;
            assert.equal(message.success, true, "Planning command failed");
            const { best, ...summary } = message.result.result;
            const { best: expectedBest, ...expectedSummary } = expected;
            for (const [key, value] of Object.entries(expectedSummary)) {
              assert.equal(summary[key], value, key);
            }
            const { cost, ...window } = best;
            const { cost: expectedCost, ...expectedWindow } = expectedBest;
            assert.deepEqual(window, expectedWindow);
            assert(Math.abs(cost - expectedCost) < 1e-9, "Unexpected cost");
            finish();
            break;
        }
      } catch (error) {
        finish(error);
      }
    });
  });
  evidence.result = "pass";
} catch (error) {
  evidence.result = "fail";
  evidence.discrepancy = error.message;
  process.exitCode = 1;
} finally {
  socket.close();
  process.stdout.write(JSON.stringify(evidence, null, 2) + "\n");
}

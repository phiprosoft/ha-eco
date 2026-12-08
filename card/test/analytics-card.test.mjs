import test from "node:test";
import assert from "node:assert/strict";
import { alignTemperature, chartGeometry, csvRows, metricUnit, parseSeries, utcDay } from "../src/ha-eco-analytics.mjs";

test("metric units match the backend", () => {
  assert.equal(metricUnit("energy", "EUR"), "kWh");
  assert.equal(metricUnit("cost", "EUR"), "EUR");
  assert.equal(metricUnit("cost_per_100km", "EUR"), "EUR/100 km");
  assert.equal(metricUnit("cost_per_kwh", "EUR"), "EUR/kWh");
  assert.equal(metricUnit("solar_share", "EUR"), "%");
  assert.equal(metricUnit("cop", "EUR"), "");
});

test("UTC dates and CSV preserve missing values and zero", () => {
  assert.equal(utcDay("2026-03-28T00:00:00+00:00", 2), "2026-03-30");
  const csv = csvRows({
    history_start: "2026-03-28T00:00:00+00:00",
    daily_history: [0, null], forecast_start: "2026-03-30T00:00:00+00:00",
    next_week: [2, null], historical_low: [1, null], historical_high: [3, null],
  });
  assert.equal(csv, "date_utc,observed,forecast,observed_low,observed_high\n2026-03-28,0,,,\n2026-03-29,,,,\n2026-03-30,,2,1,3\n2026-03-31,,,,\n");
});

test("hourly list input preserves unknown slots and rejects invalid numbers", () => {
  assert.deepEqual(parseSeries("0.3,,0,\n-0.1,null"), [0.3, null, 0, null, -0.1, null]);
  assert.deepEqual(parseSeries(""), []);
  assert.throws(() => parseSeries("0.3,bad"));
});

test("temperature alignment preserves gaps, duplicates and units", () => {
  const start = "2026-10-25T00:00:00Z";
  assert.deepEqual(alignTemperature([
    {datetime: "2026-10-25T02:00:00+02:00", temperature: 32},
    {datetime: "2026-10-25T02:00:00+01:00", temperature: 50},
    {datetime: "2026-10-25T01:00:00Z", temperature: 68},
    {datetime: "2026-10-25T03:00:00Z", temperature: null},
  ], start, 4, "datetime", "temperature", "°F"), [0, null, null, null]);
  assert.throws(() => alignTemperature([], start, 1, "start", "mean", "K"));
});

test("chart geometry keeps missing days distinct from zero and supports negative values", () => {
  const result = chartGeometry([2, null, 0, -2], [4, undefined]);
  assert.equal(result.low, -2);
  assert.equal(result.high, 4);
  assert.equal(result.bars[1].value, null);
  assert.equal(result.bars[2].value, 0);
  assert.equal(result.bars[2].height, 0);
  assert.equal(result.bars[3].y, result.zero);
  assert.ok(result.bars[0].y < result.zero);
  assert.equal(result.bars[4].forecast, true);
  assert.equal(result.bars[5].value, null);
  assert.ok(Number.isFinite(chartGeometry([null, NaN]).zero));
  assert.equal(chartGeometry([], []).bars.length, 0);
});

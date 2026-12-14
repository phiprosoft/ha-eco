import test from "node:test";
import assert from "node:assert/strict";
import { alignTemperature, chartGeometry, csvRows, jsonExport, metricUnit, parseSeries, qualityGuidance, referenceSourcePrefix, serializeSeries, utcDay } from "../src/ha-eco-analytics.mjs";

test("data quality guidance distinguishes missing hours, zero divisors and forecast gaps", () => {
  const text = {
    gaps: "generic", gapsHours: "{missing} of {expected} missing", gapsNoHours: "no hours",
    gapsRatio: "zero or missing divisor", gapsForecast: "two days per weekday",
  };
  assert.deepEqual(qualityGuidance({valid_hours:648,expected_hours:672,next_week_total:14}, text), ["24 of 672 missing"]);
  assert.deepEqual(qualityGuidance({valid_hours:0,expected_hours:672,model:"weekday_ratio",next_week_total:null}, text), ["zero or missing divisor", "two days per weekday"]);
  assert.deepEqual(qualityGuidance({valid_hours:672,expected_hours:672,next_week_total:14}, text), []);
});

test("reference sources retain their provenance in English and German", () => {
  assert.equal(referenceSourcePrefix("manufacturer_declaration", "en"), "EPREL");
  assert.equal(referenceSourcePrefix("independent_measurement", "en"), "Independent measurement");
  assert.equal(referenceSourcePrefix("independent_measurement", "de"), "Unabhängige Messung");
});

test("battery analysis requests the selected battery statistics", async () => {
  const definitions = new Map();
  const registry = { get: (name) => definitions.get(name), define: (name, value) => definitions.set(name, value) };
  globalThis.HTMLElement = class { attachShadow() { this.shadowRoot = {}; } };
  globalThis.customElements = registry;
  globalThis.window = { customElements: registry, setInterval: () => 1 };
  globalThis.document = { documentElement: { lang: "en" } };
  try {
    await import("../src/ha-eco-analytics.mjs?battery-selection-test");
    const AnalyticsCard = definitions.get("ha-eco-analytics-card");
    AnalyticsCard.prototype._render = () => {};
    const card = new AnalyticsCard();
    card._area = "battery_123";
    card._areas = [{ id: "battery_123", name: "Garage battery", kind: "battery" }];
    const requestedFigures = [];
    card._hass = { callWS: async (request) => {
      if (request.type.endsWith("/analytics")) {
        assert.equal(request.area, "battery_123");
        requestedFigures.push(request.figure);
        return { daily_history: [1], history_start: "2026-01-01", forecast_start: "2026-01-02" };
      }
      return { result: { charge: 1 }, currency: "EUR" };
    } };
    await card._analyzeBattery();
    assert.deepEqual(requestedFigures.sort(), ["charge", "discharge"]);
    assert.equal(card._batteryError, false);
    assert.equal(card._battery.charge, 1);
  } finally {
    delete globalThis.HTMLElement; delete globalThis.customElements; delete globalThis.window; delete globalThis.document;
  }
});

test("PV analytics requests the selected production source", async () => {
  const definitions = new Map();
  const registry = { get: (name) => definitions.get(name), define: (name, value) => definitions.set(name, value) };
  globalThis.HTMLElement = class { attachShadow() { this.shadowRoot = {}; } };
  globalThis.customElements = registry;
  globalThis.window = { customElements: registry, setInterval: () => 1 };
  globalThis.document = { documentElement: { lang: "en" } };
  try {
    await import("../src/ha-eco-analytics.mjs?solar-selection-test");
    const AnalyticsCard = definitions.get("ha-eco-analytics-card");
    AnalyticsCard.prototype._render = () => {};
    const card = new AnalyticsCard();
    card.setConfig({ area: "solar_ab12", figure: "energy" });
    card._longTerm = true;
    card._areas = [{ id: "solar_ab12", name: "Garage roof", kind: "solar", figures: ["energy"] }];
    let request;
    card._hass = { callWS: async (value) => {
      request = value;
      return { daily_history: [1], history_start: "2026-01-01", forecast_start: "2026-01-02" };
    } };
    await card._load();
    assert.equal(request.area, "solar_ab12");
    assert.equal(request.figure, "energy");
    assert.equal(request.long_term, true);
    assert.equal(card._status, "");
  } finally {
    delete globalThis.HTMLElement; delete globalThis.customElements; delete globalThis.window; delete globalThis.document;
  }
});

test("forecast series retain missing values, including a single missing hour", () => {
  for (const values of [[null], [0, null, -0.1]]) {
    assert.deepEqual(parseSeries(serializeSeries(values)), values);
  }
});

test("weather analysis requests long Recorder history and submits aligned inputs", async () => {
  const definitions = new Map();
  const registry = { get: (name) => definitions.get(name), define: (name, value) => definitions.set(name, value) };
  globalThis.HTMLElement = class { attachShadow() { this.shadowRoot = {}; } };
  globalThis.customElements = registry;
  globalThis.window = { customElements: registry, setInterval: () => 1 };
  globalThis.document = { documentElement: { lang: "en" } };
  try {
    await import("../src/ha-eco-analytics.mjs?long-weather-history-test");
    const AnalyticsCard = definitions.get("ha-eco-analytics-card");
    const card = new AnalyticsCard();
    card._render = () => {};
    card._area = "household";
    card._figure = "energy";
    card._result = {};
    card._weatherSensor = "sensor.outdoor";
    card._weatherEntity = "weather.house";
    let statisticsRequest;
    let decisionPayload;
    card._hass = {
      language: "en",
      states: {
        "sensor.outdoor": { attributes: { device_class: "temperature" } },
        "weather.house": { attributes: { temperature_unit: "°C" } },
      },
      callWS: async (request) => {
        if (request.type === "electricity_lens/weather_history") return {
          history_start: "2025-12-01T00:00:00+00:00",
          forecast_start: "2026-12-15T00:00:00+00:00",
          expected_days: 379,
          complete_days: 365,
          daily_demand: Array(379).fill(1),
        };
        if (request.type === "recorder/statistics_during_period") {
          statisticsRequest = request;
          return { "sensor.outdoor": [] };
        }
        if (request.type === "call_service") return {
          response: { "weather.house": { forecast: [{ datetime: "2026-12-15T00:00:00Z", temperature: 6 }] } },
        };
        decisionPayload = JSON.parse(request.payload);
        return { result: { daily: [], extrapolated_days: [] } };
      },
    };

    await card._analyzeWeather();

    assert.equal(statisticsRequest.statistic_ids[0], "sensor.outdoor");
    assert.equal(decisionPayload.demand.length, 379);
    assert.equal(decisionPayload.past_c.length, 379 * 24);
    assert.equal(decisionPayload.future_c.length, 168);
    assert.equal(card._weather.history_coverage_percent, 365 / 379 * 100);
  } finally {
    delete globalThis.HTMLElement;
    delete globalThis.customElements;
    delete globalThis.window;
    delete globalThis.document;
  }
});

test("planning sends an unknown single-hour surplus to the backend", async () => {
  const definitions = new Map();
  const registry = { get: (name) => definitions.get(name), define: (name, value) => definitions.set(name, value) };
  globalThis.HTMLElement = class { attachShadow() { this.shadowRoot = {}; } };
  globalThis.customElements = registry;
  globalThis.window = { customElements: registry, setInterval: () => 1 };
  globalThis.document = { documentElement: { lang: "en" } };
  try {
    await import("../src/ha-eco-analytics.mjs?planning-test");
    const PlanningCard = definitions.get("ha-eco-planning-card");
    PlanningCard.prototype._render = () => {};
    const card = new PlanningCard();
    card.setConfig({ price_entity: "sensor.price", surplus_entity: "sensor.pv", forecast_hours: 1 });
    let submitted, submittedMode, forecastPayload, nordpoolPayload;
    card.hass = {
      language: "en",
      states: { "sensor.price": { attributes: { forecast: {} } }, "sensor.pv": { attributes: { forecast: {} } } },
      callWS: async (request) => {
        if (request.mode === "forecast_inputs") return { result: { start: "2026-12-09T12:00:00+00:00", prices: [0.2], surplus: [null], price_hours: 1, surplus_hours: 0 } };
        if (request.mode === "nordpool_inputs") { nordpoolPayload = JSON.parse(request.payload); return { result: { prices: [0.25, null] } }; }
        if (request.mode === "forecast_interval_inputs") { forecastPayload = JSON.parse(request.payload); return { result: { start: "2026-12-09T12:15:00+00:00", prices: [0.1, null], surplus: [null, 0.3], price_slots: 1, surplus_slots: 1 } }; }
        submittedMode = request.mode;
        submitted = JSON.parse(request.payload);
        return {};
      },
    };
    await card._loadForecast();
    await card._calculate();
    assert.equal(submitted.grid_only, false);
    assert.deepEqual(submitted.surplus, [null]);
    card.setConfig({ prices: [0.2], surplus: [null] });
    await card._calculate();
    assert.equal(submitted.grid_only, false);
    assert.deepEqual(submitted.surplus, [null]);
    card.setConfig({ prices: [0.2], surplus: "", grid_only: true });
    await card._calculate();
    assert.equal(submitted.grid_only, true);
    assert.equal(submitted.surplus, undefined);
    card.setConfig({ mode: "schedule_intervals", interval_prices: [0.4, null, -0.1], interval_surplus: [0, null, 0.5], interval_duration: 2, interval_earliest: 1, interval_latest: 3 });
    await card._calculate();
    assert.deepEqual(submitted.prices, [0.4, null, -0.1]);
    assert.deepEqual(submitted.surplus, [0, null, 0.5]);
    assert.equal(submitted.slot_minutes, 15);
    assert.equal(submittedMode, "schedule_intervals");
    assert.equal(submitted.duration_slots, 2);
    assert.equal(submitted.earliest_slot, 1);
    assert.equal(submitted.latest_slot, 3);
    assert.equal(submitted.grid_only, undefined);
    card.setConfig({ mode: "schedule_intervals", interval_profile: [0, 1] });
    await card._calculate();
    assert.deepEqual(submitted.load_profile, [0, 1]);
    assert.equal(submitted.energy, undefined);
    card.setConfig({ mode: "schedule_intervals", interval_prices: [0.2], interval_surplus: "", interval_profile: "", grid_only: true, interval_duration: 1 });
    await card._calculate();
    assert.equal(submitted.grid_only, true);
    assert.equal(submitted.surplus, undefined);
    card._hass.states["sensor.price"].attributes.forecast = [{ start: "2026-12-09T12:15:00Z", value: 0.1 }];
    card._hass.states["sensor.pv"].attributes.forecast = [{ start: "2026-12-09T12:30:00Z", value: 0.3 }];
    await card._loadForecast();
    assert.equal(forecastPayload.price_timestamp_field, "start");
    assert.ok(Array.isArray(forecastPayload.prices));
    await card._calculate();
    assert.deepEqual(submitted.prices, [0.1, null]);
    assert.deepEqual(submitted.surplus, [null, 0.3]);
    assert.equal(submitted.grid_only, undefined);
    assert.equal(submitted.earliest_slot, undefined);
    assert.equal(submitted.latest_slot, undefined);
    card.setConfig({ mode: "portfolio", interval_prices: [0.3, 0.1], interval_surplus: [0, 0],
      portfolio_power_limit: 4,
      portfolio_devices: [{ id: "washer", profile: [1], earliest_slot: 0, latest_slot: 2, reference_start_slot: 0 }],
      portfolio_storage: { capacity_kwh: 2, initial_soc_kwh: 1, reserve_kwh: 0, charge_power_kw: 2,
        discharge_power_kw: 2, round_trip_efficiency: 0.9 } });
    await card._calculate();
    assert.equal(submittedMode, "simulate_portfolio");
    assert.equal(submitted.slot_minutes, 15);
    assert.equal(submitted.max_device_power_kw, 4);
    assert.deepEqual(submitted.prices, [0.3, 0.1]);
    assert.deepEqual(submitted.surplus, [0, 0]);
    assert.deepEqual(submitted.devices, [{ id: "washer", profile: [1], earliest_slot: 0, latest_slot: 2, reference_start_slot: 0 }]);
    assert.deepEqual(submitted.storage, { capacity_kwh: 2, initial_soc_kwh: 1, reserve_kwh: 0,
      charge_power_kw: 2, discharge_power_kw: 2, round_trip_efficiency: 0.9 });
    card._hass.states["sensor.solar"] = { attributes: { forecast: { "2026-12-09T12:15:00Z": 500 } } };
    card._hass.states["sensor.demand"] = { attributes: { forecast: { "2026-12-09T12:15:00Z": 0.2 } } };
    card.setConfig({ mode: "portfolio", surplus_entity: "", generation_entity: "sensor.solar",
      generation_unit: "Wh", demand_entity: "sensor.demand", demand_unit: "kWh" });
    await card._loadForecast();
    assert.deepEqual(forecastPayload.generation, { "2026-12-09T12:15:00Z": 500 });
    assert.deepEqual(forecastPayload.base_demand, { "2026-12-09T12:15:00Z": 0.2 });
    assert.equal(forecastPayload.generation_unit, "Wh");
    assert.equal(forecastPayload.base_demand_unit, "kWh");
    card._hass.states["sensor.price"].attributes.forecast = { SE3: [] };
    card.setConfig({ mode: "portfolio", price_entity: "sensor.price", nordpool_area: "SE3", nordpool_multiplier: 1.2, nordpool_fee: 0.02,
      generation_entity: "", demand_entity: "", surplus_entity: "", interval_slots: 2 });
    await card._loadForecast();
    assert.deepEqual(Object.values(forecastPayload.prices), [0.25, null]);
    assert.equal(forecastPayload.price_unit, "currency");
    assert.equal(nordpoolPayload.price_multiplier, 1.2);
    assert.equal(nordpoolPayload.per_kwh_fee, 0.02);
    card.setConfig({ mode: "economics", investment: 1000, annual_saving: 150,
      pessimistic_annual_saving: 120, optimistic_annual_saving: 225, years: 10,
      loan_amount: 400, loan_interest_pct: 5, loan_years: 4 });
    await card._calculate();
    assert.equal(submittedMode, "economics");
    assert.equal(submitted.pessimistic_annual_saving, 120);
    assert.equal(submitted.optimistic_annual_saving, 225);
    assert.equal(submitted.loan_amount, 400);
    assert.equal(submitted.loan_interest_pct, 5);
    assert.equal(submitted.loan_years, 4);
  } finally {
    delete globalThis.HTMLElement;
    delete globalThis.customElements;
    delete globalThis.window;
    delete globalThis.document;
  }
});

test("Nord Pool setup loads action prices through a response service call", async () => {
  const definitions = new Map();
  const registry = { get: (name) => definitions.get(name), define: (name, value) => definitions.set(name, value) };
  globalThis.HTMLElement = class { attachShadow() { return {}; } };
  globalThis.customElements = registry;
  globalThis.window = { customElements: registry, setInterval: () => 1 };
  globalThis.document = { documentElement: { lang: "en" } };
  try {
    await import("../src/ha-eco-analytics.mjs?nordpool-action-test");
    const PlanningCard = definitions.get("ha-eco-planning-card");
    PlanningCard.prototype._render = () => {};
    const card = new PlanningCard();
    let serviceCall, serviceCalls = 0, normalizedPayload, forecastPayload;
    card._hass = {
      language: "en", config: { time_zone: "Europe/Berlin", currency: "EUR" }, states: {},
      callWS: async (request) => {
        if (request.type === "config_entries/get") return [
          { entry_id: "nordpool-entry", domain: "nordpool", title: "Home market", state: "loaded" },
          { entry_id: "unloaded-entry", domain: "nordpool", title: "Unavailable", state: "not_loaded" },
        ];
        if (request.type === "call_service") {
          serviceCalls += 1;
          serviceCall = request;
          const date = request.service_data.date;
          return { response: { SE3: [{ start: `${date}T00:00:00Z`, end: `${date}T01:00:00Z`, price: 250 }] } };
        }
        if (request.mode === "nordpool_inputs") {
          normalizedPayload = JSON.parse(request.payload);
          return { result: { prices: [0.32, 0.32] } };
        }
        if (request.mode === "forecast_interval_inputs") {
          forecastPayload = JSON.parse(request.payload);
          return { result: { start: forecastPayload.start, prices: [0.32, 0.32], surplus: null, price_slots: 2, surplus_slots: null } };
        }
        throw new Error("Unexpected request");
      },
    };
    await card._loadNordPoolEntries();
    assert.deepEqual(card._nordPoolEntries, [{ id: "nordpool-entry", title: "Home market" }]);
    card.setConfig({ mode: "portfolio", nordpool_config_entry: "nordpool-entry", nordpool_area: "SE3",
      nordpool_multiplier: 1.2, nordpool_fee: 0.02, interval_slots: 2 });
    await card._loadForecast();
    assert.equal(card._error, false);
    assert.equal(serviceCall.domain, "nordpool");
    assert.equal(serviceCall.service, "get_prices_for_date");
    assert.equal(serviceCall.return_response, true);
    assert.equal(serviceCall.service_data.config_entry, "nordpool-entry");
    assert.equal(serviceCall.service_data.areas[0], "SE3");
    assert.equal(serviceCall.service_data.currency, "EUR");
    assert.match(serviceCall.service_data.date, /^\d{4}-\d{2}-\d{2}$/);
    assert.deepEqual(normalizedPayload.response.SE3[0], {
      start: `${serviceCall.service_data.date}T00:00:00Z`,
      end: `${serviceCall.service_data.date}T01:00:00Z`, price: 250,
    });
    assert.deepEqual(Object.values(forecastPayload.prices), [0.32, 0.32]);
    card.setConfig({ mode: "portfolio", nordpool_config_entry: "nordpool-entry", nordpool_area: "SE3",
      nordpool_multiplier: 11, nordpool_fee: 0.02, interval_slots: 2 });
    await card._loadForecast();
    assert.equal(card._error, true);
    assert.equal(serviceCalls, 1);
  } finally {
    delete globalThis.HTMLElement;
    delete globalThis.customElements;
    delete globalThis.window;
    delete globalThis.document;
  }
});

test("editing a planning input removes stale results and no-window messages", async () => {
  class Element {
    constructor(tag) { this.tag = tag; this.childNodes = []; this.style = {}; this.listeners = {}; this.attributes = {}; }
    append(...nodes) { for (const node of nodes) { node.parent = this; this.childNodes.push(node); } }
    replaceChildren(...nodes) { this.childNodes = []; this.append(...nodes); }
    insertBefore(node) { this.append(node); }
    setAttribute(name, value) { this.attributes[name] = value; }
    addEventListener(type, handler) { this.listeners[type] = handler; }
    remove() { if (this.parent) this.parent.childNodes = this.parent.childNodes.filter((node) => node !== this); }
  }
  const definitions = new Map();
  const registry = { get: (name) => definitions.get(name), define: (name, value) => definitions.set(name, value) };
  globalThis.HTMLElement = class { attachShadow() { this.shadowRoot = new Element("shadow"); } };
  globalThis.customElements = registry;
  globalThis.window = { customElements: registry, setInterval: () => 1 };
  globalThis.document = {
    documentElement: { lang: "en" }, createElement: (tag) => new Element(tag),
    createElementNS: (_namespace, tag) => new Element(tag),
    createTextNode: (text) => Object.assign(new Element("text"), { textContent: text }),
  };
  const descendants = (node) => [node, ...node.childNodes.flatMap(descendants)];
  try {
    await import("../src/ha-eco-analytics.mjs?invalidation-test");
    const PlanningCard = definitions.get("ha-eco-planning-card");
    const card = new PlanningCard();
    card.setConfig({ mode: "schedule_intervals" });
    card.hass = { language: "en", states: {
      "sensor.forecast": { attributes: { forecast: { "2026-01-01T00:00:00Z": 0.2 } } },
      "sensor.simple": { attributes: { unit_of_measurement: "kWh" } },
      "switch.forecast": { attributes: { forecast: [1, 2] } },
    } };
    card._render();
    const planningRegion = descendants(card.shadowRoot).find((node) => node.tag === "section" && node.attributes.role === "region");
    assert.equal(planningRegion?.attributes["aria-label"], "Energy planning");
    const priceLabel = descendants(card.shadowRoot).find((node) => node.tag === "label" && node.textContent === "Price sensor");
    const suggested = priceLabel.childNodes.find((node) => node.tag === "datalist");
    assert.deepEqual(suggested.childNodes.map((option) => option.value), ["sensor.forecast"]);
    assert.equal(priceLabel.childNodes[0].attributes.list, suggested.id);
    const showResult = () => {
      card._result = { currency: "EUR", result: { best: null, valid_windows: 0 } };
      card._render();
      assert.ok(descendants(card.shadowRoot).some((node) => node.textContent === "No complete operating window"));
    };
    showResult();
    const input = descendants(card.shadowRoot).find((node) => node.tag === "textarea");
    input.value = "0.25";
    input.listeners.input();
    assert.equal(card._result, undefined);
    assert.ok(!descendants(card.shadowRoot).some((node) => node.textContent === "No complete operating window"));
    showResult();
    const checkbox = descendants(card.shadowRoot).find((node) => node.type === "checkbox");
    checkbox.checked = true;
    checkbox.listeners.change();
    assert.equal(card._result, undefined);
    assert.ok(!descendants(card.shadowRoot).some((node) => node.textContent === "No complete operating window"));

    card.setConfig({ mode: "economics" });
    card._hass.callWS = async () => ({ economic_profiles: [
      { id: "pv", name: "Roof", investment: 4000, annual_saving: 480, source: "full_history", status: "ready" },
      { id: "heat", name: "Heating", investment: null, annual_saving: 300, source: "annualized", basis_days: 120, status: "investment_missing" },
    ] });
    await card._loadEconomicProfiles();
    assert.equal(card._economicSelected, "pv");
    assert.equal(card._values.investment, "4000");
    assert.equal(card._values.annual_saving, "480");
    assert.ok(descendants(card.shadowRoot).some((node) => node.textContent?.includes("Annual rate since counting began")));
    const areaSelect = descendants(card.shadowRoot).find((node) => node.tag === "select" && node.parent?.textContent === "HA Eco area");
    areaSelect.value = "heat";
    areaSelect.listeners.change();
    assert.equal(card._values.investment, "");
    assert.equal(card._values.annual_saving, "300");
    assert.ok(descendants(card.shadowRoot).some((node) => node.textContent?.includes("enter the investment")));
    const investmentLabel = descendants(card.shadowRoot).find((node) => node.tag === "label" && node.textContent === "Investment");
    investmentLabel.childNodes.find((node) => node.tag === "input").value = "5000";
    investmentLabel.childNodes.find((node) => node.tag === "input").listeners.input();
    assert.equal(card._values.investment, "5000");
    assert.equal(card._economicAppliedSource, "");
    card._result = {
      currency: "EUR",
      result: {
        nominal_balance: [-1000, 100], discounted_balance: [-1000, 80],
        payback_year: 8, discounted_payback_year: 9, irr_percent: 8,
        net_present_value: 80, assumed_lifecycle_cost: 1250,
        financing: { annual_payment: 100, total_interest: 40,
          nominal_balance: [-600, 60], discounted_balance: [-600, 40],
          payback_year: 9, irr_percent: 5 },
        scenarios: Object.fromEntries([["pessimistic", 120], ["realistic", 150], ["optimistic", 225]].map(([key, annual_saving]) => [key, {
          annual_saving, nominal_balance: [-1000, annual_saving],
          discounted_balance: [-1000, annual_saving * 0.8], payback_year: 8,
        }])),
      },
    };
    card._render();
    const nodes = descendants(card.shadowRoot);
    assert.ok(nodes.some((node) => node.textContent === "Pessimistic annual saving (optional)"));
    assert.ok(nodes.some((node) => node.textContent?.includes("not calibrated probabilities")));
    assert.ok(nodes.some((node) => node.textContent === "Loan amount"));
    assert.ok(nodes.some((node) => node.textContent === "Assumed lifetime costs"));
    assert.ok(nodes.some((node) => node.textContent === "Financing and equity"));
    assert.ok(nodes.some((node) => node.textContent === "Annual loan payment"));
    const scenarioRows = nodes.find((node) => node.tag === "tbody").childNodes;
    assert.deepEqual(scenarioRows.map((row) => row.childNodes[0].textContent), [
      "Pessimistic", "Realistic", "Optimistic",
    ]);

    card.setConfig({ mode: "portfolio" });
    card._result = {
      currency: "EUR",
      result: {
        best: { cost: 0.3, grid_kwh: 2, solar_kwh: 1, battery_charge_kwh: 1,
          battery_discharge_kwh: 0.5, battery_loss_kwh: 0.1, final_soc_kwh: 0.4, starts: { washer: 1 },
          battery_strategy: "price_threshold", battery_discharge_slots: [0, 0.5] },
        reference: { cost: 0.5, starts: { washer: 0 } }, saving: 0.2,
      },
    };
    card._render();
    const portfolioNodes = descendants(card.shadowRoot);
    assert.ok(portfolioNodes.some((node) => node.textContent === "Suggested and reference start times"));
    assert.ok(portfolioNodes.some((node) => node.textContent === "Storage losses"));
    assert.ok(portfolioNodes.some((node) => node.textContent === "Hold for higher prices"));
    assert.ok(portfolioNodes.some((node) => node.textContent === "Planned battery discharge"));
    assert.ok(portfolioNodes.some((node) => node.textContent?.includes("estimated saving 0.2 EUR")));
    const deviceHeader = portfolioNodes.find((node) => node.tag === "th" && node.textContent === "washer");
    assert.equal(deviceHeader.attributes.scope, "row");
    let restoredFocus;
    card.shadowRoot.querySelectorAll = () => ({ item: () => ({ querySelector: () => ({ focus: () => { restoredFocus = "device"; } }) }) });
    card.shadowRoot.querySelector = () => ({ focus: () => { restoredFocus = "control"; } });
    portfolioNodes.find((node) => node.textContent === "Add device").listeners.click();
    await new Promise((resolve) => setTimeout(resolve, 0));
    assert.equal(restoredFocus, "device");
    const updatedNodes = descendants(card.shadowRoot);
    const deviceName = updatedNodes.find((node) => node.tag === "label" && node.textContent === "Device name");
    deviceName.childNodes[0].value = "Washer";
    deviceName.childNodes[0].listeners.input();
    const profile = updatedNodes.find((node) => node.tag === "label" && node.textContent === "Energy per interval (kWh)");
    profile.childNodes[0].value = "0.4,0.6";
    profile.childNodes[0].listeners.input();
    assert.equal(JSON.parse(card._values.portfolio_devices)[0].id, "Washer");
    assert.equal(JSON.parse(card._values.portfolio_devices)[0].profile, "0.4,0.6");
    assert.equal(card._result, undefined);
    updatedNodes.find((node) => node.textContent === "Remove device").listeners.click();
    await new Promise((resolve) => setTimeout(resolve, 0));
    assert.equal(restoredFocus, "control");
    card._result = { currency: "EUR", result: { best: null, reference: { cost: 0.5, limit_excess_kwh: 1 }, saving: null } };
    card._render();
    assert.ok(descendants(card.shadowRoot).some((node) => node.textContent?.includes("No plan within the device power limit")));
    assert.ok(descendants(card.shadowRoot).some((node) => node.textContent?.includes("reference exceeds the device power limit")));
  } finally {
    delete globalThis.HTMLElement; delete globalThis.customElements; delete globalThis.window; delete globalThis.document;
  }
});

test("editing analysis inputs removes stale results and disables export", async () => {
  class Element {
    constructor(tag) { this.tag = tag; this.childNodes = []; this.style = {}; this.listeners = {}; this.attributes = {}; }
    append(...nodes) { for (const node of nodes) { node.parent = this; this.childNodes.push(node); } }
    replaceChildren(...nodes) { this.childNodes = []; this.append(...nodes); }
    setAttribute(name, value) { this.attributes[name] = value; }
    addEventListener(type, handler) { this.listeners[type] = handler; }
    remove() { if (this.parent) this.parent.childNodes = this.parent.childNodes.filter((node) => node !== this); }
  }
  const definitions = new Map();
  const registry = { get: (name) => definitions.get(name), define: (name, value) => definitions.set(name, value) };
  globalThis.HTMLElement = class { attachShadow() { this.shadowRoot = new Element("shadow"); } };
  globalThis.customElements = registry;
  globalThis.window = { customElements: registry, setInterval: () => 1 };
  globalThis.document = {
    documentElement: { lang: "en" }, createElement: (tag) => new Element(tag),
    createElementNS: (_namespace, tag) => new Element(tag),
    createTextNode: (text) => Object.assign(new Element("text"), { textContent: text }),
  };
  const descendants = (node) => [node, ...node.childNodes.flatMap(descendants)];
  try {
    await import("../src/ha-eco-analytics.mjs?analysis-invalidation-test");
    const AnalyticsCard = definitions.get("ha-eco-analytics-card");
    const card = new AnalyticsCard();
    card.setConfig({ area: "household", figure: "energy" });
    card._hass = { language: "en" };
    card._areas = [
      { id: "household", name: "Household", figures: ["energy"] },
      { id: "solar_ab12", name: "Garage roof", kind: "solar", figures: ["energy"] },
    ];
    card._status = "error";
    card._render();
    let nodes = descendants(card.shadowRoot);
    const loadError = nodes.find((node) => node.textContent === "Analysis unavailable. Check HA Eco and try again.");
    assert.equal(loadError.attributes.role, "alert");
    assert.equal(loadError.attributes["aria-atomic"], "true");
    card._status = "";
    card._result = { area: "household", figure: "energy", currency: "EUR", daily_history: [1], next_week: [2], history_start: "2026-01-01T00:00:00Z", forecast_start: "2026-01-02T00:00:00Z", historical_low: [1], historical_high: [2], unusual_days: [], coverage_percent: 100, next_week_total: 2 };
    const originalResult = card._result;
    card._weather = { model: null, best_window_days: 90, selected_window_days: 90, selection_train_days: 76, selection_days: 7, selection_mae: 1.2, baseline_selection_mae: 2, train_days: 83, test_days: 5, test_mae: 1, baseline_mae: 2, history_coverage_percent: 82,
      test_rmse: 1.5, baseline_rmse: 2.5, test_bias: -0.5, baseline_bias: 0.5,
      total: null, extrapolated_days: [], daily: [], window_comparisons: [
        { window_days: 28, training_coverage_percent: 100, validation_days: 7, validation_mae: 1.2, baseline_validation_mae: 2, test_days: 5, test_mae: 1, baseline_test_mae: 2 },
        { window_days: 90, training_coverage_percent: 82, validation_days: 7, validation_mae: 1.2, baseline_validation_mae: 2, test_days: 5, test_mae: 1, baseline_test_mae: 2 },
      ] };
    card._render();
    nodes = descendants(card.shadowRoot);
    const nav = nodes.find((node) => node.tag === "nav");
    assert.equal(nav.childNodes[0].attributes["aria-pressed"], "true");
    assert.equal(nav.childNodes[1].childNodes[0].attributes.icon, "mdi:solar-power");
    assert.equal(nav.childNodes[1].childNodes[1].textContent, "Garage roof");
    const coverageMeter = nodes.find((node) => node.attributes.role === "meter");
    assert.equal(coverageMeter.attributes["aria-valuenow"], "100");
    assert.ok(nodes.some((node) => node.className === "outlook-row"));
    const weatherStats = nodes.find((node) => node.tag === "h3" && node.textContent === "Weather-dependent heating forecast").parent.childNodes;
    const weatherSummary = weatherStats.find((node) => node.className === "stats");
    assert.ok(weatherSummary.childNodes.some((node) => node.childNodes[0].textContent === "RMSE per day" && node.childNodes[1].textContent === "1.5 kWh"));
    assert.ok(weatherSummary.childNodes.some((node) => node.childNodes[0].textContent === "Baseline bias/day" && node.childNodes[1].textContent === "0.5 kWh"));
    assert.ok(weatherSummary.childNodes.some((node) => node.childNodes[0].textContent === "Weather validation MAE" && node.childNodes[1].textContent === "1.2 kWh"));
    assert.ok(weatherSummary.childNodes.some((node) => node.childNodes[0].textContent === "Independent test days" && node.childNodes[1].textContent === "5 / 7"));
    assert.ok(weatherSummary.childNodes.some((node) => node.childNodes[0].textContent === "Best history window" && node.childNodes[1].textContent === "90 d"));
    const windowComparison = nodes.find((node) => node.className === "weather-windows");
    assert.ok(nodes.some((node) => node.tag === "strong" && node.textContent === "90 d · 82 %"));
    assert.ok(nodes.some((node) => node.textContent?.includes("positive means overestimation")));
    assert.ok(nodes.some((node) => node.textContent === "Weather-dependent heating forecast"));
    const weatherLabel = nodes.find((node) => node.tag === "label" && node.textContent === "Outdoor temperature sensor");
    weatherLabel.childNodes[0].value = "sensor.new_temperature";
    weatherLabel.childNodes[0].listeners.input();
    nodes = descendants(card.shadowRoot);
    assert.equal(card._weather, undefined);
    assert.ok(!nodes.some((node) => node.textContent === "Weather-dependent heating forecast"));
    assert.ok(card._result);
    const referenceLabel = nodes.find((node) => node.tag === "label" && node.textContent === "Weekly reference");
    referenceLabel.childNodes[0].value = "100";
    referenceLabel.childNodes[0].listeners.input();
    nodes = descendants(card.shadowRoot);
    assert.equal(card._result, undefined);
    assert.ok(!nodes.some((node) => node.textContent === "History and forecast"));
    assert.equal(nodes.find((node) => node.textContent === "Export JSON").disabled, true);
    const staleNotice = nodes.find((node) => node.textContent === "Inputs changed. Update or run the analysis again.");
    assert.equal(staleNotice.attributes.role, "status");
    assert.equal(staleNotice.attributes["aria-live"], "polite");
    card._area = "device.test";
    card._areas = [{ id: "device.test", name: "Washer", kind: "device", figures: ["energy"] }];
    card._result = originalResult;
    card._catalog = [{ id: "1", brand: "Example", model: "A", capacity: "8 kg", basis: "eco_40_60_cycle", value: 1, energy_class: "A", source: "https://example.com", checked: "2026-01-01" }];
    card._catalogId = "1";
    card._catalogCycles = "2";
    card._catalogComparison = { expected_week_kwh: 2, difference_kwh: 1, difference_percent: 50, reference: card._catalog[0] };
    card._operation = { method: "power_sensor", periods: [{}], excluded_periods: 0, average_energy_kwh: 0.5, average_duration_hours: 1, idle_average_watts: 10, idle_energy_kwh: 0.01, idle_hours: 1, active_hours: 1, valid_hours: 2, hours: 3 };
    card._render();
    nodes = descendants(card.shadowRoot);
    assert.ok(nodes.some((node) => node.textContent === "Apply as weekly reference"));
    assert.ok(nodes.some((node) => node.textContent?.includes("Eco 40–60 programme, weighted loads")));
    card._catalog[0].basis = "wash_dry_cycle";
    card._render();
    nodes = descendants(card.shadowRoot);
    assert.ok(nodes.some((node) => node.textContent?.includes("Complete wash-and-dry cycle (full and half loads)")));
    card._catalog[0].basis = "eco_40_60_cycle";
    card._catalog.push({ id: "2", brand: "Other", model: "B", capacity: "7 kg", basis: "eco_40_60_cycle", value: 1, energy_class: null, source_kind: "independent_measurement", test_conditions: "Measured at 16 °C", source: "https://example.com", checked: "2026-01-01" });
    card._render();
    nodes = descendants(card.shadowRoot);
    let filter = nodes.find((node) => node.tag === "label" && node.textContent === "Filter by brand, model or reference ID").childNodes[0];
    let options = nodes.find((node) => node.tag === "label" && node.textContent === "Select exact model").childNodes[0].childNodes;
    assert.ok(options[2].textContent.includes("Independent measurement"));
    card._catalogId = "2";
    card._render();
    nodes = descendants(card.shadowRoot);
    assert.ok(nodes.some((node) => node.textContent === "Test conditions: Measured at 16 °C"));
    card._catalogId = "1";
    card._render();
    nodes = descendants(card.shadowRoot);
    filter = nodes.find((node) => node.tag === "label" && node.textContent === "Filter by brand, model or reference ID").childNodes[0];
    options = nodes.find((node) => node.tag === "label" && node.textContent === "Select exact model").childNodes[0].childNodes;
    filter.value = "2"; filter.listeners.input();
    assert.equal(options[1].hidden, false); // The selected model remains visible.
    assert.equal(options[2].hidden, false);
    filter.value = "nomatch"; filter.listeners.input();
    assert.equal(options[1].hidden, false);
    assert.equal(options[2].hidden, true);
    assert.ok(nodes.some((node) => node.textContent === "No models match the filter." && node.attributes.role === "status"));
    filter.value = ""; filter.listeners.input();
    assert.ok(nodes.some((node) => node.textContent?.includes("Power sensor, last 7 days")));
    const idleStat = nodes.find((node) => node.childNodes?.[0]?.textContent === "Observed idle hours");
    assert.equal(idleStat.childNodes[1].textContent, "1 h");
    const idleEnergy = nodes.find((node) => node.childNodes?.[0]?.textContent === "Observed idle energy");
    assert.equal(idleEnergy.childNodes[1].textContent, "0.01 kWh");
    card._hass.language = "de";
    card._render();
    nodes = descendants(card.shadowRoot);
    assert.ok(nodes.some((node) => node.textContent?.includes("Eco-40–60-Programm, gewichtete Beladungen")));
    card._catalog[0].basis = "wash_dry_cycle";
    card._render();
    nodes = descendants(card.shadowRoot);
    assert.ok(nodes.some((node) => node.textContent?.includes("Vollständiger Wasch- und Trockenzyklus (volle und halbe Beladung)")));
    card._catalog[0].basis = "eco_40_60_cycle";
    assert.ok(nodes.some((node) => node.textContent?.includes("kWh/Zyklus")));
    card._hass.language = "en";
    card._operation.method = "hourly_statistics";
    card._operation.idle_energy_kwh = null;
    card._render();
    nodes = descendants(card.shadowRoot);
    assert.ok(nodes.some((node) => node.textContent?.includes("Hourly estimates only")));
    assert.equal(nodes.find((node) => node.childNodes?.[0]?.textContent === "Observed idle energy").childNodes[1].textContent, "—");
    const cyclesLabel = nodes.find((node) => node.tag === "label" && node.textContent === "Confirmed comparable cycles in last 7 days");
    cyclesLabel.childNodes[0].value = "3";
    cyclesLabel.childNodes[0].listeners.input();
    nodes = descendants(card.shadowRoot);
    assert.equal(card._catalogComparison, undefined);
    assert.ok(!nodes.some((node) => node.textContent === "Apply as weekly reference"));

    card._area = "grid";
    card._figure = "cheap_saving";
    card._areas = [{ id: "grid", name: "Grid", figures: ["cheap_saving"] }];
    card._result = undefined;
    card._hass.language = "en";
    card._render();
    nodes = descendants(card.shadowRoot);
    assert.ok(nodes.some((node) => node.tag === "option" && node.textContent === "Tariff saving"));
    card._hass.language = "de";
    card._render();
    nodes = descendants(card.shadowRoot);
    assert.ok(nodes.some((node) => node.tag === "option" && node.textContent === "Tarifersparnis"));
    card._catalogSearch = "old device";
    card.setConfig({ area: "household", figure: "energy" });
    assert.equal(card._catalogSearch, "");
  } finally {
    delete globalThis.HTMLElement; delete globalThis.customElements; delete globalThis.window; delete globalThis.document;
  }
});

test("adaptive forecast shows its independent week-three model comparison", async () => {
  class Element {
    constructor(tag) { this.tag = tag; this.childNodes = []; this.style = {}; }
    append(...nodes) { for (const node of nodes) { node.parent = this; this.childNodes.push(node); } }
    replaceChildren(...nodes) { this.childNodes = []; this.append(...nodes); }
    setAttribute(name, value) { this.attributes ||= {}; this.attributes[name] = value; }
    addEventListener() {}
  }
  const definitions = new Map();
  const registry = { get: (name) => definitions.get(name), define: (name, value) => definitions.set(name, value) };
  globalThis.HTMLElement = class { attachShadow() { this.shadowRoot = new Element("shadow"); } };
  globalThis.customElements = registry;
  globalThis.window = { customElements: registry, setInterval: () => 1 };
  globalThis.document = {
    documentElement: { lang: "en" },
    createElement: (tag) => new Element(tag),
    createElementNS: (_namespace, tag) => new Element(tag),
    createTextNode: (text) => Object.assign(new Element("text"), { textContent: text }),
  };
  const descendants = (node) => [node, ...node.childNodes.flatMap(descendants)];
  try {
    await import("../src/ha-eco-analytics.mjs?adaptive-model-comparison-test");
    const AnalyticsCard = definitions.get("ha-eco-analytics-card");
    const card = new AnalyticsCard();
    card.setConfig({ area: "household", figure: "energy" });
    card._hass = { language: "en" };
    card._areas = [{ id: "household", name: "Household", figures: ["energy"] }];
    card._result = {
      area: "household", figure: "energy", currency: "EUR", daily_history: [...Array(27).fill(1), null],
      forecast_low: Array(7).fill(0.5), forecast_high: Array(7).fill(1.5),
      forecast_interval_samples: 28, interval_test_days: 7, interval_test_percent: 100,
      next_week: Array(7).fill(1), history_start: "2026-01-01T00:00:00Z",
      forecast_start: "2026-01-29T00:00:00Z", historical_low: Array(7).fill(1),
      historical_high: Array(7).fill(2), unusual_days: [], coverage_percent: 100,
      recent_week: null, complete_days: 27, backtest_days: 6, mae: 1, rmse: 1, bias: 0,
      rolling_test_windows: 2, rolling_test_days: 14,
      rolling_mae: 1.25, rolling_rmse: 1.5, rolling_bias: -0.5,
      range_test_days: 7, range_test_percent: 100, next_week_total: 7,
      adaptive: {
        model: "recent_weighted", selection_days: 6,
        selection_mae: { mean: 2, recent_weighted: 1.5, last_week: 1.6 },
        daily: Array(7).fill(1), total: 7, test_days: 7, test_mae: 1.5,
        test_rmse: 1.8, test_bias: 0.5, baseline_test_mae: 2,
        baseline_test_rmse: 2.2, baseline_test_bias: 1,
      },
      long_term: {
        model: "52_week_adjusted", history_days: 757, validation_windows: 52,
        coverage_percent: 97, daily: Array(7).fill(1), total: 7,
        low: Array(7).fill(0.5), high: Array(7).fill(1.5), test_days: 28,
        test_mae: 0.1, test_rmse: 0.2, test_bias: 0.05,
        baseline_test_mae: 0.2, baseline_test_rmse: 0.3, baseline_test_bias: 0.1,
        interval_test_percent: 85.7,
      },
    };

    card._render();
    let nodes = descendants(card.shadowRoot);
    const analysis = nodes.find((node) => node.className === "body analysis-content");
    assert.ok(analysis);
    const hero = descendants(analysis).find((node) => node.className === "stats hero");
    assert.equal(hero.childNodes.length, 3);
    const technical = nodes.find((node) => node.tag === "details" && node.childNodes[0]?.textContent === "Technical forecast metrics");
    assert.equal(technical.open, false);
    assert.ok(descendants(technical).some((node) => node.className === "diagnostic-row"));
    assert.ok(!descendants(technical).some((node) => node.className === "stat"));
    const outlook = nodes.find((node) => node.className === "disclosure outlook-panel");
    assert.equal(outlook.open, false);
    assert.ok(nodes.some((node) => node.textContent === "Mean absolute daily error"));
    assert.ok(nodes.some((node) => node.textContent === "Based on 6 test days, not a guarantee of future accuracy."));
    const selection = nodes.find((node) => node.tag === "details" && node.childNodes[0]?.textContent === "Model validation scores");
    assert.ok(selection);
    assert.deepEqual(selection.childNodes[1].childNodes[1].childNodes.map((row) => row.childNodes.map((cell) => cell.textContent)), [
      ["Weekday average", "2 kWh"],
      ["Recent-weighted average", "1.5 kWh"],
      ["Last week", "1.6 kWh"],
    ]);
    assert.ok(nodes.some((node) => node.textContent === "Week 3 validation days"));
    assert.ok(nodes.some((node) => node.textContent === "Empirical 90% interval"));
    assert.ok(nodes.some((node) => node.textContent === "Long-term seasonal forecast"));
    assert.ok(nodes.some((node) => node.textContent === "52-week adjusted"));
    assert.ok(nodes.some((node) => node.textContent === "2026-01-29"));
    const longTerm = card._result.long_term;
    card._result.long_term = null;
    card._result.long_term_unavailable_reason = "coverage";
    card._render();
    assert.ok(descendants(card.shadowRoot).some((node) => node.textContent?.includes("26 complete validation weeks")));
    card._result.long_term = longTerm;
    card._result.long_term_unavailable_reason = null;
    assert.ok(nodes.some((node) => node.textContent === "6 of 7 complete"));
    const dailyTable = nodes.find((node) => node.tag === "details" && node.childNodes[0]?.textContent === "Daily values table");
    assert.ok(dailyTable);
    const table = descendants(dailyTable).find((node) => node.tag === "table");
    assert.equal(table.childNodes[0].tag, "caption");
    assert.equal(table.childNodes[0].textContent, "Daily values table");
    assert.equal(table.childNodes[0].className, "visually-hidden");
    const tableRows = descendants(dailyTable).find((node) => node.tag === "tbody").childNodes;
    assert.equal(tableRows.length, 35);
    assert.equal(tableRows[27].childNodes[0].tag, "th");
    assert.equal(tableRows[27].childNodes[0].attributes.scope, "row");
    assert.deepEqual(tableRows[27].childNodes.map((cell) => cell.textContent), [
      "2026-01-28", "Observed", "Missing data", "Not applicable",
    ]);
    assert.equal(tableRows[28].childNodes[1].textContent, "Forecast");
    card._result.historical_low[0] = null;
    card._render();
    nodes = descendants(card.shadowRoot);
    const updatedTable = nodes.find(
      (node) => node.tag === "details" && node.childNodes[0]?.textContent === "Daily values table",
    );
    const updatedRows = descendants(updatedTable).find((node) => node.tag === "tbody").childNodes;
    assert.equal(
      updatedRows[28].childNodes[3].childNodes[1].textContent,
      "Observed range: Not available",
    );
    assert.ok(nodes.some((node) => node.textContent === "Walk-forward windows"));
    assert.ok(nodes.some((node) => node.textContent?.includes("expanding histories")));
    assert.ok(nodes.some((node) => node.textContent === "90% band / past range (kWh)"));
    assert.ok(nodes.some((node) => node.textContent === "Inside 90% interval"));
    assert.ok(nodes.some((node) => node.textContent?.includes("weekday leave-one-out errors")));

    card._hass.language = "de";
    card._render();
    nodes = descendants(card.shadowRoot);
    assert.ok(nodes.some((node) => node.textContent === "Empirisches 90%-Intervall"));
    assert.ok(nodes.some((node) => node.textContent === "Saisonale Langzeitprognose"));
    assert.ok(nodes.some((node) => node.textContent === "52-Wochen-Korrektur"));
    card._result.long_term = null;
    card._result.long_term_unavailable_reason = "coverage";
    card._render();
    assert.ok(descendants(card.shadowRoot).some((node) => node.textContent?.includes("26 vollständige Validierungswochen")));
    card._result.long_term = longTerm;
    card._result.long_term_unavailable_reason = null;
    assert.ok(nodes.some((node) => node.textContent === "6 von 7 vollständig"));
    assert.ok(nodes.some((node) => node.textContent === "Tageswerte als Tabelle"));
    const germanTable = nodes.find(
      (node) => node.tag === "details" && node.childNodes[0]?.textContent === "Tageswerte als Tabelle",
    );
    const germanTableElement = descendants(germanTable).find((node) => node.tag === "table");
    assert.equal(germanTableElement.childNodes[0].textContent, "Tageswerte als Tabelle");
    const germanRows = descendants(germanTable).find((node) => node.tag === "tbody").childNodes;
    assert.equal(
      germanRows[28].childNodes[3].childNodes[1].textContent,
      "Beobachtete Spanne: Nicht verfügbar",
    );
    assert.ok(nodes.some((node) => node.textContent === "Walk-forward-Fenster"));
    assert.ok(nodes.some((node) => node.textContent === "Modellvergleich in Woche 3"));
    card._result.daily_history[27] = 1;
    card._result.recent_week = 7;
    card._render();
    nodes = descendants(card.shadowRoot);
    assert.ok(nodes.some((node) => node.textContent === "7 von 7 vollständig"));

    card._area = "grid";
    card._figure = "cheap_saving";
    card._areas = [{ id: "grid", name: "Grid", figures: ["cheap_saving"] }];
    card._result.figure = "cheap_saving";
    card._hass.language = "en";
    card._render();
    nodes = descendants(card.shadowRoot);
    assert.ok(nodes.some((node) => node.textContent?.includes("future prices and behavior changes are not forecast")));
    card._hass.language = "de";
    card._render();
    nodes = descendants(card.shadowRoot);
    assert.ok(nodes.some((node) => node.textContent?.includes("künftige Preise und Verhaltensänderungen werden nicht prognostiziert")));
  } finally {
    delete globalThis.HTMLElement; delete globalThis.customElements; delete globalThis.window; delete globalThis.document;
  }
});

test("metric units match the backend", () => {
  assert.equal(metricUnit("energy", "EUR"), "kWh");
  assert.equal(metricUnit("cost", "EUR"), "EUR");
  assert.equal(metricUnit("cost_per_100km", "EUR"), "EUR/100 km");
  assert.equal(metricUnit("cost_per_kwh", "EUR"), "EUR/kWh");
  assert.equal(metricUnit("solar_share", "EUR"), "%");
  assert.equal(metricUnit("cheap_saving", "EUR"), "EUR");
  assert.equal(metricUnit("cop", "EUR"), "");
});

test("UTC dates and CSV preserve missing values and zero", () => {
  assert.equal(utcDay("2026-03-28T00:00:00+00:00", 2), "2026-03-30");
  const csv = csvRows({
    history_start: "2026-03-28T00:00:00+00:00",
    daily_history: [0, null], forecast_start: "2026-03-30T00:00:00+00:00",
    next_week: [2, null], historical_low: [1, null], historical_high: [3, null],
    forecast_low: [1.5, null], forecast_high: [2.5, null],
    long_term: { daily: [3, null], low: [2, null], high: [4, null] },
  });
  assert.equal(csv, "date_utc,observed,forecast,forecast_low,forecast_high,observed_low,observed_high,long_term_forecast,long_term_low,long_term_high\n2026-03-28,0,,,,,,,,\n2026-03-29,,,,,,,,,\n2026-03-30,,2,1.5,2.5,1,3,3,2,4\n2026-03-31,,,,,,,,,\n");
});

test("JSON export preserves analysis data and rejects non-finite numbers", () => {
  const analysis = { area: "household", daily_history: [0, null], adaptive: { test_bias: -1.5 } };
  assert.deepEqual(JSON.parse(jsonExport(analysis)), { format: "ha-eco-analytics", version: 1, analysis, supplements: {} });
  const supplements = { weather: { inputs: { base_c: 18 }, daily: [0, null] }, battery: { inputs: { capacity_kwh: 10 } } };
  assert.deepEqual(JSON.parse(jsonExport(analysis, supplements)).supplements, supplements);
  assert.throws(() => jsonExport(analysis, { battery: { loss: Infinity } }), /Non-finite/);
  assert.throws(() => jsonExport({ daily_history: [Infinity] }), /Non-finite/);
  assert.throws(() => jsonExport({ adaptive: { test_bias: NaN } }), /Non-finite/);
});

test("registered model is proposed without automatically comparing or applying it", async () => {
  const definitions = new Map();
  const registry = { get: (name) => definitions.get(name), define: (name, value) => definitions.set(name, value) };
  globalThis.HTMLElement = class { attachShadow() { this.shadowRoot = {}; } };
  globalThis.customElements = registry;
  globalThis.window = { customElements: registry, setInterval: () => 1 };
  globalThis.document = { documentElement: { lang: "en" } };
  try {
    await import("../src/ha-eco-analytics.mjs?reference-match-test");
    const AnalyticsCard = definitions.get("ha-eco-analytics-card");
    AnalyticsCard.prototype._render = () => {};
    const card = new AnalyticsCard();
    card.setConfig({ area: "device.test", figure: "energy" });
    const reference = { id: "1288108", brand: "Beko", model: "BDIS36120Q 7671502635" };
    const calls = [];
    card._hass = { callWS: async (request) => {
      calls.push(request);
      return request.type.endsWith("/reference_match") ? { reference } : { result: { references: [reference] } };
    } };
    await card._referenceCatalog();
    assert.equal(card._catalogId, reference.id);
    assert.equal(card._catalogMatchMessage, "catalogMatch");
    assert.equal(card._catalogComparison, undefined);
    assert.equal(card._reference, "");
    assert.equal(calls.length, 2);
    card._hass.callWS = async (request) => request.type.endsWith("/reference_match") ? { reference: null } : { result: { references: [reference] } };
    await card._referenceCatalog();
    assert.equal(card._catalogMatchMessage, "catalogNoMatch");
    assert.equal(card._catalogId, "");
    card._hass.callWS = async (request) => {
      if (request.type.endsWith("/reference_match")) throw new Error("Unavailable");
      return { result: { references: [reference] } };
    };
    await card._referenceCatalog();
    assert.equal(card._catalogMatchMessage, "catalogMatchUnavailable");
    assert.equal(card._catalogId, "");
    assert.equal(card._catalog.length, 1);
  } finally {
    delete globalThis.HTMLElement; delete globalThis.customElements; delete globalThis.window; delete globalThis.document;
  }
});

test("JSON download includes completed supplements and stops on invalid data", async () => {
  const definitions = new Map();
  const registry = { get: (name) => definitions.get(name), define: (name, value) => definitions.set(name, value) };
  const originalCreate = URL.createObjectURL, originalRevoke = URL.revokeObjectURL;
  let blob, anchor, renders = 0;
  globalThis.HTMLElement = class { attachShadow() { this.shadowRoot = { append() {} }; } };
  globalThis.customElements = registry;
  globalThis.window = { customElements: registry, setInterval: () => 1, setTimeout: () => 1 };
  globalThis.document = {
    documentElement: { lang: "en" },
    createElement: () => (anchor = { click() { this.clicked = true; }, remove() {} }),
  };
  URL.createObjectURL = (value) => { blob = value; return "blob:test"; };
  URL.revokeObjectURL = () => {};
  try {
    await import("../src/ha-eco-analytics.mjs?download-test");
    const AnalyticsCard = definitions.get("ha-eco-analytics-card");
    AnalyticsCard.prototype._render = () => { renders++; };
    const card = new AnalyticsCard();
    card._result = { area: "household", daily_history: [null, 0] };
    card._weather = { daily: [1], inputs: { base_c: 18 } };
    card._battery = undefined;
    card._download("json");
    const exported = JSON.parse(await blob.text());
    assert.equal(anchor.download, "ha-eco-analytics.json");
    assert.equal(anchor.clicked, true);
    assert.deepEqual(exported.analysis.daily_history, [null, 0]);
    assert.deepEqual(exported.supplements, { weather: card._weather });
    card._weather = { daily: [Infinity] };
    blob = undefined;
    card._download("json");
    assert.equal(blob, undefined);
    assert.equal(card._exportError, true);
    assert.equal(renders, 1);
    card._weather = { daily: [2] };
    card._download("json");
    assert.equal(card._exportError, false);
    assert.equal(renders, 2);
    assert.deepEqual(JSON.parse(await blob.text()).supplements.weather, { daily: [2] });
  } finally {
    URL.createObjectURL = originalCreate; URL.revokeObjectURL = originalRevoke;
    delete globalThis.HTMLElement; delete globalThis.customElements; delete globalThis.window; delete globalThis.document;
  }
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
  const result = chartGeometry([2, null, 0, -2], [4, undefined], [3, null], [5, null]);
  assert.equal(result.low, -2);
  assert.equal(result.high, 5);
  assert.equal(result.bars[1].value, null);
  assert.equal(result.bars[2].value, 0);
  assert.equal(result.bars[2].height, 0);
  assert.equal(result.bars[3].y, result.zero);
  assert.ok(result.bars[0].y < result.zero);
  assert.equal(result.bars[4].forecast, true);
  assert.equal(result.bars[5].value, null);
  assert.equal(result.bands.length, 2);
  assert.equal(result.bands[0].lower, 3);
  assert.equal(result.bands[0].upper, 5);
  assert.equal(result.bands[1], null);
  assert.ok(Number.isFinite(chartGeometry([null, NaN]).zero));
  assert.equal(chartGeometry([], []).bars.length, 0);
});

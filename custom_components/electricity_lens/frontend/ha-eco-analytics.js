// Dependency-free analytics card. All energy calculations are performed by HA Eco.
const DOMAIN = "electricity_lens";
const CARD = "ha-eco-analytics-card";
const STRATEGY = "ha-eco-analytics";
const URL = "https://github.com/phiprosoft/ha-eco";
const EN = {
  title: "HA Eco Analytics", area: "Area", figure: "Figure", reference: "Weekly reference",
  refresh: "Update", export: "Export CSV", loading: "Loading…", missing: "Not available",
  error: "Analysis unavailable. Check HA Eco and try again.",
  recent: "Last 7 days", previous: "Previous 7 days", future: "Next 7 days",
  change: "Change", difference: "Difference from reference", coverage: "Data coverage",
  complete: "Complete days", accuracy: "Backtest days", mae: "MAE per day",
  rmse: "RMSE per day", bias: "Bias per day", unusual: "Days outside earlier range",
  scenario30: "30-day rate scenario", scenario365: "365-day rate scenario",
  date: "Date (UTC)", actual: "Observed", predicted: "Forecast", range: "Observed range",
  note: "The forecast uses the last 28 complete UTC days. Observed ranges are not confidence intervals. Longer scenarios assume an unchanged weekly rate.",
  gaps: "Missing statistics are not zero. Some HA Eco statistics omit unchanged hours; incomplete data can prevent a forecast.",
  battery: "Battery", energy: "Consumption", cost: "Costs", heat: "Heat",
  saving: "Saving", export_energy: "Feed-in", import_cost: "Grid costs", distance: "Estimated distance",
  charge: "Battery charge", discharge: "Battery discharge", battery_saving: "Battery saving",
  cop: "COP", cost_per_kwh: "Avg. price", heat_price: "Heat price",
  kwh_per_100km: "Estimated kWh/100 km", cost_per_100km: "Costs/100 km",
  solar_share: "Solar share", battery_throughput_ratio: "Discharge / charge",
  solar_energy: "Production", grid_energy: "Grid import", car_energy: "Charged energy",
  heat_energy: "Electricity",
};
const DE = {
  title: "HA Eco Analyse", area: "Bereich", figure: "Kennzahl", reference: "Wochenreferenz",
  refresh: "Aktualisieren", export: "CSV exportieren", loading: "Lädt…", missing: "Nicht verfügbar",
  error: "Analyse nicht verfügbar. HA Eco prüfen und erneut versuchen.",
  recent: "Letzte 7 Tage", previous: "Vorherige 7 Tage", future: "Nächste 7 Tage",
  change: "Änderung", difference: "Abweichung zur Referenz", coverage: "Datenabdeckung",
  complete: "Vollständige Tage", accuracy: "Testtage", mae: "MAE pro Tag",
  rmse: "RMSE pro Tag", bias: "Bias pro Tag", unusual: "Tage außerhalb der bisherigen Spanne",
  scenario30: "30-Tage-Szenario", scenario365: "365-Tage-Szenario",
  date: "Datum (UTC)", actual: "Ist", predicted: "Prognose", range: "Beobachtete Spanne",
  note: "Die Prognose nutzt die letzten 28 vollständigen UTC-Tage. Beobachtete Spannen sind keine Konfidenzintervalle. Längere Szenarien setzen eine unveränderte Wochenrate voraus.",
  gaps: "Fehlende Statistikwerte sind nicht null. HA Eco speichert teilweise keine unveränderten Stunden; lückenhafte Daten können eine Prognose verhindern.",
  battery: "Batteriespeicher", energy: "Verbrauch", cost: "Kosten", heat: "Wärme",
  saving: "Ersparnis", export_energy: "Einspeisung", import_cost: "Netzkosten", distance: "Geschätzte Strecke",
  charge: "Batterieladung", discharge: "Batterieentladung", battery_saving: "Batterieersparnis",
  cop: "COP", cost_per_kwh: "Ø Strompreis", heat_price: "Wärmepreis",
  kwh_per_100km: "Geschätzte kWh/100 km", cost_per_100km: "Kosten/100 km",
  solar_share: "PV-Anteil", battery_throughput_ratio: "Entladung / Ladung",
  solar_energy: "Erzeugung", grid_energy: "Netzbezug", car_energy: "Geladene Energie",
  heat_energy: "Stromverbrauch",
};

export function metricUnit(figure, currency) {
  if (["energy", "heat", "export", "charge", "discharge"].includes(figure)) return "kWh";
  if (["cost", "saving", "import_cost", "battery_saving"].includes(figure)) return currency;
  if (["cost_per_kwh", "heat_price"].includes(figure)) return currency + "/kWh";
  if (figure === "cost_per_100km") return currency + "/100 km";
  if (figure === "kwh_per_100km") return "kWh/100 km";
  if (figure === "distance") return "km";
  if (["solar_share", "battery_throughput_ratio"].includes(figure)) return "%";
  return "";
}

export function utcDay(start, offset) {
  return new Date(Date.parse(start) + offset * 86400000).toISOString().slice(0, 10);
}

export function csvRows(result) {
  const rows = ["date_utc,observed,forecast,observed_low,observed_high"];
  for (let i = 0; i < result.daily_history.length; i++) {
    rows.push([utcDay(result.history_start, i), result.daily_history[i] ?? "", "", "", ""].join(","));
  }
  for (let i = 0; i < result.next_week.length; i++) {
    rows.push([
      utcDay(result.forecast_start, i), "", result.next_week[i] ?? "",
      result.historical_low[i] ?? "", result.historical_high[i] ?? "",
    ].join(","));
  }
  return rows.join("\n") + "\n";
}

function language(hass) {
  return hass?.locale?.language || hass?.language || "en";
}

function texts(hass) {
  return language(hass).startsWith("de") ? DE : EN;
}

function el(tag, value, className) {
  const element = document.createElement(tag);
  if (value !== undefined) element.textContent = String(value);
  if (className) element.className = className;
  return element;
}

function labelFor(figure, area, t) {
  if (figure === "export") return t.export_energy;
  if (figure === "energy") {
    if (area === "solar") return t.solar_energy;
    if (area === "grid") return t.grid_energy;
    if (area === "wallbox") return t.car_energy;
    if (area === "heat_pump") return t.heat_energy;
  }
  return t[figure] || figure;
}

function register() {
  class AnalyticsCard extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({ mode: "open" });
      this._config = {};
      this._areas = [];
      this._reference = "";
      this._generation = 0;
      this._status = "loading";
    }

    static getStubConfig() { return { area: "household", figure: "energy" }; }

    setConfig(config) {
      this._config = { ...config };
      this._area = config.area || "household";
      this._figure = config.figure || "energy";
      this._reference = config.reference == null ? "" : String(config.reference);
      this._result = undefined;
      this._areas = [];
      this._generation++;
      this._lastDay = undefined;
      if (this.isConnected && this._hass) void this._load(true);
    }

    set hass(value) {
      const changed = language(this._hass) !== language(value);
      this._hass = value;
      const today = new Date().toISOString().slice(0, 10);
      if (this.isConnected && this._lastDay !== today && !this._busy) void this._load(true);
      else if (changed) this._render();
    }

    connectedCallback() {
      if (this._hass && !this._busy) void this._load(true);
      else this._render();
    }

    disconnectedCallback() {
      this._generation++;
      this._busy = false;
    }

    getCardSize() { return 7; }

    async _load(catalog = false) {
      if (!this._hass) return;
      const generation = ++this._generation;
      this._busy = true;
      this._status = "loading";
      this._result = undefined;
      this._lastDay = new Date().toISOString().slice(0, 10);
      this._render();
      try {
        if (catalog || !this._areas.length) {
          const info = await this._hass.callWS({ type: DOMAIN + "/figures" });
          if (generation !== this._generation) return;
          this._areas = info.analytics_areas || [];
        }
        const area = this._areas.find((item) => item.id === this._area) || this._areas[0];
        if (!area || !area.figures.length) throw new Error("No figures");
        this._area = area.id;
        if (!area.figures.includes(this._figure)) this._figure = area.figures[0];
        const request = { type: DOMAIN + "/analytics", area: this._area, figure: this._figure };
        if (this._reference.trim()) request.reference = this._reference.trim();
        const result = await this._hass.callWS(request);
        if (generation !== this._generation) return;
        this._result = result;
        this._status = "";
      } catch {
        if (generation === this._generation) this._status = "error";
      } finally {
        if (generation === this._generation) {
          this._busy = false;
          this._render();
        }
      }
    }

    _download() {
      if (!this._result) return;
      const url = URL_GLOBAL().createObjectURL(new Blob([csvRows(this._result)], { type: "text/csv;charset=utf-8" }));
      const anchor = el("a");
      anchor.href = url;
      anchor.download = "ha-eco-analytics.csv";
      this.shadowRoot.append(anchor);
      anchor.click();
      anchor.remove();
      window.setTimeout(() => URL_GLOBAL().revokeObjectURL(url), 1000);
    }

    _render() {
      const root = this.shadowRoot;
      if (!root) return;
      const t = texts(this._hass);
      const format = (n, unit = "") => typeof n === "number" && Number.isFinite(n)
        ? new Intl.NumberFormat(language(this._hass), { maximumFractionDigits: 2 }).format(n) + (unit ? " " + unit : "")
        : "—";
      const style = el("style");
      style.textContent = `
        :host { display:block; } .body { padding:16px; }
        .controls,.stats { display:grid; grid-template-columns:repeat(auto-fit,minmax(132px,1fr)); gap:12px; }
        label { display:grid; gap:4px; font-size:13px; color:var(--secondary-text-color); }
        select,input,button { font:inherit; padding:8px; border:1px solid var(--divider-color);
          border-radius:6px; background:var(--card-background-color); color:var(--primary-text-color); min-width:0; }
        button { cursor:pointer; color:var(--primary-color); } button:disabled { opacity:.5; cursor:default; }
        .stat { border-bottom:1px solid var(--divider-color); padding:10px 0; }
        .stat span { display:block; color:var(--secondary-text-color); font-size:12px; }
        .stat strong { font-size:20px; font-weight:500; overflow-wrap:anywhere; }
        .table { overflow-x:auto; } table { width:100%; border-collapse:collapse; font-size:13px; }
        th,td { text-align:end; padding:7px 3px; border-bottom:1px solid var(--divider-color); }
        th:first-child,td:first-child { text-align:start; } p { font-size:13px; color:var(--secondary-text-color); }
        .status { padding:12px 0; } .actions { display:flex; flex-wrap:wrap; gap:8px; margin:12px 0; }
      `;
      const card = el("ha-card");
      card.setAttribute("header", this._config.title || t.title);
      const body = el("div", undefined, "body");
      const controls = el("div", undefined, "controls");
      const select = (name, options, selected, onChange) => {
        const label = el("label", name);
        const input = el("select");
        for (const [value, text] of options) {
          const option = el("option", text);
          option.value = value;
          input.append(option);
        }
        input.value = selected || "";
        input.disabled = this._busy;
        input.addEventListener("change", () => onChange(input.value));
        label.append(input);
        controls.append(label);
      };
      select(t.area, this._areas.map((a) => [a.id, a.id === "battery" ? t.battery : a.name]), this._area, (id) => {
        this._area = id;
        this._reference = "";
        void this._load();
      });
      const area = this._areas.find((a) => a.id === this._area);
      select(t.figure, (area?.figures || []).map((f) => [f, labelFor(f, this._area, t)]), this._figure, (figure) => {
        this._figure = figure;
        this._reference = "";
        void this._load();
      });
      const refLabel = el("label", t.reference);
      const ref = el("input");
      ref.type = "number";
      ref.step = "any";
      ref.value = this._reference;
      ref.disabled = this._busy;
      ref.addEventListener("input", () => { this._reference = ref.value; });
      refLabel.append(ref);
      controls.append(refLabel);
      body.append(controls);
      const actions = el("div", undefined, "actions");
      const refresh = el("button", t.refresh);
      refresh.disabled = this._busy;
      refresh.addEventListener("click", () => void this._load(true));
      actions.append(refresh);
      if (this._result) {
        const download = el("button", t.export);
        download.addEventListener("click", () => this._download());
        actions.append(download);
      }
      body.append(actions);
      if (this._status) {
        const status = el("div", t[this._status] || t.error, "status");
        status.setAttribute("role", "status");
        body.append(status);
      }
      const result = this._result;
      if (result) {
        const unit = metricUnit(result.figure, result.currency);
        const stats = el("div", undefined, "stats");
        const stat = (name, value, suffix = unit) => {
          const item = el("div", undefined, "stat");
          item.append(el("span", name), el("strong", format(value, suffix)));
          stats.append(item);
        };
        stat(t.recent, result.recent_week);
        stat(t.previous, result.previous_week);
        stat(t.future, result.next_week_total);
        stat(t.change, result.change_percent, "%");
        if (result.reference != null) stat(t.difference, result.reference_difference);
        stat(t.coverage, result.coverage_percent, "%");
        stat(t.complete, result.complete_days, "/ 28");
        stat(t.accuracy, result.backtest_days, "/ 7");
        stat(t.mae, result.mae);
        stat(t.rmse, result.rmse);
        stat(t.bias, result.bias);
        stat(t.unusual, result.unusual_days.length, "/ 7");
        if (result.model === "weekday_mean") {
          stat(t.scenario30, result.scenario_30_days);
          stat(t.scenario365, result.scenario_365_days);
        }
        body.append(stats);
        const wrapper = el("div", undefined, "table");
        const table = el("table");
        const head = el("thead");
        const headings = el("tr");
        for (const title of [t.date, t.predicted + (unit ? " (" + unit + ")" : ""), t.range]) headings.append(el("th", title));
        head.append(headings);
        table.append(head);
        const rows = el("tbody");
        for (let day = 0; day < result.next_week.length; day++) {
          const row = el("tr");
          row.append(
            el("td", utcDay(result.forecast_start, day)),
            el("td", format(result.next_week[day])),
            el("td", format(result.historical_low[day]) + " – " + format(result.historical_high[day])),
          );
          rows.append(row);
        }
        table.append(rows);
        wrapper.append(table);
        body.append(wrapper, el("p", t.note));
        if (result.coverage_percent < 100 || result.next_week_total == null) body.append(el("p", t.gaps));
      }
      card.append(body);
      root.replaceChildren(style, card);
    }
  }

  class AnalyticsStrategy extends HTMLElement {
    static noEditor = true;
    static async generate(_config, hass) {
      const t = texts(hass);
      return {
        title: t.title,
        views: [{ title: t.title, path: "analytics", cards: [{ type: "custom:" + CARD }] }],
      };
    }
  }

  const define = () => {
    if (!customElements.get(CARD)) customElements.define(CARD, AnalyticsCard);
    if (!customElements.get("ll-strategy-dashboard-" + STRATEGY))
      customElements.define("ll-strategy-dashboard-" + STRATEGY, AnalyticsStrategy);
  };
  define();
  const original = window.customElements;
  const start = Date.now();
  const interval = window.setInterval(() => {
    if (window.customElements !== original) {
      define();
      window.clearInterval(interval);
    } else if (Date.now() - start > 60000) window.clearInterval(interval);
  }, 100);
  const t = texts({ language: document.documentElement.lang || navigator.language });
  window.customCards = window.customCards || [];
  if (!window.customCards.some((entry) => entry.type === CARD)) window.customCards.push({
    type: CARD, name: t.title, description: t.note, preview: true, documentationURL: URL,
  });
  window.customStrategies = window.customStrategies || [];
  if (!window.customStrategies.some((entry) => entry.type === STRATEGY)) window.customStrategies.push({
    type: STRATEGY, strategyType: "dashboard", name: t.title, description: t.note, documentationURL: URL,
  });
}

function URL_GLOBAL() { return globalThis.URL; }
if (typeof window !== "undefined" && typeof HTMLElement !== "undefined") register();

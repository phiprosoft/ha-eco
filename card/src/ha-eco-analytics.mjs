// Dependency-free analytics card. All energy calculations are performed by HA Eco.
const DOMAIN = "electricity_lens";
const CARD = "ha-eco-analytics-card";
const PLAN_CARD = "ha-eco-planning-card";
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
  batteryTitle: "Battery energy accounting", batteryRun: "Analyze battery", batteryCapacity: "Usable capacity (kWh)", batteryStartSoc: "SOC at period start (%)", batteryEndSoc: "SOC at period end (%)", batterySaving: "Net saving over 28 days", batteryInvestment: "Investment", batteryAnnualCost: "Annual maintenance cost", batteryMatched: "Matched complete days", batteryBalance: "Charge minus discharge", batteryThroughput: "Energy throughput", batteryCycles: "Equivalent discharge cycles", batteryAnnualCycles: "Annual cycle scenario", batteryDelta: "Estimated stored energy change", batteryLoss: "Estimated energy losses", batteryEfficiency: "Equal-SOC efficiency estimate", batteryAnnualSaving: "Annual net saving scenario", batteryPayback: "Simple payback (years)", batterySavingUnit: "Saving per discharged kWh", batteryNote: "Matched daily totals only. Capacity and boundary SOC are user assumptions. Losses require complete data and storage change; efficiency requires equal boundary SOC. Annual scenarios assume unchanged rates. Saving is supplied independently, not inferred from energy throughput.",
  weatherTitle: "Weather-dependent heating forecast", weatherSensor: "Outdoor temperature sensor", weatherEntity: "Hourly weather entity", weatherBase: "Heating base (°C)", weatherRun: "Calculate weather forecast", weatherTrain: "Training days", weatherTest: "Test days", weatherSlope: "Demand per heating degree-day", weatherBaseLoad: "Estimated daily base demand", weatherNoModel: "No identifiable heating model", weatherExtrapolated: "Days outside training range", weatherNote: "Requires complete UTC days of energy and hourly temperature. Today may be incomplete. Compare test errors with a constant-demand baseline; extrapolation is uncertain. No device control.",
  operationTitle: "Operating periods", operationThreshold: "Active threshold (W)", operationRun: "Analyze operation",
  operationCount: "Complete periods", operationExcluded: "Incomplete periods", operationEnergy: "Average energy per period",
  operationDuration: "Average duration", operationIdle: "Average idle-hour power", operationActive: "Active hours",
  operationNote: "Hourly estimates only: periods must be surrounded by measured idle hours. Gaps and boundary runs are excluded. Multiple short cycles within an hour cannot be resolved.",
  catalogTitle: "Energy-label reference", catalogLoad: "Load references", catalogSelect: "Select exact model", catalogCycles: "Confirmed comparable cycles in last 7 days", catalogCompare: "Compare with label", catalogApply: "Apply as weekly reference", catalogExpected: "Expected weekly energy", catalogDifference: "Difference from label", catalogNote: "Supplier declarations under standardized tests, not independent measurements. Confirm the model, programme and actual cycle count. Weekly device energy can include standby. Do not compare unlike capacities or programmes.",
  profileLoad: "Load profile", profileSave: "Save profile", profileDelete: "Delete profile",
  profileSource: "Reference source (user supplied)", profileUnit: "Reference unit", profileMissing: "No saved profile",
  profileSaved: "Profile saved", profileDeleted: "Profile deleted", profileError: "Profile operation failed",
  adaptiveTitle: "Adaptive forecast", adaptiveModel: "Selected model", adaptiveTotal: "Alternative next 7 days",
  adaptiveDays: "Independent test days", adaptiveError: "Adaptive MAE/day", baselineError: "Baseline MAE/day",
  mean: "Weekday average", recent_weighted: "Recent-weighted average", last_week: "Last week",
  adaptiveNote: "Selection uses week 3, evaluation uses week 4. The standard forecast remains unchanged. Errors are compared on the same available days.",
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
  budget: "30-day cost budget", budgetDifference: "Difference from budget",
  quantity: "Weekly reference quantity", normalized: "Per reference unit",
  planTitle: "Energy planning", mode: "Scenario", schedule: "Operating window",
  economics: "Investment scenario", tariffs: "Tariff comparison", emissions: "CO₂ calculation",
  loadForecast: "Load sensor forecasts", priceEntity: "Price sensor", priceAttribute: "Price attribute", priceUnit: "Price unit: currency or cent",
  surplusEntity: "PV surplus sensor (optional)", surplusAttribute: "Surplus attribute", surplusUnit: "Surplus unit: kWh or Wh", forecastHours: "Forecast hours",
  forecastNote: "Use a sensor attribute mapping ISO timestamps to numeric hourly values. Select actual forecast surplus, not total PV generation. Loading replaces the planning inputs.",
  nativePV: "Assumed base load for native PV forecast (W, optional)", nativePVNote: "Without a surplus sensor, enter a base load to use configured PV forecasts. This estimates surplus after a constant load, excluding batteries and the planned device.",
  forecastLoaded: "Available forecast hours", calculate: "Calculate", priceList: "Hourly prices (currency/kWh)", surplusList: "Hourly PV surplus (kWh)",
  energyList: "Hourly grid import (kWh)", intensityList: "Hourly CO₂ factors (kg/kWh)",
  duration: "Duration (hours)", energyInput: "Energy (kWh)", feedIn: "Feed-in price",
  referenceStart: "Reference start (hour offset)", start: "First hour (ISO date/time)",
  investment: "Investment", grants: "Grants", annualSaving: "Annual saving", annualCost: "Annual costs",
  growth: "Saving growth (%)", degradation: "Degradation (%)", discount: "Discount rate (%)",
  years: "Years", replacementYear: "Replacement year", replacementCost: "Replacement cost",
  fixedPrice: "Fixed price/kWh", dynamicFee: "Dynamic standing charge", fixedFee: "Fixed standing charge",
  best: "Best window", referenceCost: "Reference cost", plannedCost: "Expected costs",
  grid: "Grid energy", solar: "Solar energy", plannedSaving: "Difference to reference",
  validWindows: "Valid windows", noWindow: "No complete operating window",
  nominal: "Nominal balance", discounted: "Discounted balance", payback: "Payback (years)",
  discountedPayback: "Discounted payback (years)", dynamic: "Dynamic tariff", fixed: "Fixed tariff",
  carbon: "Operational CO₂", planNote: "Supply consecutive hourly values separated by commas or newlines (decimal point). Blank slots are unknown. All scenarios are read-only; no devices are controlled.",
  invalid: "Check the entered values and time range.",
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
  batteryTitle: "Batteriespeicherbilanz", batteryRun: "Speicher analysieren", batteryCapacity: "Nutzbare Kapazität (kWh)", batteryStartSoc: "Ladezustand zu Beginn (%)", batteryEndSoc: "Ladezustand am Ende (%)", batterySaving: "Nettoersparnis in 28 Tagen", batteryInvestment: "Investition", batteryAnnualCost: "Jährliche Wartungskosten", batteryMatched: "Gemeinsame vollständige Tage", batteryBalance: "Ladung minus Entladung", batteryThroughput: "Energieumsatz", batteryCycles: "Äquivalente Entladezyklen", batteryAnnualCycles: "Jährliches Zyklen-Szenario", batteryDelta: "Geschätzte Speicherenergieänderung", batteryLoss: "Geschätzte Energieverluste", batteryEfficiency: "Wirkungsgrad bei gleichem Ladezustand", batteryAnnualSaving: "Jährliches Nettoersparnis-Szenario", batteryPayback: "Einfache Amortisation (Jahre)", batterySavingUnit: "Ersparnis je entladener kWh", batteryNote: "Nur gemeinsame vollständige Tage. Kapazität und Ladezustände sind eigene Angaben. Verluste benötigen vollständige Daten und die Speicheränderung; Wirkungsgrad benötigt gleiche Ladezustände. Jahresszenarien setzen unveränderte Raten voraus. Ersparnis wird separat angegeben und nicht aus Energieumsatz abgeleitet.",
  weatherTitle: "Wetterabhängige Heizprognose", weatherSensor: "Außentemperatursensor", weatherEntity: "Wetter-Entität mit Stundenprognose", weatherBase: "Heizgrenze (°C)", weatherRun: "Wetterprognose berechnen", weatherTrain: "Trainingstage", weatherTest: "Testtage", weatherSlope: "Bedarf je Heizgradtag", weatherBaseLoad: "Geschätzter täglicher Grundbedarf", weatherNoModel: "Kein identifizierbares Heizmodell", weatherExtrapolated: "Tage außerhalb des Trainingsbereichs", weatherNote: "Benötigt vollständige UTC-Tage mit Energie- und stündlichen Temperaturwerten. Heute kann unvollständig sein. Testfehler mit konstantem Bedarf vergleichen; Extrapolation ist unsicher. Keine Gerätesteuerung.",
  operationTitle: "Betriebsphasen", operationThreshold: "Aktiv-Schwelle (W)", operationRun: "Betrieb analysieren",
  operationCount: "Vollständige Phasen", operationExcluded: "Unvollständige Phasen", operationEnergy: "Mittlere Energie je Phase",
  operationDuration: "Mittlere Dauer", operationIdle: "Mittlere Leistung in Ruhe-Stunden", operationActive: "Aktive Stunden",
  operationNote: "Stündliche Schätzung: Phasen müssen von gemessenen Ruhe-Stunden begrenzt sein. Lücken und Randphasen werden ausgeschlossen. Mehrere kurze Zyklen in einer Stunde sind nicht unterscheidbar.",
  catalogTitle: "Energielabel-Referenz", catalogLoad: "Referenzen laden", catalogSelect: "Exaktes Modell auswählen", catalogCycles: "Bestätigte vergleichbare Zyklen in den letzten 7 Tagen", catalogCompare: "Mit Energielabel vergleichen", catalogApply: "Als Wochenreferenz übernehmen", catalogExpected: "Erwarteter Wochenverbrauch", catalogDifference: "Abweichung zum Label", catalogNote: "Herstellerangaben unter standardisierten Prüfbedingungen, keine unabhängigen Messungen. Modell, Programm und tatsächliche Zyklenzahl bestätigen. Wochenverbrauch kann Standby enthalten. Unterschiedliche Kapazitäten und Programme nicht gleichsetzen.",
  profileLoad: "Profil laden", profileSave: "Profil speichern", profileDelete: "Profil löschen",
  profileSource: "Referenzquelle (eigene Angabe)", profileUnit: "Bezugseinheit", profileMissing: "Kein gespeichertes Profil",
  profileSaved: "Profil gespeichert", profileDeleted: "Profil gelöscht", profileError: "Profilaktion fehlgeschlagen",
  adaptiveTitle: "Adaptive Prognose", adaptiveModel: "Gewähltes Modell", adaptiveTotal: "Alternative nächste 7 Tage",
  adaptiveDays: "Unabhängige Testtage", adaptiveError: "Adaptiver MAE/Tag", baselineError: "Basis-MAE/Tag",
  mean: "Wochentagsmittel", recent_weighted: "Gewichtetes Mittel", last_week: "Letzte Woche",
  adaptiveNote: "Die Auswahl nutzt Woche 3, der Test Woche 4. Die Standardprognose bleibt unverändert. Fehler werden an denselben verfügbaren Tagen verglichen.",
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
  budget: "30-Tage-Kostenbudget", budgetDifference: "Abweichung zum Budget",
  quantity: "Wöchentliche Bezugsmenge", normalized: "Je Bezugseinheit",
  planTitle: "Energieplanung", mode: "Szenario", schedule: "Betriebszeit",
  economics: "Investitionsszenario", tariffs: "Tarifvergleich", emissions: "CO₂-Berechnung",
  loadForecast: "Sensorprognosen laden", priceEntity: "Strompreissensor", priceAttribute: "Preis-Attribut", priceUnit: "Preiseinheit: currency oder cent",
  surplusEntity: "PV-Überschusssensor (optional)", surplusAttribute: "Überschuss-Attribut", surplusUnit: "Überschusseinheit: kWh oder Wh", forecastHours: "Prognosestunden",
  forecastNote: "Sensorattribut mit ISO-Zeitstempeln und numerischen Stundenwerten verwenden. Tatsächlichen prognostizierten Überschuss wählen, nicht gesamte PV-Erzeugung. Das Laden ersetzt die Planungseingaben.",
  nativePV: "Angenommene Grundlast für native PV-Prognose (W, optional)", nativePVNote: "Ohne Überschusssensor kann eine Grundlast angegeben werden, um hinterlegte PV-Prognosen zu nutzen. Der geschätzte Überschuss berücksichtigt eine konstante Last, ohne Batteriespeicher und das geplante Gerät.",
  forecastLoaded: "Verfügbare Prognosestunden", calculate: "Berechnen", priceList: "Stundenpreise (Währung/kWh)", surplusList: "Stündlicher PV-Überschuss (kWh)",
  energyList: "Stündlicher Netzbezug (kWh)", intensityList: "Stündliche CO₂-Faktoren (kg/kWh)",
  duration: "Dauer (Stunden)", energyInput: "Energie (kWh)", feedIn: "Einspeisevergütung je kWh",
  referenceStart: "Vergleichsstart (Stundenoffset)", start: "Erste Stunde (ISO-Datum/Uhrzeit)",
  investment: "Investition", grants: "Förderungen", annualSaving: "Jährliche Ersparnis", annualCost: "Jährliche Kosten",
  growth: "Wachstum der Ersparnis (%)", degradation: "Alterung (%)", discount: "Abzinsung (%)",
  years: "Jahre", replacementYear: "Ersatzjahr", replacementCost: "Ersatzkosten",
  fixedPrice: "Festpreis/kWh", dynamicFee: "Dynamischer Grundpreis", fixedFee: "Fester Grundpreis",
  best: "Günstigstes Zeitfenster", referenceCost: "Vergleichskosten", plannedCost: "Erwartete Kosten",
  grid: "Netzbezug", solar: "PV-Strom", plannedSaving: "Abweichung zum Vergleich",
  validWindows: "Gültige Zeitfenster", noWindow: "Kein vollständiges Zeitfenster",
  nominal: "Nominale Bilanz", discounted: "Abgezinste Bilanz", payback: "Amortisation (Jahre)",
  discountedPayback: "Abgezinste Amortisation (Jahre)", dynamic: "Dynamischer Tarif", fixed: "Festtarif",
  carbon: "Betriebsbedingtes CO₂", planNote: "Aufeinanderfolgende Stundenwerte mit Komma oder Zeilenumbruch trennen (Dezimalpunkt). Leere Werte sind unbekannt. Alle Szenarien sind lesend; keine Geräte werden gesteuert.",
  invalid: "Eingaben und Zeitraum prüfen.",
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

export function parseSeries(value) {
  if (!value.trim()) return [];
  return value.split(/[,\n]/).map((part) => {
    const text = part.trim();
    if (!text || text === "null") return null;
    const number = Number(text);
    if (!Number.isFinite(number)) throw new Error("Invalid numeric value");
    return number;
  });
}

export function alignTemperature(rows, start, count, timestampKey, valueKey, unit) {
  if (!["°C", "°F"].includes(unit)) throw new Error("Unsupported temperature unit");
  const values = Array(count).fill(null);
  const seen = new Set();
  const first = Date.parse(start);
  for (const row of rows) {
    const raw = row[timestampKey];
    const time = typeof raw === "number" ? raw : Date.parse(raw);
    const index = (time - first) / 3600000;
    if (!Number.isInteger(index) || index < 0 || index >= count) continue;
    if (seen.has(index)) { values[index] = null; continue; }
    seen.add(index);
    const value = row[valueKey];
    if (typeof value !== "number" || !Number.isFinite(value)) continue;
    values[index] = unit === "°F" ? (value - 32) * 5 / 9 : value;
  }
  return values;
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
      this._budget = "";
      this._quantity = "";
      this._quantityUnit = "";
      this._profileSource = "";
      this._profileMessage = "";
      this._operationThreshold = "100";
      this._weatherSensor = ""; this._weatherEntity = ""; this._weatherBase = "18";
      this._batteryInputs = {};
      this._catalog = []; this._catalogId = ""; this._catalogCycles = "";
      this._generation = 0;
      this._status = "loading";
    }

    static getStubConfig() { return { area: "household", figure: "energy" }; }

    setConfig(config) {
      this._config = { ...config };
      this._catalogId = ""; this._catalogCycles = ""; this._catalogComparison = undefined;
      this._area = config.area || "household";
      this._figure = config.figure || "energy";
      this._reference = config.reference == null ? "" : String(config.reference);
      this._budget = config.budget == null ? "" : String(config.budget);
      this._quantity = config.quantity == null ? "" : String(config.quantity);
      this._quantityUnit = config.quantity_unit || "";
      this._profileSource = config.reference_source || "";
      this._weatherSensor = config.temperature_sensor || "";
      this._weatherEntity = config.weather_entity || "";
      this._weatherBase = String(config.heating_base_c ?? 18);
      this._batteryInputs = Object.fromEntries(["capacity_kwh", "start_soc", "end_soc", "period_saving", "investment", "annual_cost"].map((key) => [key, config["battery_" + key] == null ? "" : String(config["battery_" + key])]));
      this._battery = undefined; this._batteryError = false;
      this._weather = undefined;
      this._profileMessage = "";
      this._result = undefined;
      this._operation = undefined;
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
      this._operation = undefined;
      this._weather = undefined;
      this._weatherError = false;
      this._battery = undefined; this._batteryError = false;
      this._catalogComparison = undefined; this._catalogError = false;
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
        if (this._budget.trim() && ["cost", "import_cost"].includes(this._figure)) request.budget = this._budget.trim();
        if (this._quantity.trim()) request.quantity = this._quantity.trim();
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

    async _referenceCatalog(compare = false) {
      if (!this._hass || this._busy || this._figure !== "energy") return;
      const generation = ++this._generation;
      this._busy = true; this._catalogComparison = undefined; this._catalogError = false; this._render();
      try {
        const payload = compare ? {
          id: this._catalogId, cycles: Number(this._catalogCycles), observed: this._result?.recent_week ?? null,
        } : {};
        const response = await this._hass.callWS({
          type: DOMAIN + "/decision", mode: compare ? "compare_reference" : "reference_catalog", payload: JSON.stringify(payload),
        });
        if (generation !== this._generation) return;
        if (compare) this._catalogComparison = response.result;
        else this._catalog = response.result.references;
      } catch {
        if (generation === this._generation) this._catalogError = true;
      } finally {
        if (generation === this._generation) { this._busy = false; this._render(); }
      }
    }

    async _analyzeBattery() {
      if (!this._hass || this._busy || this._area !== "battery") return;
      const generation = ++this._generation;
      this._busy = true; this._battery = undefined; this._batteryError = false; this._render();
      try {
        const [charge, discharge] = await Promise.all(["charge", "discharge"].map((figure) =>
          this._hass.callWS({ type: DOMAIN + "/analytics", area: "battery", figure })
        ));
        if (generation !== this._generation) return;
        if (charge.history_start !== discharge.history_start || charge.forecast_start !== discharge.forecast_start)
          throw new Error("Different observation periods");
        const payload = { charge: charge.daily_history, discharge: discharge.daily_history };
        for (const [key, text] of Object.entries(this._batteryInputs)) {
          if (!String(text).trim()) continue;
          const number = Number(text);
          if (!Number.isFinite(number)) throw new Error("Invalid battery input");
          payload[key] = number;
        }
        const response = await this._hass.callWS({
          type: DOMAIN + "/decision", mode: "battery_analysis", payload: JSON.stringify(payload),
        });
        if (generation === this._generation) this._battery = { ...response.result, currency: response.currency, start: charge.history_start, end: charge.forecast_start };
      } catch {
        if (generation === this._generation) this._batteryError = true;
      } finally {
        if (generation === this._generation) { this._busy = false; this._render(); }
      }
    }

    async _analyzeWeather() {
      if (!this._hass || !this._result || this._busy) return;
      const generation = ++this._generation;
      const history = this._result;
      this._busy = true; this._weather = undefined; this._weatherError = false; this._render();
      try {
        const sensor = this._weatherSensor.trim();
        const weather = this._weatherEntity.trim();
        const sensorState = this._hass.states[sensor];
        const weatherState = this._hass.states[weather];
        if (!sensor.startsWith("sensor.") || sensorState?.attributes?.device_class !== "temperature" ||
            !weather.startsWith("weather.") || !weatherState) throw new Error("Select temperature and weather entities");
        const rows = await this._hass.callWS({
          type: "recorder/statistics_during_period", start_time: history.history_start,
          end_time: history.forecast_start, statistic_ids: [sensor], period: "hour",
          types: ["mean"], units: { temperature: "°C" },
        });
        if (generation !== this._generation) return;
        const response = await this._hass.callWS({
          type: "call_service", domain: "weather", service: "get_forecasts",
          target: { entity_id: weather }, service_data: { type: "hourly" }, return_response: true,
        });
        if (generation !== this._generation) return;
        const forecast = response.response?.[weather]?.forecast;
        if (!Array.isArray(forecast)) throw new Error("No hourly forecast");
        const payload = {
          demand: history.daily_history,
          past_c: alignTemperature(rows[sensor] || [], history.history_start, 672, "start", "mean", "°C"),
          future_c: alignTemperature(forecast, history.forecast_start, 168, "datetime", "temperature", weatherState.attributes.temperature_unit),
          base_c: Number(this._weatherBase),
        };
        const result = await this._hass.callWS({
          type: DOMAIN + "/decision", mode: "weather_estimate", payload: JSON.stringify(payload),
        });
        if (generation === this._generation) this._weather = result.result;
      } catch {
        if (generation === this._generation) this._weatherError = true;
      } finally {
        if (generation === this._generation) { this._busy = false; this._render(); }
      }
    }

    async _analyzeOperation() {
      if (!this._hass || this._busy) return;
      const generation = ++this._generation;
      this._busy = true;
      this._operation = undefined;
      this._operationError = false;
      this._render();
      try {
        const result = await this._hass.callWS({
          type: DOMAIN + "/operation", area: this._area, threshold: this._operationThreshold,
        });
        if (generation === this._generation) this._operation = result;
      } catch {
        if (generation === this._generation) this._operationError = true;
      } finally {
        if (generation === this._generation) { this._busy = false; this._render(); }
      }
    }

    async _profile(action) {
      if (!this._hass || this._busy) return;
      const generation = ++this._generation;
      this._busy = true;
      this._profileMessage = "";
      this._render();
      try {
        const request = { type: DOMAIN + "/profile", area: this._area, figure: this._figure, action };
        if (action === "save") request.payload = JSON.stringify({
          reference: this._reference.trim() || null,
          quantity: this._quantity.trim() || null,
          budget: this._budget.trim() || null,
          quantity_unit: this._quantityUnit,
          source: this._profileSource,
        });
        const profile = await this._hass.callWS(request);
        if (generation !== this._generation) return;
        if (action === "get") {
          if (!profile) this._profileMessage = "profileMissing";
          else {
            this._reference = profile.reference == null ? "" : String(profile.reference);
            this._quantity = profile.quantity == null ? "" : String(profile.quantity);
            this._budget = profile.budget == null ? "" : String(profile.budget);
            this._quantityUnit = profile.quantity_unit || "";
            this._profileSource = profile.source || "";
            this._busy = false;
            await this._load();
            return;
          }
        } else this._profileMessage = action === "save" ? "profileSaved" : "profileDeleted";
      } catch {
        if (generation === this._generation) this._profileMessage = "profileError";
      } finally {
        if (generation === this._generation) { this._busy = false; this._render(); }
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
        this._catalogId = ""; this._catalogCycles = ""; this._catalogComparison = undefined;
        this._reference = "";
        this._budget = "";
        this._quantity = "";
        this._quantityUnit = "";
        this._profileSource = "";
        this._profileMessage = "";
        void this._load();
      });
      const area = this._areas.find((a) => a.id === this._area);
      select(t.figure, (area?.figures || []).map((f) => [f, labelFor(f, this._area, t)]), this._figure, (figure) => {
        this._figure = figure;
        this._reference = "";
        this._budget = "";
        this._quantity = "";
        this._quantityUnit = "";
        this._profileSource = "";
        this._profileMessage = "";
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
      const numeric = (name, value, setter) => {
        const label = el("label", name);
        const input = el("input");
        input.type = "number"; input.step = "any"; input.min = "0";
        input.value = value; input.disabled = this._busy;
        input.addEventListener("input", () => setter(input.value));
        label.append(input); controls.append(label);
      };
      if (["cost", "import_cost"].includes(this._figure))
        numeric(t.budget, this._budget, (v) => { this._budget = v; });
      if (["energy", "cost", "heat", "saving", "export", "distance", "charge", "discharge", "import_cost", "battery_saving"].includes(this._figure))
        numeric(t.quantity, this._quantity, (v) => { this._quantity = v; });
      const textInput = (name, value, limit, setter) => {
        const label = el("label", name);
        const input = el("input"); input.type = "text"; input.maxLength = limit;
        input.value = value; input.disabled = this._busy;
        input.addEventListener("input", () => setter(input.value));
        label.append(input); controls.append(label);
      };
      textInput(t.profileSource, this._profileSource, 500, (v) => { this._profileSource = v; });
      textInput(t.profileUnit, this._quantityUnit, 40, (v) => { this._quantityUnit = v; });
      if (area?.kind === "device") numeric(t.operationThreshold, this._operationThreshold, (v) => { this._operationThreshold = v; });
      const heating = ["energy", "heat"].includes(this._figure) && !["solar", "grid", "wallbox", "battery"].includes(this._area);
      if (heating) {
        textInput(t.weatherSensor, this._weatherSensor, 255, (v) => { this._weatherSensor = v; });
        textInput(t.weatherEntity, this._weatherEntity, 255, (v) => { this._weatherEntity = v; });
        numeric(t.weatherBase, this._weatherBase, (v) => { this._weatherBase = v; });
      }
      if (this._area === "battery") {
        for (const [key, label] of [["capacity_kwh", "batteryCapacity"], ["start_soc", "batteryStartSoc"], ["end_soc", "batteryEndSoc"], ["period_saving", "batterySaving"], ["investment", "batteryInvestment"], ["annual_cost", "batteryAnnualCost"]]) {
          numeric(t[label], this._batteryInputs[key] || "", (v) => { this._batteryInputs[key] = v; });
        }
      }
      body.append(controls);
      const actions = el("div", undefined, "actions");
      const refresh = el("button", t.refresh);
      refresh.disabled = this._busy;
      refresh.addEventListener("click", () => void this._load(true));
      actions.append(refresh);
      if (this._area === "battery") {
        const button = el("button", t.batteryRun); button.disabled = this._busy;
        button.addEventListener("click", () => void this._analyzeBattery()); actions.append(button);
      }
      if (heating && this._result) {
        const button = el("button", t.weatherRun); button.disabled = this._busy;
        button.addEventListener("click", () => void this._analyzeWeather()); actions.append(button);
      }
      if (area?.kind === "device") {
        const operation = el("button", t.operationRun);
        operation.disabled = this._busy;
        operation.addEventListener("click", () => void this._analyzeOperation());
        actions.append(operation);
      }
      if (area) {
        const profileButton = (key, action) => {
          const button = el("button", t[key]); button.disabled = this._busy;
          button.addEventListener("click", () => void this._profile(action));
          actions.append(button);
        };
        profileButton("profileLoad", "get");
        if (this._hass?.user?.is_admin) {
          profileButton("profileSave", "save"); profileButton("profileDelete", "delete");
        }
      }
      if (this._result) {
        const download = el("button", t.export);
        download.addEventListener("click", () => this._download());
        actions.append(download);
      }
      body.append(actions);
      if (area?.kind === "device" && this._figure === "energy") {
        body.append(el("h3", t.catalogTitle), el("p", t.catalogNote));
        const load = el("button", t.catalogLoad); load.disabled = this._busy;
        load.addEventListener("click", () => void this._referenceCatalog()); body.append(load);
        if (this._catalog.length) {
          const label = el("label", t.catalogSelect);
          const select = el("select");
          const empty = el("option", "—"); empty.value = ""; select.append(empty);
          for (const reference of this._catalog) {
            const option = el("option", reference.brand + " " + reference.model + " · " + reference.capacity);
            option.value = reference.id; select.append(option);
          }
          select.value = this._catalogId; select.disabled = this._busy;
          select.addEventListener("change", () => { this._catalogId = select.value; this._catalogCycles = ""; this._catalogComparison = undefined; this._render(); });
          label.append(select); body.append(label);
          const chosen = this._catalog.find((item) => item.id === this._catalogId);
          if (chosen) {
            const source = el("a", "EPREL " + chosen.id + " · " + chosen.checked);
            source.href = chosen.source; source.target = "_blank"; source.rel = "noopener noreferrer";
            body.append(el("p", chosen.value + (chosen.basis === "annual_kwh" ? " kWh/a" : " kWh/cycle") + " · " + chosen.basis + " · " + chosen.energy_class), source);
            if (chosen.basis !== "annual_kwh") {
              const cycleLabel = el("label", t.catalogCycles);
              const cycles = el("input"); cycles.type = "number"; cycles.min = "1"; cycles.step = "1";
              cycles.value = this._catalogCycles; cycles.disabled = this._busy;
              cycles.addEventListener("input", () => { this._catalogCycles = cycles.value; this._catalogComparison = undefined; });
              cycleLabel.append(cycles); body.append(cycleLabel);
            }
            const compare = el("button", t.catalogCompare); compare.disabled = this._busy || !this._result;
            compare.addEventListener("click", () => void this._referenceCatalog(true)); body.append(compare);
          }
        }
        if (this._catalogError) body.append(el("p", t.error));
        if (this._catalogComparison) {
          const comparison = this._catalogComparison;
          body.append(el("p", t.catalogExpected + ": " + format(comparison.expected_week_kwh, "kWh")));
          body.append(el("p", t.catalogDifference + ": " + format(comparison.difference_kwh, "kWh") + " (" + format(comparison.difference_percent, "%") + ")"));
          const apply = el("button", t.catalogApply); apply.disabled = this._busy;
          apply.addEventListener("click", () => {
            if (this._catalogComparison !== comparison) { this._render(); return; }
            this._reference = String(comparison.expected_week_kwh);
            this._quantity = ""; this._quantityUnit = "";
            this._profileSource = "EPREL " + comparison.reference.id + " · " + comparison.reference.model + " · " + comparison.reference.source;
            void this._load();
          }); body.append(apply);
        }
      }
      if (this._profileMessage) {
        const status = el("p", t[this._profileMessage]); status.setAttribute("role", "status"); body.append(status);
      }
      if (this._status) {
        const status = el("div", t[this._status] || t.error, "status");
        status.setAttribute("role", "status");
        body.append(status);
      }
      if (area?.kind === "device" && this._operationError) body.append(el("p", t.error));
      if (area?.kind === "device" && this._operation) {
        const operation = this._operation;
        body.append(el("h3", t.operationTitle));
        const stats = el("div", undefined, "stats");
        for (const [label, value, unit] of [
          [t.operationCount, operation.periods.length, ""],
          [t.operationExcluded, operation.excluded_periods, ""],
          [t.operationEnergy, operation.average_energy_kwh, "kWh"],
          [t.operationDuration, operation.average_duration_hours, "h"],
          [t.operationIdle, operation.idle_average_watts, "W"],
          [t.operationActive, operation.active_hours, "h"],
          [t.coverage, operation.valid_hours / operation.hours * 100, "%"],
        ]) {
          const item = el("div", undefined, "stat");
          item.append(el("span", label), el("strong", format(value, unit)));
          stats.append(item);
        }
        body.append(stats, el("p", t.operationNote));
      }
      if (this._area === "battery" && this._batteryError) body.append(el("p", t.error));
      if (this._area === "battery" && this._battery) {
        const battery = this._battery;
        body.append(el("h3", t.batteryTitle), el("p", utcDay(battery.start, 0) + " – " + utcDay(battery.end, -1) + " (UTC)"));
        const stats = el("div", undefined, "stats");
        for (const [label, value, unit] of [
          [t.batteryMatched, battery.matched_days, "/ 28"], [t.coverage, battery.coverage_percent, "%"],
          [t.charge, battery.charge_kwh, "kWh"], [t.discharge, battery.discharge_kwh, "kWh"],
          [t.batteryThroughput, battery.throughput_kwh, "kWh"], [t.batteryBalance, battery.balance_kwh, "kWh"],
          [t.batteryCycles, battery.equivalent_cycles, ""], [t.batteryAnnualCycles, battery.annual_cycle_scenario, ""],
          [t.battery_throughput_ratio, battery.discharge_charge_percent, "%"],
          [t.batteryDelta, battery.stored_delta_kwh, "kWh"], [t.batteryLoss, battery.estimated_loss_kwh, "kWh"],
          [t.batteryEfficiency, battery.balanced_efficiency_percent, "%"],
          [t.batteryAnnualSaving, battery.annual_net_saving, battery.currency],
          [t.batteryPayback, battery.simple_payback_years, ""], [t.batterySavingUnit, battery.saving_per_discharged_kwh, battery.currency + "/kWh"],
        ]) {
          const item = el("div", undefined, "stat");
          item.append(el("span", label), el("strong", format(value, unit))); stats.append(item);
        }
        body.append(stats, el("p", t.batteryNote));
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
        if (result.quantity != null) stat(t.normalized, result.normalized_week, unit + "/" + (this._quantityUnit || (language(this._hass).startsWith("de") ? "Einheit" : "unit")));
        if (result.reference != null) stat(t.difference, result.reference_difference, result.quantity != null ? "" : unit);
        if (result.budget != null) stat(t.budgetDifference, result.budget_difference);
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
        if (heating && this._weatherError) body.append(el("p", t.error));
        if (heating && this._weather) {
          const weather = this._weather;
          body.append(el("h3", t.weatherTitle));
          if (!weather.model) body.append(el("p", t.weatherNoModel));
          const summary = el("div", undefined, "stats");
          const item = (name, value, suffix = "") => {
            const node = el("div", undefined, "stat");
            node.append(el("span", name), el("strong", format(value, suffix))); summary.append(node);
          };
          item(t.weatherTrain, weather.train_days, "/ 21"); item(t.weatherTest, weather.test_days, "/ 7");
          item(t.mae, weather.test_mae, unit); item(t.baselineError, weather.baseline_mae, unit);
          item(t.weatherSlope, weather.model?.kwh_per_degree_day, "kWh");
          item(t.weatherBaseLoad, weather.model?.base_kwh, "kWh");
          item(t.future, weather.total, unit); item(t.weatherExtrapolated, weather.extrapolated_days.length);
          for (let day = 0; day < weather.daily.length; day++) item(utcDay(result.forecast_start, day), weather.daily[day], unit);
          body.append(summary, el("p", t.weatherNote));
        }
        if (result.adaptive) {
          const adaptive = result.adaptive;
          body.append(el("h3", t.adaptiveTitle));
          const summary = el("div", undefined, "stats");
          const item = (name, value) => {
            const node = el("div", undefined, "stat");
            node.append(el("span", name), el("strong", value));
            summary.append(node);
          };
          item(t.adaptiveModel, t[adaptive.model] || adaptive.model);
          item(t.adaptiveTotal, format(adaptive.total, unit));
          item(t.adaptiveDays, format(adaptive.test_days, "/ 7"));
          item(t.adaptiveError, format(adaptive.test_mae, unit));
          item(t.baselineError, format(adaptive.baseline_test_mae, unit));
          body.append(summary, el("p", t.adaptiveNote));
        }
        if (result.coverage_percent < 100 || result.next_week_total == null) body.append(el("p", t.gaps));
      }
      card.append(body);
      root.replaceChildren(style, card);
    }
  }

  class PlanningCard extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({ mode: "open" });
      this._mode = "schedule";
      this._values = {
        prices: "", surplus: "", energy: "1", duration: "1", feed_in: "0",
        reference_start: "0", start: "", investment: "", grants: "0",
        annual_saving: "", annual_cost: "0", growth_pct: "0", degradation_pct: "0",
        discount_pct: "0", years: "25", replacement_year: "0", replacement_cost: "0",
        energy_list: "", fixed_price: "", fixed_fee: "0", dynamic_fee: "0", intensity: "",
        price_entity: "", price_attribute: "forecast", price_unit: "currency",
        surplus_entity: "", surplus_attribute: "forecast", surplus_unit: "kWh", forecast_hours: "48", base_load: "",
      };
      this._generation = 0;
    }
    static getStubConfig() { return { mode: "schedule" }; }
    setConfig(config) {
      this._config = { ...config };
      this._mode = ["schedule", "economics", "tariffs", "emissions"].includes(config.mode) ? config.mode : "schedule";
      for (const key of Object.keys(this._values)) {
        if (config[key] != null) this._values[key] = Array.isArray(config[key]) ? config[key].join(",") : String(config[key]);
      }
      this._result = undefined;
      this._error = false;
      this._render();
    }
    set hass(value) {
      const changed = language(this._hass) !== language(value);
      this._hass = value;
      if (changed || !this.shadowRoot.firstChild) this._render();
    }
    connectedCallback() { this._render(); }
    disconnectedCallback() { this._generation++; this._busy = false; }
    getCardSize() { return 7; }

    async _loadForecast() {
      if (!this._hass || this._busy) return;
      const generation = ++this._generation;
      const v = this._values;
      this._busy = true; this._error = false; this._result = undefined; this._forecastInfo = undefined; this._render();
      try {
        const attribute = (entity, name) => {
          const value = this._hass.states[entity.trim()]?.attributes?.[name.trim()];
          if (!value || typeof value !== "object" || Array.isArray(value)) throw new Error("Missing forecast mapping");
          return value;
        };
        const start = new Date(Math.ceil(Date.now() / 3600000) * 3600000).toISOString();
        const payload = {
          start, hours: Number(v.forecast_hours), prices: attribute(v.price_entity, v.price_attribute),
          price_unit: v.price_unit.trim(), surplus_unit: v.surplus_unit.trim(),
        };
        if (v.surplus_entity.trim()) payload.surplus = attribute(v.surplus_entity, v.surplus_attribute);
        else if (v.base_load.trim()) {
          const estimate = await this._hass.callWS({
            type: DOMAIN + "/pv_forecast", start, hours: v.forecast_hours, base_load: v.base_load,
          });
          if (generation !== this._generation) return;
          payload.surplus = estimate.surplus;
          payload.surplus_unit = "kWh";
        }
        const response = await this._hass.callWS({
          type: DOMAIN + "/decision", mode: "forecast_inputs", payload: JSON.stringify(payload),
        });
        if (generation !== this._generation) return;
        const result = response.result;
        v.start = result.start;
        v.prices = result.prices.map((value) => value ?? "").join(",");
        v.surplus = result.surplus ? result.surplus.map((value) => value ?? "").join(",") : "";
        v.reference_start = "0";
        this._forecastInfo = result.price_hours + "/" + result.prices.length +
          (result.surplus ? " · PV " + result.surplus_hours + "/" + result.surplus.length : "");
      } catch {
        if (generation === this._generation) this._error = true;
      } finally {
        if (generation === this._generation) { this._busy = false; this._render(); }
      }
    }

    async _calculate() {
      const generation = ++this._generation;
      const v = this._values;
      this._busy = true; this._error = false; this._result = undefined; this._render();
      try {
        const num = (key) => {
          if (!String(v[key]).trim()) throw new Error("Missing input");
          const value = Number(v[key]);
          if (!Number.isFinite(value)) throw new Error("Invalid input");
          return value;
        };
        let payload;
        if (this._mode === "schedule") {
          payload = { prices: parseSeries(v.prices), duration: num("duration"), energy: num("energy"),
            feed_in: num("feed_in"), reference_start: num("reference_start") };
          if (v.surplus.trim()) payload.surplus = parseSeries(v.surplus);
          if (v.start.trim() && (!/T.*(?:Z|[+-]\d\d:\d\d)$/.test(v.start) || !Number.isFinite(Date.parse(v.start))))
            throw new Error("Invalid offset-aware time");
        } else if (this._mode === "economics") {
          payload = Object.fromEntries(["investment", "grants", "annual_saving", "annual_cost", "growth_pct", "degradation_pct", "discount_pct", "years", "replacement_year", "replacement_cost"].map((key) => [key, num(key)]));
        } else if (this._mode === "tariffs") {
          payload = { energy: parseSeries(v.energy_list), prices: parseSeries(v.prices), fixed_price: num("fixed_price"),
            fixed_fee: num("fixed_fee"), dynamic_fee: num("dynamic_fee") };
        } else {
          payload = { energy: parseSeries(v.energy_list), intensity: parseSeries(v.intensity) };
        }
        const response = await this._hass.callWS({ type: DOMAIN + "/decision", mode: this._mode, payload: JSON.stringify(payload) });
        if (generation === this._generation) this._result = response;
      } catch {
        if (generation === this._generation) this._error = true;
      } finally {
        if (generation === this._generation) { this._busy = false; this._render(); }
      }
    }

    _render() {
      const t = texts(this._hass);
      const style = el("style");
      style.textContent = ":host{display:block}.body{padding:16px}.fields{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:10px}label{display:grid;gap:4px;font-size:13px;color:var(--secondary-text-color)}input,textarea,select,button{box-sizing:border-box;font:inherit;min-width:0;padding:8px;border:1px solid var(--divider-color);border-radius:6px;color:var(--primary-text-color);background:var(--card-background-color)}textarea{min-height:80px;resize:vertical}.wide{grid-column:1/-1}button{margin:12px 0;color:var(--primary-color);cursor:pointer}dl{display:grid;grid-template-columns:1fr auto;gap:8px}dt,dd{margin:0;padding:6px 0;border-bottom:1px solid var(--divider-color)}dd{text-align:end;font-weight:500}p{font-size:13px;color:var(--secondary-text-color)}";
      const card = el("ha-card");
      card.setAttribute("header", t.planTitle);
      const body = el("div", undefined, "body");
      const modeLabel = el("label", t.mode);
      const mode = el("select");
      for (const key of ["schedule", "economics", "tariffs", "emissions"]) {
        const option = el("option", t[key]); option.value = key; mode.append(option);
      }
      mode.value = this._mode; mode.disabled = this._busy;
      mode.addEventListener("change", () => {
        this._mode = mode.value; this._result = undefined; this._error = false; this._render();
      });
      modeLabel.append(mode); body.append(modeLabel);
      const fields = el("div", undefined, "fields");
      const field = (key, title, type = "number") => {
        const label = el("label", t[title], type === "textarea" ? "wide" : undefined);
        const input = el(type === "textarea" ? "textarea" : "input");
        if (type !== "textarea") { input.type = type; if (type === "number") input.step = "any"; }
        input.value = this._values[key]; input.disabled = this._busy;
        input.addEventListener("input", () => { this._values[key] = input.value; });
        label.append(input); fields.append(label);
      };
      if (this._mode === "schedule") {
        field("price_entity", "priceEntity", "text"); field("price_attribute", "priceAttribute", "text");
        field("price_unit", "priceUnit", "text"); field("forecast_hours", "forecastHours");
        field("surplus_entity", "surplusEntity", "text"); field("surplus_attribute", "surplusAttribute", "text");
        field("surplus_unit", "surplusUnit", "text"); field("base_load", "nativePV");
        field("prices", "priceList", "textarea"); field("surplus", "surplusList", "textarea");
        field("start", "start", "text"); field("duration", "duration"); field("energy", "energyInput");
        field("feed_in", "feedIn"); field("reference_start", "referenceStart");
      } else if (this._mode === "economics") {
        for (const [key, title] of [["investment","investment"],["grants","grants"],["annual_saving","annualSaving"],["annual_cost","annualCost"],["growth_pct","growth"],["degradation_pct","degradation"],["discount_pct","discount"],["years","years"],["replacement_year","replacementYear"],["replacement_cost","replacementCost"]]) field(key, title);
      } else {
        field("energy_list", "energyList", "textarea");
        if (this._mode === "tariffs") {
          field("prices", "priceList", "textarea"); field("fixed_price", "fixedPrice");
          field("dynamic_fee", "dynamicFee"); field("fixed_fee", "fixedFee");
        } else field("intensity", "intensityList", "textarea");
      }
      body.append(fields, el("p", t.planNote));
      if (this._mode === "schedule") {
        body.append(el("p", t.forecastNote), el("p", t.nativePVNote));
        const load = el("button", t.loadForecast);
        load.disabled = this._busy || !this._hass;
        load.addEventListener("click", () => void this._loadForecast());
        body.append(load);
        if (this._forecastInfo) body.append(el("p", t.forecastLoaded + ": " + this._forecastInfo));
      }
      const calculate = el("button", this._busy ? t.loading : t.calculate);
      calculate.disabled = this._busy || !this._hass;
      calculate.addEventListener("click", () => void this._calculate());
      body.append(calculate);
      if (this._error) {
        const message = el("p", t.invalid); message.setAttribute("role", "alert"); body.append(message);
      }
      if (this._result) {
        const data = this._result.result;
        const currency = this._result.currency;
        const list = el("dl");
        const format = (value, unit = "") => typeof value === "number" && Number.isFinite(value)
          ? new Intl.NumberFormat(language(this._hass), { maximumFractionDigits: 2 }).format(value) + (unit ? " " + unit : "") : "—";
        const row = (title, value) => list.append(el("dt", t[title]), el("dd", value));
        if (this._mode === "schedule") {
          if (data.best) {
            const start = this._values.start.trim();
            const hour = (offset) => start ? new Date(Date.parse(start) + offset * 3600000).toLocaleString(language(this._hass), {timeZone: "UTC", timeZoneName: "short"}) : "+" + offset + " h";
            row("best", hour(data.best.start_hour) + " – " + hour(data.best.end_hour));
            row("plannedCost", format(data.best.cost, currency));
            row("grid", format(data.best.grid_kwh, "kWh")); row("solar", format(data.best.solar_kwh, "kWh"));
            row("referenceCost", format(data.reference?.cost, currency)); row("plannedSaving", format(data.saving, currency));
          } else body.append(el("p", t.noWindow));
          row("validWindows", format(data.valid_windows));
        } else if (this._mode === "economics") {
          row("nominal", format(data.nominal_balance.at(-1), currency));
          row("discounted", format(data.discounted_balance.at(-1), currency));
          row("payback", format(data.payback_year)); row("discountedPayback", format(data.discounted_payback_year));
        } else if (this._mode === "tariffs") {
          row("grid", format(data.energy_kwh, "kWh")); row("dynamic", format(data.dynamic_cost, currency));
          row("fixed", format(data.fixed_cost, currency)); row("plannedSaving", format(data.saving, currency));
        } else {
          row("grid", format(data.energy_kwh, "kWh")); row("carbon", format(data.emissions_kg, "kg"));
        }
        body.append(list);
      }
      card.append(body); this.shadowRoot.replaceChildren(style, card);
    }
  }

  class AnalyticsStrategy extends HTMLElement {
    static noEditor = true;
    static async generate(_config, hass) {
      const t = texts(hass);
      return {
        title: t.title,
        views: [
          { title: t.title, path: "analytics", cards: [{ type: "custom:" + CARD }] },
          { title: t.planTitle, path: "planning", cards: [{ type: "custom:" + PLAN_CARD }] },
        ],
      };
    }
  }

  const define = () => {
    if (!customElements.get(CARD)) customElements.define(CARD, AnalyticsCard);
    if (!customElements.get(PLAN_CARD)) customElements.define(PLAN_CARD, PlanningCard);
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
  if (!window.customCards.some((entry) => entry.type === PLAN_CARD)) window.customCards.push({
    type: PLAN_CARD, name: t.planTitle, description: t.planNote, preview: true, documentationURL: URL,
  });
  window.customStrategies = window.customStrategies || [];
  if (!window.customStrategies.some((entry) => entry.type === STRATEGY)) window.customStrategies.push({
    type: STRATEGY, strategyType: "dashboard", name: t.title, description: t.note, documentationURL: URL,
  });
}

function URL_GLOBAL() { return globalThis.URL; }
if (typeof window !== "undefined" && typeof HTMLElement !== "undefined") register();

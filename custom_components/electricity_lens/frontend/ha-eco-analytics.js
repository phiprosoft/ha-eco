// Dependency-free analytics card. All energy calculations are performed by HA Eco.
const DOMAIN = "electricity_lens";
const CARD = "ha-eco-analytics-card";
const PLAN_CARD = "ha-eco-planning-card";
const STRATEGY = "ha-eco-analytics";
const URL = "https://github.com/phiprosoft/ha-eco";
const EN = {
  overview: "Overview", chartTitle: "History and forecast", chartNote: "Daily values · UTC", settings: "Reference and analysis settings", diagnostics: "Data quality and details", dailyTable: "Daily values table", dataType: "Data type", valueColumn: "Value", notApplicable: "Not applicable", missingDay: "Missing data", sources: "Forecast sources", results: "Results", cashflow: "Discounted balance over time", year: "Year", planningNote: "Choose a scenario and enter its assumptions.",
  analysisSubtitle: "Compare consumption, costs and efficiency", areaNavigation: "Quick access", selectedMetric: "Selected figure", weekAhead: "Daily outlook", qualityTitle: "Data quality", fullDays: "Complete days", periodLabel: "Analysis period (UTC)", moreTools: "Specialist analyses", referenceSettings: "References and profiles", downloads: "Export data", chartScroll: "Daily history and forecast chart", forecastMissing: "No complete forecast", coverageMissing: "Coverage unavailable",
  forecastQuality: "Forecast check", forecastError: "Mean absolute daily error", forecastTestNote: "Based on {count} test days, not a guarantee of future accuracy.", forecastTestMissing: "Not enough data for a forecast check.", comparisonTitle: "Reference comparison", backtestTitle: "Forecast errors", rollingTitle: "Rolling validation", rangeTitle: "Ranges and intervals", scenariosTitle: "Rate scenarios", scenarioNote: "Extrapolation at the recent rate, not a seasonal forecast.", versusPrevious: "vs. previous week", previousValue: "Previous week", technicalDetails: "Technical forecast metrics",
  title: "HA Eco Analytics", area: "Area", figure: "Figure", reference: "Weekly reference",
  refresh: "Update", export: "Export CSV", loading: "Loading…", missing: "Not available",
  exportJson: "Export JSON", exportError: "Export unavailable: the analysis contains invalid data.",
  inputsChanged: "Inputs changed. Update or run the analysis again.",
  error: "Analysis unavailable. Check HA Eco and try again.",
  recent: "Last 7 days", previous: "Previous 7 days", future: "Next 7 days",
  recentCoverage: "{count} of 7 complete",
  change: "Change", difference: "Difference from reference", coverage: "Data coverage",
  rangeTestDays: "Range test days", rangeTestCoverage: "Within earlier range", rangeTestNote: "The final week is checked against the earlier observed range for the same weekday. At most seven days are tested; this is not a calibrated prediction interval.",
  forecastIntervalSamples: "Interval errors", intervalTestDays: "Interval test days", intervalTestCoverage: "Inside 90% interval", forecastInterval: "Empirical 90% interval", intervalAndRange: "90% band / past range", forecastIntervalNote: "This empirical band uses weekday leave-one-out errors (each observed day is left out in turn) and a finite-sample 90% quantile. It needs at least 14 usable errors; coverage is checked against the untouched final week. It is not a calibrated guarantee.", forecastIntervalUnavailable: "The empirical interval is unavailable because fewer than 14 usable weekday errors remain.",
  complete: "Complete days", accuracy: "Backtest days", mae: "MAE per day",
  rmse: "RMSE per day", bias: "Bias per day", unusual: "Days outside earlier range",
  scenario30: "30-day rate scenario", scenario365: "365-day rate scenario",
  batteryTitle: "Battery energy accounting", batteryRun: "Analyze battery", batteryCapacity: "Usable capacity (kWh)", batteryStartSoc: "SOC at period start (%)", batteryEndSoc: "SOC at period end (%)", batterySaving: "Net saving over 28 days", batteryInvestment: "Investment", batteryAnnualCost: "Annual maintenance cost", batteryMatched: "Matched complete days", batteryBalance: "Charge minus discharge", batteryThroughput: "Energy throughput", batteryCycles: "Equivalent discharge cycles", batteryAnnualCycles: "Annual cycle scenario", batteryDelta: "Estimated stored energy change", batteryLoss: "Estimated energy losses", batteryEfficiency: "Equal-SOC efficiency estimate", batteryAnnualSaving: "Annual net saving scenario", batteryPayback: "Simple payback (years)", batterySavingUnit: "Saving per discharged kWh", batteryNote: "Matched daily totals only. Capacity and boundary SOC are user assumptions. Losses require complete data and storage change; efficiency requires equal boundary SOC. Annual scenarios assume unchanged rates. Saving is supplied independently, not inferred from energy throughput.",
  weatherTitle: "Weather-dependent heating forecast", weatherSensor: "Outdoor temperature sensor", weatherEntity: "Hourly weather entity", weatherBase: "Heating base (°C)", weatherRun: "Calculate weather forecast", weatherTrain: "Test training days", weatherSelectionTrain: "Selection training days", weatherSelectionDays: "Validation days", weatherSelectionMae: "Weather validation MAE", weatherBaselineSelectionMae: "Baseline validation MAE", weatherTest: "Independent test days", weatherWindow: "Best history window", weatherSelectedWindow: "Window used for forecast", weatherWindowComparison: "History-window comparison", weatherTrainingCoverage: "Training coverage", weatherValidation: "Validation", weatherIndependentTest: "Independent test", weatherSlope: "Demand per heating degree-day", weatherBaseLoad: "Estimated daily base demand", weatherNoModel: "A weather model could not be validated. Check for complete training and validation days and varied outdoor temperatures.", weatherExtrapolated: "Days outside training range", weatherNote: "Available 28-, 90-, 180- and 365-day windows share the same validation and independent test weeks. At least five validation days must be complete, training coverage must reach 70%, and weather MAE must be no worse than the constant-demand baseline. Extrapolation is uncertain. No device control.",
  operationTitle: "Operating periods", operationThreshold: "Active threshold (W)", operationRun: "Analyze operation",
  operationCount: "Complete periods", operationExcluded: "Excluded fragments", operationEnergy: "Average energy per period",
  operationDuration: "Average duration", operationIdle: "Average idle power", operationActive: "Active hours",
  operationIdleHours: "Observed idle hours",
  operationIdleEnergy: "Observed idle energy",
  catalogSearch: "Filter by brand, model or reference ID",
  catalogIndependent: "Independent measurement",
  catalogConditions: "Test conditions",
  catalogSearchNote: "The selected model remains visible while filtering.",
  catalogSearchNone: "No models match the filter.",
  labelAnnual: "Annual label value", labelWasher: "Eco 40–60 programme, weighted loads", labelWasherDryer: "Complete wash-and-dry cycle (full and half loads)", labelDishwasher: "Eco programme, cold water", labelDryer: "Weighted drying cycle", labelCycleUnit: "kWh/cycle",
  operationIdleNote: "Idle means below the selected threshold; it can include device activity and is not necessarily avoidable standby use.",
  operationNote: "Hourly estimates only: periods must be surrounded by measured idle hours. Gaps and boundary runs are excluded. Multiple short cycles within an hour cannot be resolved.",
  operationPowerNote: "Power sensor, last 7 days: readings are weighted by time. Coverage refers to the full seven days. Gaps over 15 minutes and periods at the history boundaries are excluded. These are operating periods, not verified appliance cycles.",
  catalogTitle: "Appliance reference", catalogLoad: "Load references", catalogSelect: "Select exact model", catalogCycles: "Confirmed comparable cycles in last 7 days", catalogCompare: "Compare with reference", catalogApply: "Apply as weekly reference", catalogExpected: "Expected weekly energy", catalogDifference: "Difference from reference", catalogNote: "References identify supplier declarations or independent measurements and link their source. Confirm the model, programme and actual cycle count; test conditions may differ from your use. Washer values combine full and partial loads; dryer values are weighted per drying cycle; refrigerator annual values are evenly scaled to a week.",
  catalogMatch: "A registered manufacturer and model matched. Verify that the meter measures this appliance before comparing.", catalogNoMatch: "No unique registered model found. Select a model manually if known.",
  catalogMatchUnavailable: "Registered model lookup is unavailable. Select a model manually if known.",
  profileLoad: "Load profile", profileSave: "Save profile", profileDelete: "Delete profile",
  profileSource: "Reference source (user supplied)", profileUnit: "Reference unit", profileMissing: "No saved profile",
  profileSaved: "Profile saved", profileDeleted: "Profile deleted", profileError: "Profile operation failed",
  adaptiveTitle: "Adaptive forecast", adaptiveModel: "Selected model", adaptiveTotal: "Alternative next 7 days",
  adaptiveDays: "Independent test days", adaptiveError: "Adaptive MAE/day", baselineError: "Baseline MAE/day",
  adaptiveRmse: "Adaptive RMSE/day", baselineRmse: "Baseline RMSE/day", adaptiveBias: "Adaptive bias/day", baselineBias: "Baseline bias/day",
  weatherBiasNote: "Bias is forecast minus observed: positive means overestimation.",
  rollingTestWindows: "Walk-forward windows", rollingTestDays: "Walk-forward test days",
  rollingMae: "Walk-forward MAE/day", rollingRmse: "Walk-forward RMSE/day", rollingBias: "Walk-forward bias/day",
  rollingNote: "The standard weekday-mean baseline is tested on weeks 3 and 4 using expanding histories. Week 3 becomes training data for week 4. This short walk-forward check is not a long-term accuracy guarantee.",
  selectionDays: "Week 3 validation days", selectionScores: "Model validation scores", selectionModel: "Candidate model", selectionMae: "MAE per day",
  mean: "Weekday average", recent_weighted: "Recent-weighted average", last_week: "Last week",
  adaptiveNote: "Selection uses week 3, evaluation uses week 4. The standard forecast remains unchanged. Errors are compared on the same available days. Bias is forecast minus observed: positive means overestimation.",
  longTerm: "Compare seasonal forecast (2 years)", longTermTitle: "Long-term seasonal forecast", longTermModel: "Selected model", longTermCoverage: "History coverage", longTermValidation: "Validation weeks", longTermTest: "Independent test days", longTermMae: "Selected MAE/day", longTermBaseline: "28-day baseline MAE/day", longTermInterval: "Inside empirical 90% interval", longTermNote: "Uses 757 days: up to 52 rolling validation weeks select the model, then the final 28 days evaluate it. The empirical interval is calibrated from validation errors and checked only on that final holdout. Forecasts are estimates, not guarantees.",
  longTermUnavailableHistory: "At least 757 UTC days are needed for an independent long-term comparison.", longTermUnavailableCoverage: "There are not enough complete overlapping days to validate a long-term model. Missing readings remain missing; the forecast needs 26 complete validation weeks.",
  longTermModels: { "28_day": "28-day weekday mean", "90_day": "90-day weekday mean", "180_day": "180-day weekday mean", "365_day": "365-day weekday mean", "52_week_adjusted": "52-week adjusted" },
  date: "Date (UTC)", actual: "Observed", predicted: "Forecast", range: "Observed range",
  note: "The forecast uses the last 28 complete UTC days. The empirical band is not a guarantee, and observed weekday ranges are descriptive only. Longer scenarios assume an unchanged weekly rate.",
  tariffSavingNote: "This is the historical tariff saving from past price levels. Its rate scenario assumes the recent weekly value continues; future prices and behavior changes are not forecast.",
  gaps: "Missing statistics are not zero. Some HA Eco statistics omit unchanged hours; incomplete data can prevent a forecast.",
  gapsHours: "{missing} of {expected} hours have no usable value for this figure. Check the selected sensors in Home Assistant's statistics tools; missing values are not zero.",
  gapsNoHours: "No usable hourly values for this figure. Check its sensors in Home Assistant's statistics tools. Unchanged HA Eco statistics may omit hours.",
  gapsRatio: "No usable hourly ratios. An input may be missing or the divisor may be zero; check the selected sensors in Home Assistant's statistics tools.",
  gapsForecast: "A complete forecast needs at least two complete days for each weekday. Check the missing days in the history chart.",
  battery: "Battery", energy: "Consumption", cost: "Costs", heat: "Heat",
  cheap_saving: "Tariff saving",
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
  economics: "Investment scenario", tariffs: "Tariff comparison", emissions: "CO₂ calculation", portfolio: "Combined devices",
  portfolioDevice: "Device", portfolioTable: "Suggested and reference start times",
  portfolioStrategy: "Battery strategy", batteryImmediate: "Immediate use", batteryDeferred: "Hold for higher prices",
  portfolioDischargeTable: "Planned battery discharge", portfolioInterval: "Interval start",
  portfolioPowerLimit: "Limit for planned devices (kW, optional)", portfolioPeak: "Peak planned device power", portfolioNoFeasible: "No plan within the device power limit was found. Adjust the limit or device windows.", portfolioReferenceOver: "The reference exceeds the device power limit; a cost difference is unavailable.", portfolioPowerNote: "The limit applies to average power of the planned devices per interval. It excludes other household loads and is not an instantaneous safety limit.",
  generationEntity: "Solar generation forecast sensor", demandEntity: "Base demand forecast sensor", generationAttribute: "Generation attribute", demandAttribute: "Demand attribute", generationUnit: "Generation unit: kWh or Wh", demandUnit: "Demand unit: kWh or Wh", derivedSurplusNote: "Alternatively select both generation and base demand forecasts. They must be energy per interval; base demand excludes planned devices. Missing values remain unavailable.",
  nordpoolArea: "Nord Pool area", nordpoolConfigEntry: "Nord Pool setup (optional)", nordpoolMultiplier: "Spot price factor", nordpoolFee: "Additional price per kWh", nordpoolNote: "Choose a Nord Pool setup to request prices directly, or use a sensor containing its action response. Tomorrow's prices may be unavailable before publication. Spot prices are currency/MWh; factor applies to spot only, then the fee is added.",
  nordpoolDateLimit: "Nord Pool provides prices only through tomorrow; later intervals stay unknown.", nordpoolTomorrowUnavailable: "Tomorrow's prices are not available yet; later intervals stay unknown.",
  nordpoolConfigNone: "No loaded Nord Pool setup; a price sensor can still be used.", sensorPriceSource: "Use a price sensor",
  portfolioAdd: "Add device", portfolioRemove: "Remove device", portfolioName: "Device name", portfolioProfile: "Energy per interval (kWh)", portfolioUseStorage: "Include battery", portfolioCapacity: "Usable capacity (kWh)", portfolioInitial: "Initial stored energy (kWh)", portfolioReserve: "Reserve (kWh)", portfolioChargePower: "Maximum charge power (kW)", portfolioDischargePower: "Maximum discharge power (kW)", portfolioEfficiency: "Round-trip efficiency (0.5–1)",
  loadForecast: "Load selected forecasts", priceEntity: "Price sensor", priceAttribute: "Price attribute", priceUnit: "Price unit: currency or cent",
  surplusEntity: "PV surplus sensor (optional)", surplusAttribute: "Surplus attribute", surplusUnit: "Surplus unit: kWh or Wh", forecastHours: "Forecast hours",
  forecastNote: "Use a sensor attribute mapping ISO timestamps to numeric hourly values. Select actual forecast surplus, not total PV generation. Loading replaces the planning inputs.",
  nativePV: "Assumed base load for native PV forecast (W, optional)", nativePVNote: "Without a surplus sensor, enter a base load to use configured PV forecasts. This estimates surplus after a constant load, excluding batteries and the planned device.",
  forecastLoaded: "Available forecast hours", calculate: "Calculate", priceList: "Hourly prices (currency/kWh)", surplusList: "Hourly PV surplus (kWh)",
  energyList: "Hourly grid import (kWh)", intensityList: "Hourly CO₂ factors (kg/kWh)",
  duration: "Duration (hours)", energyInput: "Energy (kWh)", feedIn: "Feed-in price",
  intervals: "15-minute window", intervalDuration: "Duration (15-minute slots)", intervalReference: "Reference start (slot offset)", intervalStart: "First interval (ISO date/time)", intervalPrices: "Prices per 15 minutes (currency/kWh)", intervalSurplus: "PV surplus per 15 minutes (kWh)", gridOnly: "Assume no PV surplus",
  portfolioDevices: "Device schedules (JSON)", portfolioStorage: "Storage limits (JSON, optional)", portfolioNote: "Each device runs once within its allowed start window. The bounded search may not find the global optimum. At most 192 15-minute slots (48 hours). The battery charges from remaining solar surplus. Two discharge strategies are compared; the reference uses immediate discharge. No devices are controlled.", portfolioStorageNote: "Use capacity_kwh, initial_soc_kwh, reserve_kwh, charge_power_kw, discharge_power_kw and round_trip_efficiency (0.5–1). Energy and power values are kWh and kW.", portfolioBatteryCharge: "Battery charge", portfolioBatteryDischarge: "Battery discharge", portfolioLoss: "Storage losses", portfolioReference: "Reference plan", portfolioSuggested: "Suggested start", portfolioFinalSoc: "Storage at end",
  intervalNote: "Enter consecutive 15-minute values separated by commas or newlines. Blank slots are unknown. Supply PV surplus or explicitly assume none. At most 672 slots (7 days). This is a simulation; no devices are controlled.",
  intervalSlots: "Forecast intervals (15 minutes)", intervalForecastNote: "Load timestamped sensor forecasts or choose a Nord Pool setup and area. Optional surplus is energy per interval. Loading replaces the interval inputs; missing values are not interpolated.",
  priceTimeField: "Price timestamp field", priceValueField: "Price value field", surplusTimeField: "Surplus timestamp field", surplusValueField: "Surplus value field", listFieldsNote: "For list attributes, enter the field names for timestamps and values. Values must describe full 15-minute intervals.",
  earliestSlot: "Earliest start (slot offset)", latestSlot: "Latest end (slot offset)",
  intervalProfile: "Device energy per interval (kWh, optional)", profileNote: "Enter one value per operating interval for a variable load. When provided, the profile replaces the total energy input; leave it empty for constant power.",
  referenceStart: "Reference start (hour offset)", start: "First hour (ISO date/time)",
  investment: "Investment", grants: "Grants", annualSaving: "Annual saving", annualCost: "Annual costs",
  loanAmount: "Loan amount", loanInterest: "Loan interest (%)", loanYears: "Loan term (years)",
  financeInputNote: "Optional loan: amount up to investment after grants, annual interest rate and whole-year term within the scenario period. Payments occur at year end.",
  netPresentValue: "Net present value", lifecycleCost: "Assumed lifetime costs",
  financingTitle: "Financing and equity", annualPayment: "Annual loan payment", totalInterest: "Total loan interest",
  equityBalance: "Equity balance", equityPresentValue: "Equity present value", equityPayback: "Equity payback (years)", equityIrr: "Equity IRR",
  lifecycleNote: "Lifetime costs include investment after grants, entered annual costs and replacement. They exclude unentered costs, taxes and energy bills. Loan payments are annual at year end; project returns exclude financing.",
  economicArea: "HA Eco area", economicSelectArea: "Choose an area", economicAdvanced: "More assumptions",
  economicNoAreas: "Set up a comparable solar plant, heat pump or electric car in HA Eco to use its values.",
  economicLoadError: "HA Eco values are unavailable. Enter the scenario values manually.",
  economicCalculating: "HA Eco is still calculating this area's history.",
  economicHistoryMissing: "No annual saving yet. A rate needs at least 90 days of tracked data.",
  economicInvestmentMissing: "Annual saving is available; enter the investment to calculate payback.",
  economicAnnualized: "Annualized from {days} tracked days; this is not a seasonal forecast.",
  economicFullHistory: "Annual rate since counting began; future savings may differ.",
  economicPlanNote: "Existing HA Eco values can fill the main inputs. Other assumptions stay editable; no devices are controlled.",
  scheduleRecommendation: "Run in {window} instead of the reference window: estimated saving {saving}.",
  portfolioRecommendation: "Use the suggested starts below: estimated saving {saving} from the reference plan.",
  noScheduleSaving: "No lower-cost start was found in the selected window.",
  pessimisticSaving: "Pessimistic annual saving (optional)", optimisticSaving: "Optimistic annual saving (optional)",
  economicCases: "Saving scenarios", scenarioCase: "Case", pessimistic: "Pessimistic", realistic: "Realistic", optimistic: "Optimistic",
  economicScenarioNote: "The cases use HA Eco's annual rate or your own assumptions. They are scenarios, not calibrated probabilities. Supply both optional bounds and keep pessimistic ≤ realistic ≤ optimistic.",
  growth: "Saving growth (%)", degradation: "Degradation (%)", discount: "Discount rate (%)",
  years: "Years", replacementYear: "Replacement year", replacementCost: "Replacement cost",
  fixedPrice: "Fixed price/kWh", dynamicFee: "Dynamic standing charge", fixedFee: "Fixed standing charge",
  best: "Best window", referenceCost: "Reference cost", plannedCost: "Expected costs",
  grid: "Grid energy", solar: "Solar energy", plannedSaving: "Difference to reference",
  validWindows: "Valid windows", noWindow: "No complete operating window",
  nominal: "Nominal balance", discounted: "Discounted balance", payback: "Payback (years)",
  irr: "Internal rate of return", irrNote: "Scenario IRR is shown only for one cash-flow sign change and a solution from −99.9% to 1000%. Otherwise it is unavailable.",
  discountedPayback: "Discounted payback (years)", dynamic: "Dynamic tariff", fixed: "Fixed tariff",
  carbon: "Operational CO₂", planNote: "Supply consecutive hourly values separated by commas or newlines (decimal point). Blank slots are unknown. Supply PV surplus or explicitly select no PV surplus. Older API requests without a grid-only choice retain their previous zero-surplus behavior. All scenarios are read-only; no devices are controlled.",
  invalid: "Check the entered values and time range.",
};
const DE = {
  overview: "Übersicht", chartTitle: "Verlauf und Prognose", chartNote: "Tageswerte · UTC", settings: "Referenzen und Analyseeinstellungen", diagnostics: "Datenqualität und Details", dailyTable: "Tageswerte als Tabelle", dataType: "Datenart", valueColumn: "Wert", notApplicable: "Nicht zutreffend", missingDay: "Fehlende Daten", sources: "Prognosequellen", results: "Ergebnisse", cashflow: "Abgezinste Bilanz im Verlauf", year: "Jahr", planningNote: "Szenario wählen und Annahmen eingeben.",
  analysisSubtitle: "Verbrauch, Kosten und Effizienz im Vergleich", areaNavigation: "Direktauswahl", selectedMetric: "Gewählte Kennzahl", weekAhead: "Tagesprognose", qualityTitle: "Datenqualität", fullDays: "Vollständige Tage", periodLabel: "Analysezeitraum (UTC)", moreTools: "Spezialanalysen", referenceSettings: "Referenzen und Profile", downloads: "Daten exportieren", chartScroll: "Tagesverlauf und Prognose", forecastMissing: "Keine vollständige Prognose", coverageMissing: "Datenabdeckung unbekannt",
  forecastQuality: "Prognoseprüfung", forecastError: "Mittlere absolute Tagesabweichung", forecastTestNote: "Basis: {count} Testtage. Keine Garantie für künftige Genauigkeit.", forecastTestMissing: "Zu wenige Daten für die Prognoseprüfung.", comparisonTitle: "Referenzvergleich", backtestTitle: "Prognosefehler", rollingTitle: "Rollierende Prüfung", rangeTitle: "Spannen und Intervalle", scenariosTitle: "Hochrechnungen", scenarioNote: "Hochrechnung der jüngsten Rate, keine saisonale Prognose.", versusPrevious: "zur Vorwoche", previousValue: "Vorwoche", technicalDetails: "Technische Prognosekennzahlen",
  title: "HA Eco Analyse", area: "Bereich", figure: "Kennzahl", reference: "Wochenreferenz",
  refresh: "Aktualisieren", export: "CSV exportieren", loading: "Lädt…", missing: "Nicht verfügbar",
  exportJson: "JSON exportieren", exportError: "Export nicht verfügbar: Die Analyse enthält ungültige Daten.",
  inputsChanged: "Eingaben geändert. Bitte aktualisieren oder die Analyse erneut ausführen.",
  error: "Analyse nicht verfügbar. HA Eco prüfen und erneut versuchen.",
  recent: "Letzte 7 Tage", previous: "Vorherige 7 Tage", future: "Nächste 7 Tage",
  recentCoverage: "{count} von 7 vollständig",
  change: "Änderung", difference: "Abweichung zur Referenz", coverage: "Datenabdeckung",
  rangeTestDays: "Testtage der Spanne", rangeTestCoverage: "Innerhalb früherer Spanne", rangeTestNote: "Die letzte Woche wird mit der zuvor beobachteten Spanne desselben Wochentags verglichen. Höchstens sieben Tage werden geprüft; dies ist kein kalibriertes Prognoseintervall.",
  forecastIntervalSamples: "Intervallfehler", intervalTestDays: "Intervall-Testtage", intervalTestCoverage: "Im 90%-Intervall", forecastInterval: "Empirisches 90%-Intervall", intervalAndRange: "90%-Band / frühere Spanne", forecastIntervalNote: "Dieses empirische Band nutzt Wochentagsprognosen, bei denen jeweils ein Messwert ausgelassen wird, und ein endlichstichprobenkorrigiertes 90%-Quantil. Es benötigt mindestens 14 verwendbare Fehler; die Abdeckung wird an der unangetasteten letzten Woche geprüft. Es ist keine kalibrierte Garantie.", forecastIntervalUnavailable: "Das empirische Intervall ist nicht verfügbar, weil weniger als 14 verwendbare Wochentagsfehler vorliegen.",
  complete: "Vollständige Tage", accuracy: "Testtage", mae: "MAE pro Tag",
  rmse: "RMSE pro Tag", bias: "Bias pro Tag", unusual: "Tage außerhalb der bisherigen Spanne",
  scenario30: "30-Tage-Szenario", scenario365: "365-Tage-Szenario",
  batteryTitle: "Batteriespeicherbilanz", batteryRun: "Speicher analysieren", batteryCapacity: "Nutzbare Kapazität (kWh)", batteryStartSoc: "Ladezustand zu Beginn (%)", batteryEndSoc: "Ladezustand am Ende (%)", batterySaving: "Nettoersparnis in 28 Tagen", batteryInvestment: "Investition", batteryAnnualCost: "Jährliche Wartungskosten", batteryMatched: "Gemeinsame vollständige Tage", batteryBalance: "Ladung minus Entladung", batteryThroughput: "Energieumsatz", batteryCycles: "Äquivalente Entladezyklen", batteryAnnualCycles: "Jährliches Zyklen-Szenario", batteryDelta: "Geschätzte Speicherenergieänderung", batteryLoss: "Geschätzte Energieverluste", batteryEfficiency: "Wirkungsgrad bei gleichem Ladezustand", batteryAnnualSaving: "Jährliches Nettoersparnis-Szenario", batteryPayback: "Einfache Amortisation (Jahre)", batterySavingUnit: "Ersparnis je entladener kWh", batteryNote: "Nur gemeinsame vollständige Tage. Kapazität und Ladezustände sind eigene Angaben. Verluste benötigen vollständige Daten und die Speicheränderung; Wirkungsgrad benötigt gleiche Ladezustände. Jahresszenarien setzen unveränderte Raten voraus. Ersparnis wird separat angegeben und nicht aus Energieumsatz abgeleitet.",
  weatherTitle: "Wetterabhängige Heizprognose", weatherSensor: "Außentemperatursensor", weatherEntity: "Wetter-Entität mit Stundenprognose", weatherBase: "Heizgrenze (°C)", weatherRun: "Wetterprognose berechnen", weatherTrain: "Trainingstage für den Test", weatherSelectionTrain: "Trainingstage für Auswahl", weatherSelectionDays: "Validierungstage", weatherSelectionMae: "Wetter-MAE (Validierung)", weatherBaselineSelectionMae: "Basis-MAE (Validierung)", weatherTest: "Unabhängige Testtage", weatherWindow: "Bester Zeitraum", weatherSelectedWindow: "Zeitraum der Prognose", weatherWindowComparison: "Vergleich der Zeiträume", weatherTrainingCoverage: "Trainingsabdeckung", weatherValidation: "Validierung", weatherIndependentTest: "Unabhängiger Test", weatherSlope: "Bedarf je Heizgradtag", weatherBaseLoad: "Geschätzter täglicher Grundbedarf", weatherNoModel: "Das Wettermodell ließ sich nicht validieren. Prüfe vollständige Trainings- und Validierungstage sowie unterschiedliche Außentemperaturen.", weatherExtrapolated: "Tage außerhalb des Trainingsbereichs", weatherNote: "Verfügbare Zeiträume von 28, 90, 180 und 365 Tagen teilen dieselben Validierungs- und unabhängigen Testwochen. Mindestens fünf Validierungstage müssen vollständig sein, die Trainingsabdeckung mindestens 70 % betragen und das Wetter-MAE darf nicht schlechter als der konstante Bedarf sein. Extrapolation ist unsicher. Keine Gerätesteuerung.",
  operationTitle: "Betriebsphasen", operationThreshold: "Aktiv-Schwelle (W)", operationRun: "Betrieb analysieren",
  operationCount: "Vollständige Phasen", operationExcluded: "Ausgeschlossene Teilstücke", operationEnergy: "Mittlere Energie je Phase",
  operationDuration: "Mittlere Dauer", operationIdle: "Mittlere Leistung in Ruhephasen", operationActive: "Aktive Stunden",
  operationIdleHours: "Erfasste Ruhestunden",
  operationIdleEnergy: "Erfasster Ruheverbrauch",
  catalogSearch: "Nach Hersteller, Modell oder Referenz-ID filtern",
  catalogIndependent: "Unabhängige Messung",
  catalogConditions: "Prüfbedingungen",
  catalogSearchNote: "Das ausgewählte Modell bleibt beim Filtern sichtbar.",
  catalogSearchNone: "Kein Modell entspricht dem Filter.",
  labelAnnual: "Jahreswert laut Energielabel", labelWasher: "Eco-40–60-Programm, gewichtete Beladungen", labelWasherDryer: "Vollständiger Wasch- und Trockenzyklus (volle und halbe Beladung)", labelDishwasher: "Eco-Programm, Kaltwasseranschluss", labelDryer: "Gewichteter Trocknungszyklus", labelCycleUnit: "kWh/Zyklus",
  operationIdleNote: "Ruhe bedeutet unterhalb der gewählten Schwelle; darin kann Gerätebetrieb enthalten sein. Der Verbrauch ist nicht zwangsläufig vermeidbarer Standby-Verbrauch.",
  operationNote: "Stündliche Schätzung: Phasen müssen von gemessenen Ruhe-Stunden begrenzt sein. Lücken und Randphasen werden ausgeschlossen. Mehrere kurze Zyklen in einer Stunde sind nicht unterscheidbar.",
  operationPowerNote: "Leistungssensor, letzte 7 Tage: Messwerte werden zeitgewichtet. Die Datenabdeckung bezieht sich auf die vollen sieben Tage. Lücken über 15 Minuten und Phasen am Rand des Zeitraums werden ausgeschlossen. Das sind Betriebsphasen, keine bestätigten Gerätezyklen.",
  catalogTitle: "Geräte-Referenz", catalogLoad: "Referenzen laden", catalogSelect: "Exaktes Modell auswählen", catalogCycles: "Bestätigte vergleichbare Zyklen in den letzten 7 Tagen", catalogCompare: "Mit Referenz vergleichen", catalogApply: "Als Wochenreferenz übernehmen", catalogExpected: "Erwarteter Wochenverbrauch", catalogDifference: "Abweichung zur Referenz", catalogNote: "Referenzen kennzeichnen Herstellerangaben oder unabhängige Messungen und verlinken ihre Quelle. Modell, Programm und tatsächliche Zyklenzahl bestätigen; Prüfbedingungen können von der Nutzung abweichen. Waschmaschinenwerte kombinieren volle und teilweise Beladungen; Trocknerwerte sind je Trocknungszyklus gewichtet; Kühlschrank-Jahreswerte werden gleichmäßig auf eine Woche umgerechnet.",
  catalogMatch: "Registrierter Hersteller und Modell stimmen überein. Vor dem Vergleich prüfen, ob der Zähler dieses Gerät misst.", catalogNoMatch: "Kein eindeutiges registriertes Modell gefunden. Ein bekanntes Modell kann manuell ausgewählt werden.",
  catalogMatchUnavailable: "Die Suche nach dem registrierten Modell ist nicht verfügbar. Ein bekanntes Modell kann manuell ausgewählt werden.",
  profileLoad: "Profil laden", profileSave: "Profil speichern", profileDelete: "Profil löschen",
  profileSource: "Referenzquelle (eigene Angabe)", profileUnit: "Bezugseinheit", profileMissing: "Kein gespeichertes Profil",
  profileSaved: "Profil gespeichert", profileDeleted: "Profil gelöscht", profileError: "Profilaktion fehlgeschlagen",
  adaptiveTitle: "Adaptive Prognose", adaptiveModel: "Gewähltes Modell", adaptiveTotal: "Alternative nächste 7 Tage",
  adaptiveDays: "Unabhängige Testtage", adaptiveError: "Adaptiver MAE/Tag", baselineError: "Basis-MAE/Tag",
  adaptiveRmse: "Adaptiver RMSE/Tag", baselineRmse: "Basis-RMSE/Tag", adaptiveBias: "Adaptiver Bias/Tag", baselineBias: "Basis-Bias/Tag",
  weatherBiasNote: "Bias ist Prognose minus Messwert: Positive Werte bedeuten eine Überschätzung.",
  rollingTestWindows: "Walk-forward-Fenster", rollingTestDays: "Walk-forward-Testtage",
  rollingMae: "Walk-forward-MAE/Tag", rollingRmse: "Walk-forward-RMSE/Tag", rollingBias: "Walk-forward-Bias/Tag",
  rollingNote: "Die Standardprognose mit Wochentagsmittel wird in Woche 3 und 4 mit wachsender Historie getestet. Woche 3 fließt als Trainingsdaten in Woche 4 ein. Diese kurze Walk-forward-Prüfung ist keine langfristige Genauigkeitsgarantie.",
  selectionDays: "Validierungstage Woche 3", selectionScores: "Modellvergleich in Woche 3", selectionModel: "Vergleichsmodell", selectionMae: "MAE pro Tag",
  mean: "Wochentagsmittel", recent_weighted: "Gewichtetes Mittel", last_week: "Letzte Woche",
  adaptiveNote: "Die Auswahl nutzt Woche 3, der Test Woche 4. Die Standardprognose bleibt unverändert. Fehler werden an denselben verfügbaren Tagen verglichen. Bias ist Prognose minus Messwert: positiv bedeutet Überschätzung.",
  longTerm: "Saisonprognose vergleichen (2 Jahre)", longTermTitle: "Saisonale Langzeitprognose", longTermModel: "Gewähltes Modell", longTermCoverage: "Historische Abdeckung", longTermValidation: "Validierungswochen", longTermTest: "Unabhängige Testtage", longTermMae: "MAE des Modells/Tag", longTermBaseline: "MAE der 28-Tage-Basis/Tag", longTermInterval: "Im empirischen 90%-Intervall", longTermNote: "Nutzt 757 Tage: Bis zu 52 rollierende Validierungswochen wählen das Modell, die letzten 28 Tage prüfen es unabhängig. Das empirische Intervall wird aus Validierungsfehlern kalibriert und nur an diesem letzten Zeitraum geprüft. Prognosen sind Schätzungen, keine Garantie.",
  longTermUnavailableHistory: "Für den unabhängigen Langzeitvergleich werden mindestens 757 UTC-Tage benötigt.", longTermUnavailableCoverage: "Es gibt nicht genügend gemeinsame vollständige Tage für die Modellprüfung. Messlücken bleiben offen; nötig sind 26 vollständige Validierungswochen.",
  longTermModels: { "28_day": "28-Tage-Wochentagsmittel", "90_day": "90-Tage-Wochentagsmittel", "180_day": "180-Tage-Wochentagsmittel", "365_day": "365-Tage-Wochentagsmittel", "52_week_adjusted": "52-Wochen-Korrektur" },
  date: "Datum (UTC)", actual: "Ist", predicted: "Prognose", range: "Beobachtete Spanne",
  note: "Die Prognose nutzt die letzten 28 vollständigen UTC-Tage. Das empirische Band ist keine Garantie; beobachtete Wochentagsspannen sind nur beschreibend. Längere Szenarien setzen eine unveränderte Wochenrate voraus.",
  tariffSavingNote: "Das ist die Tarifersparnis aus den vergangenen Preisstufen. Das Ratenszenario schreibt den zuletzt beobachteten Wochenwert fort; künftige Preise und Verhaltensänderungen werden nicht prognostiziert.",
  gaps: "Fehlende Statistikwerte sind nicht null. HA Eco speichert teilweise keine unveränderten Stunden; lückenhafte Daten können eine Prognose verhindern.",
  gapsHours: "Für diese Kennzahl fehlen {missing} von {expected} Stundenwerten. Prüfe die gewählten Sensoren in den Statistikwerkzeugen von Home Assistant; fehlende Werte sind nicht null.",
  gapsNoHours: "Für diese Kennzahl gibt es keine verwendbaren Stundenwerte. Prüfe ihre Sensoren in den Statistikwerkzeugen von Home Assistant. Unveränderte HA-Eco-Statistiken können Stunden auslassen.",
  gapsRatio: "Keine verwendbaren Stundenverhältnisse. Ein Eingangswert kann fehlen oder der Nenner null sein; prüfe die gewählten Sensoren in den Statistikwerkzeugen von Home Assistant.",
  gapsForecast: "Für eine vollständige Prognose sind mindestens zwei vollständige Tage je Wochentag nötig. Prüfe die fehlenden Tage im Verlauf.",
  battery: "Batteriespeicher", energy: "Verbrauch", cost: "Kosten", heat: "Wärme",
  cheap_saving: "Tarifersparnis",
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
  economics: "Investitionsszenario", tariffs: "Tarifvergleich", emissions: "CO₂-Berechnung", portfolio: "Geräte gemeinsam",
  loadForecast: "Ausgewählte Prognosen laden", priceEntity: "Strompreissensor", priceAttribute: "Preis-Attribut", priceUnit: "Preiseinheit: currency oder cent",
  surplusEntity: "PV-Überschusssensor (optional)", surplusAttribute: "Überschuss-Attribut", surplusUnit: "Überschusseinheit: kWh oder Wh", forecastHours: "Prognosestunden",
  forecastNote: "Sensorattribut mit ISO-Zeitstempeln und numerischen Stundenwerten verwenden. Tatsächlichen prognostizierten Überschuss wählen, nicht gesamte PV-Erzeugung. Das Laden ersetzt die Planungseingaben.",
  nativePV: "Angenommene Grundlast für native PV-Prognose (W, optional)", nativePVNote: "Ohne Überschusssensor kann eine Grundlast angegeben werden, um hinterlegte PV-Prognosen zu nutzen. Der geschätzte Überschuss berücksichtigt eine konstante Last, ohne Batteriespeicher und das geplante Gerät.",
  forecastLoaded: "Verfügbare Prognosestunden", calculate: "Berechnen", priceList: "Stundenpreise (Währung/kWh)", surplusList: "Stündlicher PV-Überschuss (kWh)",
  energyList: "Stündlicher Netzbezug (kWh)", intensityList: "Stündliche CO₂-Faktoren (kg/kWh)",
  duration: "Dauer (Stunden)", energyInput: "Energie (kWh)", feedIn: "Einspeisevergütung je kWh",
  intervals: "15-Minuten-Zeitfenster", intervalDuration: "Dauer (15-Minuten-Intervalle)", intervalReference: "Vergleichsstart (Intervalloffset)", intervalStart: "Erstes Intervall (ISO-Datum/Uhrzeit)", intervalPrices: "Preise je 15 Minuten (Währung/kWh)", intervalSurplus: "PV-Überschuss je 15 Minuten (kWh)", gridOnly: "Keinen PV-Überschuss annehmen",
  portfolioDevice: "Gerät", portfolioTable: "Empfohlener und verglichener Start",
  portfolioStrategy: "Speicherstrategie", batteryImmediate: "Sofort nutzen", batteryDeferred: "Für höhere Preise aufheben",
  portfolioDischargeTable: "Geplante Batterieentladung", portfolioInterval: "Intervallbeginn",
  portfolioPowerLimit: "Grenze für geplante Geräte (kW, optional)", portfolioPeak: "Höchste Leistung geplanter Geräte", portfolioNoFeasible: "Kein Plan innerhalb der Geräteleistungsgrenze gefunden. Grenze oder Gerätezeitfenster anpassen.", portfolioReferenceOver: "Der Vergleichsplan überschreitet die Geräteleistungsgrenze; ein Kostenunterschied ist nicht verfügbar.", portfolioPowerNote: "Die Grenze gilt für die mittlere Leistung der geplanten Geräte je Intervall. Andere Hauslasten sind nicht enthalten; sie ist keine momentane Sicherheitsgrenze.",
  generationEntity: "Sensor für PV-Erzeugungsprognose", demandEntity: "Sensor für Grundbedarfsprognose", generationAttribute: "Erzeugungsattribut", demandAttribute: "Bedarfsattribut", generationUnit: "Erzeugungseinheit: kWh oder Wh", demandUnit: "Bedarfseinheit: kWh oder Wh", derivedSurplusNote: "Alternativ beide Prognosen für Erzeugung und Grundbedarf auswählen. Die Werte müssen Energie je Intervall sein; der Grundbedarf enthält die geplanten Geräte nicht. Fehlende Werte bleiben unbekannt.",
  nordpoolArea: "Nord-Pool-Gebiet", nordpoolConfigEntry: "Nord-Pool-Instanz (optional)", nordpoolMultiplier: "Faktor für Spotpreis", nordpoolFee: "Aufschlag je kWh", nordpoolNote: "Nord-Pool-Instanz für direkte Preisabfrage wählen oder einen Sensor mit Aktionsantwort verwenden. Preise für morgen sind eventuell noch nicht veröffentlicht. Spotpreise sind Währung/MWh; Faktor gilt für den Spotpreis, danach kommt der Aufschlag hinzu.",
  nordpoolDateLimit: "Nord Pool liefert Preise höchstens bis morgen; spätere Intervalle bleiben unbekannt.", nordpoolTomorrowUnavailable: "Preise für morgen sind noch nicht verfügbar; spätere Intervalle bleiben unbekannt.",
  nordpoolConfigNone: "Keine geladene Nord-Pool-Instanz; ein Preissensor kann weiter verwendet werden.", sensorPriceSource: "Preissensor verwenden",
  portfolioAdd: "Gerät hinzufügen", portfolioRemove: "Gerät entfernen", portfolioName: "Gerätename", portfolioProfile: "Energie je Intervall (kWh)", portfolioUseStorage: "Batteriespeicher einbeziehen", portfolioCapacity: "Nutzbare Kapazität (kWh)", portfolioInitial: "Gespeicherte Energie zu Beginn (kWh)", portfolioReserve: "Reserve (kWh)", portfolioChargePower: "Maximale Ladeleistung (kW)", portfolioDischargePower: "Maximale Entladeleistung (kW)", portfolioEfficiency: "Gesamtwirkungsgrad (0.5–1)",
  portfolioDevices: "Gerätezeitpläne (JSON)", portfolioStorage: "Speichergrenzen (JSON, optional)", portfolioNote: "Jedes Gerät läuft einmal innerhalb seines erlaubten Startfensters. Der begrenzte Suchlauf garantiert kein globales Optimum. Höchstens 192 15-Minuten-Intervalle (48 Stunden). Der Speicher lädt mit verbleibendem PV-Überschuss. Zwei Entladestrategien werden verglichen; der Vergleichsplan entlädt sofort. Geräte werden nicht gesteuert.", portfolioStorageNote: "Felder: capacity_kwh, initial_soc_kwh, reserve_kwh, charge_power_kw, discharge_power_kw und round_trip_efficiency (0.5–1). Energie in kWh, Leistung in kW.", portfolioBatteryCharge: "Batterieladung", portfolioBatteryDischarge: "Batterieentladung", portfolioLoss: "Speicherverluste", portfolioReference: "Vergleichsplan", portfolioSuggested: "Empfohlener Start", portfolioFinalSoc: "Speicher am Ende",
  intervalNote: "Aufeinanderfolgende 15-Minuten-Werte mit Komma oder Zeilenumbruch trennen. Leere Werte sind unbekannt. PV-Überschuss angeben oder ausdrücklich keinen annehmen. Höchstens 672 Intervalle (7 Tage). Die Simulation steuert keine Geräte.",
  intervalSlots: "Prognoseintervalle (15 Minuten)", intervalForecastNote: "Zeitgestempelte Sensorprognosen laden oder eine Nord-Pool-Instanz und ein Gebiet wählen. Optionaler Überschuss ist Energie je Intervall. Das Laden ersetzt die Eingaben; fehlende Werte werden nicht interpoliert.",
  priceTimeField: "Zeitfeld für Preise", priceValueField: "Wertefeld für Preise", surplusTimeField: "Zeitfeld für Überschuss", surplusValueField: "Wertefeld für Überschuss", listFieldsNote: "Bei Listenattributen die Feldnamen für Zeitstempel und Werte angeben. Werte müssen vollständige 15-Minuten-Intervalle beschreiben.",
  earliestSlot: "Frühester Start (Intervalloffset)", latestSlot: "Spätestes Ende (Intervalloffset)",
  intervalProfile: "Geräteenergie je Intervall (kWh, optional)", profileNote: "Für variable Leistung einen Wert je Betriebsintervall angeben. Das Profil ersetzt die Eingabe der Gesamtenergie; leer lassen für konstante Leistung.",
  referenceStart: "Vergleichsstart (Stundenoffset)", start: "Erste Stunde (ISO-Datum/Uhrzeit)",
  investment: "Investition", grants: "Förderungen", annualSaving: "Jährliche Ersparnis", annualCost: "Jährliche Kosten",
  loanAmount: "Darlehensbetrag", loanInterest: "Darlehenszins (%)", loanYears: "Laufzeit (Jahre)",
  financeInputNote: "Optionales Darlehen: Betrag höchstens Investition nach Förderung, Jahreszins und Laufzeit in ganzen Jahren innerhalb des Szenarios. Die Raten fallen am Jahresende an.",
  netPresentValue: "Kapitalwert", lifecycleCost: "Angenommene Gesamtkosten",
  financingTitle: "Finanzierung und Eigenkapital", annualPayment: "Jährliche Kreditrate", totalInterest: "Zinsen insgesamt",
  equityBalance: "Eigenkapitalbilanz", equityPresentValue: "Eigenkapital-Kapitalwert", equityPayback: "Eigenkapital-Amortisation (Jahre)", equityIrr: "Eigenkapital-Zinsfuß",
  lifecycleNote: "Die Gesamtkosten umfassen die Investition nach Förderung, eingegebene jährliche Kosten und Ersatz. Nicht eingegebene Kosten, Steuern und Stromrechnungen fehlen. Kreditraten fallen jährlich am Jahresende an; die Projektrendite enthält keine Finanzierung.",
  economicArea: "HA-Eco-Bereich", economicSelectArea: "Bereich wählen", economicAdvanced: "Weitere Annahmen",
  economicNoAreas: "Für vorhandene Werte eine vergleichbare PV-Anlage, Wärmepumpe oder ein E-Auto in HA Eco einrichten.",
  economicLoadError: "HA-Eco-Werte sind nicht verfügbar. Szenariowerte selbst eingeben.",
  economicCalculating: "HA Eco berechnet noch den Verlauf dieses Bereichs.",
  economicHistoryMissing: "Noch keine Jahresersparnis. Für eine Hochrechnung sind mindestens 90 erfasste Tage nötig.",
  economicInvestmentMissing: "Jahresersparnis vorhanden; Investition für die Amortisation eingeben.",
  economicAnnualized: "Aus {days} erfassten Tagen hochgerechnet; keine saisonale Prognose.",
  economicFullHistory: "Jahresrate seit Beginn der Zählung; künftige Ersparnisse können abweichen.",
  economicPlanNote: "HA-Eco-Werte können die wichtigsten Felder füllen. Weitere Annahmen bleiben änderbar; Geräte werden nicht gesteuert.",
  scheduleRecommendation: "Im Zeitraum {window} statt im Vergleichsfenster betreiben: geschätzte Ersparnis {saving}.",
  portfolioRecommendation: "Die unten vorgeschlagenen Startzeiten nutzen: geschätzte Ersparnis {saving} zum Vergleichsplan.",
  noScheduleSaving: "Im gewählten Zeitfenster wurde kein günstigerer Start gefunden.",
  pessimisticSaving: "Pessimistische jährliche Ersparnis (optional)", optimisticSaving: "Optimistische jährliche Ersparnis (optional)",
  economicCases: "Ersparnisszenarien", scenarioCase: "Fall", pessimistic: "Pessimistisch", realistic: "Realistisch", optimistic: "Optimistisch",
  economicScenarioNote: "Die Fälle nutzen die HA-Eco-Jahresrate oder eigene Annahmen. Es sind Szenarien, keine kalibrierten Wahrscheinlichkeiten. Beide optionalen Grenzen angeben und pessimistisch ≤ realistisch ≤ optimistisch einhalten.",
  growth: "Wachstum der Ersparnis (%)", degradation: "Alterung (%)", discount: "Abzinsung (%)",
  years: "Jahre", replacementYear: "Ersatzjahr", replacementCost: "Ersatzkosten",
  fixedPrice: "Festpreis/kWh", dynamicFee: "Dynamischer Grundpreis", fixedFee: "Fester Grundpreis",
  best: "Günstigstes Zeitfenster", referenceCost: "Vergleichskosten", plannedCost: "Erwartete Kosten",
  grid: "Netzbezug", solar: "PV-Strom", plannedSaving: "Abweichung zum Vergleich",
  validWindows: "Gültige Zeitfenster", noWindow: "Kein vollständiges Zeitfenster",
  nominal: "Nominale Bilanz", discounted: "Abgezinste Bilanz", payback: "Amortisation (Jahre)",
  irr: "Interner Zinsfuß", irrNote: "Der Zinsfuß des Szenarios wird nur bei einem Vorzeichenwechsel und einer Lösung von −99,9 % bis 1000 % angezeigt. Andernfalls ist er nicht verfügbar.",
  discountedPayback: "Abgezinste Amortisation (Jahre)", dynamic: "Dynamischer Tarif", fixed: "Festtarif",
  carbon: "Betriebsbedingtes CO₂", planNote: "Aufeinanderfolgende Stundenwerte mit Komma oder Zeilenumbruch trennen (Dezimalpunkt). Leere Werte sind unbekannt. PV-Überschuss angeben oder ausdrücklich keinen PV-Überschuss auswählen. Ältere API-Aufrufe ohne Auswahl behalten ihr bisheriges Verhalten ohne PV-Überschuss bei. Alle Szenarien sind lesend; keine Geräte werden gesteuert.",
  invalid: "Eingaben und Zeitraum prüfen.",
};

export function metricUnit(figure, currency) {
  if (["energy", "heat", "export", "charge", "discharge"].includes(figure)) return "kWh";
  if (["cost", "saving", "import_cost", "battery_saving", "cheap_saving"].includes(figure)) return currency;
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

export function serializeSeries(values) {
  return values.map((value) => value ?? "null").join(",");
}

export function jsonExport(result, supplements = {}) {
  return JSON.stringify({ format: "ha-eco-analytics", version: 1, analysis: result, supplements }, (_key, value) => {
    if (typeof value === "number" && !Number.isFinite(value)) throw new RangeError("Non-finite export value");
    return value;
  }, 2) + "\n";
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
  const rows = ["date_utc,observed,forecast,forecast_low,forecast_high,observed_low,observed_high,long_term_forecast,long_term_low,long_term_high"];
  for (let i = 0; i < result.daily_history.length; i++) {
    rows.push([utcDay(result.history_start, i), result.daily_history[i] ?? "", "", "", "", "", "", "", "", ""].join(","));
  }
  for (let i = 0; i < result.next_week.length; i++) {
    rows.push([
      utcDay(result.forecast_start, i), "", result.next_week[i] ?? "",
      result.forecast_low?.[i] ?? "", result.forecast_high?.[i] ?? "",
      result.historical_low[i] ?? "", result.historical_high[i] ?? "",
      result.long_term?.daily?.[i] ?? "", result.long_term?.low?.[i] ?? "",
      result.long_term?.high?.[i] ?? "",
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

export function referenceSourcePrefix(sourceKind, locale = "en") {
  if (sourceKind === "independent_measurement") {
    return locale.startsWith("de") ? "Unabhängige Messung" : "Independent measurement";
  }
  return "EPREL";
}

function el(tag, value, className) {
  const element = document.createElement(tag);
  if (value !== undefined) element.textContent = String(value);
  if (className) element.className = className;
  return element;
}

function announce(element, role = "status") {
  element.setAttribute("role", role);
  if (role === "status") element.setAttribute("aria-live", "polite");
  element.setAttribute("aria-atomic", "true");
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

// The chart scales supplied backend values, without filling gaps or changing them.
export function chartGeometry(history, forecast = [], intervalLow = [], intervalHigh = []) {
  const series = [...history, ...forecast];
  const values = [...series, ...intervalLow, ...intervalHigh].map((value) =>
    typeof value === "number" && Number.isFinite(value) ? value : null);
  const known = values.filter((value) => value !== null);
  const chartValues = values.slice(0, series.length);
  const low = Math.min(0, ...known);
  const high = Math.max(0, ...known);
  const span = high - low || 1;
  const top = 16, bottom = 202;
  const y = (value) => bottom - (value - low) / span * (bottom - top);
  const zero = y(0);
  const step = 620 / Math.max(1, series.length);
  return {
    low, high, zero, boundary: 52 + history.length * step,
    bars: chartValues.map((value, i) => ({
      value, forecast: i >= history.length, x: 52 + i * step + step * .14,
      width: step * .72, y: value === null ? zero : Math.min(zero, y(value)),
      height: value === null ? 0 : Math.abs(y(value) - zero),
    })),
    bands: forecast.map((_, i) => {
      const lower = intervalLow[i], upper = intervalHigh[i];
      if (typeof lower !== "number" || !Number.isFinite(lower) || typeof upper !== "number" || !Number.isFinite(upper) || lower > upper) return null;
      const x = 52 + (history.length + i) * step + step * .14;
      return { x, width: step * .72, y: y(upper), height: y(lower) - y(upper), lower, upper };
    }),
  };
}

function detailsSection(title, open = false) {
  const node = el("details", undefined, "disclosure");
  node.open = open;
  node.append(el("summary", title));
  return node;
}

function dailyChart(history, forecast, labels, t, format, unit, title = t.chartTitle, observedLabel = t.actual, intervalLow = [], intervalHigh = []) {
  const section = el("section", undefined, "chart-panel");
  const chartHeader = el("div", undefined, "chart-heading");
  chartHeader.append(el("h3", title));
  if (unit) chartHeader.append(el("span", unit, "chart-unit"));
  section.append(chartHeader);
  const legend = el("div", undefined, "legend");
  const hasInterval = intervalLow.some((low, i) => typeof low === "number" && Number.isFinite(low) && typeof intervalHigh[i] === "number" && Number.isFinite(intervalHigh[i]));
  for (const [label, kind] of [[observedLabel, "observed"], [t.predicted, "predicted"], ...(hasInterval ? [[t.forecastInterval, "interval"]] : []), [t.missingDay, "missing"]]) {
    if (kind === "predicted" && !forecast.length) continue;
    const item = el("span"); item.append(el("i", undefined, kind), document.createTextNode(label)); legend.append(item);
  }
  section.append(legend);
  const g = chartGeometry(history, forecast, intervalLow, intervalHigh);
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 690 232");
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", title + " (" + unit + ")");
  const node = (tag, attrs, value) => {
    const n = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [key, val] of Object.entries(attrs)) n.setAttribute(key, String(val));
    if (value !== undefined) n.textContent = value;
    return n;
  };
  if (forecast.length) {
    svg.append(node("rect", { x: g.boundary, y: 10, width: Math.max(0, 672 - g.boundary), height: 196, rx: 5, class: "forecast-zone" }));
    svg.append(node("line", { x1: g.boundary, y1: 10, x2: g.boundary, y2: 206, class: "chart-divider" }));
  }
  const span = g.high - g.low;
  const ticks = span > 0
    ? [...new Set([g.low, g.low + span / 4, g.low + span / 2, g.low + 3 * span / 4, g.high, 0])]
    : [0];
  for (const value of ticks) {
    const y = span > 0 ? 202 - (value - g.low) / span * 186 : g.zero;
    svg.append(node("line", { x1: 52, y1: y, x2: 672, y2: y, class: value === 0 ? "axis" : "gridline" }));
    // Avoid overlapping tick labels when zero lies near another tick.
    if (value !== 0 && Math.abs(y - g.zero) < 11) continue;
    svg.append(node("text", { x: 47, y: y + 3, "text-anchor": "end", class: "axis-label" }, format(value)));
  }
  g.bands.forEach((band) => {
    if (!band) return;
    const shape = node("rect", { x: band.x, y: band.y, width: band.width, height: Math.max(1, band.height), rx: 2, class: "forecast-band", "aria-label": t.forecastInterval });
    shape.append(node("title", {}, t.forecastInterval + ": " + format(band.lower, unit) + "–" + format(band.upper, unit)));
    svg.append(shape);
  });
  g.bars.forEach((bar, i) => {
    const missing = bar.value === null;
    const shape = node("rect", {
      x: bar.x, y: missing ? Math.max(16, Math.min(199, g.zero - 2)) : Math.min(201, bar.y),
      width: bar.width, height: missing ? 3 : Math.max(1, bar.height),
      rx: Math.min(3, bar.width / 2), class: missing ? "missing" : bar.forecast ? "predicted" : "observed",
    });
    shape.append(node("title", {}, labels[i] + ": " + (missing ? t.missingDay : format(bar.value, unit))));
    svg.append(shape);
    if (i === 0 || i === g.bars.length - 1 || i === history.length || (i % 7 === 0 && i < history.length - 3)) {
      svg.append(node("text", { x: bar.x + bar.width / 2, y: 222, "text-anchor": i === 0 ? "start" : i === g.bars.length - 1 ? "end" : "middle", class: "axis-label" }, labels[i]));
    }
  });
  const plot = el("div", undefined, "chart-scroll");
  plot.setAttribute("tabindex", "0");
  plot.setAttribute("role", "region");
  plot.setAttribute("aria-label", title);
  plot.append(svg); section.append(plot);
  return section;
}

const DASHBOARD_STYLE = `
  :host { display:block; min-width:0; container-type:inline-size; --eco-teal:var(--energy-solar-color,#168b80); --eco-forecast:var(--primary-color,#3886cb); }
  ha-card { overflow:hidden; }
  .body { padding:clamp(16px,3vw,32px); max-width:1100px; margin:auto; display:grid; gap:20px; }
  .heading { display:flex; align-items:center; gap:12px; }
  .heading ha-icon { color:var(--eco-teal); --mdc-icon-size:30px; }
  h2,h3,p { margin:0; } h2 { font-size:clamp(21px,3vw,30px); font-weight:650; letter-spacing:-.025em; }
  h3 { font-size:17px; font-weight:600; margin-bottom:8px; }
  p,.subtitle { font-size:13px; color:var(--secondary-text-color); line-height:1.55; }
  .controls,.fields,.stats { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,165px),1fr)); gap:12px; align-items:start; }
  .filters { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:12px; }
  label { display:grid; gap:6px; font-size:13px; font-weight:500; color:var(--secondary-text-color); min-width:0; }
  select,input,textarea,button { box-sizing:border-box; font:inherit; min-width:0; padding:11px 12px; border:1px solid var(--divider-color);
    border-radius:10px; background:var(--card-background-color); color:var(--primary-text-color); }
  input,select,textarea { width:100%; } textarea { min-height:84px; resize:vertical; }
  input[type="checkbox"] { width:auto; justify-self:start; }
  button { cursor:pointer; font-weight:500; color:var(--primary-text-color); }
  button:disabled { opacity:.5; cursor:default; } button:hover:not(:disabled) { background:var(--secondary-background-color); }
  button:focus-visible,summary:focus-visible,input:focus-visible,select:focus-visible,textarea:focus-visible { outline:2px solid var(--primary-color); outline-offset:2px; }
  button.primary { color:var(--primary-text-color); background:var(--secondary-background-color); border-color:var(--primary-text-color); }
  button.primary:hover:not(:disabled) { background:var(--secondary-background-color); filter:brightness(.92); }
  .stat { border:1px solid var(--divider-color); border-radius:14px; padding:16px; display:grid; gap:7px; min-width:0; background:var(--card-background-color); }
  .stat span { color:var(--secondary-text-color); font-size:13px; line-height:1.4; }
  .stat strong { font-size:clamp(19px,2.4vw,27px); font-weight:650; font-variant-numeric:tabular-nums; overflow-wrap:anywhere; letter-spacing:-.035em; }
  .hero { grid-template-columns:repeat(4,minmax(0,1fr)); }
  .hero .stat:first-child { border-top:3px solid var(--eco-teal); }
  .hero .stat:nth-child(3) { border-top:3px solid var(--eco-forecast); }
  .chart-panel,.disclosure,.result-panel { border:1px solid var(--divider-color); border-radius:14px; padding:16px; min-width:0; }
  .chart-panel svg { width:100%; display:block; overflow:visible; min-height:120px; }
  .legend { display:flex; flex-wrap:wrap; gap:14px; margin:4px 0 14px; color:var(--secondary-text-color); font-size:12px; }
  .legend span { display:inline-flex; align-items:center; gap:6px; }
  .legend i { width:10px; height:10px; display:inline-block; border-radius:3px; }
  .observed { fill:var(--eco-teal); background:var(--eco-teal); }
  .predicted { fill:var(--eco-forecast); background:var(--eco-forecast); }
  .interval { background:var(--eco-forecast); opacity:.2; border:1px solid var(--eco-forecast); }
  .forecast-band { fill:var(--eco-forecast); opacity:.2; }
  .missing { fill:var(--secondary-text-color); background:var(--secondary-text-color); opacity:.5; }
  .forecast-zone { fill:var(--eco-forecast); opacity:.07; }
  .chart-divider { stroke:var(--eco-forecast); stroke-dasharray:3 4; opacity:.65; }
  .axis { stroke:var(--divider-color); } .axis-label { fill:var(--secondary-text-color); font-size:10px; }
  summary { cursor:pointer; font-weight:600; font-size:14px; }
  .disclosure[open] > summary { margin-bottom:16px; }
  .disclosure > :not(summary) + :not(summary) { margin-top:12px; }
  .table { overflow-x:auto; } table { width:100%; border-collapse:collapse; font-size:13px; }
  .visually-hidden { position:absolute; width:1px; height:1px; padding:0; margin:-1px; overflow:hidden; clip:rect(0,0,0,0); white-space:nowrap; border:0; }
  th,td { text-align:end; padding:9px 5px; border-bottom:1px solid var(--divider-color); } th:first-child,td:first-child { text-align:start; }
  .secondary { display:block; color:var(--secondary-text-color); font-size:11px; }
  .actions { display:flex; flex-wrap:wrap; gap:8px; align-items:center; }
  .status { padding:16px; border:1px solid var(--divider-color); border-radius:12px; color:var(--secondary-text-color); }
  .result-panel { display:grid; gap:16px; }
  .wide { grid-column:1/-1; } .scenario-tabs { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,165px),1fr)); gap:8px; }
  .scenario-tabs button[aria-pressed="true"] { border-color:var(--primary-color); box-shadow:inset 0 -2px 0 var(--primary-color); }
  dl { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,170px),1fr)); gap:12px; margin:0; }
  dl .stat { margin:0; } dt,dd { margin:0; } dt { font-size:13px; color:var(--secondary-text-color); } dd { font-size:22px; font-weight:600; overflow-wrap:anywhere; }
  @container(max-width:680px) { .hero,.scenario-tabs { grid-template-columns:repeat(2,minmax(0,1fr)); } .body { gap:16px; } .stat { padding:12px; } }
  @container(max-width:350px) { .filters { grid-template-columns:1fr; } }
`;

const ANALYTICS_STYLE = `
  ha-card { background:var(--primary-background-color,var(--card-background-color)); }
  .body.dashboard { max-width:1420px; padding:clamp(12px,2.1vw,28px); gap:18px; }
  .dashboard > .body { box-sizing:border-box; width:100%; min-width:0; max-width:none; margin:0; justify-self:stretch; }
  .dashboard > .body > * { min-width:0; }
  .dashboard .analysis-content { grid-template-columns:minmax(0,1fr); }
  .dashboard .hero { grid-template-columns:repeat(3,minmax(0,1fr)); }
  .dashboard .hero .stat:nth-child(2) { border-top:3px solid var(--eco-forecast); }
  .dashboard .hero .stat:nth-child(3) { border-top:1px solid var(--divider-color); }
  .dashboard .hero .stat { min-height:0; }
  .dashboard .hero .stat small { font-size:12px; }
  .dashboard .analysis-grid { grid-template-columns:minmax(0,3fr) minmax(230px,1fr); align-items:start; }
  .dashboard .chart-panel { align-self:start; }
  .dashboard .analysis-aside { min-width:0; }
  .dashboard .outlook-panel[open] > summary { margin-bottom:12px; }
  .forecast-check { display:grid; gap:5px; padding-top:14px; margin-top:14px; border-top:1px solid var(--divider-color); }
  .forecast-check h4 { margin:0; font-size:14px; }
  .forecast-check strong { font-size:20px; font-variant-numeric:tabular-nums; overflow-wrap:anywhere; }
  .diagnostic-groups { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); align-items:start; gap:12px; }
  .diagnostic-group { padding:14px; border:1px solid var(--divider-color); border-radius:12px; min-width:0; background:var(--card-background-color); }
  .diagnostic-group h3 { margin:0 0 8px; font-size:15px; }
  .diagnostic-group p { margin-top:10px; }
  .diagnostic-list { display:block; margin:0; }
  .diagnostic-row { display:grid; grid-template-columns:minmax(0,1fr) minmax(0,auto); align-items:baseline; gap:12px; padding:8px 0; border-top:1px solid var(--divider-color); }
  .diagnostic-row dt { color:var(--secondary-text-color); font-size:13px; overflow-wrap:anywhere; }
  .diagnostic-row dd { font-size:14px; font-weight:600; text-align:end; font-variant-numeric:tabular-nums; overflow-wrap:anywhere; }
  .dashboard .technical-panel > summary { font-size:14px; }
  .dashboard .reference-comparison { margin:0; }

  .dashboard .heading { padding:4px 0; gap:14px; }
  .dashboard .heading ha-icon { background:var(--secondary-background-color); border:1px solid var(--divider-color); border-radius:14px; padding:12px; color:var(--primary-text-color); }
  .dashboard .heading h2 { font-size:clamp(24px,3vw,34px); font-weight:700; letter-spacing:-.035em; }
  .area-nav { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,125px),1fr)); gap:8px; }
  .area-nav button { display:flex; align-items:center; gap:8px; text-align:start; min-height:49px; font-size:13px; overflow-wrap:anywhere; }
  .area-nav ha-icon { flex:none; --mdc-icon-size:20px; color:var(--secondary-text-color); }
  .area-nav button[aria-pressed="true"] { border-color:var(--primary-color); background:var(--secondary-background-color); box-shadow:inset 0 -3px 0 var(--primary-color); }
  .area-nav button[aria-pressed="true"] ha-icon { color:var(--primary-text-color); }
  .filter-panel { display:grid; grid-template-columns:minmax(0,1fr) auto; align-items:end; gap:12px; padding:14px; border:1px solid var(--divider-color); border-radius:14px; background:var(--card-background-color); }
  .filter-panel .actions { justify-content:flex-end; }
  .dashboard .stat { box-shadow:0 2px 6px rgba(0,0,0,.035); }
  .dashboard .hero { gap:12px; align-items:stretch; }
  .dashboard .hero .stat { min-height:0; align-content:start; }
  .dashboard .hero .stat strong { font-size:clamp(21px,3vw,32px); line-height:1.15; }
  .dashboard .hero .stat:first-child { border-top:3px solid var(--eco-teal); }
  .dashboard .hero .stat:nth-child(2) { border-top:3px solid var(--eco-forecast); }
  .dashboard .hero .stat small { line-height:1.4; }
  .analysis-label { display:flex; align-items:baseline; flex-wrap:wrap; justify-content:space-between; gap:8px; }
  .analysis-label h3 { margin:0; font-size:20px; letter-spacing:-.02em; }
  .analysis-label p { font-variant-numeric:tabular-nums; }
  .analysis-grid { display:grid; gap:14px; }
  .analysis-aside { display:grid; gap:14px; align-content:start; min-width:0; }
  .dashboard .chart-panel,.quality-panel,.outlook-panel,.dashboard .disclosure { background:var(--card-background-color); border:1px solid var(--divider-color); border-radius:14px; padding:18px; min-width:0; }
  .chart-heading { display:flex; justify-content:space-between; align-items:baseline; gap:8px; }
  .chart-unit { font-size:12px; color:var(--secondary-text-color); }
  .chart-scroll { overflow-x:auto; min-width:0; }
  .dashboard .chart-panel svg { display:block; min-width:460px; width:100%; overflow:visible; min-height:0; }
  .gridline { stroke:var(--divider-color); stroke-dasharray:2 4; opacity:.65; }
  .quality-value { font-size:27px; font-weight:650; letter-spacing:-.035em; margin:4px 0 8px; }
  .quality-track { height:7px; background:var(--secondary-background-color); border-radius:8px; overflow:hidden; }
  .quality-fill { height:100%; background:var(--eco-teal); border-radius:8px; }
  .quality-panel p { margin-top:8px; }
  .outlook-row { display:flex; justify-content:space-between; align-items:baseline; gap:8px; padding:8px 0; border-top:1px solid var(--divider-color); font-size:13px; }
  .outlook-row strong { text-align:end; font-variant-numeric:tabular-nums; overflow-wrap:anywhere; }
  .outlook-row span { color:var(--secondary-text-color); }
  .dashboard .disclosure { padding:16px 18px; }
  .dashboard .disclosure summary { font-size:15px; }
  .dashboard .disclosure[open] > summary { padding-bottom:12px; border-bottom:1px solid var(--divider-color); }
  .dashboard .status { background:var(--card-background-color); }
  .dashboard .legend { gap:12px; }
  .weather-windows { display:grid; gap:8px; }
  .weather-windows h4 { margin:0; font-size:14px; }
  .weather-window { display:grid; gap:4px; padding:10px 12px; border:1px solid var(--divider-color); border-radius:10px; min-width:0; }
  .weather-window strong { font-size:13px; font-variant-numeric:tabular-nums; }
  .weather-window p { overflow-wrap:anywhere; }
  @container(max-width:940px) { .dashboard .analysis-grid { grid-template-columns:minmax(0,1fr); } .analysis-aside { grid-template-columns:repeat(2,minmax(0,1fr)); } }
  @container(max-width:680px) { .filter-panel { grid-template-columns:1fr; } .filter-panel .actions { justify-content:flex-start; } .analysis-aside,.diagnostic-groups { grid-template-columns:minmax(0,1fr); } .dashboard .hero { grid-template-columns:repeat(2,minmax(0,1fr)); } .dashboard .hero .stat:last-child { grid-column:1/-1; } .area-nav { grid-template-columns:repeat(2,minmax(0,1fr)); } .dashboard .chart-panel,.quality-panel,.outlook-panel { padding:14px; } }
  @container(max-width:380px) { .dashboard .hero { grid-template-columns:minmax(0,1fr); } }
`;

function areaIcon(id, kind) {
  if (kind === "battery") return "mdi:battery-high";
  if (kind === "solar") return "mdi:solar-power";
  return ({ household: "mdi:home-lightning-bolt-outline", grid: "mdi:transmission-tower", solar: "mdi:solar-power", heat_pump: "mdi:heat-pump-outline", wallbox: "mdi:car-electric-outline" })[id] || "mdi:power-plug-outline";
}

export function qualityGuidance(result, t) {
  const valid = result.valid_hours;
  const expected = result.expected_hours;
  const messages = [];
  if (Number.isInteger(valid) && Number.isInteger(expected) && expected > 0) {
    if (valid === 0) messages.push(result.model === "weekday_ratio" ? t.gapsRatio : t.gapsNoHours);
    else if (valid < expected) messages.push(t.gapsHours.replace("{missing}", String(expected - valid)).replace("{expected}", String(expected)));
  } else if (result.coverage_percent < 100) messages.push(t.gaps);
  if (result.next_week_total == null) messages.push(t.gapsForecast);
  return messages;
}

function qualityPanel(result, t, format) {
  const panel = el("section", undefined, "quality-panel");
  panel.append(el("h3", t.qualityTitle));
  const coverage = result.coverage_percent;
  panel.append(el("div", format(coverage, "%"), "quality-value"));
  if (typeof coverage === "number" && Number.isFinite(coverage)) {
    const track = el("div", undefined, "quality-track");
    track.setAttribute("role", "meter");
    track.setAttribute("aria-label", t.coverage);
    track.setAttribute("aria-valuemin", "0");
    track.setAttribute("aria-valuemax", "100");
    const bounded = Math.max(0, Math.min(100, coverage));
    track.setAttribute("aria-valuenow", String(bounded));
    const fill = el("div", undefined, "quality-fill"); fill.style.width = bounded + "%";
    track.append(fill); panel.append(track);
  } else panel.append(el("p", t.coverageMissing));
  panel.append(el("p", t.fullDays + ": " + format(result.complete_days, "/ 28")));
  for (const message of qualityGuidance(result, t)) panel.append(el("p", message));
  return panel;
}

function outlookPanel(result, t, format, unit, locale, open = false) {
  const panel = detailsSection(t.weekAhead, open);
  panel.className = "disclosure outlook-panel";
  if (result.next_week_total == null) panel.append(el("p", t.forecastMissing));
  const dateFormat = new Intl.DateTimeFormat(locale, { weekday: "short", day: "numeric", month: "numeric", timeZone: "UTC" });
  result.next_week.forEach((value, i) => {
    const day = utcDay(result.forecast_start, i);
    const row = el("div", undefined, "outlook-row");
    const date = new Date(day + "T00:00:00Z");
    row.append(el("span", Number.isFinite(date.getTime()) ? dateFormat.format(date) : day), el("strong", Number.isFinite(value) ? format(value, unit) : t.missingDay));
    panel.append(row);
  });
  return panel;
}

function diagnosticGroup(title, entries, note = null) {
  const section = el("section", undefined, "diagnostic-group");
  section.append(el("h3", title));
  const list = el("dl", undefined, "diagnostic-list");
  for (const [label, value] of entries) {
    const row = el("div", undefined, "diagnostic-row");
    row.append(el("dt", label), el("dd", value));
    list.append(row);
  }
  section.append(list);
  if (note) section.append(el("p", note));
  return section;
}

function forecastCheck(result, t, format, unit) {
  const panel = el("div", undefined, "forecast-check");
  panel.append(el("h4", t.forecastQuality));
  if (Number.isFinite(result.mae) && result.backtest_days > 0) {
    panel.append(el("p", t.forecastError), el("strong", format(result.mae, unit)),
      el("p", t.forecastTestNote.replace("{count}", String(result.backtest_days))));
  } else panel.append(el("p", t.forecastTestMissing));
  return panel;
}

function heading(title, subtitle, icon) {
  const row = el("div", undefined, "heading");
  const symbol = el("ha-icon"); symbol.setAttribute("icon", icon);
  const words = el("div"); words.append(el("h2", title), el("p", subtitle, "subtitle"));
  row.append(symbol, words); return row;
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
      this._catalog = []; this._catalogId = ""; this._catalogCycles = ""; this._catalogMatchMessage = "";
      this._catalogSearch = "";
      this._generation = 0;
      this._status = "loading";
    }

    static getStubConfig() { return { area: "household", figure: "energy" }; }

    setConfig(config) {
      this._config = { ...config };
      this._catalogId = ""; this._catalogCycles = ""; this._catalogComparison = undefined; this._catalogMatchMessage = "";
      this._catalogSearch = "";
      this._area = config.area || "household";
      this._figure = config.figure || "energy";
      this._longTerm = config.long_term === true;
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
      this._exportError = false;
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
      this._exportError = false;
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
        if (this._longTerm && ["energy", "cost", "heat", "export", "saving", "import_cost", "cheap_saving", "distance", "charge", "discharge", "battery_saving"].includes(this._figure)) request.long_term = true;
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
        if (compare) this._catalogComparison = { ...response.result, inputs: payload };
        else {
          this._catalog = response.result.references;
          this._catalogId = ""; this._catalogCycles = "";
          try {
            const match = await this._hass.callWS({ type: DOMAIN + "/reference_match", area: this._area });
            if (generation !== this._generation) return;
            if (match.reference) { this._catalogId = match.reference.id; this._catalogCycles = ""; }
            this._catalogMatchMessage = match.reference ? "catalogMatch" : "catalogNoMatch";
          } catch {
            if (generation === this._generation) this._catalogMatchMessage = "catalogMatchUnavailable";
          }
        }
      } catch {
        if (generation === this._generation) this._catalogError = true;
      } finally {
        if (generation === this._generation) { this._busy = false; this._render(); }
      }
    }

    async _analyzeBattery() {
      const area = this._areas.find((item) => item.id === this._area);
      if (!this._hass || this._busy || area?.kind !== "battery") return;
      const generation = ++this._generation;
      this._busy = true; this._battery = undefined; this._batteryError = false; this._render();
      try {
        const [charge, discharge] = await Promise.all(["charge", "discharge"].map((figure) =>
          this._hass.callWS({ type: DOMAIN + "/analytics", area: this._area, figure })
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
        if (generation === this._generation) this._battery = { ...response.result, currency: response.currency, start: charge.history_start, end: charge.forecast_start, inputs: Object.fromEntries(Object.entries(payload).filter(([key]) => key !== "charge" && key !== "discharge")) };
      } catch {
        if (generation === this._generation) this._batteryError = true;
      } finally {
        if (generation === this._generation) { this._busy = false; this._render(); }
      }
    }

    async _analyzeWeather() {
      if (!this._hass || !this._result || this._busy) return;
      const generation = ++this._generation;
      this._busy = true; this._weather = undefined; this._weatherError = false; this._render();
      try {
        const sensor = this._weatherSensor.trim();
        const weather = this._weatherEntity.trim();
        const sensorState = this._hass.states[sensor];
        const weatherState = this._hass.states[weather];
        if (!sensor.startsWith("sensor.") || sensorState?.attributes?.device_class !== "temperature" ||
            !weather.startsWith("weather.") || !weatherState) throw new Error("Select temperature and weather entities");
        const history = await this._hass.callWS({
          type: DOMAIN + "/weather_history", area: this._area, figure: this._figure,
        });
        if (generation !== this._generation) return;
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
          demand: history.daily_demand,
          past_c: alignTemperature(rows[sensor] || [], history.history_start, history.expected_days * 24, "start", "mean", "°C"),
          future_c: alignTemperature(forecast, history.forecast_start, 168, "datetime", "temperature", weatherState.attributes.temperature_unit),
          base_c: Number(this._weatherBase),
        };
        const result = await this._hass.callWS({
          type: DOMAIN + "/decision", mode: "weather_estimate", payload: JSON.stringify(payload),
        });
        if (generation === this._generation) this._weather = { ...result.result, inputs: { temperature_sensor: sensor, weather_entity: weather, base_c: payload.base_c }, history_coverage_percent: history.complete_days / history.expected_days * 100 };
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

    _download(kind = "csv") {
      if (!this._result) return;
      let contents;
      const supplements = Object.fromEntries(Object.entries({ weather: this._weather, battery: this._battery, operation: this._operation, reference_comparison: this._catalogComparison }).filter(([, value]) => value != null));
      try { contents = kind === "json" ? jsonExport(this._result, supplements) : csvRows(this._result); }
      catch { this._exportError = true; this._render(); return; }
      const hadError = this._exportError;
      this._exportError = false;
      const url = URL_GLOBAL().createObjectURL(new Blob([contents], { type: kind === "json" ? "application/json;charset=utf-8" : "text/csv;charset=utf-8" }));
      const anchor = el("a");
      anchor.href = url;
      anchor.download = "ha-eco-analytics." + kind;
      this.shadowRoot.append(anchor);
      anchor.click();
      anchor.remove();
      window.setTimeout(() => URL_GLOBAL().revokeObjectURL(url), 1000);
      if (hadError) this._render();
    }

    _render() {
      const root = this.shadowRoot;
      if (!root) return;
      const t = texts(this._hass);
      const format = (n, unit = "") => typeof n === "number" && Number.isFinite(n)
        ? new Intl.NumberFormat(language(this._hass), { maximumFractionDigits: 2 }).format(n) + (unit ? " " + unit : "")
        : "—";
      const formatRange = (low, high) => Number.isFinite(low) && Number.isFinite(high)
        ? format(low) + " – " + format(high)
        : t.missing;
      const style = el("style");
      style.textContent = DASHBOARD_STYLE + ANALYTICS_STYLE;
      const card = el("ha-card");
      card.setAttribute("role", "region");
      card.setAttribute("aria-label", this._config.title || t.title);
      const body = el("div", undefined, "body dashboard");
      const analysisOutput = el("div", undefined, "body analysis-content"); analysisOutput.style.padding = "0";
      const additional = el("div", undefined, "body"); additional.style.padding = "0";
      const dependentButtons = [];
      const staleNotice = announce(el("p", t.inputsChanged, "status"));
      let staleNoticeShown = false;
      const invalidateSupplements = () => {
        this._operation = undefined; this._battery = undefined; this._weather = undefined;
        additional.remove();
        if (!staleNoticeShown) { body.append(staleNotice); staleNoticeShown = true; }
      };
      const invalidateAnalysis = () => {
        this._result = undefined;
        analysisOutput.remove();
        for (const button of dependentButtons) button.disabled = true;
        invalidateSupplements();
      };
      body.append(heading(this._config.title || t.title, t.analysisSubtitle, "mdi:chart-box-outline"));
      const filters = el("div", undefined, "filters");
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
        filters.append(label);
      };
      const changeArea = (id) => {
        if (id === this._area) return;
        this._area = id;
        this._catalogId = ""; this._catalogCycles = ""; this._catalogComparison = undefined; this._catalogMatchMessage = "";
        this._catalogSearch = "";
        this._reference = "";
        this._budget = "";
        this._quantity = "";
        this._quantityUnit = "";
        this._profileSource = "";
        this._profileMessage = "";
        void this._load();
      };
      const navigation = el("nav", undefined, "area-nav");
      navigation.setAttribute("aria-label", t.areaNavigation);
      const navigationAreas = this._areas.filter((item) =>
        ["household", "grid", "solar", "battery", "heat_pump", "wallbox"].includes(item.id) ||
        ["battery", "solar"].includes(item.kind),
      );
      for (const item of navigationAreas) {
        const button = el("button");
        button.disabled = this._busy;
        button.setAttribute("aria-pressed", String(this._area === item.id));
        const icon = el("ha-icon"); icon.setAttribute("icon", areaIcon(item.id, item.kind));
        button.append(icon, el("span", item.id === "battery" ? t.battery : item.name));
        button.addEventListener("click", () => changeArea(item.id));
        navigation.append(button);
      }
      if (navigation.childNodes.length) body.append(navigation);
      select(t.area, this._areas.map((a) => [a.id, a.id === "battery" ? t.battery : a.name]), this._area, changeArea);
      const area = this._areas.find((a) => a.id === this._area);
      select(t.figure, (area?.figures || []).map((f) => [f, labelFor(f, this._area, t)]), this._figure, (figure) => {
        this._figure = figure;
        this._longTerm = false;
        this._reference = "";
        this._budget = "";
        this._quantity = "";
        this._quantityUnit = "";
        this._profileSource = "";
        this._profileMessage = "";
        void this._load();
      });
      const filterPanel = el("div", undefined, "filter-panel");
      filterPanel.append(filters);
      body.append(filterPanel);
      const settings = detailsSection(t.referenceSettings, Boolean(this._settingsOpen));
      settings.addEventListener("toggle", () => { if (settings.isConnected) this._settingsOpen = settings.open; });
      const refLabel = el("label", t.reference);
      const ref = el("input");
      ref.type = "number";
      ref.step = "any";
      ref.value = this._reference;
      ref.disabled = this._busy;
      ref.addEventListener("input", () => { this._reference = ref.value; invalidateAnalysis(); });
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
        numeric(t.budget, this._budget, (v) => { this._budget = v; invalidateAnalysis(); });
      if (["energy", "cost", "heat", "saving", "export", "distance", "charge", "discharge", "import_cost", "battery_saving"].includes(this._figure))
        numeric(t.quantity, this._quantity, (v) => { this._quantity = v; invalidateAnalysis(); });
      const textInput = (name, value, limit, setter) => {
        const label = el("label", name);
        const input = el("input"); input.type = "text"; input.maxLength = limit;
        input.value = value; input.disabled = this._busy;
        input.addEventListener("input", () => setter(input.value));
        label.append(input); controls.append(label);
      };
      textInput(t.profileSource, this._profileSource, 500, (v) => { this._profileSource = v; });
      textInput(t.profileUnit, this._quantityUnit, 40, (v) => { this._quantityUnit = v; invalidateAnalysis(); });
      if (area?.kind === "device") numeric(t.operationThreshold, this._operationThreshold, (v) => { this._operationThreshold = v; invalidateSupplements(); });
      const heating = ["energy", "heat"].includes(this._figure) &&
        !["solar", "grid", "wallbox"].includes(this._area) &&
        !["battery", "solar"].includes(area?.kind);
      if (heating) {
        textInput(t.weatherSensor, this._weatherSensor, 255, (v) => { this._weatherSensor = v; invalidateSupplements(); });
        textInput(t.weatherEntity, this._weatherEntity, 255, (v) => { this._weatherEntity = v; invalidateSupplements(); });
        numeric(t.weatherBase, this._weatherBase, (v) => { this._weatherBase = v; invalidateSupplements(); });
      }
      if (area?.kind === "battery") {
        for (const [key, label] of [["capacity_kwh", "batteryCapacity"], ["start_soc", "batteryStartSoc"], ["end_soc", "batteryEndSoc"], ["period_saving", "batterySaving"], ["investment", "batteryInvestment"], ["annual_cost", "batteryAnnualCost"]]) {
          numeric(t[label], this._batteryInputs[key] || "", (v) => { this._batteryInputs[key] = v; invalidateSupplements(); });
        }
      }
      settings.append(controls);
      const actions = el("div", undefined, "actions");
      const refresh = el("button", t.refresh, "primary");
      refresh.disabled = this._busy;
      refresh.addEventListener("click", () => void this._load(true));
      const toolbar = el("div", undefined, "actions");
      const additive = ["energy", "cost", "heat", "export", "saving", "import_cost", "cheap_saving", "distance", "charge", "discharge", "battery_saving"].includes(this._figure);
      if (additive) {
        const longTermLabel = el("label");
        const longTermToggle = el("input");
        longTermToggle.type = "checkbox";
        longTermToggle.checked = this._longTerm === true;
        longTermToggle.disabled = this._busy;
        longTermToggle.addEventListener("change", () => {
          this._longTerm = longTermToggle.checked;
          void this._load();
        });
        longTermLabel.append(longTermToggle, el("span", t.longTerm));
        toolbar.append(longTermLabel);
      } else {
        this._longTerm = false;
      }
      toolbar.append(refresh);
      filterPanel.append(toolbar);
      if (area?.kind === "battery") {
        const button = el("button", t.batteryRun); button.disabled = this._busy;
        button.addEventListener("click", () => void this._analyzeBattery()); actions.append(button);
      }
      if (heating && this._result) {
        const button = el("button", t.weatherRun); button.disabled = this._busy;
        button.addEventListener("click", () => void this._analyzeWeather()); actions.append(button); dependentButtons.push(button);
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
        dependentButtons.push(download);
        const downloadJson = el("button", t.exportJson);
        downloadJson.addEventListener("click", () => this._download("json"));
        const exportPanel = detailsSection(t.downloads);
        const exportActions = el("div", undefined, "actions");
        exportActions.append(download, downloadJson); exportPanel.append(exportActions);
        settings.append(exportPanel);
        dependentButtons.push(downloadJson);
      }
      if (this._exportError) { const message = el("p", t.exportError); message.setAttribute("role", "alert"); toolbar.append(message); }
      settings.append(actions);
      if (area?.kind === "device" && this._figure === "energy") {
        const comparisonOutput = el("div");
        settings.append(el("h3", t.catalogTitle), el("p", t.catalogNote));
        const load = el("button", t.catalogLoad); load.disabled = this._busy;
        load.addEventListener("click", () => void this._referenceCatalog()); settings.append(load);
        if (this._catalogMatchMessage) settings.append(el("p", t[this._catalogMatchMessage]));
        if (this._catalog.length) {
          const searchLabel = el("label", t.catalogSearch);
          const search = el("input"); search.type = "search"; search.value = this._catalogSearch; search.disabled = this._busy;
          const noMatch = announce(el("p", ""), "status");
          searchLabel.append(search); settings.append(searchLabel, el("p", t.catalogSearchNote), noMatch);
          const label = el("label", t.catalogSelect);
          const select = el("select");
          const empty = el("option", "—"); empty.value = ""; select.append(empty);
          const filterable = [];
          for (const reference of this._catalog) {
            const provenance = reference.source_kind === "independent_measurement" ? " · " + t.catalogIndependent : "";
            const option = el("option", reference.brand + " " + reference.model + " · " + reference.capacity + provenance);
            option.value = reference.id; select.append(option);
            filterable.push({ option, text: (reference.brand + " " + reference.model + " " + reference.id).toLocaleLowerCase() });
          }
          const filterOptions = () => {
            const query = this._catalogSearch.trim().toLocaleLowerCase();
            for (const item of filterable) item.option.hidden = item.option.value !== this._catalogId && !item.text.includes(query);
            noMatch.textContent = query && !filterable.some((item) => item.text.includes(query)) ? t.catalogSearchNone : "";
          };
          search.addEventListener("input", () => { this._catalogSearch = search.value; filterOptions(); });
          filterOptions();
          select.value = this._catalogId; select.disabled = this._busy;
          select.addEventListener("change", () => { this._catalogId = select.value; this._catalogCycles = ""; this._catalogComparison = undefined; this._catalogMatchMessage = ""; this._render(); });
          label.append(select); settings.append(label);
          const chosen = this._catalog.find((item) => item.id === this._catalogId);
          if (chosen) {
            const sourcePrefix = referenceSourcePrefix(chosen.source_kind, language(this._hass));
            const source = el("a", sourcePrefix + " " + chosen.id + " · " + chosen.checked);
            source.href = chosen.source; source.target = "_blank"; source.rel = "noopener noreferrer";
            const basis = { annual_kwh: t.labelAnnual, eco_40_60_cycle: t.labelWasher, eco_cold_fill_cycle: t.labelDishwasher, weighted_drying_cycle: t.labelDryer, wash_dry_cycle: t.labelWasherDryer }[chosen.basis] || t.missing;
            settings.append(el("p", chosen.value + (chosen.basis === "annual_kwh" ? " kWh/a" : " " + t.labelCycleUnit) + " · " + basis + (chosen.energy_class ? " · " + chosen.energy_class : "")), source);
            if (chosen.source_kind === "independent_measurement" && chosen.test_conditions) settings.append(el("p", t.catalogConditions + ": " + chosen.test_conditions));
            if (chosen.basis !== "annual_kwh") {
              const cycleLabel = el("label", t.catalogCycles);
              const cycles = el("input"); cycles.type = "number"; cycles.min = "1"; cycles.step = "1";
              cycles.value = this._catalogCycles; cycles.disabled = this._busy;
              cycles.addEventListener("input", () => {
                this._catalogCycles = cycles.value; this._catalogComparison = undefined;
                comparisonOutput.replaceChildren(el("p", t.inputsChanged));
              });
              cycleLabel.append(cycles); settings.append(cycleLabel);
            }
            const compare = el("button", t.catalogCompare); compare.disabled = this._busy || !this._result;
            compare.addEventListener("click", () => void this._referenceCatalog(true)); settings.append(compare);
          }
        }
        if (this._catalogError) settings.append(announce(el("p", t.error), "alert"));
        if (this._catalogComparison) {
          const comparison = this._catalogComparison;
          comparisonOutput.append(el("p", t.catalogExpected + ": " + format(comparison.expected_week_kwh, "kWh")));
          comparisonOutput.append(el("p", t.catalogDifference + ": " + format(comparison.difference_kwh, "kWh") + " (" + format(comparison.difference_percent, "%") + ")"));
          const apply = el("button", t.catalogApply); apply.disabled = this._busy;
          apply.addEventListener("click", () => {
            if (this._catalogComparison !== comparison) { this._render(); return; }
            this._reference = String(comparison.expected_week_kwh);
            this._quantity = ""; this._quantityUnit = "";
            const sourcePrefix = referenceSourcePrefix(comparison.reference.source_kind, language(this._hass));
            this._profileSource = sourcePrefix + " " + comparison.reference.id + " · " + comparison.reference.model + " · " + comparison.reference.source;
            void this._load();
          }); comparisonOutput.append(apply);
        }
        settings.append(comparisonOutput);
      }
      if (this._profileMessage) {
        const status = el("p", t[this._profileMessage]); status.setAttribute("role", "status"); settings.append(status);
      }
      if (this._status) {
        const status = el("div", t[this._status] || t.error, "status");
        body.append(announce(status, this._status === "error" ? "alert" : "status"));
      }
      if (area?.kind === "device" && this._operationError) additional.append(announce(el("p", t.error), "alert"));
      if (area?.kind === "device" && this._operation) {
        const operation = this._operation;
        additional.append(el("h3", t.operationTitle));
        const stats = el("div", undefined, "stats");
        for (const [label, value, unit] of [
          [t.operationCount, operation.periods.length, ""],
          [t.operationExcluded, operation.excluded_periods, ""],
          [t.operationEnergy, operation.average_energy_kwh, "kWh"],
          [t.operationDuration, operation.average_duration_hours, "h"],
          [t.operationIdle, operation.idle_average_watts, "W"],
          [t.operationIdleHours, operation.idle_hours, "h"],
          [t.operationIdleEnergy, operation.idle_energy_kwh, "kWh"],
          [t.operationActive, operation.active_hours, "h"],
          [t.coverage, operation.valid_hours / operation.hours * 100, "%"],
        ]) {
          const item = el("div", undefined, "stat");
          item.append(el("span", label), el("strong", format(value, unit)));
          stats.append(item);
        }
        additional.append(stats, el("p", operation.method === "power_sensor" ? t.operationPowerNote : t.operationNote), el("p", t.operationIdleNote));
      }
      if (area?.kind === "battery" && this._batteryError) additional.append(announce(el("p", t.error), "alert"));
      if (area?.kind === "battery" && this._battery) {
        const battery = this._battery;
        additional.append(el("h3", t.batteryTitle), el("p", utcDay(battery.start, 0) + " – " + utcDay(battery.end, -1) + " (UTC)"));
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
        additional.append(stats, el("p", t.batteryNote));
      }
      const result = this._result;
      if (result) {
        const unit = metricUnit(result.figure, result.currency);
        const stats = el("div", undefined, "stats hero");
        const stat = (name, value, suffix = unit, detail = null) => {
          const item = el("div", undefined, "stat");
          item.append(el("span", name), el("strong", format(value, suffix)));
          if (detail) item.append(el("small", detail, "secondary"));
          stats.append(item);
        };
        const recentDays = Array.isArray(result.daily_history)
          ? result.daily_history.slice(-7).filter(Number.isFinite).length
          : null;
        stat(
          t.recent,
          result.recent_week,
          unit,
          recentDays === null ? null : t.recentCoverage.replace("{count}", String(recentDays))
        );
        stat(t.future, result.next_week_total, unit, result.next_week_total == null ? t.forecastMissing : null);
        const change = Number.isFinite(result.change_percent)
          ? (result.change_percent > 0 ? "+" : "") + format(result.change_percent, "%")
          : "—";
        const comparison = el("div", undefined, "stat");
        comparison.append(el("span", t.change + " " + t.versusPrevious), el("strong", change),
          el("small", t.previousValue + ": " + format(result.previous_week, unit), "secondary"));
        stats.append(comparison);
        const analysisLabel = el("div", undefined, "analysis-label");
        analysisLabel.append(el("h3", (area?.name || result.area) + " · " + labelFor(result.figure, result.area, t)), el("p", t.periodLabel + ": " + utcDay(result.history_start, 0) + " – " + utcDay(result.forecast_start, -1)));
        analysisOutput.append(analysisLabel, stats);
        if (result.long_term) {
          const forecast = result.long_term;
          const longTermPanel = el("section", undefined, "diagnostic");
          longTermPanel.append(el("h3", t.longTermTitle));
          const longTermStats = el("div", undefined, "stats");
          for (const [label, value, suffix] of [
            [t.longTermModel, t.longTermModels[forecast.model] || forecast.model, ""],
            [t.longTermCoverage, forecast.coverage_percent, "%"],
            [t.longTermValidation, forecast.validation_windows, ""],
            [t.longTermTest, forecast.test_days, " / 28"],
            [t.future, forecast.total, unit],
            [t.longTermMae, forecast.test_mae, unit],
            [t.longTermBaseline, forecast.baseline_test_mae, unit],
            [t.rmse, forecast.test_rmse, unit],
            [t.bias, forecast.test_bias, unit],
            [t.longTermInterval, forecast.interval_test_percent, "%"],
          ]) {
            const item = el("div", undefined, "stat");
            item.append(
              el("span", label),
              el("strong", typeof value === "string" ? value : format(value, suffix)),
            );
            longTermStats.append(item);
          }
          const daily = el("ul", undefined, "daily-forecast");
          forecast.daily.forEach((value, index) => {
            const item = el("li");
            item.append(
              el("span", utcDay(result.forecast_start, index)),
              el("strong", format(value, unit)),
              el("small", formatRange(forecast.low[index], forecast.high[index])),
            );
            daily.append(item);
          });
          longTermPanel.append(longTermStats, daily, el("p", t.longTermNote));
          analysisOutput.append(longTermPanel);
        } else if (result.long_term_unavailable_reason) {
          const longTermPanel = el("section", undefined, "diagnostic");
          const reason = result.long_term_unavailable_reason === "history"
            ? t.longTermUnavailableHistory
            : t.longTermUnavailableCoverage;
          longTermPanel.append(el("h3", t.longTermTitle), el("p", reason));
          analysisOutput.append(longTermPanel);
        }
        const dates = [...result.daily_history.map((_, i) => utcDay(result.history_start, i).slice(5)), ...result.next_week.map((_, i) => utcDay(result.forecast_start, i).slice(5))];
        const analysisGrid = el("div", undefined, "analysis-grid");
        const chart = dailyChart(result.daily_history, result.next_week, dates, t, format, unit, t.chartTitle, t.actual, result.forecast_low || [], result.forecast_high || []);
        const aside = el("div", undefined, "analysis-aside");
        const quality = qualityPanel(result, t, format);
        quality.append(forecastCheck(result, t, format, unit));
        const outlook = outlookPanel(result, t, format, unit, language(this._hass), Boolean(this._outlookOpen));
        outlook.addEventListener("toggle", () => { if (outlook.isConnected) this._outlookOpen = outlook.open; });
        aside.append(quality, outlook);
        analysisGrid.append(chart, aside); analysisOutput.append(analysisGrid);
        if (result.figure === "cheap_saving") analysisOutput.append(el("p", t.tariffSavingNote));
        const diagnostic = detailsSection(t.diagnostics, Boolean(this._diagnosticsOpen));
        diagnostic.addEventListener("toggle", () => { if (diagnostic.isConnected) this._diagnosticsOpen = diagnostic.open; });
        const referenceEntries = [];
        if (result.quantity != null) referenceEntries.push([t.normalized, format(result.normalized_week, unit + "/" + (this._quantityUnit || (language(this._hass).startsWith("de") ? "Einheit" : "unit")))]);
        if (result.reference != null) referenceEntries.push([t.difference, format(result.reference_difference, result.quantity != null ? "" : unit)]);
        if (result.budget != null) referenceEntries.push([t.budgetDifference, format(result.budget_difference, unit)]);
        if (referenceEntries.length) {
          const reference = diagnosticGroup(t.comparisonTitle, referenceEntries);
          reference.className = "diagnostic-group reference-comparison";
          analysisOutput.append(reference);
        }
        const groups = el("div", undefined, "diagnostic-groups");
        groups.append(diagnosticGroup(t.backtestTitle, [
          [t.coverage, format(result.coverage_percent, "%")],
          [t.complete, format(result.complete_days, "/ 28")],
          [t.accuracy, format(result.backtest_days, "/ 7")],
          [t.mae, format(result.mae, unit)],
          [t.rmse, format(result.rmse, unit)],
          [t.bias, format(result.bias, unit)],
        ]));
        groups.append(diagnosticGroup(t.rollingTitle, [
          [t.rollingTestWindows, format(result.rolling_test_windows, "/ 2")],
          [t.rollingTestDays, format(result.rolling_test_days, "/ 14")],
          [t.rollingMae, format(result.rolling_mae, unit)],
          [t.rollingRmse, format(result.rolling_rmse, unit)],
          [t.rollingBias, format(result.rolling_bias, unit)],
        ], t.rollingNote));
        const rangeEntries = [[t.unusual, format(result.unusual_days.length, "/ 7")]];
        if (result.range_test_days != null) rangeEntries.push(
          [t.rangeTestDays, format(result.range_test_days, "/ 7")],
          [t.rangeTestCoverage, format(result.range_test_percent, "%")],
        );
        rangeEntries.push(
          [t.forecastIntervalSamples, format(result.forecast_interval_samples, "/ 28")],
          [t.intervalTestDays, format(result.interval_test_days, "/ 7")],
          [t.intervalTestCoverage, format(result.interval_test_percent, "%")],
        );
        const ranges = diagnosticGroup(t.rangeTitle, rangeEntries, result.forecast_interval_samples >= 14 ? t.forecastIntervalNote : t.forecastIntervalUnavailable);
        if (result.range_test_days != null) ranges.append(el("p", t.rangeTestNote));
        groups.append(ranges);
        if (result.model === "weekday_mean") groups.append(diagnosticGroup(t.scenariosTitle, [
          [t.scenario30, format(result.scenario_30_days, unit)],
          [t.scenario365, format(result.scenario_365_days, unit)],
        ], t.scenarioNote));
        const technical = detailsSection(t.technicalDetails, Boolean(this._technicalOpen));
        technical.className = "disclosure technical-panel";
        technical.addEventListener("toggle", () => { if (technical.isConnected) this._technicalOpen = technical.open; });
        technical.append(groups);
        diagnostic.append(technical);
        const wrapper = el("div", undefined, "table");
        const table = el("table");
        const caption = el("caption", t.dailyTable, "visually-hidden");
        table.append(caption);
        const head = el("thead");
        const headings = el("tr");
        for (const title of [
          t.date,
          t.dataType,
          t.valueColumn + (unit ? " (" + unit + ")" : ""),
          t.intervalAndRange + (unit ? " (" + unit + ")" : ""),
        ]) {
          const heading = el("th", title);
          heading.setAttribute("scope", "col");
          headings.append(heading);
        }
        head.append(headings);
        table.append(head);
        const rows = el("tbody");
        for (let day = 0; day < result.daily_history.length; day++) {
          const row = el("tr");
          const dateHeading = el("th", utcDay(result.history_start, day));
          dateHeading.setAttribute("scope", "row");
          row.append(
            dateHeading,
            el("td", t.actual),
            el("td", result.daily_history[day] == null ? t.missingDay : format(result.daily_history[day])),
            el("td", t.notApplicable),
          );
          rows.append(row);
        }
        for (let day = 0; day < result.next_week.length; day++) {
          const row = el("tr");
          const dateHeading = el("th", utcDay(result.forecast_start, day));
          dateHeading.setAttribute("scope", "row");
          const ranges = el("td");
          ranges.append(
            el("span", formatRange(result.forecast_low?.[day], result.forecast_high?.[day])),
            el("small", t.range + ": " + formatRange(result.historical_low?.[day], result.historical_high?.[day]), "secondary"),
          );
          row.append(
            dateHeading,
            el("td", t.predicted),
            el("td", result.next_week[day] == null ? t.missingDay : format(result.next_week[day])),
            ranges,
          );
          rows.append(row);
        }
        table.append(rows);
        wrapper.append(table);
        const dailyDetails = detailsSection(t.dailyTable);
        dailyDetails.append(wrapper);
        diagnostic.append(dailyDetails, el("p", t.note));
        analysisOutput.append(diagnostic);
        if (heating && this._weatherError) additional.append(announce(el("p", t.error), "alert"));
        if (heating && this._weather) {
          const weather = this._weather;
          additional.append(el("h3", t.weatherTitle));
          if (!weather.model) additional.append(el("p", t.weatherNoModel));
          const summary = el("div", undefined, "stats");
          const item = (name, value, suffix = "") => {
            const node = el("div", undefined, "stat");
            node.append(el("span", name), el("strong", format(value, suffix))); summary.append(node);
          };
          const bestWindowDays = weather.best_window_days || 28;
          const bestWindow = weather.window_comparisons?.find((row) => row.window_days === weather.best_window_days);
          item(t.weatherWindow, weather.best_window_days, "d");
          item(t.weatherSelectedWindow, weather.selected_window_days, "d");
          item(t.weatherTrainingCoverage, bestWindow?.training_coverage_percent, "%");
          item(t.weatherSelectionTrain, weather.selection_train_days, `/ ${bestWindowDays - 14}`);
          item(t.weatherSelectionDays, weather.selection_days, "/ 7");
          item(t.weatherSelectionMae, weather.selection_mae, unit);
          item(t.weatherBaselineSelectionMae, weather.baseline_selection_mae, unit);
          item(t.weatherTrain, weather.train_days, `/ ${bestWindowDays - 7}`); item(t.weatherTest, weather.test_days, "/ 7");
          item(t.mae, weather.test_mae, unit); item(t.baselineError, weather.baseline_mae, unit);
          item(t.rmse, weather.test_rmse, unit); item(t.baselineRmse, weather.baseline_rmse, unit);
          item(t.bias, weather.test_bias, unit); item(t.baselineBias, weather.baseline_bias, unit);
          item(t.weatherSlope, weather.model?.kwh_per_degree_day, "kWh");
          item(t.weatherBaseLoad, weather.model?.base_kwh, "kWh");
          item(t.future, weather.total, unit); item(t.weatherExtrapolated, weather.extrapolated_days.length);
          for (let day = 0; day < weather.daily.length; day++) item(utcDay(result.forecast_start, day), weather.daily[day], unit);
          additional.append(summary);
          if (weather.window_comparisons?.length > 1) {
            const comparisons = el("section", undefined, "weather-windows");
            comparisons.append(el("h4", t.weatherWindowComparison));
            for (const window of weather.window_comparisons) {
              const row = el("div", undefined, "weather-window");
              row.append(
                el("strong", `${window.window_days} d · ${format(window.training_coverage_percent, "%")}`),
                el("p", `${t.weatherValidation} (${window.validation_days}/7): ${format(window.validation_mae, unit)} / ${format(window.baseline_validation_mae, unit)}`),
                el("p", `${t.weatherIndependentTest} (${window.test_days}/7): ${format(window.test_mae, unit)} / ${format(window.baseline_test_mae, unit)}`),
              );
              comparisons.append(row);
            }
            additional.append(comparisons);
          }
          additional.append(el("p", t.weatherNote), el("p", t.weatherBiasNote));
        }
        if (result.adaptive) {
          const adaptive = result.adaptive;
          groups.append(diagnosticGroup(t.adaptiveTitle, [
            [t.adaptiveModel, t[adaptive.model] || adaptive.model],
            [t.adaptiveTotal, format(adaptive.total, unit)],
            [t.selectionDays, format(adaptive.selection_days, "/ 7")],
            [t.adaptiveDays, format(adaptive.test_days, "/ 7")],
            [t.adaptiveError, format(adaptive.test_mae, unit)],
            [t.baselineError, format(adaptive.baseline_test_mae, unit)],
            [t.adaptiveRmse, format(adaptive.test_rmse, unit)],
            [t.baselineRmse, format(adaptive.baseline_test_rmse, unit)],
            [t.adaptiveBias, format(adaptive.test_bias, unit)],
            [t.baselineBias, format(adaptive.baseline_test_bias, unit)],
          ], t.adaptiveNote));
          const selectionModels = ["mean", "recent_weighted", "last_week"]
            .filter((model) => Number.isFinite(adaptive.selection_mae?.[model]));
          if (selectionModels.length) {
            const scores = detailsSection(t.selectionScores);
            const table = el("table");
            const head = el("thead");
            const headings = el("tr");
            headings.append(el("th", t.selectionModel), el("th", t.selectionMae));
            head.append(headings);
            table.append(head);
            const rows = el("tbody");
            for (const model of selectionModels) {
              const row = el("tr");
              row.append(
                el("td", t[model]),
                el("td", format(adaptive.selection_mae[model], unit)),
              );
              rows.append(row);
            }
            table.append(rows);
            scores.append(table);
            technical.append(scores);
          }
        }

      }
      if (analysisOutput.childNodes.length) body.append(analysisOutput);
      if (additional.childNodes.length) body.append(additional);
      body.append(settings);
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
        interval_prices: "", interval_surplus: "", interval_start: "", interval_duration: "1", interval_reference: "0", interval_slots: "96", interval_earliest: "", interval_latest: "", interval_profile: "", portfolio_devices: "[]", portfolio_storage: "", portfolio_power_limit: "",
        price_time_field: "start", price_value_field: "value", surplus_time_field: "start", surplus_value_field: "value",
        reference_start: "0", start: "", investment: "", grants: "0",
        annual_saving: "", annual_cost: "0", growth_pct: "0", degradation_pct: "0",
        loan_amount: "0", loan_interest_pct: "0", loan_years: "0",
        pessimistic_annual_saving: "", optimistic_annual_saving: "",
        discount_pct: "0", years: "25", replacement_year: "0", replacement_cost: "0",
        energy_list: "", fixed_price: "", fixed_fee: "0", dynamic_fee: "0", intensity: "",
        price_entity: "", price_attribute: "forecast", price_unit: "currency",
        surplus_entity: "", surplus_attribute: "forecast", surplus_unit: "kWh", forecast_hours: "48", base_load: "",
        generation_entity: "", generation_attribute: "forecast", generation_unit: "kWh", demand_entity: "", demand_attribute: "forecast", demand_unit: "kWh",
        nordpool_area: "", nordpool_config_entry: "", nordpool_multiplier: "1", nordpool_fee: "0",
      };
      this._generation = 0;
      this._gridOnly = false;
      this._nordPoolEntries = [];
      this._nordPoolEntriesLoaded = false;
      this._economicProfiles = [];
      this._economicProfilesLoaded = false;
      this._economicProfilesError = false;
      this._economicSelected = "";
      this._economicAppliedSource = "";
    }
    static getStubConfig() { return { mode: "schedule" }; }
    setConfig(config) {
      this._config = { ...config };
      this._mode = ["schedule", "schedule_intervals", "portfolio", "economics", "tariffs", "emissions"].includes(config.mode) ? config.mode : "schedule";
      this._gridOnly = config.grid_only === true;
      this._economicSelected = config.economic_profile || "";
      for (const key of Object.keys(this._values)) {
        if (config[key] != null) {
          this._values[key] = ["portfolio_devices", "portfolio_storage"].includes(key)
            ? typeof config[key] === "string" ? config[key] : JSON.stringify(config[key])
            : Array.isArray(config[key]) ? serializeSeries(config[key]) : String(config[key]);
        }
      }
      this._result = undefined;
      this._error = false;
      this._render();
    }
    set hass(value) {
      const firstUpdate = !this._hass;
      const changed = language(this._hass) !== language(value);
      this._hass = value;
      if (firstUpdate || changed || !this.shadowRoot.firstChild) this._render();
      if (firstUpdate) void this._loadNordPoolEntries();
      if (this._mode === "economics") void this._loadEconomicProfiles();
    }
    connectedCallback() { this._render(); }
    disconnectedCallback() { this._generation++; this._busy = false; }
    getCardSize() { return 7; }

    async _loadNordPoolEntries() {
      if (!this._hass || this._nordPoolEntriesLoaded) return;
      this._nordPoolEntriesLoaded = true;
      try {
        const entries = await this._hass.callWS({ type: "config_entries/get" });
        this._nordPoolEntries = entries
          .filter((entry) => entry.domain === "nordpool" && entry.state === "loaded")
          .map(({ entry_id, title }) => ({ id: entry_id, title }))
          .sort((left, right) => left.title.localeCompare(right.title));
      } catch {
        this._nordPoolEntries = [];
      }
      this._render();
    }

    async _loadEconomicProfiles() {
      if (!this._hass || this._economicProfilesLoaded) return;
      this._economicProfilesLoaded = true;
      try {
        const info = await this._hass.callWS({ type: DOMAIN + "/figures" });
        this._economicProfiles = info.economic_profiles || [];
        const ready = this._economicProfiles.filter((profile) => profile.status === "ready");
        const selected = this._economicProfiles.find((profile) => profile.id === this._economicSelected)
          || (ready.length === 1 ? ready[0] : null);
        if (selected && !this._values.investment.trim() && !this._values.annual_saving.trim())
          this._applyEconomicProfile(selected);
      } catch {
        this._economicProfilesError = true;
      }
      this._render();
    }

    _applyEconomicProfile(profile) {
      this._economicSelected = profile.id;
      this._economicAppliedSource = profile.source || "";
      this._values.investment = profile.investment === null ? "" : String(profile.investment);
      this._values.annual_saving = profile.annual_saving === null ? "" : String(profile.annual_saving);
      this._result = undefined;
      this._error = false;
    }

    async _getNordPoolActionResponse(start, slots, area, configEntry) {
      if (!area) throw new Error("Select a Nord Pool area");
      const timeZone = this._hass.config.time_zone || "UTC";
      const dateAt = (timestamp) => new Intl.DateTimeFormat("sv-SE", {
        timeZone, year: "numeric", month: "2-digit", day: "2-digit",
      }).format(new Date(timestamp));
      const currentDate = dateAt(Date.now());
      const lastDate = dateAt(Date.parse(start) + (slots - 1) * 900000);
      const nextDate = (date) => {
        const value = new Date(`${date}T00:00:00Z`);
        value.setUTCDate(value.getUTCDate() + 1);
        return value.toISOString().slice(0, 10);
      };
      const latestDate = nextDate(currentDate);
      if (dateAt(Date.parse(start)) > latestDate) throw new Error("Nord Pool forecast date is not available");
      const rows = [];
      let date = dateAt(Date.parse(start));
      let unavailableTomorrow = false;
      while (date <= lastDate && date <= latestDate) {
        try {
          const serviceData = {
            config_entry: configEntry,
            date,
            areas: [area],
          };
          if (this._hass.config.currency) serviceData.currency = this._hass.config.currency;
          const result = await this._hass.callWS({
            type: "call_service", domain: "nordpool", service: "get_prices_for_date",
            service_data: serviceData, return_response: true,
          });
          const dayRows = result.response?.[area];
          if (!Array.isArray(dayRows)) throw new Error("Nord Pool returned no prices for the selected area");
          rows.push(...dayRows);
        } catch (error) {
          if (date > currentDate) {
            unavailableTomorrow = true;
            break;
          }
          throw error;
        }
        date = nextDate(date);
      }
      this._nordPoolWarning = unavailableTomorrow
        ? "nordpoolTomorrowUnavailable"
        : lastDate > latestDate ? "nordpoolDateLimit" : "";
      return { [area]: rows };
    }

    async _loadForecast() {
      if (!this._hass || this._busy) return;
      const generation = ++this._generation;
      const v = this._values;
      this._busy = true; this._error = false; this._result = undefined; this._forecastInfo = undefined; this._nordPoolWarning = ""; this._render();
      try {
        const attribute = (entity, name) => {
          const value = this._hass.states[entity.trim()]?.attributes?.[name.trim()];
          if (!value || typeof value !== "object" || (!intervalMode && Array.isArray(value))) throw new Error("Missing forecast mapping");
          return value;
        };
        const intervalMode = this._mode === "schedule_intervals" || this._mode === "portfolio";
        const step = intervalMode ? 900000 : 3600000;
        const start = new Date(Math.ceil(Date.now() / step) * step).toISOString();
        const payloadSlots = Number(v.interval_slots);
        if (intervalMode && (!Number.isInteger(payloadSlots) || payloadSlots < 1 ||
            payloadSlots > (this._mode === "portfolio" ? 192 : 672))) throw new Error("Invalid interval count");
        const nordpoolArea = v.nordpool_area.trim();
        const nordpoolConfigEntry = v.nordpool_config_entry.trim();
        const hasNordPoolSettings = intervalMode && (nordpoolArea || nordpoolConfigEntry);
        const fee = Number(v.nordpool_fee);
        const multiplier = Number(v.nordpool_multiplier);
        if (hasNordPoolSettings && (!v.nordpool_fee.trim() || !Number.isFinite(fee) ||
            !v.nordpool_multiplier.trim() || !Number.isFinite(multiplier) || multiplier < 0 || multiplier > 10))
          throw new Error("Invalid Nord Pool tariff adjustment");
        if (nordpoolConfigEntry && !nordpoolArea) throw new Error("Select a Nord Pool area");
        const nordpoolAction = intervalMode && v.nordpool_config_entry.trim();
        const payload = {
          start, prices: nordpoolAction
            ? await this._getNordPoolActionResponse(start, payloadSlots, nordpoolArea, nordpoolConfigEntry)
            : attribute(v.price_entity, v.price_attribute),
          price_unit: v.price_unit.trim(), surplus_unit: v.surplus_unit.trim(),
        };
        if (intervalMode) {
          payload.slots = payloadSlots;
          if (nordpoolArea) {
            const normalized = await this._hass.callWS({ type: DOMAIN + "/decision", mode: "nordpool_inputs", payload: JSON.stringify({
              start, slots: payload.slots, area: nordpoolArea, response: payload.prices, per_kwh_fee: fee, price_multiplier: multiplier,
            }) });
            if (generation !== this._generation) return;
            payload.prices = Object.fromEntries(normalized.result.prices.map((price, index) => [new Date(Date.parse(start) + index * 900000).toISOString(), price]));
            payload.price_unit = "currency";
          }
          payload.price_timestamp_field = v.price_time_field.trim(); payload.price_value_field = v.price_value_field.trim();
          payload.surplus_timestamp_field = v.surplus_time_field.trim(); payload.surplus_value_field = v.surplus_value_field.trim();
        }
        else payload.hours = Number(v.forecast_hours);
        if (v.surplus_entity.trim() && (v.generation_entity.trim() || v.demand_entity.trim()) && intervalMode) throw new Error("Choose one surplus source");
        if (v.surplus_entity.trim()) payload.surplus = attribute(v.surplus_entity, v.surplus_attribute);
        else if (intervalMode && (v.generation_entity.trim() || v.demand_entity.trim())) {
          payload.generation = attribute(v.generation_entity, v.generation_attribute);
          payload.base_demand = attribute(v.demand_entity, v.demand_attribute);
          payload.generation_unit = v.generation_unit.trim(); payload.base_demand_unit = v.demand_unit.trim();
          payload.generation_timestamp_field = v.surplus_time_field.trim(); payload.generation_value_field = v.surplus_value_field.trim();
          payload.base_demand_timestamp_field = v.surplus_time_field.trim(); payload.base_demand_value_field = v.surplus_value_field.trim();
        }
        else if (!intervalMode && v.base_load.trim()) {
          const estimate = await this._hass.callWS({
            type: DOMAIN + "/pv_forecast", start, hours: v.forecast_hours, base_load: v.base_load,
          });
          if (generation !== this._generation) return;
          payload.surplus = estimate.surplus;
          payload.surplus_unit = "kWh";
        }
        const response = await this._hass.callWS({
          type: DOMAIN + "/decision", mode: intervalMode ? "forecast_interval_inputs" : "forecast_inputs", payload: JSON.stringify(payload),
        });
        if (generation !== this._generation) return;
        const result = response.result;
        v[intervalMode ? "interval_start" : "start"] = result.start;
        v[intervalMode ? "interval_prices" : "prices"] = serializeSeries(result.prices);
        v[intervalMode ? "interval_surplus" : "surplus"] = result.surplus ? serializeSeries(result.surplus) : "";
        v[intervalMode ? "interval_reference" : "reference_start"] = "0";
        if (intervalMode) { v.interval_earliest = ""; v.interval_latest = ""; }
        if (result.surplus) this._gridOnly = false;
        this._forecastInfo = (intervalMode ? result.price_slots : result.price_hours) + "/" + result.prices.length +
          (result.surplus ? " · PV " + (intervalMode ? result.surplus_slots : result.surplus_hours) + "/" + result.surplus.length : "");
        if (this._nordPoolWarning) this._forecastInfo += " · " + texts(this._hass)[this._nordPoolWarning];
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
            feed_in: num("feed_in"), reference_start: num("reference_start"), grid_only: this._gridOnly };
          if (v.surplus.trim()) payload.surplus = parseSeries(v.surplus);
          if (v.start.trim() && (!/T.*(?:Z|[+-]\d\d:\d\d)$/.test(v.start) || !Number.isFinite(Date.parse(v.start))))
            throw new Error("Invalid offset-aware time");
        } else if (this._mode === "schedule_intervals") {
          payload = { prices: parseSeries(v.interval_prices), duration_slots: num("interval_duration"),
            slot_minutes: 15, feed_in: num("feed_in"), reference_start_slot: num("interval_reference") };
          if (v.interval_profile.trim()) payload.load_profile = parseSeries(v.interval_profile);
          else payload.energy = num("energy");
          if (v.interval_surplus.trim()) payload.surplus = parseSeries(v.interval_surplus);
          if (this._gridOnly) payload.grid_only = true;
          if (v.interval_earliest.trim()) payload.earliest_slot = num("interval_earliest");
          if (v.interval_latest.trim()) payload.latest_slot = num("interval_latest");
          if (v.interval_start.trim() && (!/T.*(?:Z|[+-]\d\d:\d\d)$/.test(v.interval_start) || !Number.isFinite(Date.parse(v.interval_start)) || Date.parse(v.interval_start) % 900000 !== 0))
            throw new Error("Invalid interval start");
        } else if (this._mode === "portfolio") {
          payload = { slot_minutes: 15, prices: parseSeries(v.interval_prices), feed_in: num("feed_in"),
            devices: JSON.parse(v.portfolio_devices).map((device) => {
              const entry = { id: String(device.id || ""), profile: Array.isArray(device.profile) ? device.profile : parseSeries(device.profile || "") };
              for (const key of ["earliest_slot", "latest_slot", "reference_start_slot"]) {
                if (String(device[key] ?? "").trim()) entry[key] = Number(device[key]);
              }
              return entry;
            }) };
          if (v.interval_surplus.trim()) payload.surplus = parseSeries(v.interval_surplus);
          if (this._gridOnly) payload.grid_only = true;
          if (v.portfolio_power_limit.trim()) payload.max_device_power_kw = num("portfolio_power_limit");
          if (v.portfolio_storage.trim()) {
            const storage = JSON.parse(v.portfolio_storage);
            payload.storage = Object.fromEntries(Object.entries(storage).map(([key, value]) => [key, String(value).trim() ? Number(value) : null]));
          }
          if (v.interval_start.trim() && (!/T.*(?:Z|[+-]\d\d:\d\d)$/.test(v.interval_start) || !Number.isFinite(Date.parse(v.interval_start)) || Date.parse(v.interval_start) % 900000 !== 0))
            throw new Error("Invalid interval start");
        } else if (this._mode === "economics") {
          payload = Object.fromEntries(["investment", "grants", "annual_saving", "annual_cost", "growth_pct", "degradation_pct", "discount_pct", "years", "replacement_year", "replacement_cost", "loan_amount", "loan_interest_pct", "loan_years"].map((key) => [key, num(key)]));
          for (const key of ["pessimistic_annual_saving", "optimistic_annual_saving"])
            if (String(v[key]).trim()) payload[key] = num(key);
        } else if (this._mode === "tariffs") {
          payload = { energy: parseSeries(v.energy_list), prices: parseSeries(v.prices), fixed_price: num("fixed_price"),
            fixed_fee: num("fixed_fee"), dynamic_fee: num("dynamic_fee") };
        } else {
          payload = { energy: parseSeries(v.energy_list), intensity: parseSeries(v.intensity) };
        }
        const response = await this._hass.callWS({ type: DOMAIN + "/decision", mode: this._mode === "portfolio" ? "simulate_portfolio" : this._mode, payload: JSON.stringify(payload) });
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
      style.textContent = DASHBOARD_STYLE;
      const card = el("ha-card");
      const body = el("section", undefined, "body");
      body.setAttribute("role", "region");
      body.setAttribute("aria-label", t.planTitle);
      body.append(heading(t.planTitle, t.planningNote, "mdi:calendar-clock"));
      const modes = el("div", undefined, "scenario-tabs");
      for (const key of ["schedule", "schedule_intervals", "portfolio", "economics", "tariffs", "emissions"]) {
        const button = el("button", t[key === "schedule_intervals" ? "intervals" : key]); button.disabled = this._busy;
        button.setAttribute("aria-pressed", String(this._mode === key));
        button.addEventListener("click", () => {
          this._mode = key; this._result = undefined; this._error = false; this._forecastInfo = undefined; this._render();
          if (key === "economics") void this._loadEconomicProfiles();
        });
        modes.append(button);
      }
      body.append(modes);
      const results = el("div", undefined, "body"); results.style.padding = "0";
      const invalidateResult = () => { this._result = undefined; results.remove(); };
      const form = el("div", undefined, "result-panel");
      const fields = el("div", undefined, "fields");
      const sourceFields = el("div", undefined, "fields");
      const forecastEntities = Object.entries(this._hass?.states ?? {})
        .filter(([id, state]) => id.startsWith("sensor.") && Object.values(state.attributes ?? {}).some((value) => value !== null && typeof value === "object"))
        .map(([id]) => id).sort().slice(0, 500);
      let target = fields;
      const field = (key, title, type = "number") => {
        const label = el("label", t[title], type === "textarea" ? "wide" : undefined);
        const input = el(type === "textarea" ? "textarea" : "input");
        if (type !== "textarea") { input.type = type; if (type === "number") input.step = "any"; }
        if (key === "nordpool_multiplier") { input.min = "0"; input.max = "10"; }
        label.append(input);
        if (["price_entity", "surplus_entity", "generation_entity", "demand_entity"].includes(key)) {
          const suggestions = el("datalist"); suggestions.id = "forecast-" + key;
          for (const id of forecastEntities) { const option = el("option"); option.value = id; suggestions.append(option); }
          input.setAttribute("list", suggestions.id); label.append(suggestions);
        }
        input.value = this._values[key]; input.disabled = this._busy;
        input.addEventListener("input", () => {
          this._values[key] = input.value;
          if (this._mode === "economics" && ["investment", "annual_saving"].includes(key)) this._economicAppliedSource = "";
          invalidateResult();
        });
        target.append(label);
      };
      const nordpoolEntryField = () => {
        const label = el("label", t.nordpoolConfigEntry);
        const select = el("select");
        const sensorOption = el("option", t.sensorPriceSource);
        sensorOption.value = "";
        select.append(sensorOption);
        for (const entry of this._nordPoolEntries) {
          const option = el("option", entry.title || entry.id);
          option.value = entry.id;
          select.append(option);
        }
        select.value = this._values.nordpool_config_entry;
        select.disabled = this._busy || !this._nordPoolEntries.length;
        select.addEventListener("change", () => {
          this._values.nordpool_config_entry = select.value;
          invalidateResult();
        });
        label.append(select);
        target.append(label);
        if (!this._nordPoolEntries.length) label.append(el("small", t.nordpoolConfigNone));
      };
      if (this._mode === "schedule") {
        target = sourceFields;
        field("price_entity", "priceEntity", "text"); field("price_attribute", "priceAttribute", "text");
        field("price_unit", "priceUnit", "text"); field("forecast_hours", "forecastHours");
        field("surplus_entity", "surplusEntity", "text"); field("surplus_attribute", "surplusAttribute", "text");
        field("surplus_unit", "surplusUnit", "text"); field("base_load", "nativePV");
        target = fields;
        field("prices", "priceList", "textarea"); field("surplus", "surplusList", "textarea");
        field("start", "start", "text"); field("duration", "duration"); field("energy", "energyInput");
        field("feed_in", "feedIn"); field("reference_start", "referenceStart");
        const label = el("label", t.gridOnly);
        const checkbox = el("input"); checkbox.type = "checkbox"; checkbox.checked = this._gridOnly; checkbox.disabled = this._busy;
        checkbox.addEventListener("change", () => { this._gridOnly = checkbox.checked; invalidateResult(); });
        label.append(checkbox); fields.append(label);
      } else if (this._mode === "schedule_intervals" || this._mode === "portfolio") {
        target = sourceFields;
        field("price_entity", "priceEntity", "text"); field("price_attribute", "priceAttribute", "text");
        field("price_unit", "priceUnit", "text"); field("interval_slots", "intervalSlots");
        field("nordpool_area", "nordpoolArea", "text"); nordpoolEntryField();
        field("nordpool_multiplier", "nordpoolMultiplier"); field("nordpool_fee", "nordpoolFee");
        field("surplus_entity", "surplusEntity", "text"); field("surplus_attribute", "surplusAttribute", "text");
        field("surplus_unit", "surplusUnit", "text");
        field("generation_entity", "generationEntity", "text"); field("generation_attribute", "generationAttribute", "text");
        field("generation_unit", "generationUnit", "text"); field("demand_entity", "demandEntity", "text");
        field("demand_attribute", "demandAttribute", "text"); field("demand_unit", "demandUnit", "text");
        field("price_time_field", "priceTimeField", "text"); field("price_value_field", "priceValueField", "text");
        field("surplus_time_field", "surplusTimeField", "text"); field("surplus_value_field", "surplusValueField", "text");
        target = fields;
        field("interval_prices", "intervalPrices", "textarea"); field("interval_surplus", "intervalSurplus", "textarea");
        field("interval_start", "intervalStart", "text"); field("feed_in", "feedIn");
        if (this._mode === "schedule_intervals") {
          field("interval_duration", "intervalDuration"); field("energy", "energyInput");
          field("interval_reference", "intervalReference"); field("interval_earliest", "earliestSlot");
          field("interval_latest", "latestSlot"); field("interval_profile", "intervalProfile", "textarea");
        }
        else {
          field("portfolio_power_limit", "portfolioPowerLimit");
          let devices;
          try { devices = JSON.parse(this._values.portfolio_devices); } catch { devices = []; }
          if (!Array.isArray(devices)) devices = [];
          const saveDevices = () => { this._values.portfolio_devices = JSON.stringify(devices); invalidateResult(); };
          for (let index = 0; index < devices.length; index++) {
            const device = devices[index];
            const group = el("fieldset", undefined, "wide");
            group.append(el("legend", t.portfolioDevice + " " + (index + 1)));
            const groupFields = el("div", undefined, "fields");
            for (const [key, title, type] of [["id", "portfolioName", "text"], ["profile", "portfolioProfile", "text"], ["earliest_slot", "earliestSlot", "number"], ["latest_slot", "latestSlot", "number"], ["reference_start_slot", "intervalReference", "number"]]) {
              const label = el("label", t[title]); const input = el("input"); input.type = type;
              input.value = Array.isArray(device[key]) ? serializeSeries(device[key]) : String(device[key] ?? "");
              input.disabled = this._busy;
              input.addEventListener("input", () => { device[key] = input.value; saveDevices(); });
              label.append(input); groupFields.append(label);
            }
            const remove = el("button", t.portfolioRemove); remove.disabled = this._busy;
            remove.setAttribute("aria-label", t.portfolioRemove + ": " + (device.id || (index + 1)));
            remove.addEventListener("click", () => {
              devices.splice(index, 1); saveDevices(); this._render();
              setTimeout(() => this.shadowRoot.querySelector?.('[data-portfolio-add]')?.focus(), 0);
            });
            group.append(groupFields, remove); fields.append(group);
          }
          const add = el("button", t.portfolioAdd); add.disabled = this._busy || devices.length >= 8;
          add.setAttribute("data-portfolio-add", "");
          add.addEventListener("click", () => {
            devices.push({ id: "", profile: "", earliest_slot: "0", latest_slot: "", reference_start_slot: "0" });
            saveDevices(); this._render();
            setTimeout(() => this.shadowRoot.querySelectorAll?.('fieldset').item(devices.length - 1)?.querySelector('input')?.focus(), 0);
          });
          fields.append(add);
          const storageLabel = el("label", t.portfolioUseStorage); const storageCheck = el("input");
          storageCheck.type = "checkbox"; storageCheck.checked = Boolean(this._values.portfolio_storage.trim()); storageCheck.disabled = this._busy;
          storageCheck.setAttribute("data-portfolio-storage", "");
          storageCheck.addEventListener("change", () => {
            this._values.portfolio_storage = storageCheck.checked ? JSON.stringify({ capacity_kwh: "", initial_soc_kwh: "", reserve_kwh: "0", charge_power_kw: "", discharge_power_kw: "", round_trip_efficiency: "0.9" }) : "";
            invalidateResult(); this._render();
            setTimeout(() => this.shadowRoot.querySelector?.('[data-portfolio-storage]')?.focus(), 0);
          });
          storageLabel.append(storageCheck); fields.append(storageLabel);
          if (storageCheck.checked) {
            let storage;
            try { storage = JSON.parse(this._values.portfolio_storage); } catch { storage = {}; }
            for (const [key, title] of [["capacity_kwh", "portfolioCapacity"], ["initial_soc_kwh", "portfolioInitial"], ["reserve_kwh", "portfolioReserve"], ["charge_power_kw", "portfolioChargePower"], ["discharge_power_kw", "portfolioDischargePower"], ["round_trip_efficiency", "portfolioEfficiency"]]) {
              const label = el("label", t[title]); const input = el("input"); input.type = "number"; input.step = "any";
              input.value = String(storage[key] ?? ""); input.disabled = this._busy;
              input.addEventListener("input", () => { storage[key] = input.value; this._values.portfolio_storage = JSON.stringify(storage); invalidateResult(); });
              label.append(input); fields.append(label);
            }
          }
        }
        const label = el("label", t.gridOnly);
        const checkbox = el("input"); checkbox.type = "checkbox"; checkbox.checked = this._gridOnly; checkbox.disabled = this._busy;
        checkbox.addEventListener("change", () => { this._gridOnly = checkbox.checked; invalidateResult(); });
        label.append(checkbox); fields.append(label);
      } else if (this._mode === "economics") {
        if (this._economicProfilesError) fields.append(el("p", t.economicLoadError, "wide"));
        else if (this._economicProfilesLoaded && !this._economicProfiles.length) fields.append(el("p", t.economicNoAreas, "wide"));
        if (this._economicProfiles.length) {
          const label = el("label", t.economicArea);
          const select = el("select");
          const placeholder = el("option", t.economicSelectArea); placeholder.value = ""; select.append(placeholder);
          for (const profile of this._economicProfiles) {
            const option = el("option", profile.name); option.value = profile.id; select.append(option);
          }
          select.value = this._economicSelected;
          select.disabled = this._busy;
          select.addEventListener("change", () => {
            const profile = this._economicProfiles.find((item) => item.id === select.value);
            if (profile) this._applyEconomicProfile(profile);
            else { this._economicSelected = ""; this._economicAppliedSource = ""; invalidateResult(); }
            this._render();
          });
          label.append(select); fields.append(label);
          const profile = this._economicProfiles.find((item) => item.id === this._economicSelected);
          if (profile) {
            const note = profile.status === "calculating" ? t.economicCalculating
              : profile.status === "history_missing" ? t.economicHistoryMissing
              : profile.status === "investment_missing" ? t.economicInvestmentMissing
              : this._economicAppliedSource === "annualized" ? t.economicAnnualized.replace("{days}", String(profile.basis_days ?? "—"))
              : this._economicAppliedSource === "full_history" ? t.economicFullHistory : "";
            if (note) fields.append(el("p", note, "wide"));
          }
        }
        field("investment", "investment"); field("annual_saving", "annualSaving");
        const advanced = detailsSection(t.economicAdvanced, Boolean(this._economicAdvancedOpen));
        advanced.addEventListener("toggle", () => { if (advanced.isConnected) this._economicAdvancedOpen = advanced.open; });
        target = el("div", undefined, "fields");
        for (const [key, title] of [["grants","grants"],["pessimistic_annual_saving","pessimisticSaving"],["optimistic_annual_saving","optimisticSaving"],["annual_cost","annualCost"],["loan_amount","loanAmount"],["loan_interest_pct","loanInterest"],["loan_years","loanYears"],["growth_pct","growth"],["degradation_pct","degradation"],["discount_pct","discount"],["years","years"],["replacement_year","replacementYear"],["replacement_cost","replacementCost"]]) field(key, title);
        target.append(el("p", t.financeInputNote, "wide"));
        advanced.append(target);
        target = fields;
        this._economicAdvanced = advanced;
      } else {
        field("energy_list", "energyList", "textarea");
        if (this._mode === "tariffs") {
          field("prices", "priceList", "textarea"); field("fixed_price", "fixedPrice");
          field("dynamic_fee", "dynamicFee"); field("fixed_fee", "fixedFee");
        } else field("intensity", "intensityList", "textarea");
      }
      form.append(fields, el("p", this._mode === "economics" ? t.economicPlanNote : this._mode === "portfolio" ? t.portfolioNote : this._mode === "schedule_intervals" ? t.intervalNote : t.planNote));
      if (this._mode === "economics") form.append(el("p", t.economicScenarioNote));
      if (this._mode === "economics") form.append(this._economicAdvanced);
      if (this._mode === "schedule_intervals") form.append(el("p", t.profileNote));
      if (this._mode === "portfolio") form.append(el("p", t.portfolioPowerNote));
      if (this._mode === "schedule" || this._mode === "schedule_intervals" || this._mode === "portfolio") {
        const sources = detailsSection(t.sources, Boolean(this._sourcesOpen));
        sources.addEventListener("toggle", () => { if (sources.isConnected) this._sourcesOpen = sources.open; });
        sources.append(sourceFields, el("p", this._mode !== "schedule" ? t.intervalForecastNote : t.forecastNote));
        if (this._mode !== "schedule") sources.append(el("p", t.listFieldsNote));
        if (this._mode !== "schedule") sources.append(el("p", t.derivedSurplusNote));
        if (this._mode !== "schedule") sources.append(el("p", t.nordpoolNote));
        if (this._mode === "schedule") sources.append(el("p", t.nativePVNote));
        const load = el("button", t.loadForecast);
        load.disabled = this._busy || !this._hass;
        load.addEventListener("click", () => void this._loadForecast());
        sources.append(load);
        if (this._forecastInfo) sources.append(el("p", t.forecastLoaded + ": " + this._forecastInfo));
        body.append(sources);
      }
      const calculate = el("button", this._busy ? t.loading : t.calculate, "primary");
      calculate.disabled = this._busy || !this._hass;
      calculate.addEventListener("click", () => void this._calculate());
      const formActions = el("div", undefined, "actions"); formActions.append(calculate); form.append(formActions);
      if (this._error) {
        const message = el("p", t.invalid); message.setAttribute("role", "alert"); body.append(message);
      }
      if (this._result) {
        const data = this._result.result;
        const currency = this._result.currency;
        const list = el("dl");
        let supplemental;
        let recommendation;
        const format = (value, unit = "") => typeof value === "number" && Number.isFinite(value)
          ? new Intl.NumberFormat(language(this._hass), { maximumFractionDigits: 2 }).format(value) + (unit ? " " + unit : "") : "—";
        const row = (title, value) => { const tile = el("div", undefined, "stat"); tile.append(el("dt", t[title]), el("dd", value)); list.append(tile); };
        if (this._mode === "portfolio") {
          const intervalStart = this._values.interval_start.trim();
          const time = (offset) => intervalStart ? new Date(Date.parse(intervalStart) + offset * 900000).toLocaleString(language(this._hass), {timeZone: "UTC", timeZoneName: "short"}) : "+" + offset * 15 + " min";
          if (data.reference.limit_excess_kwh > 1e-9) results.append(el("p", t.portfolioReferenceOver));
          if (!data.best) results.append(el("p", t.portfolioNoFeasible));
          else {
          row("plannedCost", format(data.best.cost, currency));
          row("referenceCost", format(data.reference.cost, currency));
          row("plannedSaving", format(data.saving, currency));
          recommendation = typeof data.saving === "number" && data.saving > 0
            ? t.portfolioRecommendation.replace("{saving}", format(data.saving, currency))
            : t.noScheduleSaving;
          row("grid", format(data.best.grid_kwh, "kWh")); row("solar", format(data.best.solar_kwh, "kWh"));
          row("portfolioPeak", format(data.best.peak_device_power_kw, "kW"));
          row("portfolioBatteryCharge", format(data.best.battery_charge_kwh, "kWh"));
          row("portfolioBatteryDischarge", format(data.best.battery_discharge_kwh, "kWh"));
          if (data.best.battery_strategy) row("portfolioStrategy", data.best.battery_strategy === "price_threshold" ? t.batteryDeferred : t.batteryImmediate);
          row("portfolioLoss", format(data.best.battery_loss_kwh, "kWh"));
          row("portfolioFinalSoc", format(data.best.final_soc_kwh, "kWh"));
          const table = el("table");
          table.append(el("caption", t.portfolioTable));
          const head = el("thead"); const headingRow = el("tr");
          for (const title of [t.portfolioDevice, t.portfolioSuggested, t.portfolioReference]) headingRow.append(el("th", title));
          head.append(headingRow); table.append(head);
          const rows = el("tbody");
          for (const id of Object.keys(data.best.starts)) {
            const line = el("tr");
            const device = el("th", id); device.setAttribute("scope", "row");
            line.append(device, el("td", time(data.best.starts[id])), el("td", time(data.reference.starts[id])));
            rows.append(line);
          }
          table.append(rows);
          const wrapper = el("div", undefined, "table"); wrapper.append(table);
          supplemental = wrapper;
          if (Array.isArray(data.best.battery_discharge_slots) && data.best.battery_discharge_slots.some((value) => value > 0)) {
            const dischargeTable = el("table"); dischargeTable.append(el("caption", t.portfolioDischargeTable));
            const dischargeHead = el("thead"); const dischargeHeadRow = el("tr");
            for (const title of [t.portfolioInterval, t.portfolioBatteryDischarge + " (kWh)"]) dischargeHeadRow.append(el("th", title));
            dischargeHead.append(dischargeHeadRow); dischargeTable.append(dischargeHead);
            const dischargeRows = el("tbody");
            data.best.battery_discharge_slots.forEach((value, index) => {
              if (!(value > 0)) return;
              const line = el("tr"); const interval = el("th", time(index)); interval.setAttribute("scope", "row");
              line.append(interval, el("td", format(value))); dischargeRows.append(line);
            });
            dischargeTable.append(dischargeRows); wrapper.append(dischargeTable);
          }
          }
        } else if (this._mode === "schedule" || this._mode === "schedule_intervals") {
          if (data.best) {
            const intervalMode = this._mode === "schedule_intervals";
            const start = (intervalMode ? this._values.interval_start : this._values.start).trim();
            const minutes = intervalMode ? 15 : 60;
            const time = (offset) => start ? new Date(Date.parse(start) + offset * minutes * 60000).toLocaleString(language(this._hass), {timeZone: "UTC", timeZoneName: "short"}) : "+" + offset * minutes + " min";
            row("best", time(intervalMode ? data.best.start_slot : data.best.start_hour) + " – " + time(intervalMode ? data.best.end_slot : data.best.end_hour));
            row("plannedCost", format(data.best.cost, currency));
            row("grid", format(data.best.grid_kwh, "kWh")); row("solar", format(data.best.solar_kwh, "kWh"));
            row("referenceCost", format(data.reference?.cost, currency)); row("plannedSaving", format(data.saving, currency));
            recommendation = typeof data.saving === "number" && data.saving > 0
              ? t.scheduleRecommendation.replace("{window}", time(intervalMode ? data.best.start_slot : data.best.start_hour) + " – " + time(intervalMode ? data.best.end_slot : data.best.end_hour)).replace("{saving}", format(data.saving, currency))
              : t.noScheduleSaving;
          } else results.append(el("p", t.noWindow));
          row("validWindows", format(data.valid_windows));
        } else if (this._mode === "economics") {
          row("nominal", format(data.nominal_balance.at(-1), currency));
          row("netPresentValue", format(data.net_present_value ?? data.discounted_balance.at(-1), currency));
          row("payback", format(data.payback_year)); row("discountedPayback", format(data.discounted_payback_year));
          row("irr", format(data.irr_percent, "%"));
          if (typeof data.assumed_lifecycle_cost === "number") row("lifecycleCost", format(data.assumed_lifecycle_cost, currency));
          if (data.financing) {
            const financeList = el("dl");
            const financeRow = (title, value) => { const tile = el("div", undefined, "stat"); tile.append(el("dt", t[title]), el("dd", value)); financeList.append(tile); };
            financeRow("annualPayment", format(data.financing.annual_payment, currency));
            financeRow("totalInterest", format(data.financing.total_interest, currency));
            financeRow("equityBalance", format(data.financing.nominal_balance.at(-1), currency));
            financeRow("equityPresentValue", format(data.financing.discounted_balance.at(-1), currency));
            financeRow("equityPayback", format(data.financing.payback_year));
            financeRow("equityIrr", format(data.financing.irr_percent, "%"));
            supplemental = el("div"); supplemental.append(el("h4", t.financingTitle), financeList, el("p", t.lifecycleNote));
          } else if (typeof data.assumed_lifecycle_cost === "number") supplemental = el("p", t.lifecycleNote);
          if (data.scenarios) {
            const table = el("table");
            const head = el("thead");
            const headings = el("tr");
            for (const title of [t.scenarioCase, t.annualSaving, t.nominal, t.discounted, t.payback]) headings.append(el("th", title));
            head.append(headings); table.append(head);
            const rows = el("tbody");
            for (const key of ["pessimistic", "realistic", "optimistic"]) {
              const scenario = data.scenarios[key];
              const line = el("tr");
              line.append(el("td", t[key]), el("td", format(scenario.annual_saving, currency)),
                el("td", format(scenario.nominal_balance.at(-1), currency)),
                el("td", format(scenario.discounted_balance.at(-1), currency)),
                el("td", format(scenario.payback_year)));
              rows.append(line);
            }
            table.append(rows);
            const wrapper = el("div", undefined, "table");
            wrapper.append(table);
            results.append(el("h4", t.economicCases), wrapper, el("p", t.economicScenarioNote));
          }
        } else if (this._mode === "tariffs") {
          row("grid", format(data.energy_kwh, "kWh")); row("dynamic", format(data.dynamic_cost, currency));
          row("fixed", format(data.fixed_cost, currency)); row("plannedSaving", format(data.saving, currency));
        } else {
          row("grid", format(data.energy_kwh, "kWh")); row("carbon", format(data.emissions_kg, "kg"));
        }
        results.append(el("h3", t.results), list);
        if (recommendation) results.append(el("p", recommendation));
        if (supplemental) results.append(supplemental);
        if (this._mode === "economics" && Array.isArray(data.discounted_balance)) {
          results.append(el("p", t.irrNote));
          results.append(dailyChart(data.discounted_balance, [], data.discounted_balance.map((_, i) => String(i)), t, format, currency, t.cashflow, t.economics));
        }
      }
      if (results.childNodes.length) body.insertBefore(results, modes.nextSibling);
      body.append(form);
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
          { title: t.overview, path: "analytics", icon: "mdi:chart-box-outline", type: "panel", cards: [{ type: "custom:" + CARD }] },
          { title: t.planTitle, path: "planning", icon: "mdi:calendar-clock", type: "panel", cards: [{ type: "custom:" + PLAN_CARD }] },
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

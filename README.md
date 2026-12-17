<img src="https://raw.githubusercontent.com/phiprosoft/ha-eco/main/custom_components/electricity_lens/brand/icon.png" alt="" width="96" align="right">

# HA Eco

[![Release](https://img.shields.io/github/v/release/phiprosoft/ha-eco)](https://github.com/phiprosoft/ha-eco/releases)

**What your electricity really costs, where it comes from, and whether your
solar panels, heat pump, and electric car pay off.**

Home Assistant's energy dashboard shows what you consumed, produced, and paid.
HA Eco answers the questions that come next:

- What did each device cost me, including the solar power it used?
- How much of my grid power did I buy in cheap hours, and what did that save?
- What has each investment saved so far, and has it paid for itself yet?
- Is the whole electrification in the plus already?

It takes everything it can from the energy dashboard and computes your whole
history, hour by hour, right after setup. There is no YAML, no helper, and no
template sensor to write.

## Origin and attribution

HA Eco is an independently maintained derivative of [Electricity Lens](https://github.com/ignazhabibi/ha-electricity-lens), originally created by **ignazhabibi**.

The original project and the portions derived from it are provided under the MIT License. The original copyright and license notice are retained in [LICENSE](LICENSE). HA Eco has since been renamed, modified, and extended; see the repository history for its changes.

> [!IMPORTANT]
> HA Eco is carefully reviewed and tested, but you use it at your own
> risk. It is provided as is, without warranty (see the [license](LICENSE)).
> Its figures are computed from the data in your Home Assistant and can only be
> as right as that data. They are not financial, tax, or investment advice:
> check decisions that matter against your bills.

> [!NOTE]
> Right after setup, HA Eco computes your whole history, hour by
> hour. Depending on how many years of data Home Assistant has, this takes a
> few minutes, and on weaker hardware such as a Raspberry Pi considerably
> longer. Until then the cards say how far it is, and a restart in between
> continues where it stopped.

![The Costs view of the HA Eco dashboard: the electricity bill and the costs by source per month, key figures, the cost distribution by device, and the savings of the year](https://raw.githubusercontent.com/phiprosoft/ha-eco/main/images/costs.png)

## Contents

- [What you get](#what-you-get)
- [Requirements](#requirements)
- [Installation](#installation)
- [Setup](#setup)
- [Historical benchmarks and forecasts](#historical-benchmarks-and-forecasts)
- [The dashboard](#the-dashboard)
- [The cards](#the-cards)
- [How it calculates](#how-it-calculates)
- [Sensors and statistics](#sensors-and-statistics)
- [Changing things later](#changing-things-later)
- [FAQ](#faq)
- [Troubleshooting](#troubleshooting)
- [Known limitations](#known-limitations)
- [Removal](#removal)

## What you get

HA Eco is one package with three parts. The integration provides the
dashboard and all seven cards, so they are installed and updated together.

| Part | What it does |
|---|---|
| **The integration** | Values every hour of your energy data: consumption, solar power, and costs of the household, of each device, and of "Other"; the savings of solar, heat pump, and electric car against what they replaced. It keeps the results as long-term statistics, from your first data on. |
| **A dashboard** | A finished electricity dashboard with the views Now, Consumption, Costs, Heating, and Charging. It shows only what your household has, with no settings. |
| **Seven cards** | Power flow, economics, savings, heat meters, history, key figures, and breakdown, for your own dashboards, set up in the card editor. |

Besides, each saving is a sensor you can use in automations, for example to
get a notification when the heat pump has paid for itself.

What it covers:

| Area | Always or optional | What you see |
|---|---|---|
| Household | Always | Consumption, costs, and electricity mix of the household, each device, and Other; the electricity bill; price levels and the tariff saving |
| Solar | With solar production in the energy dashboard | Production, self-consumption, saving, payback, a home battery's part, the solar forecast |
| Heat pump | With its meters under *Individual devices* | Electricity and its costs, heat, COP, heat price, saving against the former heating, payback |
| Electric car | With the wallbox meters under *Individual devices* | Charged energy and its costs, costs per 100 km, saving against a combustion car, payback |

Everything runs locally in Home Assistant. HA Eco calls no online
service and sends no data anywhere.

## Requirements

- Home Assistant 2026.10 or newer.
- An [energy dashboard](https://my.home-assistant.io/redirect/config_energy/)
  with a grid import and an electricity price: a fixed price, a price entity,
  or a cost statistic. Dynamic tariffs such as Tibber, Octopus, or Nord Pool
  prices work through their price entity.
- For **solar**: at least one solar production source. Several sources and
  home batteries count as one solar system. A feed-in meter is recommended;
  without one all solar power counts as used in the house, and the setup warns
  about it.
- For the **heat pump** and the **electric car**: their electricity meters
  under *Individual devices* in the energy dashboard. A total meter, or the
  parts that add up to it, such as heating and hot water, or two charging
  points. Heat meters are optional.

## Installation

HA Eco is a Home Assistant custom integration. Install it through the
built-in Marketplace on Home Assistant 2026.11 or newer. On Home Assistant
2026.10, use HACS. Manual installation remains available as a fallback.

### Home Assistant 2026.11 or newer: Marketplace

1. Open **Settings › Marketplace**.
2. Select **Add from link** in the upper-right corner.
3. Enter `phiprosoft/ha-eco` under **GitHub link**, then select **Add**.
   Connect your GitHub account when the Marketplace asks.
4. Open **HA Eco** in the Marketplace and select **Install**.
5. Follow the setup flow. If it does not open automatically, go to
   **Settings › Devices & services › Add integration › HA Eco**.
6. Add the dashboard under **Settings › Dashboards › Add dashboard**:
   **Community dashboards › HA Eco**. The cards are also available in the
   card picker. No separate dashboard resource or Lovelace resource needs to
   be added; the integration serves the cards itself.

With a connected GitHub account, the Marketplace checks custom repositories
for new releases every 48 hours. Updates appear under **Settings › Updates**.
Install the HA Eco update there and follow the restart prompt.

See the [Home Assistant Marketplace documentation](https://www.home-assistant.io/integrations/marketplace/)
for details about custom repositories and updates.

### Home Assistant 2026.10: HACS

1. In HACS, open **Integrations › ⋮ › Custom repositories**.
2. Add `https://github.com/phiprosoft/ha-eco` and select **Integration** as
   the category.
3. Find **HA Eco** in HACS and select **Download**.
4. Restart Home Assistant, then add the integration under
   **Settings › Devices & services › Add integration › HA Eco**.
5. Add the dashboard under **Settings › Dashboards › Add dashboard**:
   **Community dashboards › HA Eco**.

See the [HACS custom repository instructions](https://www.hacs.dev/docs/faq/custom_repositories/).

### Manual installation

1. Open [the HA Eco repository](https://github.com/phiprosoft/ha-eco), select
   **Code › Download ZIP**, and extract the archive.
2. Copy the complete folder `custom_components/electricity_lens` into your
   Home Assistant configuration directory, so the final path is
   `config/custom_components/electricity_lens/manifest.json`. Create the
   `custom_components` directory if it does not exist. Do not copy the whole
   repository into that directory.
3. Restart Home Assistant and add **HA Eco** under
   **Settings › Devices & services › Add integration**.
4. Add the HA Eco dashboard as described above.

### Updating

- **Marketplace:** Open **Settings › Updates**, select the HA Eco update, and
  install it. The Marketplace checks custom repositories every 48 hours when
  your GitHub connection is active. Restart Home Assistant when prompted.
- **HACS:** Open HACS, find HA Eco under **Integrations**, and install the
  offered update. Restart Home Assistant afterwards.
- **Manual installation:** Download the latest ZIP and replace the existing
  `config/custom_components/electricity_lens` folder. Keep your Home Assistant
  configuration and backups, then restart Home Assistant.

Your integration settings and recorded statistics are stored by Home Assistant
and are not part of the integration folder. The past is computed in the
background right after setup; on weaker hardware this can take a while (see
the note at the top).

## Setup

The setup asks only for what Home Assistant cannot know, such as what the heat
pump cost extra or what gas cost on average. A step appears only when your
household needs it.

1. **Overview**: what the energy dashboard provides, and which savings to
   evaluate. The household is always computed; solar, heat pump, and electric
   car are optional. Nothing is preselected, and only possible categories are
   offered.
2. **Household**, optional: the **standing charge per month**, as on the
   electricity bill. It is billed by the day, as suppliers do: twelve months
   over 365 days, whatever the month, so a bill from the 12th to the 11th
   matches. It is added to the grid costs. The first value applies from the beginning.
3. **Solar**: since when it counts, and the purchase cost (optional). With a
   battery in the energy dashboard, its purchase cost too (optional), for its
   own payback; the solar payback counts both, so enter the plant's cost
   without the battery.
4. **Heat pump**:
   | Field | Description |
   |---|---|
   | Electricity consumption | The heat pump's meters from the energy dashboard's individual devices. |
   | Heat meter device (optional) | Uses a device's only enabled energy meter automatically; if it has several, select the heat meters manually to avoid double counting. |
   | Produced heat (optional) | Heat meters for the same parts as the electricity meters. An hour counts as measured when every heat meter has data for it. |
   | Former heating | Gas, heating oil, LPG, pellets, district heating, or an electric heating such as storage heaters; or none, as in a new build. Without one there is nothing to compare with: the heat pump has no saving, no saving sensors, and no place in the economics, but its heat, COP, heat price, and the Heating view. |
   | Extra cost (optional) | Extra purchase cost over the former heating, for the payback. Not with no former heating. |
5. **Heat pump, average since the first data**:
   | Field | Description |
   |---|---|
   | Price of the former heating | Average per kWh (gas, district heating, heating electricity), per litre (heating oil, LPG), or per kilogram (pellets). Also the current value from now on. Not with no former heating. |
   | COP | Only asked without heat meters, or when the heat data begins later than the electricity data; the step names until when it estimates. Later gaps use the COP measured until then. |

   The heat pump saving sensor separates cumulative measured heat
   (`measured_heat_kwh`) from heat estimated using COP (`estimated_heat_kwh`).
   Together they equal the heat calculated from hourly data. The existing
   `heat_estimated` flag indicates whether estimates were used.

   | Own electricity tariff (optional) | Only with a separate heat pump tariff. |
   | Price sensor (optional) | Replaces the average from the setup on. While it has no value, its last value counts. A unit-bearing sensor must use the configured currency per fuel unit (or cents per fuel unit); a unitless numeric helper is interpreted in that unit. Not with no former heating. |
6. **Electric car**: charging meters, what it is compared with (a combustion
   car or nothing), and the extra purchase cost over a combustion car
   (optional). Compared with nothing, as for a second car, the car has no
   saving, no saving sensors, and no place in the economics, but its charging
   costs, mix, and the Charging view.
7. **Electric car, average since the first data**: consumption of the electric
   car (measured at the wallbox, with charging losses; with several cars,
   their average), consumption of a comparable combustion car, fuel price, an
   own tariff (optional), and a fuel price sensor (optional). Compared with
   nothing, only the own tariff (optional).

Then assign areas to the new devices if you like.

## Historical benchmarks and forecasts

Add the **HA Eco Analytics** dashboard under Community dashboards, or add its
standalone card to an existing dashboard:

```yaml
type: custom:ha-eco-analytics-card
area: household
figure: energy
reference: 100
```

The card offers the areas and figures actually configured in Home Assistant,
a manual reference, historical comparisons, forecast days and observed weekday
ranges, data coverage, backtest errors, rate scenarios and CSV or JSON export.
JSON exports the selected backend analysis, including its quality indicators,
and any completed weather, battery, operating-period or reference comparison
shown for that selection. Supplied scenario inputs accompany the relevant
supplements; absent supplements are omitted rather than represented as zero.
The reference is optional and is in the same unit as the weekly figure.
The optional weather analysis compares available 28-, 90-, 180- and 365-day
histories on the same validation and independent test weeks. It needs at least
70% training coverage and five complete validation days; the test week never
selects the model. It is an estimate, not device control.
For an additive figure, an optional `quantity` divides the observed weekly
total by a user-supplied reference quantity (for example installed kWp, number
of cycles, people or square metres). Set `quantity_unit` for the label; this
is not automatic cycle detection. An optional `budget` compares the 30-day
cost scenario to a nonnegative amount. In-card entries can be saved using **Save profile** (administrator only).
One profile per area and figure is stored locally in the integration entry,
with optional reference, quantity, quantity unit, budget and a source note.
**Load profile** applies the stored values; **Delete profile** removes them.
Source notes are user-provided and not verified manufacturer datasets.
Profiles survive restarts, are shared across dashboard users, and are removed
with the integration. YAML defaults remain supported.
The analytics dashboard is separate from the existing HA Eco dashboard.
Its responsive analytics view has quick navigation to configured energy areas,
three headline figures (recent week, forecast and change with the previous
week as context), a full-width responsive results area and a larger history
and forecast chart. Data coverage and forecast error are shown separately;
daily outlook and grouped technical metrics are expandable. Missing values
remain explicit, and the chart can scroll inside its own panel on narrow
screens. Reference comparisons are visible when configured. Reference
inputs, profiles, exports and optional analyses remain in expandable
settings; detailed diagnostics and accessible daily tables are available on demand. Planning uses
scenario buttons, compact input groups and prominent results. Existing
standalone cards use the same presentation. A manually taken-over dashboard
keeps its stored layout; only strategy-managed views receive the new layout.

For additive figures, select **Compare seasonal forecast (2 years)** to request
an optional 757-day history analysis. HA Eco compares weekday averages over 28,
90, 180 and 365 days with a 52-week adjusted model. It selects a longer model
only when rolling validation beats the 28-day baseline by at least 5%; the final
28 days remain an independent test. The result shows test errors, data coverage
and empirical interval coverage. Ratio figures keep their existing analysis.
This additional Recorder read runs only when selected. At least 757 calendar
days and 26 complete validation weeks are required; missing hours remain
missing. CSV and JSON exports include the optional forecast when available.

When Home Assistant's energy dashboard has multiple solar production sources,
the analytics card offers each source separately and keeps the existing total
solar area. Home Assistant does not expose self-consumption and grid export by
individual PV source, so savings and battery contributions remain household
totals instead of being assigned to a plant without supporting measurements.

Each available analysis figure also registers a seven-day forecast sensor.
Household energy and cost forecasts are enabled by default; other forecasts
remain optional. Category forecasts appear on their HA Eco category device,
while individual Energy devices, solar sources and batteries have their own
HA Eco device. Enable other forecasts on the relevant device page to use them
in automations. Enabled sensors poll at most hourly and expose coverage,
backtest errors, the held-out range check,
the empirical interval level, calibration sample count, daily forecast_low
and forecast_high lists, final-week interval test coverage, recent and prior
weekly figures, and rate scenarios as attributes. Cost
forecast sensors also expose the saved 30-day `budget` and a `budget_exceeded`
boolean. Automations can notify when that attribute changes to `true`; it is
unknown when either the forecast or the saved budget is unavailable. Reload the
integration after changing the energy dashboard's available devices to refresh
the sensor list.
The sensors also expose `has_out_of_range_days`, `out_of_range_days` and
`out_of_range_dates`. They compare the latest seven complete daily figures
with the observed minimum and maximum of up to three earlier matching weekdays.
The flag is unknown if no days are comparable. This is a descriptive check, not
a calibrated alert probability; automations can use it to notify when it is
true and choose their own notification service.

For scheduled day, week, month or year reports, create an HA automation and call
the response-only `electricity_lens.report` action. Supply an `area` and
`figure` from `electricity_lens/figures` and choose the period; store its result
with `response_variable`. The response contains current and preceding complete
local calendar periods, daily values, coverage and a stable `report_id` for
deduplication, plus daily CSV text with blank values for missing data. A period
total is `null` if any required hourly statistics are missing. A daily or period
value is also `null` when its ratio is undefined or the result is outside the
finite numeric range, even when coverage is complete. For `cost` and
`import_cost`, the response also includes the saved
30-day budget scaled by the number of calendar days in the report period and a
`budget_exceeded` flag. The flag is unknown if the budget or complete cost total
is unavailable. HA Eco does not schedule reports or send notifications:
configure the schedule and notification service in your automation. The
[scheduled report blueprint](blueprints/automation/ha_eco/scheduled_report.yaml)
creates that automation: import it from Home Assistant's **Settings ›
Automations & scenes › Blueprints**, then choose the report period, local run
time, area, figure and optional notification actions. The notification mode can
run those actions for every report, only on a budget exceedance, only when the
change from the previous period reaches a chosen percentage in the increase or
decrease direction, only for statistically unusual daily values, only for a
run of at least three unusual decreases, only when an
optional 30-day cost scenario exceeds budget, or on any alert. An unavailable
budget, comparison, or anomaly history does not trigger an alert. Daily
anomalies compare each complete report day with up to eight
earlier occurrences of the same weekday. At least six complete reference days
are required. Earlier complete days within the report also enter the rolling
reference for later days; future days never enter that reference. The detector
uses the median and median absolute deviation (MAD),
with a modified z-score threshold of 3.5. When MAD is zero, a difference above
1% marks an unusual value to avoid division by zero. The response includes the
method, thresholds, counts of compared and uncomparable days, anomalous dates, baseline values and
directions. It also lists runs of at least three consecutive anomalous days in
the same direction within the report period. Missing or ordinary days break a
run. The report lists runs within its period and separately identifies newly
reached three-day runs using the preceding three days, including across period
boundaries. Only newly reached runs trigger the dedicated alert. This statistical rule is an initial screening signal; it has not
been calibrated against field data and does not establish a cause or a sustained
efficiency trend. The automation checks daily at the chosen time
and runs only at the cadence you selected. In notification action templates,
use `ha_eco_report.current`,
`ha_eco_report.previous`, `ha_eco_report.budget_exceeded` and
`ha_eco_report.report_id`.

To suppress repeated notifications for the same scheduled report, create a
dedicated `input_text` helper for that automation and select it in the
blueprint. It stores the most recently notified report ID. Leave the selector
empty to allow every matching scheduled run.

For a forecast-based budget warning, enable the optional `cost` or
`import_cost` analytics sensor for the area and select it as the blueprint's
forecast sensor. The `forecast_budget` mode compares its 30-day rate scenario
(`scenario_30_days`) with the saved 30-day budget (`budget_exceeded`). The
scenario extrapolates the recent weekly forecast at an unchanged rate; it is
not a calibrated monthly forecast. Missing forecast data or budget remains
unknown and does not alert. Notification actions can read
`ha_eco_forecast_budget.entity_id`, `.projected_30_day`, `.budget_30_day` and
`.exceeded`. A separate optional `input_text` helper suppresses repeats until
the sensor reports that the scenario is back within budget. Without that
helper, an over-budget scenario can notify at each scheduled report run.


The experimental, read-only WebSocket command `electricity_lens/analytics`
provides a historical comparison and a local seven-day forecast for an area
and an additive figure listed by `electricity_lens/figures`. For example:

```json
{"type": "electricity_lens/analytics", "area": "household", "figure": "energy"}
```

It reads the last 28 complete UTC calendar days, reports coverage and compares
the last seven days with the seven before them. The forecast averages complete
days of the same weekday, requiring at least two observations per weekday.
It reports MAE, RMSE and signed bias on the held-out final week. Missing and
non-finite readings are reported as unavailable, not zero; a weekly total
requires all seven daily totals. Sparse statistics may therefore not yield a
forecast. Energy is in kWh, costs in the configured currency and distance in
km. UTC day boundaries can differ from local day boundaries.

An additive request may include `"long_term": true` to compare the 28-, 90-,
180- and 365-day weekday means with the 52-week adjusted model. This reads 757
days, uses up to 52 rolling validation weeks, requires at least 26 complete
common validation weeks, and keeps the final 28 days as an independent test.
`long_term` in the response includes the selected seven-day forecast, MAE, RMSE,
bias, baseline metrics, history coverage and empirical 90% interval coverage.
Longer models need at least a 5% validation MAE improvement. Ratio figures do
not support this option. Requests without the flag keep their existing 28-day
Recorder read.

The command also supports ratios of sums where the relevant statistics exist:
`cop`, `cost_per_kwh`, `heat_price`, `kwh_per_100km`,
`cost_per_100km`, `solar_share` and `battery_throughput_ratio`
(the last uses area `battery`). Battery discharge divided by charge is a
throughput ratio, not measured round-trip efficiency; changes in stored
energy affect it. Estimated car distances are still estimates.

The result includes daily history, observation coverage, the historical
minimum and maximum for each weekday, and days outside the earlier observed
range. Those ranges are descriptive, not prediction intervals.
The independent final week is also checked against the preceding weekday
ranges, reporting the number of comparable days and their fraction inside the
range.
The dashboard also reports an empirical 90% daily error band for the weekday
mean when at least 14 finite leave-one-out errors are available. Each error
compares a day with the mean of other complete days for the same weekday; the
finite-sample quantile sets a symmetric radius. The final week's interval test
uses only errors from the first 21 days, then reports its hit count and
coverage. Ratio figures use the leave-one-out errors of their daily ratios.
It has at most seven test days. Week-to-week dependence and changing
consumption patterns mean this short check is not a calibrated guarantee or a
basis for uncertainty in the 30- and 365-day rate scenarios. The card shows the
empirical band in its chart and daily table; CSV exports preserve the forecast
bounds separately from observed weekday ranges.
For additive figures, 30- and 365-day scenarios hold the weekly forecast rate
constant; they are not seasonally adjusted annual predictions.
The grid also offers `cheap_saving` when tariff price levels exist. It shows
the recorded price-level effect against the normal price: cheap hours add
savings and expensive hours can subtract from them. Its rate scenario simply
extends the recent weekly result; it does not forecast future prices or model
behavior changes.
An optional `reference` numeric string compares the last complete week
(or weekly ratio) against an independently supplied target in the same unit.
No external reference values are assumed.

For additive figures, the alternative `adaptive` forecast compares weekday
mean, recency-weighted mean and previous-week models. The first two weeks
train candidates, the third selects on at least five common observed days,
and the fourth independently evaluates the selected and baseline models on
identical days. With too little validation data it retains the mean. It then
predicts using all four weeks. The dashboard and sensor attributes expose
this alternative alongside the unchanged standard forecast. Its errors are
separate from the standard forecast's empirical band and are not calibrated
intervals. MAE, RMSE and signed bias
(forecast minus observation) compare both models on the same available test
days. These metrics describe the short holdout, not long-term forecast quality.
Days whose prediction errors cannot be represented as finite numbers are
excluded from both sides of the adaptive comparison.

The historical baseline never modifies recorded statistics or controls
devices. Manufacturer reference datasets are not included.

In addition to the final-week holdout, the standard weekday-mean forecast is
evaluated with two expanding-history, out-of-sample windows: week three is
predicted from the first two weeks, then week four from the first three. The
analysis reports the number of comparable windows and days plus MAE, RMSE and
signed bias across their paired days. Week three becomes training data in the
second window, so these short rolling-origin metrics are diagnostic evidence,
not independent long-term validation or a guarantee of future accuracy. Ratio
figures forecast each component separately and divide the results, matching the
production forecast method.

### Weather-dependent heating forecast

For household, heating and individual-device energy or heat figures, the
analytics card accepts an outdoor-temperature sensor with long-term hourly
mean statistics and a Home Assistant weather entity supporting hourly
`weather.get_forecasts`. It queries the recorder and the weather service as
the logged-in user, and sends aligned Celsius values and daily consumption
to the read-only `decision` mode `weather_estimate`. YAML defaults are
`temperature_sensor`, `weather_entity` and `heating_base_c` (default 18).
The model fits nonnegative heating sensitivity to hourly degree-days. The
first 14 days fit the candidate and constant-demand baseline; the following
seven days select whether the weather model is useful. The final seven days
remain an independent test and do not influence selection. At least 14 valid
training days, five complete validation days, sufficient temperature
variation and positive sensitivity are required. The weather model is shown
only when its validation-week MAE is no worse than the constant-demand
baseline; otherwise its forecast is unavailable. Validation and independent
test metrics are shown separately. MAE, RMSE and signed bias use the same
complete days within each period; bias is forecast minus observed, so a
positive value indicates overestimation. When validation qualifies the model,
it refits on all 28 days for the next seven
UTC days. If its fitted base demand would be
negative, it fits the sensitivity again with the base constrained to zero.
Missing hourly values invalidate a day; partial future days remain
unavailable. Extrapolation is flagged.
The alternative estimate does not replace the ordinary forecast, use weather
for cooling, or provide calibrated confidence intervals.

### Source-checked energy-label references

Individual device energy analysis offers an offline catalogue snapshot of 63
references: 57 EPREL manufacturer declarations and six independent laboratory
measurements across five washer model identities (20 washing-machine
references, 3 washer-dryers, 10 dishwashers, 11 tumble dryers and 19 fridges).
The versioned snapshot lives in `custom_components/electricity_lens/data/`;
`references.schema.json` defines its record format. The current snapshot
contains manufacturer declarations; the schema also supports independent
measurements with their own source and test conditions. Each record includes
the value, unit, model, capacity, test basis and conditions, source type,
source link and verification date. Manufacturer declarations also include the
applicable EU regulation and class. Validity dates remain explicitly unknown
unless the source establishes them. The backend decision
mode `reference_catalog` (optional search `query`, returns `catalog_version`)
and `compare_reference` (exact `id`, optional `observed` complete-week kWh and confirmed `cycles`
for cycle-based labels) expose the catalogue and comparable weekly estimates.
The fridge annual label is scaled by 7/365. Cycle-based comparisons require
the actual number of comparable eco cycles, not estimated operating periods.
Washer declarations combine full and partial loads under standardized test
conditions; they are not a measured value for each individual wash.
Washer-dryer values represent one complete wash-and-dry cycle at the declared
full/half load combination; confirm that the monitored cycle matches. Dryer
declarations are weighted per drying cycle under standardized test
conditions. Refrigerator annual values are evenly distributed references, not
measured or seasonally adjusted weekly forecasts.
Select the exact model explicitly; names and device classes are not proof
of model identity. When loading references, HA Eco also checks whether the
energy meter's registered device has a unique exact manufacturer/model match
and proposes it. Confirm the model and that the meter measures that appliance;
smart-plug metadata may describe the plug instead. External statistics and
unlinked or ambiguous registry entries yield no proposal. Manual selection
remains available, with a filter for brand, model or reference ID.
The selected model remains visible while filtering. The comparison can populate the existing weekly reference
and source fields, then be saved as a local profile. Independent washer values
come from the LARCO v6 dataset and its accompanying article; they are weighted
Eco 40–60 measurements calculated from full and partial loads. The rated-load
test used capacity minus 1 kg, and measurements were made at 16 ±2 °C and
31 ±2 °C, rather than the regulation's 20 ±2 °C condition. Two KUBO units share
one model identity and therefore remain ambiguous for automatic matching.
Dataset attribution and license details are in [NOTICE](NOTICE.md). There is
no automatic market-wide ranking or live EPREL synchronization.
The `match_reference` decision mode accepts explicit `brand` and `model`
strings and returns a candidate only for a unique exact catalogue match
(case and repeated whitespace are ignored; punctuation and suffixes matter).
The caller must still verify that the meter belongs to that appliance. The
separate `reference_match` command reads the configured meter's registry
association locally; it does not apply or save a comparison automatically.

### Battery energy accounting

Select the battery area and **Analyze battery** to compare charge and
discharge over the same 28 complete UTC days. The local decision mode
`battery_analysis` consumes two 28-slot daily lists (`charge`, `discharge`).
It reports paired-day coverage, measured energy totals on those days,
throughput and charge-minus-discharge balance. An optional usable capacity
(`capacity_kwh`) estimates equivalent discharged full cycles, not BMS
cycle counts. Complete data are required for an annual cycle scenario.

Optional boundary SOC percentages (`start_soc`, `end_soc`) and usable
capacity estimate storage change and, with complete data, energy losses.
Negative apparent losses are unavailable. An efficiency estimate requires
equal boundary SOC, nonnegative estimated loss and positive charge.
Compatible meter boundaries and accurate SOC are essential. This is not
a laboratory round-trip efficiency or capacity degradation measurement.

For economics, optional `period_saving` is a separately determined saving
for the 28-day period, before annual maintenance (`annual_cost`). Annual
net savings assume a constant rate; an optional `investment` gives simple
payback. No savings are inferred from charge/discharge totals. The card
supports YAML defaults with a `battery_` prefix for these optional inputs.
When several batteries are configured in the Home Assistant energy dashboard,
the card offers an analysis for each battery as well as a combined analysis.
Capacity, boundary SOC, saving and investment inputs apply to the selected
analysis; use aggregate values for the combined analysis and battery-specific
values for an individual one.

### Device operating periods

For individual energy-dashboard devices, the analytics card can analyze
operating periods with an adjustable power threshold (W). If the energy
dashboard has a registered power sensor for the device, HA Eco examines its
last seven days of recorded changes, converts W or kW to watts, and weights
each reading by the time until the next sample. Gaps over 15 minutes, invalid
samples and periods touching the history boundary are excluded. For a reading
before the window, the gap is measured from its actual timestamp. This assumes a
reading holds until the next change; it identifies operating periods, not
verified appliance cycles. Coverage uses the full requested seven-day window,
including time outside the first and last recorded samples. Unsupported power histories and histories with more
than 100,000 state changes fall back to hourly statistics for the last 28
complete UTC days, which cannot resolve short cycles. The read-only
`electricity_lens/operation` command takes
`area` and a numeric string `threshold`. It reports average energy and
duration, idle average power, observed idle energy and excluded fragments.
Several fragments may belong to one physical run when measurements have gaps.
Idle
energy covers measured intervals only. Idle means below the selected threshold
and can include actual device activity; it is not necessarily avoidable standby
use, an annual projection, or a verified saving. No device controls are
invoked.

### Explicit decision scenarios

The analytics dashboard's **Energy planning** view includes interactive forms
for these four simulations. It also works as a standalone
`custom:ha-eco-planning-card` on any dashboard. Inputs are explicit hourly
lists or manually entered scenario parameters; no external source is guessed.

The local read-only command `electricity_lens/decision` accepts a `mode` and
a JSON-encoded `payload` string. Supported scenarios:

- `schedule`: hourly `prices` (currency/kWh), optional hourly `surplus` (kWh),
  `duration` (whole hours), `energy` (kWh), optional `feed_in` price and
  `reference_start` (hour offset). The result identifies the best contiguous
  constant-power window, its cost and the difference to the reference.
  Missing hours are excluded, negative prices are allowed, and PV consumption
  includes the opportunity cost of forgone feed-in. New clients should supply
  a `surplus` list (use null for unknown hours) or explicitly set
  `grid_only: true`. If `grid_only` is supplied as false without a surplus
  list, the request is rejected. Requests that omit both fields retain the
  previous zero-surplus behavior for compatibility.
- `schedule_intervals`: a separate API mode for 15- or 60-minute prices.
  Supply `slot_minutes`, `duration_slots`, `energy`, and `prices`; optional
  `reference_start_slot` and `feed_in` work as above. Supply per-interval
  `surplus` in kWh, including null for unknown intervals, or explicitly set
  `grid_only` to true. Start and end are returned as slot offsets, with an
  exclusive end. Optional `earliest_slot` and `latest_slot` constrain the
  whole operation, with an exclusive latest boundary; a reference outside
  that window is unavailable. The limit is seven days: 672 quarter-hour or
  168 hourly slots. Supply either total `energy` for constant power or a
  complete nonnegative `load_profile` containing one kWh value per operating
  slot; the profile length must match `duration_slots`. The card uses the
  profile instead of total energy when the profile field is filled.
  The planning card also offers a 15-minute window scenario with manual
  interval lists or timestamped sensor attributes as described below.
- `simulate_portfolio`: compare up to eight devices against their supplied
  reference start slots. Each `devices` item has an `id`, a complete per-slot
  energy `profile`, an inclusive `earliest_slot`, an exclusive `latest_slot`,
  and optional `reference_start_slot`. Supply complete `prices` and PV
  `surplus`, or explicitly select `grid_only: true`. The 15-minute planning
  card accepts the same timestamped forecast formats as `schedule_intervals`.
  Add devices and optional battery limits directly in the card; enter one
  energy value for each operating interval, separated by commas or newlines.
  The bounded coordinate-descent search starts from the reference, earliest
  and latest schedules. It honors each device's start window but does not
  guarantee a global optimum. Its `saving` compares the selected plan
  with the supplied reference. Inputs are limited to 192 slots.
  An optional `max_device_power_kw` limits the combined average power of the
  planned devices within each slot. It excludes other household demand and
  does not establish a safe instantaneous power limit. If the bounded search
  finds no compliant plan, `best` is null; if the reference exceeds the limit,
  the cost difference is null and the excess is reported separately.

  Optional `storage` fields are `capacity_kwh`, `initial_soc_kwh`,
  `reserve_kwh`, `charge_power_kw`, `discharge_power_kw`, and
  `round_trip_efficiency` from 0.5 to 1. Storage charges only from PV surplus
  remaining after the scheduled devices. For each device schedule the model
  compares immediate self-consumption with a heuristic that holds energy when
  the price is below the median forecast price. The less costly of these two
  strategies is used for the recommendation; the reference uses immediate
  self-consumption. This does not guarantee optimal battery dispatch, and grid
  charging is not simulated. The result names the chosen strategy and reports
  discharge energy per slot.
  Capacity, power, reserve, round-trip losses, and feed-in opportunity cost are
  included. A change in the battery's final stored energy is valued at the
  assumed PV replacement cost, based on the feed-in price and charging
  efficiency; this is a scenario assumption, not a future market forecast.
  The surplus input is already net of the household's fixed load.
  This read-only simulation sends no device commands.
- `economics`: `investment`, optional `grants`, `annual_saving`,
  optional `annual_cost`, `growth_pct`, `degradation_pct`, `discount_pct`,
  `years`, `replacement_year` and `replacement_cost`. Optional `loan_amount`,
  `loan_interest_pct` and `loan_years` model a fixed-rate loan repaid annually
  at year end. The loan cannot exceed investment after grants, and its term
  cannot exceed the scenario period. Returns nominal and discounted project
  cash flows, net present value, payback years and the internal rate of return (IRR)
  for that scenario. IRR is available only with exactly one cash-flow sign
  change and a solution between −99.9% and 1000% per year; otherwise it is
  unavailable. The separate financing result reports annual payment, total
  interest and equity cash flows, balance, payback and IRR after debt service;
  existing project returns do not change when a loan is entered. Assumed
  lifetime costs are investment after grants plus the entered annual costs and
  replacement, without savings, taxes, unentered costs or energy bills. Loan
  interest is reported separately. Optional `pessimistic_annual_saving` and
  `optimistic_annual_saving` inputs add pessimistic, realistic (the existing
  `annual_saving`) and optimistic cases using the same cost, growth, degradation,
  replacement and discount assumptions. Supply both optional bounds and keep
  pessimistic ≤ realistic ≤ optimistic. The three values are scenario inputs,
  not calibrated probabilities. In the planning
  card, selecting a comparable HA Eco area fills investment and annual saving
  from its stored investment and supported yearly rate. With exactly one ready
  area, these values are selected automatically. A rate from 90–364 tracked days
  is explicitly marked as annualized, not a seasonal forecast; missing history
  or investment is shown and can be entered manually. Other assumptions and
  scenario bounds remain editable. No future savings are guaranteed.
  Existing calls without optional scenario bounds return `scenarios: null`.
  This is not a measured return or a guarantee.
- `tariffs`: hourly grid `energy` and `prices`, `fixed_price`, and optional
  `dynamic_fee` and `fixed_fee` for exactly that period.
- `emissions`: hourly grid `energy` (kWh) and `intensity` (kg CO2/kWh).
  The source and interpretation of the supplied factors remain the user's.

All hourly lists have at most 168 entries, in chronological order. These
are simulations and never send commands to devices.

### Forecast sensor inputs

The planning card can load future prices and optional PV surplus from existing
Home Assistant sensor attributes. Set the entity ID, attribute name and units,
then select **Load sensor forecasts**. The card reads only states already
available to the logged-in user. Entity fields suggest sensors with structured
attributes; confirm the correct attribute, interval and units before loading.
YAML defaults `price_entity`,
`price_attribute`, `price_unit` (`currency` or `cent`), `surplus_entity`,
`surplus_attribute`, `surplus_unit` (`kWh` or `Wh`) and `forecast_hours`
(default 48) are supported. Attributes must be objects mapping offset-aware
ISO hourly timestamps to numeric values, for example
`{"2026-12-09T12:00:00+01:00": 0.25}`. Prices must include the intended
per-kWh charges. Supply forecast *surplus*, not gross PV production.
The backend `decision` mode `forecast_inputs` aligns the maps to UTC hours,
normalizes units and leaves missing, invalid and duplicate hours unavailable.
The 15-minute scenario can also load timestamp-to-value mappings via
`forecast_interval_inputs`, with up to 672 slots. Values must describe the
corresponding 15-minute interval; surplus is energy per interval, not power.
Duplicate, missing and off-grid timestamps are unavailable. Provider-specific
list entries can also be supplied with explicit `price_timestamp_field` and
`price_value_field`, and separate `surplus_timestamp_field` and
`surplus_value_field` for surplus. The values must describe 15-minute slots;
the integration does not infer a provider's interval length or convert power
to energy. Nested fields and provider-specific adapters are not supported.
Instead of a surplus forecast, the 15-minute card can use separate solar
generation and household base-demand forecasts. Both must give kWh or Wh for
each interval; base demand must exclude the planned devices. The backend
subtracts base demand from generation, floors negative results at zero, and
leaves a slot unknown if either input is missing. For list attributes, the
selected surplus timestamp and value field names apply to both sources.
For [Nord Pool](https://www.home-assistant.io/actions/nordpool.get_prices_for_date/),
select a loaded Nord Pool setup and area to request prices directly, or select
a sensor attribute containing that action's response. Direct requests cover
today and, when needed, tomorrow; tomorrow's prices may not be published yet,
and later dates are unavailable. The card accepts 15- or 60-minute intervals,
converts currency/MWh to currency/kWh, multiplies the spot price by the chosen
factor and adds the per-kWh fee. Set the adjustments to match the contract;
contract charges and taxes are not inferred. The response currency must match
Home Assistant's currency. Overlapping, invalid and missing intervals remain
unavailable.
The load is on demand. Alternatively, leave the surplus sensor blank and
enter `base_load` (W) to query the solar forecast providers already configured
in the energy dashboard via `electricity_lens/pv_forecast`. Gross production
is aligned across all configured providers, requiring every provider to
report a value for an hour. Estimated surplus subtracts the explicit constant
base load, excluding the planned device, and does not model batteries,
curtailment or other variable consumption. It is an estimate, not measured
surplus. This planning calculation does not use weather-dependent demand.

## The dashboard

HA Eco brings a finished electricity dashboard. Add it under
**Settings › Dashboards › Add dashboard**, under *Community dashboards*:
**HA Eco**. Or in YAML:

```yaml
strategy:
  type: custom:electricity-lens
```

It has no settings. It asks the integration what the household has and shows
only the views and cards that fit: costs by device need individual devices in
the energy dashboard, and shares by source need solar power or a grid price
with levels in the last 30 days. Each view answers one question, and each card
has one home; only the first view repeats headline figures, always for today.
The other views follow the energy date selection.

| View | Question | Shows |
|---|---|---|
| Now | How is today going? | Where the power comes from and where it goes right now, with a power sensor for the grid in the energy dashboard; the economics card, which always shows the current state; the solar forecast for the rest of today and for tomorrow as gauges up to the best solar day of the last twelve months, red below about a third of it and green from about two thirds once the data covers a year; costs and consumption today; each investment's payback, and once paid back its return |
| Consumption | Where does my electricity come from, and where does it go? | Consumption by source; solar production and forecast; consumption over time by device; power flow, electricity mix, self-sufficiency, and self-consumption |
| Costs | What does my electricity cost, and what did I save? | The electricity bill with the grid price, and below it its lines as on the supplier's bill: grid import in kWh, its average price, and its costs, by price level, the standing charge, and the total; the costs of all consumption by source, solar power included, with the average price; the same costs by device; average grid price and average price; where the grid price had levels in the last 30 days, the share of grid power from cheap hours and the tariff saving, and the share from expensive hours where there were some; devices ranked and split by source; the savings of the period as a table |
| Heating | How efficiently does the heat pump heat, and what does it save? | Heat with the COP; its electricity by source; its costs by source with the average price; COP, heat price, its electricity mix, heat, electricity, and COP per meter, and, with a former heating, its saving reckoned up |
| Charging | What does charging cost, and where does the power come from? | Charged energy by source; charging costs by source with the average price; average grid price and average price, the charging mix, and, compared with a combustion car, the saving reckoned up |

**Now**: the power right now, the economics, the solar forecast, and today's
figures.

![The Now view: power flow, economics table, solar forecast gauges, costs and consumption today, and the payback of solar and heat pump](https://raw.githubusercontent.com/phiprosoft/ha-eco/main/images/now.png)

**Heating**: heat and COP, the heat pump's electricity by source, its mix, the
COP per meter, and its saving against the former heating.

![The Heating view: heat per month with the COP, electricity by source, COP and heat price, electricity mix, COP by device, and the saving against gas heating](https://raw.githubusercontent.com/phiprosoft/ha-eco/main/images/heating.png)

**Charging**: charged energy and charging costs by source, the charging mix,
and the saving against a combustion car.

![The Charging view: charged energy and charging costs per month by source, average prices, electricity mix, and the saving against a combustion car](https://raw.githubusercontent.com/phiprosoft/ha-eco/main/images/charging.png)

Whoever wants more takes control of the dashboard (⋮ › *Take control*) and
builds on with the same cards. A dashboard taken over keeps its views, so later
releases no longer change its layout.

### Colors

All cards share one color system built on Home Assistant's energy and graph
colors, so themes that change those change the cards too:

- Solar power is the solar color. Grid power is one family: cheap is light,
  normal is the grid color, expensive is dark. The feed-in is the return color
  and shows below the line.
- Devices take Home Assistant's graph colors in the order of the energy
  dashboard, as in its own graph of individual devices. The heat pump has one
  fixed red of its own, never the gas color; the car has the color of its
  device. "Other" is grey.
- A battery has the energy dashboard's battery colors: one while it gives
  power, one while it takes it.
- Bars are amounts. Prices and ratios are thin dashed grey lines on the right
  axis; prices step, because an hour's price holds for the whole hour. Lines
  of other statistics are dotted.

## The cards

All cards are in the card picker under their names, in Home Assistant's
language, English or German, and follow light and dark themes on phones and
desktops. Like Home Assistant's energy cards, those that follow the energy date
selection take `collection_key` in YAML, for a date selection with a key of its
own; without one they follow the dashboard's.

Their legends name only what occurs in the period, or in the period compared
with: a month without expensive hours has no "Grid expensive", and without
cheap or expensive hours the grid power is just "Grid". Where the numbers need
a rule to be understood, an info icon at the end of the header explains them,
as on Home Assistant's self-sufficiency gauge. A pointer shows it while over
the icon; a tap keeps it open.

| Card | Shows | Options |
|---|---|---|
| [Power flow](#power-flow) | Where the power comes from and goes right now | Title |
| [Economics](#economics) | Savings, investments, and balance of each area since counting began | Title |
| [Savings](#savings) | What was saved in the selected period | Area |
| [Heat meters](#heat-meters) | Heat, electricity, and COP per heat pump meter | None |
| [History](#history) | A figure over time as bars | Period, area, figure, split, lines |
| [Key figures](#key-figures) | One figure for a period | Period, source, area, figure |
| [Breakdown](#breakdown) | Shares of a whole as a ring or bars | Period, area, split, display |

### Power flow

Where the power comes from right now and where it goes, as two bars of the same
length: above the solar panels, the battery, and the grid; below each consumer,
Other, the battery, and the feed-in. In equals out, so the bars fit any
household, with any number of devices. A sentence above says how much of the
consumption the own power covers, and a list below names each part with its
power; a part with one sensor opens its dialog. The chip shows the power the
house takes.

The card reads the power sensors of the energy dashboard: those of the grid,
the solar panels, and the battery, and those of the individual devices. It
needs one for the grid. Devices that belong to a category show as that
category, as in the consumption by device; Other is the consumption minus the
devices with a power sensor. The card follows the sensors' states, without
statistics.

### Economics

The card finds the areas by itself and is built like the totals table of Home
Assistant's energy dashboard: one row per area with what it saves per year on
average, what it has saved, its investment, and its balance, then a row with
the totals. Above the table a sentence says how much of all investments is
paid back and, once there are yearly savings, in about how long everything is
in the plus. Below solar a quieter row shows its battery's part. Without any
investment only the savings appear. A row opens its sensor, which also says
since when it counts. The card can be used with keyboard and screen reader.

Before a full year is available, `Annual saving estimate` stays unavailable
for the first 90 tracked days. From 90 through 364 days it annualizes the
hourly savings HA Eco computed over that period, excluding separately entered
aggregate historical totals. The economics card marks it as an estimate and
shows a total only when every area has one. Its `basis_days` attribute shows
the period used; heat-pump estimates are identified separately. This
straight-rate projection assumes the observed rate continues unchanged; it is
not seasonally adjusted, a measured annual result, or a calibrated forecast.
After twelve months, `Saving per year` reports the full-history average instead.

### Savings

What was saved in the selected period, as a table: by self-consumption, by the
feed-in, by the heat pump, and by the electric car, each with its energy and
amount. The info icon says what each row counts, for example what the former
heating would have cost. The amounts are those of the economics card, so they
add up without counting solar power twice; the saving on the Heating and
Charging views includes the device's solar power and can be higher. The card
follows the energy date selection, without one this month. Where a period
holds a saving but no energy, the energy shows as a dash: the household's
figures can begin later than the savings.

With `area: heat_pump` or `area: wallbox` it reckons up that area's saving
instead: what the former heating or a combustion car would have cost, less the
heat pump's electricity costs or the car's charging costs, and how the saving
splits: the part the economics card counts for the heat pump or car, and the
part it counts for solar, which gets the benefit of solar power. The card
editor offers only the areas that are set up.

### Heat meters

COP by device: heat, electricity, and COP of each of the heat pump's meters in
the selected period, for example heating and hot water, with their total below.
It needs a heat meter per electricity meter and has no options.

### History

A figure per hour, day, month, or year as bars, in the look of the energy
dashboard, set up in the card editor. Without options it shows what each
category saved, stacked by category; a month in which a category cost more
than it saved shows below the line.

| Option | Choices |
|---|---|
| Period | *Follow the date selection*, a fixed period such as last month or this year, or all years from the first one with a value |
| Area and figure | The savings of all areas, or an area's consumption, costs, savings, or feed-in |
| Split | By source (solar, cheap, normal, and expensive grid power, for the household with the feed-in below the line and outside the total) for consumption and the costs of the household, heat pump, and car; for the household's costs also by bill item (standing charge and grid power by price level, without the feed-in), with the bill's lines as a table below the chart; by device (top-level devices and Other) for the household's consumption and costs; or none |
| Line | A share or price of the same area on a second axis, for example the average price or the self-sufficiency; for the household also the grid price |
| Further lines | Any statistics, for example the outside temperature: their mean, or their total for meters |

With an *Energy date selection* card on the same dashboard it follows the
selected period as the energy dashboard does: hours for a day, days for a week
or month, months for a year. When the date selection compares with an earlier
period, its bars stand paler next to the selected ones. Without a date
selection it shows the savings per year since counting began, other figures
for this month. The chip at the top shows the total of the bars.

```yaml
type: custom:electricity-lens-history-card
area: household
figure: energy
stack: source
line: price
lines:
  - statistic: sensor.outside_temperature
```

### Key figures

One figure for a period as a small card, like the stat cards of the energy
dashboards; several figures are several cards. The period is *Follow the date
selection* (this month without an *Energy date selection* card), or a fixed one
such as today, last month, or this year, so the card also works on dashboards
without a date selection.

A card has one of three sources:

| Source | Shows |
|---|---|
| Energy data | A figure of an area, computed by HA Eco, usually with a line below that explains it; `secondary: none` in YAML hides the line |
| Statistic | Any statistic of Home Assistant, as it is: its total over the period for a meter, its mean, minimum, or maximum for a measurement; the mean can show the range of the period below. The editor offers only what the statistic has |
| Entity | Any entity's current state, as Home Assistant shows it |

Areas and their figures:

| Area | Figures |
|---|---|
| Household | Consumption, costs, average price, self-sufficiency (solar share), cheap and expensive grid power with the share of hours of that level (where the grid price had it) |
| Grid | Grid import, feed-in, the electricity bill (what the supplier charges, without the feed-in), grid costs with their parts, average grid price, tariff saving (where the grid price had levels) |
| Solar | Solar production, self-consumption, saving (with the solar panels), the battery's part of it (with a battery), solar today and tomorrow (with a forecast in the energy dashboard), payback and return (with an investment) |
| Heat pump | Electricity, electricity costs, average price, average grid price, solar share, heat, COP, heat price, comparison costs (the former heating), saving with the part by solar power, payback and return (with an investment) |
| Electric car | Charged energy, charging costs, average price, average grid price, solar share, distance, costs per 100 km, comparison costs (the combustion car), saving with the part by solar power, payback and return (with an investment) |
| Each device, Other | Consumption, costs, average price, average grid price, solar share, cheap and expensive grid power |

The card computes nothing beyond adding up the hours of the period, taking one
such sum from another, and dividing two of them, for example costs by
consumption; every cost and share per hour comes from the integration.

```yaml
type: custom:electricity-lens-figures-card
period: energy_date
area: household
figure: cost
```

```yaml
type: custom:electricity-lens-figures-card
statistic: sensor.outside_temperature
value: mean
secondary: range
```

```yaml
type: custom:electricity-lens-figures-card
entity: sensor.electricity_price
name: Price now
```

### Breakdown

Shares of a whole for a period, as a ring or as bars, set up in the card
editor. The ring is drawn like the pie of Home Assistant's devices graph: each
share labeled outside, the total in the middle, and a legend below that hides
a share with a tap.

- **By source**: solar power and grid power by price level, for the household,
  a device, or Other.
- **By device**: the household's consumption or costs by top-level device and
  Other, each with its consumption and average price, or a category's devices,
  such as the heat pump's heating and hot water. Bars can be colored by the
  sources of each device, in the bar's own unit: a bar of costs splits by what
  each source cost. A device that would read as zero is left out.
- **Statistics**: the shares of any statistics as they are, in their unit, for
  example the heat for heating and hot water from the heat pump's own sensors.
  They need a total and one unit; otherwise the card says why it shows no
  shares.

A bar whose device or statistic is an entity opens its dialog with a tap. When
the date selection compares with an earlier period, that period shows as a
paler inner ring, or as a thin bar under each bar. The period is *Follow the
date selection* (this month without one) or a fixed period.

```yaml
type: custom:electricity-lens-breakdown-card
area: household
by: consumer
figure: cost
display: bars
color_by_source: true
```

## How it calculates

HA Eco reads the recorder's hourly long-term statistics of the meters
in the energy dashboard and values each hour with the prices of that hour. It
checks for newly compiled hours every 15 minutes, and at once when the energy
dashboard changes. When Home Assistant was off, the recorder reports the missed
energy with the next hour, so no energy is lost; prices of the missing hours
are not known and the next hour's price is used. Only the power flow card shows
the current states of the power sensors instead.

### The household

The household is always computed, from the energy dashboard alone. For every
hour HA Eco derives:

- **Consumption** of the household (grid import − feed-in + solar production +
  battery discharge − battery charge), of each individual device, and of
  "Other", what the household used beyond its devices. Of a device and its
  sub-devices (*Upstream device* in the energy dashboard), only the outer one
  counts towards "Other". All consumers add up to the household: a meter that
  books several hours at once reports more than the household used in that
  hour, and later hours of "Other" pay the surplus back. A meter that runs back
  was reset or corrected, which counts as no energy.
- **Mix**: how much of each consumption was solar power and cheap, normal, or
  expensive grid power. Solar power used in the house is shared among the
  consumers of that hour in proportion to their consumption. A home battery
  counts as solar power, as in the solar saving.
- **Costs** of each consumption: grid power at what a kWh cost in that hour, or
  at the own tariff of heat pump or electric car for their devices; solar power
  at the feed-in compensation it did not earn, as evcc does. What a kWh cost
  comes from the energy dashboard's costs, which price each kWh at its moment,
  so a car charging in the cheap minutes of an hour pays less than the hour's
  mean price. Where those costs do not fit the prices of the hour, for example
  after a gap in the meter, the mean price counts.
- **Grid costs**: imports at what they cost, minus the feed-in compensation,
  plus the standing charge if one is entered. The **electricity bill** is what
  the supplier charges: the imports and the standing charge, without the
  feed-in compensation.

### Price levels and the tariff saving

Price levels follow the grid price on their own; there is nothing to set.

- The **normal price** is the price of most hours of the last 7 days (their
  median), such as the high rate beside a cheap night window.
- Grid power is **cheap** at a price at least 10 % below it and **expensive**
  at least 10 % above, judged by what a kWh cost in its hour. With a negative
  normal price, the threshold is 10 % of its magnitude: a more-negative price
  is cheap, and a less-negative price is expensive.
- So a flat tariff has no levels, a tariff with a cheap window has cheap hours,
  a tariff with three stages or a dynamic one has both, and windows of supplier
  and grid fees that overlap are simply their price. After a change of tariff
  the normal price takes a few days to follow.
- Grid power at an own tariff of heat pump or electric car has one price, so it
  has no level.

The **tariff saving** is what cheap grid power cost less, and expensive grid
power more, than at the normal price. Beside it stands the share of grid power
from cheap hours, compared with the share of hours that were cheap: drawn
evenly, the two would be equal. The tariff saving is not part of the balance,
because the savings already count every kWh at its real price.

### Savings

There are three categories. Each compares reality with the alternative it
replaced.

| Category | Saving | Compared with |
|---|---|---|
| Solar | Solar power used in the house, valued at the electricity price of that hour, plus the feed-in compensation received. A home battery counts as part of the solar panels; its part of the saving is shown on its own. | No solar: all electricity from the grid, no feed-in. |
| Heat pump | What the former heating would have cost for the same heat, minus what the heat pump's electricity cost. | The former heating, with the fixed values below. Heat comes from heat meters where they measured, otherwise from electricity × COP. |
| Electric car | What fuel would have cost for the same distance, minus what the charging electricity cost. | A combustion car. The distance follows from the energy charged at the wallbox and the electric car's consumption. |

- **No double counting.** The three savings add up to the household's total
  saving, the balance before investments. The benefit of solar power belongs
  to the solar panels alone; heat pump and electric car pay for all their
  electricity at the price of that hour, even when the sun delivered it.
- **Costs and savings answer different questions.** A device's costs count its
  solar power at the lost feed-in compensation; in the economics its
  electricity counts at the grid price, solar power or not, so nothing counts
  twice. On the key figures and charts of a heat pump or car, the saving
  includes its solar power, with that part below the key figure.
- **The battery's part.** Of the solar saving, the battery's is what it adds to
  the same solar panels without it: what it gives, valued at the hour's
  electricity price or, when fed in, the feed-in compensation, minus the solar
  power it stores at the feed-in compensation it did not earn and the grid
  power it charges at the hour's price. The rest is what the solar panels saved
  without the battery, so the two add up to the solar saving. An hour's
  statistics do not say which power went where, so the battery is taken to
  charge from solar power first and to give to the house first.
- **Prices at the time of use.** The electricity price of each hour is what the
  energy dashboard charged for it, so dynamic tariffs are handled hour by hour.
  With several tariffs, such as day and night, the average of the hour counts.
  Heat pump and electric car can have an own tariff instead.
- **Measurements are facts.** HA Eco never filters or corrects
  readings. If a meter recorded a wrong value, fix it in Home Assistant's
  statistics tools, which also fixes the energy dashboard, then choose
  *Recompute*.
- **Honest numbers.** Savings can be negative for a while, for example when
  electricity is expensive and gas is cheap, and the cards show that. There is
  no yearly average before twelve months of data, because seasons would
  distort it. Heat that was estimated instead of measured is marked as such.

The former heating would have paid per kWh of heat:

| Former heating | Price per | Energy per unit | Efficiency |
|---|---|---|---|
| Gas | kWh | 1 kWh | 92 % |
| Heating oil | litre | 10 kWh | 92 % |
| LPG | litre | 6.57 kWh | 92 % |
| Pellets | kilogram | 4.8 kWh | 88 % |
| District heating | kWh of heat | 1 kWh | 100 % |
| Electric heating | kWh | 1 kWh | 100 % |

### Three phases

Each category counts from the first hour Home Assistant has data for it.

| Phase | What counts |
|---|---|
| Before Home Assistant had data | Nothing. Earlier production and savings are not included. The date shown by HA Eco is the start of its data, not the equipment's commissioning or purchase date. |
| From the first data to the setup | One average per value (gas, oil, or fuel price, consumptions, COP, own tariff), entered at setup, because Home Assistant does not know earlier prices. |
| From the setup on | The averages as starting values. Changed values and a price sensor apply from the next full hour; what was computed stays, just as the energy dashboard treats a new electricity price. |

## Sensors and statistics

### Sensors

Each category is a device with these sensors; one more device holds the
overall balance. A heat pump without a former heating, or a car compared with
nothing, saves nothing, so it has none: its figures are statistics the cards
show.

| Entity | Description |
|---|---|
| Saving | Total saving since counting began, in your currency. Its history is the statistic *electricity_lens:pv_saving*, *…heat_pump_saving*, or *…wallbox_saving* (named after the sensor), including the computed past; you can pick it in Home Assistant's statistics cards. Its attributes show the statistic's id, since when it counts, the investment, the saving minus the investment, from when yearly figures exist, the gas, oil, or fuel price in effect now, and for the heat pump the former heating and whether heat was partly estimated. The solar's has its battery's part, with its saving, investment, yearly saving, payback, and years left. The battery's own payback starts with its first recorded charge or discharge; earlier savings are not included. |
| Paid back | Share of the investment the saving has covered, in percent. Unknown without an investment. Its attributes show the investment and the years left at the yearly average. |
| Saving per year | Average saving per year. Unknown before twelve months of data. |
| Return per year | Internal rate of return so far, in percent per year: the investment at the start of counting, the saving evenly over the years since, and no value left at the end. Zero when the saving has just covered the investment, and unknown before that or without an investment. It leaves out maintenance. It is not a lifetime return: if the plant or device predates Home Assistant's data, earlier savings are missing while the full purchase or extra cost is counted. Its attributes show how far the saving has gone beyond the investment. |
| Solar left today, Solar tomorrow | The solar forecast in kWh for the rest of today and for tomorrow over all forecasts of the energy dashboard, updated every 15 minutes. Only with a forecast in the energy dashboard. Their attributes show the best solar day of the last twelve months, the scale of the dashboard's gauges, and whether the data covers all twelve months. |
| Balance | All savings minus all investments. Unknown while any category is calculating or has no data yet. Its attributes show all savings, all investments, the yearly savings, the share of all investments the savings have covered, the years until they cover them at the yearly savings, and, while the past is computed, how far it is in percent. |

Notify when the heat pump has paid for itself:

```yaml
triggers:
  - trigger: numeric_state
    entity_id: sensor.heat_pump_paid_back
    above: 100
actions:
  - action: notify.notify
    data:
      message: "The heat pump has paid for itself."
```

### Statistics

HA Eco keeps a long-term statistic of its own for every figure Home
Assistant has no statistic for, including the computed past; it copies none.
They appear in Home Assistant's statistics pickers, for example in the
*Statistics graph* card, under their names such as "Household consumption" or
"Washer costs".

| Statistic | Content |
|---|---|
| `electricity_lens:household_energy`, `…_solar`, `…_cheap`, `…_expensive`, `…_cost` | The household's consumption, its solar power, its cheap and expensive grid power, and its costs |
| `electricity_lens:household_solar_cost`, `…_cheap_cost`, `…_expensive_cost` | What of the household's costs falls on its solar power and on its cheap and expensive grid power |
| `electricity_lens:other_…` | The same for "Other" |
| `electricity_lens:device_<meter>_solar`, `…_cheap`, `…_expensive`, `…_cost`, `…_solar_cost`, `…_cheap_cost`, `…_expensive_cost` | The same for each individual device, without its consumption, which the device's own statistic already holds; `<meter>` is the device's statistic id as a slug, for example `device_sensor_washer_cost` for `sensor.washer` |
| `electricity_lens:grid_cost` | Grid costs: imports minus feed-in compensation plus standing charge |
| `electricity_lens:grid_import_cost`, `…grid_feed_in`, `…grid_standing_charge` | What the imports cost, what the feed-in earned, and the standing charge |
| `electricity_lens:grid_cheap_saving` | The tariff saving: what cheap grid power cost less and expensive grid power more than at the normal price |
| `electricity_lens:grid_hours`, `…grid_cheap_hours`, `…grid_expensive_hours` | The hours counted, and those whose price was cheap or expensive, whatever the household drew |
| `electricity_lens:pv_saving`, `…heat_pump_saving`, `…wallbox_saving` | The categories' savings |
| `electricity_lens:pv_battery_saving` | The battery's part of the solar saving |
| `electricity_lens:heat_pump_heat`, `…heat_pump_alternative_cost`, `…heat_pump_solar_saving` | The heat pump's heat (measured or estimated), what the former heating would have cost for it, and what its solar power adds to its saving |
| `electricity_lens:wallbox_distance`, `…wallbox_alternative_cost`, `…wallbox_solar_saving` | The distance charged, what a combustion car would have paid for fuel, and what its solar power adds to its saving |

Each additional heat pump or electric car has its own category statistics with
its stable system ID in the statistic name. The first system keeps the existing
IDs, and removing another system does not rename its statistics.

Energy is in kWh, money in your currency. Hours in which a figure did not
change are not stored; statistics cards carry the sum over them.

## Changing things later

**Configure** on the integration page changes the household:

| Option | What it does |
|---|---|
| Standing charge | A new standing charge applies from the next full hour. |
| Recompute | Computes everything again with the current data, the household and all categories, for example after you fixed a wrong reading in the statistics. All values stay. |

Categories are config subentries. On the integration page each system has
**Reconfigure** and **Delete**. Add buttons start the same setup steps; you may
add more heat pumps and electric cars when they have separate meters.
**Reconfigure** opens a menu:

Add a separate heat-pump or electric-car subentry for each independently
metered system. A device meter can belong to only one system. Home Assistant's
energy dashboard exposes solar production and battery flow as household totals,
so HA Eco keeps those in one PV subentry.

| Option | What it does |
|---|---|
| Values from now on | New prices, consumptions, COP, tariff, or price sensor. They apply from the next full hour. |
| Averages before the setup | Corrects the averages of the time before the setup. That time is computed again. |
| Meters and extra cost | Other meters or another former heating compute everything again; another former heating asks for its prices. The extra cost applies at once. |
| Recompute | Computes the category again with the current data, for example after you fixed a wrong reading in the statistics. All values stay. |
| Purchase cost (solar) | The plant's and the battery's. Applies at once. |
| Historical energy data | Calculates a lifetime saving from aggregate totals and average prices for the complete period from the selected start date through the time you save the form. These totals replace recorder data in that interval, so no overlap is counted. Meter-based calculation resumes at the next full hour. Disabling it preserves the entered values. |

Historical calculations use total kWh and average unit prices for the complete
period from the selected date through the time the form is saved. The date may
be before or after Home Assistant recording began. PV asks for production,
export, battery charge/discharge, grid price, and feed-in compensation. The heat
pump uses electricity and measured heat, or estimates heat from an entered
seasonal COP, plus the former heating's fuel price. The electric car uses
charging kWh, its wallbox consumption, and the comparable combustion car's
consumption and fuel price.

These are aggregate estimates, not reconstructed hourly or monthly results.
Average prices cannot reproduce dynamic tariffs or the exact timing of battery
flows. HA Eco therefore adds the calculated amount only to lifetime savings
and payback; it does not invent historical time-series or recorder statistics.
The aggregate totals replace all Home Assistant meter history through the saved
cutoff; hourly calculations resume at the next full hour. For heat estimated
from COP and for battery results whose aggregate totals cannot reveal the exact
timing or energy source, the saving sensor marks the historical values as
estimated. Existing installations with the former manually entered total
saving remain supported.

Changes in the energy dashboard are followed automatically: changes to its
grid, solar, battery, or devices compute the household again, and a category
whose meters changed.

The rule behind it: a fact with a date, such as a price or a standing charge,
applies from the next full hour, so what was computed stays. A rule of the
calculation, or a correction of the past, applies to the whole history.

## FAQ

**Why do my costs differ from the energy dashboard?**
The energy dashboard shows what the grid imports cost. HA Eco shows
that too, as *grid import cost* and within the *electricity bill*, which also
holds the standing charge. Its *costs* answer another question: what your
consumption cost, so they also count the solar power you used, at the feed-in
compensation you did not earn by using it. Without that, a device running on
solar power would look free.

**Why does the electricity bill differ from my supplier's bill?**
It counts what the energy dashboard's meter and price say, hour by hour. A
price that is wrong in Home Assistant, a missing standing charge, or a bill
period that does not match the month all make a difference. Discounts, taxes
outside the kWh price, and credits are not known to Home Assistant.

**Does it work with dynamic tariffs such as Tibber, Octopus, or Nord Pool?**
Yes. HA Eco uses whatever price the energy dashboard has, a price
entity or a cost statistic, hour by hour. Price levels and the tariff saving
follow the prices on their own, so you see how much grid power you bought in
cheap hours.

**I have a flat tariff. Why is there nothing about cheap hours?**
A flat price has no levels, so there are no cheap or expensive hours, and the
dashboard leaves those figures out. The grid power is then just "Grid".

**Why is my heat pump's saving lower than I expected?**
It compares with the former heating's energy price only: the standing charge of
a former gas connection, maintenance, and the chimney sweep are left out. If
you cancelled the gas connection, your real saving is higher. Check too that
the price of the former heating and, without heat meters, the COP are right.

**Why is a saving negative?**
When electricity is expensive and gas or fuel cheap, a heat pump or electric
car can cost more than what it replaced, for a month or longer. Electricity
Lens shows that instead of hiding it.

**Why is there no yearly saving or payback date yet?**
A yearly average needs twelve months of data; before that, seasons would
distort it.

**Does it count solar power twice?**
No. The three savings add up to the balance: the benefit of solar power belongs
to the solar panels, and heat pump and car pay for all their electricity at
the grid price. Only their own views add their solar power to their saving, and
name that part.

**I have a balcony plant without a feed-in meter.**
That works. All solar power then counts as used in the house; the setup warns
about it.

**I have a home battery.**
It counts as part of the solar system. Its part of the solar saving is shown on
its own, with its own payback if you enter its purchase cost.

**How long does the first computation take?**
A few minutes for several years of data, longer on a Raspberry Pi. The cards
show the progress, and a restart continues where it stopped.

**Does it change my energy dashboard or my data?**
No. It only reads the energy dashboard and the recorder's statistics, and
writes statistics of its own under `electricity_lens:`. Deleting the
integration removes them.

**Does it send data anywhere?**
No. It runs locally and calls no online service.

**I fixed a wrong meter reading. How do I update the figures?**
Choose *Configure › Recompute* on the integration page. It computes everything
again with the corrected statistics.

**I took control of the dashboard. Why don't I get new views?**
A dashboard taken over keeps the views it stored. To get the current layout,
add the HA Eco dashboard again, or copy the new cards into yours.

**Which languages are there?**
English and German, following Home Assistant's language.

## Troubleshooting

- **Setup ends right away**: the energy dashboard has no grid import with an
  electricity price. The message links to the energy dashboard.
- **Heat pump or electric car are not offered**: their meters must be listed
  under *Individual devices* in the energy dashboard.
- **A figure jumps implausibly**: a meter probably recorded a wrong reading.
  Fix it under **Developer tools › Statistics**, then choose *Configure ›
  Recompute* on the integration page. It computes the household and all
  categories again, as costs and solar power of the devices build on the
  household. If only a category's own meter was wrong, such as a heat meter,
  *Reconfigure › Recompute* for that category is enough.
- **A repair issue says a meter or price sensor is missing**: it was removed.
  The category keeps its last figures, or the sensor's last price. Add it back,
  or choose another one with *Reconfigure*.
- **No payback percentage**: enter the purchase or extra cost.
- **The card says it is calculating for long**: if its percentage no longer
  rises, download the diagnostics from the integration page. Review and redact
  the file before sharing it: it contains entity and statistic IDs, configured
  tariffs and prices, settings, and computed household figures. GitHub issues
  are public; never attach an unredacted diagnostics file.

## Known limitations

- Not supported: other alternatives than the former heatings above and a
  combustion car, or none; gas prices per cubic metre; the standing charge of a
  former gas or district heating; solar thermal; investments from a helper; and
  fetching prices from online services. Price sensors you already have can be
  used, though.
- The battery's part is split from the solar saving hour by hour, with the
  battery charging from solar power first and giving to the house first. Within
  an hour that charges and gives, or that charges from both, the split between
  the two can differ from what really flowed; their sum cannot.
- The time before the setup is computed with one average per value, because
  Home Assistant does not know earlier gas, oil, or fuel prices. A price
  sensor's history from before the setup is not used.
- Only data Home Assistant has counts. Savings from before Home Assistant
  recorded the energy dashboard are not included. Entering the original purchase
  cost does not restore those missing savings; payback and return therefore cover
  only the recorded period, not the plant's or device's full lifetime.
- Several cars sharing a wallbox use one average consumption.
- The yearly average is a plain average since counting began; the first and
  last partial seasons can make it a little high or low.
- The energy dashboard and the recorder statistics have no public Python
  interface. HA Eco keeps all access to them in one module and raises
  a repair issue instead of showing wrong numbers if a Home Assistant update
  changes them.

## Removal

1. Remove the cards from your dashboards.
2. Go to **Settings › Devices & services › HA Eco**, open the menu
   (⋮) and choose **Delete**. To remove one category only, use **Delete** in
   that category's menu.
3. Remove the folder `config/custom_components/electricity_lens` and
   restart Home Assistant. For a manual installation there is no separate
   Marketplace or HACS uninstall step.

Deleting HA Eco removes all statistics it wrote; deleting a category
removes that category's saving statistic.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Automated coding agents also follow
[AGENTS.md](AGENTS.md). The words on the cards follow [CONTEXT.md](CONTEXT.md).

## License

MIT License — see [LICENSE](LICENSE).

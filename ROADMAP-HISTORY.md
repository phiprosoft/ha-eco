# HA Eco development roadmap

This roadmap tracks the path from v0.37.1 to a dependable v1.0.0. A checked
item requires implementation, appropriate automated tests, documentation and
the relevant real-world validation; a prototype is not a completed feature.
Release numbers are planning targets, not promises. Merges and releases require
separate authorization.

## Baseline: v0.37.1

- Main `d749a09` and the published v0.37.1 release were inspected on
  2026-12-08. Main's quality-check, hassfest and HACS jobs passed.
- The integration calculates hourly statistics in the backend. A separate
  analytics dashboard offers historical comparisons, baseline and adaptive
  forecasts, a five-model EPREL starter catalogue, operating periods and
  explicit planning scenarios. These are starting points, not evidence that
  the broader v1.0 requirements are met.
- Forecasts use 28 complete UTC days. Observed ranges are descriptive; a new
  empirical 90% weekday error band is independently checked on at most seven
  final-week days and is not a calibrated guarantee. The reference catalogue
  requires manual exact-model selection, and hourly operating periods are not
  appliance cycles. Planning currently supports hourly inputs, constant-power
  loads and simulations.
- A live Home Assistant review confirmed that the installed analytics and
  planning views load after reconnect. The published build was inspected in
  its light theme at 1280×900, 768×900 and 390×844; none showed horizontal
  overflow. The phone view uses two columns for controls and summary metrics,
  and its chart fits the card. Missing recent statistics appeared as unavailable
  with an explanatory note, rather than as zero. This validates the installed
  build only; it is not a review of the PR branch. A follow-up dark-theme check
  at the available 704-pixel embedded viewport showed readable labels,
  discernible card borders and distinct history, forecast and gap colors. Dark
  theme behavior at phone and desktop sizes and Raspberry Pi performance remain
  unverified. A keyboard-only pass on the installed v0.37.1 view traversed the
  data-quality and settings disclosures, Home Assistant navigation and the area
  and metric selectors; the accessibility tree reported focus at each control.
  Focus styling and screen-reader behavior remain unchecked.
- **Live gap-state check (2026-12-09):** after the authenticated HA analytics
  view reconnected, the installed v0.37.1 dashboard rendered the current
  household analysis at a 718×724 browser viewport. The latest seven-day total
  remained unavailable while the chart explicitly marked the missing 2026-12-03
  observation; a preceding complete week and the next-week rate scenario were
  still shown separately. The document had no horizontal overflow and the
  browser console returned no warnings or errors. The embedded browser does not
  expose viewport resizing in this session, so this pass adds no new responsive
  sizes; it does not exercise PR code, the report workflow or dark theme.
- **Live device baseline (2026-12-09):** after reconnecting, the installed
  analytics dashboard loaded a device with all 28 history days and seven
  comparable test days, and its data-quality details opened successfully.
  The household selection was restored afterward. This checks the published
  v0.37.1 build only; it does not validate the new device analysis or catalogue.

## Priorities

1. **Correctness and data quality:** audit missing inputs, timestamps, unit
   conversions, negative prices, meter resets, double counting and historical
   recalculation. Preserve existing statistic semantics and configuration.
   Add regression tests before changing calculations. The planning card now
   requires a deliberate grid-only choice when the hourly PV series is absent;
   old API requests retain their zero-surplus behavior for compatibility.
2. **v0.38 analytics:** validate the existing dashboard on real Home Assistant
   at phone, tablet and desktop widths in both themes; improve accessibility,
   translations and device views. Expand traceable, comparable reference
   data and model matching; validate cycle detection against high-resolution
   data. Improve forecast evaluation, calibration and economic projections.
   Add configurable reports and alerts with statistical anomaly detection and
   deduplication beyond the report ID exposed to caller actions.
3. **v0.39 planning:** support 15-minute prices and constraints, integrate
   compatible forecast providers, and account for load, PV, storage and
   feed-in opportunity costs. First deliver explainable recommendations and
   simulations; actual device control requires explicit separate approval,
   opt-in, safety limits, manual override and fail-safe tests.
   A 15-minute scenario accepts manual lists or timestamped
   sensor mappings in the API and planning card for up to seven days, with
   optional earliest-start and latest-end offsets. Provider-specific formats
   and additional device constraints remain.
4. **v0.40 and later:** support independent systems and multiple devices of
   each type; reduce recorder and frontend overhead; test migrations and
   realistic integrations. Measure 10, 50, 100, 250 and 500 devices and
   1, 5 and 10 years of history, varied intervals and weaker hardware. Label
   synthetic measurements and compare revisions under the same conditions.
5. **v1.0 readiness:** verify the complete commissioned feature set against
   real installations, calculation examples, independent forecast holdouts,
   security and migration tests, accessibility, translations, documentation,
   reliability and performance. Do not equate passing CI with field evidence.

## Current work

- **Consecutive anomaly alerts (2026-12-09):** reports identify runs of at
  least three unusual days in the same direction. The optional sustained
  decrease notification uses the previous three days across report boundaries
  and triggers only when a run first reaches three days in the current report.
  Missing days break a run. Local tests cover gaps, ongoing runs and aggregation
  from hourly statistics. At `0c6b337`, the Linux quality gate, HACS and
  hassfest pass. This remains a statistical screening signal requiring field
  calibration; weather and operating conditions can affect efficiency figures.

- **Device power coverage (2026-12-09):** coverage is explicitly measured
  against the requested seven-day window. The normal recorder adapter already
  inserts both window boundaries, so its denominator was already seven days;
  the explicit denominator also protects alternate or incomplete sample sources.
  At the start boundary, a prior sample is now excluded if its actual age up to
  the next reading exceeds 15 minutes. A recorder regression covers a reading
  14 minutes before the boundary followed by one two minutes after it. Local
  At `93aabe9`, the Linux quality gate, HACS and hassfest pass. Real-sensor
  validation remains pending.

- **Report anomaly history (2026-12-09):** the report action already included
  current-period days in its anomaly history, so long reports could use earlier
  report days. The comparison now includes those days explicitly, allowing the
  action to aggregate the historical period only once without repeating the
  current-period aggregation. A regression covers a reversed long-period input
  and confirms that later observations cannot enter an earlier day's baseline.
  The statistical signal still requires field calibration.

- **Weather forecast error metrics (in progress, 2026-12-09):** the heating
  model and constant-demand baseline now expose MAE, RMSE and signed bias on
  the same complete independent holdout days. Selection still uses MAE and
  requires at least five complete days. The analytics card displays all six
  metrics; regressions cover exact and losing forecasts and missing paired days.
  The Linux quality gate, HACS and hassfest pass at `93aabe9`; validation in HA
  remains pending.

- **Negative dynamic prices (in progress, 2026-12-09):** price levels used a
  positive-only multiplicative threshold, so a seven-day median below zero
  silently disabled cheap/expensive classification. The calculation now uses
  a ten-percent span of the median's magnitude and preserves ordering for
  negative medians, with a floating-point tolerance at the exact boundary;
  pure and Home Assistant statistic regressions cover negative rates and the
  exact threshold. Current validated code head `4d19aaa` passes both GitHub
  workflows with 387 Python tests at 99% integration coverage and 81 card
  tests. Field validation with a live dynamic tariff remains open.

- **Scheduled reports (in progress, 2026-12-09):** added the initial
  response-only `electricity_lens.report` HA action for completed local day,
  week, month and year periods with prior-period comparison, daily coverage,
  missing-data handling and a deduplication ID. Documentation and English /
  German service labels are present. The action returns JSON data and CSV text;
  a bilingual Home Assistant blueprint schedules it once per selected cadence
  and lets users configure notification actions for report, budget, increase,
  decrease or any-alert modes. Linux CI passes 373
  Python tests at 99% total integration coverage; `reports.py` has 100% and
  `services.py` 98% line coverage. Ruff, Pyright, generated-file checks,
  `hassfest` and HACS also pass at the latest validated code revision. The
  report aggregator now aligns expected UTC-hour starts with local report
  windows, including fractional-hour UTC offsets and 23/25-hour DST days. A
  missing expected statistic still makes the day unavailable; no partial-hour
  energy is estimated. Regression cases cover Kathmandu and both Berlin clock
  changes. The
  deployed v0.37.1 dashboard was visually checked in HA after reconnect; this
  does not verify the new report action or blueprint. v0.38 remains unfinished
  and no install package is ready.
- **Period budget warnings (in progress, 2026-12-09):** report actions now
  read the existing saved 30-day budget for cost figures, scale it by the
  completed period's calendar days, and return a three-state
  `budget_exceeded` value. Missing totals or budgets remain unknown. Linux CI
  passes the budget regression tests; coverage is 98% for `services.py`.
- **Finite report arithmetic (in progress, 2026-12-09):** daily and period
  sums, ratios, period changes and scaled budgets now suppress non-finite or
  unrepresentable results instead of returning `inf`/`nan`. Tests cover daily
  and period overflow, finite period ratios despite overflowing daily ratios,
  ratio-period overflow, `NaN` input and a non-finite change. Local Ruff,
  formatting and Pyright pass. Linux CI passed the full suite at code revision
  `5fd96ee`: 373 tests, `reports.py` at 100%, `services.py` at 98%, and 99%
  overall integration coverage.
- **Report notification rules (in progress, 2026-12-09):** the scheduled-report
  blueprint now supports notifications for every report, a saved-budget
  exceedance, a configurable percentage increase or decrease over the preceding
  complete period, or any of those alerts. A decrease can flag a COP decline,
  but one two-period comparison is not a sustained efficiency diagnosis. This
  working change adds an optional same-weekday median/MAD detector using up to
  eight complete reference days and a minimum of six; it reports missing
  history as unavailable. Regression tests cover high and low outliers, zero
  MAD, incomplete days, insufficient history, recorder lookback and blueprint
  alert conditions. At `08e93c2`, Linux CI passes 377 tests with 99% overall
  integration coverage, `reports.py` at 100%, and `services.py` at 98%; Ruff,
  Pyright, generated-file checks, `hassfest` and HACS pass. The full Python
  suite cannot start on Windows because HA's pytest plugin imports Unix-only
  `fcntl`. Field calibration, sustained efficiency trends, savings
  opportunities and forecast-based report warnings remain open. The stable
  report ID supports caller-side deduplication, and an
  optional dedicated `input_text` helper in the blueprint suppresses repeat
  notifications for the same report. Linux CI passes at `994267c`:
  375 tests, `reports.py` at 100%, `services.py` at 98%, and 99% overall
  integration coverage; `hassfest` and HACS pass too.

- **Forecast evaluation (in progress, 2026-12-09):** the working branch adds
  two expanding-history, out-of-sample windows for the standard weekday-mean
  forecast and reports paired days, window count, MAE, RMSE and signed bias.
  Ratio forecasts reproduce the production method by forecasting numerator and
  denominator separately. German and English diagnostics explain that the
  sequential windows are short evidence, not independent long-term validation.
-  At `7aab00d`, Linux CI passes 378 Python tests with 99% overall integration
  coverage and `analytics.py` at 100%; the 80 card tests, Ruff, Pyright and
  generated-file checks pass. GitHub `Validate` also passes `hassfest` and
  HACS. The complete HA suite is not runnable on this Windows host because its
  pytest plugin imports `fcntl`.
- **Latest validated code state (2026-12-09):** draft PR #29 is open and
  unmerged. Exact code head `4d19aaa` passes GitHub `Validate` and
  `CI/CD Pipeline`: 387 Python tests, 99% total integration coverage, 81 card
  tests, Ruff, formatting, Pyright and generated-file checks; `reports.py` has
  100% line coverage, and `hassfest` and HACS pass too. The new report timezone
  handling, EPREL declarations and negative-price behavior are covered.
  The local Windows checks cover the isolated modules and card suite, since
  Home Assistant's pytest plugin cannot initialize there because it imports
  Unix-only `fcntl`. The PR branch is not installed in HA, so v0.38 is still
  under development and is not yet a HA installation package or release. A live
  authenticated check on 2026-12-09 confirmed the installed analytics page loads
  current recorder-backed data; it does not exercise the PR features.

- Analytics loading and input-change messages use polite live status, while
  failures in the main analysis, catalogue, weather, battery and
  operating-period views use alert semantics for assistive technology.
  Regression coverage checks the role and announcement attributes; all 80 card
  tests, the generated bundle and CI pass. A live keyboard and screen-reader
  review in Home Assistant is still outstanding.

- The deployed analytics card was manually inspected in HA's dark theme at an
  approximately 704-pixel embedded viewport. Text and card boundaries remained
  readable, and chart colors still distinguished history, forecast and missing
  slots. The profile was returned to its original Auto theme afterward. This is
  not a PR-build review or a dark-theme check at phone and desktop sizes.

- The baseline analytics response now includes an empirical 90% error band
  when at least 14 finite weekday leave-one-out errors exist. The band uses a
  finite-sample corrected absolute-error quantile; a separate final-week
  coverage check calibrates only on the first 21 days. The analytics card plots
  and tables the band, shows the final-week hit rate, and exports its bounds
  separately from observed weekday ranges. Missing or insufficient calibration
  samples leave bounds unavailable. This short holdout does not prove
  long-term calibration; temporal dependence, seasonal change and broader
  field validation remain open. The current head's complete Linux integration
  gate passed (see latest PR state above).

- Synthetic analytics measurements on Windows / Python 3.14.10 (Ryzen 7
  4700U) processed the full 10/50/100/250/500-device matrix for 1/5/10-year
  hourly maps. Wall-clock seconds for one untraced run per workload were:

  | History | 10 devices | 50 | 100 | 250 | 500 |
  |---|---:|---:|---:|---:|---:|
  | 28 days | 0.015 | 0.072 | 0.144 | 0.361 | 0.720 |
  | 1 year | 0.033 | 0.166 | 0.333 | 0.833 | 1.655 |
  | 5 years | 0.138 | 0.697 | 1.402 | 3.629 | 7.316 |
  | 10 years | 0.272 | 1.345 | 2.705 | 6.828 | 14.056 |

  Each device analyzes only its latest 672 hourly slots. A separate traced run
  reported peak Python allocations of about 1.4 MB, 10.8 MB and 21.5 MB for a
  single sequential device map of 1, 5 and 10 years. The 28-day row uses three
  timing repeats; each long-history workload has one timing sample, so those
  values are indicative, not stable medians.
  These synthetic measurements include map creation and calculation; they do
  not measure Home Assistant recorder I/O, concurrent updates, total process
  memory or Raspberry Pi performance. No prior-revision comparison has been
  made.

- On 2026-12-08, the live installed analytics view was manually reviewed at
  desktop (1280×900), tablet (768×900) and phone (390×844) viewport sizes in
  the light theme. The document stayed within the viewport at all three sizes;
  the phone summary reflowed to two columns and the chart stayed inside its
  card. Missing recent statistics were clearly shown as unavailable with a
  data-quality explanation. This is field evidence for the deployed build,
  not for the uninstalled PR branch; the dark theme and keyboard/screen-reader
  behavior still need review.

- The analytics card now exposes the three candidate models' week-three
  validation MAEs in a collapsed details table, along with the validation-day
  count. This makes the selection evidence inspectable while retaining the
  separate week-four test metrics. English and German strings and a card render
  test were added. Linux CI passed on `fc4043b` with 80 card tests. Local HA
  rendering of this PR code remains pending because the installed instance
  still runs the published build.

- Optional analytics forecast sensors now share an hourly cache per config
  entry. Their enabled figures are resolved together, overlapping recorder
  statistic IDs are read in one batch, and activating or removing an entity
  invalidates the batch. The forecast calculation remains unchanged. Regression
  coverage checks union/deduplication, ratio results and cache reuse. Linux CI
  passed at `b4c4ef8` with 350 Python tests; `sensor.py` coverage is 99%. The
  complete local quality gate passed Ruff, formatting and Pyright but pytest
  cannot initialize on Windows because Home Assistant's plugin imports
  Unix-only `fcntl`.

- At code head `fc4043b`, draft PR #29 passed Linux `quality-check` with 350
  Python tests, 99% total integration coverage and 80 card tests, plus
  `hassfest` and HACS on 2026-12-08. The PR remains unmerged. The local Windows
  pytest gate stops during Home Assistant startup at its Unix-only `fcntl` import.
  The live HA review confirmed that the installed analytics and planning views
  reconnect and load at the current desktop width. This validates the installed
  build only; the PR branch and phone/tablet widths remain unreviewed.

- The hourly schedule card now sends an explicit `grid_only` choice and asks
  users to provide PV surplus or select the no-surplus assumption. The backend
  rejects an explicit false choice without a PV series and conflicting
  grid-only plus PV input, while requests predating the field keep their
  existing behavior. Regression tests cover the choice and compatibility;
  the complete Linux quality gate at the current PR head passed.

- The planning inputs preserve explicitly missing single-hour PV forecast
  slots rather than turning them into zero surplus. Card regression tests and
  the complete Linux quality gate passed at the current PR head. A visual
  Home Assistant check remains outstanding.
- The optional cost forecast sensor now compares its existing 30-day rate
  scenario with the saved per-area cost budget and exposes `budget_exceeded`
  for Home Assistant automations. It is unknown when the profile budget or
  complete forecast is unavailable. The integration does not send notifications
  itself; users can choose the notification service and trigger in HA. Its
  added sensor test passed in the current Linux quality gate. The local
  Home Assistant test gate still cannot initialize on Windows because Home
  Assistant imports Unix-only `fcntl`.
- Optional analytics forecast sensors expose out-of-range dates and a tri-state
  flag from the existing 28-day calculation, without another recorder query.
  It compares each of the latest seven complete daily figures with the minimum
  and maximum of up to three earlier matching weekdays; the flag is unknown if
  no day can be compared. This gives automations a descriptive trigger for
  unusual use, not a calibrated alert probability. The new sensor test is
  covered by the passing Linux quality gate. The live HA review of the deployed
  build does not verify the uninstalled PR branch or its sensor attributes.
- The standalone analytics card was manually rendered with synthetic WebSocket
  responses in a local browser mock on 2026-12-08. The 703px-wide view showed
  the controls, four summary metrics and history/forecast chart without visible
  horizontal overflow; both light and dark mock themes were
  inspected. This checks the card's own rendering, not Home Assistant's actual
  card host, theme variables, icons, device widths or runtime WebSocket path.
  The local browser has no viewport override capability, so phone/tablet/desktop
  screenshot coverage at phone/tablet/desktop widths remains open; the live
  Home Assistant review checked the deployed build only, not the PR branch.
- An isolated Windows run of 87 existing pure-module tests passed for
  planning, forecast inputs, adaptive and baseline analytics, battery
  accounting, operating periods, references and weather modeling. It disabled
  Home Assistant's pytest plugin and integration initialization; it is not an
  integration test or a substitute for the complete quality gate.
- The weather model now refits its slope when its nonnegative base constraint
  is active. A synthetic regression case reduces squared fitting error against
  the former clipped-intercept method; this does not establish real-world
  forecast accuracy or replace independent field validation.
- **Weather model selection (implemented, field validation pending, 2026-12-09):**
  keep the seven-day temperature model only when at least five test days are
  complete and its untouched test-week MAE is no worse than the constant-demand
  baseline. Otherwise leave its forecast unavailable while retaining both
  errors for review. Regressions cover a constant-demand holdout where the
  fitted weather model loses and a week with only four comparable days. At code
  head `f5907d2`, GitHub CI passes 390 Python tests at 99% integration coverage,
  all 81 frontend tests, Ruff, formatting, Pyright, generated-file checks, HACS
  and hassfest. Live validation remains open because HA still runs the published
  v0.37.1 build; the model is also not validated across longer seasonal datasets.
- The new 15/60-minute scenario has tests for negative prices, gaps, PV
  opportunity costs, explicit grid-only inputs and hourly compatibility. The
  card's automated test covers manual 15-minute input and grid-only selection;
  its Home Assistant WebSocket path passes the Linux CI gate. Visual review of
  the PR branch remains open because the live HA instance has the installed
  release, not this PR.
- Quarter-hour sensor mappings are aligned to UTC without filling gaps or
  duplicate slots. Tests cover unit conversion, the autumn clock change and
  the Home Assistant WebSocket path in Linux CI; provider-specific formats
  still need field validation.
- Quarter-hour list attributes can also be aligned using explicitly chosen
  timestamp and value field names. This generic format does not identify a
  provider or infer its interval length, units or nested data structure.
- An isolated run of 57 planning, forecast-input and weather-model tests
  reached 100% line coverage in those three modules on Windows. Home Assistant
  initialization was bypassed; this is not integration or end-to-end coverage.
- The quarter-hour horizon is seven days (672 slots). A single synthetic
  Windows/Python 3.14 run with 672 slots and a 336-slot operation evaluated
  337 windows in 0.021 s. This calculation-only observation is not a
  Home Assistant, concurrency or Raspberry Pi benchmark.
- A bounded operating window is available in the interval API and card.
  Isolated tests cover boundaries, infeasible windows and references outside
  the window. New forecast loads clear offsets tied to the previous start.
- Device operating-period analysis now uses the energy dashboard's registered
  power sensor when available. It time-weights the last seven days of W/kW
  samples, censors gaps over 15 minutes, and falls back to the existing hourly
  analysis for unsupported, invalid or overly dense histories. The recorder
  query itself is limited to 100,001 states. Its WebSocket fallback and bounded
  query tests passed in Linux CI at code head `49b872c`. This remains a period
  detector, not verified appliance-cycle detection; field validation and cycle
  classification remain open.
- Interval planning can use an explicit per-slot device energy profile instead
  of constant power. Isolated tests cover changing demand, PV valuation and
  invalid or incomplete profiles. Automatic profile detection is not provided.
- The explicit investment scenario reports an IRR for one-sign-change cash
  flows when a solution is bracketed between −99.9% and 1000%. Ambiguous or
  out-of-range cases remain unavailable. Its Home Assistant WebSocket test
  passed in the current Linux integration gate.
- Adaptive and baseline forecasts expose MAE, RMSE and signed bias on the
  same available independent test days. Isolated tests cover overestimation,
  underestimation, mixed errors and missing days; longer independent
  evaluations and long-term interval calibration remain open.
- The final test week also reports how many comparable days fell inside the
  earlier weekday ranges. This is a descriptive check of at most seven days,
  not a calibrated prediction interval or evidence of long-term coverage.
- The optional forecast sensor exposes the existing bias and the range check
  from the same calculation, without another recorder query. Its extended
  Home Assistant test passed in the current Linux integration gate.
- Analytics percentage changes, 30/365-day rate scenarios and report
  aggregation now return unavailable when finite inputs produce a non-finite
  result. Further audit of extreme-value overflow in other derived metrics
  remains open.
- Backtest error pairs that overflow are excluded; adaptive candidates use the
  same comparable days. RMSE scales before combining errors to avoid an
  unnecessary intermediate overflow when the final result is representable.
- The analytics card can export its selected backend analysis and completed
  weather, battery, operating-period and reference supplements as versioned
  JSON, preserving nulls and rejecting non-finite numbers. Relevant scenario
  inputs are recorded with the corresponding supplement.
- A browser-object simulation checks the JSON download, optional supplements,
  error handling and retry. No Home Assistant browser session was open during
  the 2026-12-08 surface inventory, so this is not a visual or HA runtime test.
- Planning results and no-window messages are removed when an input or the
  grid-only selection changes; a card test covers both interactions. The card
  suite has 79 passing tests; visual Home Assistant checks remain outstanding.
- Editing analytics reference, budget or quantity clears the displayed
  analysis and disables its exports until updated. Editing optional weather,
  battery or operating inputs clears previous supplemental analyses. A card
  interaction test covers reference and weather inputs; HA visual checks remain.
- Editing the confirmed cycle count removes the previous energy-label
  comparison and its apply action until the comparison is calculated again.
- The dated EPREL snapshot now contains 54 manually selectable models
  across washers, dishwashers, tumble dryers and refrigerators. Forty-nine
  entries have been added to the original five-model starter catalogue.
  Bosch KIN86NFE0G, AEG ORC6M301DV 925993849 and Liebherr
  ICBN 3324_993053751 were checked against EPREL sheets on 2026-12-10.
  Bosch KIV86NSE0 (267 L, 229 kWh/year, E) and KIR81VFE0G (310 L,
  114 kWh/year, E) were checked against their EPREL sheets on 2026-12-10.
  The five added Samsung washer and Siemens dishwasher records were checked
  against official EPREL product sheets on 2026-12-08. A further Siemens
  dishwasher (SN63EX04TE, registration 1942205) and nine Bosch washer,
  dishwasher, and Bosch/Samsung/Liebherr refrigerator records were verified on
  2026-12-09. Four more dryer sheets were verified on 2026-12-09: Bosch
  WQG233DNPL (8 kg, 1.02 kWh/cycle, C), Siemens WT45HVA3 (8 kg, 1.32 kWh,
  E), Electrolux EW7D495UDE (9 kg, 1.06 kWh, C), and Gorenje DG2P7E/PL
  (7 kg, 1.25 kWh, E). These are supplier declarations under Delegated
  Regulation (EU) 2023/2534, not measurements of household use. Washer values
  combine full/partial loads and dryer values are weighted per drying cycle.
  Five additional refrigerator declarations were verified against EPREL sheets
  on 2026-12-09: Bosch KGN27NBEAG (255 L, 229 kWh/year, E), Samsung
  BRB80F30BES0 (298 L, 229, E), RB34C602EWW (344 L, 254, E), RB38C636DB1
  (386 L, 211, D) and RF24BB620EB1 (674 L, 338, E). Annual totals and volumes
  are label values, not household measurements. Regression tests assert all
  five registrations, values, classes and source-document identities. At code
  head `09e4f44`, both GitHub workflows pass: 391 Python tests at 99% integration
  coverage and 81 frontend tests; Ruff, formatting, Pyright, generated-file
  checks, HACS and hassfest also pass.
  Broader device coverage and ongoing catalogue maintenance remain open.
- The `match_reference` decision mode returns a candidate only for a unique
  complete manufacturer/model match; model punctuation and suffixes remain
  significant. The card proposes a match from the meter's registry device on
  catalogue load, without applying it. The user must verify the meter/appliance
  association; the Home Assistant registry and WebSocket tests passed in Linux
  CI. Real registry data still needs field validation.
- The calculation-only synthetic benchmark now includes 500 devices and
  selectable 1-, 5- and 10-year input maps; it still forecasts the latest
  28 days. On the Windows development host with Python 3.14.10, the original
  28-day sequential batch took a median 0.727 s and peaked at 104,224 traced
  Python bytes for 500 devices. One-repeat long-history runs completed at 1, 5
  and 10 years for ten devices each (0.033/0.135/0.259 s; 1.43/10.76/21.51 MB
  peak traced Python allocations). The full 15-case device-by-history matrix
  (10, 50, 100, 250 and 500 devices across 1, 5 and 10 years) also completed
  with three timing repeats per case. Median runtime ranged from 0.033 s to
  14.265 s; traced Python peak ranged from 1.43 MB to 21.51 MB. Checksums
  matched. These are synthetic data construction and calculation figures, not
  recorder, startup, concurrent device memory, network or dashboard performance,
  and not a Raspberry Pi result.
- A same-host comparison against `origin/main` (`d749a09`) measured the
  synthetic 500-device, 28-day sequential batch at 0.717 s median and 104,224
  traced bytes for main, versus 0.725 s and 104,880 bytes for the working tree;
  both checksums were 39,018. This single comparison does not establish a
  performance regression or improvement and excludes integration overhead.
- A wider isolated run passed 140 calculation and analytics tests on Windows.
  It disabled the Home Assistant pytest plugin and did not exercise the full
  integration; the current PR head has since passed the complete Linux quality
  gate separately.
- At `9dc2a79`, the economics scenario accepts optional pessimistic and
  optimistic annual-saving assumptions around the existing realistic value.
  Each case reports nominal and discounted balances, payback, cash flow and
  IRR under the same grants, costs, growth, degradation, discount, term and
  replacement inputs. The existing base result remains unchanged; optional
  bounds must be supplied together and ordered. The card and README identify
  all three as user-entered assumptions, not measured savings or calibrated
  probabilities. Linux CI passed 379 Python tests at 99% total integration
  coverage and 80 card tests; Validate and CI/CD Pipeline passed at this exact
  head. This remains a scenario calculator: it does not infer a future annual
  saving from measured HA history. The live HA review covered the installed
  version only, so this PR card has not been installed or visually checked.
- **Finite category return metrics (implemented, 2026-12-09):** the measured
  category IRR no longer reports its 500% search ceiling as an exact result;
  returns outside the supported range and non-finite inputs remain unavailable.
  Payback, years-left and annual averages also suppress unrepresentable values.
  The discount calculation uses a stable `expm1` form. Pure regressions cover
  over-range returns and extreme finite money values. At exact code head
  `ee3bd65`, GitHub CI passes 387 Python tests at 99% integration coverage and
  81 frontend tests; Validate and CI/CD Pipeline (Ruff, formatting, Pyright,
  generated-file checks, HACS and hassfest) both pass. The Windows pytest plugin
  imports Unix-only `fcntl`, so full HA integration tests run in Linux CI.
- **Early annual-saving projection (field validation pending, 2026-12-09):** a
  separate translated HA sensor annualizes tracked hourly saving after 90 days
  and before a full year. It excludes separately entered aggregate history,
  reports its basis length, and marks partly estimated heat-pump data. The
  economics card labels each estimate and only shows a combined estimate when
  every area has sufficient history. The existing historical annual average
  remains separate and unchanged. README, pure calculation tests, integration
  assertions and card tests cover the behavior. Ruff, formatting and Pyright
  pass locally; the full gate cannot start on Windows because HA's pytest
  plugin imports Unix-only `fcntl`. At `f296fbb`, Linux CI passes 380 Python
  tests at 99% total integration coverage and 81 card tests; Validate and
  CI/CD Pipeline (including HACS, hassfest, Ruff, Pyright and generated-file
  checks) are green. The installed PR code still needs visual validation.
- **Recent-week coverage in the analytics overview (in progress, 2026-12-09):**
  show how many of the latest seven days are complete directly below the recent
  total. A missing day keeps the total unavailable; the new detail makes that
  state easier to interpret without treating gaps as zero. English and German
  strings and a rendering regression case are covered. At `274fb82`, GitHub
  CI passes 380 Python tests at 99% integration coverage and 81 frontend tests;
  TypeScript, Ruff, Pyright, generated-file checks, HACS and hassfest also pass.
  The live HA view is still running the installed v0.37.1 build, so this branch
  change has not been visually checked in HA.
- **Accessible daily history table (in progress, 2026-12-09):** extend the
  existing collapsed forecast table to include all 28 observed days and the
  seven forecast days. Use row and column headers, identify observed versus
  forecast values, and retain missing days as “Missing data.” English and
  German labels are present. The card regression check verifies the 35 rows,
  date row headers and a missing observed value. At `85c09a5`, GitHub CI passes
  380 Python tests at 99% integration coverage and 81 frontend tests;
  TypeScript, Ruff, Pyright, generated-file checks, HACS and hassfest also pass.
  Live HA and screen-reader review remain pending because the installed
  instance still runs v0.37.1.
- **Accessible table name (implemented, 2026-12-09):** the 35-row observed and
  forecast table now has a localized, visually hidden `<caption>`, so assistive
  technology can identify the table independently of its surrounding disclosure.
  The existing row and column headers and missing-data labels remain intact.
  English/German regressions pass; all 81 frontend tests, TypeScript checking and
  the generated card build pass locally. Screen-reader announcement order still
  needs live validation against the PR build.
- **Scheduled forecast-budget alert (in progress, 2026-12-09):** connect an
  enabled HA Eco cost forecast sensor to the bilingual scheduled-report
  blueprint. The new alert compares the sensor's existing 30-day rate scenario
  with its saved budget; it is explicitly documented as a simple unchanged-rate
  projection, not a calibrated forecast. An optional dedicated `input_text`
  helper sends once on the first scheduled run above budget and rearms when the
  sensor returns within budget. Notification templates expose the projected
  amount, budget and status. Blueprint regression coverage now exercises
  exceeded, within-budget, unavailable and deduplication states. At exact code
  head `4bc3c60`, GitHub CI passes 381 Python tests at 99% integration coverage
  and 81 frontend tests; Ruff, formatting, Pyright, generated-file checks,
  HACS and hassfest also pass. Live HA blueprint validation and field
  calibration remain open.
- **Tariff-savings analytics (in progress, 2026-12-09):** expose the existing
  grid tariff-saving statistic as an analytics figure when price levels are
  present. The card labels it as tariff saving in English and German and
  identifies the 30-day rate scenario as an extension of the recent weekly
  value, not a future-price forecast or behavioral savings estimate. WebSocket
  and card regression coverage uses the existing statistic; 384 Python tests
  pass at 99% integration coverage, and 81 card tests pass. The authenticated
  HA dashboard reconnected after a read-only reload and rendered real analysis
  data. Live validation of this feature remains open because the running
  integration and card are still v0.37.1; the PR branch is not installed.
- **v0.38.0 frozen-candidate acceptance (2026-12-11, commit `3763610`):**
  PR #29 remains a draft. GitHub Validate and CI/CD Pipeline pass for the exact
  commit; no review threads or submitted reviews are present. The exact test
  archive contains 35 tracked blobs and has SHA-256
  `b00ae8cc87f002bb306c544f4db551b8e010f6d0a7524c9e2af882e8eebfc14f`.
  Isolated HA OS 18.4 / Core 2026.12.2 clean-install and v0.37.1 upgrade runs
  passed. The upgrade retained its config entry, Energy source settings, all 13
  entity IDs and seven statistic IDs. Synthetic complete-day reports returned
  2 kWh and EUR 0.60, repeated report IDs were deduplicated, the scheduled
  blueprint sent one notification, and quarter-hour planning selected the
  expected negative-price/PV window. CSV and JSON agreed on 28 observed days,
  seven forecast days and 14 kWh weekly totals. Additional HA probes covered
  daily budget alerts, exact EPREL match and explicit comparison, no identity
  proposal for an unlinked meter, weather holdout availability, tariff costs
  including a negative price, and economics scenarios. The card-level axe scan
  found no contrast violation in analytics or planning cards at 390 px in
  either theme after the `3763610` fix. Package integrity and these scenarios
  pass; release readiness remains open pending full accessibility and keyboard
  review, more varied planning profiles, clock-change and anomaly checks,
  real linked/ambiguous appliance identities, live weather-source retrieval,
  historical dynamic-tariff recorder validation, and operational HA performance
  measurements. The manifest still identifies itself as v0.37.1; no version
  bump, merge, or publication has been made.

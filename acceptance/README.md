# Home Assistant acceptance for v0.38

## v0.46 Recorder performance probe

The loopback-only `performance.mjs` creates uniquely named synthetic hourly
statistics in an isolated Home Assistant instance, queries 28-day, 1-year,
5-year and 10-year windows three times, verifies row counts and energy totals,
and clears its test statistics. It records median and p95 WebSocket round-trip
latency. The exact isolated run against the v0.45 package is in
[`v046-performance-9a293d8-ha.json`](evidence/v046-performance-9a293d8-ha.json).

Set `HA_PERFORMANCE_ISOLATED=1` in addition to the package identifiers and
loopback `HA_TEST_URL` / `HA_TEST_TOKEN` described above, then run:

    node acceptance/performance.mjs

The test refuses non-loopback hosts and uses only namespaced test statistics.
It measures Recorder query latency only. It does not measure HA Eco's analytics
computation, UI rendering, or full-system behavior, and its one-vCPU QEMU
latencies are not a hardware-independent performance target.

The live integration probe `analytics-performance.mjs` measures the aggregate
and an individual PV forecast at 2, 10, 50, 100, 250 and 500 configured sources.
It imports 35 days of synthetic hourly production per source, waits for HA Eco
to adopt each Energy preference change, checks the 672-hour forecast window and
expected kWh, then restores the original Energy preferences and clears the test
statistics. To run it, use the same environment variables as above; optionally
set `HA_PERFORMANCE_SOURCE_COUNTS=2,10` for a smaller diagnostic run. The exact
500-source isolated run is recorded in
[`v046-analytics-performance-9a293d8-ha.json`](evidence/v046-analytics-performance-9a293d8-ha.json).

## v0.45 multi-PV candidate installation

The exact PR #41 code at commit `9a293d8922b98a4403b231a2e4a2ec631ce03fb0`
was packaged with SHA-256
`5ecf747c3eeb43350f583bc4286bb73d2d3ebb38688ec396350eb303a7bde0f6` and
installed in isolated HA OS 18.4 / Core 2026.12.2. The QA archive retains the
repository manifest version 0.38.2; it is not a published release. The frontend
bundle hash matched, and HA Eco loaded after the Core restart.

Two named synthetic solar sources appeared as separate analytics areas beside
the existing aggregate. Their production statistics were
`sensor.synthetic_pv_east` and `sensor.synthetic_pv_garage`; the aggregate and
both source areas were returned by the live `electricity_lens/figures`
WebSocket command. The original Energy preferences were restored and compared
exactly after the check. The sources had no Recorder readings, so this runtime
check validates HA configuration parsing and area exposure, not numeric totals;
those are covered by the Linux Recorder tests. Browser rendering remains open.
See [`v045-9a293d8-ha.json`](evidence/v045-9a293d8-ha.json).

## v0.43 multi-system candidate installation

The QA-only archive for candidate `6b93003` (SHA-256
`5cd6f4c23df444fb56312ab02385452706c1902a0b4dcdfb20411a829d604960`) was
installed in isolated HA OS 18.4 / Core 2026.12.2. The package and frontend
bundle hashes were verified in the guest; Core restarted and the HA Eco entry
loaded. The previous integration directory is preserved at
`/mnt/data/ha-eco-acceptance/integration-before-v043`.

For the live check, four synthetic device meters were temporarily added to the
Energy dashboard. The actual HA subentry flows created two heat pumps and two
wallboxes; all four category areas and saving statistic IDs were distinct, and
used meters were excluded from another heat-pump flow. The integration stayed
loaded. The temporary meters and subentries were then removed and the original
grid source was verified restored. Exact results are in
[`v043-6b93003-ha.json`](evidence/v043-6b93003-ha.json). The runtime smoke
verified HA flow and registry behavior; its synthetic meters had no history. Numeric calculations are separately covered by the Linux HA
integration suite: its Recorder fixture gives the legacy wallbox 1.0 kWh/h and
the second 0.2 kWh/h, yielding EUR 15.51 and EUR 3.102 over 47 counted hours.
The test also confirms that removing the second system leaves the legacy
statistic intact. This is synthetic test data, not evidence from a real home.
Browser rendering and real household device behavior remain unverified.

Use a disposable Home Assistant instance with the Energy dashboard configured.
Record its Core version and the package SHA-256 and commit before installation.
For the upgrade, configure v0.37.1 first and take a snapshot of the config
directory and recorder database after stopping Home Assistant. Replace the
integration directory with the candidate, restart with the same config and
recorder database, and compare the config entries, entities and historical
statistics against the baseline. Use a fresh config directory for the separate
clean-install run and complete the normal integration setup.

## Leakage-free weather model check

The server package at commit `d60f5b296b6d02045acf23317219041c4aa539ec`
(SHA-256 `12e0735faf05c85627debda8f49b319c775fb1fa7ef4f0e82be53da63abe3f6c`)
was installed in isolated HA OS 18.4 / Core 2026.12.2. The authenticated
`weather_estimate` WebSocket decision returned 38 kWh/day and 266 kWh for a
synthetic 6 °C forecast; the validation and independent test MAE were both
zero. A second scenario made the validation baseline win but the later test
favor weather; the model correctly stayed unavailable. Four complete
validation days were also insufficient. Inputs and exact responses are in
[`result.json`](evidence/v0.40-weather-validation/result.json).

The returned forecast was rendered in the actual analytics card at 390, 768
and 1280 px in both themes using frontend bundle SHA-256
`ebb701b78045755f7b6297bdc17de27ccb83eb9174985e82999b7485eb5ee102`. The
card is a named region; no axe findings targeted it in either theme. The full
HA page scan reported four findings outside the card. All six captures had no
horizontal overflow or page errors ([layout evidence](evidence/v0.40-weather-validation/layout.json)).
Those captures display synthetic API output to check presentation; they do not
validate retrieval from a live weather entity. Keyboard and screen-reader
review also remain open.

## Dynamic and negative tariffs

The exact package at commit `8b0222825a955209efdb8e4551f5d48e8163eb12`
(SHA-256 `5f6ba0dc92fe41224cf9cc4e72327671935dea28dd8b455d3ea64d70fdd92ac8`)
was installed in isolated HA OS 18.4 / Core 2026.12.2 with its existing
synthetic Recorder fixture. The fixture records 1 kWh at 03:00 and 15:00 UTC
each day. A 35-day dynamic price series used EUR 0.20 normally, EUR -0.10 at
03:00 and EUR 0.40 at 15:00. The expected daily grid cost is EUR 0.30 and the
tariff saving is EUR 0.10.

For 2026-12-09, HA Eco returned EUR 0.30 grid cost and EUR 0.10 tariff saving;
both reports were complete with 100% coverage. Restoring the original fixed
EUR 0.30 price returned the expected EUR 0.60 cost report, also complete at
100% coverage. The inputs, exact totals and restoration result are in
[`8b02228-dynamic-tariff.json`](evidence/8b02228-dynamic-tariff.json).

## Versioned 0.38.0 release smoke

The exact 0.38.0 package at commit `b0736ec` (SHA-256
`a623dcf9d5024fcc33b360e721fca79db3a4ca0040ef564037595ef897223353`)
was installed over the existing integration in isolated HA OS 18.4 / Core
2026.12.2. The integration loaded idle, the configured EUR 0.30 grid source
remained selected, and the 2026-12-09 Recorder history still held 24 covered
hours, 2 kWh and EUR 0.60 cost. The daily report was complete at 100% coverage.
See [`0.38.0-smoke-b0736ec.json`](evidence/0.38.0-smoke-b0736ec.json).

## Quarter-hour planning

Expose the test instance on loopback. With Node.js 22, set HA_TEST_URL to its
HTTP URL and HA_TEST_TOKEN to a token belonging to the disposable instance.
Set `HA_TEST_COMMIT` and `HA_TEST_PACKAGE_SHA256` to the exact candidate
identifiers, then run the probe once on each candidate installation and retain
the JSON output.

    node acceptance/planning.mjs

The synthetic profile has five 15-minute slots and a two-slot 1 kWh load.
The missing tariff invalidates both windows that touch it. Starting at slot 2
uses 0.5 kWh of grid energy at -0.20 per kWh and 0.5 kWh of surplus with
0.05 per kWh in forgone feed-in revenue. The expected cost is -0.075, below
the other valid window at 0.175. The default reference crosses the missing
tariff, so its cost and the savings are unavailable.

The probe reports the Core version received during authentication, its inputs,
expected and observed values, and pass or fail. Attach the package identifiers
to the result to distinguish the candidate from other builds with the same
manifest version. The local protocol check with the actual planning function
passed. The clean-install and upgrade runs in Home Assistant are still open.

## Live Nord Pool price import

The exact package at commit `936ad2a2bc1f96b03e06aa257dce9570f7d6321d`
(SHA-256 `fe5c9ed48b6570c1187f79dd778384b563632e46617d69dd26f33cf87bc9371c`)
was installed in isolated HA OS 18.4 / Core 2026.12.2. The built-in Nord Pool
integration was configured for SE3 and EUR. The planning card called
`nordpool.get_prices_for_date` for 2026-12-12, normalized four live 15-minute
rates with a 1.2 spot factor and EUR 0.02/kWh fee, then loaded those values.
Each displayed price matched `price_per_MWh / 1000 * 1.2 + 0.02` to the stored
precision. The exact source intervals and expected/observed values are in
[`936ad2a-nordpool-live.json`](evidence/936ad2a-nordpool-live.json). No device
commands were issued; this was not a production Home Assistant installation.

## Combined planning card: themes and widths

The exact package (SHA-256
`257d15e477ab5727dffe80b2e2f61636d19f770089b4043b0526be5d7fa9da93`) was
built from source commit
`11c99b67ff9809236245ef8f7e654fcff4e9710e` and installed in isolated HA OS
18.4 / Core 2026.12.2. The **Combined devices**
planning mode was rendered in light and dark themes at 390, 768 and 1280 px.
All six captures had no page or card horizontal overflow and no browser page
errors. The axe scan found no violations in the planning card after its
controls were placed in a named region. Its whole-page scan still reports
Home Assistant shell findings (`landmark-one-main`, `meta-viewport`,
`page-has-heading-one` and the shell's `region`); these are not card findings.
Manual screen-reader review remains open. See
[`v0.39-portfolio-theme/result.json`](evidence/v0.39-portfolio-theme/result.json)
and the six captures beside it. A focused keyboard run in the German UI at
390 px also passed mode selection, add-device focus, Tab order, Space activation
of storage and focus restoration after removal; see
[`keyboard.json`](evidence/v0.39-portfolio-theme/keyboard.json). This was an
isolated test instance, not a production installation.

## Isolated test environment

Home Assistant OS 18.4 boots in a local QEMU virtual machine with the web
port forwarded on localhost. The published SHA-256 for the compressed OS
image matched. Both integration archives were transferred and their SHA-256
values matched inside the guest. The v0.37.1 baseline archive was extracted
into the guest configuration directory. The Supervisor and its landing page
responded during first-time initialization. The Core onboarding API was
still pending when checked, so integration setup and acceptance results
remain open.

The Supervisor began provisioning Core 2026.12.2. The Windows host ran low
on space while unpacking it, so the VM was stopped before the volume filled.
The disk was compressed in place from 5.37 GB to 2.68 GB on disk. QEMU
reported no QCOW2 errors and the VM booted again from the same disk.

The planned baseline uses 840 synthetic UTC hourly Recorder rows, with
two 1 kWh increments per day for 35 days. The source total is 70 kWh and
the fixed EUR 0.30/kWh tariff implies EUR 21.00. The last two complete
UTC days should each report 2 kWh and EUR 0.60. The upgrade comparison
captures the config-entry ID, energy source settings, entity IDs and
statistic IDs before swapping the integration. A separate clean
installation and screenshot run are still required.

## First runtime results

- Home Assistant OS 18.4, Core 2026.12.2, isolated QEMU VM. The Core
  web service uses guest port 80. The VM boots with WHPX and one virtual CPU.
- Baseline v0.37.1 installed through its config flow. Recorder returned
  all 840 synthetic hours and 70 kWh. The configured fixed tariff is EUR 0.30/kWh.
- Upgrade from v0.37.1 to c2a2a9d passed startup and identity checks.
  The loaded config entry, grid source settings, 13 entity IDs and seven
  statistic IDs were preserved.
- The live quarter-hour WebSocket scenario passed. With a missing tariff,
  one negative price and 0.5 kWh of PV surplus, the best window was
  slots 2 through 4 (exclusive end), with a cost of EUR -0.075.
- Daily energy and cost reports failed for the complete synthetic series.
  On 2026-12-09 UTC the source had 24 hourly rows totaling 2 kWh and
  the HA Eco grid coverage statistic had all 24 hours. HA Eco stored two
  nonzero derived rows for household consumption (2 kWh) and grid cost
  (EUR 0.60). The report returned unknown totals and zero complete days
  for both figures. Verified zeros need to be distinguished from actual gaps.
- The browser captured the household, analytics and planning views at
  the requested light and dark widths. The subsequent interaction check
  timed out locating the 15-minute mode button by its English accessible
  name. Visual review and the interactive check remain open.

## Runtime retest with local corrections

The report service was retested on Core 2026.12.2 with the same Recorder
database. Both consecutive UTC days now report 2 kWh and EUR 0.60, with a
stable report ID. The fix requires the raw meters to provide explicit zero
changes as well as a calculated-hour marker before it restores an omitted
derived value. A regression test removes a raw meter row to check that the
day becomes incomplete again.

A manual run of the installed scheduled-report blueprint exposed early
evaluation of the notification template. With the correction, the blueprint
delivered the day report to a persistent notification and left the same
notification intact on a repeated run with the deduplication helper.

The household, analytics and planning views were captured at 390, 768 and
1280 pixels in light and dark. Measurements showed no page or first-card
horizontal overflow. A keyboard-driven planning check showed a validation
message for empty inputs, then returned +30 to +60 minutes and displayed
EUR -0.08 for the valid scenario. The figures and blueprint corrections are
local changes applied to the VM over c2a2a9d. The original test ZIP is
unchanged. Ruff and Pyright passed for the changed Python files. Native
Windows pytest could not load its Home Assistant plugin because fcntl is
unavailable. The Linux quality gate and clean installation remain pending.

## Corrected archive and clean configuration

The corrected test archive contains the 35 original paths with just the
report service and report blueprint replaced by the locally validated files.
SHA-256: a3cdaa9e2d4bafc22ccb5d871827f53da2bc87bb4df64feee735b25c8f6387c2.
The ZIP passed integrity verification and the same SHA-256 was verified in
the guest. A clean Core 2026.12.2 config directory was created independently
from the preserved upgrade configuration. The normal HA Eco setup passed.
The clean fixture again produced 840 source hours, 70 kWh, 13 HA Eco entity
IDs and seven statistic IDs. Its two daily reports, stable report IDs,
blueprint notification and deduplication, and quarter-hour WebSocket result
all passed.

A review of the dashboard screenshots exposed a related defect in the
analytics view. On the clean install, its household energy WebSocket result
reported 56 of 672 valid hours, 0 of 28 complete days and no recent weekly
total for the fully measured fixture. Those 56 hours coincide with the two
nonzero hours per day. The forecast and dashboard analytics must use the
same verified-zero rule as the reports before release.

## Exact-commit clean installation

On HA OS 18.4 and Core 2026.12.2, the archive for commit
1e117dada8a9ecd0965c3cb334071825c6a7d2bd (SHA-256
81c4be9b619c49f5e68b7121d1f8a433be8c7d2d3fb96e390309077d0fc12e15)
was installed into a fresh configuration. All 35 installed package files
matched the archive SHA-256 manifest. The ordinary config flow completed,
the entry loaded, and the 840-hour synthetic recorder fixture totaled 70 kWh.
Daily energy and cost reports, stable report IDs, one notification with
repeat suppression, and the quarter-hour planning scenario passed.
The exact-commit upgrade test remains open.

## Exact-commit upgrade

The baseline configuration and Recorder database from v0.37.1 were restored
in isolated HA OS 18.4 / Core 2026.12.2 and upgraded with the exact
1e117dada8a9ecd0965c3cb334071825c6a7d2bd archive. The upgrade command
completed successfully, package hashes matched, and the config-entry ID,
energy source settings, all 13 prior entity IDs and seven statistic IDs
were preserved.

After the date advanced, the report probe's expectation of two complete days
was no longer valid. The 2026-12-09 fixture day still reported 2 kWh and
EUR 0.60 with full coverage. The 2026-12-10 day returned unknown with zero
complete-day coverage because the original synthetic fixture ended before
that day was complete. This observed missing-data result is retained; a
fresh complete-day fixture is needed to repeat both-day assertions.

The v0.37.1-to-1e117da upgrade report test was repeated after extending
the explicitly synthetic source with three missing hourly readings and
requesting recomputation through the normal options flow. Both complete UTC
days then returned 2 kWh and EUR 0.60, and repeat calls retained their report
IDs. The scheduled blueprint delivered one persistent notification and
suppressed the repeated report ID. The earlier unextended fixture produced
an unknown day, as expected for incomplete source history.

On the exact-commit upgraded installation, the analytics dashboard was
opened in Edge and its CSV and JSON files were downloaded through their
buttons. All 28 observed daily values and seven forecast values in CSV
matched the JSON analysis. The displayed recent and forecast weekly totals
and the JSON totals were each 14 kWh for the synthetic series. Screenshots
were also recaptured for the three dashboard views in both themes and widths.

The daily cost budget was checked on the exact-commit upgraded installation.
For the synthetic EUR 0.60 day, a EUR 30 monthly budget scaled to EUR 1.00
and produced no budget notification. A EUR 15 monthly budget scaled to
EUR 0.50 and produced one persistent notification. This checks daily budget
scaling and delivery in the test instance.

The reference catalogue and comparison were exercised on the exact-commit
upgraded installation. EPREL registration 1942205 returned Siemens
SN63EX04TE at 0.635 kWh per cycle. Case-insensitive exact matching returned
one candidate, an altered model suffix returned none, and four explicitly
supplied cycles yielded 2.54 kWh against a supplied observation of 3 kWh.
A comparison without the required cycle count was rejected. Registry-linked
device matching and ambiguous metadata remain separate checks.

The registry-backed reference command was also called for a synthetic
individual meter with no entity-registry device association. It returned
identity_available=false, no candidate and zero matches. The test removed
the synthetic device from the Energy preferences afterwards. Linked-device
identity and ambiguous catalogue matches still require practical validation.

The 18 exact-commit screenshots were reviewed as a contact sheet. No page or
first-card horizontal overflow was measured, and the three captured views
remain legible at the tested sizes in both themes. This review does not
establish contrast ratios, full-page clipping or screen-reader behavior.

An axe scan of the running Home Assistant dashboard at 390 px found
insufficient 3.25:1 contrast on HA Eco action and scenario buttons in the
default light theme and on primary buttons in dark mode. A local card change
uses the theme's primary text color on neutral backgrounds. A repeat scan in
the same instance found no color-contrast violations within the analytics or
planning cards in either theme. The full-page scan still reported Home
Assistant launch-screen contrast and page-level landmark/viewport findings.
The card change passed all 81 frontend tests and the full GitHub quality gate
at commit `376361082d22e91f41966957f44efce1e35c4fbb`. The updated exact-commit
test archive was installed below in both a fresh configuration and the
v0.37.1-upgrade path.

The exact 376361082d22e91f41966957f44efce1e35c4fbb package
(SHA-256 b00ae8cc87f002bb306c544f4db551b8e010f6d0a7524c9e2af882e8eebfc14f)
was installed in a fresh HA OS 18.4 / Core 2026.12.2 configuration. Its normal
setup succeeded. The synthetic 840-hour, 70 kWh fixture was imported, and
daily energy and cost reports, notification delivery and duplicate suppression,
and the quarter-hour planning WebSocket scenario passed. The exact-package
upgrade from v0.37.1 is recorded below.

The exact 376361082d22e91f41966957f44efce1e35c4fbb package was also
installed over a restored v0.37.1 configuration and Recorder database.
The config entry, Energy source settings, 13 entity IDs and seven statistic
IDs were preserved. After adding three synthetic hours and recomputing,
both daily energy and cost reports passed, as did notification delivery
and duplicate suppression.

The weather-estimate decision endpoint was exercised in HA using explicit
synthetic daily demand and hourly temperatures. With 28 complete training
and validation days and seven days at 6 C, the forecast was 38 kWh per day
and 266 kWh total, with zero holdout MAE. Removing the last three validation
days left four comparable days and correctly made the model and total
unavailable. The live weather-entity retrieval path remains untested.

The explicit tariff comparison was called through HA with hourly energy
[1, 3] kWh, prices [0.40, -0.10] EUR/kWh, a fixed price of 0.30 EUR/kWh,
and period fees of EUR 0.10 dynamic and EUR 0.20 fixed. It returned
EUR 0.20 dynamic cost, EUR 1.40 fixed cost and EUR 1.20 saving, matching
the hand calculation. Replacing the negative price with a missing value
was rejected. At that stage, the dynamic-price Recorder path still needed a
separate check; that check later passed on candidate `8b02228` as recorded in
the dynamic and negative tariff section above.

Further exact-commit probes on the upgraded instance produced these results:

- The registry-backed reference action returned no candidate for a synthetic
  meter without a linked HA device. A known EPREL model matched its exact
  catalogue entry, and the explicit cycle comparison agreed with the supplied
  energy total. A linked real appliance identity and ambiguous real identity
  remain unverified.
- The report budget scaled a EUR 30 monthly limit to EUR 1.00 for a EUR 0.60
  day without notifying; a EUR 15 monthly limit scaled to EUR 0.50 and sent one
  notification. The scheduled blueprint suppressed repeat delivery.
- The live weather-entity retrieval path, clock-change report behavior and
  anomaly alerts remain open. The dynamic-price Recorder check was subsequently
  completed on candidate `8b02228`; see the exact inputs and results above.
- The card-level accessibility scan found no analytics or planning color
  contrast violations at 390 px in light or dark theme. Full-page HA findings,
  all-view keyboard behavior and screen-reader behavior remain unverified.
- The economics endpoint returned finite scenario payback and IRR results and
  correctly suppressed an out-of-range IRR. This validates the supplied
  synthetic inputs, not an actual household investment estimate.

For commit `376361082d22e91f41966957f44efce1e35c4fbb` and archive SHA-256
`b00ae8cc87f002bb306c544f4db551b8e010f6d0a7524c9e2af882e8eebfc14f`, the
planning probe passed against isolated HA Core 2026.12.2. It selected slots
2–4 at EUR -0.075 with 0.5 kWh grid energy and 0.5 kWh PV surplus; windows
touching the missing tariff were excluded and the reference comparison
remained unavailable. The retained output is
[`planning-3763610.json`](evidence/planning-3763610.json).

A second exact-candidate WebSocket check used an uneven 0.2/0.8 kWh load
profile, grid-only mode, and a bounded start window. HA Core 2026.12.2 returned
two valid windows and selected slots 1–3 at EUR 0.14, matching the slot-by-slot
calculation; the full request and response are in
[`planning-profile-3763610.json`](evidence/planning-profile-3763610.json).

A third exact-candidate check used 60-minute slots, a 1/2 kWh variable load,
and a bounded window. HA returned two valid windows and selected slots 1–3 at
EUR 0.25, matching the independent calculation. Its full request and response
are in [`planning-hourly-3763610.json`](evidence/planning-hourly-3763610.json).

## v0.42 isolated acceptance

The v0.42 source commit `011ba0e7505d3f879e963a3a49d39531896c6236` was installed in the isolated HA OS 18.4 / Core 2026.12.2 VM using a QA-only archive (manifest version override to 0.42.0; package SHA-256 `599b440d7974ff0fcf7ee3f6068b1eb23c9db891d3f53d4374a5f6c96e6cc73f`). The HA Eco entry loaded after installation, and its 13 entity IDs, seven statistic IDs and synthetic Energy source matched the pre-install snapshot. The prior integration remains in the VM's separate rollback backup.

The live catalogue returned all six LARCO v6 independent washer measurements with the expected IDs, values, units, weighted-cycle basis and test conditions. Matching KUBO KBWM8321 returned two candidates and selected neither. Browser screenshots, theme rendering and 390/768/1280 px layouts were not checked because the available computer-use session could not activate Edge and had no in-app browser. This was an isolated QA install, not a published release or a production HA install. Details: [`v042-011ba0e-ha.json`](evidence/v042-011ba0e-ha.json).

# HA Eco roadmap

## v0.38.0 Advanced Analytics

**Status: released at v0.38.0; latest release v0.41.0 (PR #48).**
PR #29 contains the versioned package at commit `b0736ec`. Manifest, Python
package and card were aligned at 0.38.0.

**Release gates passed:** Linux quality gate, HACS, hassfest, exact-package
install in isolated Home Assistant, and grouped smoke checks for loaded
integration, preserved Energy settings and Recorder history, and a complete
daily cost report ([smoke evidence](acceptance/evidence/0.38.0-smoke-b0736ec.json)).
No known release-blocking defect remains.

**Already verified:** automated suite and GitHub checks; clean install and
v0.37.1 upgrade on the feature-frozen code; dynamic/negative tariff reports,
fixed-price restoration, report/budget delivery and deduplication; 15/60-minute
planning scenarios; dashboard exports and theme/width captures. Exact HA tariff
evidence: [8b02228-dynamic-tariff.json](acceptance/evidence/8b02228-dynamic-tariff.json).

**Follow-up, not a release gate:** field validation of ambiguous appliance
identity and measured cycles, live weather retrieval, anomaly behavior across a
clock change, full keyboard/screen-reader review, and Raspberry Pi performance.
These are not claimed as tested.

## Integrated release

**v0.39.0 released from main commit `19f82e0` via PR #45.** It combines
PRs #34–44. Linux quality, HACS, Hassfest and the
[versioned HA acceptance](acceptance/evidence/v0.39.0-36ffbdd-ha.json)
passed. The rows below describe historical development milestones, not
separate releases or current open PRs.

**v0.40.0 released from main commit `26356b8` via PR #47.** It adds device
sensor management and the integrated dashboard.

**v0.41.0 released from main commit `d8b45eb` via PR #48.** Existing HA Eco
investments and yearly savings prefill economic scenarios, and planning shows
read-only recommendations. The next package adds optional financing and
explicit assumed lifetime costs without changing existing project returns.

## After v0.38.0

| Milestone | Priority | Status | Acceptance and next step |
| --- | --- | --- | --- |
| v0.38.x | Next | Open | Use field reports to prioritize stability, dashboard usability, sensor management and measurable performance. |
| v0.39.0 | PR #34 draft | Automated and isolated HA/UI checks passed | Simulated cross-device planning, tariff inputs and storage constraints. Merge/release approval remains separate. |
| v0.40 | PR #35 draft | Automated and synthetic HA checks passed | Weather-model selection uses a validation week separate from its final test week; live weather retrieval remains open. |
| v0.41 | PR #36 draft | Automated gates passed | Compare 28/90/180/365-day weather histories; live Recorder/weather retrieval and browser review remain open. |
| v0.42 | PR #38 draft | Isolated HA and CI passed; browser review open | Added six attributed LARCO independent washer measurements alongside 57 EPREL declarations. Linux CI and isolated HA installation passed; see [acceptance evidence](acceptance/evidence/v042-011ba0e-ha.json). Live card display at supported widths and themes was not checked on that older package. |
| v0.43 | PR #39 draft | Automated gates and isolated synthetic multi-system HA flow passed; real readings and browser rendering open | Add multiple independently metered heat-pump and wallbox systems while retaining legacy statistic IDs. Linux CI passed on `bf304a1`: 424 Python tests, 82 card tests, 100% `config_flow.py` coverage, Ruff, formatting, Pyright, HACS and Hassfest. In isolated HA OS 18.4 / Core 2026.12.2, live flows created two heat pumps and two wallboxes with distinct areas/statistic IDs; used meters were excluded from reassignment. Temporary synthetic configuration was removed and the original grid setup verified restored. The live runtime fixture had no readings, but calculation behavior is covered by HA Recorder integration tests: 1.0 and 0.2 kWh/h wallbox inputs produce the expected independent totals over 47 hours, and removing the second preserves the legacy statistic. Browser rendering and real household behavior remain unverified. See [acceptance evidence](acceptance/evidence/v043-6b93003-ha.json). PV remains one household aggregate. |
| v0.44 | Implemented; automated gates passed | PR #40 draft; isolated Home Assistant and browser validation open | Add independently selectable analysis for each battery while retaining the existing aggregate analysis. Linux CI passed on `fffecf1`: 426 Python tests, 83 card tests, 100% `config_flow.py` coverage, Ruff, formatting, Pyright, generated-file checks, HACS and Hassfest. Synthetic Recorder analytics confirm an 84 kWh combined query and a 42 kWh individual query from two 0.25 kWh hourly meters. Windows pytest remains unavailable because Home Assistant imports `fcntl`. Isolated HA installation and live browser rendering remain open. |
| v0.45 | Implemented; automated gates and isolated HA installation passed | PR #41 draft; browser rendering open | Add separately selectable production analytics for each HA Energy solar source alongside the existing aggregate. Linux CI passed on `2ed4f83`: 429 Python tests, 84 card tests, 100% `config_flow.py` coverage, Ruff, formatting, Pyright, generated-file checks, HACS and Hassfest. On exact code commit `9a293d8`, QA archive SHA-256 `5ecf747c…7bde0f6` (manifest 0.38.2) installed in isolated HA OS 18.4 / Core 2026.12.2 and loaded. Two named synthetic PV sources appeared alongside the aggregate; original Energy preferences were restored exactly. Recorder-value behavior remains covered by the CI fixture; browser rendering is open. Savings and battery contributions remain aggregate because HA exposes no per-plant self-use/export attribution. See [HA evidence](acceptance/evidence/v045-9a293d8-ha.json). |
| v0.46 | Recorder and live HA Eco analytics performance probes complete; full-system performance open | Isolated HA performance probes passed; PR #42 draft | Exact v0.45 package on HA OS 18.4 / Core 2026.12.2. Recorder: 87,660 synthetic hourly rows; 28-day, 1-, 5- and 10-year totals verified, with p95 8, 42, 174 and 553 ms on one QEMU CPU. Live HA Eco analytics: aggregate and individual PV forecasts verified across 2/10/50/100/250/500 sources (420,000 synthetic rows); aggregate p95 ranged from 10 ms to 1.55 s, with the 500-source individual query at 29 ms. Original Energy settings and test statistics were restored. See [Recorder](acceptance/evidence/v046-performance-9a293d8-ha.json) and [analytics](acceptance/evidence/v046-analytics-performance-9a293d8-ha.json) evidence. Browser, real household data and hardware diversity remain unmeasured; Linux CI awaits the parent PR merge because the workflow only runs for PRs targeting `main`. |
| v0.47 | Long-term forecast package in development | Not release-ready | Optional 757-day additive analysis compares 28/90/180/365-day weekday means and a 52-week adjusted model; rolling validation, untouched 28-day holdout, coverage and empirical interval coverage are implemented. The card keeps normal 28-day analytics as default and exports the optional result; missing history and incomplete coverage have distinct explanations. Linux CI passed the full quality gate (442 Python and 84 card tests), HACS and Hassfest on commit 1829a2a. In isolated HA Core 2026.12.2, 757 days of synthetic hourly statistics produced 672 valid recent hours and the expected 16.8 kWh weekly forecast; the 28-day model was selected and test data and Energy settings were restored. Browser rendering and forecast quality with real household data remain unverified. Draft PR #43 includes earlier open work and is not merge-ready. |
| v0.47+ | Planned | Open | Continue device benchmarks and the remaining multi-system scope. |
| v1.0.0 | Goal | Open | Demonstrate validated core features, accessible layouts, stable migrations and measured operational performance. Any real control requires separate approval and tested limits, override and fallback. |

Earlier implementation and test records are in [ROADMAP-HISTORY.md](ROADMAP-HISTORY.md).

The [planning acceptance probe](acceptance/README.md) records the WebSocket result for a synthetic quarter-hour scenario with a missing tariff, a negative price and PV surplus.

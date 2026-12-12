# HA Eco roadmap

## v0.38.0 Advanced Analytics

**Status: released at v0.38.0; latest maintenance release v0.38.2 (PR #32).**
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

## After v0.38.0

| Milestone | Priority | Status | Acceptance and next step |
| --- | --- | --- | --- |
| v0.38.x | Next | Open | Use field reports to prioritize stability, dashboard usability, sensor management and measurable performance. |
| v0.39.0 | PR #34 draft | Automated and isolated HA/UI checks passed | Simulated cross-device planning, tariff inputs and storage constraints. Merge/release approval remains separate. |
| v0.40 | PR #35 draft | Automated and synthetic HA checks passed | Weather-model selection uses a validation week separate from its final test week; live weather retrieval remains open. |
| v0.41 | PR #36 draft | Automated gates passed | Compare 28/90/180/365-day weather histories; live Recorder/weather retrieval and browser review remain open. |
| v0.42 | PR #38 draft | Automated gates and isolated HA API acceptance passed; browser display check open | Added six attributed LARCO independent washer measurements to the existing 57 EPREL declarations, with source type and exact conditions in the UI. Linux CI passed on `011ba0e`: 416 Python tests, 82 card tests, HACS and Hassfest; pytest reported one non-failing SQLite `ResourceWarning`. Installed the exact-source QA package in HA OS 18.4 / Core 2026.12.2; preserved 13 entity IDs, 7 statistic IDs and the Energy source, and verified all six records plus the ambiguous KUBO match. Live screenshots, both themes, and 390/768/1280 px remain unchecked; not yet release-ready. |
| v0.43+ | Planned | Open | Support independent systems, preserve historical IDs through migrations, and measure real HA resource use and latency. |
| v1.0.0 | Goal | Open | Demonstrate validated core features, accessible layouts, stable migrations and measured operational performance. Any real control requires separate approval and tested limits, override and fallback. |

Earlier implementation and test records are in [ROADMAP-HISTORY.md](ROADMAP-HISTORY.md).

The [planning acceptance probe](acceptance/README.md) records the WebSocket result for a synthetic quarter-hour scenario with a missing tariff, a negative price and PV surplus.


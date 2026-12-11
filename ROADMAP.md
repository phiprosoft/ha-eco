# HA Eco roadmap

## v0.38.0 Advanced Analytics

**Status: release candidate preparation.** PR #29 contains the feature-frozen
package; the corrected code candidate is `8b0222825a955209efdb8e4551f5d48e8163eb12`.
The current package still identifies as v0.37.1.

**Release gates:** align all package versions to 0.38.0, pass the full Linux
quality gate plus HACS and hassfest on that exact head, then install the exact
versioned package in isolated Home Assistant and run the grouped release smoke
check. Ask for release approval only after these gates pass. No known
calculation defect remains open.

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
| v0.39.0 | Next feature release | Open | Compare simulated cross-device plans with a reference strategy using real tariff and forecast formats. Include storage limits, losses, comfort and cost. |
| v0.40 and later | Planned | Open | Validate longer forecasts on identical independent windows, broaden versioned device references, support independent systems and preserve historical IDs through migrations. Measure actual HA resource use and latency across device and history sizes. |
| v1.0.0 | Goal | Open | Demonstrate validated core features, accessible layouts, stable migrations and measured operational performance. Any real control requires separate approval and tested limits, override and fallback. |

Earlier implementation and test records are in [ROADMAP-HISTORY.md](ROADMAP-HISTORY.md).

The [planning acceptance probe](acceptance/README.md) records the WebSocket result for a synthetic quarter-hour scenario with a missing tariff, a negative price and PV surplus.

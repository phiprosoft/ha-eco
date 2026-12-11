# HA Eco roadmap

## v0.38.0 feature freeze

Priority is acceptance of draft [PR #29](https://github.com/phiprosoft/ha-eco/pull/29).
The frozen implementation is `376361082d22e91f41966957f44efce1e35c4fbb`.
Limit changes to defects, usability needed for acceptance, verification,
documentation and release preparation.

| Goal | Priority | Status | Implementation and evidence | Next acceptance check |
| --- | --- | --- | --- | --- |
| Correct energy and cost calculations | Release | Automated | Frozen commit; Linux quality gate | Reconcile measured energy and costs over recent and older periods, including negative tariffs and proven zero versus recorder gaps. |
| Device benchmarks and identification | Release | Automated | Frozen commit; catalogue and matching regressions | Confirm known registered model, ambiguous model, manual selection and comparable measured cycles. |
| Adaptive and weather forecasts | Release | Automated | Frozen commit; forecast and holdout regressions | Check forecasts and absent-data states for actual configured sources on the candidate. |
| 15-minute planning | Release | Partly practically validated | Commit 3763610; isolated HA verified negative-price/PV/missing-slot planning at 15-minute intervals and bounded uneven load profiles at both 15-minute and 60-minute intervals. | Validate timestamped provider inputs and compare more realistic load profiles in HA. |
| Reports, budgets and anomalies | Release | Partly practically validated | Commit 3763610; daily report, budget notification and deduplication passed in isolated HA | Validate anomalies and a clock change in HA. |
| Annual savings and forecast entities | Release | Automated | Frozen commit; sensor and batch regressions | Verify entity identity, units, projection labels and recorder query counts in HA. |
| Dashboard and exports | Release | Partly practically validated | Commit 3763610; CSV and JSON matched displayed 28-day data and forecast; 18 captures across themes and widths | Check all views, contrast, clipping, loading, keyboard and accessibility. |
| Upgrade and release | Release | In development | Commit 3763610; clean install and upgrade from v0.37.1 passed in isolated HA; HACS and hassfest green | Complete remaining practical checks, review changelog and obtain release approvals. |

[Linux quality gate](https://github.com/phiprosoft/ha-eco/actions/runs/48775843972)
and [HACS and hassfest](https://github.com/phiprosoft/ha-eco/actions/runs/48775843966)
passed for the latest PR head `6eecc80`. The frozen code commit also passed its
quality gate; its log contains one SQLite resource warning from the test run.
Practical validation and release readiness are open.

### Candidate acceptance record

The test ZIP can be reproduced from the frozen Git tree by storing the tracked
files under `custom_components/electricity_lens/` and `blueprints/` at their
original paths. The current manifest and bundled assets identify themselves as
v0.37.1. Identify this candidate by its full commit and archive SHA-256.

- Environment and inputs: Windows development host, frozen Git tree.
- Expected: each archived path and its bytes match the commit.
- Actual: all 35 files matched their Git blob IDs and the ZIP passed its CRC check.
- Result: pass for package integrity.
- Archive SHA-256: `b00ae8cc87f002bb306c544f4db551b8e010f6d0a7524c9e2af882e8eebfc14f`.

For each isolated HA case above record version and commit, HA and browser
versions, fixture or inputs, expected result, observed result, discrepancies,
and pass/fail. Use synthetic or anonymized data. Install the integration folder
at `config/custom_components/electricity_lens/` and import the included report
blueprint separately for automation checks. Preserve the baseline configuration
and recorder data when testing the upgrade path.

## After v0.38.0

| Milestone | Priority | Status | Acceptance and next step |
| --- | --- | --- | --- |
| v0.38.x | Next | Open | Use field reports to prioritize stability, dashboard usability, sensor management and measurable performance. |
| v0.39.0 | Next feature release | Open | Compare simulated cross-device plans with a reference strategy using real tariff and forecast formats. Include storage limits, losses, comfort and cost. |
| v0.40 and later | Planned | Open | Validate longer forecasts on identical independent windows, broaden versioned device references, support independent systems and preserve historical IDs through migrations. Measure actual HA resource use and latency across device and history sizes. |
| v1.0.0 | Goal | Open | Demonstrate validated core features, accessible layouts, stable migrations and measured operational performance. Any real control requires separate approval and tested limits, override and fallback. |

Earlier implementation and test records are in [ROADMAP-HISTORY.md](ROADMAP-HISTORY.md).

The [planning acceptance probe](acceptance/README.md) records the WebSocket result for a synthetic quarter-hour scenario with a missing tariff, a negative price and PV surplus.

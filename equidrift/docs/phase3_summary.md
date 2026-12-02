**Phase 3 completed — temporal replay, predictors and comparators**

The replay implements the unchanged Phase 1/2 scope and method under the explicit static trace-attribute availability assumption. No original source pipeline existed. The new implementation now reconstructs mature labels from visible endpoint events, fits predictors, computes past-data validation evidence, connects it to the Ratifier and saves predictions before outcomes are joined for evaluation.

Read `docs/phase3_replay.md` for exact methodology. Configuration is `config/replay.yaml`; execute `bash scripts/run_phase3.sh` from this project directory. This is an exploratory real-log integration run, not a calibrated, held-out benchmark or final paper result.

**Implemented work**

- `replay/clock.py`, `windows.py`, `engine.py`: weekly as-of execution, fixed/rolling references, common label maturity, temporal windows, shared challenger fits, controller-specific incumbents and separately scored predictions.
- `models/predictors.py`: zero-safe, training-fitted logistic pipelines; pooled, regularized group-effects and group-interaction options; explicit group-only feature sensitivity and constant-class fallback.
- `models/validation.py`: paired incumbent/challenger Brier differences on the same mature past cases, conservative independent-case Hoeffding intervals and Bonferroni simultaneous group intervals.
- `baselines/controllers.py`: frozen, scheduled, aggregate, subgroup, cooldown-only, standardized, documented G1 approximation and two-sided residual CUSUM comparators.
- `audit/leakage.py`: training/validation disjointness, maturity, prediction uniqueness, model timing and probability checks.

**Completed real-log execution**

Start: `2016-06-29T00:00:00+00:00`. Stop: `2017-02-01T14:11:03.499000+00:00`. Each controller completed 32 decision dates. Initial fitting is excluded from update counts. There are **157,158 primary prediction rows across 17,462 distinct applications**, with one prediction per application/controller. **15,322 applications** have mature scored outcomes and **2,140 applications** remain unscored because full follow-up is unavailable. Warm-up applications do not receive retroactive primary predictions.

| Controller | Decisions | Refits / simulated updates |
|---|---:|---:|
| B0 | 32 | 0 |
| B1 | 32 | 6 |
| B2 | 32 | 1 |
| B3 | 32 | 2 |
| B4 | 32 | 1 |
| B5 | 32 | 0 |
| B6 | 32 | 2 |
| B7 | 32 | 27 |
| E | 32 | 0 |

These counts describe integration behavior. They do not rank methods: the baseline thresholds are not yet calibrated to common false-alarm budgets. B5 can abstain because fixed-weight groups include sparse OtherRare; B7's high update count needs null calibration. E runs under review_policy=`queue`. Its observed statuses were `{'monitoring_open_episode': 21, 'insufficient_evidence': 9, 'requires_human_review': 2}`. No real human approved an update and no production model was deployed. Queueing, sample guards and conservative uncertainty must not be reported as demonstrated superiority from zero updates.

**Verification**

**79 tests passed**, including 14 new Phase 3 checks. Future endpoint events and future-arriving cases' features were perturbed without changing earlier decisions, predictions, memberships or validation outputs. Cached future outcome columns are ignored. Tests also verify common maturity, late endpoints, training-only categories, zero amounts, all-controller execution, deterministic regeneration, fixed references, alternate features, paired interval multiplicity, and explicit rejection of overlapping training/validation cases.

The saved real-log memberships pass maturity/disjointness audits, all predictions pass chronological model-availability and uniqueness checks, and the Ratifier log chain verifies. All 56 Phase 1 and 49 Phase 2 fingerprinted files remain unchanged. Fingerprints and an internal replay audit are saved with this release. The Phase 1 feature-availability uncertainty remains unresolved: timing checks establish label/pipeline causality conditional on the declared static-feature assumption.

**Remaining work / Phase 4**

Build controlled streams with known drift mechanisms and onset times; separate development and held-out seeds; tune thresholds on development streams only; compare null alarms, missed subgroup changes, detection/action delay, update burden and future prediction losses across paired repetitions. Include cancellation, pure mix, conditional, combined, rare-group, recurring and delayed-outcome scenarios. Calibrate B5/B7 and other thresholds before interpreting relative update counts. Preserve uncertainty and sample-guard abstention. Later sensitivity work must address within-stream dependence and the conservative interval choice.

Artifacts are under `outputs/phase3/replay/`: predictions, scored predictions, decisions, validation predictions, case membership and snapshot Parquet tables; full JSONL evidence; final Ratifier state and run configuration. Original data and previous phase artifacts were preserved. No detection-performance or journal-acceptance claim follows from this implementation verification.

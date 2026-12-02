**Phase 4 completed — controlled, calibrated and held-out evaluation**

The study ran **1,100 core held-out monitoring streams** (400 null, 100 per S1–S7), **20 supplementary S8 streams**, and **160 full predictive replays** (20 per S0–S7), paired across nine controllers. Every predictive stream's fingerprint matches its monitoring counterpart. Replications are independent generated streams, not overlapping windows. No real human reviews or policy interventions were performed.

The exact generators, seed domains, metric definitions, calibration amendment and scope limits are in `docs/phase4_protocol.md`. Main per-stream outputs and event/alert histories remain under `outputs/phase4/monitoring/`; predictive case-level probabilities, training/validation memberships and Ratifier records remain under `outputs/phase4/predictive/`.

**Development calibration and frozen settings**

The initial q grid failed the empirical 5% stream budget for several detectors. That attempt, its configuration and its lock are preserved under `calibration_attempt1/`. Amendment v1.1 expanded to 16 distinct candidates before held-out generation, retaining the same development streams. Final settings were locked before testing and were not changed afterward. The null development sample is only 20 streams: meeting its point-rate constraint does not certify a true 5% error bound.

| controller | q | material_effect | cusum_threshold | null_alarm_probability | budget_met |
| --- | --- | --- | --- | --- | --- |
| B0 | 0.0005 | 0.01 | 250 | 0 | True |
| B1 | 0.0005 | 0.01 | 250 | 0 | True |
| B2 | 0.025 | 0.03 | 50 | 0.05 | True |
| B3 | 0.005 | 0.01 | 550 | 0.05 | True |
| B4 | 0.005 | 0.01 | 550 | 0.05 | True |
| B5 | 0.0025 | 0.01 | 450 | 0 | True |
| B6 | 0.005 | 0.01 | 550 | 0.05 | True |
| B7 | 0.025 | 0.03 | 50 | 0 | True |
| E | 0.005 | 0.01 | 550 | 0.05 | True |

Material effects are proportions (.01=1 pp); q values are per-decision testing levels. CUSUM threshold matters only for B7. B0/B1 are maintenance references, not detectors. Baselines and E can still have different measured held-out alarm budgets.

**Held-out stationary null: 400 independent streams**

| controller | streams | any_alarm_probability | ci95_low | ci95_high | alarms_per_100_decisions | mean_proposals | heldout_point_above_5pct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B0 | 400 | 0 | 8.674e-19 | 0.009512 | 0 | 0 | False |
| B1 | 400 | 0 | 8.674e-19 | 0.009512 | 0 | 8 | False |
| B2 | 400 | 0.1075 | 0.08079 | 0.1417 | 0.3895 | 0.1675 | True |
| B3 | 400 | 0.1325 | 0.1027 | 0.1692 | 0.4419 | 0.19 | True |
| B4 | 400 | 0.1325 | 0.1027 | 0.1692 | 0.4419 | 0.135 | True |
| B5 | 400 | 0.0925 | 0.06785 | 0.1249 | 0.3372 | 0.0875 | True |
| B6 | 400 | 0.1425 | 0.1116 | 0.1802 | 0.4942 | 0.1925 | True |
| B7 | 400 | 0.1025 | 0.07646 | 0.1361 | 0.2616 | 0.1125 | True |
| E | 400 | 0.1425 | 0.1116 | 0.1802 | 0.4942 | 0.2125 | True |

Controllers with a held-out point estimate above the 5% target: **B2, B3, B4, B5, B6, B7, E**. Wilson intervals are shown; a point estimate alone is not a certification of success/failure of the population bound. No retuning was performed to make this table favorable. Scheduled proposals are distinct from false alarms. E's raw alarm and subsequent candidate/investigation decisions must be interpreted separately.

**Retained subgroup evidence**

Values below are mean affected-group episode recall over 100 independent streams per scenario. B3 is subgroup monitoring; B4 adds cooldown; B6 is the documented original G1 approximation; E is the corrected routing method. Single-episode binary recall uses Wilson intervals (avoiding a zero-width percentile interval at zero detections); multi-episode recall uses seed-cluster bootstrap intervals. The reporting rule, misses, raw-versus-retained evidence, detection-by-90 days and detected-only delay summaries are in `detection_summary.csv`. Aggregate detectors do not identify groups; their global-event coverage is reported separately.

| scenario | B3 | B4 | B6 | E |
| --- | --- | --- | --- | --- |
| S2 | 0.06 | 0.06 | 0.06 | 0.06 |
| S3 | 0.16 | 0.16 | 0.05 | 0.16 |
| S4 | 0.355 | 0.355 | 0.335 | 0.355 |
| S5 | 0.01 | 0.01 | 0.01 | 0.01 |
| S6 | 0.165 | 0.165 | 0.16 | 0.165 |

S2 is one conditional group change; S3 combines mix/conditional change; S4 has opposing group changes with zero expected aggregate movement; S5 changes a 2.9% group; S6 is gradual/recurring. Detection matching includes the 60-day label delay and retains all missed episodes. Delays conditional on detection must not be used alone to claim low latency. Paired E−B3/B4/B6 uncertainty is saved in `paired_detection_contrasts.csv`. If E and B3/B4 coincide, that is shared subgroup evidence, not superiority of the complete framework.

S1 is a genuine composition shift, not a false distribution alarm. Its refit proposals are reported without assuming every mix-driven predictor update is inappropriate. S7 changes event delay while preserving the H60 target; its alarms expose monitoring sensitivity. S8 holds the finer feature/outcome mechanism fixed while changing within-group amount mix: a within-group signal still does not establish an institutional policy change.

**Predictive sub-study and gate limitations**

Each scenario uses 20 paired held-out streams with the unchanged Phase 3 learner and temporal replay. Per-controller calibrated detector settings are injected through a tested controller adapter; individual-controller equivalence tests verify the adapter. The predictor experiment uses explicit `simulate_passed` ratification, which can acknowledge an update only if the Phase 2 candidate contract passes. It is not actual human participation.

All E streams had zero simulated executed updates: **True**. Conservative group intervals, non-degradation guards and small-group support can make E behave like a frozen predictor. This is a limitation of the current operating design, not evidence that zero updates is optimal. Candidate-validation failures and review burden are retained in the per-stream records. The experiment does not establish that the four gates independently cause performance gains.

The paired E−B0 Brier differences below use seed-level bootstrap intervals. Negative differences improve loss. Full B0–B7/E results, log loss, macro group calibration, worst-group changes and update counts are in `predictive_summary.csv` and `paired_predictive_contrasts.csv`.

| scenario | controller | streams | brier_difference_vs_B0 | ci95_low | ci95_high |
| --- | --- | --- | --- | --- | --- |
| S0 | E | 20 | 0 | 0 | 0 |
| S1 | E | 20 | 0 | 0 | 0 |
| S2 | E | 20 | 0 | 0 | 0 |
| S3 | E | 20 | 0 | 0 | 0 |
| S4 | E | 20 | 0 | 0 | 0 |
| S5 | E | 20 | 0 | 0 | 0 |
| S6 | E | 20 | 0 | 0 | 0 |
| S7 | E | 20 | 0 | 0 | 0 |

A pooled model may legitimately benefit from refitting after pure mix change because it is misspecified for heterogeneous groups. Therefore this experiment must not be used to repeat the draft's blanket claim that composition-driven updates are necessarily false adaptations. Internal reused rolling validation and temporal dependence also prevent interpreting the conservative intervals as a universal adaptive non-degradation guarantee.

**Reproducibility and limitations**

99 tests passed. New checks cover all generators, reproducible development branches, causal prefix/as-of agreement, future-event perturbation, cancellation algebra, matching with misses/maturity, paired uncertainty, disjoint seed domains and calibrated-controller equivalence. Prior Phase 1/2/3 fingerprinted artifacts remain unchanged ({'1': 56, '2': 49, '3': 29}). Held-out settings/code locks are verified. The study is a generated-data experiment with one main effect size and group-share profile, not exhaustive generalization across lending institutions or fairness contexts. Predictive replication is 20 per scenario, not 100, and the pilot-based scope refinement was declared before held-out exposure.

**Next: Phase 5**

Apply the frozen settings to the real log; compare predictor strategies and sample guards; report group-level calibration and negative recovery; run targeted horizon, window, threshold, group-definition, effect-size and reference sensitivities. Treat any changes motivated by these held-out findings as declared amendments or exploratory follow-up, never as a replacement of this benchmark. Expand development calibration or change validation conservatism only with fresh reserved test evidence. Then freeze the final empirical outputs for manuscript writing.

# Phase 5 completed: real-log results and robustness

The planned real-log, predictor, uncertainty, sensitivity and rolling-power analyses are implemented and frozen for writing. These are exploratory follow-ups to the unsuccessful Phase 4 benchmark. They do not establish institutional policy changes, demographic fairness, safe automated deployment or journal acceptance.

## Implemented and executed

- **23 real-log replays**: exact frozen Phase 3 replication; three separately past-tuned logistic model families; and targeted H/window/q/dwell/CSR/materiality, feature, reference, sample-guard and frozen-segmentation changes. Configurations and SHA256-linked run IDs are in `outputs/phase5/run_index.json`; source/data lock in `design_lock.json`.
- The primary replay scored **15,322 distinct future cases**. It retains **2,140 unscored cases** with immature labels. Sweeps report both expanded cohorts and **12,406 common eligible case IDs**, using original operational groups even under alternate segmentation. H45/H60/H75 endpoints remain distinct.
- Past-only C selection (.1/1/10) uses inner training labels mature at the inner holdout start. Final fits use the unchanged outer training cohort. All inner/final fit counts, selected C values and warnings are saved per run. Group effects are L2-regularized logistic coefficients; no hierarchical model is claimed.
- Complete per-decision Ratifier evidence, candidate intervals, episode histories and dispositions are preserved for all runs. Primary statuses: `{'monitoring_open_episode': 21, 'insufficient_evidence': 9, 'requires_human_review': 2}`. E executed **zero** updates under queued review; no human review was performed. Uncertainty alternatives are offline diagnostics, not authorization to weaken the gates.
- Case and 7/28-day arrival-block paired intervals accompany future losses; Bonferroni group-family intervals are supplied for paired Brier differences. Fixed predictions are resampled without refitting. Reliability deciles, supported calibration slopes/intercepts, raw calibration errors, recovery at 1/2/3 pp cutoffs, exclusions, negative recoveries, eligible-subset and full-family AEG, and joint gap uncertainty are saved. Sparse calibration fits abstain explicitly.
- **320 generated rolling-power streams** (80 independent scenario/seed units, paired across four effect sizes) give **8,640 detector/settings trials**. Forty seeds per scenario/effect were previously unused. Streams are paired across windows, q and controllers; independent seeds are the inferential unit. All misses and detection-by-time estimates remain in the results.

## Results that can enter the manuscript

The exploratory primary June contrast is **6102/11305 versus 9771/17838** accepted within 60 days: **0.8002 pp**, pointwise Newcombe 95% CI **[-0.3729, 1.9742] pp**. This observational split does not identify a policy intervention (`period_group_effects.csv`).

Future prediction, including stale and scheduled models:

| run_id | controller | n | brier | log_loss | macro_group_error | worst_group_brier |
| --- | --- | --- | --- | --- | --- | --- |
| model_group_effects | B0 | 15322 | 0.241415 | 0.675425 | 0.0708171 | 0.294862 |
| model_group_effects | B1 | 15322 | 0.240975 | 0.674568 | 0.0396221 | 0.248543 |
| model_group_interactions | B0 | 15322 | 0.241588 | 0.67584 | 0.0556202 | 0.254598 |
| model_group_interactions | B1 | 15322 | 0.241005 | 0.674619 | 0.0392455 | 0.248555 |
| model_pooled | B0 | 15322 | 0.241715 | 0.676053 | 0.0792656 | 0.326191 |
| model_pooled | B1 | 15322 | 0.241717 | 0.676054 | 0.0796346 | 0.33747 |

Direct paired Brier comparison against scheduled pooled logistic (negative is lower loss), with 28-day-block intervals conditional on saved predictions:

| comparison | n | estimate | ci_low | ci_high |
| --- | --- | --- | --- | --- |
| group_effects_B1_minus_pooled_B1 | 15322 | -0.000741919 | -0.00117781 | -0.000357654 |
| group_interactions_B1_minus_pooled_B1 | 15322 | -0.000711758 | -0.00119991 | -0.000314208 |

E rolling detection probability for a 5 pp increase, W45 and H60, at the Phase 4 selected E q=.005 and original q=.05:

| scenario | q | streams | detections | misses | recall | ci_low | ci_high |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S2 | 0.005 | 40 | 3 | 37 | 0.075 | 0.025836 | 0.198642 |
| S2 | 0.05 | 40 | 19 | 21 | 0.475 | 0.329355 | 0.625026 |
| S5 | 0.005 | 40 | 2 | 38 | 0.05 | 0.0138207 | 0.165039 |
| S5 | 0.05 | 40 | 6 | 34 | 0.15 | 0.0706119 | 0.290723 |

These operating probabilities are not adjusted to equal stream false-alarm rates; larger q also admits more false alarms. The original failed null calibration remains the relevant warning against interpreting a higher detection probability as a superior detector.

Literal Equation 5 still requires **5716.519 observations per arm**, or **65.707 aggregate collection-days** if the baseline already exists; this is not rolling detection latency. Finite baseline/current sample sizes, actual q/8 first-rank design thresholds, expected 30/45/60-day capacity and 60-day outcome delay are separated in `power_planning.csv`. The actual BH detector is simulated rather than equated with a universal q/G alpha.

The measured Phase 4 failure remains unchanged: all alarm detectors exceeded the intended 5% held-out null-stream budget; E demonstrated no predictive update benefit. The Phase 5 q sweeps and offline intervals are exploratory and do not repair that failure. A monitoring-system contribution must acknowledge these limits; claims of superior or reliably calibrated adaptation are unsupported.

## Verification and deliverables

**117 tests passed.** All 56/49/29/2760 Phase 1/2/3/4 fingerprinted files are unchanged. The primary replay reproduces Phase 3 probabilities exactly. Every replay passes prediction timing/uniqueness, training-validation disjointness, label maturity and log-chain checks. Nested tuning also passes maturity checks. These checks are conditional on unverified static trace-feature availability.

Run `bash scripts/run_phase5.sh` from the project directory. Matching completed runs resume; changed replay designs are rejected. Numerical tables, full evidence and seven numbered PNG/SVG exhibits are in `outputs/phase5/`; `exhibit_index.csv` links figures to shared data. `claim_evidence.csv` links bounded manuscript claims to output files and configuration. `docs/phase5_release_manifest.json` freezes source/configuration and numerical artifacts. Resampling intervals are exploratory; sparse groups, outcome latency and dependence assumptions remain limitations.

## Next: Phase 6

Write the journal-focused manuscript and supplement from the frozen results. Verify primary literature and current JTAER scope/theme; build the literature capability matrix; rewrite title/abstract, methods, results and limitations; populate the claim-evidence ledger; prepare bibliography, cover-letter and declaration drafts. Frame the contribution around transparent segment monitoring, preserved subgroup evidence and measured operating limits. Do not retain the original policy-detection, fairness or predictive-superiority claims without evidence. If reliable calibrated adaptation remains an essential objective, design and preregister a separate method revision with fresh development and held-out streams before claiming success; do not retune Phase 4 tests. Author endpoint interpretation, affiliations, contributions, funding, conflicts and data/ethics statements still require factual confirmation. Phase 7 then performs independent reproduction checks, manuscript rendering and release packaging.

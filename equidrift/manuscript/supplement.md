# Supplement to EquiDrift

All analyses retain their original scope and exposure labels. Phase 4 is held out after development selection; Phase 5 and professor follow-up are exploratory. The following incorporated specifications supply definitions and operational detail, while the linked output tables supply complete numerical values.

## S1 Exact method and candidate contract

**Phase 2 method specification — version phase2-v1.0, 4 November 2026**

The executable configuration is `config/method.yaml`. This document completes the method choices delegated by sections 9–10 of the frozen Phase 1 protocol. It leaves the original protocol/configuration fingerprints intact. These are declared design settings before held-out benchmarking, not calibrated optima or demonstrated deployment guarantees. The implementation supports fixed-horizon binary outcome and rework KPIs; a duration endpoint requires a separate specification.

Run scientific tests and reproducible examples from the project directory:

```bash
bash scripts/run_phase2.sh
```

The individual entry points are `.venv/bin/python -m pytest -q` and `PYTHONPATH=src .venv/bin/python -m equidrift.method.demo`. The method modules are Python library interfaces for Phase 3; they do not fit a challenger or deploy any model.

**Accounting, overlap and CSR**

For reference and current windows, group shares are counts divided by all cases in that window, and group KPIs are binary event proportions. Preserve the signed decomposition:

```text
total       = sum(wt * kt) - sum(w0 * k0)
mix         = sum((wt - w0) * k0)
within      = sum(w0 * (kt - k0))
interaction = sum((wt - w0) * (kt - k0))
total       = mix + within + interaction
CSR         = abs(within) / (abs(mix) + abs(within) + abs(interaction))
```

The identity tolerance is 1e-12 in proportion units. CSR is undefined when the summed magnitude is at/below that tolerance and unstable when it is above 1e-12 but at/below 1e-6. A group with zero mass in both windows is inactive and contributes nothing without inventing its mean. A group newly present or disappearing makes the full decomposition unsupported: aggregate movement is still available, but components/CSR are null. No common-support renormalization is silently substituted. Low-sample groups are flagged even when a numeric decomposition exists.

The secondary non-cancelling diagnostic is `sum(w0 * abs(kt-k0))`. It exposes opposing changes but is positively affected by sampling noise and has no standalone hypothesis test or suppression threshold here. It does not identify policy change.

**Evidence and tests**

A `Window` contains a KPI, half-open arrival-time interval, fixed label horizon, and positive/total counts per group. Counts must be nonnegative integers with positives no greater than totals. Comparison windows cannot overlap. The end of each window plus its label horizon must be at/before the declared decision date. Enabled binary KPIs must have identical window bounds, horizons and per-group case counts. These aggregate checks do not prove individual case membership or feature availability; the case-level as-of audit is Phase 3 work.

The primary KPI family is outcome only, with q=.05. Rework is an explicit optional addition. At each decision, one flat BH family contains **every enabled KPI × (aggregate plus declared groups plus any newly seen groups)**. For the seven declared groups and one KPI, this is eight hypotheses. Missing or insufficient hypotheses remain as p=1 placeholders rather than shrinking the family opportunistically. Newly seen groups enlarge the reported family and add an unsupported-schema flag; they cannot justify an unattended reference reset.

Group tests require at least 30 cases in both windows; aggregate tests require at least 100 per window. Eligible comparisons use the pooled two-proportion z-test, switching to two-sided Fisher exact if a null-expected 2×2 cell is below five. Degenerate identical all-zero/all-one outcomes yield p=1. BH-adjusted p-values are calculated by the full step-up procedure. Unadjusted Newcombe/Wilson 95% difference intervals accompany effects; they are not simultaneous intervals.

A material signal requires an eligible test, BH rejection, absolute point change of at least .03 (3 pp), and a difference interval excluding zero. This does not assert that the entire interval exceeds 3 pp. Future sensitivity settings include q=.10 and 1/5 pp materiality. BH assumptions and repeated-window error behavior need Phase 4 validation; no stream-wide FDR control is claimed, particularly because aggregate and group tests are dependent.

**Ratifier precedence and episode behavior**

1. Invalid timing/KPI evidence or an inadequate overall window yields `insufficient_evidence`. Any supported material subgroup evidence is still retained in the audit log and, where present, an unresolved episode. It cannot authorize an update through the sample guard.
2. If there is no new material signal, leave the existing episode open. Without an episode, report `insufficient_evidence` when coverage is sparse/unsupported and `no_material_signal` when supported. A non-alarm does not resolve an investigation or prove policy invariance.
3. Any material subgroup signal preserves an investigation independently of low, unstable or undefined CSR. The signal alone cannot execute an update.
4. With only aggregate material signals, `composition_logged` is permitted only if **each implicated KPI's own** CSR is defined and below .60, group support is adequate, and no overlap/schema problem is present. This is a gate classification, not causal confirmation of a mix-only change. Approval evidence cannot dismiss a rework alarm.
5. Any other material signal opens/updates a target-level investigation. During the 30-day cooldown after an explicitly acknowledged execution, the candidate is deferred and the episode remains open. An alarm, proposal, review or reference reset does not start the cooldown.
6. Outside cooldown, a candidate must supply valid past-data loss evidence. It can be rejected, insufficient, uncertain, or passed. A failed update candidate leaves the underlying investigation unresolved.
7. Default passed candidates require human ratification. Protected subgroup signals always require ratification even if automatic eligibility is explicitly enabled. Three or more implicated groups and a relative outcome-disparity ratio below .90 are additional review cues. The latter is descriptive, not evidence of a candidate's causal effect. Under the primary human-review setting, these review conditions overlap and should not be credited as independently effective gates without ablation.

One unresolved episode is maintained per adaptation target. Repeated alerts update its union of groups/KPIs and evidence IDs. This is an explicit coalescing policy, not an estimate of the number of true drift events. Distinct targets can use separate Ratifier instances. Inactivity of 90 days escalates to `expired_requires_review`, retaining evidence and blocking re-anchoring; it does not silently delete the issue. New material evidence reopens active investigation within the same unresolved episode. Only an explicit resolution reason or an execution acknowledgement closes it.

**Candidate validation contract**

The signed loss difference is **challenger Brier loss minus incumbent Brier loss**; negative values improve performance. Candidate evidence includes model identities, training end, validation interval, horizon, validation date, per-group counts/differences/intervals, and overall values. Training must precede validation; validation outcomes must be mature; evidence cannot come from the future or be more than seven days old. A horizon mismatch with the drift evidence blocks use. Group counts must partition overall validation counts and their weighted mean differences must reproduce the overall difference.

Require at least 100 validation cases overall and 30 in each supplied/required group. All groups active in the evidence and all previously implicated unresolved groups require validation coverage. A missing or small group remains insufficient. An observed group loss increase above .005 rejects the candidate; a point overall gain smaller than or equal to .001 also rejects it. To pass, the overall interval's upper bound must be at/below −.001 and every group upper bound at/below +.005. Group intervals must be explicitly declared simultaneous and have a named paired estimation method. Otherwise evidence is uncertain.

The thresholds are design assumptions for future tuning/sensitivity work. Phase 2 **checks the contract and arithmetic** of supplied validation evidence. It does not calculate paired prediction losses or certify supplied confidence intervals: Phase 3 must compute them from held-out mature past cases, with case IDs and properly chosen simultaneous coverage. Sample/overlap guards cannot be overridden through a review API call. An uncertain case can be investigated, but cannot be acknowledged as executable until supported validation arrives.

Review records identify actual versus simulated provenance. The reviewer identity is recorded as supplied, not authenticated by this library. Tests using synthetic reviewers are fixtures, not a human study. Execution calls acknowledge a downstream executor action and require matching ratification, current incumbent/rollback point, fresh evidence and no active cooldown. Simulated ratification cannot acknowledge actual execution. Automatic eligibility is available only under explicit non-default configuration for an aggregate-only eligible candidate; it still requires a separate execution call. No training or production deployment occurs in Phase 2.

**References, indicators and records**

An initial reference snapshot is retained as archival evidence. Its active baseline pointer can change only through an explicit, KPI-specific, currently stored composition decision with no unresolved target episode. Re-anchoring does not retrain a model, cannot be applied twice from one decision/KPI, and never replaces the archival pointer. Actual local comparison windows are separately recorded in every analysis. Fixed versus rolling comparison selection must be connected in Phase 3; the reference store alone does not implement a historical detector.

DDI reports the range of within-group rate changes; it can be zero when every group deteriorates. Ratios are null when denominators are unsupported and flagged when samples are small. AEG retains negative recovery, reports missing support explicitly and includes worst-group recovery. No indicator is a demographic fairness test or a compliance determination.

Each decision records the configuration, windows, counts, p-values, intervals, signed components, coverage issues, group indicators, reasons, candidate evidence and model/reference lineage. JSONL entries form a SHA256 chain. State checkpoints have fingerprints anchored in that chain and reject mismatched configuration or log heads. Identical decision calls return the same recorded result; this historical decision result is distinct from a later reviewed episode state. Checkpoints restore unresolved episodes, cooldown, references and duplicate protection. The chain detects changes against its retained head/fingerprint; it is not cryptographic authentication or protection against an actor rewriting an entire unanchored history.

**Evidence boundaries**

Constructed examples and randomized identity checks verify arithmetic and state behavior. The previously viewed real-log Jan–May/Jun–Nov contrast is an integration check, not an unseen benchmark. No comparative accuracy, false-alarm rate, false-update improvement, actual review effectiveness or deployment safety has been estimated in Phase 2. Those claims require Phase 3 replay and Phase 4 controlled evaluation.


## S2 Consolidated definitions and decision precedence



Let w0g and wtg be reference/current shares, k0g and ktg fixed-horizon event rates, d_g=ktg−k0g, and e_g=abs(mean(p−y)) on the specified future cohort.

| Measure | Expression | Interpretation and limits |
|---|---|---|
| Aggregate change | Δ=Σ wt kt−Σ w0 k0 | Observed change under a chosen endpoint/cohort; not a policy effect |
| Mix | M=Σ(wt−w0)k0 | Reference-rate share component; depends on segmentation/reference |
| Within | C=Σ w0(kt−k0) | Signed reference-share outcome component; subgroup changes can cancel |
| Interaction | I=Σ(wt−w0)(kt−k0) | Completes Δ=M+C+I; allocating it is a convention, not identification |
| CSR | abs(C)/(abs(M)+abs(C)+abs(I)) | Defined only with supported overlap and non-negligible denominator; .60 is a design setting |
| Noncancelling diagnostic | Σ w0 abs(d_g) | Exposes opposing changes, also responds to noise; no validated replacement suppression threshold |
| DDI | max d_g−min d_g | Range of group changes; zero under equal deterioration, sensitive to sparse extrema |
| DIR | min k_tg/max k_tg | Descriptive outcome-rate ratio; undefined if denominator zero; no demographic-fairness conclusion |
| Relative DIR | DIR_current/DIR_reference | .90 review cue if defined; not a legal rule or causal candidate-impact test |
| Calibration in the large | mean(p−y); also its absolute value | Signed aggregate residual differs from macro absolute group error |
| Macro group calibration error | (1/G)Σ e_g | Equal group weighting, can be dominated by a sparse group |
| Case-weighted group error | Σ(n_g/n)e_g | Differs from abs(Σ(n_g/n)mean(p−y)_g) because residuals can cancel |
| Brier and log loss | mean((p−y)^2); −mean(y log p+(1−y)log(1−p)) | Future probability scoring; declare clipping and cohort, not a fairness certificate |
| Recovery | (e_stale−e_updated)/e_stale | Main stale-error cutoff .02, sensitivity .01/.03; retain negatives and raw errors |
| AEG | R_aggregate−min R_g | Full-family value null if support incomplete; eligible-subset value names its membership |
| Group sample coverage | C_n(t)=G^−1 Σ 1[min(n0g,ntg)≥30] | Estimable group fraction, not protected-group coverage or 80% power |
| Case sample coverage | Σ wtg 1[min(n0g,ntg)≥30] | Can be near one while a rare group is consistently unsupported |

Introduce planning power, event-to-signal/action delay and sample coverage as separate dimensions. Equation 5 assumes equal-size arms and a fixed-comparison approximation; q/G is a first-rank/conservative design threshold, not universal BH alpha. Finite rolling capacity and H-day maturation limit operating power. Use the existing rolling-power plot and actual sample counts; call the relationship assumption-dependent rather than a proved universal trilemma.

## Ratifier decision table and pseudocode

This table describes the implemented order. It replaces the legacy claim that four independent gates or four surviving adaptations were evaluated.

| Evidence and state | Primary outcome | What it permits |
|---|---|---|
| Invalid input/timing or inadequate total sample | Insufficient evidence | Log evidence and preserve an implicated unresolved episode; no update |
| No material signal; sparse/unsupported group | Insufficient evidence or monitoring an existing episode | No assertion of invariance, no silent investigation closure |
| Material subgroup signal with low/undefined CSR | Preserve subgroup investigation | CSR cannot erase the subgroup evidence; validation still required |
| Aggregate-only signal, own-KPI CSR defined below .60, adequate support/overlap | Composition logged | Descriptive classification; reanchor only when allowed and no unresolved episode |
| Material investigation within cooldown | Deferred | Keep the episode open; cooldown starts only at execution |
| No candidate | Candidate/investigation required | Request evidence, never execute a bare alarm |
| Invalid candidate, missing/small validation group or uncertain interval | Insufficient evidence or review required | Human attention cannot bypass the evidence contract to execute |
| Observed group harm or insufficient overall gain | Candidate rejected | Underlying signal/investigation remains unresolved |
| Candidate passes all evidence/margin checks | Requires human review under primary configuration | It is not yet a ratification or execution |
| Valid passed candidate, human rejects | Candidate rejected with named reviewer/reason | Incumbent retained; episode stays unresolved until explicit resolution or later valid execution |
| Valid passed candidate, explicit approval and matching executor acknowledgement | Execution recorded and rollback identity retained | Primary replay does not perform real deployment; simulations are labelled separately |
| Episode inactivity reaches 90 days | Expired and requires review | Evidence retained, reanchoring blocked; not automatically closed |

```text
At each decision, reconstruct only label-mature as-of evidence.
Check evidence/configuration/timing and total-sample guards.
If no material signal, retain unresolved episodes and report support gaps.
Otherwise preserve all supported subgroup signals independently of CSR.
For aggregate-only signals, permit composition logging only under the
  implicated KPI's own defined CSR, support and overlap conditions.
Open or update the investigation, then check execution-based cooldown.
Require a disjoint, mature, current candidate-validation record.
Check required group coverage, observed losses, overall gain and nominal
  simultaneous group margins; retain failed or uncertain dispositions.
Under the primary human-review configuration, every passed candidate queues.
Record reviewer approval or rejection separately from execution.
Only a current passed, correctly approved candidate may be acknowledged
  as executed; preserve rollback identity and close its episode.
```

Autonomous eligibility exists only in explicitly changed configurations after a passed candidate and when every additional review cue is absent; it was not validated as a deployment policy. Do not claim fewer than three affected groups automatically permits autonomy. A reviewer cannot approve execution of an insufficient/uncertain candidate through the implemented review API. If a reviewer disputes such a signal, further investigation and an explicit resolution record are available. Actual reviewer performance was not measured.

For a future institutional calibration proposal, specify costs of false/missed actions, acceptable uncertainty, review capacity and minimum group support; select thresholds only on separate development periods and verify on fresh null/drift streams. Label this a proposal. Existing held-out calibration failed and cannot be repaired by describing such a proposal as completed.

## Claim checks before a manuscript is released

Check title, abstract, conclusions, cover letter, tables and captions against the same ledger. Every number needs an endpoint, cohort, configuration, run ID and output. Every capability needs an implementation/evaluation status. Every professor comment needs a manuscript location and a truthful disposition. Do not claim a fairness-aware head-to-head benchmark, sequential guarantee, causal policy intervention, new theorem, process rediscovery, second institution, effective human governance or adaptive superiority without the corresponding new evidence. The real data's unknown policy truth remains unknown.


## S3 Data mapping

```yaml
dataset:
  file: data/raw/BPI_Challenge_2017.xes.gz
  doi: https://doi.org/10.4121/uuid:5f3067df-f10b-45da-b98b-86ae4c7a310b
  download_url: https://data.4tu.nl/file/34c3f44b-3101-4ea9-8281-e38905c68b8d/f3aec4f7-d52c-4217-82f4-57d719a8298c
  expected_md5: 10b37a2f78e870d78406198403ff13d2
  expected_sha256: 183c5e5189282779c811c78c33ff936351b3dd201165d612211fc220936f8249
  expected_cases: 31509
  expected_events: 1202267
  expected_activities: 26
  timezone: UTC
primary_horizon_days: 60
sensitivity_horizons_days: [45, 75]
endpoint_activity: O_Accepted
rework_activity: A_Incomplete
group_mapping:
  Car: [Car]
  HomeImprove: [Home improvement]
  Unspecified: [Unknown, Not speficied, 'Other, see explanation']
  LoanTakeover: [Existing loan takeover]
  DebtRelated: [Remaining debt home, Extra spending limit, Tax payments]
  Leisure: [Caravan / Camper, Motorcycle, Boat]
  OtherRare: [Business goal, Debt restructuring]
unmapped_group: Unmapped
periods:
  pre_start: '2016-01-01T00:00:00Z'
  split: '2016-06-01T00:00:00Z'
  post_end_exclusive: '2016-12-01T00:00:00Z'
processed_dir: data/processed
output_dir: outputs/phase1
seed: 20261104

```

## S4 Exploratory review findings

# Additional findings prompted by the professor review

These are exploratory diagnostics added after frozen Phase 5. They do not change its detectors, predictions or thresholds.

In the 29,369 mature H60 cases, **3,422** contain multiple selected outcome-related event types within 60 days. The observed overlaps are A_Denied with O_Refused; no O_Accepted co-occurrence with either of those types occurs in this H60 cohort. Thus the three event-presence categories are not mutually exclusive, while the actual observed acceptance overlaps should not be invented. The outcome remains presence of O_Accepted within H, without an imposed terminal-state precedence (`outcome_event_overlap.csv`).

March H60 rework is **1,015/2,454 (41.3610%)**; November is **1,342/2,676 (50.1495%)**. The post hoc difference is **8.7884 percentage points**, pointwise Newcombe 95% interval **[6.0630, 11.4942]**. Inspect the full monthly series; this contrast does not establish monotonic change, an institutional policy cause or a validated rework detector (`monthly_rework_within_horizon.csv`, `March_November_rework_contrasts.csv`).

The primary replay's minimum-count test supports **six of seven declared groups** at every saved decision. This is **85.7143% group sample coverage**, distinct from the case-weighted coverage and from detection power (`monitoring_sample_coverage.csv`). OtherRare remains unsupported. Reporting only the case-weighted coverage would conceal that gap.

The constructed metric examples show CSR undefined/unstable at zero or tiny magnitude, CSR zero despite opposing group shifts with a mix change, and DDI zero under uniform decline. The alternative noncancelling ratio and symmetric interaction allocation are sensitivity illustrations, not calibrated or deployed alternatives (`metric_counterexamples.csv`). DDI/DIR bootstrap intervals remain exploratory; sparse/extremal statistics and missing group overlap limit their interpretation (`DDI_DIR_uncertainty.csv`).


## S5 Numerical outputs and exhibits

Paths below are relative to the project root. Full decisions, probabilities and memberships are under outputs/phase5/runs/. All metrics are linked to configurations/run IDs through the phase-specific manifests.

- [period_group_effects](../outputs/phase5/period_group_effects.csv)
- [group_performance](../outputs/phase5/group_performance.csv)
- [paired_prediction_intervals](../outputs/phase5/paired_prediction_intervals.csv)
- [recovery](../outputs/phase5/recovery.csv)
- [adaptation_gap](../outputs/phase5/adaptation_gap.csv)
- [adaptation_gap_intervals](../outputs/phase5/adaptation_gap_intervals.csv)
- [all_sensitivity_dispositions](../outputs/phase5/all_sensitivity_dispositions.csv)
- [gate_ablation](../outputs/phase5/gate_ablation.csv)
- [rolling_power_summary](../outputs/phase5/rolling_power_summary.csv)
- [power_actual_sample_counts](../outputs/phase5/power_actual_sample_counts.csv)
- [paired_adjustment_comparisons](../outputs/phase5/paired_adjustment_comparisons.csv)
- [calibration_slopes](../outputs/phase5/calibration_slopes.csv)
- [reliability](../outputs/phase5/reliability.csv)

Complete Phase 4 null/detection/prediction results: [null](../outputs/phase4/null_summary.csv), [detection](../outputs/phase4/detection_summary.csv), [predictive contrasts](../outputs/phase4/paired_predictive_contrasts.csv).

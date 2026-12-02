# Phase 5 analysis specification

Version phase5-v1.0; specified on 2026-11-05 before Phase 5 execution. This is an exploratory follow-up after the Phase 4 held-out results, not a new confirmatory benchmark. No Phase 4 threshold will be retuned or relabelled successful. Its unsuccessful false-alarm calibration and zero EquiDrift executions remain reportable findings.

## Real log and predictors

Reconstruct all labels from visible events using the unchanged Phase 3 engine. Replicate the frozen primary 60-day, 45-day-window, q=.05 configuration, including all nine controllers and queued human review, into a new output location. Verify its saved probabilities against Phase 3. The trace-static feature availability assumption remains unverified. There are no institutional policy-change labels.

Compare pooled logistic, logistic with group-by-log-amount interactions, and L2-regularized group effects. These are not hierarchical models. For each decision select C in {.1,1,10} on the most recent 20% of the outer training arrivals. For this inner holdout, fit on earlier cases whose labels were mature by the first inner validation arrival, extending the inner training start backwards by H days. The final model fits the original outer training window with selected C. All tuning observations precede the outer validation and future prediction cohorts. Log every inner/final sample size, selected C, warning and fit failure. Compare stale B0 and scheduled B1 within each model family; also retain B3 and E. Model families and C grid are not selected using final losses.

## Targeted robustness

Run one-factor changes from a shared 14 July 2016 start, using fixed C=1 to isolate the changed setting: H=45/60/75, W=30/45/60, q=.005/.05/.10, dwell=14/30/60, CSR=.4/.6/.8, material effect=.01/.03/.05, group-only features, fixed reference (including the unchanged E reanchor rules), and minimum detection/validation group support=5/30/60. The support=5 condition is a stress test, not a recommended relaxation. Freeze an alternate segmentation merging DebtRelated and OtherRare into DebtOther, all other groups unchanged. Performance comparisons for that sensitivity use original groups. Report expanded horizon cohorts and intersection case IDs across all sweep runs separately. Do not interpret changes in endpoint Y45/Y60/Y75 as interchangeable labels.

## Estimands and uncertainty

Recompute the exploratory Jan-May versus Jun-Nov contrast, excluding December from both periods, for each horizon. Give exact n and positives, Wilson rate intervals and Newcombe difference intervals. No causal policy or intervention attribution. Per-window decomposition and subgroup signals come directly from complete Ratifier records; quantify component uncertainty by independently resampling cases within each arrival window and by resampling 7-day arrival blocks. Missing overlap makes decomposition unsupported, never imputes a group rate. Intervals are pointwise exploratory, not sequential guarantees.

Use saved out-of-time probabilities for Brier, log loss, signed calibration-in-the-large mean(p-y), absolute group errors, macro and case-weighted group errors, absolute aggregate error, worst-group Brier and calibration error. Paired comparisons resample identical cases, or nonoverlapping 7/28-day arrival blocks, with frozen predictions; they do not refit models or account for the full adaptive selection process. Report 95% intervals; group paired Brier comparisons additionally use Bonferroni simultaneous intervals within each controller's seven-group family, not across times or methods. Do not infer non-degradation from nonsignificance.

Recovery uses absolute calibration-in-the-large error, (stale-updated)/stale, including negative values. Main cutoff=.02, sensitivity=.01/.03; groups below cutoff are explicitly excluded. AEG=aggregate recovery minus minimum eligible group recovery; full-family AEG is null if any group is excluded. Also report the eligible-subset gap, its membership, raw errors and absolute changes. Supply bootstrap intervals conditional on the point-estimate eligibility set and flag bootstrap zero denominators. These are descriptive operational-group measures, not fairness guarantees.

Reliability bins use fixed probability deciles; report supported bins (n>=30) and Wilson intervals. Fit a calibration intercept/slope only when n>=200, each outcome count>=30, and logit predictions have SD>=.05. Provide fitted uncertainty and failure reasons; no sparse-group forced fit.

Investigate validation conservatism offline on saved past validation pairs: compare original Hoeffding intervals to empirical case and 7-day-block paired bootstrap intervals with group Bonferroni family protection. Reassess the unchanged gain, non-degradation and sample gates. These exploratory intervals are not used to execute updates, do not supply a fresh adaptive safety guarantee, and cannot turn failed Phase 4 results into successes.

## Power and finite windows

Reproduce literal Equation 5 at p0=.55, p1=.58, alpha=.10/6, power=.8. Also give actual seven-group-plus-aggregate family first-rank q/8 design calculations, finite baseline/current sample sizes at lambda=87/day, shares .206/.029, and windows 30/45/60. Report normal-approximation fixed-window power, required n, capacity, maturation H and collection-time assumptions separately.

Run the actual frozen rolling detector with unchanged six-group simulation generator (plus absent OtherRare placeholder) for S2 and S5, effects .01/.03/.05/.07, windows 30/45/60 and q=.005/.05/.10. Use 40 previously unused independent stream seeds 202000..202039 per scenario/effect. Reuse streams across settings for paired contrasts. Streams across effects with the same seed are deliberately paired common random numbers. Include all misses, unconditional detection-by-time, sample-support counts and Wilson intervals; no thresholds are selected from these results. Seed interval is disjoint from all Phase 4 development and held-out trials. Simulation comparisons resample independent seed pairs, never individual alarms.

## Freeze and evidence

Every run gets a configuration and source/data fingerprint. Preserve all decision, episode, membership, prediction and warning logs. Generate shared CSV-backed exhibits and a claim/evidence index. Verify Phase 1-4 release hashes unchanged, run targeted scientific tests and timestamp audits, then freeze Phase 5 source/configuration/results for manuscript writing. Any subsequent corrective analysis must be versioned and justified.

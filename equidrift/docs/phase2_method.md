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

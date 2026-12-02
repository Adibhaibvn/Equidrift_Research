**Phase 2 completed — corrected method and Ratifier, 4 November 2026**

Phase 2 implements the scientific method specified by the seven-day plan and the frozen Phase 1 protocol. The method is versioned as `phase2-v1.0` and frozen in `docs/method_freeze.json` before any held-out benchmark. All 56 Phase 1 fingerprinted files remain unchanged.

**Implemented modules**

| Module | Behavior |
|---|---|
| `method/schema.py` | Validated counts, windows, UTC timestamps and method configuration |
| `method/decomposition.py` | Signed identity; CSR; non-cancelling diagnostic; zero/unstable/overlap flags |
| `method/tests.py` | Sample guards; binary tests; effect intervals; flat per-decision BH family |
| `method/analyzer.py` | Validated KPI evidence, provenance and combined analysis |
| `method/disparity.py` | Descriptive DDI/ratios and recovery-gap handling |
| `method/validation.py` | Temporal, sample, group coverage and paired Brier evidence contract |
| `method/episodes.py` | Persistent unresolved investigations and archival/active reference pointers |
| `method/ratifier.py` | Investigation, deferral, validation/review, acknowledgement and resolution states |
| `method/records.py` | SHA256-linked JSONL evidence and checkpoint fingerprints |
| `method/demo.py` | Deterministic counterexamples and real-log interface check |

The main correction is an independent route for supported material subgroup changes. A zero, low or undefined CSR cannot discard those signals. Sample guards still prevent execution, and a subgroup alert alone does not approve a predictor update.

**Diagnostic evidence**

| Constructed example | CSR | CSR status | Decision | Material subgroups |
|---|---|---|---|---|
| opposing_shift_changed_mix | 0 | defined | investigation_required | 2 |
| opposing_shift_unchanged_mix | undefined | undefined_zero_magnitude | investigation_required | 2 |
| pure_mix | 0 | defined | composition_logged | 0 |
| pure_within | 1 | defined | investigation_required | 2 |
| no_change | undefined | undefined_zero_magnitude | no_material_signal | 0 |
| new_and_disappearing_groups | undefined | unsupported_overlap | investigation_required | 1 |
| sparse_group | 1 | defined | insufficient_evidence | 0 |
| near_zero_magnitude | undefined | unstable_small_magnitude | no_material_signal | 0 |

In the review's changed-mix cancellation example, mix = −2 pp, within = 0 pp and interaction = +2 pp. The aggregate and signed within component cancel, yielding CSR=0; both 10 pp subgroup changes are preserved for investigation. With unchanged shares, CSR becomes undefined 0/0; the same subgroup evidence still survives. These exact examples demonstrate corrected behavior, not general detector performance.

The two-KPI check confirms that an outcome mix signal cannot suppress a rework subgroup change. New/disappearing groups are reported as unsupported overlap, and a sparse group is insufficient evidence rather than proof of no change. Low support and zero denominators are not filled with invented zeros.

The previously viewed Jan–May/June–November fixed-H60 contrast was passed through the new method as an integration check. It routes LoanTakeover to `investigation_required`. OtherRare remains explicitly sparse. This uses already-examined descriptive data and is not an unseen benchmark or a historical weekly replay.

**Method choices recorded before benchmarking**

The primary configuration enables outcome only, q=0.05, minimum 30 cases per group per window and 100 per aggregate window, 3 pp materiality, CSR threshold 0.6, 30-day dwell and 90-day inactivity escalation. The seven declared groups plus aggregate form eight hypotheses. Optional rework joins the same flat KPI×group family. BH is per decision; sequential false-alarm behavior remains to be evaluated.

Candidate evidence uses challenger-minus-incumbent Brier loss, at least 100 overall and 30 cases in each required/supplied group, an interval-supported overall improvement of 0.001 and a group non-degradation margin of 0.005. Evidence expires after 7 days. These are uncalibrated design settings for subsequent sensitivity analysis. Phase 2 validates supplied evidence contracts; Phase 3 must calculate losses/intervals and verify case-level separation from actual predictions.

Default candidates require human ratification. Actual and simulated reviews/execution acknowledgements remain distinct. No human participated in these examples. No predictor was trained or deployed. Acknowledgement APIs are integration hooks, not evidence that an external model changed.

Repeated alerts remain in one unresolved episode per adaptation target. Cooldown starts only on explicit execution acknowledgement. Deferred episodes are reconsidered. Inactivity escalates without erasing evidence. Reference re-anchoring requires a matching current KPI-specific composition decision and no unresolved episode; the archival baseline remains intact. An identical input returns its original recorded decision and does not duplicate the evidence record.

**Verification**

- 65 tests passed: 55 Phase 2 checks and 10 retained Phase 1 checks.
- One test verifies the decomposition identity across 1,000 randomized valid mixtures; these are arithmetic checks, not 1,000 drift-detection trials.
- Counterexamples, sparse/invalid data, timing, combined KPI families, validation rejection/uncertainty, ratification provenance, cooldown/reconsideration, reference protection, stale evidence, rollback matching, repeated calls, checkpoint resume and tamper detection are covered.
- A test regenerates all example artifacts in two fresh directories and requires byte-identical results.
- 8 example evidence chains containing 16 records were verified.
- The Phase 1 data/config/source/report release remains intact; no new dependency installation was needed.

Regenerate with `bash scripts/run_phase2.sh`. Numerical and complete evidence artifacts are under `outputs/phase2/`, including `method_examples.csv`, per-example JSONL/state files, `multi_kpi_evidence.json`, `real_log_integration.json`, and the test report. Definitions and limits are in `docs/phase2_method.md`; source/configuration/output fingerprints are in `docs/phase2_release_manifest.json`.

**What remains for Phase 3**

Implement the as-of clock, mature-label windows, per-case future-information checks, predictor fitting and past validation, saved out-of-time predictions, baseline controllers and their shared replay engine. Wire computed candidate evidence to the Ratifier and its executor acknowledgement. Connect fixed/rolling reference policies explicitly. Retain the unverified static trace-feature availability assumption from Phase 1 and test its sensitivity. Only then run the controlled performance benchmark in Phase 4.

Phase 2 establishes the specified arithmetic and state behavior. It does not yet estimate false-alarm rates, detection recall/delay, update benefit, actual human-review effectiveness, fairness, legal conformity or publication acceptance.

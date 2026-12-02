# Phase 6 writing specification incorporating both reviews

This addendum incorporates the professor's review dated by receipt on 5 November 2026, the independent reviewer assessment and Phases 1–5. It governs the next manuscript draft without changing frozen experimental settings or results. The review reconciliation and complete 38-item matrix identify fulfilled evidence, writing tasks and unresolved research. Phase 6 is not complete merely because this specification exists.

## Position and contribution

Working title: **EquiDrift Segment Aware Outcome Monitoring and Adaptation Governance in a Lending Event Log**. Final title and journal theme must be checked against current JTAER scope during drafting.

The paper examines observed event-outcome drift, subgroup evidence retention, candidate validation and predictor maintenance. It does not claim process-model rediscovery, protected-group fairness assessment, a causal policy detector, certified compliance or reliably superior autonomous adaptation.

The contribution statement must distinguish four classes. Signed mix/within/interaction decomposition and hypothesis-testing machinery are established methods that need primary citations. CSR/DDI/DIR/AEG are descriptive diagnostics with stated failure modes, not demonstrated fairness measures or policy probabilities. The implemented contribution is a reproducible integration of mature-label replay, subgroup-preserving decision precedence, candidate contracts, episodes and audit records. The empirical contribution includes unsuccessful calibration, low small-group power and blocked updates as well as the small measured gains from scheduled group-aware predictors.

Build the literature capability matrix before finalising the gap statement. Columns: primary publication and version; monitored estimand; case-mix adjustment; subgroup/protected-group semantics; dependence/sequential-error assumptions; adaptation action; human decision semantics; evaluated datasets/mechanisms; and implemented comparator status. Cover process/concept drift, fairness under shift, credit-risk model monitoring and adaptive governance. Never infer an absent capability from a paper's abstract alone or label a literature comparison as a reproduced benchmark.

## Section requirements

| Section | Required change | Evidence or validation |
|---|---|---|
| Abstract | One problem, concrete implemented method, few verified results, principal limitations and bounded contribution. Do not lead with a list of named indices. Check live journal length rules. | Shared Phase 4/5 results; no original recovery values |
| Introduction | Specify what the decision procedure addresses and distinguish its hypothesis from its measured success. Explain why digital lending operations motivate monitoring. | Four frozen research questions plus verified literature matrix |
| Related work | Cite decomposition provenance and strongest concept-drift/fairness/governance comparators; bound novelty. | Primary publications with verified metadata |
| Data and estimands | O_Accepted-within-H, common capture cutoff, event overlap, case versus offer, seven real groups, timing assumption, exact period boundaries. | Phase 1 manifest; new outcome-overlap audit |
| Method | Signed equations, CSR instability/overlap handling, flat BH family, independent subgroup route, sample and candidate gates, decision precedence and exact configured thresholds. | Frozen method source/configuration and table below |
| Evaluation | Separate real-log observation, known generated mechanisms, outer prediction, inner tuning and exploratory follow-up. State all inference units and resampling limitations. | Phase 3–5 protocols, locks and memberships |
| Results | Report null error first, retained subgroup signals/misses, update and review states, then predictor performance. Distinguish E from scheduled updates. Include the secondary rework series without implying an enabled rework replay. | Raw simulation tables, Phase 5 shared figures and new supplement |
| Metrics and coverage | Raw levels, counts, recovery eligibility, negative values, uncertainty and full/subset membership. Define monitoring coverage explicitly. | Metrics table below; DDI/DIR and coverage supplement |
| Operational discussion | Record conflict precedence, reviewer disagreement, expiry, cooldown and limits of autonomous eligibility. Clearly label untested institutional calibration proposals. | Ratifier code and complete episodes |
| Regulatory discussion | Short, verified provision-to-design motivation; separate intended use/classification from dataset subject matter. | Reconciliation's primary legal links; recheck at submission |
| Limitations and conclusion | One institution, recording/feature uncertainty, unknown policy truth, operational groups, dependence, failed calibration, small-group power and no E update benefit. Explain practical use and failure conditions. | Claim-to-evidence checks |
| Supplement and declarations | Full definitions, diagnostics, source mapping, sensitivity, evidence logs, reproducibility instructions and author-confirmed facts. | Phase 7 packaging; no fabricated DOI, ethics approval or author declarations |

## Consistent terminology and numerical conventions

- Use **case-mix change** for group-share changes; **within-segment outcome shift** for conditional event-rate changes under the chosen grouping; **policy change** only for an identified institutional intervention or an explicitly hypothetical future study.
- The endpoint is acceptance of an offer recorded as O_Accepted within H elapsed days. Do not silently call A_Accepted or an unobserved lending/default decision the same endpoint. Event-presence flags can overlap within a case; no invented exclusive terminal-state hierarchy.
- Use **CSR** for the implemented component ratio. Its descriptive meaning is independent of the legacy PSR label. Always present signed components. Do not describe CSR as the fraction of net aggregate movement caused by a policy.
- Use **highest observed calibration error** or **highest observed Brier loss**, with metric, cohort and counts. Avoid “worst served” or “most discriminated against.” The extremal group can change across metrics/times and be noisy.
- Use **fixed-horizon maturity eligibility**, not a claim that Y45, Y60 and Y75 are the same target under different missing-data filters. Use case-per-model denominators, not repeated prediction-row counts as independent samples.
- Use **cooldown after executed update**, not 30 days of demonstrated process stability. “Review required,” “passed,” “ratified” and “executed” are different states. The primary q=.05/materiality=.03 replay and the Phase 4 selected E q=.005/materiality=.01 benchmark must have distinct labels.
- Derive all rounded numbers and figure/table labels from shared outputs. Express rate differences in percentage points. Brier differences remain score units. Quote pointwise versus nominal family-adjusted versus block intervals accurately.

## Consolidated measures to include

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

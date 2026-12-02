**Phase 3 temporal evaluation specification — phase3-v1.0**

This supplement implements Phase 3 of the seven-day plan using the unchanged Phase 1 protocol and Phase 2 method. Configuration is `config/replay.yaml`. No configuration was selected by optimizing these real-log results. The full real-log execution is a functional, exploratory replay of previously examined data; held-out controlled benchmarking remains Phase 4.

Run `bash scripts/run_phase3.sh` from the project directory. Use `PYTHONPATH=src .venv/bin/python scripts/run_phase3.py --max-decisions 4` for a shorter smoke run; it overwrites the generated replay directory's files, so regenerate the full run before reporting the phase summary.

**Time and information availability**

`AsOfSource` accepts only case identity, arrival, group, application type and requested amount from the case table. It ignores cached future outcome flags, terminal timestamps and Phase 1 labels. At every decision d, it filters endpoint events to timestamps <=d, restricts applications to arrival+H<=d, and reconstructs whether the endpoint occurred within H. Positives and negatives enter at common maturity. The outcome and rework snapshots are available, with outcome the implemented predictor-replay target. The first/last event fields of a case are not used as historical completeness signals.

For H=60 and m=d−H, the current detector cohort is [m−45d,m), reference [m−90d,m−45d), training [m−120d,m−30d), validation [m−30d,m). Weekly decisions begin after max(120,90)+60 days of warm-up, and stop at the verified global capture end. Training/validation case IDs, arrival times and maturity dates are persisted. All intervals are half-open. Incumbent training membership is also checked against each candidate's validation cases.

The case-level trace attributes have no independent availability timestamps. Primary predictions explicitly **assume the supplied trace attributes were available at arrival**. This assumption is not resolved by temporal label checks. The `group_only_assumption` sensitivity omits amount and application type, but still assumes group availability. Do not describe either as a verified real-time deployment.

At a decision, the selected model is fixed for the next arrival interval. Each arriving application receives exactly one primary prediction per controller, with predicted_at equal to its arrival and model_available_at no later than arrival. Batch calculation over this next interval only calls a fitted stateless predictor; it does not learn from future cases. Outcomes are joined to saved probabilities only after the entire decision history is complete. Applications without full follow-up remain unscored, including early positives without common maturity. Brier loss and clipped-probability log loss are stored separately from prediction records.

**Predictors and validation**

The primary learner is L2 logistic regression with C=1, maximum 1,000 iterations and a fixed seed. Fits fail if they do not converge. Preprocessing fits within training only: log1p(amount), a zero-amount flag, standardization and one-hot application type. Negative amounts are invalid. Optional regularized group effects and group×amount interactions fit their categories inside training; they are not called hierarchical models. A single-class training sample uses a documented constant predictor. Hyperparameter search is not performed on the rolling validation or future evaluation set.

A candidate and incumbent predict the **same** mature past validation cases. Paired Brier differences are challenger minus incumbent loss. The first implementation uses Hoeffding intervals for independent bounded observations in [−1,1]: radius sqrt(2 log(2/alpha)/n), clipped to the feasible range. Overall alpha is .05; group intervals use Bonferroni .05/G, giving simultaneous group coverage under the independence assumption. This is conservative and can prevent certification in rare groups. Temporal dependence violates that assumption; case/block bootstrap sensitivity and operating-point evaluation remain later work. The intervals do not establish distribution-free coverage under arbitrary drift/dependence.

Computed losses, intervals, case membership and model IDs are passed to the unchanged Phase 2 candidate contract. A challenger is trained once per decision and shared across controllers to isolate their update policies. Validation compares it with each controller's own incumbent. Initial training does not count as an adaptation. Primary EquiDrift queues review; `simulate_passed` is a separate explicit configuration that only simulates approval of a candidate whose existing contract passed. The replay invokes the executor acknowledgement and changes the actual in-memory predictor together. No human review or external deployment occurs.

**Comparator definitions**

| ID | Implemented policy |
|---|---|
| B0 | Retain initial predictor |
| B1 | Refit on the first weekly decision at least 30 days after last fit |
| B2 | Refit on a material aggregate signal from the shared declared testing family |
| B3 | Refit on any material subgroup signal, without governance |
| B4 | B3 with the same 30-day cooldown |
| B5 | Fixed initial reference group weights; standardized rate-difference normal test, q=.05, 3 pp materiality and 30-day cooldown; abstain if a weighted group lacks 30 cases in either window |
| B6 | Explicit approximation of documented G1: material signal and defined CSR>=.60; does not reproduce the unknown original controller |
| B7 | Two-sided Bernoulli residual CUSUM, baseline equal to the initial mature outcome mean, slack .02 and threshold 10; feed each newly mature case once, reset accumulators after crossings |
| E | Unchanged Phase 2 Ratifier with computed candidate evidence |

The ungated baselines deliberately do not inherit EquiDrift's challenger validation gate. They use the same training learner, availability constraints and decision calendar; this allows the governance cost/benefit to be evaluated. B5 and B7 target different signals and have different error behavior; their thresholds are declared defaults, not matched false-alarm budgets. Calibration on separate development streams is Phase 4 work. In particular, rare-group coverage can force B5 to abstain. B7 can issue several within-week crossings but proposes at most one weekly update; this implementation records the resulting weekly decision, not every crossing as a separate alarm episode.

Rolling reference mode uses the causally lagged reference at each decision. Fixed mode keeps the initial comparison reference for baselines. EquiDrift has a separate fixed reference and can explicitly re-anchor it only through an allowed Phase 2 decision; it cannot change another controller's reference. After fixed-reference re-anchoring, overlapping comparison windows are invalid until time advances enough to make them disjoint. The archival reference and unresolved investigations remain protected. The Phase 2 reference pointer is audit lineage; the engine owns the actual comparison Window.

**Artifacts and limits**

`outputs/phase3/replay/` contains unlabelled primary predictions, separately scored predictions, decisions, validation predictions, training/validation memberships, window snapshots, complete EquiDrift evidence records, a final checkpoint and run settings. Model IDs are derived from the training-case IDs, decision time and learner settings; numerical models regenerate from those inputs and the pinned environment. There is no serialized production model or deployment claim.

Future-feature/event perturbation tests require identical earlier predictions, memberships and decisions. Other tests cover maturity boundaries, ignored cached labels, late endpoints, training-only categories, zero amounts, all controller interfaces, fixed references, sensitivity models, deterministic regeneration, training overlap rejection and uncertainty multiplicity. This is an internal implementation audit; it is not independent coauthor replication or a population-level performance guarantee.

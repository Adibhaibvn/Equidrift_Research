# EquiDrift Segment Aware Outcome Monitoring and Adaptation Governance in a Lending Event Log

Author names, affiliations and corresponding-author details require author completion.

## Abstract

Digital lending monitoring must distinguish changing applicant composition from changes in observed segment outcomes while avoiding unsupported model updates. We implement EquiDrift, an auditable monitoring and predictor-maintenance procedure combining signed outcome decomposition, subgroup-preserving investigations, mature-label replay and candidate validation. The study uses the BPI Challenge 2017 log and controlled streams with known distribution changes. The real-log 60-day acceptance contrast between January–May and June–November is 0.8002 percentage points, with a 95% interval spanning zero. Across 400 held-out null streams, EquiDrift raises at least one alarm in 14.25%, exceeding the intended 5% budget. Its predictive simulations execute no updates, so adaptive superiority is not demonstrated. Separately, scheduled regularized group-effects logistic models achieve a small future Brier reduction relative to scheduled pooled logistic models. Robustness analyses expose rare-group sample limitations, outcome delay and sensitivity to monitoring settings. The contribution is a reproducible decision protocol and an evaluation of its operating limits, rather than causal policy identification, demographic fairness certification or validated autonomous adaptation.

Keywords: digital lending; distribution shift; event logs; subgroup monitoring; model maintenance; calibration; human oversight

## 1 Introduction

Digital lending systems coordinate applications, offers and follow-up activities. Their monitoring creates a decision problem: a change in aggregate recorded outcomes can arise from changing applicant composition, changing outcomes within observable segments, or both. An alarm does not identify its institutional cause, and a refit that improves aggregate prediction can conceal heterogeneous group performance. Monitoring therefore requires an explicit separation between evidence of change, investigation, candidate validation and an acknowledged update.

EquiDrift investigates that separation using a lending event log. We ask four questions. RQ1 concerns what signed decomposition distinguishes under an explicit segmentation. RQ2 asks whether supported subgroup signals survive cancellation and governance rules. RQ3 concerns false alarms, missed changes and review workload under controlled mechanisms. RQ4 asks which predictor-update strategies improve future probability scores and group calibration. These questions concern operational groups, not protected demographic categories.

The contribution has three parts: an executable evidence and decision protocol; a timestamp-audited reconstruction of delayed outcomes and predictor maintenance; and a controlled evaluation retaining unsuccessful outcomes. Established decomposition, multiple-testing and prediction tools are credited rather than presented as new statistical discoveries. In particular, the results do not demonstrate a successful calibrated autonomous adaptation system. Reporting this boundary is central to assessing the proposed governance procedure.

## 2 Related work and contribution boundaries

Concept-drift research distinguishes detection from adaptation [Gama2014]. Adaptive windowing supplies a principled alternative to a fixed window [Bifet2007], while process-mining drift work examines changes in executions and process behaviour [Bose2014]. Our primary evaluated object is an event-derived binary outcome and its predictor, rather than a rediscovered control-flow model. The signed identity follows established rate-decomposition reasoning [Kitagawa1955]; no causal interpretation follows from that identity.

Group-specific drift is already an explicit research topic. Salazar and colleagues study it in federated learning [Salazar2025]. Peeperkorn and De Vos examine sensitive-group independence in predictive process monitoring [Peeperkorn2025], and John studies adaptive explanations in credit scoring [John2025]. The latter two records are preprints in the inspected sources. Their protected-group and explanation objectives cannot be equated with loan-purpose calibration. We do not claim to outperform those approaches: they were not reproduced as experimental baselines.

Credit-scoring comparisons motivate careful model evaluation [Lessmann2015], but offer acceptance is not repayment risk. Proper probability scoring [Brier1950; Gneiting2007] and calibration analysis [VanCalster2019] provide complementary evaluation criteria. Autonomic computing provides an architectural antecedent [Kephart2003]; a Ratifier is treated here as an implemented decision protocol rather than a new theory of autonomy. The literature matrix records precisely the capability statements inspected. It is a targeted review, not a systematic review or evidence that all other systems lack the combined workflow.

## 3 Data and estimands

The BPI Challenge 2017 log [BPI2017] contains 31,509 applications and 1,202,267 events. The pinned raw SHA256 is 183c5e5189282779c811c78c33ff936351b3dd201165d612211fc220936f8249. The capture ends at 2017-02-01 14:11:03.499 UTC. Case arrival is its first event. For arrival a, Y_H equals one when O_Accepted occurs by a+H; otherwise it is zero only once the full horizon is observable. Positive labels also wait until a+H for monitoring. The primary H is 60 elapsed days; 45/75-day analyses change the endpoint as well as maturity eligibility.

O_Accepted is an offer-acceptance event, not a measured underwriting policy or default outcome. A_Accepted is a different application event. Selected outcome-event presence is not generally exclusive: 3,422 of 29,369 H60-eligible cases contain both A_Denied and O_Refused within the horizon. No acceptance overlap with either is observed in that cohort. We do not impose an invented terminal-event precedence.

Seven operational groups retain all mapped loan purposes: Car, HomeImprove, Unspecified, LoanTakeover, DebtRelated, Leisure and OtherRare. The supplement gives the raw mapping and a frozen alternative pooling DebtRelated with OtherRare. There are no protected attributes, affordability or repayment labels, or policy-version ground truth. Purpose could correlate with protected traits, but those correlations are unmeasured. Available amount/application-type adjustment does not remove unobserved risk composition.

The exploratory January–May versus June–November comparison excludes December. Earlier post-period counts that included December are not carried forward. RequestedAmount includes zeros, handled by log(1+amount) and a zero indicator. Trace attributes lack independently verified arrival-time availability; feature-based conclusions are conditional on the explicit static-trace assumption.

## 4 Monitoring and decision method

Let w_0g and w_tg denote group shares and k_0g and k_tg event rates in disjoint reference/current arrival windows. Define

Δ = Σ_g w_tg k_tg − Σ_g w_0g k_0g,

M = Σ_g (w_tg−w_0g)k_0g,

C = Σ_g w_0g(k_tg−k_0g),

I = Σ_g (w_tg−w_0g)(k_tg−k_0g).

Then Δ=M+C+I. CSR=|C|/(|M|+|C|+|I|) is a descriptive component ratio, not the fraction of net movement caused by policy. Opposing group effects can cancel before the absolute value. We therefore report signed components and Σ_g w_0g|k_tg−k_0g|. CSR is undefined at zero magnitude and unstable below 10^−6; newly appearing/disappearing groups make the full decomposition unsupported. Symmetric interaction allocation in the supplement illustrates reference dependence rather than identifying a preferred causal allocation.

At each primary decision, the flat BH family [BH1995] contains the aggregate plus seven declared groups for the enabled acceptance KPI. Sparse hypotheses remain p=1 placeholders. Group and aggregate tests require 30 and 100 observations in each window respectively. A two-proportion test switches to two-sided Fisher when expected cells are small. Materiality requires BH rejection, an absolute point effect of at least three percentage points and a pointwise difference interval excluding zero. This is not a claim that the entire interval exceeds the materiality threshold.

The Ratifier preserves supported material subgroup evidence regardless of low or undefined CSR. Aggregate-only composition logging requires defined own-KPI CSR below .60, adequate support and overlap, and cannot silently close an unresolved investigation. Invalid evidence blocks updates; missing candidates require investigation. A 30-day cooldown begins only after executed updates. Candidate evidence must be current, past, mature and disjoint from training, with at least 100 total and 30 observations per required group. Challenger-minus-incumbent Brier loss must have an overall interval upper bound no greater than −.001 and each group upper bound no greater than +.005. Original validation uses conservative paired Hoeffding intervals with Bonferroni group adjustment; exploratory bootstrap alternatives do not feed execution.

Passed candidates queue for human review in the primary configuration. Approval, execution acknowledgement and model change are separate events. Reviewer rejection retains the incumbent and unresolved investigation; insufficient candidates cannot be approved through the execution API. Ninety days of inactivity escalates an episode rather than deleting it. Subgroup protection, a relative outcome-rate ratio below .90, and at least three implicated groups are review cues; .90 and three groups are not legal or empirically optimal autonomy thresholds. Their effects are not independently established under default all-human review. The supplement contains complete precedence and pseudocode.

## 5 Evaluation design

Weekly replay uses mature-label windows. With W=45 and H=60, the current window ends at decision time minus H; the reference is the preceding W days. Training spans the earlier portion of a 120-day lookback, with the latest 30 mature arrival-days reserved for candidate validation. Saved probabilities are assigned to future arrivals before eventual outcomes are attached. The frozen primary replay begins on 29 June 2016 and scores 15,322 future applications; 2,140 additional predicted cases lack full follow-up.

Comparators are B0 frozen prediction, B1 scheduled refits, B2 aggregate monitoring, B3 subgroup monitoring, B4 subgroup plus cooldown, B5 fixed-weight standardization, B6 a documented original-G1 approximation, B7 a residual CUSUM and E the revised Ratifier. B6 is an approximation, not a recovered original implementation. Baseline proposal/update semantics and full parameters are preserved in configurations. ADWIN and fairness-aware algorithms are literature context, not executed baselines.

Controlled streams distinguish stationary null, pure mix, conditional, combined, opposing, rare-group, gradual/recurring and delayed-outcome changes, plus a supplementary within-group covariate-mix mechanism. They alter generated distributions, not an actual institution's policy. Phase 4 uses 400 null and 100 streams per S1–S7, 20 supplementary S8 streams and 160 full predictive replays. Separate development streams select settings before held-out testing. E's selected q=.005 and materiality=.01 differ from the primary real-log settings q=.05 and materiality=.03. The unsuccessful development search and subsequent pre-test amendment remain archived.

Phase 5 adds 23 targeted real-log replays and 320 power streams paired across effects, windows and thresholds. Forty independent seeds per scenario/effect yield 8,640 detector/settings trials; those trials are not independent replications. Sensitivities are exploratory after Phase 4, and use 12,406 common eligible cases alongside expanded horizon cohorts. No threshold is selected from their final results.

Pooled, regularized group-effects and group-by-amount interaction logistic models are compared separately. For each outer fit, C in {.1,1,10} is selected using an inner chronological holdout and earlier label-mature cases. Final fitting uses the original outer training cohort. These are L2-regularized models, not hierarchical inference. Case and 7/28-day arrival-block bootstrap comparisons condition on saved predictions and do not refit adaptive histories. Group-adjusted empirical intervals are nominal exploratory intervals, not finite-sample safety certificates. BH per decision does not certify stream-wide error under overlapping monitoring [Howard2021].

## 6 Results

### 6.1 Held-out null behaviour and subgroup retention

The intended 5% stream false-alarm budget did not generalise. All evaluated alarm detectors exceed it in held-out point estimates. E raises at least one alarm in 14.25% of null streams (95% Wilson interval 11.16–18.02%). B0/B1 do not test alarms; their zeros are not competitive detection performance.

| controller | streams | any_alarm_probability | ci95_low | ci95_high |
| --- | --- | --- | --- | --- |
| B0 | 400 | 0 | 8.67362e-19 | 0.00951229 |
| B1 | 400 | 0 | 8.67362e-19 | 0.00951229 |
| B2 | 400 | 0.1075 | 0.0807937 | 0.141673 |
| B3 | 400 | 0.1325 | 0.102745 | 0.169246 |
| B4 | 400 | 0.1325 | 0.102745 | 0.169246 |
| B5 | 400 | 0.0925 | 0.0678539 | 0.124899 |
| B6 | 400 | 0.1425 | 0.111638 | 0.180163 |
| B7 | 400 | 0.1025 | 0.0764589 | 0.136103 |
| E | 400 | 0.1425 | 0.111638 | 0.180163 |

In the combined-change S3 scenario, E retains affected-group evidence more often than B6: recall .16 versus .05, with a paired difference .11 and bootstrap interval [.05,.18]. E does not improve retained recall over B3/B4 in the reported scenarios. Rare-group detection is weak; retained recall in S5 is .01 in the Phase 4 selected settings. Signal preservation is therefore a useful inspectable property but is not sufficient for successful detection or adaptation.

### 6.2 Real-log description and secondary rework

Acceptance within 60 days is 6,102/11,305 before June and 9,771/17,838 in June–November. The difference is 0.8002 percentage points (pointwise Newcombe 95% interval −0.3729 to 1.9742). This does not establish invariance, a causal policy intervention or a verified mix-only null. Real-log signals cannot be labelled true/false policy detections without external truth.

The primary Ratifier has 32 decision dates: nine insufficient-evidence, two review-required and 21 monitoring an open episode. There is one unresolved episode and no actual human review or E execution. Minimum-count support covers six of seven declared groups at every date. OtherRare is unsupported; high case-weighted coverage must not obscure this missing group.

The professor-requested secondary rework analysis finds A_Incomplete within H60 in 1,015/2,454 March arrivals and 1,342/2,676 November arrivals, a post hoc difference of 8.7884 percentage points (pointwise 95% interval 6.0630–11.4942). The full monthly/group series and alternate horizons are supplied. This endpoint contrast neither proves monotonicity nor identifies a policy cause. Rework was not an enabled primary replay alarm, and acceptance provenance cannot dismiss its change.

### 6.3 Future prediction and calibration

| run_id | controller | n | brier | log_loss | macro_group_error | worst_group_brier |
| --- | --- | --- | --- | --- | --- | --- |
| model_group_effects | B0 | 15322 | 0.241415 | 0.675425 | 0.0708171 | 0.294862 |
| model_group_effects | B1 | 15322 | 0.240975 | 0.674568 | 0.0396221 | 0.248543 |
| model_group_interactions | B0 | 15322 | 0.241588 | 0.67584 | 0.0556202 | 0.254598 |
| model_group_interactions | B1 | 15322 | 0.241005 | 0.674619 | 0.0392455 | 0.248555 |
| model_pooled | B0 | 15322 | 0.241715 | 0.676053 | 0.0792656 | 0.326191 |
| model_pooled | B1 | 15322 | 0.241717 | 0.676054 | 0.0796346 | 0.33747 |

Scheduled group-effects and interaction models have slightly lower aggregate Brier loss than scheduled pooled logistic. Direct paired comparisons, in score units with 28-day-block intervals, are:

| comparison | n | estimate | ci_low | ci_high |
| --- | --- | --- | --- | --- |
| group_effects_B1_minus_pooled_B1 | 15322 | -0.000741919 | -0.00117781 | -0.000357654 |
| group_interactions_B1_minus_pooled_B1 | 15322 | -0.000711758 | -0.00119991 | -0.000314208 |

These are gains from the scheduled predictor comparisons, not E-controlled updates. E executes zero updates in all 160 Phase 4 predictive streams even when simulated approval is permitted only after passed validation. Therefore predictive superiority of E is unestablished. In the real replay, rare-group validation support blocks the review-required candidates; narrower offline empirical intervals cannot remove that sample deficit.

Macro absolute group residual and absolute aggregate residual estimate different quantities. The former gives each group equal weight and is sensitive to OtherRare's small sample; the latter can conceal offsetting group errors. Recovery is (stale error−updated error)/stale error only for supported denominators, with .02 as the main cutoff and .01/.03 sensitivities. Negative recovery is retained. AEG is aggregate recovery minus minimum group recovery; the full-family value is absent when any group is ineligible. The eligible-subset value explicitly names membership. Complete raw errors, recoveries and nominal uncertainty, reliability bins and supported calibration slopes are in the supplement outputs.

### 6.4 Robustness and finite-window power

H45/60/75, W30/45/60, q=.005/.05/.10, cooldown 14/30/60, CSR .4/.6/.8, materiality 1/3/5 percentage points, fixed references, alternate grouping and sample guards are evaluated in targeted sweeps. Group-only and group-effects models with fixed C=1 isolate amount/application-type adjustment. These comparisons do not solve omitted-variable identification or calibrate a deployment threshold.

The printed power formula at p0=.55, p1=.58, alpha=.10/6 and 80% power requires 5,716.519 observations per arm. With an existing baseline and 87 arrivals/day this corresponds to 65.707 aggregate collection-days before considering subgroup shares or outcome delay. A finite 45-day window does not accumulate years of subgroup data. Baseline/current counts, first-rank multiplicity approximations, H-day maturity and actual rolling power are reported separately. At a 5-point Unspecified shift, W45 and q=.005, E detects 3/40 streams within the declared follow-up; the rare Leisure shift yields 2/40. Higher-q detection probabilities are not comparisons at equal stream false-alarm rates. We describe an assumption-dependent power–latency–coverage relationship, not a universal trilemma theorem.

## 7 Discussion

The implemented workflow can make evidence and non-action inspectable: it records mature cases, signed components, subgroup signals, required validation, reviewer provenance and rollback identities. The accounting examples demonstrate why a low aggregate within component cannot justify erasing subgroup evidence. However, a decision protocol that is auditable is not thereby effective. Failed null calibration and absent E updates prevent a claim that governance improved adaptation quality. Few updates can arise from insufficient support or excessive conservatism rather than successful avoidance of harm.

For a prospective lender deployment, threshold choice would require explicit costs of false/missed actions, review capacity and minimum supported groups, selected on separate development periods and tested on fresh data. This is a proposal, not work completed in this study. A comparison against reproduced fairness-aware detectors and a sequentially valid monitoring revision would be required for stronger comparative claims. No human study establishes that reviewing these records improves decisions.

Operational purpose groups make heterogeneity visible but do not measure demographic fairness. Uniform deterioration can have DDI zero, and an extremal index can be dominated by noise. Neither an acceptance-rate ratio nor calibration recovery distinguishes legitimate risk differences from discrimination without additional information and an appropriate estimand. Protected/intersectional extensions require suitable attributes and a separate evaluation.

Risk management, documentation, logging, oversight and post-market monitoring provide distinct governance motivations under the AI Act [EU2024]. Article 1(40) of the amending regulation changes specified Chapter III application dates; those dates do not apply to every obligation [EU2026]. Intended use and classification determine relevance. The present research log is not evidence of a deployed legally classified creditworthiness system. Our records and review mechanism are not a conformity assessment or compliance guarantee, and the number of affected segments is not a legal substantial-modification test.

## 8 Limitations and conclusion

The evidence concerns one historic lender log, a fixed offer-acceptance endpoint and operational groups. It does not establish contemporary cross-bank transportability, repayment performance or causal underwriting changes. Feature availability is assumed, borrower-level clustering is unresolved, and exploratory bootstrap intervals condition on fixed predictions. Outcome delay and rare-group support constrain both detection and candidate validation. Controlled probability changes are not institutional policy interventions or control-flow rediscovery.

EquiDrift supplies a reproducible way to preserve subgroup evidence and distinguish investigation from execution. The present operating configuration fails the intended held-out null budget and demonstrates no E predictive update benefit. Separately, scheduled regularized group-aware predictors achieve small future-loss improvements. The practical implication is that transparent governance must be assessed jointly with error control, support coverage and measurable future outcomes; records and fewer updates alone cannot establish successful adaptation.

## Data availability and reproducibility

The public source is identified by [BPI2017]; raw data are not redistributed here. The project supplies retrieval information, checksums, configurations, temporal memberships, saved predictions and execution scripts. Original authors' analysis code was unavailable; this is an independent implementation. Public code-release location and licensing require author confirmation and Phase 7 packaging. There is no claimed repository DOI or completed independent replication.

## Author declarations

Authors must complete affiliations, contributions, funding, conflicts, ethics applicability and AI-assistance disclosures. No ethics approval, funding status, absence of conflicts or coauthor consent is assumed. The declaration worksheet is separate from this manuscript.


## Figures

![Fig1_cohort_timeline](figures/Fig1_cohort_timeline.png)

Half-open arrival windows; labels are usable only after H=60 days. Training and detection cohorts may overlap; future predictions do not.

![Fig2_decomposition](figures/Fig2_decomposition.png)

Intervals are descriptive, conditional on supported group overlap; missing intervals remain missing. Components do not identify institutional policy.

![Fig3_group_effects](figures/Fig3_group_effects.png)

Exact denominators and positives appear in the shared table; no intervention or causal policy interpretation.

![Fig4_ratifier_states](figures/Fig4_ratifier_states.png)

Schematic of the implemented rules, not evidence of completed human reviews. Rejection, uncertainty and open-episode states are preserved in complete logs.

![Fig5_heldout_simulation](figures/Fig5_heldout_simulation.png)

400 independent null streams; 100 per drift scenario. All displayed detector false-alarm probabilities exceed 5%. Retained recall includes misses; intervals are in Phase 4 tables.

![Fig6_future_group_performance](figures/Fig6_future_group_performance.png)

All model families use identical future cases; B1 schedule is fixed. Paired uncertainty and stale comparisons are saved separately. OtherRare estimates are sparse.

![FigS1_rolling_power](figures/FigS1_rolling_power.png)

40 paired independent streams per cell; H=60-day maturation. Full q sweep, Wilson intervals and paired E−B6 contrasts are in CSV outputs.

## References

[Kitagawa1955] Evelyn M. Kitagawa (1955). Components of a Difference Between Two Rates. Published. https://doi.org/10.1080/01621459.1955.10501299

[Gama2014] Joao Gama; Indre Zliobaite; Albert Bifet; Mykola Pechenizkiy; Abdelhamid Bouchachia (2014). A Survey on Concept Drift Adaptation. Published. https://doi.org/10.1145/2523813

[Bifet2007] Albert Bifet; Ricard Gavalda (2007). Learning from Time-Changing Data with Adaptive Windowing. Published. https://doi.org/10.1137/1.9781611972771.42

[Bose2014] R. P. Jagadeesh Chandra Bose; Wil M. P. van der Aalst; Indre Zliobaite; Mykola Pechenizkiy (2014). Dealing with Concept Drifts in Process Mining. Published. https://doi.org/10.1109/TNNLS.2013.2278313

[Salazar2025] Teresa Salazar; Joao Gama; Helder Araujo; Pedro Henriques Abreu (2025). Unveiling Group-Specific Distributed Concept Drift: A Fairness Imperative in Federated Learning. IEEE TNNLS early access reported by author record. https://doi.org/10.1109/TNNLS.2025.3601834

[Peeperkorn2025] Jari Peeperkorn; Simon De Vos (2025). Achieving Group Fairness through Independence in Predictive Process Monitoring. Preprint v3. https://arxiv.org/abs/2412.04914

[John2025] Shivogo John (2025). Fair and Explainable Credit-Scoring under Concept Drift: Adaptive Explanation Frameworks for Evolving Populations. Preprint. https://arxiv.org/abs/2511.03807

[Kephart2003] Jeffrey O. Kephart; David M. Chess (2003). The Vision of Autonomic Computing. Published. https://doi.org/10.1109/MC.2003.1160055

[BH1995] Yoav Benjamini; Yosef Hochberg (1995). Controlling the False Discovery Rate: A Practical and Powerful Approach to Multiple Testing. Published. https://doi.org/10.1111/j.2517-6161.1995.tb02031.x

[Howard2021] Steven R. Howard; Aaditya Ramdas; Jon McAuliffe; Jasjeet Sekhon (2021). Time-uniform, nonparametric, nonasymptotic confidence sequences. Published in Annals of Statistics; author version linked. https://arxiv.org/abs/1810.08240

[Brier1950] Glenn W. Brier (1950). Verification of Forecasts Expressed in Terms of Probability. Published. https://journals.ametsoc.org/view/journals/mwre/78/1/1520-0493_1950_078_0001_vofeit_2_0_co_2.xml

[Gneiting2007] Tilmann Gneiting; Adrian E. Raftery (2007). Strictly Proper Scoring Rules, Prediction, and Estimation. Published. https://doi.org/10.1198/016214506000001437

[VanCalster2019] Ben Van Calster; David J. McLernon; Maarten van Smeden; Laure Wynants; Ewout W. Steyerberg (2019). Calibration: the Achilles heel of predictive analytics. Published. https://doi.org/10.1186/s12916-019-1466-7

[Lessmann2015] Stefan Lessmann; Bart Baesens; Hsin-Vonn Seow; Lyn C. Thomas (2015). Benchmarking state-of-the-art classification algorithms for credit scoring: An update of research. Published. https://doi.org/10.1016/j.ejor.2015.05.030

[BPI2017] 4TU ResearchData (2017). BPI Challenge 2017. Dataset. https://doi.org/10.4121/uuid:5f3067df-f10b-45da-b98b-86ae4c7a310b

[EU2024] European Parliament; Council (2024). Regulation (EU) 2024/1689. Law as amended. https://eur-lex.europa.eu/eli/reg/2024/1689

[EU2026] European Parliament; Council (2026). Regulation (EU) 2026/1744. Amending law. https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=OJ%3AL_202601744

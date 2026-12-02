"""Assemble an editable evidence-linked manuscript from frozen results."""
from pathlib import Path
import json, shutil, hashlib
import pandas as pd

ROOT=Path('manuscript');ROOT.mkdir(exist_ok=True)
def table(f):
 def fmt(x):return f'{x:.6g}' if isinstance(x,float) else str(x).replace('|','/')
 return '\n'.join(['| '+' | '.join(f.columns)+' |','| '+' | '.join(['---']*len(f.columns))+' |',*['| '+' | '.join(fmt(v) for v in r)+' |' for r in f.itertuples(index=False,name=None)]])
refs=[
('Kitagawa1955','Evelyn M. Kitagawa',1955,'Components of a Difference Between Two Rates','https://doi.org/10.1080/01621459.1955.10501299','Published','Decomposition provenance; not a new identity','Publisher indexed text'),
('Gama2014','Joao Gama and Indre Zliobaite and Albert Bifet and Mykola Pechenizkiy and Abdelhamid Bouchachia',2014,'A Survey on Concept Drift Adaptation','https://doi.org/10.1145/2523813','Published','Distinguish detection understanding and adaptation','Author-hosted survey and metadata'),
('Bifet2007','Albert Bifet and Ricard Gavalda',2007,'Learning from Time-Changing Data with Adaptive Windowing','https://doi.org/10.1137/1.9781611972771.42','Published','Adaptive-window monitoring; not an implemented comparator here','Publisher abstract and author paper'),
('Bose2014','R. P. Jagadeesh Chandra Bose and Wil M. P. van der Aalst and Indre Zliobaite and Mykola Pechenizkiy',2014,'Dealing with Concept Drifts in Process Mining','https://doi.org/10.1109/TNNLS.2013.2278313','Published','Process drift target differs from event-outcome monitoring','Author manuscript'),
('Salazar2025','Teresa Salazar and Joao Gama and Helder Araujo and Pedro Henriques Abreu',2025,'Unveiling Group-Specific Distributed Concept Drift: A Fairness Imperative in Federated Learning','https://doi.org/10.1109/TNNLS.2025.3601834','IEEE TNNLS early access reported by author record','Group-specific detection and adaptation already exist','Author abstract/version record https://arxiv.org/abs/2402.07586'),
('Peeperkorn2025','Jari Peeperkorn and Simon De Vos',2025,'Achieving Group Fairness through Independence in Predictive Process Monitoring','https://arxiv.org/abs/2412.04914','Preprint v3','Sensitive-group independence objective differs from operational calibration','Author abstract/version record'),
('John2025','Shivogo John',2025,'Fair and Explainable Credit-Scoring under Concept Drift: Adaptive Explanation Frameworks for Evolving Populations','https://arxiv.org/abs/2511.03807','Preprint','Adaptive credit explanation is related but not benchmarked here','Author abstract/version record'),
('Kephart2003','Jeffrey O. Kephart and David M. Chess',2003,'The Vision of Autonomic Computing','https://doi.org/10.1109/MC.2003.1160055','Published','Autonomic-loop architectural antecedent','Original article'),
('BH1995','Yoav Benjamini and Yosef Hochberg',1995,'Controlling the False Discovery Rate: A Practical and Powerful Approach to Multiple Testing','https://doi.org/10.1111/j.2517-6161.1995.tb02031.x','Published','Per-family multiple testing; not repeated-window certification','Publisher text'),
('Howard2021','Steven R. Howard and Aaditya Ramdas and Jon McAuliffe and Jasjeet Sekhon',2021,'Time-uniform, nonparametric, nonasymptotic confidence sequences','https://arxiv.org/abs/1810.08240','Published in Annals of Statistics; author version linked','Time-uniform inference is a distinct method not implemented here','Author abstract and journal issue'),
('Brier1950','Glenn W. Brier',1950,'Verification of Forecasts Expressed in Terms of Probability','https://journals.ametsoc.org/view/journals/mwre/78/1/1520-0493_1950_078_0001_vofeit_2_0_co_2.xml','Published','Probability scoring','Publisher record'),
('Gneiting2007','Tilmann Gneiting and Adrian E. Raftery',2007,'Strictly Proper Scoring Rules, Prediction, and Estimation','https://doi.org/10.1198/016214506000001437','Published','Proper-score evaluation','Author manuscript and publisher record'),
('VanCalster2019','Ben Van Calster and David J. McLernon and Maarten van Smeden and Laure Wynants and Ewout W. Steyerberg',2019,'Calibration: the Achilles heel of predictive analytics','https://doi.org/10.1186/s12916-019-1466-7','Published','Calibration is broader than a mean residual','Publisher article'),
('Lessmann2015','Stefan Lessmann and Bart Baesens and Hsin-Vonn Seow and Lyn C. Thomas',2015,'Benchmarking state-of-the-art classification algorithms for credit scoring: An update of research','https://doi.org/10.1016/j.ejor.2015.05.030','Published','Credit scoring benchmark context, not same target or data','Author accepted manuscript and publisher record'),
('BPI2017','4TU ResearchData',2017,'BPI Challenge 2017','https://doi.org/10.4121/uuid:5f3067df-f10b-45da-b98b-86ae4c7a310b','Dataset','Single-institution lending event log','Pinned Phase 1 provenance'),
('EU2024','European Parliament and Council',2024,'Regulation (EU) 2024/1689','https://eur-lex.europa.eu/eli/reg/2024/1689','Law as amended','Risk governance motivation; no conformity claim','Primary legal verification in review integration'),
('EU2026','European Parliament and Council',2026,'Regulation (EU) 2026/1744','https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=OJ%3AL_202601744','Amending law','Provision-specific dates; not a universal postponement','Primary legal verification in review integration')]
rf=pd.DataFrame(refs,columns=['key','authors','year','title','url','publication_status','relevance','inspection_basis'])
rf['checked_on']='2026-11-05';rf['comparison_status']='Literature context only; not experimentally reproduced'
rf['capability_boundary']='Only the stated relevance was checked; unreported capabilities are unknown, not absent'
rf.to_csv(ROOT/'literature_matrix.csv',index=False)
(ROOT/'references.bib').write_text('\n\n'.join('@misc{'+k+',\n  author = {'+a+'},\n  title = {'+t+'},\n  year = {'+str(y)+'},\n  url = {'+u+'},\n  note = {'+s+'}\n}' for k,a,y,t,u,s,r,b in refs)+'\n')
null=pd.read_csv('outputs/phase4/null_summary.csv');det=pd.read_csv('outputs/phase4/detection_summary.csv')
pred=pd.read_csv('outputs/phase5/prediction_summary.csv');models=pred.loc[pred.run_id.str.startswith('model_')&pred.cohort.eq('expanded')&pred.controller.isin(['B0','B1'])]
contr=pd.read_csv('outputs/phase5/paired_model_comparisons.csv');contr=contr.loc[contr.group.eq('__aggregate__')&contr.metric.eq('brier_delta')&contr.resampling.eq('arrival_block_28d')]
abstract='''Digital lending monitoring must distinguish changing applicant composition from changes in observed segment outcomes while avoiding unsupported model updates. We implement EquiDrift, an auditable monitoring and predictor-maintenance procedure combining signed outcome decomposition, subgroup-preserving investigations, mature-label replay and candidate validation. The study uses the BPI Challenge 2017 log and controlled streams with known distribution changes. The real-log 60-day acceptance contrast between January–May and June–November is 0.8002 percentage points, with a 95% interval spanning zero. Across 400 held-out null streams, EquiDrift raises at least one alarm in 14.25%, exceeding the intended 5% budget. Its predictive simulations execute no updates, so adaptive superiority is not demonstrated. Separately, scheduled regularized group-effects logistic models achieve a small future Brier reduction relative to scheduled pooled logistic models. Robustness analyses expose rare-group sample limitations, outcome delay and sensitivity to monitoring settings. The contribution is a reproducible decision protocol and an evaluation of its operating limits, rather than causal policy identification, demographic fairness certification or validated autonomous adaptation.'''
assert len(abstract.split())<200
text='''# EquiDrift Segment Aware Outcome Monitoring and Adaptation Governance in a Lending Event Log

Author names, affiliations and corresponding-author details require author completion.

## Abstract

'''+abstract+'''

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

'''+table(null[['controller','streams','any_alarm_probability','ci95_low','ci95_high']])+'''

In the combined-change S3 scenario, E retains affected-group evidence more often than B6: recall .16 versus .05, with a paired difference .11 and bootstrap interval [.05,.18]. E does not improve retained recall over B3/B4 in the reported scenarios. Rare-group detection is weak; retained recall in S5 is .01 in the Phase 4 selected settings. Signal preservation is therefore a useful inspectable property but is not sufficient for successful detection or adaptation.

### 6.2 Real-log description and secondary rework

Acceptance within 60 days is 6,102/11,305 before June and 9,771/17,838 in June–November. The difference is 0.8002 percentage points (pointwise Newcombe 95% interval −0.3729 to 1.9742). This does not establish invariance, a causal policy intervention or a verified mix-only null. Real-log signals cannot be labelled true/false policy detections without external truth.

The primary Ratifier has 32 decision dates: nine insufficient-evidence, two review-required and 21 monitoring an open episode. There is one unresolved episode and no actual human review or E execution. Minimum-count support covers six of seven declared groups at every date. OtherRare is unsupported; high case-weighted coverage must not obscure this missing group.

The professor-requested secondary rework analysis finds A_Incomplete within H60 in 1,015/2,454 March arrivals and 1,342/2,676 November arrivals, a post hoc difference of 8.7884 percentage points (pointwise 95% interval 6.0630–11.4942). The full monthly/group series and alternate horizons are supplied. This endpoint contrast neither proves monotonicity nor identifies a policy cause. Rework was not an enabled primary replay alarm, and acceptance provenance cannot dismiss its change.

### 6.3 Future prediction and calibration

'''+table(models[['run_id','controller','n','brier','log_loss','macro_group_error','worst_group_brier']])+'''

Scheduled group-effects and interaction models have slightly lower aggregate Brier loss than scheduled pooled logistic. Direct paired comparisons, in score units with 28-day-block intervals, are:

'''+table(contr[['comparison','n','estimate','ci_low','ci_high']])+'''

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

## References

'''
text+='\n\n'.join(f'[{k}] {a.replace(" and ", "; ")} ({y}). {t}. {s}. {u}' for k,a,y,t,u,s,r,b in refs)+'\n'
(ROOT/'manuscript.md').write_text(text)
supp='''# Supplement to EquiDrift

All analyses retain their original scope and exposure labels. Phase 4 is held out after development selection; Phase 5 and professor follow-up are exploratory. The following incorporated specifications supply definitions and operational detail, while the linked output tables supply complete numerical values.

## S1 Exact method and candidate contract

'''+Path('docs/phase2_method.md').read_text()+'''\n\n## S2 Consolidated definitions and decision precedence

'''+Path('docs/phase6_writing_specification.md').read_text().split('## Consolidated measures to include')[1]+'''\n\n## S3 Data mapping

```yaml
'''+Path('config/data.yaml').read_text()+'''\n```

## S4 Exploratory review findings

'''+Path('outputs/professor_review_2026-11-05/additional_findings.md').read_text()+'''\n\n## S5 Numerical outputs and exhibits

Paths below are relative to the project root. Full decisions, probabilities and memberships are under outputs/phase5/runs/. All metrics are linked to configurations/run IDs through the phase-specific manifests.

'''
for name in ['period_group_effects','group_performance','paired_prediction_intervals','recovery','adaptation_gap','adaptation_gap_intervals','all_sensitivity_dispositions','gate_ablation','rolling_power_summary','power_actual_sample_counts','paired_adjustment_comparisons','calibration_slopes','reliability']:
 supp+=f'- [{name}](../outputs/phase5/{name}.csv)\n'
supp+='\nComplete Phase 4 null/detection/prediction results: [null](../outputs/phase4/null_summary.csv), [detection](../outputs/phase4/detection_summary.csv), [predictive contrasts](../outputs/phase4/paired_predictive_contrasts.csv).\n'
(ROOT/'supplement.md').write_text(supp)
fig=ROOT/'figures';fig.mkdir(exist_ok=True)
for p in Path('outputs/phase5/figures').glob('*'):shutil.copy2(p,fig/p.name)
(ROOT/'figure_captions.csv').write_bytes(Path('outputs/phase5/exhibit_index.csv').read_bytes())
ledger=pd.read_csv('outputs/phase5/claim_evidence.csv');ledger['manuscript_location']=['6.2','6.3','6.2 and 6.3','6.3','6.4','6.4','6.1'];ledger.to_csv(ROOT/'claim_evidence.csv',index=False)
review=pd.read_csv('outputs/professor_review_2026-11-05/review_matrix.csv');review['manuscript_location']=review.review_id.map(lambda x:'Sections 2–8; supplement S1–S5; remaining limits explicitly retained')
review.to_csv(ROOT/'review_response.csv',index=False)
print('Built manuscript, supplement, 17-source bibliography, literature matrix, review response and shared exhibits.')

if __name__=='__main__':pass

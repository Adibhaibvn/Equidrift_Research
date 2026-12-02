"""Maintain one disposition for every major/presentation/minor/question item."""
from pathlib import Path
import json
import pandas as pd


def main():
    out=Path('outputs/professor_review_2026-11-05');rows=[]
    def add(id,locator,concern,resolution,status,evidence,action):
        rows.append(dict(review_id='PROF-'+id,source_locator=locator,concern=concern,resolution=resolution,
                         status=status,evidence_files=evidence,phase6_action=action,
                         source='source_review.docx;source_paragraphs.json',manuscript_location='not_yet_drafted'))
    major=[
      ('3.1','P001–P010','Novelty and contribution provenance','Attribute established methods; bound implemented integration; verify capability gap','writing_and_literature_pending','docs/phase2_method.md;docs/phase6_writing_specification.md','Build primary-source capability/contribution matrix; do not claim a new decomposition theorem'),
      ('3.2','P011–P023','Policy versus observed conditional change','No causal policy identification; adjusted sensitivity remains observational','evidence_available_writing_pending','outputs/phase5/period_group_effects.csv;outputs/phase5/paired_adjustment_comparisons.csv','Use within-segment outcome shift and explain omitted-variable/recording alternatives'),
      ('3.3','P024–P034','PSR direction interaction instability thresholds','CSR properties, signed components, alternative diagnostics and allocation examples; no policy probability','evidence_and_new_supplement_writing_pending','outputs/phase5/decomposition_uncertainty.csv;outputs/professor_review_2026-11-05/metric_counterexamples.csv','Explain ratio denominator, undefined cases, uncalibrated alternative ratios and institutional calibration proposal'),
      ('3.4','P035–P046','Purpose segmentation does not establish demographic fairness','Operational groups only; protected/intersectional extension is unperformed','scope_limit_writing_pending','config/data.yaml;outputs/phase5/group_performance.csv','Remove fairness conclusions and discuss unmeasured proxy correlation without inferring protected traits'),
      ('3.5','P047–P059','DDI AEG DIR validation and sparse groups','Show uncertainty, raw loss/error, support/exclusions and counterexamples; no risk-adjusted fairness interpretation','partial_evidence_limits_retained','outputs/phase5/recovery.csv;outputs/phase5/adaptation_gap_intervals.csv;outputs/professor_review_2026-11-05/DDI_DIR_uncertainty.csv','Use proper scoring/calibration comparators; explain why purpose ratios cannot certify discrimination'),
      ('3.6','P060–P073','Controlled adaptation evaluation and model scope','Separate known generated mechanisms from policy interventions; no E predictive update benefit','partial_evidence_limits_retained','docs/phase4_summary.md;outputs/phase5/paired_model_comparisons.csv','Replace legacy recovery/counts; disclose failed null calibration and missing process rediscovery'),
      ('3.7','P074–P085','Dependence multiplicity repeated windows horizon imbalance','Actual flat BH family and maturity; case/block uncertainty and sweeps; no sequential guarantee','partial_evidence_limits_retained','docs/phase2_method.md;docs/phase5_protocol.md;outputs/phase4/null_summary.csv','State borrower-clustering uncertainty, non-significance versus equivalence and failed stream error target'),
      ('3.8','P086–P091','Power latency coverage trilemma','Use assumption-dependent trade-off, corrected finite-arm arithmetic and explicit sample coverage','evidence_and_new_supplement_writing_pending','outputs/phase5/power_planning.csv;outputs/phase5/rolling_power_summary.csv;outputs/professor_review_2026-11-05/monitoring_sample_coverage.csv','Define support coverage versus power; do not claim a universal impossibility theorem'),
      ('3.9','P092–P101','Thresholds gate conflicts human disagreement autonomy','Use actual precedence/state table; review cannot bypass failed evidence; primary all-human queue','partial_evidence_limits_retained','src/equidrift/method/ratifier.py;docs/phase6_writing_specification.md;outputs/phase5/episode_dispositions.csv','Include decision table/pseudocode; label .90/three groups/30 days design choices and untested human benefits'),
      ('3.10','P102–P107','Regulatory verification and applicability','Primary legal checks recorded; separate governance support from conformity','verification_complete_writing_pending','docs/professor_review_reconciliation.md;outputs/professor_review_2026-11-05/legal_verification.json','Use provision-specific scope and dates, reverify at submission; do not imply legal compliance'),
      ('3.11','P108–P119','Single-dataset generalisation','Simulation probes mechanisms, does not establish cross-institution transportability','scope_limit_writing_pending','docs/phase4_protocol.md;docs/phase5_protocol.md','State one institution and historic recording/market conditions; second-bank study remains unperformed')]
    for id,loc,c,r,s,e,a in major:add(id,loc,c,r,s,e,a)
    presentation=[
      ('Abstract','P124–P126','Problem method few verified findings bounded contribution','3.1;3.6'),
      ('Introduction','P127–P129','Precise literature-supported gap','3.1'),
      ('Literature review','P130–P132','Expand distribution-shift fairness credit monitoring adaptive governance primary sources','3.1;3.4'),
      ('Methodology','P133–P135','Equations assumptions exact implementation and pseudocode','3.3;3.7;3.9'),
      ('Results','P136–P138','Separate observations from policy interpretation','3.2;3.6'),
      ('Equity metrics','P139–P141','Properties comparators uncertainty sparse-support limitations','3.5'),
      ('Experimental evaluation','P142–P144','Known mechanism simulations with precise limits and negative outcomes','3.6'),
      ('Regulatory alignment','P145–P147','Primary references and governance-support wording','3.10'),
      ('Conclusion','P148–P150','Implications applications generalisation conditions without new unsupported claims','3.1;3.6;3.11')]
    for i,(section,loc,action,refs) in enumerate(presentation,1):
        add(f'4.{i}',loc,section,'Integrate linked major resolutions '+refs,'writing_pending',
            'docs/phase6_writing_specification.md',action)
    minor=[
      ('P152','Consistent drift terms','Use mix / within-outcome / policy distinctions','docs/phase6_writing_specification.md','Apply terminology definitions to all sections'),
      ('P153','Process versus predictive adaptation','Validated action is monitoring and logistic predictor maintenance','docs/protocol.md','Remove process-rediscovery claims unless a new evaluated module is added'),
      ('P154','Outcome event exclusivity','Enumerated all eight patterns at H45/60/75; no terminal precedence invented','outputs/professor_review_2026-11-05/outcome_event_overlap.csv','Explain A_Accepted versus O_Accepted and overlapping denial/refusal'),
      ('P155','Rework trend','New fixed-horizon monthly/group descriptive series and March/November contrast','outputs/professor_review_2026-11-05/monthly_rework_within_horizon.csv;outputs/professor_review_2026-11-05/March_November_rework_contrasts.csv','Discuss the actual series without a monotonicity/causality or primary rework-detector claim'),
      ('P156','Six-group rationale and alternatives','Seven real groups retain OtherRare; six generated groups are a distinct design; alternate pooling evaluated','config/data.yaml;outputs/phase5/run_index.json','Publish mapping and original-group performance under pooled sensitivity'),
      ('P157','60-day horizon sensitivity','Completed H45/60/75 with expanded and common cases','outputs/phase5/prediction_summary.csv','Describe endpoint as well as follow-up changes'),
      ('P158','Worst-served definition','Replace with named highest observed error/loss on a stated cohort','outputs/phase5/group_performance.csv','Do not identify highest error with greatest inequity'),
      ('P159','Consolidated definitions','Prepared equation/interpretation/limitation table including coverage','docs/phase6_writing_specification.md','Include consistent measure table in manuscript/supplement'),
      ('P160','Actual reproducibility availability','Local implementation/manifests exist; original code never supplied; public deposit not performed','docs/phase5_release_manifest.json;scripts/run_phase5.sh','Phase 7 clean reproduction/package; no invented public URL or DOI'),
      ('P161','Cross-section numerical consistency','Use frozen output ledger and reconcile endpoint/period/model/config differences before rounding','outputs/phase5/claim_evidence.csv','Generate manuscript numbers/captions from shared results and validate every occurrence')]
    for i,(loc,c,r,e,a) in enumerate(minor,1):add(f'5.{i}',loc,c,r,'evidence_available_writing_pending',e,a)
    questions=[
      ('P164','Identify genuine policy shift','Cannot establish from this log; policy versions and confounding-aware design needed','3.2'),
      ('P165','PSR distinguishes omitted variables','No; CSR is descriptive and cannot identify cause','3.2;3.3'),
      ('P166','Simultaneous mix and policy shift','S3 is known mix plus outcome-mechanism change, not institutional policy validation','3.6'),
      ('P167','Purpose versus protected/intersectional groups','Operational heterogeneity only; protected/intersectional extension unperformed','3.4'),
      ('P168','Theoretical threshold justification','Declared assumptions and selected sensitivity, not theoretical/legal/calibrated optima','3.3;3.9'),
      ('P169','Identical-condition fairness-aware benchmark','Not performed; literature capability matrix is not experimental replication','3.1;3.6'),
      ('P170','Ratifier decision quality not action reduction','Current evidence does not establish superior decision quality or E prediction benefit','3.6;3.9'),
      ('P171','Underpowered smallest group','Report unsupported coverage and unresolved uncertainty; do not infer acceptable treatment','3.5;3.7;3.8')]
    for i,(loc,c,r,refs) in enumerate(questions,1):
        add(f'6.{i}',loc,c,r,'answer_prepared_limits_retained','docs/professor_review_reconciliation.md',f'Include direct answer; link major items {refs}')
    assert len(rows)==38 and len({r['review_id'] for r in rows})==38
    frame=pd.DataFrame(rows);frame.to_csv(out/'review_matrix.csv',index=False)
    (out/'review_matrix.json').write_text(json.dumps(rows,indent=2)+'\n')
    print('Mapped all 38 professor review items without marking unresolved research completed.')


if __name__=='__main__':main()

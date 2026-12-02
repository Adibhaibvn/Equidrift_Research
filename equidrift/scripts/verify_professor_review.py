"""Internal consistency and release hash checks for review integration."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from equidrift.data.ingest import checksum


def main():
    out=Path('outputs/professor_review_2026-11-05');docs=Path('docs');prior={}
    for phase in range(1,6):
        files=json.loads((docs/f'phase{phase}_release_manifest.json').read_text())['files']
        failed=[p for p,h in files.items() if checksum(p)!=h]
        assert not failed,(phase,failed[:3]);prior[str(phase)]=len(files)
    matrix=pd.read_csv(out/'review_matrix.csv')
    assert len(matrix)==38 and matrix.review_id.is_unique
    expected={f'3.{i}' for i in range(1,12)}|{f'4.{i}' for i in range(1,10)}|{f'5.{i}' for i in range(1,11)}|{f'6.{i}' for i in range(1,9)}
    assert set(matrix.review_id)=={'PROF-'+id for id in expected}
    for references in matrix.evidence_files:
        assert all(Path(p).is_file() for p in references.split(';')),references
    audit=json.loads((out/'audit_summary.json').read_text())
    assert checksum(out/'source_review.docx')==audit['sha256']
    # Reconstruct endpoint flags directly from event rows, independently of
    # cached first-event timestamps used in the exploratory audit.
    cases=pd.read_parquet('data/processed/cases.parquet');events=pd.read_parquet('data/processed/events.parquet',columns=['case_id','activity','timestamp'])
    end=events.timestamp.max();mature=cases.loc[cases.arrival.add(pd.Timedelta(days=60)).le(end),['case_id','arrival']]
    ev=events.loc[events.activity.isin(['O_Accepted','A_Denied','O_Refused'])].merge(mature,on='case_id',validate='many_to_one')
    ev=ev.loc[ev.timestamp.le(ev.arrival+pd.Timedelta(days=60))]
    flags=pd.crosstab(ev.case_id,ev.activity).reindex(mature.case_id,fill_value=0).gt(0)
    independently_multiple=int(flags.sum(axis=1).gt(1).sum())
    assert independently_multiple==audit['multi_outcome_H60_cases']==3422
    accepted=int(flags['O_Accepted'].sum())
    overlap=pd.read_csv(out/'outcome_event_overlap.csv');h=overlap.loc[overlap.horizon_days.eq(60)]
    assert int(h.pattern_n.sum())==len(mature)==29369
    assert int(h.loc[h.accepted.eq(1),'pattern_n'].sum())==accepted
    monthly=pd.read_csv(out/'monthly_rework_within_horizon.csv')
    h=monthly.loc[monthly.horizon_days.eq(60)&monthly.group.eq('__aggregate__')].set_index('arrival_month')
    assert np.isclose(h.loc['2016-11','rate']-h.loc['2016-03','rate'],audit['H60_March_November_rework_difference'])
    examples=pd.read_csv(out/'metric_counterexamples.csv').set_index('example')
    assert np.allclose(examples.total,examples.mix+examples.within+examples.interaction,atol=1e-12)
    assert np.allclose(examples.total,examples.symmetric_mix+examples.symmetric_within,atol=1e-12)
    assert np.isclose(examples.loc['uniform_decline','ddi'],0,atol=1e-12)
    assert examples.loc['opposing_plus_mix','csr']==0 and examples.loc['opposing_plus_mix','noncancelling_within']>0
    uncertainty=pd.read_csv(out/'DDI_DIR_uncertainty.csv');assert uncertainty.loc[uncertainty.ci_low.notna(),'ci_high'].ge(uncertainty.loc[uncertainty.ci_low.notna(),'ci_low']).all()
    coverage=pd.read_csv(out/'monitoring_sample_coverage.csv');assert len(coverage)==32
    assert coverage.sample_supported_group_fraction.between(0,1).all() and coverage.sample_supported_case_fraction.between(0,1).all()
    checks=dict(review_items=38,source_pages_checked=9,prior_fingerprints_verified=prior,
                independent_event_overlap_reconstruction=independently_multiple,exploratory_DDI_DIR_rows=len(uncertainty),
                coverage_decisions=len(coverage),new_numerical_results='exploratory_after_phase5',
                manuscript_written=False,calibration_failure_resolved=False,external_independent_replication=False)
    (out/'verification.json').write_text(json.dumps(checks,indent=2)+'\n')
    files=[docs/'professor_review_reconciliation.md',docs/'phase6_writing_specification.md',
           *[Path('scripts')/p for p in ['professor_review_audit.py','professor_review_matrix.py','verify_professor_review.py']],
           *[p for p in out.rglob('*') if p.is_file() and 'qa' not in p.parts]]
    manifest=dict(version='professor-review-integration-v1.0',prior_verified=prior,
                  files={str(p):checksum(p) for p in sorted(set(files))})
    (docs/'professor_review_release_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps(checks,indent=2))


if __name__=='__main__':main()

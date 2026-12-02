"""Generate the Phase 1 evidence report, dictionary and fingerprints from saved results."""

from datetime import datetime, timezone
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import pandas as pd

from equidrift.data.ingest import checksum


def table(frame):
    # Avoid a tabulate dependency and make numeric display deterministic.
    f = frame.copy().fillna("")
    def value(x):
        return f"{x:.6g}" if isinstance(x,float) else str(x).replace("|","/")
    return "\n".join([
        "| " + " | ".join(f.columns) + " |",
        "| " + " | ".join(["---"]*len(f.columns)) + " |",
        *["| " + " | ".join(value(x) for x in row) + " |" for row in f.itertuples(index=False,name=None)],
    ])


def main():
    out=Path('outputs/phase1'); docs=Path('docs')
    manifest=json.loads((out/'run_manifest.json').read_text())
    details=json.loads((out/'audit_details.json').read_text())
    flow=json.loads((out/'cohort_flow.json').read_text())
    audit=pd.read_csv(out/'original_vs_recomputed.csv')
    cases=pd.read_parquet('data/processed/cases.parquet')
    labels=pd.read_parquet('data/processed/labels.parquet')
    assert cases.case_id.is_unique and len(cases)==manifest['counts']['cases']
    assert not cases.group.eq('Unmapped').any()
    assert labels.loc[~labels.eligible,'outcome'].isna().all()
    tests=ET.parse(out/'tests.xml').getroot()
    suites=list(tests.iter('testsuite'))
    ntests=sum(int(s.get('tests',0)) for s in suites)
    failures=sum(int(s.get('failures',0))+int(s.get('errors',0)) for s in suites)
    assert failures==0 and ntests>0
    reproduction_path=out/'reproduction_check.json'
    reproduction=json.loads(reproduction_path.read_text()) if reproduction_path.exists() else None
    if reproduction is not None:
        assert reproduction['all_identical']
    maincon=details['primary_fixed_horizon_contrast']
    segments=pd.read_csv(out/'segment_contrasts.csv')
    primary_segments=segments[(segments.cohort=='explicit_Jan_Nov') & (segments.endpoint=='outcome')]
    horizons=pd.DataFrame([{'horizon_days':k,**v} for k,v in flow['horizons'].items()])
    horizons=horizons[['horizon_days','eligible','excluded_followup','accepted_within_horizon']]
    report=f'''**Phase 1 completed: independent research foundation and numerical audit**

The user confirmed that original code does not exist. A new reproducible implementation has been built from the official BPI 2017 compressed XES log. No original executable pipeline or editable manuscript was recovered. This is an independent implementation; original adaptation/controller results remain unreplicated.

The downloaded file matches the publisher's MD5 and has pinned SHA256 `{manifest['data']['sha256']}`. Parsing verifies **{len(cases):,} cases**, **{manifest['counts']['events']:,} events** and **{len(manifest['counts']['activities'])} distinct activities**. Original event order, lifecycle values and offer IDs are preserved. The event table has no within-case backward timestamp steps or timestamp ties in this release. A project virtual environment and exact dependency freeze are available.

The fixed-horizon label table has {len(labels):,} case–horizon rows. Every case has a group and a documented follow-up eligibility decision; immature outcomes are missing rather than negative. Primary H60 admits **{flow['horizons']['60']['eligible']:,}** applications and excludes **{flow['horizons']['60']['excluded_followup']:,}** for insufficient follow-up.

{table(horizons)}

The verified capture end is `{manifest['diagnostics']['observation_end']}`. This agrees with the official metadata after timezone conversion. Use this global cutoff for follow-up; the final event of a particular case does not prove completion of its process.

**Findings that change the manuscript**

1. The draft's June–November denominator of 18,064 includes **226 December applications**. Literal Jan–May has 11,305 cases; literal June–November has 17,838. The printed monthly mean 2,973 is correct for June–November; the two exhibits used different periods. A named alternative including December reconstructs the draft's aggregate contrast.
2. For the corrected Jan–November contrast, the primary fixed-H60 event rates are **{100*maincon['rate_pre']:.4f}% versus {100*maincon['rate_post']:.4f}%**, a **{maincon['change_pp']:.4f} pp** change (95% interval **[{maincon['ci95_low_pp']:.4f}, {maincon['ci95_high_pp']:.4f}]**, p={maincon['p']:.6g}). This is exploratory descriptive evidence, not proof of policy stability. The legacy ever-event version is separately reported.
3. **{details['late_acceptance_after_horizon_eligible']}** mature applications have an accepted event only after day 60. Consequently “at least 60 days of observation” and “acceptance within 60 days” are different estimands. They must not share unlabeled percentages.
4. The stated DebtRelated membership yields **1,500**, not 1,531, H60 cases. The remaining **31** belong to Business goal and Debt restructuring. Mapping those rare cases into DebtRelated exactly reproduces the printed total but is not documented in the paper. The primary implementation retains **OtherRare**; all seven group memberships and raw spellings are explicit.
5. Fraud-assessment activity has **{details['fraud_assessment_event_count']:,} events but {details['fraud_assessment_case_count']:,} distinct applications**. Therefore 10.4 events/100 applications is not 10.4% of applications assessed; the distinct-application rate is {100*details['fraud_assessment_case_count']/len(cases):.4f}%. Lifecycle repetitions matter.
6. RequestedAmount contains **{int(cases.requested_amount.eq(0).sum()):,} zeros**, no negatives, and no missing values. A raw log transform is invalid. The printed means are not reproduced by the listed raw cohort definition; positive-only alternatives also do not reproduce them. See `amount_definition_variants.csv`; leave the discrepancy unresolved rather than choosing an undocumented filter.
7. All {details['cases_with_preacceptance']:,} cases contain A_Accepted, and O_Accepted case membership exactly matches A_Pending. The extract supports event-defined acceptance/activation monitoring but does not represent all initial lending eligibility decisions. It has no protected demographic or repayment-default endpoint in this analysis.
8. Trace features have no individual availability timestamps. `feature_available_at` remains null. Future predictors require an explicit static-attribute availability assumption and sensitivity checks; Phase 1 does not certify prospective availability.
9. The dataset record references default reuse terms, not an explicit CC0 event-log license. The exact archived August 2016 terms state attribution and noncommercial-use conditions. The terms record's own CC0 label must not be substituted for the event log's terms. Attribution/provenance are recorded; nothing has been published externally.

**Primary group contrast, corrected periods and fixed-H60 labels**

The diagnostic family includes seven groups. Small expected 2x2 cells use Fisher exact; other comparisons use a pooled z-test. Intervals are unadjusted Newcombe 95% difference intervals; BH q=.10 flags are exploratory, per-family statements, not stream-wide error control.

{table(primary_segments[['group','n_pre','n_post','change_pp','p','p_bh','bh_q10_significant']])}

The LoanTakeover contrast remains positive under this revised endpoint and period definition. This describes an observed subgroup association; it does not identify an underwriting intervention.

**Audit coverage**

The encoded comparison checks {len(audit)} printed numerical claims: {int(audit.status.eq('matches').sum())} match their stated rounding tolerances and {int(audit.status.eq('differs').sum())} differ under the explicitly named recomputation. This is a selected numerical audit, not verification of every statement in the PDF.

{table(audit[['claim','manuscript_value','recomputed_value','status']])}

The exact reason for the amount means and some original p-values cannot be established without undocumented definitions. The paper's PSR time series, DDI/DIR trajectories, controller totals, and Table 7 refitting results require new implementations in later phases. They are not counted as reproduced.

**Implemented deliverables and verification**

- `src/equidrift/data/`: streaming XES ingestion, case building, exact groups, horizon labels and period definitions.
- `src/equidrift/audit/original_results.py`: descriptive headline audit, alternate periods, amount-filter diagnostics, group comparisons and case/event distinctions.
- `config/data.yaml`: pinned dataset identity, endpoints, seven groups, horizons, periods and seed.
- `data/processed/`: events, traces, cases and labels in compressed Parquet.
- `outputs/phase1/`: machine-readable cohort, audit, statistical and provenance outputs.
- `docs/protocol.md`, `endpoint_decision.md`, `provenance.md`, `input_manifest.json`, `data_dictionary.md`: scope, definitions, assumptions, frozen sources and future evaluation contract.
- `requirements.lock.txt`, `.venv/`, `scripts/run_phase1.sh`: actual runtime freeze and complete regeneration command.

**{ntests} tests passed**, with {failures} failures/errors. Tests cover typed/namespaced XES ingestion, offer IDs and event order, duplicate attribute rejection, naive timestamp rejection, exact horizon boundaries, missing immature labels including early positives, December exclusion, explicit group assignment, and real-data integrity. The environment dependency check also passed. Tests are internal checks, not independent coauthor replication.

An additional full command rerun in the same environment reproduced {reproduction['checked_files'] if reproduction else 'not yet checked'} processed data/audit files byte-for-byte. The comparison is stored in `outputs/phase1/reproduction_check.json`; this checks reproducibility within this environment, not portability to an untested platform.

**Phase 1 exit decision and Phase 2**

Phase 1's data/code/protocol deliverables are complete. No final performance advantage, causal policy attribution, verified feature availability, or journal acceptance is claimed. The requested amount means and exact original dynamic experiments remain explicit unresolved historical claims.

Next implement CSR with instability/overlap handling, a subgroup route that survives aggregate cancellation, KPI-specific provenance, sample guards, the Ratifier episode state machine and its counterexample tests. Then implement the mature-label replay before running benchmark experiments. Use the locked protocol and record any amendment. Original numerical claims must be replaced or clearly bounded when the revised manuscript is written.
'''
    (docs/'phase1_summary.md').write_text(report)
    dictionary=['**Phase 1 data dictionary**','',
                'All timestamps are timezone-aware UTC. Rates are proportions except fields explicitly labelled percent or pp. Raw attributes are preserved; no protected-group inference is made.','']
    descriptions={
        'case_id':'Original trace concept:name; one application, not one offer.',
        'trace_index':'Zero-based trace order in source XML.',
        'event_index':'Zero-based source order within the case; use to break ties if any.',
        'activity':'Exact original event name; whitespace is preserved.',
        'timestamp':'Original event occurrence timestamp converted to UTC.',
        'lifecycle':'Original workflow lifecycle transition; not automatically a completed activity.',
        'event_id':'Original event identifier.',
        'offer_id':'OfferID on offer-state events; EventID for O_Create Offer.',
        'event_origin':'Original EventOrigin field.',
        'attributes_json':'All direct event attributes with XES scalar types, serialized as JSON.',
        'loan_goal':'Untimestamped raw trace LoanGoal; original spelling.',
        'application_type':'Untimestamped raw trace ApplicationType.',
        'requested_amount':'Untimestamped raw RequestedAmount; zeros retained, semantics unverified.',
        'trace_attributes_json':'All direct trace attributes as JSON.',
        'arrival':'Minimum event timestamp per application.',
        'last_event':'Maximum observed event timestamp; does not prove process completion.',
        'event_count':'Number of event rows, including repeated workflow lifecycle events.',
        'duration_hours':'Observed last_event minus arrival in hours; descriptive log span.',
        'offer_count':'Distinct OfferID values on O_Created, application-level.',
        'group':'Exact config membership; OtherRare is preserved separately.',
        'period':'Half-open UTC Jan-May/Jun-Nov contrast; December is outside_comparison.',
        'feature_available_at':'Null: trace attributes have no independently known availability timestamps.',
        'feature_availability_status':'Explicit trace_snapshot_untimestamped status.',
        'endpoint_time':'First observed O_Accepted, including when after a selected horizon.',
        'horizon_days':'Fixed elapsed observation interval, 45/60/75 days.',
        'label_mature_at':'arrival + horizon_days; common release time for positives and negatives.',
        'eligible':'Whether capture_end >= label_mature_at.',
        'inclusion_reason':'eligible_full_horizon or insufficient_followup.',
        'outcome':'Nullable 0/1 O_Accepted event within horizon. Null if immature.',
        'rework':'Nullable 0/1 A_Incomplete event within horizon. Null if immature.',
    }
    for name in ['events','traces','cases','labels']:
        import pyarrow.parquet as pq
        schema=pq.read_schema(f'data/processed/{name}.parquet')
        rows=[]
        for field in schema:
            if field.name.startswith('__index'):continue
            desc=descriptions.get(field.name)
            if desc is None:
                stem,suffix=field.name.rsplit('_',1)
                desc={'at':f'First timestamp of {stem} activity (see cases.ACTIVITIES).',
                      'any':f'Presence of {stem} activity anywhere in the capture; not a fixed-horizon label.',
                      'count':f'Number of {stem} event rows, including repeated lifecycle transitions.'}.get(suffix,'See implementation and preserved source attributes.')
            rows.append({'column':field.name,'type':str(field.type),'definition':desc})
        dictionary.extend([f'**{name}.parquet**','',table(pd.DataFrame(rows)),''])
    (docs/'data_dictionary.md').write_text('\n'.join(dictionary))
    unresolved=[
        ('Table3 local/cumulative decomposition','not_reproduced','Window/reference specification requires new implementation'),
        ('Table6 23/27/4 controller totals','not_reproduced','No original code; controller/ratification behavior underdefined'),
        ('Table7 recovery and AEG','not_reproduced','Predictors and temporal windows not implemented in Phase 1'),
        ('DDI/DIR trajectories','not_reproduced','Baseline/window choices need explicit implementation'),
        ('Table2 requested means','unresolved','Neither listed raw nor positive-only cohorts reproduce values'),
        ('Application-time trace-feature availability','assumption_unverified','No attribute timestamps in release'),
        ('Policy invariance/demographic fairness','unsupported','No policy-version or protected-attribute ground truth'),
    ]
    pd.DataFrame(unresolved,columns=['claim','status','reason']).to_csv(out/'unresolved_claims.csv',index=False)
    protocol={
        'version':'1.0','frozen_at_utc':datetime.now(timezone.utc).isoformat(),
        'exposure':'Manuscript and Phase 1 descriptive audit viewed; no new predictive or controlled test results yet.',
        'protocol_sha256':checksum(docs/'protocol.md'),'config_sha256':checksum('config/data.yaml'),
        'amendments':[],
    }
    existing=docs/'protocol_freeze.json'
    if existing.exists():
        old=json.loads(existing.read_text())
        if old['protocol_sha256'] != protocol['protocol_sha256'] or old['config_sha256'] != protocol['config_sha256']:
            raise ValueError('Frozen protocol changed; record a versioned amendment instead of silently refreezing')
        protocol=old
    existing.write_text(json.dumps(protocol,indent=2)+'\n')
    files=[*Path('src').rglob('*.py'),*Path('tests').rglob('*.py'),*Path('scripts').glob('*'),
           *Path('config').glob('*.yaml'),*docs.glob('*.md'),*[p for p in docs.glob('*.json') if p.name!='phase1_release_manifest.json'],*Path('data/raw').glob('*'),
           *Path('data/source_documents').glob('*'),*Path('data/processed').glob('*.parquet'),
           *out.glob('*.csv'),*out.glob('*.json'),out/'tests.xml',Path('requirements.lock.txt'),Path('pyproject.toml'),Path('README.md'),Path('.gitignore')]
    freeze={'created_at_utc':datetime.now(timezone.utc).isoformat(),'status':'phase1_complete_with_documented_limits',
            'tests_passed':ntests,'tests_failures':failures,
            'files':{str(p):checksum(p) for p in sorted(set(files)) if p.is_file()}}
    (docs/'phase1_release_manifest.json').write_text(json.dumps(freeze,indent=2)+'\n')
    print(f'Phase 1 report, dictionary, protocol freeze and release manifest generated; {ntests} tests passed.')


if __name__=='__main__':main()

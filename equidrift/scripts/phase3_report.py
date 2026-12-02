from datetime import datetime,timezone
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import pandas as pd
from equidrift.data.ingest import checksum
from equidrift.method.records import RecordLog
from equidrift.audit.leakage import audit_predictions

out=Path('outputs/phase3');dest=out/'replay';docs=Path('docs')
tests=list(ET.parse(out/'tests.xml').getroot().iter('testcase'))
assert not any(t.find('failure') is not None or t.find('error') is not None for t in tests)
pred=pd.read_parquet(dest/'predictions.parquet');scored=pd.read_parquet(dest/'scored_predictions.parquet')
dec=pd.read_parquet(dest/'decisions.parquet');members=pd.read_parquet(dest/'memberships.parquet')
audit_predictions(pred)
assert members.label_mature_at.le(members.decision_at).all()
for _,f in members.groupby('decision_at'):
    assert not set(f.loc[f.role.eq('train'),'case_id'])&set(f.loc[f.role.eq('validation'),'case_id'])
assert RecordLog(dest/'ratifier.jsonl').verify()
prior_counts={}
for phase in (1,2):
    prior=json.loads((docs/f'phase{phase}_release_manifest.json').read_text())
    assert all(checksum(p)==h for p,h in prior['files'].items())
    prior_counts[str(phase)]=len(prior['files'])
summary=dec.groupby('controller').agg(decisions=('status','size'),updates=('executed_update','sum')).reset_index()
summary.to_csv(out/'controller_execution.csv',index=False)
records=['| Controller | Decisions | Refits / simulated updates |','|---|---:|---:|']
records += [f'| {r.controller} | {r.decisions} | {r.updates} |' for r in summary.itertuples()]
run=json.loads((dest/'run.json').read_text());phase_tests=sum('test_phase3' in t.attrib.get('classname','') for t in tests)
e_counts=dec.loc[dec.controller.eq('E'),'status'].value_counts().to_dict()
report=f'''**Phase 3 completed — temporal replay, predictors and comparators**

The replay implements the unchanged Phase 1/2 scope and method under the explicit static trace-attribute availability assumption. No original source pipeline existed. The new implementation now reconstructs mature labels from visible endpoint events, fits predictors, computes past-data validation evidence, connects it to the Ratifier and saves predictions before outcomes are joined for evaluation.

Read `docs/phase3_replay.md` for exact methodology. Configuration is `config/replay.yaml`; execute `bash scripts/run_phase3.sh` from this project directory. This is an exploratory real-log integration run, not a calibrated, held-out benchmark or final paper result.

**Implemented work**

- `replay/clock.py`, `windows.py`, `engine.py`: weekly as-of execution, fixed/rolling references, common label maturity, temporal windows, shared challenger fits, controller-specific incumbents and separately scored predictions.
- `models/predictors.py`: zero-safe, training-fitted logistic pipelines; pooled, regularized group-effects and group-interaction options; explicit group-only feature sensitivity and constant-class fallback.
- `models/validation.py`: paired incumbent/challenger Brier differences on the same mature past cases, conservative independent-case Hoeffding intervals and Bonferroni simultaneous group intervals.
- `baselines/controllers.py`: frozen, scheduled, aggregate, subgroup, cooldown-only, standardized, documented G1 approximation and two-sided residual CUSUM comparators.
- `audit/leakage.py`: training/validation disjointness, maturity, prediction uniqueness, model timing and probability checks.

**Completed real-log execution**

Start: `{run['start']}`. Stop: `{run['stop']}`. Each controller completed {run['decisions_per_controller']} decision dates. Initial fitting is excluded from update counts. There are **{len(pred):,} primary prediction rows across {pred.case_id.nunique():,} distinct applications**, with one prediction per application/controller. **{scored.loc[scored.outcome.notna(),'case_id'].nunique():,} applications** have mature scored outcomes and **{scored.loc[scored.outcome.isna(),'case_id'].nunique():,} applications** remain unscored because full follow-up is unavailable. Warm-up applications do not receive retroactive primary predictions.

{chr(10).join(records)}

These counts describe integration behavior. They do not rank methods: the baseline thresholds are not yet calibrated to common false-alarm budgets. B5 can abstain because fixed-weight groups include sparse OtherRare; B7's high update count needs null calibration. E runs under review_policy=`{run['review_policy']}`. Its observed statuses were `{e_counts}`. No real human approved an update and no production model was deployed. Queueing, sample guards and conservative uncertainty must not be reported as demonstrated superiority from zero updates.

**Verification**

**{len(tests)} tests passed**, including {phase_tests} new Phase 3 checks. Future endpoint events and future-arriving cases' features were perturbed without changing earlier decisions, predictions, memberships or validation outputs. Cached future outcome columns are ignored. Tests also verify common maturity, late endpoints, training-only categories, zero amounts, all-controller execution, deterministic regeneration, fixed references, alternate features, paired interval multiplicity, and explicit rejection of overlapping training/validation cases.

The saved real-log memberships pass maturity/disjointness audits, all predictions pass chronological model-availability and uniqueness checks, and the Ratifier log chain verifies. All {prior_counts['1']} Phase 1 and {prior_counts['2']} Phase 2 fingerprinted files remain unchanged. Fingerprints and an internal replay audit are saved with this release. The Phase 1 feature-availability uncertainty remains unresolved: timing checks establish label/pipeline causality conditional on the declared static-feature assumption.

**Remaining work / Phase 4**

Build controlled streams with known drift mechanisms and onset times; separate development and held-out seeds; tune thresholds on development streams only; compare null alarms, missed subgroup changes, detection/action delay, update burden and future prediction losses across paired repetitions. Include cancellation, pure mix, conditional, combined, rare-group, recurring and delayed-outcome scenarios. Calibrate B5/B7 and other thresholds before interpreting relative update counts. Preserve uncertainty and sample-guard abstention. Later sensitivity work must address within-stream dependence and the conservative interval choice.

Artifacts are under `outputs/phase3/replay/`: predictions, scored predictions, decisions, validation predictions, case membership and snapshot Parquet tables; full JSONL evidence; final Ratifier state and run configuration. Original data and previous phase artifacts were preserved. No detection-performance or journal-acceptance claim follows from this implementation verification.
'''
(docs/'phase3_summary.md').write_text(report)
files=[*Path('src/equidrift/replay').glob('*.py'),*Path('src/equidrift/models').glob('*.py'),*Path('src/equidrift/baselines').glob('*.py'),
       Path('src/equidrift/audit/leakage.py'),Path('config/replay.yaml'),Path('tests/test_phase3.py'),Path('scripts/run_phase3.py'),Path('scripts/run_phase3.sh'),Path('scripts/phase3_report.py'),
       docs/'phase3_replay.md',docs/'phase3_summary.md',*dest.glob('*'),out/'tests.xml',out/'controller_execution.csv']
freeze={'version':'phase3-v1.0','frozen_at_utc':datetime.now(timezone.utc).isoformat(),'exposure':'Previously viewed real log and synthetic correctness fixtures only; no held-out benchmark or tuning.',
        'configuration_sha256':checksum('config/replay.yaml'),'specification_sha256':checksum(docs/'phase3_replay.md')}
fp=docs/'replay_freeze.json'
if fp.exists():
    old=json.loads(fp.read_text());assert old['configuration_sha256']==freeze['configuration_sha256'] and old['specification_sha256']==freeze['specification_sha256'];freeze=old
fp.write_text(json.dumps(freeze,indent=2)+'\n');files.append(fp)
manifest={'phase':3,'tests_passed':len(tests),'new_tests':phase_tests,'prior_fingerprints_verified':prior_counts,
          'files':{str(p):checksum(p) for p in sorted(set(files)) if p.is_file()}}
(docs/'phase3_release_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(f'Phase 3 verified: {len(tests)} tests; {len(pred):,} predictions; all prior phase fingerprints intact.')

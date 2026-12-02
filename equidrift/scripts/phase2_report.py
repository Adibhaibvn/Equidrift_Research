"""Verify Phase 2 examples and freeze the declared method before benchmarking."""
from datetime import datetime,timezone
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import pandas as pd

from equidrift.data.ingest import checksum
from equidrift.method.records import RecordLog,digest,canonical
from equidrift.method.schema import MethodConfig


EXPECTED={
    'opposing_shift_changed_mix':'investigation_required',
    'opposing_shift_unchanged_mix':'investigation_required',
    'pure_mix':'composition_logged','pure_within':'investigation_required',
    'no_change':'no_material_signal',
    'new_and_disappearing_groups':'investigation_required',
    'sparse_group':'insufficient_evidence','near_zero_magnitude':'no_material_signal',
}


def main():
    out=Path('outputs/phase2');docs=Path('docs');config=MethodConfig.load('config/method.yaml')
    root=ET.parse(out/'tests.xml').getroot()
    cases=list(root.iter('testcase'))
    failed=[c for c in cases if c.find('failure') is not None or c.find('error') is not None]
    if failed:raise AssertionError('Tests failed')
    method_tests=[c for c in cases if 'test_phase2' in c.attrib.get('classname','')]
    examples=pd.read_csv(out/'method_examples.csv')
    assert examples.set_index('example').decision.to_dict()==EXPECTED
    assert not examples.executed_update.any()
    chain_count=0;entries=0
    for path in sorted((out/'examples').rglob('records.jsonl')):
        log=RecordLog(path);assert log.verify();chain_count+=1;entries+=len(log.entries)
    multi=json.loads((out/'multi_kpi_evidence.json').read_text())
    assert multi['decision']['protected_subgroup_signal']
    assert multi['decision']['status']=='investigation_required'
    # Preserve Phase 1 source/config/output history, not just its raw data counts.
    prior=json.loads((docs/'phase1_release_manifest.json').read_text())
    prior_changed=[p for p,h in prior['files'].items() if not Path(p).exists() or checksum(p)!=h]
    assert not prior_changed,prior_changed
    method_files=sorted(Path('src/equidrift/method').glob('*.py'))
    fingerprint={'configuration_sha256':checksum('config/method.yaml'),
                 'method_document_sha256':checksum(docs/'phase2_method.md'),
                 'source_sha256':{str(p):checksum(p) for p in method_files}}
    freeze_path=docs/'method_freeze.json'
    method_freeze={'version':config.version,'frozen_at_utc':datetime.now(timezone.utc).isoformat(),
                   'supplements_protocol':'v1.0','exposure':'Only constructed diagnostic examples, unit tests and the previously-viewed Phase 1 real-log contrast; no held-out benchmark or predictor-refit outcomes.',
                   'fingerprint':fingerprint,'amendments':[]}
    if freeze_path.exists():
        old=json.loads(freeze_path.read_text())
        if old['fingerprint']!=fingerprint:
            raise ValueError('Frozen method changed; create a versioned amendment before refreezing')
        method_freeze=old
    freeze_path.write_text(json.dumps(method_freeze,indent=2)+'\n')
    evidence_lines=[]
    for r in examples.to_dict('records'):
        csr='undefined' if pd.isna(r['csr']) else f"{r['csr']:.6g}"
        evidence_lines.append(f"| {r['example']} | {csr} | {r['csr_status']} | {r['decision']} | {r['material_subgroups']} |")
    real_path=out/'real_log_integration.json'
    real_note='The optional real-log integration artifact was not generated.'
    if real_path.exists():
        real=json.loads(real_path.read_text())
        groups=real['decision']['implicated_groups']
        real_note=f"The previously viewed Jan–May/June–November fixed-H60 contrast was passed through the new method as an integration check. It routes {', '.join(groups) or 'no groups'} to `{real['decision']['status']}`. OtherRare remains explicitly sparse. This uses already-examined descriptive data and is not an unseen benchmark or a historical weekly replay."
    summary=f'''**Phase 2 completed — corrected method and Ratifier, 4 November 2026**

Phase 2 implements the scientific method specified by the seven-day plan and the frozen Phase 1 protocol. The method is versioned as `{config.version}` and frozen in `docs/method_freeze.json` before any held-out benchmark. All {len(prior['files'])} Phase 1 fingerprinted files remain unchanged.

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
{chr(10).join(evidence_lines)}

In the review's changed-mix cancellation example, mix = −2 pp, within = 0 pp and interaction = +2 pp. The aggregate and signed within component cancel, yielding CSR=0; both 10 pp subgroup changes are preserved for investigation. With unchanged shares, CSR becomes undefined 0/0; the same subgroup evidence still survives. These exact examples demonstrate corrected behavior, not general detector performance.

The two-KPI check confirms that an outcome mix signal cannot suppress a rework subgroup change. New/disappearing groups are reported as unsupported overlap, and a sparse group is insufficient evidence rather than proof of no change. Low support and zero denominators are not filled with invented zeros.

{real_note}

**Method choices recorded before benchmarking**

The primary configuration enables outcome only, q={config.q}, minimum {config.min_group_n} cases per group per window and {config.min_window_n} per aggregate window, {100*config.material_effect:g} pp materiality, CSR threshold {config.csr_threshold}, {config.cooldown_days}-day dwell and {config.episode_inactivity_days}-day inactivity escalation. The seven declared groups plus aggregate form eight hypotheses. Optional rework joins the same flat KPI×group family. BH is per decision; sequential false-alarm behavior remains to be evaluated.

Candidate evidence uses challenger-minus-incumbent Brier loss, at least {config.validation_min_total_n} overall and {config.validation_min_group_n} cases in each required/supplied group, an interval-supported overall improvement of {config.min_overall_brier_gain:g} and a group non-degradation margin of {config.max_group_brier_degradation:g}. Evidence expires after {config.candidate_ttl_days} days. These are uncalibrated design settings for subsequent sensitivity analysis. Phase 2 validates supplied evidence contracts; Phase 3 must calculate losses/intervals and verify case-level separation from actual predictions.

Default candidates require human ratification. Actual and simulated reviews/execution acknowledgements remain distinct. No human participated in these examples. No predictor was trained or deployed. Acknowledgement APIs are integration hooks, not evidence that an external model changed.

Repeated alerts remain in one unresolved episode per adaptation target. Cooldown starts only on explicit execution acknowledgement. Deferred episodes are reconsidered. Inactivity escalates without erasing evidence. Reference re-anchoring requires a matching current KPI-specific composition decision and no unresolved episode; the archival baseline remains intact. An identical input returns its original recorded decision and does not duplicate the evidence record.

**Verification**

- {len(cases)} tests passed: {len(method_tests)} Phase 2 checks and {len(cases)-len(method_tests)} retained Phase 1 checks.
- One test verifies the decomposition identity across 1,000 randomized valid mixtures; these are arithmetic checks, not 1,000 drift-detection trials.
- Counterexamples, sparse/invalid data, timing, combined KPI families, validation rejection/uncertainty, ratification provenance, cooldown/reconsideration, reference protection, stale evidence, rollback matching, repeated calls, checkpoint resume and tamper detection are covered.
- A test regenerates all example artifacts in two fresh directories and requires byte-identical results.
- {chain_count} example evidence chains containing {entries} records were verified.
- The Phase 1 data/config/source/report release remains intact; no new dependency installation was needed.

Regenerate with `bash scripts/run_phase2.sh`. Numerical and complete evidence artifacts are under `outputs/phase2/`, including `method_examples.csv`, per-example JSONL/state files, `multi_kpi_evidence.json`, `real_log_integration.json`, and the test report. Definitions and limits are in `docs/phase2_method.md`; source/configuration/output fingerprints are in `docs/phase2_release_manifest.json`.

**What remains for Phase 3**

Implement the as-of clock, mature-label windows, per-case future-information checks, predictor fitting and past validation, saved out-of-time predictions, baseline controllers and their shared replay engine. Wire computed candidate evidence to the Ratifier and its executor acknowledgement. Connect fixed/rolling reference policies explicitly. Retain the unverified static trace-feature availability assumption from Phase 1 and test its sensitivity. Only then run the controlled performance benchmark in Phase 4.

Phase 2 establishes the specified arithmetic and state behavior. It does not yet estimate false-alarm rates, detection recall/delay, update benefit, actual human-review effectiveness, fairness, legal conformity or publication acceptance.
'''
    (docs/'phase2_summary.md').write_text(summary)
    files=[*method_files,Path('config/method.yaml'),Path('tests/test_phase2.py'),Path('tests/test_phase2_examples.py'),
           Path('scripts/run_phase2.sh'),Path('scripts/phase2_report.py'),docs/'phase2_method.md',docs/'phase2_summary.md',freeze_path,
           docs/'protocol_freeze.json',Path('requirements.lock.txt'),*out.rglob('*.json'),*out.rglob('*.jsonl'),*out.glob('*.csv'),out/'tests.xml']
    release={'version':config.version,'created_at_utc':datetime.now(timezone.utc).isoformat(),
             'status':'phase2_complete_method_behavior_verified_not_benchmarked','tests_passed':len(cases),
             'phase2_tests':len(method_tests),'prior_phase1_fingerprints_verified':len(prior['files']),
             'files':{str(p):checksum(p) for p in sorted(set(files)) if p.is_file()}}
    (docs/'phase2_release_manifest.json').write_text(json.dumps(release,indent=2)+'\n')
    print(f'Phase 2 verified: {len(cases)} tests passed; {chain_count} evidence chains; {len(prior["files"])} Phase 1 fingerprints unchanged.')


if __name__=='__main__':main()

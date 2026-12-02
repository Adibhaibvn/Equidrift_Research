"""Build and audit all Phase 5 exhibits, then freeze the evidence for writing."""
from pathlib import Path
from datetime import datetime,timezone
import argparse
import json
import os
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
import yaml
from equidrift.audit.leakage import audit_predictions,audit_split
from equidrift.data.ingest import checksum
from equidrift.method.records import RecordLog
from equidrift.reporting.tables import save,descriptive,extract_records,decomposition_intervals,offline_validation,prediction_tables,power_sample_counts
from equidrift.experiments.real_log import source
from equidrift.evaluation.power import required_per_arm


def markdown(frame):
    def fmt(x):return f'{x:.6g}' if isinstance(x,float) else str(x).replace('|','/')
    return '\n'.join(['| '+' | '.join(frame.columns)+' |','| '+' | '.join(['---']*len(frame.columns))+' |',
                      *['| '+' | '.join(fmt(x) for x in r)+' |' for r in frame.itertuples(index=False,name=None)]])


def audit_runs(runs,out):
    rows=[];gates=[]
    for r in runs:
        dest=out/'runs'/r['name'];p=pd.read_parquet(dest/'predictions.parquet')
        members=pd.read_parquet(dest/'memberships.parquet');d=pd.read_parquet(dest/'decisions.parquet')
        audit_predictions(p)
        assert members.label_mature_at.le(members.decision_at).all()
        for at,f in members.groupby('decision_at'):
            audit_split(f.loc[f.role.eq('train')],f.loc[f.role.eq('validation')],at)
        assert RecordLog(dest/'ratifier.jsonl').verify()
        assert d.loc[d.controller.eq('E'),'executed_update'].sum()==0 # review queue, no human study
        fits=pd.read_csv(dest/'fits.csv')
        if not fits.empty:
            inner=fits.loc[fits.role.eq('inner')]
            assert (pd.to_datetime(inner.train_end)+pd.Timedelta(days=r['replay']['horizon_days'])<=pd.to_datetime(inner.inner_validation_at)).all()
            final=fits.loc[fits.role.eq('final')].reset_index(drop=True)
            decisions=d.drop_duplicates('decision_at').sort_values('decision_at').reset_index(drop=True)
            assert len(final)==len(decisions)
            final['decision_at']=decisions.decision_at;final['candidate_id']=decisions.candidate_id
            final['run_id']=r['name']
            final.to_csv(dest/'model_fit_metadata.csv',index=False)
        for c,x in d.groupby('controller'):
            gates.append(dict(run_id=r['name'],controller=c,decisions=len(x),refits=int(x.executed_update.sum()),
                              review_required=int(x.status.eq('requires_human_review').sum()),
                              insufficient=int(x.status.eq('insufficient_evidence').sum()),
                              rejected=int(x.status.eq('candidate_rejected').sum()),
                              caveat='descriptive_not_budget_matched_gate_or_controller_comparison'))
        rows.append(dict(run_id=r['name'],prediction_rows=len(p),distinct_cases=p.case_id.nunique(),
                         split_rows=len(members),decisions=len(d),chain_verified=True,fit_records=len(fits),
                         warnings=int(fits.warnings.notna().sum()) if not fits.empty else 0,run_fingerprint=r['fingerprint']))
    before=pd.read_parquet('outputs/phase3/replay/predictions.parquet').sort_values(['controller','case_id']).reset_index(drop=True)
    after=pd.read_parquet(out/'runs/primary_frozen/predictions.parquet').sort_values(['controller','case_id']).reset_index(drop=True)
    pd.testing.assert_frame_equal(before,after,check_exact=True)
    save(rows,out/'run_audit.csv');save(gates,out/'gate_ablation.csv')
    return rows


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--tables-only',action='store_true');args=parser.parse_args()
    settings=yaml.safe_load(Path('config/phase5.yaml').read_text());out=Path('outputs/phase5');docs=Path('docs')
    runs=json.loads((out/'run_index.json').read_text());data=source()
    audits=audit_runs(runs,out);print('Chronology, exact Phase 3 replication and log chains verified.',flush=True)
    effects=descriptive(data,out);records=extract_records('primary_frozen',out)
    decomposition_intervals(data,records,out,settings);offline=offline_validation(records,out,settings)
    print('Descriptive, decomposition and offline validation tables completed.',flush=True)
    frames,common_n=prediction_tables([r['name'] for r in runs],out,settings)
    print('Prediction, recovery and uncertainty tables completed.',flush=True)
    # Complete per-decision and per-episode supplement for every sweep run.
    sensitivity=[];episodes=[]
    for run in runs:
        path=out/'runs'/run['name'];state=json.loads((path/'ratifier_state.json').read_text())
        for line in (path/'ratifier.jsonl').read_text().splitlines():
            payload=json.loads(line)['payload']
            if payload.get('event')!='decision':continue
            r=payload['result'];a=payload['analysis'];comp=a['decompositions']['outcome']
            sensitivity.append(dict(run_id=run['name'],at=r['at'],episode_id=r['episode_id'],status=r['status'],
                                    reason=';'.join(r['reasons']),protected=r['protected_subgroup_signal'],
                                    material_groups=';'.join(r['implicated_groups']),csr=comp['csr'],
                                    sample_issues=';'.join(a['issues']),reanchor_allowed=r['reanchor_allowed'],
                                    candidate_status=(r['candidate_assessment'] or {}).get('status')))
        episodes.append(dict(run_id=run['name'],episodes=state['episodes']))
    save(sensitivity,out/'all_sensitivity_dispositions.csv');(out/'all_episodes.json').write_text(json.dumps(episodes,indent=2)+'\n')
    if args.tables_only:return
    os.environ.setdefault('MPLCONFIGDIR',str(out/'matplotlib_config'))
    from equidrift.reporting.figures import make_figures
    make_figures(out)
    from equidrift.evaluation.power import planning_rows
    save(planning_rows(),out/'power_planning.csv')
    power_sample_counts(out,settings)
    power=pd.read_csv(out/'rolling_power_trials.csv');assert len(power)==320*27
    assert power.seed.nunique()==40 and power.seed.min()==202000 and power.seed.max()==202039
    assert not power.duplicated(['scenario','seed','effect','window_days','q','controller']).any()
    prior={}
    for phase in range(1,5):
        files=json.loads((docs/f'phase{phase}_release_manifest.json').read_text())['files']
        assert all(checksum(p)==h for p,h in files.items()),f'Frozen Phase {phase} changed'
        prior[str(phase)]=len(files)
    tests=list(ET.parse(out/'tests.xml').getroot().iter('testcase'))
    assert not any(t.find('failure') is not None or t.find('error') is not None for t in tests)
    pred=pd.read_csv(out/'prediction_summary.csv');main=pred.loc[pred.run_id.str.startswith('model_')&pred.cohort.eq('expanded')&pred.controller.isin(['B0','B1'])]
    main=main[['run_id','controller','n','brier','log_loss','macro_group_error','worst_group_brier']]
    dec=pd.read_csv(out/'ratifier_decisions.csv');disp=dec.status.value_counts().to_dict()
    primary=frames['primary_frozen'];mature=primary.loc[primary.controller.eq('B0')&primary.outcome.notna()]
    period=effects.loc[effects.horizon_days.eq(60)&effects.group.eq('__aggregate__')].iloc[0]
    ci=pd.read_csv(out/'paired_model_comparisons.csv');contrast=ci.loc[ci.group.eq('__aggregate__')&ci.metric.eq('brier_delta')&ci.resampling.eq('arrival_block_28d')]
    pow_summary=pd.read_csv(out/'rolling_power_summary.csv');power_main=pow_summary.loc[pow_summary.q.isin([.005,.05])&pow_summary.window_days.eq(45)&pow_summary.effect.eq(.05)&pow_summary.controller.eq('E')]
    (out/'integrity_audit.json').write_text(json.dumps(dict(version=settings['version'],tests_passed=len(tests),
        real_log_runs=len(runs),independent_power_stream_pairs=80,power_generated_streams=320,power_trial_rows=len(power),
        common_eligible_cases=common_n,exact_primary_replication=True,prior_fingerprints_verified=prior,
        static_trace_feature_assumption_unverified=True,run_audits=audits),indent=2)+'\n')
    summary=f'''# Phase 5 completed: real-log results and robustness

The planned real-log, predictor, uncertainty, sensitivity and rolling-power analyses are implemented and frozen for writing. These are exploratory follow-ups to the unsuccessful Phase 4 benchmark. They do not establish institutional policy changes, demographic fairness, safe automated deployment or journal acceptance.

## Implemented and executed

- **{len(runs)} real-log replays**: exact frozen Phase 3 replication; three separately past-tuned logistic model families; and targeted H/window/q/dwell/CSR/materiality, feature, reference, sample-guard and frozen-segmentation changes. Configurations and SHA256-linked run IDs are in `outputs/phase5/run_index.json`; source/data lock in `design_lock.json`.
- The primary replay scored **{len(mature):,} distinct future cases**. It retains **{primary.loc[primary.controller.eq('B0')&primary.outcome.isna(),'case_id'].nunique():,} unscored cases** with immature labels. Sweeps report both expanded cohorts and **{common_n:,} common eligible case IDs**, using original operational groups even under alternate segmentation. H45/H60/H75 endpoints remain distinct.
- Past-only C selection (.1/1/10) uses inner training labels mature at the inner holdout start. Final fits use the unchanged outer training cohort. All inner/final fit counts, selected C values and warnings are saved per run. Group effects are L2-regularized logistic coefficients; no hierarchical model is claimed.
- Complete per-decision Ratifier evidence, candidate intervals, episode histories and dispositions are preserved for all runs. Primary statuses: `{disp}`. E executed **zero** updates under queued review; no human review was performed. Uncertainty alternatives are offline diagnostics, not authorization to weaken the gates.
- Case and 7/28-day arrival-block paired intervals accompany future losses; Bonferroni group-family intervals are supplied for paired Brier differences. Fixed predictions are resampled without refitting. Reliability deciles, supported calibration slopes/intercepts, raw calibration errors, recovery at 1/2/3 pp cutoffs, exclusions, negative recoveries, eligible-subset and full-family AEG, and joint gap uncertainty are saved. Sparse calibration fits abstain explicitly.
- **320 generated rolling-power streams** (80 independent scenario/seed units, paired across four effect sizes) give **{len(power):,} detector/settings trials**. Forty seeds per scenario/effect were previously unused. Streams are paired across windows, q and controllers; independent seeds are the inferential unit. All misses and detection-by-time estimates remain in the results.

## Results that can enter the manuscript

The exploratory primary June contrast is **{period.positive_pre:.0f}/{period.n_pre:.0f} versus {period.positive_post:.0f}/{period.n_post:.0f}** accepted within 60 days: **{period.difference*100:.4f} pp**, pointwise Newcombe 95% CI **[{period.ci_low*100:.4f}, {period.ci_high*100:.4f}] pp**. This observational split does not identify a policy intervention (`period_group_effects.csv`).

Future prediction, including stale and scheduled models:

{markdown(main)}

Direct paired Brier comparison against scheduled pooled logistic (negative is lower loss), with 28-day-block intervals conditional on saved predictions:

{markdown(contrast[['comparison','n','estimate','ci_low','ci_high']])}

E rolling detection probability for a 5 pp increase, W45 and H60, at the Phase 4 selected E q=.005 and original q=.05:

{markdown(power_main[['scenario','q','streams','detections','misses','recall','ci_low','ci_high']])}

These operating probabilities are not adjusted to equal stream false-alarm rates; larger q also admits more false alarms. The original failed null calibration remains the relevant warning against interpreting a higher detection probability as a superior detector.

Literal Equation 5 still requires **{required_per_arm():.3f} observations per arm**, or **{required_per_arm()/87:.3f} aggregate collection-days** if the baseline already exists; this is not rolling detection latency. Finite baseline/current sample sizes, actual q/8 first-rank design thresholds, expected 30/45/60-day capacity and 60-day outcome delay are separated in `power_planning.csv`. The actual BH detector is simulated rather than equated with a universal q/G alpha.

The measured Phase 4 failure remains unchanged: all alarm detectors exceeded the intended 5% held-out null-stream budget; E demonstrated no predictive update benefit. The Phase 5 q sweeps and offline intervals are exploratory and do not repair that failure. A monitoring-system contribution must acknowledge these limits; claims of superior or reliably calibrated adaptation are unsupported.

## Verification and deliverables

**{len(tests)} tests passed.** All {prior['1']}/{prior['2']}/{prior['3']}/{prior['4']} Phase 1/2/3/4 fingerprinted files are unchanged. The primary replay reproduces Phase 3 probabilities exactly. Every replay passes prediction timing/uniqueness, training-validation disjointness, label maturity and log-chain checks. Nested tuning also passes maturity checks. These checks are conditional on unverified static trace-feature availability.

Run `bash scripts/run_phase5.sh` from the project directory. Matching completed runs resume; changed replay designs are rejected. Numerical tables, full evidence and seven numbered PNG/SVG exhibits are in `outputs/phase5/`; `exhibit_index.csv` links figures to shared data. `claim_evidence.csv` links bounded manuscript claims to output files and configuration. `docs/phase5_release_manifest.json` freezes source/configuration and numerical artifacts. Resampling intervals are exploratory; sparse groups, outcome latency and dependence assumptions remain limitations.

## Next: Phase 6

Write the journal-focused manuscript and supplement from the frozen results. Verify primary literature and current JTAER scope/theme; build the literature capability matrix; rewrite title/abstract, methods, results and limitations; populate the claim-evidence ledger; prepare bibliography, cover-letter and declaration drafts. Frame the contribution around transparent segment monitoring, preserved subgroup evidence and measured operating limits. Do not retain the original policy-detection, fairness or predictive-superiority claims without evidence. If reliable calibrated adaptation remains an essential objective, design and preregister a separate method revision with fresh development and held-out streams before claiming success; do not retune Phase 4 tests. Author endpoint interpretation, affiliations, contributions, funding, conflicts and data/ethics statements still require factual confirmation. Phase 7 then performs independent reproduction checks, manuscript rendering and release packaging.
'''
    (docs/'phase5_summary.md').write_text(summary)
    claims=[
        ('C5-01','Exploratory June H60 period contrast; no policy attribution','period_group_effects.csv','descriptive_June_exploratory'),
        ('C5-02','Future model losses and calibration; no blanket superiority claim','prediction_summary.csv;paired_model_comparisons.csv','model_*'),
        ('C5-03','Sparse group and uncertainty gates block real-log candidates','ratifier_decisions.csv;validation_evidence.csv;offline_validation_uncertainty.csv','primary_frozen'),
        ('C5-04','Recovery may be negative; eligibility and AEG are descriptive','recovery.csv;adaptation_gap.csv;adaptation_gap_intervals.csv','primary_frozen;model_*'),
        ('C5-05','Rolling subgroup power depends on window, effect, share and q','rolling_power_summary.csv;paired_power_contrasts.csv;power_planning.csv','power_streams/*'),
        ('C5-06','All requested targeted sensitivities preserve complete evidence','all_sensitivity_dispositions.csv;gate_ablation.csv;prediction_summary.csv;paired_adjustment_comparisons.csv','run_index.json'),
        ('C4-preserved','Original held-out false-alarm calibration failure remains','../phase4/null_summary.csv;../phase4/paired_predictive_contrasts.csv','Phase4-heldout')]
    save([dict(claim_id=i,bounded_claim=c,output_files=f,run_id=r,configuration='config/phase5.yaml;run_index.json',
               design_fingerprint=json.loads((out/'design_lock.json').read_text())['fingerprint']) for i,c,f,r in claims],out/'claim_evidence.csv')
    files=[Path('config/phase5.yaml'),docs/'phase5_protocol.md',docs/'phase5_summary.md',docs/'phase5_internal_validation.md',Path('tests/test_phase5.py'),
           Path('scripts/run_phase5.py'),Path('scripts/run_phase5.sh'),Path('scripts/phase5_report.py'),
           Path('src/equidrift/experiments/real_log.py'),Path('src/equidrift/experiments/sensitivity.py'),
           *Path('src/equidrift/reporting').glob('*.py'),
           *[Path('src/equidrift/evaluation')/n for n in ['prediction.py','calibration.py','power.py']],
           *[p for p in out.rglob('*') if p.is_file() and 'matplotlib_config' not in p.parts]]
    manifest=dict(version=settings['version'],frozen_at_utc=datetime.now(timezone.utc).isoformat(),tests_passed=len(tests),prior_verified=prior,
                  files={str(p):checksum(p) for p in sorted(set(files))})
    (docs/'phase5_release_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(f"Phase 5 frozen: {len(runs)} replays, {len(power)} power trials, {len(tests)} passing tests.",flush=True)


if __name__=='__main__':main()

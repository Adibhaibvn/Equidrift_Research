"""Summarize all frozen held-out trials, including misses and calibration failures."""
import json,os
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
from equidrift.data.ingest import checksum
from equidrift.evaluation.uncertainty import wilson,paired_interval
from equidrift.experiments.benchmark import verify_lock
from equidrift.method.records import RecordLog


def markdown(frame):
    f=frame.fillna('')
    def fmt(x):return f'{x:.4g}' if isinstance(x,float) else str(x).replace('|','/')
    return '\n'.join(['| '+' | '.join(f.columns)+' |','| '+' | '.join(['---']*len(f.columns))+' |',
                      *['| '+' | '.join(fmt(x) for x in row)+' |' for row in f.itertuples(index=False,name=None)]])


def main():
    out=Path('outputs/phase4');docs=Path('docs');lock=verify_lock()
    monitor=pd.read_csv(out/'heldout_monitoring_metrics.csv');predict=pd.read_csv(out/'heldout_predictive_metrics.csv')
    index=pd.read_csv(out/'heldout_stream_index.csv')
    assert len(index)==1120 and not index.duplicated(['scenario','seed']).any()
    assert len(monitor)==1120*9 and not monitor.duplicated(['scenario','seed','controller']).any()
    assert len(predict)==160*9 and not predict.duplicated(['scenario','seed','controller']).any()
    assert index.groupby('scenario').size().to_dict()=={'S0':400,**{f'S{i}':100 for i in range(1,8)},'S8':20}
    assert predict.groupby('scenario').seed.nunique().eq(20).all()
    for row in predict[['scenario','seed']].drop_duplicates().itertuples(index=False):
        p=json.loads((out/'predictive'/row.scenario/str(row.seed)/'metrics.json').read_text())
        assert p['fingerprint']==index.loc[index.scenario.eq(row.scenario)&index.seed.eq(row.seed),'fingerprint'].iloc[0]
        assert RecordLog(out/'predictive'/row.scenario/str(row.seed)/'ratifier.jsonl').verify()
    suites=list(ET.parse(out/'tests.xml').getroot().iter('testcase'))
    assert not any(t.find('failure') is not None or t.find('error') is not None for t in suites)
    prior={}
    for phase in (1,2,3):
        m=json.loads((docs/f'phase{phase}_release_manifest.json').read_text())
        assert all(checksum(p)==h for p,h in m['files'].items())
        prior[str(phase)]=len(m['files'])
    null=[];detection=[]
    for name,f in monitor[monitor.scenario.eq('S0')].groupby('controller'):
        lo,hi=wilson(int(f.stream_any_alarm.sum()),len(f))
        null.append({'controller':name,'streams':len(f),'any_alarm_probability':f.stream_any_alarm.mean(),
                     'ci95_low':lo,'ci95_high':hi,'alarms_per_100_decisions':f.alarms_per_100_decisions.mean(),
                     'mean_proposals':f.proposals.mean(),'heldout_point_above_5pct':bool(f.stream_any_alarm.mean()>.05)})
    for (scenario,name),f in monitor.groupby(['scenario','controller']):
        vals=f.group_recall.dropna()
        mean,lo,hi=paired_interval(vals.to_numpy())
        interval_method='seed_cluster_percentile_bootstrap'
        if len(vals) and f.truth_group_episodes.eq(1).all():
            lo,hi=wilson(int(f.detected_group_episodes.sum()),len(f))
            interval_method='Wilson_for_one_binary_episode_per_stream'
        detection.append({'scenario':scenario,'controller':name,'streams':len(f),'retained_group_recall':mean,
                          'ci95_low':lo,'ci95_high':hi,'recall_interval_method':interval_method,'global_event_recall':f.global_event_detected.mean(),
                          'mean_missed_group_episodes':f.missed_group_episodes.mean(),
                          'detection_by_90_days':f.detected_by_90_days.mean(),
                          'mean_stream_detected_only_median_delay':f.median_delay_detected_only.mean(),
                          'mean_raw_group_recall':f.raw_group_recall.mean(),
                          'mean_proposals':f.proposals.mean(),'mean_suppressions':f.suppressed.mean(),
                          'conditional_localization_precision_given_alerts':f.localization_precision.mean()})
    null=pd.DataFrame(null);detection=pd.DataFrame(detection)
    null.to_csv(out/'null_summary.csv',index=False);detection.to_csv(out/'detection_summary.csv',index=False)
    contrasts=[]
    for scenario,f in monitor[monitor.scenario.isin(['S2','S3','S4','S5','S6','S8'])].groupby('scenario'):
        pivot=f.pivot(index='seed',columns='controller',values='group_recall')
        for other in ['B3','B4','B6']:
            mean,lo,hi=paired_interval((pivot.E-pivot[other]).to_numpy())
            contrasts.append({'scenario':scenario,'contrast':f'E minus {other}','metric':'retained_group_recall','streams':len(pivot),'difference':mean,'ci95_low':lo,'ci95_high':hi})
    pd.DataFrame(contrasts).to_csv(out/'paired_detection_contrasts.csv',index=False)
    pred_summary=predict.groupby(['scenario','controller']).agg(streams=('seed','nunique'),brier=('brier','mean'),post_onset_brier=('post_onset_brier','mean'),
                             log_loss=('log_loss','mean'),macro_group_calibration_error=('macro_group_calibration_error','mean'),
                             worst_group_brier_change_vs_B0=('worst_group_brier_change_vs_B0','mean'),mean_executed_updates=('executed_updates','mean'),
                             mean_review_required_decisions=('review_required_decisions','mean')).reset_index()
    pred_summary.to_csv(out/'predictive_summary.csv',index=False)
    pred_contrasts=[]
    for scenario,f in predict.groupby('scenario'):
        pivot=f.pivot(index='seed',columns='controller',values='brier')
        for name in pivot.columns:
            mean,lo,hi=paired_interval((pivot[name]-pivot.B0).to_numpy())
            pred_contrasts.append({'scenario':scenario,'controller':name,'streams':len(pivot),'brier_difference_vs_B0':mean,'ci95_low':lo,'ci95_high':hi})
    pred_contrasts=pd.DataFrame(pred_contrasts);pred_contrasts.to_csv(out/'paired_predictive_contrasts.csv',index=False)
    os.environ['MPLCONFIGDIR']=str((out/'matplotlib_config').resolve())
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,2,figsize=(13,4.6),layout='constrained')
    detectors=['B2','B3','B4','B5','B6','B7','E'];n=null.set_index('controller').loc[detectors]
    values=n.any_alarm_probability.to_numpy()*100
    axes[0].errorbar(np.arange(len(n)),values,yerr=np.maximum(0,np.vstack([values-n.ci95_low.to_numpy()*100,n.ci95_high.to_numpy()*100-values])),fmt='o',capsize=4,color='#215b85')
    axes[0].axhline(5,color='#ba5a22',linestyle='--',label='Development target: 5%')
    axes[0].set(xticks=np.arange(len(n)),xticklabels=detectors,ylabel='Streams with any alarm (%)',title='Held-out stationary null (400 streams)');axes[0].legend()
    axes[0].set_ylim(0,max(20,float(n.ci95_high.max()*100)+2))
    for offset,(scenario,color) in enumerate([('S2','#277f8e'),('S4','#b85a2c'),('S5','#6c5791')]):
        d=detection[(detection.scenario==scenario)&detection.controller.isin(['B3','B4','B6','E'])].set_index('controller').loc[['B3','B4','B6','E']]
        x=np.arange(4)+(offset-1)*.18;y=d.retained_group_recall.to_numpy()*100
        axes[1].errorbar(x,y,yerr=np.maximum(0,np.vstack([y-d.ci95_low.to_numpy()*100,d.ci95_high.to_numpy()*100-y])),fmt='o',capsize=3,label=scenario,color=color)
    axes[1].set(xticks=np.arange(4),xticklabels=['B3','B4','B6','E'],ylim=(-3,103),ylabel='Retained affected-group recall (%)',title='Known conditional, cancellation and rare-group shifts');axes[1].legend()
    fig.savefig(out/'benchmark_overview.png',dpi=180);fig.savefig(out/'benchmark_overview.svg');plt.close(fig)
    focus=detection[(detection.controller.isin(['B3','B4','B6','E']))&detection.scenario.isin(['S2','S3','S4','S5','S6'])]
    pivot=focus.pivot(index='scenario',columns='controller',values='retained_group_recall').reset_index()
    subset=pred_contrasts[pred_contrasts.controller.eq('E')]
    above=null[null.controller.isin(detectors)&null.heldout_point_above_5pct].controller.tolist()
    zero_E=bool(predict[predict.controller.eq('E')].executed_updates.eq(0).all())
    selection=pd.DataFrame(lock['selection'].values())[['controller','q','material_effect','cusum_threshold','null_alarm_probability','budget_met']]
    text=f'''**Phase 4 completed — controlled, calibrated and held-out evaluation**

The study ran **1,100 core held-out monitoring streams** (400 null, 100 per S1–S7), **20 supplementary S8 streams**, and **160 full predictive replays** (20 per S0–S7), paired across nine controllers. Every predictive stream's fingerprint matches its monitoring counterpart. Replications are independent generated streams, not overlapping windows. No real human reviews or policy interventions were performed.

The exact generators, seed domains, metric definitions, calibration amendment and scope limits are in `docs/phase4_protocol.md`. Main per-stream outputs and event/alert histories remain under `outputs/phase4/monitoring/`; predictive case-level probabilities, training/validation memberships and Ratifier records remain under `outputs/phase4/predictive/`.

**Development calibration and frozen settings**

The initial q grid failed the empirical 5% stream budget for several detectors. That attempt, its configuration and its lock are preserved under `calibration_attempt1/`. Amendment v1.1 expanded to 16 distinct candidates before held-out generation, retaining the same development streams. Final settings were locked before testing and were not changed afterward. The null development sample is only 20 streams: meeting its point-rate constraint does not certify a true 5% error bound.

{markdown(selection)}

Material effects are proportions (.01=1 pp); q values are per-decision testing levels. CUSUM threshold matters only for B7. B0/B1 are maintenance references, not detectors. Baselines and E can still have different measured held-out alarm budgets.

**Held-out stationary null: 400 independent streams**

{markdown(null)}

Controllers with a held-out point estimate above the 5% target: **{', '.join(above) or 'none'}**. Wilson intervals are shown; a point estimate alone is not a certification of success/failure of the population bound. No retuning was performed to make this table favorable. Scheduled proposals are distinct from false alarms. E's raw alarm and subsequent candidate/investigation decisions must be interpreted separately.

**Retained subgroup evidence**

Values below are mean affected-group episode recall over 100 independent streams per scenario. B3 is subgroup monitoring; B4 adds cooldown; B6 is the documented original G1 approximation; E is the corrected routing method. Single-episode binary recall uses Wilson intervals (avoiding a zero-width percentile interval at zero detections); multi-episode recall uses seed-cluster bootstrap intervals. The reporting rule, misses, raw-versus-retained evidence, detection-by-90 days and detected-only delay summaries are in `detection_summary.csv`. Aggregate detectors do not identify groups; their global-event coverage is reported separately.

{markdown(pivot)}

S2 is one conditional group change; S3 combines mix/conditional change; S4 has opposing group changes with zero expected aggregate movement; S5 changes a 2.9% group; S6 is gradual/recurring. Detection matching includes the 60-day label delay and retains all missed episodes. Delays conditional on detection must not be used alone to claim low latency. Paired E−B3/B4/B6 uncertainty is saved in `paired_detection_contrasts.csv`. If E and B3/B4 coincide, that is shared subgroup evidence, not superiority of the complete framework.

S1 is a genuine composition shift, not a false distribution alarm. Its refit proposals are reported without assuming every mix-driven predictor update is inappropriate. S7 changes event delay while preserving the H60 target; its alarms expose monitoring sensitivity. S8 holds the finer feature/outcome mechanism fixed while changing within-group amount mix: a within-group signal still does not establish an institutional policy change.

**Predictive sub-study and gate limitations**

Each scenario uses 20 paired held-out streams with the unchanged Phase 3 learner and temporal replay. Per-controller calibrated detector settings are injected through a tested controller adapter; individual-controller equivalence tests verify the adapter. The predictor experiment uses explicit `simulate_passed` ratification, which can acknowledge an update only if the Phase 2 candidate contract passes. It is not actual human participation.

All E streams had zero simulated executed updates: **{zero_E}**. Conservative group intervals, non-degradation guards and small-group support can make E behave like a frozen predictor. This is a limitation of the current operating design, not evidence that zero updates is optimal. Candidate-validation failures and review burden are retained in the per-stream records. The experiment does not establish that the four gates independently cause performance gains.

The paired E−B0 Brier differences below use seed-level bootstrap intervals. Negative differences improve loss. Full B0–B7/E results, log loss, macro group calibration, worst-group changes and update counts are in `predictive_summary.csv` and `paired_predictive_contrasts.csv`.

{markdown(subset)}

A pooled model may legitimately benefit from refitting after pure mix change because it is misspecified for heterogeneous groups. Therefore this experiment must not be used to repeat the draft's blanket claim that composition-driven updates are necessarily false adaptations. Internal reused rolling validation and temporal dependence also prevent interpreting the conservative intervals as a universal adaptive non-degradation guarantee.

**Reproducibility and limitations**

{len(suites)} tests passed. New checks cover all generators, reproducible development branches, causal prefix/as-of agreement, future-event perturbation, cancellation algebra, matching with misses/maturity, paired uncertainty, disjoint seed domains and calibrated-controller equivalence. Prior Phase 1/2/3 fingerprinted artifacts remain unchanged ({prior}). Held-out settings/code locks are verified. The study is a generated-data experiment with one main effect size and group-share profile, not exhaustive generalization across lending institutions or fairness contexts. Predictive replication is 20 per scenario, not 100, and the pilot-based scope refinement was declared before held-out exposure.

**Next: Phase 5**

Apply the frozen settings to the real log; compare predictor strategies and sample guards; report group-level calibration and negative recovery; run targeted horizon, window, threshold, group-definition, effect-size and reference sensitivities. Treat any changes motivated by these held-out findings as declared amendments or exploratory follow-up, never as a replacement of this benchmark. Expand development calibration or change validation conservatism only with fresh reserved test evidence. Then freeze the final empirical outputs for manuscript writing.
'''
    (docs/'phase4_summary.md').write_text(text)
    (out/'integrity_audit.json').write_text(json.dumps({'core_streams':1100,'supplementary_streams':20,'predictive_streams':160,
        'monitoring_metric_rows':len(monitor),'predictive_metric_rows':len(predict),'predictive_evidence_chains_verified':160,
        'paired_stream_fingerprints_match':True,'prior_release_fingerprints_verified':prior,
        'tests_passed':len(suites),'heldout_settings_not_retuned':True},indent=2)+'\n')
    files=[Path('config/benchmark.yaml'),docs/'phase4_protocol.md',docs/'phase4_summary.md',Path('scripts/phase4_pilot.py'),Path('scripts/phase4_report.py'),Path('scripts/run_phase4.sh'),Path('tests/test_phase4.py'),
           *Path('src/equidrift/simulation').glob('*.py'),*Path('src/equidrift/experiments').glob('*.py'),*Path('src/equidrift/evaluation').glob('*.py'),
           *out.rglob('*.json'),*out.rglob('*.jsonl'),*out.rglob('*.csv'),*out.rglob('*.parquet'),out/'tests.xml',out/'benchmark_overview.png',out/'benchmark_overview.svg']
    manifest={'version':'phase4-v1.1','tests_passed':len(suites),'core_monitoring_streams':1100,'supplementary_streams':20,'predictive_streams':160,'prior_fingerprints':prior,
              'files':{str(p):checksum(p) for p in sorted(set(files)) if p.is_file()}}
    (docs/'phase4_release_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(null.to_string(index=False));print(pivot.to_string(index=False));print('Phase 4 artifacts verified and reported.')


if __name__=='__main__':main()

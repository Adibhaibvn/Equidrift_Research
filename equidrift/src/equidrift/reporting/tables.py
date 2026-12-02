"""Phase 5 CSV exhibits. Every estimate retains its denominator and run ID."""
from dataclasses import replace
from pathlib import Path
import json
import numpy as np
import pandas as pd
from equidrift.evaluation.prediction import metrics,paired_summary,recovery_table,resample_means,gap_intervals
from equidrift.evaluation.calibration import reliability,calibration_fit
from equidrift.evaluation.uncertainty import wilson
from equidrift.method.tests import binary_test
from equidrift.method.schema import BinaryCounts,MethodConfig
from equidrift.method.validation import Candidate,LossEvidence,assess_candidate


def save(rows,path):
    frame=rows if isinstance(rows,pd.DataFrame) else pd.DataFrame(rows)
    frame.to_csv(path,index=False);return frame


def descriptive(data,out):
    rows=[]
    for horizon in [45,60,75]:
        f=data.snapshot(data.end,horizon)
        f=f.loc[f.arrival.lt(pd.Timestamp('2016-12-01',tz='UTC'))]
        for group,x in [('__aggregate__',f),*list(f.groupby('group'))]:
            r=x.loc[x.arrival.lt(pd.Timestamp('2016-06-01',tz='UTC'))]
            c=x.loc[x.arrival.ge(pd.Timestamp('2016-06-01',tz='UTC'))]
            a=BinaryCounts(len(r),int(r.outcome.sum()));b=BinaryCounts(len(c),int(c.outcome.sum()))
            s=binary_test('outcome',group,a,b,1)
            rl,rh=wilson(a.positive,a.n);cl,ch=wilson(b.positive,b.n)
            rows.append(dict(run_id='descriptive_June_exploratory',horizon_days=horizon,group=group,
                             n_pre=a.n,positive_pre=a.positive,rate_pre=a.rate,pre_low=rl,pre_high=rh,
                             n_post=b.n,positive_post=b.positive,rate_post=b.rate,post_low=cl,post_high=ch,
                             difference=s.effect,ci_low=s.ci_low,ci_high=s.ci_high,p_unadjusted=s.p_raw,
                             multiplicity='pointwise_exploratory_no_causal_claim'))
    return save(rows,out/'period_group_effects.csv')


def extract_records(run,out):
    path=Path('outputs/phase5/runs')/run
    records=[json.loads(line)['payload'] for line in (path/'ratifier.jsonl').read_text().splitlines()]
    records=[r for r in records if r.get('event')=='decision']
    decisions=[];signals=[];components=[];validation=[]
    for r in records:
        d=r['result'];a=r['analysis'];candidate=r.get('candidate')
        decisions.append(dict(run_id=run,at=d['at'],episode_id=d['episode_id'],status=d['status'],
                              reasons=';'.join(d['reasons']),protected_subgroup_signal=d['protected_subgroup_signal'],
                              implicated_groups=';'.join(d['implicated_groups']),reanchor_allowed=d['reanchor_allowed'],
                              assessment=(d['candidate_assessment'] or {}).get('status'),
                              candidate_id=(candidate or {}).get('candidate_id')))
        signals.extend(dict(run_id=run,at=d['at'],**s) for s in a['signals'])
        components.extend(dict(run_id=run,at=d['at'],**v) for v in a['decompositions'].values())
        if candidate:
            for g,v in [('__aggregate__',candidate['overall']),*candidate['groups'].items()]:
                validation.append(dict(run_id=run,at=d['at'],group=g,**v,interval_method=candidate['interval_method']))
    for name,rows in [('ratifier_decisions',decisions),('group_signals',signals),('decomposition',components),('validation_evidence',validation)]:
        save(rows,out/f'{name}.csv')
    state=json.loads((path/'ratifier_state.json').read_text())
    (out/'episodes_complete.json').write_text(json.dumps(state['episodes'],indent=2)+'\n')
    d=pd.DataFrame(decisions);eps=[]
    for e,x in d.dropna(subset=['episode_id']).groupby('episode_id'):
        eps.append(dict(episode_id=e,first_observed=x['at'].min(),last_observed=x['at'].max(),decisions=len(x),
                        review_required=int(x.status.eq('requires_human_review').sum()),
                        last_status=x.iloc[-1].status,groups=';'.join(sorted(set(';'.join(x.implicated_groups).split(';'))-{''}))))
    save(eps,out/'episode_dispositions.csv')
    return records


def _component_draws(frame,start,end,groups,repeats,rng,block_days=None):
    f=frame.loc[frame.arrival.ge(pd.Timestamp(start))&frame.arrival.lt(pd.Timestamp(end))].copy()
    code=pd.Categorical(f.group,categories=groups).codes*2+f.outcome.to_numpy(int)
    if block_days:
        blocks=pd.DatetimeIndex(f.arrival).as_unit('ns').asi8//(86400*10**9*block_days)
        _,index=np.unique(blocks,return_inverse=True);counts=np.zeros((len(np.unique(blocks)),len(groups)*2))
        np.add.at(counts,(index,code),1)
        draw=rng.integers(0,len(counts),(repeats,len(counts)));cells=counts[draw].sum(axis=1)
    else:
        cells0=np.bincount(code,minlength=len(groups)*2)
        cells=rng.multinomial(len(f),cells0/len(f),size=repeats)
    n=cells[:,::2]+cells[:,1::2];y=cells[:,1::2]
    return n,y


def decomposition_intervals(data,records,out,settings):
    frame=data.snapshot(data.end,60);rows=[]
    for record in records:
        r,c=record['analysis']['evidence']['outcome'];groups=sorted(set(r['groups'])|set(c['groups']))
        for block in [None,7]:
            rng=np.random.default_rng(settings['seed'])
            n0,y0=_component_draws(frame,r['start'],r['end'],groups,settings['bootstrap_repeats'],rng,block)
            n1,y1=_component_draws(frame,c['start'],c['end'],groups,settings['bootstrap_repeats'],rng,block)
            ok=((n0>0)&(n1>0)).all(axis=1)
            n0,y0,n1,y1=n0[ok],y0[ok],n1[ok],y1[ok]
            if len(n0):
                w0=n0/n0.sum(axis=1)[:,None];w1=n1/n1.sum(axis=1)[:,None];p0=y0/n0;p1=y1/n1
                mix=((w1-w0)*p0).sum(axis=1);within=(w0*(p1-p0)).sum(axis=1)
                interaction=((w1-w0)*(p1-p0)).sum(axis=1);total=y1.sum(axis=1)/n1.sum(axis=1)-y0.sum(axis=1)/n0.sum(axis=1)
                mag=abs(mix)+abs(within)+abs(interaction)
                csr=np.divide(abs(within),mag,out=np.full(len(mag),np.nan),where=mag>1e-6)
                distributions=dict(total=total,mix=mix,within=within,interaction=interaction,csr=csr)
            else:distributions={k:np.array([]) for k in ('total','mix','within','interaction','csr')}
            point=record['analysis']['decompositions']['outcome']
            for key,vals in distributions.items():
                vals=vals[np.isfinite(vals)]
                # Do not manufacture intervals for undefined point decompositions.
                supported=point[key] is not None and len(vals)>=.8*settings['bootstrap_repeats']
                rows.append(dict(run_id='primary_frozen',at=record['result']['at'],component=key,estimate=point[key],
                                 ci_low=np.quantile(vals,.025) if supported else None,ci_high=np.quantile(vals,.975) if supported else None,
                                 valid_draws=len(vals),total_draws=settings['bootstrap_repeats'],
                                 status='pointwise_interval' if supported else 'unsupported_overlap_or_resample_support',
                                 resampling='case' if block is None else 'arrival_block_7d'))
    return save(rows,out/'decomposition_uncertainty.csv')


def offline_validation(records,out,settings):
    f=pd.read_parquet('outputs/phase5/runs/primary_frozen/validation_predictions.parquet')
    f=f.loc[f.controller.eq('E')];rows=[];method=MethodConfig.load('config/method.yaml')
    for r in records:
        raw=r.get('candidate')
        if not raw:continue
        base=Candidate(**{**raw,**{k:pd.Timestamp(raw[k]).to_pydatetime() for k in ('train_end','validation_start','validation_end','validated_at')},'overall':LossEvidence(**raw['overall']),
                          'groups':{g:LossEvidence(**v) for g,v in raw['groups'].items()}})
        at=pd.Timestamp(r['result']['at']);x=f.loc[f.decision_at.eq(at)]
        active={g for w in r['analysis']['evidence']['outcome'] for g,v in w['groups'].items() if v['n']>0}
        for block in [None,7]:
            estimates={}
            for g,z in [('__aggregate__',x),*list(x.groupby('group'))]:
                draw=resample_means(z.loss_difference,z.arrival,settings['bootstrap_repeats'],settings['seed'],block)[:,0]
                alpha=.05 if g=='__aggregate__' else .05/len(base.groups)
                point=float(z.loss_difference.mean())
                estimates[g]=LossEvidence(len(z),point,min(point,float(np.quantile(draw,alpha/2))),max(point,float(np.quantile(draw,1-alpha/2))))
            candidate=replace(base,overall=estimates.pop('__aggregate__'),groups=estimates,
                              interval_method='exploratory_paired_bootstrap_'+('case' if block is None else 'block7'),simultaneous_group_intervals=True)
            assessment=assess_candidate(candidate,at.to_pydatetime(),active,base.incumbent_id,method)
            for g,v in [('__aggregate__',candidate.overall),*candidate.groups.items()]:
                rows.append(dict(at=at,group=g,n=v.n,delta=v.delta,ci_low=v.ci_low,ci_high=v.ci_high,
                                 original_status=assess_candidate(base,at.to_pydatetime(),active,base.incumbent_id,method).status,
                                 exploratory_status=assessment.status,reasons=';'.join(assessment.reasons),
                                 resampling='case' if block is None else 'arrival_block_7d',used_for_execution=False))
    return save(rows,out/'offline_validation_uncertainty.csv')


def prediction_tables(run_names,out,settings):
    frames={run:pd.read_parquet(Path('outputs/phase5/runs')/run/'performance_predictions.parquet') for run in run_names}
    common=set.intersection(*[set(f.loc[f.controller.eq('B0')&f.outcome.notna(),'case_id']) for run,f in frames.items() if run not in ['primary_frozen'] and not run.startswith('model_')])
    save(sorted(common),out/'common_case_ids.csv')
    summaries=[];group_rows=[];paired=[];recoveries=[];gaps=[];gap_cis=[];curves=[];slopes=[]
    for run,frame in frames.items():
        for cohort in ['expanded','common']:
            f=frame if cohort=='expanded' else frame.loc[frame.case_id.isin(common)]
            for controller,x in f.groupby('controller'):
                summaries.append(dict(run_id=run,cohort=cohort,controller=controller,**metrics(x)))
                for g,z in x.dropna(subset=['outcome']).groupby('group'):
                    group_rows.append(dict(run_id=run,cohort=cohort,controller=controller,group=g,**metrics(z)))
        # Full uncertainty/recovery exhibits for frozen primary and nested-tuned models.
        if run!='primary_frozen' and not run.startswith('model_'):continue
        f=frame.dropna(subset=['outcome']);stale=f.loc[f.controller.eq('B0')]
        for controller,x in f.groupby('controller'):
            for g,z in [('__aggregate__',x),*list(x.groupby('group'))]:
                curves.extend(dict(run_id=run,controller=controller,group=g,**v) for v in reliability(z))
                slopes.append(dict(run_id=run,controller=controller,group=g,**calibration_fit(z)))
            if controller=='B0':continue
            rs,gs=recovery_table(x,stale,settings['recovery_cutoffs'],settings['bootstrap_repeats'],settings['seed'])
            recoveries.extend(dict(run_id=run,controller=controller,**v) for v in rs)
            gaps.extend(dict(run_id=run,controller=controller,**v) for v in gs)
            for block in [None,28]:
                gap_cis.extend(dict(run_id=run,controller=controller,**v) for v in gap_intervals(
                    x,stale,settings['recovery_cutoffs'],settings['bootstrap_repeats'],settings['seed'],block))
            for block in [None,*settings['block_days']]:
                for g,z in [('__aggregate__',x),*list(x.groupby('group'))]:
                    baseline=stale if g=='__aggregate__' else stale.loc[stale.group.eq(g)]
                    for v in paired_summary(z,baseline,settings['bootstrap_repeats'],settings['seed'],block):
                        paired.append(dict(run_id=run,controller=controller,group=g,family='pointwise',**v))
                    if g!='__aggregate__':
                        v=paired_summary(z,baseline,settings['bootstrap_repeats'],settings['seed'],block,.05/x.group.nunique())[0]
                        paired.append(dict(run_id=run,controller=controller,group=g,family='Bonferroni_groups_within_controller',**v))
    for name,rows in [('prediction_summary',summaries),('group_performance',group_rows),('paired_prediction_intervals',paired),
                       ('recovery',recoveries),('adaptation_gap',gaps),('adaptation_gap_intervals',gap_cis),('reliability',curves),('calibration_slopes',slopes)]:
        save(rows,out/f'{name}.csv')
    cross=[]
    pooled=frames['model_pooled'].dropna(subset=['outcome']);pooled=pooled.loc[pooled.controller.eq('B1')]
    for kind in ['group_effects','group_interactions']:
        f=frames['model_'+kind].dropna(subset=['outcome']);f=f.loc[f.controller.eq('B1')]
        for block in [None,7,28]:
            for g,x in [('__aggregate__',f),*list(f.groupby('group'))]:
                baseline=pooled if g=='__aggregate__' else pooled.loc[pooled.group.eq(g)]
                cross.extend(dict(run_id='model_'+kind,comparison=f'{kind}_B1_minus_pooled_B1',group=g,**v)
                             for v in paired_summary(x,baseline,settings['bootstrap_repeats'],settings['seed'],block))
    save(cross,out/'paired_model_comparisons.csv')
    adjustment=[]
    for controller in ['B0','B1']:
        x=frames['amount_type_adjusted'];x=x.loc[x.controller.eq(controller)&x.outcome.notna()]
        b=frames['feature_policy_group_only_assumption'];b=b.loc[b.controller.eq(controller)&b.outcome.notna()]
        for block in [None,7,28]:
            for g,z in [('__aggregate__',x),*list(x.groupby('group'))]:
                baseline=b if g=='__aggregate__' else b.loc[b.group.eq(g)]
                adjustment.extend(dict(comparison='amount_type_adjusted_minus_group_only',controller=controller,group=g,**v)
                                  for v in paired_summary(z,baseline,settings['bootstrap_repeats'],settings['seed'],block))
    save(adjustment,out/'paired_adjustment_comparisons.csv')
    return frames,len(common)


def power_sample_counts(out,settings):
    """Actual group denominators; group counts are unchanged across effect sizes."""
    from equidrift.simulation.generator import generate
    from equidrift.experiments.monitor import PrefixWindows
    from equidrift.replay.clock import ReplayConfig
    from equidrift.replay.windows import bounds
    import yaml
    config=yaml.safe_load(Path('config/benchmark.yaml').read_text());rows=[]
    for scenario in settings['power_scenarios']:
        group='Unspecified' if scenario=='S2' else 'Leisure'
        for seed in range(*settings['power_seeds']):
            stream=generate(scenario,seed,config);p=PrefixWindows(stream,60);origin=pd.Timestamp(stream.truth['origin'])
            for window in settings['power_windows']:
                cfg=ReplayConfig(window_days=window);at=origin+pd.Timedelta(days=180)
                while at<stream.capture_end:
                    day=(at-origin).total_seconds()/86400
                    if config['onset_day']+60<=day<config['onset_day']+settings['power_followup_days']:
                        b=bounds(at,cfg);r=p.window(*b['reference']).groups[group];c=p.window(*b['current']).groups[group]
                        rows.append(dict(scenario=scenario,seed=seed,window_days=window,decision_day=day,group=group,
                                         n_reference=r.n,n_current=c.n,min_group_guard_passed=min(r.n,c.n)>=30,
                                         horizon_days=60,effect_invariant_counts=True))
                    at+=pd.Timedelta(days=7)
    return save(rows,out/'power_actual_sample_counts.csv')

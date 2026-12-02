"""Exploratory rolling power: reuse independent streams, never tune on results."""
from dataclasses import replace
from pathlib import Path
import json
import numpy as np
import pandas as pd
import yaml
from equidrift.simulation.generator import generate
from equidrift.experiments.monitor import analyses,monitor
from equidrift.replay.clock import ReplayConfig
from equidrift.method.schema import MethodConfig
from equidrift.method.records import canonical
from equidrift.evaluation.uncertainty import wilson,paired_interval


def power_job(job):
    from threadpoolctl import threadpool_limits
    with threadpool_limits(limits=1):return _power_job(job)


def _power_job(job):
    scenario,seed,effect,settings=job
    path=Path('outputs/phase5/power_streams')/f'{scenario}_{seed}_{effect}.json'
    lock=json.loads(Path('outputs/phase5/design_lock.json').read_text())['fingerprint']
    if path.exists():
        cached=json.loads(path.read_text())
        if cached['fingerprint']!=lock:raise ValueError('Power cache source mismatch')
        return cached['rows']
    config=yaml.safe_load(Path('config/benchmark.yaml').read_text());config['effect']=effect
    stream=generate(scenario,seed,config);rows=[]
    base=ReplayConfig.load('config/replay.yaml');method=MethodConfig.load('config/method.yaml')
    group='Unspecified' if scenario=='S2' else 'Leisure'
    for window in settings['power_windows']:
        cfg=replace(base,window_days=window);cached=analyses(stream,cfg,method)
        support=sum(any(s.group==group and s.status=='tested' for s in a.signals)
                    for at,a,m in cached if config['onset_day']+60<=((at-pd.Timestamp(stream.truth['origin'])).total_seconds()/86400)<config['onset_day']+settings['power_followup_days'])
        for q in settings['power_q']:
            metrics,alerts=monitor(stream,config,cfg,replace(method,q=q),cached=cached,include_rows=True,controllers=('B3','B6','E'))
            for m in metrics:
                controller=m['controller']
                found=[a['day']-config['onset_day'] for a in alerts if a['controller']==controller and group in a['retained_groups']
                       and config['onset_day']+60<=a['day']<config['onset_day']+settings['power_followup_days']]
                rows.append(dict(scenario=scenario,seed=seed,effect=effect,window_days=window,q=q,controller=controller,
                                 detected=int(bool(found)),first_signal_days=min(found) if found else None,
                                 detected_by_90=int(any(d<=90 for d in found)),detected_by_120=int(any(d<=120 for d in found)),
                                 eligible_comparisons=support,missed=int(not found),group=group,
                                 horizon_days=60,stream_n=len(stream.cases),**{k:m[k] for k in ('alarms','decisions','stream_any_alarm')}))
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(canonical(dict(fingerprint=lock,truth=stream.truth,rows=rows))+'\n')
    return rows


def summarize_power(frame):
    keys=['scenario','effect','window_days','q','controller'];rows=[]
    for key,x in frame.groupby(keys):
        lo,hi=wilson(int(x.detected.sum()),len(x));found=x.first_signal_days.dropna()
        rows.append(dict(zip(keys,key),streams=len(x),detections=int(x.detected.sum()),misses=int(x.missed.sum()),
                         recall=x.detected.mean(),ci_low=lo,ci_high=hi,detected_by_90=x.detected_by_90.mean(),
                         detected_by_120=x.detected_by_120.mean(),detected_only_median_days=found.median() if len(found) else None,
                         median_eligible_comparisons=x.eligible_comparisons.median()))
    contrasts=[]
    for key,x in frame.groupby(['scenario','effect','window_days','q']):
        p=x.pivot(index='seed',columns='controller',values='detected')
        mean,lo,hi=paired_interval(p.E-p.B6)
        contrasts.append(dict(zip(['scenario','effect','window_days','q'],key),comparison='E_minus_B6',
                              streams=len(p),difference=mean,ci_low=lo,ci_high=hi))
    return pd.DataFrame(rows),pd.DataFrame(contrasts)

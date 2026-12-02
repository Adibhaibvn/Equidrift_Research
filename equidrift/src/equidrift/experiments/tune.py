from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from datetime import datetime,timezone
import json
from pathlib import Path
import pandas as pd
import yaml
from threadpoolctl import threadpool_limits

from equidrift.simulation.generator import generate
from equidrift.experiments.monitor import analyses,monitor
from equidrift.method.schema import MethodConfig
from equidrift.replay.clock import ReplayConfig
from equidrift.data.ingest import checksum


def profiles(config):
    grid=[{'q':q,'material_effect':m} for q in config['q_grid'] for m in config['material_grid']]
    if len(grid)!=len(config['cusum_threshold_grid']):raise ValueError('Equal candidate budget required')
    return [{**g,'cusum_threshold':t,'profile':i} for i,(g,t) in enumerate(zip(grid,config['cusum_threshold_grid']))]


def fingerprint():
    files=[Path('config/benchmark.yaml'),Path('config/method.yaml'),Path('config/replay.yaml'),
           *Path('src/equidrift/simulation').glob('*.py'),Path('src/equidrift/experiments/monitor.py'),Path(__file__),
           *Path('src/equidrift/method').glob('*.py'),Path('src/equidrift/baselines/controllers.py')]
    return {str(p.relative_to(Path.cwd())) if p.is_absolute() else str(p):checksum(p) for p in sorted(files)}


def tune_worker(task):
    scenario,seed,config=task
    with threadpool_limits(limits=1):
        base=MethodConfig.load('config/method.yaml');cfg=ReplayConfig.load('config/replay.yaml')
        s=generate(scenario,seed,config);cached=analyses(s,cfg,base);rows=[]
        for profile in profiles(config):
            method=replace(base,q=profile['q'],material_effect=profile['material_effect'])
            rcfg=replace(cfg,cusum_threshold=profile['cusum_threshold'])
            metrics,_=monitor(s,config,rcfg,method,cached=cached)
            rows.extend({**r,'profile':profile['profile']} for r in metrics)
        return rows


def tune():
    out=Path('outputs/phase4');config=yaml.safe_load(Path('config/benchmark.yaml').read_text())
    lock=out/'selection_lock.json'
    if lock.exists():raise ValueError('Selection already locked; do not silently overwrite it')
    tasks=[]
    for scenario in [f'S{i}' for i in range(8)]:
        bounds=config['tuning_null_seeds'] if scenario=='S0' else config['tuning_drift_seeds']
        tasks.extend((scenario,s,config) for s in range(*bounds))
    allrows=[]
    with ProcessPoolExecutor(max_workers=config['workers']) as pool:
        for i,rows in enumerate(pool.map(tune_worker,tasks)):
            allrows.extend(rows)
            if (i+1)%20==0:print(f'Development streams completed: {i+1}/{len(tasks)}',flush=True)
    data=pd.DataFrame(allrows);data.to_csv(out/'development_metrics.csv',index=False)
    selection={};diagnostics=[]
    for name in sorted(data.controller.unique()):
        scores=[]
        for profile in profiles(config):
            d=data[(data.controller==name)&(data.profile==profile['profile'])]
            null=d[d.scenario=='S0'].stream_any_alarm.mean()
            drift=d[d.scenario.isin(['S2','S3','S4','S5','S6'])]
            metric='global_event_detected' if name in ['B2','B5','B7'] else 'group_recall'
            power=drift[metric].mean()
            scores.append({**profile,'controller':name,'null_alarm_probability':float(null),
                           'development_recall_objective':0. if pd.isna(power) else float(power),
                           'budget_met':bool(null<=config['stream_false_alarm_budget'])})
        feasible=[r for r in scores if r['budget_met']]
        best=sorted(feasible,key=lambda r:(-r['development_recall_objective'],r['null_alarm_probability'],r['profile']))[0] if feasible else sorted(scores,key=lambda r:(r['null_alarm_probability'],-r['development_recall_objective'],r['profile']))[0]
        selection[name]=best;diagnostics.extend(scores)
    pd.DataFrame(diagnostics).to_csv(out/'selection_scores.csv',index=False)
    result={'version':config['version'],'locked_at_utc':datetime.now(timezone.utc).isoformat(),
            'exposure':'Development and pilot seeds only; held-out benchmark not run',
            'false_alarm_constraint':'Development empirical point estimate, not a certified upper bound',
            'profiles':profiles(config),'selection':selection,'fingerprints':fingerprint()}
    lock.write_text(json.dumps(result,indent=2)+'\n')
    print(pd.DataFrame(selection.values())[['controller','profile','null_alarm_probability','development_recall_objective','budget_met']].to_string(index=False))


if __name__=='__main__':tune()

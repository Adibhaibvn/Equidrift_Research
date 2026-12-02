from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from datetime import datetime,timezone
import json,time
from pathlib import Path
import pandas as pd
import yaml
from threadpoolctl import threadpool_limits

from equidrift.data.ingest import checksum
from equidrift.method.schema import MethodConfig
from equidrift.method.records import canonical,digest
from equidrift.replay.clock import ReplayConfig
from equidrift.replay.windows import AsOfSource
from equidrift.simulation.generator import generate
from .monitor import analyses,monitor
from .predictive import calibrated_replay,predictive_metrics


def stream_fingerprint(stream):
    h1=pd.util.hash_pandas_object(stream.cases,index=False).to_numpy().tobytes()
    h2=pd.util.hash_pandas_object(stream.events,index=False).to_numpy().tobytes()
    import hashlib
    return hashlib.sha256(h1+h2).hexdigest()


def monitor_worker(task):
    scenario,seed,config,selection=task
    dest=Path('outputs/phase4/monitoring')/scenario/f'{seed}.json'
    if dest.exists():return json.loads(dest.read_text())
    with threadpool_limits(limits=1):
        start=time.perf_counter();s=generate(scenario,seed,config)
        method=MethodConfig.load('config/method.yaml');cfg=ReplayConfig.load('config/replay.yaml')
        cached=analyses(s,cfg,method);metrics=[];alerts=[]
        grouped={}
        for name,p in selection.items():grouped.setdefault(p['profile'],[]).append(name)
        for profile,names in grouped.items():
            p=selection[names[0]];m=replace(method,q=p['q'],material_effect=p['material_effect']);r=replace(cfg,cusum_threshold=p['cusum_threshold'])
            mm,rr=monitor(s,config,r,m,cached=cached,controllers=names,include_rows=True)
            metrics.extend(mm);alerts.extend(x for x in rr if x['alarm'] or x['proposal'])
        result={'scenario':scenario,'seed':seed,'fingerprint':stream_fingerprint(s),'truth':s.truth,
                'metrics':metrics,'alerts_and_proposals':alerts,'seconds':time.perf_counter()-start}
    dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(canonical(result)+'\n')
    return result


def prediction_worker(task):
    scenario,seed,config,selection=task;dest=Path('outputs/phase4/predictive')/scenario/str(seed)
    if (dest/'metrics.json').exists():return json.loads((dest/'metrics.json').read_text())
    with threadpool_limits(limits=1):
        start=time.perf_counter();s=generate(scenario,seed,config)
        method=MethodConfig.load('config/method.yaml');cfg=replace(ReplayConfig.load('config/replay.yaml'),review_policy='simulate_passed')
        source=AsOfSource(s.cases,s.events,s.capture_end)
        result=calibrated_replay(source,cfg,method,selection,output_dir=dest)
        metrics={'scenario':scenario,'seed':seed,'fingerprint':stream_fingerprint(s),
                 'review_policy':'explicit_validation_passed_simulation','selection':selection,
                 'metrics':predictive_metrics(result,s),'seconds':time.perf_counter()-start}
    (dest/'metrics.json').write_text(canonical(metrics)+'\n')
    return metrics


def verify_lock():
    lock=json.loads(Path('outputs/phase4/selection_lock.json').read_text())
    if any(checksum(p)!=h for p,h in lock['fingerprints'].items()):raise ValueError('Tuning fingerprint changed; amendment required')
    return lock


def run():
    config=yaml.safe_load(Path('config/benchmark.yaml').read_text());lock=verify_lock();out=Path('outputs/phase4')
    design=out/'heldout_design_lock.json'
    files=[Path('docs/phase4_protocol.md'),Path(__file__),Path('src/equidrift/experiments/predictive.py'),
           Path('src/equidrift/evaluation/detection.py'),Path('src/equidrift/evaluation/uncertainty.py'),out/'selection_lock.json']
    signature={str(p.relative_to(Path.cwd())) if p.is_absolute() else str(p):checksum(p) for p in files}
    if design.exists():
        old=json.loads(design.read_text())
        if old['fingerprints']!=signature:raise ValueError('Held-out design changed; preserve original and record amendment')
    else:
        design.write_text(json.dumps({'locked_at_utc':datetime.now(timezone.utc).isoformat(),'fingerprints':signature,
                                      'monitoring_core_streams':1100,'supplementary_S8_streams':20,'predictive_subset_streams':8*config['predictive_seeds_per_scenario']},indent=2)+'\n')
    tasks=[]
    for scenario in [f'S{i}' for i in range(8)]:
        seeds=config['heldout_null_seeds'] if scenario=='S0' else config['heldout_drift_seeds']
        tasks.extend((scenario,seed,config,lock['selection']) for seed in range(*seeds))
    tasks.extend(('S8',seed,config,lock['selection']) for seed in range(102000,102020))
    rows=[];index=[]
    with ProcessPoolExecutor(max_workers=config['workers']) as pool:
        for i,r in enumerate(pool.map(monitor_worker,tasks)):
            rows.extend(r['metrics']);index.append({k:r[k] for k in ['scenario','seed','fingerprint','seconds']})
            if (i+1)%100==0:print(f'Held-out monitoring: {i+1}/{len(tasks)}',flush=True)
    pd.DataFrame(rows).to_csv(out/'heldout_monitoring_metrics.csv',index=False)
    pd.DataFrame(index).to_csv(out/'heldout_stream_index.csv',index=False)
    tasks=[task for task in tasks if task[0]!='S8' and task[1]<(config['heldout_null_seeds'][0] if task[0]=='S0' else config['heldout_drift_seeds'][0])+config['predictive_seeds_per_scenario']]
    rows=[]
    with ProcessPoolExecutor(max_workers=config['workers']) as pool:
        for i,r in enumerate(pool.map(prediction_worker,tasks)):
            rows.extend(r['metrics'])
            if (i+1)%10==0:print(f'Held-out predictor replay: {i+1}/{len(tasks)}',flush=True)
    pd.DataFrame(rows).to_csv(out/'heldout_predictive_metrics.csv',index=False)
    print('Held-out monitoring and predictive sub-study complete.',flush=True)


if __name__=='__main__':run()

"""Resume only matching Phase 5 experiments; frozen earlier phases are read-only."""
from concurrent.futures import ProcessPoolExecutor,as_completed
from pathlib import Path
import argparse
import hashlib
import json
import os
import yaml
import pandas as pd
from equidrift.data.ingest import checksum
from equidrift.experiments.real_log import designs,run_job
from equidrift.experiments.sensitivity import power_job,summarize_power
from equidrift.evaluation.power import planning_rows
from equidrift.method.records import canonical


def lock_design(settings):
    out=Path('outputs/phase5');out.mkdir(parents=True,exist_ok=True)
    inputs=[Path('config/phase5.yaml'),Path('docs/phase5_protocol.md'),
            Path('src/equidrift/experiments/real_log.py'),Path('src/equidrift/experiments/sensitivity.py')]
    prior={}
    for phase in range(1,5):
        manifest=Path(f'docs/phase{phase}_release_manifest.json')
        files=json.loads(manifest.read_text())['files']
        failures=[p for p,h in files.items() if checksum(p)!=h]
        if failures:raise ValueError(f'Phase {phase} changed: {failures[:4]}')
        prior[str(phase)]=dict(files_verified=len(files),manifest_sha256=checksum(manifest))
    payload=dict(settings=settings,inputs={str(p):checksum(p) for p in inputs},prior=prior,
                 raw_sha256=checksum('data/raw/BPI_Challenge_2017.xes.gz'),
                 processed={str(p):checksum(p) for p in Path('data/processed').glob('*.parquet')})
    lock=dict(payload,fingerprint=hashlib.sha256(canonical(payload).encode()).hexdigest())
    path=out/'design_lock.json'
    if path.exists() and json.loads(path.read_text())!=lock:raise ValueError('Analysis design changed after lock; document a new version')
    path.write_text(canonical(lock)+'\n');return lock


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--stage',choices=['replay','power','all'],default='all');args=parser.parse_args()
    settings=yaml.safe_load(Path('config/phase5.yaml').read_text());lock_design(settings)
    out=Path('outputs/phase5')
    if args.stage in ('replay','all'):
        jobs=[dict(d,settings=settings) for d in designs(settings)]
        # Hold group effects and C fixed when isolating amount/type adjustment
        # against the group-only feature sensitivity (the pooled full model
        # otherwise also changes whether group indicators are included).
        jobs.append(dict(name='amount_type_adjusted',settings=settings,common_start=settings['common_start'],
                         replay_changes=dict(model_kind='group_effects')))
        runs=[]
        with ProcessPoolExecutor(max_workers=settings['workers']) as pool:
            for future in as_completed([pool.submit(run_job,j) for j in jobs]):
                r=future.result();runs.append(r);print('Completed real-log run:',r['name'],flush=True)
        (out/'run_index.json').write_text(canonical(sorted(runs,key=lambda r:r['name']))+'\n')
    if args.stage in ('power','all'):
        jobs=[(scenario,seed,effect,settings) for scenario in settings['power_scenarios']
              for effect in settings['power_effects'] for seed in range(*settings['power_seeds'])]
        rows=[]
        with ProcessPoolExecutor(max_workers=settings['workers']) as pool:
            for i,result in enumerate(pool.map(power_job,jobs)):
                rows.extend(result)
                if (i+1)%40==0:print(f'Completed power streams: {i+1}/{len(jobs)}',flush=True)
        frame=pd.DataFrame(rows);frame.to_csv(out/'rolling_power_trials.csv',index=False)
        summary,contrasts=summarize_power(frame);summary.to_csv(out/'rolling_power_summary.csv',index=False)
        contrasts.to_csv(out/'paired_power_contrasts.csv',index=False)
        pd.DataFrame(planning_rows()).to_csv(out/'power_planning.csv',index=False)


if __name__=='__main__':main()

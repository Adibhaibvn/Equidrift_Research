import argparse,json
from pathlib import Path
import pandas as pd
from equidrift.replay.clock import ReplayConfig
from equidrift.replay.windows import AsOfSource
from equidrift.replay.engine import replay
from equidrift.method.schema import MethodConfig

p=argparse.ArgumentParser();p.add_argument('--max-decisions',type=int);args=p.parse_args()
cfg=ReplayConfig.load('config/replay.yaml');method=MethodConfig.load('config/method.yaml')
manifest=json.loads(Path('outputs/phase1/run_manifest.json').read_text())
source=AsOfSource(pd.read_parquet('data/processed/cases.parquet'),pd.read_parquet('data/processed/events.parquet',columns=['case_id','activity','timestamp']),manifest['diagnostics']['observation_end'])
result=replay(source,cfg,method,output_dir='outputs/phase3/replay',max_decisions=args.max_decisions)
print(result['decisions'].groupby('controller').agg(decisions=('status','size'),updates=('executed_update','sum')).to_string())
print('Prediction rows:',len(result['predictions']))

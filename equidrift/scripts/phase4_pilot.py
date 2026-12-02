import json,time
from pathlib import Path
import yaml
from threadpoolctl import threadpool_limits
from equidrift.simulation.generator import generate
from equidrift.experiments.monitor import monitor
from equidrift.method.schema import MethodConfig
from equidrift.replay.clock import ReplayConfig
from equidrift.replay.windows import AsOfSource
from equidrift.replay.engine import replay

if __name__=='__main__':
    config=yaml.safe_load(Path('config/benchmark.yaml').read_text());method=MethodConfig.load('config/method.yaml');cfg=ReplayConfig.load('config/replay.yaml')
    start=time.perf_counter();runs=[]
    with threadpool_limits(limits=1):
        for seed in range(config['pilot_seeds']):
            scenario='S0' if seed%2==0 else 'S2';t=time.perf_counter();s=generate(scenario,seed,config)
            rows,_=monitor(s,config,cfg,method)
            runs.append({'seed':seed,'scenario':scenario,'seconds':time.perf_counter()-t,'cases':len(s.cases)})
        predictive=[]
        for scenario in ['S0','S2']:
            s=generate(scenario,50,config);t=time.perf_counter()
            result=replay(AsOfSource(s.cases,s.events,s.capture_end),cfg,method)
            predictive.append({'scenario':scenario,'seconds':time.perf_counter()-t,'prediction_rows':len(result['predictions'])})
    artifact={'pilot':'development_only','monitor_runs':runs,'predictive_runtime_runs':predictive,'total_seconds':time.perf_counter()-start}
    Path('outputs/phase4/pilot.json').write_text(json.dumps(artifact,indent=2)+'\n')
    print(json.dumps({'monitor_seconds_mean':sum(r['seconds'] for r in runs)/len(runs),'predictive_runtime_runs':predictive,'total_seconds':artifact['total_seconds']},indent=2))

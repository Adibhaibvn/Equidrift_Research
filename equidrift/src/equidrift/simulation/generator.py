from dataclasses import dataclass
import numpy as np
import pandas as pd
from .scenarios import SCENARIOS,GROUPS,SHARES,RATES


@dataclass
class Stream:
    scenario:str
    seed:int
    cases:pd.DataFrame
    events:pd.DataFrame
    truth:dict
    capture_end:pd.Timestamp


def generate(scenario,seed,config):
    if scenario not in SCENARIOS:raise ValueError('Unknown scenario')
    if not isinstance(seed,int) or seed<0:raise ValueError('Nonnegative integer seed required')
    # Independent scenario and replicate branches; no tuning/test stream overlaps.
    rng=np.random.default_rng(np.random.SeedSequence([config['master_seed'],int(scenario[1:]),seed]))
    duration=config['arrival_days'];n=int(rng.poisson(config['rate_per_day']*duration))
    day=np.sort(rng.uniform(0,duration,n));onset=config['onset_day'];after=day>=onset
    weights=np.tile(np.array(SHARES),(n,1))
    if scenario in ('S1','S3'):
        change=.20 if scenario=='S1' else .10
        weights[after,0]+=change;weights[after,1]-=change
    if (weights<0).any() or not np.allclose(weights.sum(axis=1),1):raise ValueError('Invalid weights')
    group=(rng.random(n)[:,None]>weights.cumsum(axis=1)).sum(axis=1)
    high_probability=np.full(n,.35)
    if scenario=='S8':high_probability[after & (group==0)]=.85
    high=rng.random(n)<high_probability;limit=rng.random(n)<.20
    amount=np.where(high,25000.,8000.);amount[rng.random(n)<.10]=0
    probability=np.array(RATES)[group]+.08*(high.astype(float)-.35)+.04*(limit.astype(float)-.20)
    effect=config['effect'];episodes=[]
    changes=np.zeros(n)
    targets={'S2':2,'S3':2,'S5':5,'S6':3}
    if scenario in targets:
        g=targets[scenario]
        if scenario=='S6':
            magnitude=np.clip((day-onset)/30,0,1)*effect
            magnitude[day>=config['return_day']]=0
            changes[group==g]=magnitude[group==g]
            episodes=[{'onset':onset,'group':GROUPS[g],'direction':1,'next_onset':config['return_day']},
                      {'onset':config['return_day'],'group':GROUPS[g],'direction':-1,'next_onset':None}]
        else:
            changes[after & (group==g)]=effect
            episodes=[{'onset':onset,'group':GROUPS[g],'direction':1,'next_onset':None}]
    if scenario=='S4':
        changes[after & (group==0)]=effect
        changes[after & (group==1)]=-effect*SHARES[0]/SHARES[1]
        episodes=[{'onset':onset,'group':GROUPS[0],'direction':1,'next_onset':None},
                  {'onset':onset,'group':GROUPS[1],'direction':-1,'next_onset':None}]
    if scenario=='S8':episodes=[{'onset':onset,'group':GROUPS[0],'direction':1,'next_onset':None}]
    probability+=changes
    if ((probability<0)|(probability>1)).any():raise ValueError('Invalid outcome probabilities')
    y=rng.random(n)<probability
    delay=rng.uniform(1,30,n)
    if scenario=='S7':delay[after]=rng.uniform(35,59,n)[after]
    start=pd.Timestamp('2016-01-01',tz='UTC');arrival=start+pd.to_timedelta(day,unit='D')
    cases=pd.DataFrame({'case_id':[f'{scenario}-{seed}-{i}' for i in range(n)],'arrival':arrival,
                        'group':np.array(GROUPS)[group],'application_type':np.where(limit,'Limit raise','New credit'),
                        'requested_amount':amount})
    events=pd.DataFrame({'case_id':cases.loc[y,'case_id'].to_numpy(),'activity':'O_Accepted',
                         'timestamp':arrival[y]+pd.to_timedelta(delay[y],unit='D')})
    truth={'scenario':scenario,'mechanism':SCENARIOS[scenario],'seed':seed,'origin':start.isoformat(),
           'episodes':episodes,'mix_onset':onset if scenario in ('S1','S3') else None,
           'conditional_institutional_policy_change':False,
           'fine_outcome_mechanism_changed':scenario in ('S2','S3','S4','S5','S6'),
           'fixed_horizon_outcome_unchanged':scenario in ('S0','S7'),
           'shares':SHARES,'base_rates':RATES,'effect':effect,
           'maximum_positive_delay_days':float(delay[y].max()) if y.any() else None}
    return Stream(scenario,seed,cases,events,truth,start+pd.Timedelta(days=config['capture_days']))

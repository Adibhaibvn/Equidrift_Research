from dataclasses import dataclass
from pathlib import Path
import pandas as pd
import yaml


@dataclass(frozen=True)
class ReplayConfig:
    version:str='phase3-v1.0'
    horizon_days:int=60
    window_days:int=45
    train_lookback_days:int=120
    validation_days:int=30
    step_days:int=7
    scheduled_update_days:int=30
    reference_mode:str='rolling'
    model_kind:str='pooled'
    feature_policy:str='assume_static_trace'
    logistic_C:float=1.
    interval_alpha:float=.05
    cusum_slack:float=.02
    cusum_threshold:float=10.
    review_policy:str='queue'
    controllers:tuple=('B0','B1','B2','B3','B4','B5','B6','B7','E')
    seed:int=20261104

    def __post_init__(self):
        object.__setattr__(self,'controllers',tuple(self.controllers))
        for k in ('horizon_days','window_days','train_lookback_days','validation_days','step_days','scheduled_update_days'):
            if not isinstance(getattr(self,k),int) or getattr(self,k)<1:raise ValueError(k)
        if self.train_lookback_days<=self.validation_days:raise ValueError('Empty training window')
        if self.reference_mode not in ('rolling','fixed'):raise ValueError('reference_mode')
        if self.review_policy not in ('queue','simulate_passed'):raise ValueError('review_policy')
        if not 0<self.interval_alpha<1 or self.logistic_C<=0:raise ValueError('Model/interval settings')
        if self.cusum_threshold<=0 or self.cusum_slack<0:raise ValueError('CUSUM settings')
        if set(self.controllers)-{'B0','B1','B2','B3','B4','B5','B6','B7','E'}:raise ValueError('Unknown controller')
        if len(set(self.controllers))!=len(self.controllers):raise ValueError('Duplicate controller')

    @classmethod
    def load(cls,path):return cls(**yaml.safe_load(Path(path).read_text()))


def aware(at):
    t=pd.Timestamp(at)
    if t.tzinfo is None:raise ValueError('UTC-aware clock required')
    return t.tz_convert('UTC')

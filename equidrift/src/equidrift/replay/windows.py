"""Reconstruct outcomes from events visible at d; never consume cached future labels."""
import pandas as pd
from .clock import aware
from equidrift.method.schema import Window,BinaryCounts


class AsOfSource:
    def __init__(self,cases,events,observation_end):
        cols=['case_id','arrival','group','application_type','requested_amount']
        self.cases=cases[cols].copy().sort_values(['arrival','case_id']).reset_index(drop=True)
        if not self.cases.case_id.is_unique:raise ValueError('Duplicate applications')
        if self.cases[cols].isna().any().any():raise ValueError('Missing core source fields')
        if self.cases.requested_amount.lt(0).any():raise ValueError('Negative requested amount')
        self.events=events.loc[events.activity.isin(['O_Accepted','A_Incomplete']),['case_id','activity','timestamp']].copy()
        if not self.events.case_id.isin(self.cases.case_id).all():raise ValueError('Unknown event case')
        self.end=aware(observation_end)

    def snapshot(self,at,horizon):
        d=aware(at)
        if d>self.end:raise ValueError('Decision exceeds capture')
        f=self.cases.loc[self.cases.arrival.le(d)].copy()
        f['label_mature_at']=f.arrival+pd.Timedelta(days=horizon)
        f=f.loc[f.label_mature_at.le(d)].copy()
        visible=self.events.loc[self.events.timestamp.le(d)]
        for kpi,activity in [('outcome','O_Accepted'),('rework','A_Incomplete')]:
            first=visible.loc[visible.activity.eq(activity)].groupby('case_id').timestamp.min()
            event_at=pd.Series(first.reindex(f.case_id).array,index=f.index)
            if (event_at.notna() & event_at.lt(f.arrival)).any():raise ValueError('Endpoint precedes arrival')
            f[kpi]=(event_at.notna() & event_at.le(f.label_mature_at)).astype(int)
        return f


def slice_window(frame,start,end):
    return frame.loc[frame.arrival.ge(start)&frame.arrival.lt(end)].copy()


def bounds(at,cfg):
    m=aware(at)-pd.Timedelta(days=cfg.horizon_days)
    return {'reference':(m-pd.Timedelta(days=2*cfg.window_days),m-pd.Timedelta(days=cfg.window_days)),
            'current':(m-pd.Timedelta(days=cfg.window_days),m),
            'train':(m-pd.Timedelta(days=cfg.train_lookback_days),m-pd.Timedelta(days=cfg.validation_days)),
            'validation':(m-pd.Timedelta(days=cfg.validation_days),m)}


def count_window(frame,start,end,kpi,horizon):
    f=slice_window(frame,start,end)
    groups={str(g):BinaryCounts(len(x),int(x[kpi].sum())) for g,x in f.groupby('group')}
    return Window(kpi,start.to_pydatetime(),end.to_pydatetime(),groups,horizon)

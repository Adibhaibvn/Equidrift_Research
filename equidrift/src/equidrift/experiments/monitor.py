"""Count-exact Phase 2 monitoring with cached causal sufficient statistics.

The predictor replay is evaluated separately with the unchanged Phase 3 engine.
Monitoring 'proposals' below are not trained or executed model updates.
"""
from dataclasses import asdict,replace
import numpy as np
import pandas as pd
from equidrift.method.schema import Window,BinaryCounts
from equidrift.method.analyzer import analyze,Analysis
from equidrift.method.ratifier import Ratifier
from equidrift.baselines.controllers import Controller
from equidrift.evaluation.detection import match_alerts
from equidrift.simulation.scenarios import GROUPS


class PrefixWindows:
    def __init__(self,stream,horizon):
        self.frame=stream.cases.sort_values(['arrival','case_id']).reset_index(drop=True).copy()
        first=stream.events.groupby('case_id').timestamp.min()
        times=pd.Series(first.reindex(self.frame.case_id).array,index=self.frame.index)
        self.frame['outcome']=(times.notna() & times.le(self.frame.arrival+pd.Timedelta(days=horizon))).astype(int)
        self.frame['label_mature_at']=self.frame.arrival+pd.Timedelta(days=horizon)
        self.times=self.frame.arrival.array.as_unit('ns').asi8
        self.prefix={}
        for g in GROUPS:
            mask=self.frame.group.eq(g).to_numpy();y=self.frame.outcome.to_numpy()
            self.prefix[g]=(np.r_[0,np.cumsum(mask)],np.r_[0,np.cumsum(mask*y)])
        self.horizon=horizon

    def index(self,t):return int(np.searchsorted(self.times,pd.Timestamp(t).value,side='left'))

    def window(self,start,end):
        a,b=self.index(start),self.index(end)
        groups={g:BinaryCounts(int(n[b]-n[a]),int(y[b]-y[a])) for g,(n,y) in self.prefix.items()}
        return Window('outcome',start.to_pydatetime(),end.to_pydatetime(),groups,self.horizon)


def analyses(stream,cfg,method):
    from equidrift.replay.windows import bounds
    p=PrefixWindows(stream,cfg.horizon_days);origin=pd.Timestamp(stream.truth['origin'])
    at=origin+pd.Timedelta(days=cfg.horizon_days+max(cfg.train_lookback_days,2*cfg.window_days))
    result=[];last=0
    while at<stream.capture_end:
        b=bounds(at,cfg);r=p.window(*b['reference']);c=p.window(*b['current'])
        a=analyze({'outcome':(r,c)},at.to_pydatetime(),method)
        # include boundary-mature cases for the conventional streaming detector
        end=int(np.searchsorted(p.times,(at-pd.Timedelta(days=cfg.horizon_days)).value,side='right'))
        mature=p.frame.iloc[:end] if not result else p.frame.iloc[last:end]
        result.append((at,a,mature));last=end;at+=pd.Timedelta(days=cfg.step_days)
    return result


def adjust_analysis(a,method):
    signals=[]
    for s in a.signals:
        reject=s.status=='tested' and s.p_adjusted<=method.q
        material=bool(reject and s.effect is not None and abs(s.effect)>=method.material_effect and (s.ci_low>0 or s.ci_high<0))
        signals.append(replace(s,rejected=reject,material=material))
    return Analysis(a.valid,a.decision_at,asdict(method),a.evidence,a.issues,signals,a.decompositions,a.disparities)


def monitor(stream,config,cfg,method,cached=None,include_rows=False,controllers=None):
    cached=analyses(stream,cfg,method) if cached is None else cached
    names=tuple(controllers) if controllers is not None else ('B0','B1','B2','B3','B4','B5','B6','B7','E')
    controls={n:Controller(n) for n in names if n!='E'}
    standard_alarm=Controller('B5');ratifier=Ratifier(method)
    rows=[];alerts={n:[] for n in names};raw_alerts={n:[] for n in names}
    origin=pd.Timestamp(stream.truth['origin'])
    for step,(at,a,mature) in enumerate(cached):
        a=adjust_analysis(a,method)
        group_signals=a.material_subgroups;groups=[s.group for s in group_signals]
        agg=any(s.group=='__aggregate__' for s in a.material_signals)
        day=(at-origin).total_seconds()/86400
        for name in names:
            retained=[];suppressed=False;deferred=False;investigate=False
            if name=='E':
                decision=ratifier.process(a)
                alarm=bool(a.material_signals)
                retained=groups if decision['protected_subgroup_signal'] else []
                proposal=decision['status'] in ('candidate_required','investigation_required')
                investigate=proposal
                suppressed=decision['status']=='composition_logged'
            else:
                control=controls[name]
                if control.last_update is None:control.last_update=at
                proposal,_=control.propose(a,mature,at,cfg,method)
                if name=='B5':alarm,_=standard_alarm.propose(a,mature,at,cfg,method)
                elif name=='B7':alarm=proposal
                elif name=='B2':alarm=agg
                elif name=='B6':alarm=bool(a.material_signals)
                elif name in ('B3','B4'):alarm=bool(groups)
                else:alarm=False
                retained=groups if name in ('B3','B4') or (name=='B6' and proposal) else []
                suppressed=name=='B6' and bool(groups) and not proposal
                deferred=name in ('B4','B5') and alarm and not proposal
                if proposal:control.last_update=at
            rows.append({'controller':name,'day':day,'alarm':bool(alarm),'proposal':bool(proposal),
                         'investigation':investigate,'suppressed':suppressed,'deferred':deferred,
                         'retained_groups':retained,'raw_groups':groups if name in ('B3','B4','B6','E') else []})
            if alarm:
                alerts[name].append({'day':day,'groups':retained})
                raw_alerts[name].append({'day':day,'groups':groups if name in ('B3','B4','B6','E') else []})
    metrics=[]
    for name in names:
        rr=[r for r in rows if r['controller']==name];ep=stream.truth['episodes']
        matched=match_alerts(alerts[name],ep,cfg.horizon_days,config['followup_days'])
        raw=match_alerts(raw_alerts[name],ep,cfg.horizon_days,config['followup_days'])
        valid_days=[x['day'] for x in alerts[name] if any(e['onset']+cfg.horizon_days<=x['day']<e['onset']+config['followup_days'] for e in ep)]
        metrics.append({'scenario':stream.scenario,'seed':stream.seed,'controller':name,
                        'decisions':len(rr),'alarms':sum(r['alarm'] for r in rr),
                        'stream_any_alarm':int(any(r['alarm'] for r in rr)),
                        'proposals':sum(r['proposal'] for r in rr),'investigations':sum(r['investigation'] for r in rr),
                        'suppressed':sum(r['suppressed'] for r in rr),'deferred':sum(r['deferred'] for r in rr),
                        'alarms_per_100_decisions':100*sum(r['alarm'] for r in rr)/len(rr),
                        'global_event_detected':int(bool(valid_days)) if ep else None,
                        'mix_event_detected':int(any(x['day']>=stream.truth['mix_onset']+cfg.horizon_days and x['day']<stream.truth['mix_onset']+config['followup_days'] for x in alerts[name])) if stream.truth['mix_onset'] is not None else None,
                        'raw_group_recall':raw['group_recall'],**matched})
    return metrics,rows if include_rows else []

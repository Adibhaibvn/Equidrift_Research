"""Phase 5 historical replay; isolated adapter leaves Phase 1-4 code frozen."""
from dataclasses import asdict,replace
from pathlib import Path
import hashlib
import json
import warnings
import numpy as np
import pandas as pd
from equidrift.replay.clock import ReplayConfig
from equidrift.replay.windows import AsOfSource
from equidrift.method.schema import MethodConfig
from equidrift.models.predictors import Predictor
from equidrift.method.records import canonical


def source():
    manifest=json.loads(Path('outputs/phase1/run_manifest.json').read_text())
    return AsOfSource(pd.read_parquet('data/processed/cases.parquet'),
                      pd.read_parquet('data/processed/events.parquet',columns=['case_id','activity','timestamp']),
                      manifest['diagnostics']['observation_end'])


def tuned_factory(data,cfg,settings,fit_log):
    class TunedPredictor(Predictor):
        def fit(self,frame):
            ordered=frame.sort_values(['arrival','case_id'])
            cut=max(1,int(len(ordered)*(1-settings['inner_validation_fraction'])))
            inner_at=ordered.iloc[min(cut,len(ordered)-1)].arrival
            val=ordered.loc[ordered.arrival.ge(inner_at)]
            past=data.snapshot(inner_at,cfg.horizon_days)
            past=past.loc[past.arrival.ge(ordered.arrival.min()-pd.Timedelta(days=cfg.horizon_days))]
            if not past.empty and past.label_mature_at.max()>inner_at:raise AssertionError('Inner future label')
            scores=[]
            for c in settings['inner_C_grid']:
                record=dict(role='inner',model_kind=self.kind,C=c,n_train=len(past),n_validation=len(val),
                            train_start=str(past.arrival.min()),train_end=str(past.arrival.max()),
                            inner_validation_at=str(inner_at),outer_train_end=str(frame.arrival.max()))
                with warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter('always')
                    if past.empty or val.empty:raise ValueError('Insufficient inner tuning data')
                    p=Predictor(self.kind,self.policy,c,self.seed).fit(past).predict(val)
                score=float(np.mean((p-val.outcome.to_numpy())**2));scores.append((score,c))
                fit_log.append(dict(record,brier=score,warnings=';'.join(str(w.message) for w in caught),status='fit'))
            self.C=min(scores)[1]
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter('always');Predictor.fit(self,frame)
            fit_log.append(dict(role='final',model_kind=self.kind,C=self.C,n_train=len(frame),
                                train_start=str(frame.arrival.min()),train_end=str(frame.arrival.max()),
                                warnings=';'.join(str(w.message) for w in caught),status='fit'))
            return self
    return TunedPredictor


def run_replay(name,replay_changes=None,method_changes=None,tuned=False,common_start=None,settings=None,segmentation=None):
    from equidrift.replay import engine
    settings=settings or {};data=source()
    cfg=replace(ReplayConfig.load('config/replay.yaml'),**(replay_changes or {}))
    method=replace(MethodConfig.load('config/method.yaml'),**(method_changes or {}))
    if segmentation=='debt_other':
        data.cases['group']=data.cases.group.replace({'OtherRare':'DebtOther','DebtRelated':'DebtOther'})
        method=replace(method,declared_groups=('Car','HomeImprove','Unspecified','LoanTakeover','DebtOther','Leisure'))
    out=Path('outputs/phase5/runs')/name
    payload=dict(name=name,replay=asdict(cfg),method=asdict(method),tuned=tuned,common_start=common_start,
                 segmentation=segmentation,analysis_version=settings.get('version'),
                 source_lock=json.loads(Path('outputs/phase5/design_lock.json').read_text())['fingerprint'])
    fingerprint=hashlib.sha256(canonical(payload).encode()).hexdigest()
    marker=out/'completed.json'
    if marker.exists():
        old=json.loads(marker.read_text())
        if old['fingerprint']!=fingerprint:raise ValueError(f'Cached run design mismatch: {name}')
        return old
    out.mkdir(parents=True,exist_ok=True);fits=[];original=engine.Predictor
    try:
        if tuned:engine.Predictor=tuned_factory(data,cfg,settings,fits)
        result=engine.replay(data,cfg,method,start=common_start,output_dir=out)
    except Exception as exc:
        (out/'failure.json').write_text(canonical(dict(error=repr(exc),fits=fits)))
        raise
    finally:engine.Predictor=original
    pd.DataFrame(fits,columns=['role','model_kind','C','n_train','n_validation','train_start','train_end',
                             'inner_validation_at','outer_train_end','brier','warnings','status']).to_csv(out/'fits.csv',index=False)
    oldgroups=pd.read_parquet('data/processed/cases.parquet',columns=['case_id','group'])
    scored=result['scored_predictions'].drop(columns='group').merge(oldgroups,on='case_id',validate='many_to_one')
    scored.to_parquet(out/'performance_predictions.parquet',index=False)
    info=dict(payload,fingerprint=fingerprint,prediction_rows=len(scored),mature_rows=int(scored.outcome.notna().sum()),
              decisions=len(result['decisions']),fit_records=len(fits),completed=True)
    marker.write_text(canonical(info)+'\n')
    return info


def designs(settings):
    configs=[dict(name='primary_frozen'),
             *[dict(name='model_'+kind,tuned=True,replay_changes=dict(model_kind=kind,controllers=('B0','B1','B3','E')))
               for kind in ('pooled','group_effects','group_interactions')]]
    common=dict(common_start=settings['common_start'])
    configs.append(dict(name='sweep_primary',**common))
    for field,values in [('horizon_days',[45,75]),('window_days',[30,60]),('reference_mode',['fixed']),
                         ('feature_policy',['group_only_assumption'])]:
        for value in values:configs.append(dict(name=f'{field}_{value}',replay_changes={field:value},**common))
    for field,values in [('q',[.005,.10]),('cooldown_days',[14,60]),('csr_threshold',[.4,.8]),
                         ('material_effect',[.01,.05])]:
        for value in values:configs.append(dict(name=f'{field}_{value}',method_changes={field:value},**common))
    for value in [5,60]:
        configs.append(dict(name=f'group_support_{value}',method_changes=dict(min_group_n=value,validation_min_group_n=value),**common))
    configs.append(dict(name='segmentation_debt_other',segmentation='debt_other',**common))
    return configs


def run_job(job):
    from threadpoolctl import threadpool_limits
    with threadpool_limits(limits=1):return run_replay(**job)

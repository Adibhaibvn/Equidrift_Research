from dataclasses import asdict
from pathlib import Path
import json
import pandas as pd
import numpy as np

from .clock import ReplayConfig,aware
from .windows import bounds,slice_window,count_window
from equidrift.models.predictors import Predictor
from equidrift.models.validation import validate
from equidrift.baselines.controllers import Controller
from equidrift.method.analyzer import analyze
from equidrift.method.ratifier import Ratifier
from equidrift.method.records import RecordLog,canonical,digest
from equidrift.audit.leakage import audit_split,audit_predictions


def replay(source,cfg,method,start=None,stop=None,output_dir=None,max_decisions=None):
    if max_decisions is not None and max_decisions<1:raise ValueError('At least one decision required')
    start=aware(start) if start is not None else source.cases.arrival.min().floor('D')+pd.Timedelta(days=cfg.horizon_days+max(cfg.train_lookback_days,2*cfg.window_days))
    stop=min(aware(stop),source.end) if stop is not None else source.end
    if start>=stop:raise ValueError('No replay after warm-up')
    if tuple(method.enabled_kpis)!=('outcome',):raise ValueError('Phase 3 predictor replay currently uses outcome only')
    out=Path(output_dir) if output_dir else None
    if out:out.mkdir(parents=True,exist_ok=True)
    logpath=out/'ratifier.jsonl' if out else None
    if logpath:logpath.unlink(missing_ok=True)
    log=RecordLog(logpath)
    controllers={n:Controller(n) for n in cfg.controllers if n!='E'}
    models={};model_ids={};available={};decisions=[];predictions=[];validations=[];memberships=[];snapshots=[]
    initial_reference=None;e_reference=None;ratifier=None
    at=start;step=0
    while at<stop and (max_decisions is None or step<max_decisions):
        mature=source.snapshot(at,cfg.horizon_days);b=bounds(at,cfg)
        train=slice_window(mature,*b['train']);val=slice_window(mature,*b['validation'])
        audit_split(train,val,at)
        if train.empty or val.empty:raise ValueError('Warm-up lacks train/validation data')
        for role,f in [('train',train),('validation',val)]:
            memberships.extend({'decision_at':at,'role':role,'case_id':r.case_id,'arrival':r.arrival,'label_mature_at':r.label_mature_at} for r in f.itertuples())
        snapshots.append({'decision_at':at,'n_mature':len(mature),'n_train':len(train),'n_validation':len(val),
                          **{k+'_start':v[0] for k,v in b.items()},**{k+'_end':v[1] for k,v in b.items()}})
        challenger=Predictor(cfg.model_kind,cfg.feature_policy,cfg.logistic_C,cfg.seed).fit(train)
        cid='model-'+digest({'train_ids':list(train.case_id),'at':at.to_pydatetime(),'kind':cfg.model_kind,'feature_policy':cfg.feature_policy,'C':cfg.logistic_C})[:16]
        if not models:
            models={n:challenger for n in cfg.controllers};model_ids={n:cid for n in cfg.controllers};available={n:at for n in cfg.controllers}
            for control in controllers.values():control.last_update=at
            ratifier=Ratifier(method,log,incumbent_id=cid)
        r=count_window(mature,*b['reference'],'outcome',cfg.horizon_days)
        current=count_window(mature,*b['current'],'outcome',cfg.horizon_days)
        if initial_reference is None:initial_reference=r;e_reference=r
        reference=initial_reference if cfg.reference_mode=='fixed' else r
        analysis=analyze({'outcome':(reference,current)},at.to_pydatetime(),method)
        next_at=min(at+pd.Timedelta(days=cfg.step_days),stop)
        arrivals=source.cases.loc[source.cases.arrival.ge(at)&source.cases.arrival.lt(next_at)].copy()
        for name in cfg.controllers:
            cand,vrows=validate(challenger,models[name],val,train,at,b,cfg,cid,model_ids[name])
            # The initial incumbent equals challenger. No candidate update is proposed on warm-up.
            vrows['controller']=name;vrows['decision_at']=at;vrows['candidate_id']=cid;vrows['incumbent_id']=model_ids[name]
            validations.append(vrows)
            executed=False
            if name=='E':
                e_analysis=analyze({'outcome':(e_reference,current)},at.to_pydatetime(),method) if cfg.reference_mode=='fixed' else analysis
                result=ratifier.process(e_analysis,None if cid==model_ids[name] else cand)
                status=result['status'];reason=';'.join(result['reasons'])
                if result['candidate_assessment'] and result['candidate_assessment']['status']=='passed' and cfg.review_policy=='simulate_passed' and status=='requires_human_review':
                    ratifier.review(result['episode_id'],at.to_pydatetime(),'algorithmic_assumption',True,kind='simulated',reason='prespecified validation-passed simulation')
                    ratifier.execute(result['episode_id'],at.to_pydatetime(),model_ids[name],mode='simulation');executed=True;status='simulated_executed'
                if cfg.reference_mode=='fixed' and result['reanchor_allowed']:
                    ratifier.reanchor('outcome',digest(e_analysis.evidence['outcome'][1]),at.to_pydatetime(),result)
                    e_reference=current
            else:
                trigger,reason=controllers[name].propose(analysis,mature,at,cfg,method)
                executed=trigger and cid!=model_ids[name] and analysis.valid
                status='baseline_refit' if executed else 'retained'
                if executed:controllers[name].last_update=at
            if executed:
                models[name]=challenger;model_ids[name]=cid;available[name]=at
            decisions.append({'controller':name,'decision_at':at,'status':status,'reason':reason,'candidate_id':cid,
                              'model_id':model_ids[name],'executed_update':executed,'n_train':len(train),'n_validation':len(val)})
            if not arrivals.empty:
                f=arrivals[['case_id','arrival','group']].copy();f['controller']=name;f['predicted_at']=f.arrival
                f['model_available_at']=available[name];f['model_id']=model_ids[name];f['probability']=models[name].predict(arrivals)
                predictions.append(f)
        at=next_at;step+=1
    pred=pd.concat(predictions,ignore_index=True) if predictions else pd.DataFrame()
    audit_predictions(pred)
    # Outcomes are attached only after the historical decisions and probabilities are frozen.
    final=source.snapshot(stop,cfg.horizon_days)[['case_id','outcome','label_mature_at']]
    scored=pred.merge(final,on='case_id',how='left',validate='many_to_one') if not pred.empty else pred.copy()
    if not scored.empty:
        scored['brier_loss']=(scored.probability-scored.outcome)**2
        clipped=scored.probability.clip(1e-15,1-1e-15)
        scored['log_loss']=-(scored.outcome*np.log(clipped)+(1-scored.outcome)*np.log(1-clipped))
    result={'predictions':pred,'scored_predictions':scored,'decisions':pd.DataFrame(decisions),
            'validation_predictions':pd.concat(validations,ignore_index=True),'memberships':pd.DataFrame(memberships),'snapshots':pd.DataFrame(snapshots)}
    if out:
        for name,f in result.items():f.to_parquet(out/(name+'.parquet'),index=False)
        ratifier.save_state(out/'ratifier_state.json')
        (out/'run.json').write_text(canonical({'config':asdict(cfg),'method':asdict(method),'start':start.to_pydatetime(),'stop':stop.to_pydatetime(),
                                             'decisions_per_controller':step,'feature_availability':'assumed_static_trace_not_verified','review_policy':cfg.review_policy})+'\n')
    return result

"""Calibrated controller adapter around the unchanged Phase 3 replay engine.

The adapter replaces the controller factory only inside one sequential worker
process and restores it in finally. Its equivalence to individually configured
controller replays is tested. Training, validation and predictions remain the
frozen engine's implementation; E uses its own selected MethodConfig directly.
"""
from dataclasses import replace
import pandas as pd
import numpy as np
from equidrift.replay import engine
from equidrift.experiments.monitor import adjust_analysis
from equidrift.baselines.controllers import Controller


def calibrated_replay(source,cfg,method,selection,output_dir=None,max_decisions=None):
    original=engine.Controller
    class CalibratedController(Controller):
        def propose(self,analysis,mature,at,rcfg,base):
            profile=selection[self.name]
            chosen=replace(base,q=profile['q'],material_effect=profile['material_effect'])
            rcfg=replace(rcfg,cusum_threshold=profile['cusum_threshold'])
            return super().propose(adjust_analysis(analysis,chosen),mature,at,rcfg,chosen)
    chosen=selection['E']
    base=replace(method,q=chosen['q'],material_effect=chosen['material_effect'])
    try:
        engine.Controller=CalibratedController
        return engine.replay(source,cfg,base,output_dir=output_dir,max_decisions=max_decisions)
    finally:engine.Controller=original


def predictive_metrics(result,stream):
    scored=result['scored_predictions'].dropna(subset=['outcome']).copy()
    decisions=result['decisions'];onset=pd.Timestamp(stream.truth['origin'])+pd.Timedelta(days=stream.truth.get('mix_onset') or 210)
    base=scored[scored.controller=='B0'][['case_id','brier_loss']].rename(columns={'brier_loss':'baseline_brier'})
    rows=[]
    for name,f in scored.groupby('controller'):
        joined=f.merge(base,on='case_id',validate='one_to_one')
        per_group=joined.groupby('group').agg(loss=('brier_loss','mean'),baseline=('baseline_brier','mean'))
        calibration=f.assign(residual=f.probability-f.outcome).groupby('group').residual.mean().abs()
        d=decisions[decisions.controller==name]
        rows.append({'scenario':stream.scenario,'seed':stream.seed,'controller':name,'n_scored':len(f),
                     'brier':f.brier_loss.mean(),'log_loss':f.log_loss.mean(),
                     'post_onset_brier':f.loc[f.arrival.ge(onset),'brier_loss'].mean(),
                     'macro_group_calibration_error':calibration.mean(),
                     'worst_group_brier':per_group.loss.max(),
                     'worst_group_brier_change_vs_B0':(per_group.loss-per_group.baseline).max(),
                     'executed_updates':int(d.executed_update.sum()),
                     'candidate_rejections':int(d.status.eq('candidate_rejected').sum()),
                     'review_required_decisions':int(d.status.eq('requires_human_review').sum())})
    return rows

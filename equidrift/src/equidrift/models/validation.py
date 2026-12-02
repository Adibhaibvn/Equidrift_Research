"""Paired bounded-loss intervals. Independence across cases is an explicit assumption."""
from math import sqrt,log
import numpy as np
from equidrift.method.validation import Candidate,LossEvidence


def interval(delta,alpha):
    values=np.asarray(delta,float)
    if len(values)==0 or not np.isfinite(values).all() or (abs(values)>1+1e-12).any():raise ValueError('Invalid paired Brier differences')
    mean=float(values.mean())
    radius=sqrt(2*log(2/alpha)/len(values))  # Hoeffding for range length two
    return LossEvidence(len(values),mean,max(-1.,mean-radius),min(1.,mean+radius))


def validate(challenger,incumbent,validation,train,at,window_bounds,cfg,model_id,incumbent_id):
    if set(train.case_id)&set(validation.case_id):raise ValueError('Training/validation case overlap')
    if set(incumbent.training_ids)&set(validation.case_id):raise ValueError('Incumbent fitted validation cases')
    if validation.empty:raise ValueError('Empty validation set')
    if (train.label_mature_at>at).any() or (validation.label_mature_at>at).any():raise ValueError('Immature labels')
    y=validation.outcome.to_numpy(float)
    p=challenger.predict(validation);old=incumbent.predict(validation)
    delta=(p-y)**2-(old-y)**2
    groups={str(g):interval(delta[validation.group.eq(g).to_numpy()],cfg.interval_alpha/validation.group.nunique()) for g in sorted(validation.group.unique())}
    candidate=Candidate(model_id,incumbent_id,window_bounds['train'][1].to_pydatetime(),
                        window_bounds['validation'][0].to_pydatetime(),window_bounds['validation'][1].to_pydatetime(),
                        at.to_pydatetime(),cfg.horizon_days,interval(delta,cfg.interval_alpha),groups,
                        interval_method='paired_Hoeffding_Bonferroni_groups_independent_cases',simultaneous_group_intervals=True)
    rows=validation[['case_id','group','arrival','label_mature_at','outcome']].copy()
    rows['incumbent_probability']=old;rows['challenger_probability']=p;rows['loss_difference']=delta
    return candidate,rows

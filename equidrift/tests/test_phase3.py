from dataclasses import replace
import numpy as np
import pandas as pd
import pytest

from equidrift.replay.clock import ReplayConfig
from equidrift.replay.windows import AsOfSource,bounds,slice_window
from equidrift.replay.engine import replay
from equidrift.models.predictors import Predictor
from equidrift.models.validation import interval
from equidrift.method.schema import MethodConfig


def synthetic_source():
    rng=np.random.default_rng(31);start=pd.Timestamp('2016-01-01',tz='UTC')
    n=1000;arrivals=start+pd.to_timedelta(np.arange(n)*.08,unit='D')
    cases=pd.DataFrame({'case_id':[str(i) for i in range(n)],'arrival':arrivals,'group':np.where(np.arange(n)%2,'A','B'),
                        'application_type':'new','requested_amount':rng.integers(0,30000,n)})
    accepted=rng.random(n)<np.where(np.arange(n)<500,.3,.8)
    events=pd.DataFrame({'case_id':cases.loc[accepted,'case_id'],'activity':'O_Accepted','timestamp':arrivals[accepted]+pd.Timedelta(days=1)})
    return cases,events,start+pd.Timedelta(days=90)


CFG=ReplayConfig(horizon_days=2,window_days=5,train_lookback_days=12,validation_days=4,step_days=3,scheduled_update_days=6)
METHOD=MethodConfig(declared_groups=('A','B'),min_window_n=20,min_group_n=10,validation_min_total_n=20,validation_min_group_n=10)


def test_future_events_and_features_cannot_change_earlier_outputs():
    cases,events,end=synthetic_source();start=cases.arrival.min()+pd.Timedelta(days=20);stop=start+pd.Timedelta(days=9)
    first=replay(AsOfSource(cases,events,end),CFG,METHOD,start,stop)
    changed_cases=cases.copy();future=changed_cases.arrival>=stop
    changed_cases.loc[future,'requested_amount']=99999999;changed_cases.loc[future,'application_type']='future_only'
    changed_events=pd.concat([events,pd.DataFrame({'case_id':cases.case_id,'activity':'O_Accepted','timestamp':end-pd.Timedelta(days=1)})],ignore_index=True)
    second=replay(AsOfSource(changed_cases,changed_events,end),CFG,METHOD,start,stop)
    for key in ['predictions','decisions','validation_predictions','memberships','snapshots']:
        pd.testing.assert_frame_equal(first[key],second[key])


def test_future_cached_labels_are_not_used():
    cases,events,end=synthetic_source();cases['outcome']=1;cases['accepted_at']=cases.arrival
    source=AsOfSource(cases,events.iloc[:0],end)
    assert source.snapshot(end,2).outcome.sum()==0


def test_common_maturity_and_late_acceptance_boundary():
    cases,events,end=synthetic_source();source=AsOfSource(cases,events,end)
    at=cases.arrival.iloc[10]+pd.Timedelta(days=2)
    snap=source.snapshot(at,2)
    assert (snap.label_mature_at<=at).all()
    assert cases.case_id.iloc[10] in set(snap.case_id)
    assert cases.case_id.iloc[11] not in set(snap.case_id)


@pytest.mark.parametrize('kind',['pooled','group_effects','group_interactions'])
def test_predictors_zero_safe_and_training_only_categories(kind):
    cases,events,end=synthetic_source();f=AsOfSource(cases,events,end).snapshot(end,2)
    train=f.iloc[:100];future=f.iloc[100:120].copy();future['application_type']='unseen';future['group']='unseen'
    model=Predictor(kind=kind).fit(train)
    assert 'unseen' not in model.training_groups
    p=model.predict(future)
    assert np.isfinite(p).all() and ((p>=0)&(p<=1)).all()


def test_all_controllers_complete_and_predictions_are_unique():
    cases,events,end=synthetic_source();r=replay(AsOfSource(cases,events,end),CFG,METHOD,max_decisions=8)
    assert set(r['decisions'].controller)==set(CFG.controllers)
    assert not r['predictions'].duplicated(['case_id','controller']).any()
    assert (r['predictions'].model_available_at<=r['predictions'].predicted_at).all()
    assert r['decisions'].query("controller=='B1'").executed_update.any()
    assert not r['decisions'].query("controller in ['B0','E']").executed_update.any()
    for at,f in r['memberships'].groupby('decision_at'):
        assert not set(f.query("role=='train'").case_id)&set(f.query("role=='validation'").case_id)
        assert f.label_mature_at.le(at).all()


def test_replay_outputs_deterministic():
    cases,events,end=synthetic_source();source=AsOfSource(cases,events,end)
    a=replay(source,CFG,METHOD,max_decisions=2);b=replay(source,CFG,METHOD,max_decisions=2)
    for key in a:pd.testing.assert_frame_equal(a[key],b[key])


def test_fixed_reference_mode_and_group_only_sensitivity_run():
    cases,events,end=synthetic_source()
    r=replay(AsOfSource(cases,events,end),replace(CFG,reference_mode='fixed',feature_policy='group_only_assumption'),METHOD,max_decisions=3)
    assert len(r['decisions'])==27


def test_interval_is_paired_bounded_and_widens_with_multiplicity():
    x=np.array([-.1,.1,-.2,.05]*100)
    ordinary=interval(x,.05);simultaneous=interval(x,.05/7)
    assert ordinary.delta==pytest.approx(x.mean())
    assert simultaneous.ci_high>ordinary.ci_high


def test_no_replay_before_warmup_or_beyond_capture():
    cases,events,end=synthetic_source();source=AsOfSource(cases,events,end)
    with pytest.raises(ValueError):source.snapshot(end+pd.Timedelta(days=1),2)
    with pytest.raises(ValueError):replay(source,CFG,METHOD,start=end)


def test_late_endpoint_remains_negative_after_full_capture():
    cases,events,end=synthetic_source();one=cases.iloc[:1].copy()
    event=pd.DataFrame({'case_id':one.case_id,'activity':'O_Accepted','timestamp':one.arrival+pd.Timedelta(days=3)})
    result=AsOfSource(one,event,end).snapshot(end,2)
    assert result.outcome.iloc[0]==0


def test_validation_rejects_training_case_overlap():
    from equidrift.models.validation import validate
    cases,events,end=synthetic_source();f=AsOfSource(cases,events,end).snapshot(end,2)
    train=f.iloc[:100];model=Predictor().fit(train)
    with pytest.raises(ValueError,match='overlap'):
        validate(model,model,train,train,end,bounds(end,CFG),CFG,'candidate','incumbent')


def test_simulated_passed_review_changes_the_actual_replay_predictor():
    start=pd.Timestamp('2016-01-01',tz='UTC');n=4000
    arrival=start+pd.to_timedelta(np.arange(n)*.02,unit='D')
    cases=pd.DataFrame({'case_id':[str(i) for i in range(n)],'arrival':arrival,
                        'group':np.where(np.arange(n)%2,'A','B'),'application_type':'new','requested_amount':1000})
    selected=arrival>=start+pd.Timedelta(days=20)
    events=pd.DataFrame({'case_id':cases.loc[selected,'case_id'],'activity':'O_Accepted','timestamp':arrival[selected]+pd.Timedelta(days=1)})
    cfg=replace(CFG,controllers=('E',),review_policy='simulate_passed')
    r=replay(AsOfSource(cases,events,start+pd.Timedelta(days=90)),cfg,METHOD,max_decisions=9)
    assert r['decisions'].executed_update.any()
    assert 'simulated_executed' in set(r['decisions'].status)
    assert r['predictions'].model_id.nunique()>1
    assert r['predictions'].probability.max()>.1

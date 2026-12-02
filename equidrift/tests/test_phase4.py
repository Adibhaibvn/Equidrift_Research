from pathlib import Path
import numpy as np
import pandas as pd
import pytest
import yaml
from equidrift.simulation.generator import generate
from equidrift.simulation.scenarios import SHARES
from equidrift.experiments.monitor import PrefixWindows,analyses,monitor
from equidrift.evaluation.detection import match_alerts
from equidrift.evaluation.uncertainty import wilson,paired_interval
from equidrift.replay.clock import ReplayConfig
from equidrift.replay.windows import AsOfSource,count_window
from equidrift.method.schema import MethodConfig

C=yaml.safe_load(Path('config/benchmark.yaml').read_text())


@pytest.mark.parametrize('scenario',[f'S{i}' for i in range(9)])
def test_generator_valid_reproducible_and_known_horizon(scenario):
    cfg={**C,'rate_per_day':4};a=generate(scenario,7,cfg);b=generate(scenario,7,cfg)
    pd.testing.assert_frame_equal(a.cases,b.cases);pd.testing.assert_frame_equal(a.events,b.events)
    assert a.truth==b.truth
    assert a.cases.case_id.is_unique and len(a.cases)>0
    assert a.truth['maximum_positive_delay_days']<60
    assert a.events.timestamp.max()<a.capture_end
    assert a.truth['fine_outcome_mechanism_changed']==(scenario in ('S2','S3','S4','S5','S6'))


def test_expected_cancellation_and_coarse_mix_interpretation():
    assert SHARES[0]*C['effect']+SHARES[1]*(-C['effect']*SHARES[0]/SHARES[1])==pytest.approx(0)
    s=generate('S8',5,{**C,'rate_per_day':4})
    assert not s.truth['fine_outcome_mechanism_changed'] and s.truth['episodes']


@pytest.mark.parametrize('scenario',['S0','S2','S7'])
def test_prefix_windows_equal_event_asof_source(scenario):
    s=generate(scenario,8,{**C,'rate_per_day':4});prefix=PrefixWindows(s,60);source=AsOfSource(s.cases,s.events,s.capture_end)
    origin=pd.Timestamp(s.truth['origin'])
    for day in [180,270,360]:
        at=origin+pd.Timedelta(days=day);end=at-pd.Timedelta(days=60);start=end-pd.Timedelta(days=45)
        a=prefix.window(start,end);b=count_window(source.snapshot(at,60),start,end,'outcome',60)
        assert a.total==b.total
        for g,v in a.groups.items():
            assert v==b.groups.get(g,type(v)(0,0))


def test_no_future_event_perturbation_changes_prior_counts():
    s=generate('S0',9,{**C,'rate_per_day':4});a=PrefixWindows(s,60);at=pd.Timestamp(s.truth['origin'])+pd.Timedelta(days=180)
    before=a.window(at-pd.Timedelta(days=105),at-pd.Timedelta(days=60))
    s.events=pd.concat([s.events,pd.DataFrame({'case_id':s.cases.case_id,'activity':'O_Accepted','timestamp':s.capture_end})])
    after=PrefixWindows(s,60).window(at-pd.Timedelta(days=105),at-pd.Timedelta(days=60))
    assert before.total==after.total


def test_matching_keeps_misses_and_horizon_latency():
    episodes=[{'onset':210,'group':'A','next_onset':None},{'onset':210,'group':'B','next_onset':None}]
    result=match_alerts([{'day':220,'groups':['A']},{'day':280,'groups':['A']}],episodes,60,150)
    assert result['group_recall']==.5 and result['missed_group_episodes']==1
    assert result['false_localized_alerts']==1 and result['median_delay_detected_only']==70


def test_uncertainty_handles_zero_success_and_paired_identical_results():
    low,high=wilson(0,400);assert low==pytest.approx(0) and high>0
    mean,lo,hi=paired_interval([0]*20);assert (mean,lo,hi)==(0,0,0)


def test_seed_domains_disjoint_without_generating_heldout():
    dev=set(range(20))|set(range(*C['tuning_null_seeds']))|set(range(*C['tuning_drift_seeds']))
    assert not dev&set(range(*C['heldout_null_seeds']))
    assert not dev&set(range(*C['heldout_drift_seeds']))


def test_monitoring_reproducible_and_queue_has_no_execution_claim():
    cfg={**C,'rate_per_day':4};s=generate('S4',10,cfg);rcfg=ReplayConfig.load('config/replay.yaml');method=MethodConfig.load('config/method.yaml')
    cached=analyses(s,rcfg,method)
    a,_=monitor(s,cfg,rcfg,method,cached);b,_=monitor(s,cfg,rcfg,method,cached)
    assert a==b
    assert all('executed_updates' not in r for r in a)


@pytest.mark.parametrize('controller',['B3','B7'])
def test_calibrated_adapter_matches_individual_frozen_replay(controller):
    from dataclasses import replace
    from equidrift.experiments.predictive import calibrated_replay
    from equidrift.replay import engine
    cfg={**C,'onset_day':100,'effect':.20}
    s=generate('S2' if controller=='B3' else 'S1',17,cfg)
    source=AsOfSource(s.cases,s.events,s.capture_end)
    rcfg=replace(ReplayConfig.load('config/replay.yaml'),controllers=(controller,))
    method=MethodConfig.load('config/method.yaml')
    selection={'E':{'q':.05,'material_effect':.03,'cusum_threshold':100},
               controller:{'q':.001,'material_effect':.01,'cusum_threshold':25}}
    original=engine.Controller
    adapted=calibrated_replay(source,rcfg,method,selection,max_decisions=6)
    assert engine.Controller is original
    direct=engine.replay(source,replace(rcfg,cusum_threshold=25),replace(method,q=.001,material_effect=.01),max_decisions=6)
    for key in ['decisions','predictions','scored_predictions']:
        pd.testing.assert_frame_equal(adapted[key],direct[key])

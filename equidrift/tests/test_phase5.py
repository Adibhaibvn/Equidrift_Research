from pathlib import Path
import numpy as np
import pandas as pd
import pytest
import yaml
from equidrift.evaluation.prediction import metrics,paired_summary,recovery_table,resample_means,paired_arrays,gap_intervals
from equidrift.evaluation.calibration import reliability,calibration_fit
from equidrift.evaluation.power import required_per_arm,finite_power
from equidrift.experiments.real_log import designs,tuned_factory
from equidrift.replay.clock import ReplayConfig
from equidrift.replay.windows import AsOfSource


def frame(p=(.8,.8,.2,.2),y=(1,0,1,0),groups=('A','A','B','B')):
    return pd.DataFrame(dict(case_id=[str(i) for i in range(len(p))],
                             arrival=pd.date_range('2016-01-01',periods=len(p),tz='UTC'),
                             group=groups,outcome=y,probability=p))


def test_metrics_macro_weighted_and_aggregate_are_distinct():
    f=frame((.8,.8,.8,.2),(1,1,1,1),('A','A','A','B'));m=metrics(f)
    assert m['macro_group_error']==pytest.approx(.5)
    assert m['weighted_group_error']==pytest.approx(.35)
    assert m['brier']==pytest.approx(.19)


def test_negative_recovery_retained_and_cutoff_exclusions_explicit():
    stale=frame((.55,)*4,(0,1,0,1));new=frame((.8,)*4,(0,1,0,1))
    rows,gap=recovery_table(new,stale,[.02,.1],100)
    assert rows[0]['recovery']==pytest.approx(-5)
    assert gap[0]['full_family_AEG']==pytest.approx(0)
    assert gap[1]['full_family_AEG'] is None
    assert gap[1]['excluded_groups']=='A;B'


def test_near_zero_recovery_not_divided():
    f=frame((.5,)*4,(0,1,0,1));rows,gap=recovery_table(f,f,[.02],100)
    assert all(r['recovery'] is None for r in rows)


def test_joint_gap_retains_fixed_eligibility_and_identical_predictions():
    f=frame((.55,.55,.5,.5),(0,1,0,1))
    result=gap_intervals(f,f,[.02],500)[0]
    assert result['eligible_subset_gap']==0 and result['ci_low']==result['ci_high']==0
    assert not result['full_family_supported'] and result['valid_draws']>0


def test_pairing_rejects_different_endpoint():
    a=frame();b=frame(y=(0,0,1,0))
    with pytest.raises(ValueError,match='endpoint'):paired_arrays(a,b)


def test_pairing_rejects_missing_case():
    with pytest.raises(ValueError,match='identical'):paired_arrays(frame().iloc[:3],frame())


@pytest.mark.parametrize('block',[None,7,28])
def test_identical_predictions_have_exact_zero_paired_loss(block):
    f=frame();rows=paired_summary(f,f,100,block_days=block)
    assert all(r['estimate']==r['ci_low']==r['ci_high']==0 for r in rows)


def test_block_resampling_weights_cases_not_block_means():
    times=pd.to_datetime(['2016-01-01','2016-01-01','2016-02-01'],utc=True)
    draws=resample_means([0,0,1],times,1000,block_days=7)
    assert set(np.unique(draws))=={0,1/3,1}
    nanos=resample_means([0,0,1],times.as_unit('ns'),1000,block_days=7)
    micros=resample_means([0,0,1],times.as_unit('us'),1000,block_days=7)
    np.testing.assert_array_equal(nanos,micros)


def test_multiplicity_intervals_are_wider():
    a=frame();b=frame((.4,)*4)
    a1=paired_summary(a,b,500,alpha=.05)[0];a2=paired_summary(a,b,500,alpha=.05/7)[0]
    assert a2['ci_low']<=a1['ci_low']<=a1['ci_high']<=a2['ci_high']


def test_reliability_probability_one_in_last_bin():
    f=frame((0,1,.5,.99));bins=reliability(f)
    assert sum(b['n'] for b in bins)==4
    assert max(b['bin'] for b in bins)==9


def test_calibration_sparse_slope_abstains():
    assert calibration_fit(frame())['slope'] is None


def test_calibration_constant_predictions_abstain():
    f=pd.concat([frame((.5,)*4)]*100,ignore_index=True)
    assert calibration_fit(f)['status'].startswith('unsupported')


def test_literal_power_arithmetic():
    assert required_per_arm()==pytest.approx(5716.519316221726)
    assert required_per_arm(alpha=.05/8)>required_per_arm(alpha=.1/6)
    assert finite_power(100,100,.55,.58,.05)<finite_power(10000,10000,.55,.58,.05)


def test_power_requires_both_finite_arms():
    with pytest.raises(ValueError):finite_power(0,100,.55,.58,.05)


def test_design_is_targeted_and_all_requested_sensitivities_present():
    settings=yaml.safe_load(Path('config/phase5.yaml').read_text());d=designs(settings)
    assert len(d)==22 and len({r['name'] for r in d})==22
    assert {'horizon_days_45','horizon_days_75','q_0.1','group_support_5','segmentation_debt_other'}.issubset({r['name'] for r in d})
    assert settings['power_seeds'][0]>=202000


def test_inner_tuning_uses_mature_labels_and_past_cases():
    n=500;arrival=pd.date_range('2016-01-01',periods=n,freq='12h',tz='UTC')
    cases=pd.DataFrame(dict(case_id=[str(i) for i in range(n)],arrival=arrival,group=np.where(np.arange(n)%2,'A','B'),
                            application_type='New credit',requested_amount=1000+np.arange(n)))
    events=pd.DataFrame(dict(case_id=cases.iloc[::2].case_id,activity='O_Accepted',timestamp=arrival[::2]+pd.Timedelta(days=2)))
    data=AsOfSource(cases,events,arrival.max()+pd.Timedelta(days=61));cfg=ReplayConfig()
    outer=data.snapshot(data.end,60).iloc[-180:];log=[]
    model=tuned_factory(data,cfg,dict(inner_validation_fraction=.2,inner_C_grid=[.1,1]),log)().fit(outer)
    assert model.C in (.1,1) and log[-1]['n_train']==180
    assert all(pd.Timestamp(r['train_end'])+pd.Timedelta(days=60)<=pd.Timestamp(r['inner_validation_at']) for r in log if r['role']=='inner')
    assert set(model.training_ids)==set(outer.case_id)

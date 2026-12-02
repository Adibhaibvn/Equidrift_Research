from datetime import datetime, timezone
import gzip

import pandas as pd
import pytest

from equidrift.data.ingest import iter_traces, timestamp, ingest
from equidrift.data.outcomes import fixed_horizon_labels
from equidrift.data.cohorts import assign_groups, period_labels


def test_namespace_parser_preserves_order_types_and_offer_ids(tmp_path):
    path=tmp_path/'mini.xes.gz'
    body='''<log xmlns="http://www.xes-standard.org/">
    <trace><string key="concept:name" value="case1"/><float key="RequestedAmount" value="2000"/>
    <event><string key="concept:name" value="O_Create Offer"/><string key="EventID" value="o1"/>
    <date key="time:timestamp" value="2016-01-01T01:00:00+01:00"/><boolean key="Selected" value="false"/></event>
    <event><string key="concept:name" value="O_Accepted"/><string key="OfferID" value="o1"/>
    <date key="time:timestamp" value="2016-01-01T00:00:00Z"/></event></trace>
    <trace><string key="concept:name" value="case2"/><event><string key="concept:name" value="A_Cancelled"/>
    <date key="time:timestamp" value="2016-01-02T00:00:00Z"/></event></trace></log>'''
    with gzip.open(path,'wt') as f:f.write(body)
    traces=list(iter_traces(path))
    assert len(traces)==2
    assert traces[0][0]['RequestedAmount']==2000.
    assert traces[0][1][0]['Selected'] is False
    dest=tmp_path/'out'; result=ingest(path,dest)
    events=pd.read_parquet(dest/'events.parquet')
    assert result['events']==3
    assert events.offer_id.iloc[:2].tolist()==['o1','o1']
    assert events.timestamp.iloc[0]==events.timestamp.iloc[1]
    assert events.event_index.tolist()==[0,1,0]


def test_duplicate_xes_attributes_fail(tmp_path):
    path=tmp_path/'bad.xes'
    path.write_text('<log><trace><string key="concept:name" value="a"/><string key="concept:name" value="b"/></trace></log>')
    with pytest.raises(ValueError,match='Duplicate'):
        list(iter_traces(path))


def test_naive_timestamp_rejected():
    with pytest.raises(ValueError,match='timezone'):
        timestamp('2016-01-01T00:00:00')


def label_cases():
    arrival=pd.to_datetime(['2016-01-01','2016-01-01','2016-01-02','2016-01-01'],utc=True)
    return pd.DataFrame({'case_id':['boundary','late','immature_positive','negative'],
                         'arrival':arrival,'group':['a']*4,
                         'accepted_at':pd.to_datetime(['2016-03-01','2016-03-02','2016-01-03',None],utc=True),
                         'rework_at':pd.to_datetime([None]*4,utc=True)})


def test_common_maturity_including_early_positive_and_endpoint_boundary():
    result=fixed_horizon_labels(label_cases(),pd.Timestamp('2016-03-01',tz='UTC'),60)
    assert result.outcome.iloc[0]==1  # exact 60-day boundary in leap year
    assert result.outcome.iloc[1]==0  # eventual acceptance after the defined horizon
    assert pd.isna(result.outcome.iloc[2])  # early positive not admitted before common maturity
    assert result.outcome.iloc[3]==0
    assert result.inclusion_reason.iloc[2]=='insufficient_followup'


def test_observation_end_before_maturity_never_yields_negative_label():
    result=fixed_horizon_labels(label_cases(),pd.Timestamp('2016-02-01',tz='UTC'),60)
    assert result.outcome.isna().all()
    assert not result.eligible.any()


def test_periods_exclude_december_and_use_half_open_boundary():
    p={'pre_start':'2016-01-01T00:00:00Z','split':'2016-06-01T00:00:00Z','post_end_exclusive':'2016-12-01T00:00:00Z'}
    result=period_labels(pd.Series(pd.to_datetime(['2016-05-31','2016-06-01','2016-12-01'],utc=True)),p)
    assert result.tolist()==['pre_Jan_May','post_Jun_Nov','outside_comparison']


def test_unknown_group_not_silently_reassigned_and_mapping_disjoint():
    assert assign_groups(pd.Series(['Car','Business goal',None]),{'Car':['Car']}).tolist()==['Car','Unmapped','Unmapped']
    with pytest.raises(ValueError,match='Overlapping'):
        assign_groups(pd.Series(['Car']),{'a':['Car'],'b':['Car']})


def test_real_data_integrity_if_prepared():
    from pathlib import Path
    p=Path('data/processed/cases.parquet')
    if not p.exists():pytest.skip('Run prepare for the real-data integration check')
    cases=pd.read_parquet(p);labels=pd.read_parquet('data/processed/labels.parquet')
    assert len(cases)==31509
    assert cases.case_id.is_unique
    assert cases.event_count.sum()==1202267
    assert not cases.group.eq('Unmapped').any()
    assert not labels.duplicated(['case_id','horizon_days']).any()
    assert labels.groupby('horizon_days').eligible.sum().to_dict()=={45:30535,60:29369,75:28104}
    assert labels.loc[~labels.eligible,'outcome'].isna().all()
    assert cases.feature_available_at.isna().all()  # no invented attribute timestamps


def test_no_outcome_variation_does_not_produce_nan_significance():
    from equidrift.audit.original_results import contrast
    data=pd.DataFrame({'period':['pre_Jan_May']*20+['post_Jun_Nov']*20,'y':[0]*40})
    result=contrast(data,'y')
    assert result['p']==1
    assert result['change_pp']==0
    assert result['ci95_low_pp']<0<result['ci95_high_pp']


def test_sparse_group_uses_exact_test():
    from equidrift.audit.original_results import contrast
    data=pd.DataFrame({'period':['pre_Jan_May']*20+['post_Jun_Nov']*11,'y':[1]*6+[0]*14+[1]*2+[0]*9})
    result=contrast(data,'y')
    assert result['test']=='fisher_exact_two_sided_sparse'
    assert 0<=result['p']<=1

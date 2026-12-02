"""Deterministic scientific examples and a previously-exposed real-log integration.

These are diagnostic examples, not held-out detector performance benchmarks.
Run: PYTHONPATH=src .venv/bin/python -m equidrift.method.demo
"""
from dataclasses import asdict,replace
from datetime import datetime,timedelta,timezone
import argparse
import json
from pathlib import Path

import pandas as pd

from .schema import MethodConfig,BinaryCounts,Window
from .analyzer import analyze
from .ratifier import Ratifier
from .records import RecordLog,canonical


AT=datetime(2016,6,1,tzinfo=timezone.utc)


def fixture_pair(rates0=(.4,.6),rates1=(.5,.5),n0=(10000,10000),n1=(12000,8000),kpi='outcome'):
    r=Window(kpi,AT-timedelta(days=160),AT-timedelta(days=115),
             {g:BinaryCounts(n,int(round(n*p))) for g,n,p in zip(('A','B'),n0,rates0)})
    c=Window(kpi,AT-timedelta(days=115),AT-timedelta(days=70),
             {g:BinaryCounts(n,int(round(n*p))) for g,n,p in zip(('A','B'),n1,rates1)})
    return r,c


def examples(config):
    fixture_config=replace(config,declared_groups=('A','B'))
    mixed=fixture_pair()
    new_r,new_c=fixture_pair()
    new_c=replace(new_c,groups={'A':new_c.groups['A'],'C':new_c.groups['B']})
    near_r,near_c=fixture_pair(rates1=(.4,.6),n0=(10000000,10000000),n1=(10000000,10000000))
    near_c=replace(near_c,groups={'A':BinaryCounts(10000000,4000001),'B':near_c.groups['B']})
    cases={
        'opposing_shift_changed_mix':mixed,
        'opposing_shift_unchanged_mix':fixture_pair(n1=(10000,10000)),
        'pure_mix':fixture_pair(rates1=(.4,.6),n1=(16000,4000)),
        'pure_within':fixture_pair(rates1=(.5,.7),n1=(10000,10000)),
        'no_change':fixture_pair(rates1=(.4,.6),n1=(10000,10000)),
        'new_and_disappearing_groups':(new_r,new_c),
        'sparse_group':fixture_pair(rates1=(.9,.6),n0=(20,10000),n1=(20,10000)),
        'near_zero_magnitude':(near_r,near_c),
    }
    return fixture_config,cases


def run(config_path='config/method.yaml',output_dir='outputs/phase2'):
    config=MethodConfig.load(config_path);out=Path(output_dir);out.mkdir(parents=True,exist_ok=True)
    cfg,cases=examples(config);rows=[]
    for name,pair in cases.items():
        dest=out/'examples'/name;dest.mkdir(parents=True,exist_ok=True)
        logpath=dest/'records.jsonl';logpath.unlink(missing_ok=True)
        log=RecordLog(logpath);ratifier=Ratifier(cfg,log,target=name)
        a=analyze({'outcome':pair},AT,cfg);decision=ratifier.process(a);d=a.decompositions['outcome']
        evidence={'kind':'constructed_diagnostic_example','analysis':a.to_dict(),'decision':decision}
        (dest/'evidence.json').write_text(canonical(evidence)+'\n')
        ratifier.save_state(dest/'state.json')
        restored=Ratifier.load_state(dest/'state.json',cfg,RecordLog(logpath))
        if restored.process(a)!=decision:raise AssertionError('Checkpoint resume is not idempotent')
        rows.append({'example':name,'delta_total':d.total,'delta_mix':d.mix,'delta_within':d.within,
                     'delta_interaction':d.interaction,'csr':d.csr,'csr_status':d.csr_status,
                     'noncancelling_within':d.noncancelling_within,
                     'material_subgroups':len(a.material_subgroups),'decision':decision['status'],
                     'reanchor_allowed':decision['reanchor_allowed'],'executed_update':decision['executed_update']})
    # Optional second KPI is evaluated under a single combined hypothesis family.
    multi=replace(cfg,enabled_kpis=('outcome','rework'))
    m=analyze({'outcome':fixture_pair(rates1=(.4,.6),n1=(16000,4000)),
               'rework':fixture_pair(rates1=(.55,.75),n1=(16000,4000),kpi='rework')},AT,multi)
    multi_decision=Ratifier(multi).process(m)
    (out/'multi_kpi_evidence.json').write_text(canonical({'analysis':m.to_dict(),'decision':multi_decision})+'\n')
    pd.DataFrame(rows).to_csv(out/'method_examples.csv',index=False)
    cp=Path('data/processed/cases.parquet');lp=Path('data/processed/labels.parquet')
    if cp.exists() and lp.exists():
        data=pd.read_parquet(cp);labels=pd.read_parquet(lp)
        data=data.merge(labels.loc[labels.horizon_days.eq(60)&labels.eligible,['case_id','outcome']],on='case_id',validate='one_to_one')
        windows=[]
        for start,end,period in [('2016-01-01','2016-06-01','pre_Jan_May'),('2016-06-01','2016-12-01','post_Jun_Nov')]:
            frame=data.loc[data.period.eq(period)]
            counts={str(g):BinaryCounts(len(f),int(f.outcome.sum())) for g,f in frame.groupby('group')}
            windows.append(Window('outcome',pd.Timestamp(start,tz='UTC').to_pydatetime(),pd.Timestamp(end,tz='UTC').to_pydatetime(),counts))
        at=datetime(2017,2,1,14,11,3,499000,tzinfo=timezone.utc)
        a=analyze({'outcome':tuple(windows)},at,config)
        result=Ratifier(config).process(a)
        (out/'real_log_integration.json').write_text(canonical({'kind':'exploratory_integration_using_previously_viewed_descriptive_contrast',
                                                               'analysis':a.to_dict(),'decision':result})+'\n')
    print(pd.DataFrame(rows)[['example','csr_status','decision','material_subgroups']].to_string(index=False))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--config',default='config/method.yaml');p.add_argument('--output-dir',default='outputs/phase2')
    a=p.parse_args();run(a.config,a.output_dir)

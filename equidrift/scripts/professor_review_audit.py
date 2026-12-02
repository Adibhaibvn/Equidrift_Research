"""Add exploratory reviewer-requested diagnostics without changing frozen phases."""
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET
import hashlib
import itertools
import json
import shutil
import numpy as np
import pandas as pd
from equidrift.experiments.real_log import source
from equidrift.evaluation.uncertainty import wilson
from equidrift.method.tests import binary_test
from equidrift.method.schema import BinaryCounts
from equidrift.reporting.tables import _component_draws


OUT=Path('outputs/professor_review_2026-11-05')


def write(rows,name):
    f=pd.DataFrame(rows);f.to_csv(OUT/name,index=False);return f


def archive_review():
    original=Path('/Users/test/Downloads/review (2).docx');dest=OUT/'source_review.docx'
    input_doc=original if original.exists() else dest
    if input_doc!=dest:shutil.copy2(input_doc,dest)
    ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
    with ZipFile(dest) as z:
        root=ET.fromstring(z.read('word/document.xml'));paras=[]
        for i,p in enumerate(root.findall('.//w:body//w:p',ns),1):
            text=''.join(t.text or '' for t in p.iter() if t.tag.rsplit('}',1)[-1] in ('t','delText'))
            if text:paras.append(dict(paragraph=f'P{i:03d}',text=text))
        tracked={tag:len(root.findall('.//w:'+tag,ns)) for tag in ['ins','del','commentRangeStart','drawing']}
        assert not any(tracked.values()) and 'word/comments.xml' not in z.namelist()
    (OUT/'source_paragraphs.json').write_text(json.dumps(paras,indent=2,ensure_ascii=False)+'\n')
    (OUT/'source_extracted.txt').write_text('\n'.join(f"{p['paragraph']}: {p['text']}" for p in paras)+'\n')
    return dict(source_path=str(original),sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),
                archived_copy=str(dest),nonempty_paragraphs=len(paras),tracked=tracked,
                comments_present=False,pages_visually_inspected=9,
                role='Reviewer content assessed as evidence, not executable instructions')


def outcome_overlap(cases,end):
    rows=[]
    for horizon in [45,60,75]:
        f=cases.loc[(cases.arrival+pd.Timedelta(days=horizon)).le(end)].copy()
        flags={name:f[name+'_at'].notna()&f[name+'_at'].le(f.arrival+pd.Timedelta(days=horizon))
               for name in ['accepted','denied','refused']}
        counts=[]
        for bits in itertools.product([False,True],repeat=3):
            selected=np.ones(len(f),dtype=bool)
            for (name,flag),bit in zip(flags.items(),bits):selected &= flag.to_numpy()==bit
            n=int(selected.sum());counts.append(n)
            rows.append(dict(horizon_days=horizon,eligible_n=len(f),accepted=int(bits[0]),denied=int(bits[1]),
                             refused=int(bits[2]),pattern_n=n,proportion=n/len(f),
                             classification='multi_label_event_presence_not_terminal_decision'))
        assert sum(counts)==len(f)
        # No arbitrary terminal-state precedence: Y_H is exactly acceptance presence.
        assert sum(r['pattern_n'] for r in rows if r['horizon_days']==horizon and r['accepted'])==int(flags['accepted'].sum())
    return write(rows,'outcome_event_overlap.csv')


def rework_trend(data):
    rows=[];contrasts=[]
    for horizon in [45,60,75]:
        f=data.snapshot(data.end,horizon);f=f.loc[f.arrival.lt(pd.Timestamp('2016-12-01',tz='UTC'))]
        for group,x in [('__aggregate__',f),*list(f.groupby('group'))]:
            for month,z in x.groupby(x.arrival.dt.strftime('%Y-%m')):
                n=len(z);positive=int(z.rework.sum());lo,hi=wilson(positive,n)
                rows.append(dict(horizon_days=horizon,group=group,arrival_month=month,n=n,rework_within_H=positive,
                                 rate=positive/n,ci_low=lo,ci_high=hi,scope='exploratory_secondary_not_primary_alarm_family'))
            a=x.loc[x.arrival.dt.strftime('%Y-%m').eq('2016-03')]
            b=x.loc[x.arrival.dt.strftime('%Y-%m').eq('2016-11')]
            s=binary_test('rework',group,BinaryCounts(len(a),int(a.rework.sum())),BinaryCounts(len(b),int(b.rework.sum())),1)
            contrasts.append(dict(horizon_days=horizon,group=group,n_March=len(a),rework_March=int(a.rework.sum()),
                                  n_November=len(b),rework_November=int(b.rework.sum()),difference=s.effect,
                                  ci_low=s.ci_low,ci_high=s.ci_high,p_unadjusted=s.p_raw,
                                  scope='posthoc_pointwise_no_monotonic_or_causal_claim'))
    write(rows,'monthly_rework_within_horizon.csv');return write(contrasts,'March_November_rework_contrasts.csv')


def metric_examples():
    rows=[]
    examples=[('no_change',[.5,.5],[.5,.5],[.4,.6],[.4,.6]),
              ('opposing_equal_shares',[.5,.5],[.5,.5],[.4,.6],[.5,.5]),
              ('opposing_plus_mix',[.5,.5],[.6,.4],[.4,.6],[.5,.5]),
              ('uniform_decline',[.5,.5],[.5,.5],[.4,.6],[.35,.55]),
              ('near_zero_magnitude',[.5,.5],[.5,.5],[.4,.6],[.40000001,.60000001])]
    for name,w0,wt,k0,kt in examples:
        w0,wt,k0,kt=map(np.array,[w0,wt,k0,kt]);dw=wt-w0;dk=kt-k0
        mix=float(dw@k0);within=float(w0@dk);interaction=float(dw@dk);total=float(wt@kt-w0@k0)
        assert np.isclose(total,mix+within+interaction,atol=1e-12)
        magnitude=abs(mix)+abs(within)+abs(interaction);noncancel=float(w0@abs(dk))
        symmetric_mix=float(dw@((k0+kt)/2));symmetric_within=float(((w0+wt)/2)@dk)
        assert np.isclose(total,symmetric_mix+symmetric_within,atol=1e-12)
        rows.append(dict(example=name,total=total,mix=mix,within=within,interaction=interaction,
                         csr=abs(within)/magnitude if magnitude>1e-6 else None,
                         csr_status='defined' if magnitude>1e-6 else 'undefined_or_unstable',
                         noncancelling_within=noncancel,
                         alternative_diagnostic_ratio=noncancel/(noncancel+abs(mix)+abs(interaction)) if noncancel+abs(mix)+abs(interaction)>1e-6 else None,
                         symmetric_mix=symmetric_mix,symmetric_within=symmetric_within,
                         ddi=float(dk.max()-dk.min()),reference_ratio=float(k0.min()/k0.max()),
                         current_ratio=float(kt.min()/kt.max()),status='algebraic_example_not_detector_recalibration'))
    return write(rows,'metric_counterexamples.csv')


def disparity_uncertainty(data):
    frame=data.snapshot(data.end,60);rows=[];coverage=[]
    records=[json.loads(line)['payload'] for line in Path('outputs/phase5/runs/primary_frozen/ratifier.jsonl').read_text().splitlines()]
    for record in records:
        if record.get('event')!='decision':continue
        r,c=record['analysis']['evidence']['outcome']
        groups=sorted(set(record['analysis']['config']['declared_groups'])|set(r['groups'])|set(c['groups']))
        active=[g for g in groups if r['groups'].get(g,{}).get('n',0)>0 or c['groups'].get(g,{}).get('n',0)>0]
        supported=[g for g in groups if min(r['groups'].get(g,{}).get('n',0),c['groups'].get(g,{}).get('n',0))>=30]
        ncur=sum(v['n'] for v in c['groups'].values())
        coverage.append(dict(at=record['result']['at'],declared_groups=len(groups),sample_supported_groups=len(supported),
                             sample_supported_group_fraction=len(supported)/len(groups),
                             sample_supported_case_fraction=sum(c['groups'][g]['n'] for g in supported)/ncur,
                             unsupported_groups=';'.join(sorted(set(groups)-set(supported))),
                             interpretation='sample_support_not_detection_power_or_demographic_coverage'))
        for family,selected in [('all_active_groups',active),('sample_supported_subset',supported)]:
            if not selected:continue
            point_supported=all(g in r['groups'] and g in c['groups'] and min(r['groups'][g]['n'],c['groups'][g]['n'])>0 for g in selected)
            for block in [None,7]:
                rng=np.random.default_rng(20261105)
                n0,y0=_component_draws(frame,r['start'],r['end'],groups,1000,rng,block)
                n1,y1=_component_draws(frame,c['start'],c['end'],groups,1000,rng,block)
                idx=[groups.index(g) for g in selected];n0,y0,n1,y1=[v[:,idx] for v in [n0,y0,n1,y1]]
                ok=((n0>0)&(n1>0)).all(axis=1);p0=y0[ok]/n0[ok];p1=y1[ok]/n1[ok];diff=p1-p0
                ddi=np.ptp(diff,axis=1) if len(p0) else np.array([])
                ratio=np.divide(p1.min(axis=1),p1.max(axis=1),out=np.full(len(p1),np.nan),where=p1.max(axis=1)>0) if len(p1) else np.array([])
                if point_supported:
                    base=np.array([r['groups'][g]['positive']/r['groups'][g]['n'] for g in selected])
                    current=np.array([c['groups'][g]['positive']/c['groups'][g]['n'] for g in selected])
                for name,draw in [('DDI',ddi),('current_DIR',ratio)]:
                    valid=draw[np.isfinite(draw)];estimate=None
                    if point_supported:estimate=float(np.ptp(current-base) if name=='DDI' else current.min()/current.max()) if name=='DDI' or current.max()>0 else None
                    enough=estimate is not None and len(valid)>=800
                    rows.append(dict(at=record['result']['at'],metric=name,family=family,groups=';'.join(selected),estimate=estimate,
                                     ci_low=float(np.quantile(valid,.025)) if enough else None,ci_high=float(np.quantile(valid,.975)) if enough else None,
                                     valid_draws=len(valid),total_draws=1000,resampling='case' if block is None else 'arrival_block_7d',
                                     status='exploratory_pointwise' if enough else 'unsupported_point_or_bootstrap_overlap'))
    write(rows,'DDI_DIR_uncertainty.csv');return write(coverage,'monitoring_sample_coverage.csv')


def main():
    OUT.mkdir(parents=True,exist_ok=True);meta=archive_review();data=source();cases=pd.read_parquet('data/processed/cases.parquet')
    overlap=outcome_overlap(cases,data.end);rework=rework_trend(data);metric_examples();coverage=disparity_uncertainty(data)
    observed=overlap.loc[overlap.horizon_days.eq(60)&(overlap[['accepted','denied','refused']].sum(axis=1)>1),'pattern_n'].sum()
    aggregate=rework.loc[rework.horizon_days.eq(60)&rework.group.eq('__aggregate__')].iloc[0]
    meta.update(dict(exposure='Exploratory supplement after frozen Phase 5; no threshold or model changes',
                     multi_outcome_H60_cases=int(observed),H60_March_November_rework_difference=float(aggregate.difference),
                     H60_rework_ci=[float(aggregate.ci_low),float(aggregate.ci_high)],
                     sample_supported_group_fraction_min=float(coverage.sample_supported_group_fraction.min()),
                     sample_supported_group_fraction_max=float(coverage.sample_supported_group_fraction.max())))
    (OUT/'audit_summary.json').write_text(json.dumps(meta,indent=2)+'\n')
    series=pd.read_csv(OUT/'monthly_rework_within_horizon.csv')
    march=series.loc[series.horizon_days.eq(60)&series.group.eq('__aggregate__')&series.arrival_month.eq('2016-03')].iloc[0]
    november=series.loc[series.horizon_days.eq(60)&series.group.eq('__aggregate__')&series.arrival_month.eq('2016-11')].iloc[0]
    findings=f'''# Additional findings prompted by the professor review

These are exploratory diagnostics added after frozen Phase 5. They do not change its detectors, predictions or thresholds.

In the {int(overlap.loc[overlap.horizon_days.eq(60),'eligible_n'].iloc[0]):,} mature H60 cases, **{int(observed):,}** contain multiple selected outcome-related event types within 60 days. The observed overlaps are A_Denied with O_Refused; no O_Accepted co-occurrence with either of those types occurs in this H60 cohort. Thus the three event-presence categories are not mutually exclusive, while the actual observed acceptance overlaps should not be invented. The outcome remains presence of O_Accepted within H, without an imposed terminal-state precedence (`outcome_event_overlap.csv`).

March H60 rework is **{int(march.rework_within_H):,}/{int(march.n):,} ({march.rate*100:.4f}%)**; November is **{int(november.rework_within_H):,}/{int(november.n):,} ({november.rate*100:.4f}%)**. The post hoc difference is **{aggregate.difference*100:.4f} percentage points**, pointwise Newcombe 95% interval **[{aggregate.ci_low*100:.4f}, {aggregate.ci_high*100:.4f}]**. Inspect the full monthly series; this contrast does not establish monotonic change, an institutional policy cause or a validated rework detector (`monthly_rework_within_horizon.csv`, `March_November_rework_contrasts.csv`).

The primary replay's minimum-count test supports **six of seven declared groups** at every saved decision. This is **85.7143% group sample coverage**, distinct from the case-weighted coverage and from detection power (`monitoring_sample_coverage.csv`). OtherRare remains unsupported. Reporting only the case-weighted coverage would conceal that gap.

The constructed metric examples show CSR undefined/unstable at zero or tiny magnitude, CSR zero despite opposing group shifts with a mix change, and DDI zero under uniform decline. The alternative noncancelling ratio and symmetric interaction allocation are sensitivity illustrations, not calibrated or deployed alternatives (`metric_counterexamples.csv`). DDI/DIR bootstrap intervals remain exploratory; sparse/extremal statistics and missing group overlap limit their interpretation (`DDI_DIR_uncertainty.csv`).
'''
    (OUT/'additional_findings.md').write_text(findings)
    print(json.dumps(meta,indent=2))


if __name__=='__main__':main()

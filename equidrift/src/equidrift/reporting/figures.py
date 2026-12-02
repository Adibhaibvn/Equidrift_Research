"""Numbered, CSV-backed scientific figures (PNG and editable SVG)."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates


def make_figures(out):
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    dest=out/'figures';dest.mkdir(exist_ok=True);index=[]
    def finish(fig,name,source,caption):
        fig.tight_layout()
        for ext in ('png','svg'):fig.savefig(dest/f'{name}.{ext}',dpi=180,bbox_inches='tight')
        plt.close(fig);index.append(dict(figure=name,source=source,caption=caption))
    snapshots=pd.read_parquet(out/'runs/primary_frozen/snapshots.parquet');s=snapshots.iloc[0]
    fig,ax=plt.subplots(figsize=(10,3.4))
    for i,(label,start,end) in enumerate([('Training',s.train_start,s.train_end),('Past validation',s.validation_start,s.validation_end),
                                         ('Reference',s.reference_start,s.reference_end),('Current',s.current_start,s.current_end)]):
        ax.barh(i,(end-start).total_seconds()/86400,left=mdates.date2num(start),height=.5,color=['#345995','#e79b38','#5d9b78','#a9669a'][i])
        ax.text(mdates.date2num(start),i+.32,f'{label}: {start:%d %b}–{end:%d %b}',fontsize=9)
    ax.axvline(mdates.date2num(s.decision_at),color='black',linestyle='--',label='First decision (29 Jun)')
    ax.annotate('60-day outcome maturity',xy=(mdates.date2num(s.decision_at),3),xytext=(mdates.date2num(s.current_end),3),arrowprops=dict(arrowstyle='<->'),va='center',fontsize=9)
    ax.xaxis_date();ax.xaxis.set_major_formatter(mdates.DateFormatter('%d %b'));ax.set_yticks([])
    ax.set_ylim(-.6,4);ax.legend(loc='lower right');ax.set_title('Figure 1. Historical cohorts at the first decision (2016)')
    finish(fig,'Fig1_cohort_timeline','runs/primary_frozen/snapshots.parquet','Half-open arrival windows; labels are usable only after H=60 days. Training and detection cohorts may overlap; future predictions do not.')
    data=pd.read_csv(out/'decomposition_uncertainty.csv');data=data.loc[data.resampling.eq('arrival_block_7d')]
    fig,ax=plt.subplots(figsize=(10,4))
    for key,color in [('mix','#345995'),('within','#a24b43'),('interaction','#5d9b78')]:
        x=data.loc[data.component.eq(key)].copy();t=pd.to_datetime(x['at'])
        ax.plot(t,x.estimate*100,label=key,color=color);ax.fill_between(t,x.ci_low*100,x.ci_high*100,color=color,alpha=.15)
    ax.axhline(0,color='gray',linewidth=.7);ax.set_ylabel('Contribution (percentage points)')
    ax.set_title('Figure 2. Rolling decomposition; pointwise 7-day-block intervals');ax.legend(ncol=3)
    finish(fig,'Fig2_decomposition','decomposition_uncertainty.csv','Intervals are descriptive, conditional on supported group overlap; missing intervals remain missing. Components do not identify institutional policy.')
    data=pd.read_csv(out/'period_group_effects.csv');data=data.loc[data.horizon_days.eq(60)&data.group.ne('__aggregate__')]
    fig,ax=plt.subplots(figsize=(8,4.5));y=np.arange(len(data));est=data.difference.to_numpy()*100
    ax.errorbar(est,y,xerr=np.array([data.difference-data.ci_low,data.ci_high-data.difference])*100,fmt='o',color='#345995',capsize=3)
    ax.set_yticks(y,data.group);ax.axvline(0,color='gray',linestyle='--');ax.set_xlabel('Jun–Nov minus Jan–May acceptance within 60 days (pp)')
    ax.set_title('Figure 3. Exploratory period contrasts; pointwise Newcombe 95% CIs')
    finish(fig,'Fig3_group_effects','period_group_effects.csv','Exact denominators and positives appear in the shared table; no intervention or causal policy interpretation.')
    fig,ax=plt.subplots(figsize=(10,4.5));ax.set_xlim(0,10);ax.set_ylim(0,5);ax.axis('off')
    boxes={'Observe':(1,2.6),'Insufficient evidence':(4,4.1),'Composition logged':(4,2.6),
           'Candidate validation':(4,.8),'Review queue':(7,.8),'Executed update':(9,2.6)}
    for label,(x,y) in boxes.items():
        ax.text(x,y,label,ha='center',va='center',bbox=dict(boxstyle='round,pad=.5',facecolor='#f2f5f9',edgecolor='#345995'),fontsize=10)
    for start,end,label,position in [((1.6,2.9),(3.1,3.85),'support guard',(2.25,3.65)),
                                    ((1.65,2.6),(3.0,2.6),'aggregate + low CSR',(2.25,2.9)),
                                    ((1.6,2.3),(3.1,1.1),'subgroup preserved',(2.3,1.5)),
                                    ((5.1,.8),(6.3,.8),'assessment',(5.7,1.1)),
                                    ((7.55,1.1),(8.6,2.3),'passed + explicit approval',(8.8,1.3))]:
        ax.annotate('',xy=end,xytext=start,arrowprops=dict(arrowstyle='->',color='#777'))
        ax.text(*position,label,ha='center',fontsize=8,bbox=dict(facecolor='white',edgecolor='none',pad=1))
    d=pd.read_csv(out/'ratifier_decisions.csv');counts=d.status.value_counts().to_dict()
    ax.text(5,4.9,'Figure 4. Ratifier pathways (simplified)',ha='center',fontsize=13)
    ax.text(5,-.05,f"Real log: {len(d)} decisions; {counts.get('requires_human_review',0)} review-required dates; 0 executed updates",ha='center',fontsize=10)
    finish(fig,'Fig4_ratifier_states','ratifier_decisions.csv; episodes_complete.json','Schematic of the implemented rules, not evidence of completed human reviews. Rejection, uncertainty and open-episode states are preserved in complete logs.')
    null=pd.read_csv('outputs/phase4/null_summary.csv')
    # Use raw metrics so figure construction does not depend on prior column aliases.
    raw=pd.read_csv('outputs/phase4/heldout_monitoring_metrics.csv');n=raw.loc[raw.scenario.eq('S0')].groupby('controller').stream_any_alarm.mean()
    fig,axes=plt.subplots(1,2,figsize=(11,4));names=['B2','B3','B4','B5','B6','B7','E']
    axes[0].bar(names,n.reindex(names)*100,color='#345995');axes[0].axhline(5,color='#a24b43',linestyle='--',label='Intended budget')
    axes[0].set_ylabel('Null streams with any alarm (%)');axes[0].legend()
    x=raw.loc[raw.scenario.isin(['S2','S3','S4','S5','S6'])].groupby(['scenario','controller']).group_recall.mean().unstack()
    for c in ['B3','B6','E']:axes[1].plot(x.index,x[c]*100,'o-',label=c)
    axes[1].set_ylim(0,100);axes[1].set_ylabel('Affected-group recall (%)');axes[1].legend()
    fig.suptitle('Figure 5. Preserved Phase 4 held-out failures and localization results')
    finish(fig,'Fig5_heldout_simulation','../phase4/heldout_monitoring_metrics.csv','400 independent null streams; 100 per drift scenario. All displayed detector false-alarm probabilities exceed 5%. Retained recall includes misses; intervals are in Phase 4 tables.')
    group=pd.read_csv(out/'group_performance.csv');fig,axes=plt.subplots(1,2,figsize=(12,4.5))
    for model,color in [('pooled','#345995'),('group_effects','#a24b43'),('group_interactions','#5d9b78')]:
        x=group.loc[group.run_id.eq('model_'+model)&group.cohort.eq('expanded')&group.controller.eq('B1')].sort_values('group')
        for ax,metric in zip(axes,['brier','aggregate_error']):ax.plot(x.group,x[metric],marker='o',label=model,color=color)
    for ax in axes:ax.tick_params(axis='x',rotation=40);ax.grid(axis='y',alpha=.2)
    axes[0].set_ylabel('Brier score');axes[1].set_ylabel('Absolute group mean(p−y)');axes[0].legend(fontsize=9)
    fig.suptitle('Figure 6. Future prediction: scheduled updates with past-only C tuning')
    finish(fig,'Fig6_future_group_performance','group_performance.csv','All model families use identical future cases; B1 schedule is fixed. Paired uncertainty and stale comparisons are saved separately. OtherRare estimates are sparse.')
    power=pd.read_csv(out/'rolling_power_summary.csv');fig,axes=plt.subplots(1,2,figsize=(10,4))
    for ax,scenario in zip(axes,['S2','S5']):
        x=power.loc[power.scenario.eq(scenario)&power.q.eq(.05)&power.controller.eq('E')]
        for w in [30,45,60]:
            z=x.loc[x.window_days.eq(w)].sort_values('effect');ax.plot(z.effect*100,z.recall*100,'o-',label=f'{w} days')
        ax.set_ylim(0,100);ax.set_xlabel('True within-group increase (pp)');ax.set_title(scenario+(': Unspecified (20.6%)' if scenario=='S2' else ': Leisure (2.9%)'))
    axes[0].set_ylabel('Detected within 150 onset-days (%)');axes[0].legend();fig.suptitle('Supplement S1. Rolling-detector power, including misses (q=.05)')
    finish(fig,'FigS1_rolling_power','rolling_power_summary.csv','40 paired independent streams per cell; H=60-day maturation. Full q sweep, Wilson intervals and paired E−B6 contrasts are in CSV outputs.')
    pd.DataFrame(index).to_csv(out/'exhibit_index.csv',index=False)

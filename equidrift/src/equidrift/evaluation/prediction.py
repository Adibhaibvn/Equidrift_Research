"""Out-of-time prediction metrics and conditional-on-prediction uncertainty."""
import numpy as np
import pandas as pd


def scored(frame):
    f=frame.dropna(subset=['outcome']).copy()
    f['residual']=f.probability-f.outcome
    f['brier_loss']=f.residual**2
    p=f.probability.clip(1e-15,1-1e-15)
    f['log_loss']=-(f.outcome*np.log(p)+(1-f.outcome)*np.log1p(-p))
    return f


def metrics(frame):
    f=scored(frame)
    groups=f.groupby('group').agg(n=('outcome','size'),citl=('residual','mean'),brier=('brier_loss','mean'))
    if f.empty:return {}
    return dict(n=len(f),positives=int(f.outcome.sum()),brier=f.brier_loss.mean(),log_loss=f.log_loss.mean(),
                signed_citl=f.residual.mean(),aggregate_error=abs(f.residual.mean()),
                macro_group_error=groups.citl.abs().mean(),
                weighted_group_error=np.average(groups.citl.abs(),weights=groups.n),
                worst_group_error=groups.citl.abs().max(),worst_group_brier=groups.brier.max())


def paired_arrays(updated,stale):
    cols=['case_id','arrival','group','outcome','probability']
    a=updated[cols].dropna(subset=['outcome']);b=stale[cols].dropna(subset=['outcome'])
    f=a.merge(b,on='case_id',suffixes=('_u','_s'),validate='one_to_one')
    if len(f)!=len(a) or len(f)!=len(b):raise ValueError('Paired predictions must have identical case sets')
    if not f.outcome_u.eq(f.outcome_s).all() or not f.group_u.eq(f.group_s).all():
        raise ValueError('Paired endpoint or group mismatch')
    return f


def resample_means(values,arrival,repeats=1000,seed=20261105,block_days=None):
    """Identical resampling weights for all columns, including paired residuals.

    Blocks are complete nonoverlapping arrival-date clusters, sampled with
    replacement; normalize by resampled cases, not equally weighted block means.
    """
    x=np.asarray(values,float)
    if x.ndim==1:x=x[:,None]
    if not len(x):return np.empty((0,x.shape[1]))
    rng=np.random.default_rng(seed)
    if block_days:
        t=pd.DatetimeIndex(arrival).as_unit('ns').asi8//(86400*10**9*block_days)
        _,index=np.unique(t,return_inverse=True)
        n=np.bincount(index);sums=np.zeros((len(n),x.shape[1]))
        np.add.at(sums,index,x)
        draws=rng.integers(0,len(n),(repeats,len(n)))
        return sums[draws].sum(axis=1)/n[draws].sum(axis=1)[:,None]
    result=[]
    # Bound memory even for long replay cohorts.
    for start in range(0,repeats,20):
        draws=rng.integers(0,len(x),(min(20,repeats-start),len(x)))
        result.append(x[draws].mean(axis=1))
    return np.concatenate(result)


def paired_summary(updated,stale,repeats=1000,seed=20261105,block_days=None,alpha=.05):
    f=paired_arrays(updated,stale)
    ru=(f.probability_u-f.outcome_u).to_numpy();rs=(f.probability_s-f.outcome_s).to_numpy()
    p=f.probability_u.clip(1e-15,1-1e-15);q=f.probability_s.clip(1e-15,1-1e-15);y=f.outcome_u
    ll=(-(y*np.log(p)+(1-y)*np.log1p(-p))+(y*np.log(q)+(1-y)*np.log1p(-q))).to_numpy()
    x=np.column_stack([ru**2-rs**2,ll,ru,rs]);draws=resample_means(x,f.arrival_u,repeats,seed,block_days)
    stats=[('brier_delta',x[:,0].mean(),draws[:,0]),('log_loss_delta',x[:,1].mean(),draws[:,1]),
           ('absolute_citl_delta',abs(ru.mean())-abs(rs.mean()),abs(draws[:,2])-abs(draws[:,3]))]
    return [dict(metric=name,n=len(f),estimate=point,ci_low=float(np.quantile(dist,alpha/2)),
                 ci_high=float(np.quantile(dist,1-alpha/2)),alpha=alpha,
                 resampling='case' if block_days is None else f'arrival_block_{block_days}d')
            for name,point,dist in stats]


def recovery_table(updated,stale,cutoffs=(.01,.02,.03),repeats=1000,seed=20261105):
    f=paired_arrays(updated,stale);rows=[];aggregates=[]
    for cutoff in cutoffs:
        recoveries={};agg=None
        for g,x in [('__aggregate__',f),*list(f.groupby('group_u'))]:
            ru=(x.probability_u-x.outcome_u).to_numpy();rs=(x.probability_s-x.outcome_s).to_numpy()
            eu,es=abs(ru.mean()),abs(rs.mean());eligible=es>=cutoff
            rec=(es-eu)/es if eligible else None
            draw=resample_means(np.column_stack([ru,rs]),x.arrival_u,repeats,seed)
            denom=abs(draw[:,1]);ok=denom>1e-12
            vals=(denom[ok]-abs(draw[ok,0]))/denom[ok] if eligible else np.array([])
            rows.append(dict(group=g,n=len(x),cutoff=cutoff,stale_error=es,updated_error=eu,
                             absolute_improvement=es-eu,eligible=eligible,recovery=rec,
                             ci_low=np.quantile(vals,.025) if len(vals) else None,
                             ci_high=np.quantile(vals,.975) if len(vals) else None,
                             valid_bootstrap_draws=len(vals),eligibility='fixed_point_estimate_set'))
            if g=='__aggregate__':agg=rec
            else:recoveries[g]=rec
        valid={g:r for g,r in recoveries.items() if r is not None}
        subset=agg-min(valid.values()) if agg is not None and valid else None
        aggregates.append(dict(cutoff=cutoff,aggregate_recovery=agg,
                               eligible_groups=';'.join(sorted(valid)),excluded_groups=';'.join(sorted(set(recoveries)-set(valid))),
                               worst_eligible_recovery=min(valid.values()) if valid else None,
                               eligible_subset_gap=subset,full_family_AEG=subset if len(valid)==len(recoveries) else None))
    return rows,aggregates


def gap_intervals(updated,stale,cutoffs,repeats=1000,seed=20261105,block_days=None):
    """Joint resampling preserves dependence between aggregate and group recovery.

    Eligibility is held at the observed set; undefined bootstrap denominators
    are counted explicitly rather than silently regularized or clipped.
    """
    f=paired_arrays(updated,stale);groups=sorted(f.group_u.unique())
    ru=(f.probability_u-f.outcome_u).to_numpy();rs=(f.probability_s-f.outcome_s).to_numpy()
    mask=f.group_u.to_numpy()[:,None]==np.array(groups)[None,:]
    x=np.column_stack([ru,rs,ru[:,None]*mask,rs[:,None]*mask,mask.astype(float)])
    draw=resample_means(x,f.arrival_u,repeats,seed,block_days);g=len(groups)
    mass=draw[:,2+2*g:];u=np.divide(draw[:,2:2+g],mass,out=np.full_like(mass,np.nan),where=mass>0)
    s=np.divide(draw[:,2+g:2+2*g],mass,out=np.full_like(mass,np.nan),where=mass>0)
    eu=np.array([abs(ru[mask[:,j]].mean()) for j in range(g)])
    es=np.array([abs(rs[mask[:,j]].mean()) for j in range(g)])
    rows=[]
    for cutoff in cutoffs:
        eligible=es>=cutoff;aggregate_ok=abs(rs.mean())>=cutoff
        valid=(abs(draw[:,1])>1e-12)&np.isfinite(u[:,eligible]).all(axis=1)&(abs(s[:,eligible])>1e-12).all(axis=1)
        vals=np.array([]);point=None
        if eligible.any() and aggregate_ok:
            rec=(abs(s[valid][:,eligible])-abs(u[valid][:,eligible]))/abs(s[valid][:,eligible])
            agg=(abs(draw[valid,1])-abs(draw[valid,0]))/abs(draw[valid,1])
            vals=agg-rec.min(axis=1)
            point=(abs(rs.mean())-abs(ru.mean()))/abs(rs.mean())-np.min((es[eligible]-eu[eligible])/es[eligible])
        rows.append(dict(cutoff=cutoff,eligible_subset_gap=point,
                         ci_low=np.quantile(vals,.025) if len(vals) else None,
                         ci_high=np.quantile(vals,.975) if len(vals) else None,
                         valid_draws=len(vals),total_draws=repeats,full_family_supported=bool(eligible.all() and aggregate_ok),
                         resampling='case' if block_days is None else f'arrival_block_{block_days}d',
                         eligibility='fixed_point_estimate_set'))
    return rows

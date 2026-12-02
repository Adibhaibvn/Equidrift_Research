"""Binary group/KPI tests. BH is per decision; temporal control is not claimed."""
from dataclasses import dataclass
from datetime import timedelta

from scipy.stats import fisher_exact
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.proportion import proportions_ztest,confint_proportions_2indep

from .schema import BinaryCounts,Window,MethodConfig,utc


@dataclass
class Signal:
    kpi: str
    group: str
    n_reference: int
    n_current: int
    positive_reference: int
    positive_current: int
    effect: float | None
    ci_low: float | None
    ci_high: float | None
    p_raw: float
    p_adjusted: float = 1.
    method: str = 'not_tested'
    status: str = 'insufficient_sample'
    rejected: bool = False
    material: bool = False


def binary_test(kpi,group,reference,current,min_n):
    r,c=reference,current
    effect=c.rate-r.rate if r.rate is not None and c.rate is not None else None
    result=Signal(kpi,group,r.n,c.n,r.positive,c.positive,effect,None,None,1.)
    if min(r.n,c.n)<min_n:return result
    lo,hi=confint_proportions_2indep(c.positive,c.n,r.positive,r.n,method='newcomb')
    pooled=(r.positive+c.positive)/(r.n+c.n)
    if pooled in (0.,1.):
        p=1.;method='identical_degenerate_outcomes'
    elif min(r.n*pooled,r.n*(1-pooled),c.n*pooled,c.n*(1-pooled))<5:
        _,p=fisher_exact([[c.positive,c.n-c.positive],[r.positive,r.n-r.positive]],alternative='two-sided')
        method='fisher_exact_two_sided'
    else:
        _,p=proportions_ztest([c.positive,r.positive],[c.n,r.n])
        method='pooled_two_proportion_z'
    result.ci_low,result.ci_high,result.p_raw=float(lo),float(hi),float(p)
    result.method,result.status=method,'tested'
    return result


def validate_pairs(pairs,decision_at,config):
    d=utc(decision_at)
    if set(pairs)!=set(config.enabled_kpis):
        raise ValueError('Evidence KPIs must match enabled family exactly')
    reference_shape=None
    for kpi,(r,c) in pairs.items():
        if r.kpi!=kpi or c.kpi!=kpi:raise ValueError('KPI provenance mismatch')
        if r.horizon_days!=c.horizon_days:raise ValueError('Mismatched label horizons')
        if utc(r.end)>utc(c.start):raise ValueError('Comparison windows overlap')
        if any(utc(w.end)+timedelta(days=w.horizon_days)>d for w in (r,c)):
            raise ValueError('Window labels are not all mature at decision time')
        shape=(utc(r.start),utc(r.end),utc(c.start),utc(c.end),r.horizon_days,
               sorted((g,v.n) for g,v in r.groups.items()),sorted((g,v.n) for g,v in c.groups.items()))
        if reference_shape is not None and shape!=reference_shape:
            raise ValueError('Enabled binary KPIs must use the same cohort counts and windows')
        reference_shape=shape
    return True


def detect(pairs,config):
    # P=1 placeholders keep the declared family intact when groups are sparse/absent.
    groups=sorted(set(config.declared_groups)|{g for pair in pairs.values() for w in pair for g in w.groups})
    signals=[];zero=BinaryCounts(0,0)
    for kpi in sorted(pairs):
        r,c=pairs[kpi]
        signals.append(binary_test(kpi,'__aggregate__',r.total,c.total,config.min_window_n))
        for group in groups:
            signals.append(binary_test(kpi,group,r.groups.get(group,zero),c.groups.get(group,zero),config.min_group_n))
    rejected,adjusted,_,_=multipletests([s.p_raw for s in signals],alpha=config.q,method='fdr_bh')
    for s,reject,p in zip(signals,rejected,adjusted):
        s.p_adjusted=float(p)
        s.rejected=bool(reject) and s.status=='tested'
        excludes_zero=s.ci_low is not None and (s.ci_low>0 or s.ci_high<0)
        s.material=bool(s.rejected and s.effect is not None and abs(s.effect)>=config.material_effect and excludes_zero)
    return signals

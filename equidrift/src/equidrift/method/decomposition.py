"""Signed accounting identity; no causal policy attribution is implied."""
from dataclasses import dataclass
from math import fsum

from .schema import Window, MethodConfig, BinaryCounts


@dataclass(frozen=True)
class Decomposition:
    kpi: str
    total: float | None
    mix: float | None
    within: float | None
    interaction: float | None
    csr: float | None
    csr_status: str
    noncancelling_within: float | None
    identity_residual: float | None
    new_groups: tuple[str,...] = ()
    disappearing_groups: tuple[str,...] = ()
    inactive_groups: tuple[str,...] = ()
    low_support_groups: tuple[str,...] = ()


def decompose(reference: Window, current: Window, config: MethodConfig):
    if reference.kpi != current.kpi:
        raise ValueError("Cannot decompose different KPIs")
    names=sorted(set(reference.groups)|set(current.groups))
    zero=BinaryCounts(0,0)
    new=tuple(g for g in names if reference.groups.get(g,zero).n==0 and current.groups.get(g,zero).n>0)
    gone=tuple(g for g in names if reference.groups.get(g,zero).n>0 and current.groups.get(g,zero).n==0)
    inactive=tuple(g for g in names if reference.groups.get(g,zero).n==0 and current.groups.get(g,zero).n==0)
    low=tuple(g for g in names if g not in inactive and min(reference.groups.get(g,zero).n,current.groups.get(g,zero).n)<config.min_group_n)
    base=dict(kpi=reference.kpi,new_groups=new,disappearing_groups=gone,inactive_groups=inactive,low_support_groups=low)
    if not reference.total.n or not current.total.n:
        return Decomposition(total=None,mix=None,within=None,interaction=None,csr=None,csr_status='empty_window',noncancelling_within=None,identity_residual=None,**base)
    total=current.total.rate-reference.total.rate
    if new or gone:
        return Decomposition(total=total,mix=None,within=None,interaction=None,csr=None,csr_status='unsupported_overlap',noncancelling_within=None,identity_residual=None,**base)
    mix=[];within=[];interaction=[];absolute=[]
    for g in names:
        if g in inactive:continue  # no mean is invented for a zero-mass group
        r,c=reference.groups[g],current.groups[g]
        w0,wt=r.n/reference.total.n,c.n/current.total.n
        diff=c.rate-r.rate
        mix.append((wt-w0)*r.rate)
        within.append(w0*diff)
        interaction.append((wt-w0)*diff)
        absolute.append(w0*abs(diff))
    a,b,c=fsum(mix),fsum(within),fsum(interaction)
    residual=total-fsum((a,b,c))
    if abs(residual)>config.identity_tolerance:
        raise ArithmeticError("Decomposition identity failed")
    magnitude=fsum((abs(a),abs(b),abs(c)))
    if magnitude<=config.identity_tolerance:
        status='undefined_zero_magnitude';csr=None
    elif magnitude<=config.csr_instability_tolerance:
        status='unstable_small_magnitude';csr=None
    else:
        status='defined';csr=abs(b)/magnitude
    return Decomposition(total=total,mix=a,within=b,interaction=c,csr=csr,csr_status=status,noncancelling_within=fsum(absolute),identity_residual=residual,**base)

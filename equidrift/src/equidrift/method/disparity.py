"""Descriptive group indicators; no fairness certification or causal interpretation."""
from dataclasses import dataclass

from .schema import Window, MethodConfig


@dataclass(frozen=True)
class Disparity:
    kpi: str
    ddi: float | None
    reference_ratio: float | None
    current_ratio: float | None
    relative_ratio: float | None
    status: str


def disparity(reference: Window,current: Window,config: MethodConfig):
    names=set(reference.groups)|set(current.groups)
    active=[g for g in names if reference.groups.get(g) and current.groups.get(g) and reference.groups[g].n and current.groups[g].n]
    overlap=all((reference.groups.get(g).n if reference.groups.get(g) else 0)>0 and (current.groups.get(g).n if current.groups.get(g) else 0)>0 for g in names if (reference.groups.get(g) and reference.groups[g].n) or (current.groups.get(g) and current.groups[g].n))
    if not active or not overlap:
        return Disparity(reference.kpi,None,None,None,None,'unsupported_overlap')
    r=[reference.groups[g].rate for g in active];c=[current.groups[g].rate for g in active]
    delta=[b-a for a,b in zip(r,c)]
    rratio=min(r)/max(r) if max(r)>0 else None
    cratio=min(c)/max(c) if max(c)>0 else None
    relative=cratio/rratio if rratio and cratio is not None else None
    supported=all(min(reference.groups[g].n,current.groups[g].n)>=config.min_group_n for g in active)
    status='descriptive_only' if supported and relative is not None else ('low_sample_descriptive_only' if not supported else 'undefined_ratio')
    return Disparity(reference.kpi,max(delta)-min(delta),rratio,cratio,relative,status)


def adaptation_equity_gap(aggregate_recovery,group_recoveries):
    from math import isfinite
    vals=list(group_recoveries.values())
    if not vals or aggregate_recovery is None or any(x is None for x in vals):
        return {'gap':None,'worst_recovery':None,'status':'incomplete_recovery_support'}
    if not all(isfinite(x) for x in [aggregate_recovery,*vals]):
        raise ValueError('Recovery values must be finite')
    worst=min(vals)
    return {'gap':aggregate_recovery-worst,'worst_recovery':worst,'status':'descriptive_only'}

from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from math import isfinite
from numbers import Integral
from pathlib import Path

import yaml


def utc(value):
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("A timezone-aware datetime is required")
    return value.astimezone(timezone.utc)


@dataclass(frozen=True)
class BinaryCounts:
    n: int
    positive: int

    def __post_init__(self):
        if any(not isinstance(x, Integral) or isinstance(x, bool) for x in (self.n, self.positive)):
            raise ValueError("Counts must be integers")
        if not 0 <= self.positive <= self.n:
            raise ValueError("Counts require 0 <= positive <= n")

    @property
    def rate(self):
        return self.positive / self.n if self.n else None


@dataclass(frozen=True)
class Window:
    kpi: str
    start: datetime
    end: datetime
    groups: dict[str, BinaryCounts]
    horizon_days: int = 60

    def __post_init__(self):
        if utc(self.start) >= utc(self.end):
            raise ValueError("Window must be a nonempty half-open interval")
        if not isinstance(self.horizon_days, int) or isinstance(self.horizon_days, bool) or self.horizon_days <= 0:
            raise ValueError("Positive integer horizon required")
        if any(not isinstance(g,str) or not g or g=='__aggregate__' for g in self.groups):
            raise ValueError("Nonempty group names required; __aggregate__ is reserved")
        if any(not isinstance(c,BinaryCounts) for c in self.groups.values()):
            raise ValueError("Every group must contain BinaryCounts")
        object.__setattr__(self,'groups',dict(self.groups))

    @property
    def total(self):
        return BinaryCounts(sum(c.n for c in self.groups.values()), sum(c.positive for c in self.groups.values()))


@dataclass(frozen=True)
class MethodConfig:
    version: str = 'phase2-v1.0'
    enabled_kpis: tuple[str,...] = ('outcome',)
    declared_groups: tuple[str,...] = ('Car','HomeImprove','Unspecified','LoanTakeover','DebtRelated','Leisure','OtherRare')
    q: float = .05
    min_group_n: int = 30
    min_window_n: int = 100
    material_effect: float = .03
    csr_threshold: float = .60
    csr_instability_tolerance: float = 1e-6
    identity_tolerance: float = 1e-12
    cooldown_days: int = 30
    episode_inactivity_days: int = 90
    validation_min_group_n: int = 30
    validation_min_total_n: int = 100
    min_overall_brier_gain: float = .001
    max_group_brier_degradation: float = .005
    candidate_ttl_days: int = 7
    human_review_required: bool = True
    multi_group_review_count: int = 3
    relative_disparity_floor: float = .9

    def __post_init__(self):
        object.__setattr__(self,'enabled_kpis',tuple(self.enabled_kpis))
        object.__setattr__(self,'declared_groups',tuple(self.declared_groups))
        if not self.enabled_kpis or set(self.enabled_kpis)-{'outcome','rework'}:
            raise ValueError("Only explicitly enabled fixed-horizon binary outcome/rework KPIs supported")
        if len(set(self.enabled_kpis)) != len(self.enabled_kpis):
            raise ValueError("Duplicate KPIs")
        if not self.declared_groups or len(set(self.declared_groups))!=len(self.declared_groups) or '__aggregate__' in self.declared_groups or any(not x for x in self.declared_groups):
            raise ValueError("Invalid declared group family")
        for name in ('q','material_effect','csr_threshold','csr_instability_tolerance','identity_tolerance','min_overall_brier_gain','max_group_brier_degradation','relative_disparity_floor'):
            x=getattr(self,name)
            if not isfinite(x) or not 0<x<=1:
                raise ValueError(f"Invalid {name}")
        if self.identity_tolerance >= self.csr_instability_tolerance:
            raise ValueError("Identity tolerance must be smaller than CSR instability tolerance")
        for name in ('min_group_n','min_window_n','cooldown_days','episode_inactivity_days','validation_min_group_n','validation_min_total_n','candidate_ttl_days','multi_group_review_count'):
            x=getattr(self,name)
            if not isinstance(x,int) or isinstance(x,bool) or x<1:
                raise ValueError(f"Positive integer {name} required")
        if not isinstance(self.human_review_required,bool):
            raise ValueError("human_review_required must be boolean")

    @classmethod
    def load(cls,path):
        values=yaml.safe_load(Path(path).read_text())
        values.pop('output_dir',None)
        return cls(**values)

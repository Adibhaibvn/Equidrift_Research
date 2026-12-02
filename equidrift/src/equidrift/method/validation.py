"""Validate candidate evidence contracts; models/interval estimation arrive in Phase 3.

Intervals must be paired loss-difference intervals, simultaneous across groups for a
family-level non-degradation claim. Phase 2 verifies declarations and bounds, not
the statistical validity of externally supplied predictions/intervals.
"""
from dataclasses import dataclass
from datetime import datetime,timedelta
from math import isfinite

from .schema import utc,MethodConfig


@dataclass(frozen=True)
class LossEvidence:
    n: int
    delta: float
    ci_low: float
    ci_high: float

    def __post_init__(self):
        if not isinstance(self.n,int) or isinstance(self.n,bool) or self.n<1:
            raise ValueError('Positive validation count required')
        if not all(isfinite(x) for x in (self.delta,self.ci_low,self.ci_high)):
            raise ValueError('Finite validation evidence required')
        if not -1<=self.ci_low<=self.delta<=self.ci_high<=1:
            raise ValueError('Brier loss-difference bounds/estimate are inconsistent')


@dataclass(frozen=True)
class Candidate:
    candidate_id: str
    incumbent_id: str
    train_end: datetime
    validation_start: datetime
    validation_end: datetime
    validated_at: datetime
    horizon_days: int
    overall: LossEvidence
    groups: dict[str,LossEvidence]
    metric: str = 'brier'
    interval_method: str = 'unspecified'
    simultaneous_group_intervals: bool = False


@dataclass(frozen=True)
class CandidateAssessment:
    status: str
    reasons: tuple[str,...]


def assess_candidate(candidate: Candidate,at,required_groups,incumbent_id,config: MethodConfig):
    try:
        now=utc(at)
        if not isinstance(candidate.candidate_id,str) or not candidate.candidate_id or candidate.incumbent_id!=incumbent_id or candidate.candidate_id==incumbent_id:
            raise ValueError('Candidate/incumbent identity mismatch')
        if candidate.metric!='brier':raise ValueError('Only Brier validation is currently specified')
        if not isinstance(candidate.horizon_days,int) or isinstance(candidate.horizon_days,bool) or candidate.horizon_days<1:
            raise ValueError('Invalid validation horizon')
        if not utc(candidate.train_end)<=utc(candidate.validation_start)<utc(candidate.validation_end):
            raise ValueError('Training must end before a disjoint validation interval')
        if not utc(candidate.validation_end)+timedelta(days=candidate.horizon_days)<=utc(candidate.validated_at)<=now:
            raise ValueError('Candidate used immature or future validation labels')
        if now-utc(candidate.validated_at)>timedelta(days=config.candidate_ttl_days):
            raise ValueError('Candidate validation expired; revalidate')
        if sum(g.n for g in candidate.groups.values())!=candidate.overall.n:
            raise ValueError('Group validation counts must partition the overall set')
        weighted=sum(g.n*g.delta for g in candidate.groups.values())/candidate.overall.n
        if abs(weighted-candidate.overall.delta)>1e-10:
            raise ValueError('Group and overall paired loss differences disagree')
    except (ValueError,TypeError,AttributeError) as e:
        return CandidateAssessment('invalid',(str(e),))
    missing=set(required_groups)-set(candidate.groups)
    low=[g for g in candidate.groups if candidate.groups[g].n<config.validation_min_group_n]
    if missing or low or candidate.overall.n<config.validation_min_total_n:
        return CandidateAssessment('insufficient',tuple(['missing_validation_groups:'+','.join(sorted(missing))] if missing else [])+tuple(['small_validation_groups:'+','.join(sorted(low))] if low else [])+('minimum_validation_sample_guard',))
    if any(g.delta>config.max_group_brier_degradation for g in candidate.groups.values()):
        return CandidateAssessment('rejected',('observed_group_loss_exceeds_margin',))
    if candidate.overall.delta>=-config.min_overall_brier_gain:
        return CandidateAssessment('rejected',('no_material_overall_gain',))
    if candidate.simultaneous_group_intervals is not True or not isinstance(candidate.interval_method,str) or not candidate.interval_method.strip() or candidate.interval_method=='unspecified':
        return CandidateAssessment('uncertain',('declared_simultaneous_group_intervals_required',))
    if any(g.ci_high>config.max_group_brier_degradation for g in candidate.groups.values()):
        return CandidateAssessment('uncertain',('group_non_degradation_not_supported_by_interval',))
    if candidate.overall.ci_high>-config.min_overall_brier_gain:
        return CandidateAssessment('uncertain',('overall_gain_not_supported_by_interval',))
    return CandidateAssessment('passed',('paired_brier_gain_and_group_margins_supported',))

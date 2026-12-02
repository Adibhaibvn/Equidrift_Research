"""One unresolved investigation per adaptation target; all alerts remain in history."""
from dataclasses import dataclass,field,asdict
from datetime import datetime,timedelta

from .schema import utc


@dataclass
class Episode:
    episode_id: str
    target: str
    opened_at: str
    last_signal_at: str
    status: str = 'investigation_required'
    groups: list[str] = field(default_factory=list)
    kpis: list[str] = field(default_factory=list)
    evidence_ids: list[str] = field(default_factory=list)
    candidate_id: str | None = None
    candidate_payload: dict | None = None
    assessment: dict | None = None
    approval: dict | None = None
    closed: bool = False


class EpisodeStore:
    def __init__(self):self.episodes={}

    def active(self,target):
        return next((x for x in self.episodes.values() if x.target==target and not x.closed),None)

    def observe(self,target,at,evidence_id,groups,kpis):
        now=utc(at).isoformat()
        e=self.active(target)
        if e is None:
            e=Episode(f'episode-{len(self.episodes)+1:06d}',target,now,now)
            self.episodes[e.episode_id]=e
        if utc(at)<datetime.fromisoformat(e.last_signal_at):raise ValueError('Episode signals must be chronological')
        e.last_signal_at=now
        e.groups=sorted(set(e.groups)|set(groups))
        e.kpis=sorted(set(e.kpis)|set(kpis))
        if evidence_id not in e.evidence_ids:e.evidence_ids.append(evidence_id)
        return e

    def expire(self,at,inactivity_days):
        now=utc(at);expired=[]
        for e in self.episodes.values():
            if not e.closed and now-datetime.fromisoformat(e.last_signal_at)>=timedelta(days=inactivity_days) and e.status!='expired_requires_review':
                e.status='expired_requires_review';e.approval=None
                expired.append(e.episode_id)
        return expired


class ReferenceStore:
    def __init__(self):self.archival={};self.active={};self.history=[]

    def register(self,kpi,snapshot_id):
        self.archival.setdefault(kpi,snapshot_id)
        self.active.setdefault(kpi,snapshot_id)

    def reanchor(self,kpi,snapshot_id,at,reason,unresolved):
        if unresolved:raise ValueError('Unresolved evidence prevents reference re-anchoring')
        if kpi not in self.active:raise ValueError('Register the initial reference first')
        if not reason or not snapshot_id:raise ValueError('Reference update requires an ID and reason')
        before=self.active[kpi];self.active[kpi]=snapshot_id
        event={'kpi':kpi,'at':utc(at).isoformat(),'old':before,'new':snapshot_id,'reason':reason}
        self.history.append(event)
        return event

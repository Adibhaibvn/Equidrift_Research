"""Evidence-driven state machine; fitting/deployment are separate Phase 3 hooks."""
from dataclasses import asdict
from datetime import datetime,timedelta
import json
from pathlib import Path

from .analyzer import Analysis
from .episodes import Episode,EpisodeStore,ReferenceStore
from .records import RecordLog,canonical,digest
from .schema import MethodConfig,utc
from .validation import Candidate,LossEvidence,assess_candidate


class Ratifier:
    def __init__(self,config: MethodConfig,log=None,incumbent_id='incumbent-0',target='outcome_predictor'):
        self.config=config;self.log=log if log is not None else RecordLog()
        self.incumbent_id=incumbent_id;self.target=target
        self.episodes=EpisodeStore();self.references=ReferenceStore()
        self.last_executed_at=None;self.last_event_at=None;self.cache={};self.reanchored_requests=set()

    def _clock(self,at):
        now=utc(at)
        if self.last_event_at and now<self.last_event_at:
            raise ValueError('Ratifier events must be chronological')
        self.last_event_at=now
        return now

    def _cooldown(self,at):
        return self.last_executed_at is not None and utc(at)-self.last_executed_at<timedelta(days=self.config.cooldown_days)

    def process(self,analysis: Analysis,candidate: Candidate | None=None):
        if canonical(analysis.config)!=canonical(asdict(self.config)):
            raise ValueError('Analysis was produced under another method configuration')
        request_id=digest({'analysis':analysis.to_dict(),'candidate':candidate,'incumbent':self.incumbent_id})
        if request_id in self.cache:return json.loads(canonical(self.cache[request_id]))
        now=self._clock(datetime.fromisoformat(analysis.decision_at))
        self.expire(now)
        e=None;assessment=None;reasons=[];protected=bool(analysis.material_subgroups)
        material=analysis.material_signals
        material_kpis=sorted({s.kpi for s in material})
        groups=sorted({s.group for s in analysis.material_subgroups})
        if not analysis.valid:
            status='insufficient_evidence';reasons=['invalid_input',*analysis.issues]
        else:
            for k,pair in analysis.evidence.items():self.references.register(k,digest(pair[0]))
            if any(x.endswith(':insufficient_window_sample') for x in analysis.issues):
                status='insufficient_evidence';reasons=['minimum_window_sample_guard']
                if material:
                    e=self.episodes.observe(self.target,now,request_id,groups,material_kpis)
                    e.status=status;e.approval=None
            elif not material:
                e=self.episodes.active(self.target)
                status='monitoring_open_episode' if e else ('insufficient_evidence' if analysis.issues else 'no_material_signal')
                reasons=['no_new_supported_material_signal',*analysis.issues]
            else:
                # Only evidence for the alarm's own KPI can support mix suppression.
                eligible_mix=all(analysis.decompositions[k].csr_status=='defined' and
                                 analysis.decompositions[k].csr<self.config.csr_threshold and
                                 not analysis.decompositions[k].low_support_groups for k in material_kpis)
                support_problem=any('unsupported_group_overlap' in x or 'undeclared_groups' in x for x in analysis.issues)
                if not protected and eligible_mix and not support_problem:
                    status='composition_logged';reasons=['material_aggregate_signal_mix_dominated_for_each_implicated_kpi']
                    e=self.episodes.active(self.target)  # an earlier subgroup issue still blocks re-anchoring
                else:
                    e=self.episodes.observe(self.target,now,request_id,groups,material_kpis)
                    # A new observation revives a stale investigation but never approves it.
                    e.status='investigation_required'
                    if protected:reasons.append('material_subgroup_signal_preserved_independently_of_csr')
                    if support_problem:reasons.append('incomplete_group_overlap_or_undeclared_group')
                    if self._cooldown(now):
                        status='deferred';reasons.append('cooldown_since_last_executed_update')
                        e.approval=None
                    elif candidate is None:
                        status='investigation_required' if protected else ('insufficient_evidence' if support_problem else 'candidate_required')
                        reasons.append('candidate_validation_required_before_update')
                    else:
                        active_groups={g for pair in analysis.evidence.values() for w in pair for g,v in w['groups'].items() if v['n']>0}|set(e.groups)
                        assessment=assess_candidate(candidate,now,active_groups,self.incumbent_id,self.config)
                        horizons={w['horizon_days'] for pair in analysis.evidence.values() for w in pair}
                        if horizons!={candidate.horizon_days}:
                            from .validation import CandidateAssessment
                            assessment=CandidateAssessment('invalid',('candidate_horizon_differs_from_signal',))
                        if support_problem and assessment.status=='passed':
                            from .validation import CandidateAssessment
                            assessment=CandidateAssessment('insufficient',('unresolved_signal_support_guard',))
                        candidate_payload=json.loads(canonical(candidate))
                        if e.candidate_payload!=candidate_payload:e.approval=None
                        e.candidate_id=candidate.candidate_id;e.candidate_payload=candidate_payload;e.assessment=asdict(assessment)
                        reasons.extend(assessment.reasons)
                        if assessment.status=='rejected':status='candidate_rejected'
                        elif assessment.status=='invalid':status='insufficient_evidence'
                        elif assessment.status in ('insufficient','uncertain') or support_problem:status='requires_human_review'
                        else:
                            # Existing-outcome disparity is a descriptive review cue, not candidate impact proof.
                            disparity_review=any(x.relative_ratio is not None and x.relative_ratio<self.config.relative_disparity_floor for x in analysis.disparities.values())
                            if self.config.human_review_required or protected or len(e.groups)>=self.config.multi_group_review_count or disparity_review:
                                status='requires_human_review';reasons.append('explicit_ratification_required')
                            else:status='eligible_for_update'
                    e.status=status
        result={'request_id':request_id,'at':now.isoformat(),'status':status,
                'episode_id':e.episode_id if e else None,'reasons':reasons,
                'protected_subgroup_signal':protected,'implicated_kpis':material_kpis,'implicated_groups':groups,
                'candidate_assessment':asdict(assessment) if assessment else None,
                'reanchor_allowed':status=='composition_logged' and self.episodes.active(self.target) is None,
                'executed_update':False}
        record={'event':'decision','target':self.target,'result':result,'analysis':analysis.to_dict(),
                'candidate':candidate,'incumbent_id':self.incumbent_id,
                'archival_references':self.references.archival,'active_references':self.references.active}
        result['record_hash']=self.log.append(record)
        self.cache[request_id]=json.loads(canonical(result))
        return result

    def _episode(self,episode_id):
        e=self.episodes.episodes.get(episode_id)
        if e is None or e.closed:raise ValueError('No open episode with this ID')
        return e

    def review(self,episode_id,at,reviewer_id,approve,kind='actual',reason=''):
        now=utc(at);e=self._episode(episode_id)
        if not reviewer_id or not reason or not isinstance(approve,bool) or kind not in ('actual','simulated'):
            raise ValueError('Review requires reviewer, boolean outcome, provenance and reason')
        if e.status not in ('requires_human_review','eligible_for_update') or not e.assessment or e.assessment['status']!='passed':
            raise ValueError('An unvalidated or uncertain candidate cannot be ratified for execution')
        candidate=self._candidate_from_payload(e.candidate_payload)
        check=assess_candidate(candidate,now,set(candidate.groups),self.incumbent_id,self.config)
        if check.status!='passed' or self._cooldown(now):raise ValueError('Candidate expired, stale, or within cooldown')
        self._clock(now)
        e.approval={'candidate_id':e.candidate_id,'candidate_fingerprint':digest(e.candidate_payload),'at':now.isoformat(),
                    'reviewer_id':reviewer_id,'approved':approve,'kind':kind,'reason':reason}
        e.status=('ratified' if kind=='actual' else 'simulated_ratified') if approve else 'candidate_rejected'
        self.log.append({'event':'review','episode_id':episode_id,'at':now,'approval':e.approval,'status':e.status})
        return e.status

    def execute(self,episode_id,at,rollback_model_id,mode='simulation'):
        """Record an executor acknowledgement; does not train or deploy a model."""
        now=utc(at);e=self._episode(episode_id)
        if mode not in ('simulation','actual'):raise ValueError('Explicit execution mode required')
        required='simulated_ratified' if mode=='simulation' else 'ratified'
        # Automatic eligibility is supported only when explicitly configured, never the default.
        automatic=e.status=='eligible_for_update' and not self.config.human_review_required
        if e.status!=required and not automatic:raise ValueError('Matching ratification is required before execution')
        if rollback_model_id!=self.incumbent_id:raise ValueError('Rollback point must match the current incumbent')
        candidate=self._candidate_from_payload(e.candidate_payload)
        check=assess_candidate(candidate,now,set(candidate.groups),self.incumbent_id,self.config)
        if check.status!='passed' or self._cooldown(now):raise ValueError('Stale/invalid candidate or active cooldown')
        if not automatic and (not e.approval or digest(e.candidate_payload)!=e.approval['candidate_fingerprint']):
            raise ValueError('Approval does not match the candidate evidence')
        self._clock(now)
        self.incumbent_id=e.candidate_id;self.last_executed_at=now;e.closed=True
        e.status='simulated_executed' if mode=='simulation' else 'executed_acknowledged'
        self.log.append({'event':'execution_acknowledgement','episode_id':episode_id,'at':now,
                         'status':e.status,'mode':mode,'model_id':self.incumbent_id,'rollback_model_id':rollback_model_id})
        return e.status

    def resolve(self,episode_id,at,reason):
        if not reason:raise ValueError('Resolution requires an explicit investigation reason')
        e=self._episode(episode_id);now=self._clock(at)
        e.closed=True;e.status='resolved_without_update';e.approval=None
        self.log.append({'event':'resolution','episode_id':episode_id,'at':now,'reason':reason})

    def expire(self,at):
        now=self._clock(at)
        expired=self.episodes.expire(now,self.config.episode_inactivity_days)
        for episode_id in expired:self.log.append({'event':'inactivity_escalation','episode_id':episode_id,'at':now,'status':'expired_requires_review'})
        return expired

    def reanchor(self,kpi,snapshot_id,at,decision):
        now=utc(at)
        stored=self.cache.get(decision.get('request_id'))
        if stored!=decision or not decision.get('reanchor_allowed') or kpi not in decision['implicated_kpis']:
            raise ValueError('A stored KPI-specific composition decision is required')
        key=(decision['request_id'],kpi)
        if key in self.reanchored_requests:raise ValueError('Reference decision already applied')
        if decision['at']!=now.isoformat():raise ValueError('Re-anchoring requires the current decision timestamp')
        if self.episodes.active(self.target):raise ValueError('Unresolved evidence prevents re-anchoring')
        self._clock(now)
        event=self.references.reanchor(kpi,snapshot_id,now,'reviewed_composition_decision',False)
        self.reanchored_requests.add(key)
        self.log.append({'event':'reference_reanchor',**event,'decision_id':decision['request_id']})
        return event

    @staticmethod
    def _candidate_from_payload(p):
        if p is None:raise ValueError('No candidate evidence')
        p=dict(p)
        for name in ('train_end','validation_start','validation_end','validated_at'):p[name]=datetime.fromisoformat(p[name])
        p['overall']=LossEvidence(**p['overall']);p['groups']={g:LossEvidence(**v) for g,v in p['groups'].items()}
        return Candidate(**p)

    def save_state(self,path):
        state={'config':asdict(self.config),'target':self.target,'incumbent_id':self.incumbent_id,
               'last_executed_at':self.last_executed_at,'last_event_at':self.last_event_at,
               'episodes':{k:asdict(v) for k,v in self.episodes.episodes.items()},
               'references':vars(self.references),'cache':self.cache,'reanchored_requests':sorted(self.reanchored_requests)}
        checkpoint_hash=self.log.append({'event':'checkpoint','state_fingerprint':digest(state),'at':self.last_event_at})
        state['record_head']=checkpoint_hash
        Path(path).write_text(canonical(state)+'\n')

    @classmethod
    def load_state(cls,path,config,log):
        state=json.loads(Path(path).read_text());log.verify()
        head=log.entries[-1]['hash'] if log.entries else None
        if state['record_head']!=head or canonical(state['config'])!=canonical(asdict(config)):
            raise ValueError('Checkpoint/log/configuration mismatch')
        state_body={k:v for k,v in state.items() if k!='record_head'}
        if not log.entries or log.entries[-1]['payload'].get('event')!='checkpoint' or log.entries[-1]['payload'].get('state_fingerprint')!=digest(state_body):
            raise ValueError('Checkpoint state fingerprint mismatch')
        obj=cls(config,log,state['incumbent_id'],state['target'])
        obj.last_executed_at=datetime.fromisoformat(state['last_executed_at']) if state['last_executed_at'] else None
        obj.last_event_at=datetime.fromisoformat(state['last_event_at']) if state['last_event_at'] else None
        obj.episodes.episodes={k:Episode(**v) for k,v in state['episodes'].items()}
        obj.references.archival=state['references']['archival'];obj.references.active=state['references']['active'];obj.references.history=state['references']['history']
        obj.cache=state['cache']
        obj.reanchored_requests={tuple(x) for x in state['reanchored_requests']}
        return obj

from dataclasses import replace
from datetime import datetime,timedelta,timezone
import json

import numpy as np
import pytest

from equidrift.method.schema import BinaryCounts,Window,MethodConfig
from equidrift.method.decomposition import decompose
from equidrift.method.tests import binary_test,detect
from equidrift.method.analyzer import analyze
from equidrift.method.disparity import disparity,adaptation_equity_gap
from equidrift.method.episodes import ReferenceStore
from equidrift.method.ratifier import Ratifier
from equidrift.method.records import RecordLog
from equidrift.method.validation import Candidate,LossEvidence,assess_candidate


D=datetime(2016,6,1,tzinfo=timezone.utc)
CFG=MethodConfig(declared_groups=('A','B'))


def pair(rates0=(.4,.6),rates1=(.5,.5),n0=(10000,10000),n1=(12000,8000),kpi='outcome'):
    r=Window(kpi,D-timedelta(days=160),D-timedelta(days=115),{g:BinaryCounts(n,int(round(n*p))) for g,n,p in zip(('A','B'),n0,rates0)})
    c=Window(kpi,D-timedelta(days=115),D-timedelta(days=70),{g:BinaryCounts(n,int(round(n*p))) for g,n,p in zip(('A','B'),n1,rates1)})
    return r,c


def analysis(p=None,cfg=CFG,at=D):
    return analyze({'outcome':p or pair()},at,cfg)


def candidate(at=D,groups=('A','B'),incumbent='incumbent-0',candidate_id='candidate-1'):
    return Candidate(candidate_id,incumbent,at-timedelta(days=130),at-timedelta(days=120),at-timedelta(days=70),at,60,
                     LossEvidence(500*len(groups),-.02,-.03,-.01),
                     {g:LossEvidence(500,-.02,-.03,-.01) for g in groups},
                     interval_method='fixture_paired_simultaneous',simultaneous_group_intervals=True)


def test_signed_cancellation_is_preserved_for_investigation():
    a=analysis();d=a.decompositions['outcome']
    assert d.total==pytest.approx(0)
    assert d.mix==pytest.approx(-.02)
    assert d.within==pytest.approx(0)
    assert d.interaction==pytest.approx(.02)
    assert d.csr==pytest.approx(0)
    assert d.noncancelling_within==pytest.approx(.1)
    result=Ratifier(CFG).process(a)
    assert result['status']=='investigation_required'
    assert result['protected_subgroup_signal']
    assert not result['reanchor_allowed'] and not result['executed_update']


def test_zero_over_zero_cancellation_does_not_suppress_groups():
    a=analysis(pair(n1=(10000,10000)))
    assert a.decompositions['outcome'].csr is None
    assert a.decompositions['outcome'].csr_status=='undefined_zero_magnitude'
    assert len(a.material_subgroups)==2
    assert Ratifier(CFG).process(a)['status']=='investigation_required'


def test_pure_mix_changes_log_composition_without_model_update():
    a=analysis(pair(rates1=(.4,.6),n1=(16000,4000)))
    d=a.decompositions['outcome']
    assert d.within==0 and d.interaction==0 and d.csr==0
    result=Ratifier(CFG).process(a)
    assert result['status']=='composition_logged'
    assert result['reanchor_allowed']


def test_pure_within_shift_csr_is_one():
    r,c=pair(rates1=(.5,.7),n1=(10000,10000))
    d=decompose(r,c,CFG)
    assert d.csr==pytest.approx(1)
    assert d.mix==0 and d.interaction==0


def test_no_change_is_not_evidence_of_policy_invariance_or_composition():
    a=analysis(pair(rates1=(.4,.6),n1=(10000,10000)))
    assert a.decompositions['outcome'].csr_status=='undefined_zero_magnitude'
    assert Ratifier(CFG).process(a)['status']=='no_material_signal'


def test_small_denominator_is_explicitly_unstable():
    cfg=replace(CFG,csr_instability_tolerance=.001)
    r,c=pair(rates1=(.4001,.6),n1=(10000,10000))
    assert decompose(r,c,cfg).csr_status=='unstable_small_magnitude'
    assert decompose(r,c,cfg).csr is None


def test_randomized_identity_across_1000_group_mixtures():
    rng=np.random.default_rng(20261104)
    for _ in range(1000):
        n0=rng.integers(1,10000,size=5);n1=rng.integers(1,10000,size=5)
        r,c=pair()
        r=replace(r,groups={str(i):BinaryCounts(int(n),int(rng.integers(0,n+1))) for i,n in enumerate(n0)})
        c=replace(c,groups={str(i):BinaryCounts(int(n),int(rng.integers(0,n+1))) for i,n in enumerate(n1)})
        d=decompose(r,c,CFG)
        assert d.mix+d.within+d.interaction==pytest.approx(d.total,abs=1e-12)
        if d.csr is not None:assert 0<=d.csr<=1


@pytest.mark.parametrize('n,positive',[(-1,0),(1,2),(10,-1),(1.1,1),(True,1)])
def test_invalid_counts_rejected(n,positive):
    with pytest.raises(ValueError):BinaryCounts(n,positive)


def test_new_and_disappearing_groups_not_imputed_to_zero():
    r,c=pair()
    c=replace(c,groups={'A':c.groups['A'],'C':c.groups['B']})
    d=decompose(r,c,CFG)
    assert d.new_groups==('C',) and d.disappearing_groups==('B',)
    assert d.csr_status=='unsupported_overlap'
    assert d.within is None and d.total is not None
    a=analysis((r,c))
    assert a.valid and a.material_subgroups
    result=Ratifier(CFG).process(a,candidate(groups=('A','B','C')))
    assert result['protected_subgroup_signal']
    assert result['candidate_assessment']['status']=='insufficient'


def test_inactive_groups_do_not_break_identity():
    r,c=pair();r=replace(r,groups={**r.groups,'Z':BinaryCounts(0,0)});c=replace(c,groups={**c.groups,'Z':BinaryCounts(0,0)})
    d=decompose(r,c,CFG)
    assert d.inactive_groups==('Z',) and d.identity_residual==pytest.approx(0)


def test_empty_window_is_unsupported():
    r,c=pair();r=replace(r,groups={})
    assert decompose(r,c,CFG).csr_status=='empty_window'
    assert Ratifier(CFG).process(analysis((r,c)))['status']=='insufficient_evidence'


def test_sparse_groups_remain_in_family_but_cannot_be_material():
    r,c=pair(n0=(20,10000),n1=(20,10000),rates1=(.95,.6))
    a=analysis((r,c));s=next(s for s in a.signals if s.group=='A')
    assert s.p_raw==1 and s.p_adjusted==1 and not s.material
    assert s.status=='insufficient_sample'
    assert 'A' in a.decompositions['outcome'].low_support_groups


def test_degenerate_and_sparse_exact_tests_are_defined():
    s=binary_test('outcome','A',BinaryCounts(100,0),BinaryCounts(100,0),30)
    assert s.p_raw==1 and s.effect==0
    s=binary_test('outcome','A',BinaryCounts(40,1),BinaryCounts(40,2),30)
    assert s.method=='fisher_exact_two_sided' and 0<=s.p_raw<=1


def test_bh_is_step_up_and_includes_aggregate_and_declared_groups():
    cfg=replace(CFG,declared_groups=('A','B','absent'))
    a=analysis(cfg=cfg)
    assert len(a.signals)==4
    absent=next(s for s in a.signals if s.group=='absent')
    assert absent.p_raw==1 and absent.p_adjusted==1
    assert all(s.p_adjusted>=s.p_raw-1e-15 for s in a.signals)


def test_two_kpis_use_one_flat_family_and_own_provenance():
    cfg=replace(CFG,enabled_kpis=('outcome','rework'))
    p=pair(rates1=(.4,.6),n1=(16000,4000))
    rw=pair(rates0=(.4,.6),rates1=(.55,.75),n1=(16000,4000),kpi='rework')
    a=analyze({'outcome':p,'rework':rw},D,cfg)
    assert len(a.signals)==6
    assert a.decompositions['outcome'].csr==0
    assert any(s.kpi=='rework' for s in a.material_subgroups)
    result=Ratifier(cfg).process(a)
    assert result['status']=='investigation_required' and result['protected_subgroup_signal']


@pytest.mark.parametrize('problem',['overlap','immature','wrong_kpi','missing_kpi'])
def test_invalid_window_or_kpi_evidence_cannot_trigger_update(problem):
    r,c=pair();pairs={'outcome':(r,c)}
    if problem=='overlap':c=replace(c,start=r.start)
    if problem=='immature':c=replace(c,end=D-timedelta(days=1))
    if problem=='wrong_kpi':c=replace(c,kpi='rework')
    if problem=='missing_kpi':pairs={}
    else:pairs={'outcome':(r,c)}
    a=analyze(pairs,D,CFG)
    assert not a.valid
    assert Ratifier(CFG).process(a)['status']=='insufficient_evidence'


def test_unknown_kpi_configuration_is_rejected():
    with pytest.raises(ValueError):replace(CFG,enabled_kpis=('duration',))


def test_disparity_range_zero_when_everyone_worsens_equally():
    r,c=pair(rates1=(.3,.5),n1=(10000,10000))
    assert disparity(r,c,CFG).ddi==pytest.approx(0)
    assert c.total.rate<r.total.rate


def test_equity_gap_reports_negative_recovery_and_missing_support():
    x=adaptation_equity_gap(.2,{'A':-.1,'B':.4})
    assert x['gap']==pytest.approx(.3) and x['worst_recovery']==-.1
    assert adaptation_equity_gap(.2,{'A':None})['gap'] is None


@pytest.mark.parametrize('change,status',[
    ({'simultaneous_group_intervals':False},'uncertain'),
    ({'validated_at':D+timedelta(days=1)},'invalid'),
    ({'validation_end':D-timedelta(days=1)},'invalid'),
    ({'train_end':D-timedelta(days=80)},'invalid'),
    ({'incumbent_id':'wrong'},'invalid'),
    ({'metric':'accuracy'},'invalid'),
    ({'horizon_days':0},'invalid'),
])
def test_candidate_contract_failure_states(change,status):
    c=replace(candidate(),**change)
    assert assess_candidate(c,D,{'A','B'},'incumbent-0',CFG).status==status


def test_candidate_group_counts_and_loss_aggregation_are_audited():
    c=replace(candidate(),overall=LossEvidence(1001,-.02,-.03,-.01))
    assert assess_candidate(c,D,{'A','B'},'incumbent-0',CFG).status=='invalid'
    c=replace(candidate(),overall=LossEvidence(1000,-.025,-.03,-.01))
    assert assess_candidate(c,D,{'A','B'},'incumbent-0',CFG).status=='invalid'


def test_small_validation_group_cannot_pass_or_be_approved():
    c=candidate(groups=('A',));cfg=replace(CFG,validation_min_group_n=600)
    assert assess_candidate(c,D,{'A','B'},'incumbent-0',cfg).status=='insufficient'
    r=Ratifier(cfg);d=r.process(analysis(cfg=cfg),c)
    assert d['status']=='requires_human_review'
    with pytest.raises(ValueError):r.review(d['episode_id'],D,'fixture',True,kind='simulated',reason='fixture')


def test_harmful_candidate_is_rejected_despite_overall_gain():
    c=replace(candidate(),groups={'A':LossEvidence(500,.01,0,.02),'B':LossEvidence(500,-.05,-.06,-.04)})
    r=Ratifier(CFG);d=r.process(analysis(),c)
    assert d['status']=='candidate_rejected'
    assert r.incumbent_id=='incumbent-0' and r.last_executed_at is None


def test_uncertain_candidate_cannot_be_executed():
    c=replace(candidate(),groups={'A':LossEvidence(500,-.02,-.05,.01),'B':LossEvidence(500,-.02,-.03,-.01)})
    r=Ratifier(CFG);d=r.process(analysis(),c)
    assert d['candidate_assessment']['status']=='uncertain'
    with pytest.raises(ValueError):r.execute(d['episode_id'],D,'incumbent-0')


def test_default_passed_candidate_requires_review_no_implicit_execution():
    r=Ratifier(CFG);d=r.process(analysis(),candidate())
    assert d['status']=='requires_human_review' and d['candidate_assessment']['status']=='passed'
    assert not d['executed_update'] and r.last_executed_at is None


def test_review_and_execution_modes_cannot_be_conflated():
    r=Ratifier(CFG);d=r.process(analysis(),candidate());eid=d['episode_id']
    assert r.review(eid,D,'fixture-reviewer',True,kind='simulated',reason='unit-test assumption')=='simulated_ratified'
    with pytest.raises(ValueError):r.execute(eid,D,'incumbent-0',mode='actual')
    assert r.execute(eid,D,'incumbent-0',mode='simulation')=='simulated_executed'
    assert r.incumbent_id=='candidate-1' and r.last_executed_at==D


def test_cooldown_only_starts_after_execution_and_is_reconsidered():
    r=Ratifier(CFG);d=r.process(analysis(),candidate());eid=d['episode_id']
    assert r.last_executed_at is None
    r.review(eid,D,'fixture',True,kind='simulated',reason='test')
    r.execute(eid,D,'incumbent-0')
    a=analysis(at=D+timedelta(days=7));d2=r.process(a)
    assert d2['status']=='deferred'
    assert d2['episode_id']!=eid
    d3=r.process(analysis(at=D+timedelta(days=30)))
    assert d3['episode_id']==d2['episode_id'] and d3['status']=='investigation_required'


def test_repeated_weekly_signals_share_episode_and_identical_calls_are_idempotent():
    r=Ratifier(CFG);a=analysis();d=r.process(a);n=len(r.log.entries)
    assert r.process(a)==d and len(r.log.entries)==n
    d2=r.process(analysis(at=D+timedelta(days=7)))
    assert d['episode_id']==d2['episode_id']
    assert len(r.episodes.episodes)==1


def test_reference_reanchor_keeps_archival_and_cannot_repeat():
    r=Ratifier(CFG);d=r.process(analysis(pair(rates1=(.4,.6),n1=(16000,4000))))
    old=r.references.archival['outcome']
    r.reanchor('outcome','new-reference',D,d)
    assert r.references.active['outcome']=='new-reference' and r.references.archival['outcome']==old
    with pytest.raises(ValueError):r.reanchor('outcome','another',D,d)


def test_unresolved_subgroup_signal_blocks_later_mix_reanchor():
    r=Ratifier(CFG);d=r.process(analysis())
    later=r.process(analysis(pair(rates1=(.4,.6),n1=(16000,4000)),at=D+timedelta(days=7)))
    assert later['status']=='composition_logged' and not later['reanchor_allowed']
    with pytest.raises(ValueError):r.reanchor('outcome','new',D+timedelta(days=7),later)
    assert not r.episodes.episodes[d['episode_id']].closed


def test_expiry_escalates_without_erasing_evidence():
    r=Ratifier(CFG);d=r.process(analysis());eid=d['episode_id']
    assert r.expire(D+timedelta(days=90))==[eid]
    e=r.episodes.episodes[eid]
    assert e.status=='expired_requires_review' and e.evidence_ids and not e.closed
    with pytest.raises(ValueError):r.references.reanchor('outcome','new',D+timedelta(days=90),'test',True)


def test_checkpoint_resume_and_hash_chain_integrity(tmp_path):
    log=RecordLog(tmp_path/'records.jsonl');r=Ratifier(CFG,log);d=r.process(analysis())
    r.save_state(tmp_path/'state.json')
    restored=Ratifier.load_state(tmp_path/'state.json',CFG,RecordLog(tmp_path/'records.jsonl'))
    assert restored.process(analysis())==d
    later=restored.process(analysis(at=D+timedelta(days=7)))
    assert later['episode_id']==d['episode_id'] and restored.log.verify()
    with pytest.raises(ValueError):Ratifier.load_state(tmp_path/'state.json',CFG,restored.log)
    lines=(tmp_path/'records.jsonl').read_text().splitlines();x=json.loads(lines[0]);x['payload']['result']['status']='forged';lines[0]=json.dumps(x)
    (tmp_path/'records.jsonl').write_text('\n'.join(lines)+'\n')
    with pytest.raises(ValueError):RecordLog(tmp_path/'records.jsonl')


def test_stale_candidate_and_wrong_rollback_cannot_execute():
    r=Ratifier(CFG);d=r.process(analysis(),candidate());eid=d['episode_id']
    r.review(eid,D,'fixture',True,kind='simulated',reason='test')
    with pytest.raises(ValueError):r.execute(eid,D,'wrong')
    with pytest.raises(ValueError):r.execute(eid,D+timedelta(days=8),'incumbent-0')


def test_later_evidence_cannot_silently_reuse_an_old_candidate_approval():
    r=Ratifier(CFG);d=r.process(analysis(),candidate());eid=d['episode_id']
    r.review(eid,D,'fixture',True,kind='simulated',reason='test')
    c=candidate(at=D+timedelta(days=1),candidate_id='candidate-2')
    r.process(analysis(at=D+timedelta(days=1)),c)
    assert r.episodes.episodes[eid].approval is None
    with pytest.raises(ValueError):r.execute(eid,D+timedelta(days=1),'incumbent-0')


def test_events_cannot_move_backwards_in_time():
    r=Ratifier(CFG);r.process(analysis())
    with pytest.raises(ValueError):r.process(analysis(at=D-timedelta(days=1)))


def test_checkpoint_content_is_bound_to_record_chain(tmp_path):
    log=RecordLog(tmp_path/'log.jsonl');r=Ratifier(CFG,log);r.process(analysis())
    r.save_state(tmp_path/'state.json')
    state=json.loads((tmp_path/'state.json').read_text());state['incumbent_id']='forged-model'
    (tmp_path/'state.json').write_text(json.dumps(state))
    with pytest.raises(ValueError,match='fingerprint'):
        Ratifier.load_state(tmp_path/'state.json',CFG,log)


def test_nonmaterial_subgroup_effect_does_not_force_review_when_automatic_is_explicit():
    cfg=replace(CFG,human_review_required=False)
    p=pair(rates0=(.2,.8),rates1=(.22,.82),n0=(100000,100000),n1=(96000,104000))
    a=analysis(p,cfg=cfg)
    assert not a.material_subgroups
    r=Ratifier(cfg);d=r.process(a,candidate())
    assert d['status']=='eligible_for_update'
    assert r.last_executed_at is None
    assert r.execute(d['episode_id'],D,'incumbent-0')=='simulated_executed'


def test_unobserved_sparse_group_is_stated_as_insufficient_coverage():
    a=analysis(pair(n0=(20,10000),n1=(20,10000),rates1=(.95,.6)))
    r=Ratifier(CFG).process(a)
    assert r['status']=='insufficient_evidence'
    assert any('sparse_groups' in reason for reason in r['reasons'])


def test_extra_small_validation_group_cannot_evade_sample_guard():
    c=candidate()
    c=replace(c,overall=LossEvidence(1001,-.02,-.03,-.01),groups={**c.groups,'C':LossEvidence(1,-.02,-.03,-.01)})
    assert assess_candidate(c,D,{'A','B'},'incumbent-0',CFG).status=='insufficient'


def test_kpi_cohort_mismatch_is_invalid():
    cfg=replace(CFG,enabled_kpis=('outcome','rework'))
    p=pair();rw=pair(n1=(12000,8001),kpi='rework')
    a=analyze({'outcome':p,'rework':rw},D,cfg)
    assert not a.valid and any('cohort' in s for s in a.issues)


def test_material_group_evidence_survives_overall_window_sample_guard():
    r,c=pair(n0=(40,40),n1=(40,40),rates1=(.9,.1))
    a=analysis((r,c));ratifier=Ratifier(CFG);result=ratifier.process(a)
    assert a.material_subgroups
    assert result['status']=='insufficient_evidence'
    assert result['episode_id'] and ratifier.episodes.active(ratifier.target)
    assert not result['reanchor_allowed']

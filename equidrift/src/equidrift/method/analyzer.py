from dataclasses import asdict,dataclass

from .decomposition import decompose
from .disparity import disparity
from .schema import MethodConfig,utc
from .tests import detect,validate_pairs


@dataclass
class Analysis:
    valid: bool
    decision_at: str
    config: dict
    evidence: dict
    issues: list[str]
    signals: list
    decompositions: dict
    disparities: dict

    @property
    def material_signals(self):return [s for s in self.signals if s.material]

    @property
    def material_subgroups(self):return [s for s in self.material_signals if s.group!='__aggregate__']

    def to_dict(self):return asdict(self)


def analyze(pairs,decision_at,config: MethodConfig):
    d=utc(decision_at).isoformat()
    evidence={k:[{'kpi':w.kpi,'start':utc(w.start).isoformat(),'end':utc(w.end).isoformat(),
                 'horizon_days':w.horizon_days,'groups':{g:asdict(c) for g,c in sorted(w.groups.items())}} for w in pair]
              for k,pair in sorted(pairs.items())}
    try:validate_pairs(pairs,decision_at,config)
    except ValueError as e:
        return Analysis(False,d,asdict(config),evidence,[str(e)],[],{}, {})
    issues=[];decompositions={};disparities={}
    for k,(r,c) in sorted(pairs.items()):
        decompositions[k]=decompose(r,c,config)
        disparities[k]=disparity(r,c,config)
        if min(r.total.n,c.total.n)<config.min_window_n:issues.append(f'{k}:insufficient_window_sample')
        if decompositions[k].new_groups or decompositions[k].disappearing_groups:issues.append(f'{k}:unsupported_group_overlap')
        if decompositions[k].low_support_groups:issues.append(f'{k}:sparse_groups')
        unseen=(set(r.groups)|set(c.groups))-set(config.declared_groups)
        if unseen:issues.append(f'{k}:undeclared_groups:'+','.join(sorted(unseen)))
    return Analysis(True,d,asdict(config),evidence,issues,detect(pairs,config),decompositions,disparities)

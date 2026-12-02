from math import sqrt
from scipy.stats import norm


class Controller:
    def __init__(self,name):
        self.name=name;self.last_update=None;self.weights=None;self.seen=set();self.plus=0.;self.minus=0.;self.p0=None

    def propose(self,analysis,mature,at,cfg,method):
        material=analysis.material_signals
        aggregate=any(s.group=='__aggregate__' for s in material)
        group=bool(analysis.material_subgroups)
        dwell=self.last_update is None or (at-self.last_update).total_seconds()>=method.cooldown_days*86400
        reason='no_trigger';trigger=False
        if self.name=='B0':reason='frozen'
        elif self.name=='B1':
            trigger=self.last_update is not None and (at-self.last_update).days>=cfg.scheduled_update_days;reason='scheduled'
        elif self.name=='B2':trigger=aggregate;reason='aggregate_material_signal'
        elif self.name=='B3':trigger=group;reason='group_material_signal'
        elif self.name=='B4':trigger=group and dwell;reason='group_plus_cooldown'
        elif self.name=='B5':
            pair=analysis.evidence['outcome'];r,c=[w['groups'] for w in pair]
            if self.weights is None:
                total=sum(v['n'] for v in r.values());self.weights={g:v['n']/total for g,v in r.items()} if total else {}
            if self.weights and all(g in r and g in c and min(r[g]['n'],c[g]['n'])>=method.min_group_n for g in self.weights):
                change=0.;variance=0.
                for g,w in self.weights.items():
                    nr,nc=r[g]['n'],c[g]['n'];pr=r[g]['positive']/nr;pc=c[g]['positive']/nc
                    pooled=(r[g]['positive']+c[g]['positive'])/(nr+nc)
                    change+=w*(pc-pr);variance+=w*w*pooled*(1-pooled)*(1/nr+1/nc)
                p=2*norm.sf(abs(change)/sqrt(variance)) if variance else 1.
                trigger=p<=method.q and abs(change)>=method.material_effect and dwell;reason='fixed_weight_standardized'
            else:reason='standardization_insufficient_group_support'
        elif self.name=='B6':
            d=analysis.decompositions['outcome'];trigger=bool(material) and d.csr is not None and d.csr>=method.csr_threshold
            reason='documented_G1_approximation_not_original_controller'
        elif self.name=='B7':
            if self.p0 is None:
                self.p0=float(mature.outcome.mean());self.seen=set(mature.case_id)
            for row in mature.sort_values(['label_mature_at','case_id']).itertuples():
                if row.case_id in self.seen:continue
                self.seen.add(row.case_id)
                residual=row.outcome-self.p0
                self.plus=max(0.,self.plus+residual-cfg.cusum_slack)
                self.minus=max(0.,self.minus-residual-cfg.cusum_slack)
                if max(self.plus,self.minus)>=cfg.cusum_threshold:
                    trigger=True;self.plus=self.minus=0.
            reason='two_sided_fixed_mean_bernoulli_residual_cusum'
        else:raise ValueError('Controller unavailable')
        return bool(trigger),reason

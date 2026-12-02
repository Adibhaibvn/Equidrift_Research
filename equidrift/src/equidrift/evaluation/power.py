"""Fixed-arm planning arithmetic, not a sequential power bound."""
import numpy as np
from scipy.stats import norm


def required_per_arm(p0=.55,p1=.58,alpha=.1/6,power=.8):
    if not 0<p0<1 or not 0<p1<1 or p0==p1 or not 0<alpha<1 or not 0<power<1:
        raise ValueError('Nondegenerate probabilities, effect, alpha and power required')
    pbar=(p0+p1)/2
    return float((norm.ppf(1-alpha/2)*np.sqrt(2*pbar*(1-pbar))+
                  norm.ppf(power)*np.sqrt(p0*(1-p0)+p1*(1-p1)))**2/(p1-p0)**2)


def finite_power(n0,n1,p0,p1,alpha):
    if min(n0,n1)<=0:raise ValueError('Positive baseline and current sample sizes required')
    # Expected pooled-null threshold and alternative standard deviation.
    pooled=(n0*p0+n1*p1)/(n0+n1)
    threshold=norm.ppf(1-alpha/2)*np.sqrt(pooled*(1-pooled)*(1/n0+1/n1))
    sd=np.sqrt(p0*(1-p0)/n0+p1*(1-p1)/n1);delta=p1-p0
    return float(norm.cdf((-threshold-delta)/sd)+norm.sf((threshold-delta)/sd))


def planning_rows():
    rows=[]
    for q,family in [(.10,6),(.005,8),(.05,8),(.10,8)]:
        for effect in [.01,.03,.05,.07]:
            for share in [1.,.29,.028,.206,.029]:
                for window in [30,45,60]:
                    alpha=q/family;n=required_per_arm(.55,.55+effect,alpha)
                    capacity=87*share*window
                    rows.append(dict(q=q,family=family,alpha_first_rank=alpha,effect=effect,share=share,p0=.55,p1=.55+effect,assumption='printed_base_rate',
                                     window_days=window,required_per_arm=n,baseline_n=capacity,current_n=capacity,
                                     capacity_sufficient=capacity>=n,fixed_window_power=finite_power(capacity,capacity,.55,.55+effect,alpha),
                                     current_collection_days_existing_baseline=n/(87*share),
                                     two_arm_collection_days_no_baseline=2*n/(87*share),label_delay_days=60))
    for scenario,share,p0 in [('S2',.206,.50),('S5',.029,.52)]:
        for q in [.005,.05,.10]:
            for effect in [.01,.03,.05,.07]:
                for window in [30,45,60]:
                    alpha=q/8;n=required_per_arm(p0,p0+effect,alpha);capacity=87*share*window
                    rows.append(dict(q=q,family=8,alpha_first_rank=alpha,effect=effect,share=share,p0=p0,p1=p0+effect,
                                     assumption='simulation_marginal_base_rate_'+scenario,window_days=window,
                                     required_per_arm=n,baseline_n=capacity,current_n=capacity,capacity_sufficient=capacity>=n,
                                     fixed_window_power=finite_power(capacity,capacity,p0,p0+effect,alpha),
                                     current_collection_days_existing_baseline=n/(87*share),two_arm_collection_days_no_baseline=2*n/(87*share),label_delay_days=60))
    return rows

"""Calibration diagnostics with explicit sparse-data and estimation guards."""
import warnings
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.special import logit
from equidrift.evaluation.uncertainty import wilson


def reliability(frame):
    f=frame.dropna(subset=['outcome']).copy()
    f['bin']=np.minimum((f.probability*10).astype(int),9)
    rows=[]
    for b,x in f.groupby('bin'):
        lo,hi=wilson(int(x.outcome.sum()),len(x))
        rows.append(dict(bin=int(b),n=len(x),mean_probability=x.probability.mean(),
                         observed_rate=x.outcome.mean(),ci_low=lo,ci_high=hi,supported=len(x)>=30))
    return rows


def calibration_fit(frame):
    f=frame.dropna(subset=['outcome']);y=f.outcome.to_numpy(float)
    x=logit(f.probability.clip(1e-6,1-1e-6).to_numpy())
    base=dict(n=len(f),positives=int(y.sum()),intercept=None,slope=None,
              intercept_low=None,intercept_high=None,slope_low=None,slope_high=None)
    if len(f)<200 or min(y.sum(),len(y)-y.sum())<30 or np.std(x)<.05:
        return dict(base,status='unsupported_sample_or_probability_variation')
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always')
            model=sm.GLM(y,sm.add_constant(x),family=sm.families.Binomial()).fit(cov_type='HC0')
        if not model.converged or caught:
            return dict(base,status='fit_warning',warnings=';'.join(str(w.message) for w in caught))
        ci=model.conf_int()
        return dict(base,intercept=float(model.params[0]),slope=float(model.params[1]),
                    intercept_low=float(ci[0,0]),intercept_high=float(ci[0,1]),
                    slope_low=float(ci[1,0]),slope_high=float(ci[1,1]),status='estimated_HC0_case_asymptotic')
    except (ValueError,RuntimeError,np.linalg.LinAlgError) as e:
        return dict(base,status='fit_failed',warnings=str(e))

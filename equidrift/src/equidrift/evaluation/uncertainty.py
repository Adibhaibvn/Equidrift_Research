import numpy as np
from scipy.stats import norm


def wilson(success,n,alpha=.05):
    if n<=0:return (None,None)
    z=norm.ppf(1-alpha/2);p=success/n;den=1+z*z/n
    mid=(p+z*z/(2*n))/den;radius=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return float(mid-radius),float(mid+radius)


def paired_interval(differences,seed=20261104,repeats=2000):
    x=np.asarray(differences,float)
    if not len(x):return (None,None,None)
    rng=np.random.default_rng(seed)
    means=np.array([rng.choice(x,len(x),replace=True).mean() for _ in range(repeats)])
    return float(x.mean()),float(np.quantile(means,.025)),float(np.quantile(means,.975))

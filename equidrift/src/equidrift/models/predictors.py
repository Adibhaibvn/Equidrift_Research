import numpy as np
from scipy.special import expit
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder,StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline


def features(frame,policy):
    if policy not in ('assume_static_trace','group_only_assumption'):raise ValueError('Explicit feature assumption required')
    result=frame[['group']].copy()
    if policy=='assume_static_trace':
        result['log_amount']=np.log1p(frame.requested_amount.to_numpy(float))
        result['zero_amount']=frame.requested_amount.eq(0).astype(float).to_numpy()
        result['application_type']=frame.application_type.to_numpy()
    return result


class Predictor:
    def __init__(self,kind='pooled',policy='assume_static_trace',C=1.,seed=0):
        if kind not in ('pooled','group_effects','group_interactions'):raise ValueError('Unknown model kind')
        self.kind=kind;self.policy=policy;self.C=C;self.seed=seed

    def design(self,f):
        x=features(f,self.policy)
        if self.kind=='pooled' and self.policy=='assume_static_trace':x=x.drop(columns='group')
        if self.kind=='group_interactions' and 'log_amount' in x:
            # Group categories used for interactions are fitted only from training.
            for g in self.training_groups:x['amount_x_'+g]=x.log_amount*x.group.eq(g).astype(float)
        return x

    def fit(self,frame):
        if frame.empty:raise ValueError('No training cases')
        self.training_ids=tuple(frame.case_id);self.training_groups=sorted(frame.group.unique())
        self.training_end=frame.arrival.max()
        x=self.design(frame);y=frame.outcome.to_numpy(int)
        self.constant=float(y[0]) if len(np.unique(y))==1 else None
        if self.constant is not None:return self
        numeric=[c for c in x if c not in ('application_type','group')]
        categorical=[c for c in x if c in ('application_type','group')]
        pre=ColumnTransformer([('numeric',StandardScaler(),numeric),('category',OneHotEncoder(handle_unknown='ignore'),categorical)])
        self.pipeline=Pipeline([('features',pre),('model',LogisticRegression(C=self.C,max_iter=1000,random_state=self.seed))])
        self.pipeline.fit(x,y)
        if self.pipeline.named_steps['model'].n_iter_.max()>=1000:raise RuntimeError('Logistic fit did not converge')
        return self

    def predict(self,frame):
        if self.constant is not None:return np.full(len(frame),self.constant)
        return self.pipeline.predict_proba(self.design(frame))[:,1]

import pandas as pd


def audit_split(train,validation,at):
    if set(train.case_id)&set(validation.case_id):raise ValueError('Train/validation overlap')
    for name,f in [('train',train),('validation',validation)]:
        if not f.empty and (f.label_mature_at>at).any():raise ValueError('Immature '+name)
    if not train.empty and not validation.empty and train.arrival.max()>=validation.arrival.min():
        raise ValueError('Training is not strictly before validation')


def audit_predictions(predictions):
    if predictions.empty:return
    if predictions.duplicated(['controller','case_id']).any():raise ValueError('Duplicate primary predictions')
    if (predictions.model_available_at>predictions.predicted_at).any():raise ValueError('Model from the future')
    if (predictions.predicted_at!=predictions.arrival).any():raise ValueError('Prediction must be at application arrival')
    if not predictions.probability.between(0,1).all():raise ValueError('Invalid probabilities')

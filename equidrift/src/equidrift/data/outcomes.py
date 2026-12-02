"""Fixed-horizon event outcomes with common, conservative label maturity."""

import pandas as pd


def fixed_horizon_labels(cases, observation_end, horizon_days):
    result = cases[["case_id", "arrival", "group"]].copy()
    result["horizon_days"] = horizon_days
    result["label_mature_at"] = cases.arrival + pd.Timedelta(days=horizon_days)
    mature = result.label_mature_at.le(observation_end)
    result["eligible"] = mature
    result["inclusion_reason"] = "insufficient_followup"
    result.loc[mature, "inclusion_reason"] = "eligible_full_horizon"
    for name, source in [("outcome", "accepted_at"), ("rework", "rework_at")]:
        within = cases[source].notna() & cases[source].le(result.label_mature_at)
        result[name] = within.astype("Int8").where(mature, pd.NA)
    return result

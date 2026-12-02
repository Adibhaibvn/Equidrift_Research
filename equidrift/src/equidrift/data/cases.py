import json
from pathlib import Path

import pandas as pd

from .cohorts import assign_groups, period_labels
from .outcomes import fixed_horizon_labels


ACTIVITIES = {
    "accepted": "O_Accepted", "rework": "A_Incomplete",
    "denied": "A_Denied", "refused": "O_Refused",
    "cancelled": "A_Cancelled", "pending": "A_Pending",
    "preaccepted": "A_Accepted", "fraud": "W_Assess potential fraud",
}


def build_cases(config):
    dest = Path(config["processed_dir"])
    traces = pd.read_parquet(dest / "traces.parquet")
    events = pd.read_parquet(dest / "events.parquet", columns=[
        "case_id", "event_index", "activity", "timestamp", "offer_id"])
    gb = events.groupby("case_id", sort=False)
    cases = traces.set_index("case_id").join(gb.timestamp.agg(arrival="min", last_event="max", event_count="size"))
    cases["duration_hours"] = (cases.last_event - cases.arrival).dt.total_seconds() / 3600
    for name, activity in ACTIVITIES.items():
        selected = events.loc[events.activity.eq(activity)].groupby("case_id").timestamp
        cases[f"{name}_at"] = selected.min()
        cases[f"{name}_count"] = selected.size().reindex(cases.index, fill_value=0)
        cases[f"{name}_any"] = cases[f"{name}_count"].gt(0)
    cases["offer_count"] = events.loc[events.activity.eq("O_Created")].groupby("case_id").offer_id.nunique().reindex(cases.index, fill_value=0)
    cases["group"] = assign_groups(cases.loan_goal, config["group_mapping"], config["unmapped_group"])
    cases["period"] = period_labels(cases.arrival, config["periods"])
    # Trace attributes have no individual change timestamps. Do not assert arrival availability.
    cases["feature_available_at"] = pd.Series(pd.NaT, index=cases.index, dtype="datetime64[us, UTC]")
    cases["feature_availability_status"] = "trace_snapshot_untimestamped"
    cases["endpoint_time"] = cases.accepted_at
    cases = cases.reset_index()
    end = events.timestamp.max()
    horizons = sorted(set([config["primary_horizon_days"], *config["sensitivity_horizons_days"]]))
    labels = pd.concat([fixed_horizon_labels(cases, end, h) for h in horizons], ignore_index=True)
    cases.to_parquet(dest / "cases.parquet", index=False)
    labels.to_parquet(dest / "labels.parquet", index=False)
    # Order diagnostics concern original within-trace order; no events are deduplicated.
    backward = gb.timestamp.diff().lt(pd.Timedelta(0))
    ties = events.duplicated(["case_id", "timestamp"], keep=False)
    return cases, labels, {
        "observation_end": end.isoformat(), "event_start": events.timestamp.min().isoformat(),
        "arrival_start": cases.arrival.min().isoformat(), "arrival_end": cases.arrival.max().isoformat(),
        "backward_steps_in_trace_order": int(backward.sum()),
        "events_in_timestamp_ties": int(ties.sum()),
        "loan_goal_counts": {str(k): int(v) for k,v in cases.loan_goal.value_counts(dropna=False).items()},
        "missing_case_attributes": {c: int(cases[c].isna().sum()) for c in ["requested_amount", "loan_goal", "application_type"]},
        "feature_availability": "Trace snapshot only; individual attribute availability at arrival is not independently established.",
    }

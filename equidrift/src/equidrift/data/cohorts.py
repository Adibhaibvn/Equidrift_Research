import pandas as pd


def assign_groups(goals, mapping, unmapped="Unmapped"):
    lookup = {}
    for group, values in mapping.items():
        for value in values:
            if value in lookup:
                raise ValueError(f"Overlapping group assignment: {value}")
            lookup[value] = group
    return goals.map(lookup).fillna(unmapped)


def period_labels(arrival, periods):
    values = pd.Series("outside_comparison", index=arrival.index)
    start, split, end = (pd.Timestamp(periods[k]) for k in ("pre_start", "split", "post_end_exclusive"))
    values.loc[arrival.ge(start) & arrival.lt(split)] = "pre_Jan_May"
    values.loc[arrival.ge(split) & arrival.lt(end)] = "post_Jun_Nov"
    return values

**Phase 1 data dictionary**

All timestamps are timezone-aware UTC. Rates are proportions except fields explicitly labelled percent or pp. Raw attributes are preserved; no protected-group inference is made.

**events.parquet**

| column | type | definition |
| --- | --- | --- |
| case_id | string | Original trace concept:name; one application, not one offer. |
| trace_index | int32 | Zero-based trace order in source XML. |
| event_index | int32 | Zero-based source order within the case; use to break ties if any. |
| activity | string | Exact original event name; whitespace is preserved. |
| timestamp | timestamp[us, tz=UTC] | Original event occurrence timestamp converted to UTC. |
| lifecycle | string | Original workflow lifecycle transition; not automatically a completed activity. |
| event_id | string | Original event identifier. |
| offer_id | string | OfferID on offer-state events; EventID for O_Create Offer. |
| event_origin | string | Original EventOrigin field. |
| attributes_json | string | All direct event attributes with XES scalar types, serialized as JSON. |

**traces.parquet**

| column | type | definition |
| --- | --- | --- |
| case_id | large_string | Original trace concept:name; one application, not one offer. |
| trace_index | int64 | Zero-based trace order in source XML. |
| loan_goal | large_string | Untimestamped raw trace LoanGoal; original spelling. |
| application_type | large_string | Untimestamped raw trace ApplicationType. |
| requested_amount | double | Untimestamped raw RequestedAmount; zeros retained, semantics unverified. |
| trace_attributes_json | large_string | All direct trace attributes as JSON. |

**cases.parquet**

| column | type | definition |
| --- | --- | --- |
| case_id | large_string | Original trace concept:name; one application, not one offer. |
| trace_index | int64 | Zero-based trace order in source XML. |
| loan_goal | large_string | Untimestamped raw trace LoanGoal; original spelling. |
| application_type | large_string | Untimestamped raw trace ApplicationType. |
| requested_amount | double | Untimestamped raw RequestedAmount; zeros retained, semantics unverified. |
| trace_attributes_json | large_string | All direct trace attributes as JSON. |
| arrival | timestamp[us, tz=UTC] | Minimum event timestamp per application. |
| last_event | timestamp[us, tz=UTC] | Maximum observed event timestamp; does not prove process completion. |
| event_count | int64 | Number of event rows, including repeated workflow lifecycle events. |
| duration_hours | double | Observed last_event minus arrival in hours; descriptive log span. |
| accepted_at | timestamp[us, tz=UTC] | First timestamp of accepted activity (see cases.ACTIVITIES). |
| accepted_count | int64 | Number of accepted event rows, including repeated lifecycle transitions. |
| accepted_any | bool | Presence of accepted activity anywhere in the capture; not a fixed-horizon label. |
| rework_at | timestamp[us, tz=UTC] | First timestamp of rework activity (see cases.ACTIVITIES). |
| rework_count | int64 | Number of rework event rows, including repeated lifecycle transitions. |
| rework_any | bool | Presence of rework activity anywhere in the capture; not a fixed-horizon label. |
| denied_at | timestamp[us, tz=UTC] | First timestamp of denied activity (see cases.ACTIVITIES). |
| denied_count | int64 | Number of denied event rows, including repeated lifecycle transitions. |
| denied_any | bool | Presence of denied activity anywhere in the capture; not a fixed-horizon label. |
| refused_at | timestamp[us, tz=UTC] | First timestamp of refused activity (see cases.ACTIVITIES). |
| refused_count | int64 | Number of refused event rows, including repeated lifecycle transitions. |
| refused_any | bool | Presence of refused activity anywhere in the capture; not a fixed-horizon label. |
| cancelled_at | timestamp[us, tz=UTC] | First timestamp of cancelled activity (see cases.ACTIVITIES). |
| cancelled_count | int64 | Number of cancelled event rows, including repeated lifecycle transitions. |
| cancelled_any | bool | Presence of cancelled activity anywhere in the capture; not a fixed-horizon label. |
| pending_at | timestamp[us, tz=UTC] | First timestamp of pending activity (see cases.ACTIVITIES). |
| pending_count | int64 | Number of pending event rows, including repeated lifecycle transitions. |
| pending_any | bool | Presence of pending activity anywhere in the capture; not a fixed-horizon label. |
| preaccepted_at | timestamp[us, tz=UTC] | First timestamp of preaccepted activity (see cases.ACTIVITIES). |
| preaccepted_count | int64 | Number of preaccepted event rows, including repeated lifecycle transitions. |
| preaccepted_any | bool | Presence of preaccepted activity anywhere in the capture; not a fixed-horizon label. |
| fraud_at | timestamp[us, tz=UTC] | First timestamp of fraud activity (see cases.ACTIVITIES). |
| fraud_count | int64 | Number of fraud event rows, including repeated lifecycle transitions. |
| fraud_any | bool | Presence of fraud activity anywhere in the capture; not a fixed-horizon label. |
| offer_count | int64 | Distinct OfferID values on O_Created, application-level. |
| group | large_string | Exact config membership; OtherRare is preserved separately. |
| period | large_string | Half-open UTC Jan-May/Jun-Nov contrast; December is outside_comparison. |
| feature_available_at | timestamp[us, tz=UTC] | Null: trace attributes have no independently known availability timestamps. |
| feature_availability_status | large_string | Explicit trace_snapshot_untimestamped status. |
| endpoint_time | timestamp[us, tz=UTC] | First observed O_Accepted, including when after a selected horizon. |

**labels.parquet**

| column | type | definition |
| --- | --- | --- |
| case_id | large_string | Original trace concept:name; one application, not one offer. |
| arrival | timestamp[us, tz=UTC] | Minimum event timestamp per application. |
| group | large_string | Exact config membership; OtherRare is preserved separately. |
| horizon_days | int64 | Fixed elapsed observation interval, 45/60/75 days. |
| label_mature_at | timestamp[us, tz=UTC] | arrival + horizon_days; common release time for positives and negatives. |
| eligible | bool | Whether capture_end >= label_mature_at. |
| inclusion_reason | large_string | eligible_full_horizon or insufficient_followup. |
| outcome | int8 | Nullable 0/1 O_Accepted event within horizon. Null if immature. |
| rework | int8 | Nullable 0/1 A_Incomplete event within horizon. Null if immature. |

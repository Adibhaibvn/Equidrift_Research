**Phase 1 completed: independent research foundation and numerical audit**

The user confirmed that original code does not exist. A new reproducible implementation has been built from the official BPI 2017 compressed XES log. No original executable pipeline or editable manuscript was recovered. This is an independent implementation; original adaptation/controller results remain unreplicated.

The downloaded file matches the publisher's MD5 and has pinned SHA256 `183c5e5189282779c811c78c33ff936351b3dd201165d612211fc220936f8249`. Parsing verifies **31,509 cases**, **1,202,267 events** and **26 distinct activities**. Original event order, lifecycle values and offer IDs are preserved. The event table has no within-case backward timestamp steps or timestamp ties in this release. A project virtual environment and exact dependency freeze are available.

The fixed-horizon label table has 94,527 case–horizon rows. Every case has a group and a documented follow-up eligibility decision; immature outcomes are missing rather than negative. Primary H60 admits **29,369** applications and excludes **2,140** for insufficient follow-up.

| horizon_days | eligible | excluded_followup | accepted_within_horizon |
| --- | --- | --- | --- |
| 45 | 30535 | 974 | 16198 |
| 60 | 29369 | 2140 | 15997 |
| 75 | 28104 | 3405 | 15380 |

The verified capture end is `2017-02-01T14:11:03.499000+00:00`. This agrees with the official metadata after timezone conversion. Use this global cutoff for follow-up; the final event of a particular case does not prove completion of its process.

**Findings that change the manuscript**

1. The draft's June–November denominator of 18,064 includes **226 December applications**. Literal Jan–May has 11,305 cases; literal June–November has 17,838. The printed monthly mean 2,973 is correct for June–November; the two exhibits used different periods. A named alternative including December reconstructs the draft's aggregate contrast.
2. For the corrected Jan–November contrast, the primary fixed-H60 event rates are **53.9761% versus 54.7763%**, a **0.8002 pp** change (95% interval **[-0.3729, 1.9742]**, p=0.181344). This is exploratory descriptive evidence, not proof of policy stability. The legacy ever-event version is separately reported.
3. **125** mature applications have an accepted event only after day 60. Consequently “at least 60 days of observation” and “acceptance within 60 days” are different estimands. They must not share unlabeled percentages.
4. The stated DebtRelated membership yields **1,500**, not 1,531, H60 cases. The remaining **31** belong to Business goal and Debt restructuring. Mapping those rare cases into DebtRelated exactly reproduces the printed total but is not documented in the paper. The primary implementation retains **OtherRare**; all seven group memberships and raw spellings are explicit.
5. Fraud-assessment activity has **3,282 events but 303 distinct applications**. Therefore 10.4 events/100 applications is not 10.4% of applications assessed; the distinct-application rate is 0.9616%. Lifecycle repetitions matter.
6. RequestedAmount contains **3,080 zeros**, no negatives, and no missing values. A raw log transform is invalid. The printed means are not reproduced by the listed raw cohort definition; positive-only alternatives also do not reproduce them. See `amount_definition_variants.csv`; leave the discrepancy unresolved rather than choosing an undocumented filter.
7. All 31,509 cases contain A_Accepted, and O_Accepted case membership exactly matches A_Pending. The extract supports event-defined acceptance/activation monitoring but does not represent all initial lending eligibility decisions. It has no protected demographic or repayment-default endpoint in this analysis.
8. Trace features have no individual availability timestamps. `feature_available_at` remains null. Future predictors require an explicit static-attribute availability assumption and sensitivity checks; Phase 1 does not certify prospective availability.
9. The dataset record references default reuse terms, not an explicit CC0 event-log license. The exact archived August 2016 terms state attribution and noncommercial-use conditions. The terms record's own CC0 label must not be substituted for the event log's terms. Attribution/provenance are recorded; nothing has been published externally.

**Primary group contrast, corrected periods and fixed-H60 labels**

The diagnostic family includes seven groups. Small expected 2x2 cells use Fisher exact; other comparisons use a pooled z-test. Intervals are unadjusted Newcombe 95% difference intervals; BH q=.10 flags are exploratory, per-family statements, not stream-wide error control.

| group | n_pre | n_post | change_pp | p | p_bh | bh_q10_significant |
| --- | --- | --- | --- | --- | --- | --- |
| Car | 3693 | 4927 | -1.24949 | 0.250743 | 0.4388 | False |
| DebtRelated | 553 | 931 | -0.458198 | 0.863448 | 0.863448 | False |
| HomeImprove | 2640 | 4393 | 1.20011 | 0.322339 | 0.451275 | False |
| Leisure | 310 | 502 | 6.12775 | 0.0885058 | 0.30977 | False |
| LoanTakeover | 1856 | 3307 | 4.90395 | 0.000684521 | 0.00479165 | True |
| OtherRare | 20 | 11 | -11.8182 | 0.675719 | 0.788339 | False |
| Unspecified | 2233 | 3767 | -1.58716 | 0.233346 | 0.4388 | False |

The LoanTakeover contrast remains positive under this revised endpoint and period definition. This describes an observed subgroup association; it does not identify an underwriting intervention.

**Audit coverage**

The encoded comparison checks 32 printed numerical claims: 23 match their stated rounding tolerances and 9 differ under the explicitly named recomputation. This is a selected numerical audit, not verification of every statement in the PDF.

| claim | manuscript_value | recomputed_value | status |
| --- | --- | --- | --- |
| raw_cases | 31509 | 31509 | matches |
| raw_events | 1.20227e+06 | 1.20227e+06 | matches |
| activities | 26 | 26 | matches |
| 60day_eligible_cases | 29369 | 29369 | matches |
| Table4_pre_n | 11305 | 11305 | matches |
| Table4_post_n | 18064 | 17838 | differs |
| Table2_rate_pre_percent | 54.42 | 54.4184 | matches |
| Table2_rate_post_percent | 55.19 | 55.1968 | differs |
| Table2_approval_change_pp | 0.77 | 0.778372 | differs |
| Table2_approval_p | 0.194 | 0.193184 | differs |
| Table1_group_Car | 8677 | 8677 | matches |
| Table1_group_HomeImprove | 7090 | 7090 | matches |
| Table1_group_Unspecified | 6043 | 6043 | matches |
| Table1_group_LoanTakeover | 5211 | 5211 | matches |
| Table1_group_DebtRelated | 1531 | 1500 | differs |
| Table1_group_Leisure | 817 | 817 | matches |
| Table2_mean_monthly_pre_all_arrivals | 2261 | 2261 | matches |
| Table2_mean_monthly_post_all_arrivals | 2973 | 2973 | matches |
| June_vs_May_volume_percent | 45 | 45.1161 | matches |
| Table2_median_amount_pre | 10000 | 10000 | matches |
| Table2_mean_amount_pre | 15531 | 14709 | differs |
| Table2_median_amount_post | 15000 | 15000 | matches |
| Table2_mean_amount_post | 18590 | 16953.3 | differs |
| accepted_delay_median_days | 14.8 | 14.8227 | matches |
| accepted_delay_mean_days | 18.1 | 18.1118 | matches |
| accepted_delay_p90_days | 32.9 | 32.8749 | matches |
| accepted_delay_p95_days | 40 | 39.9955 | matches |
| fraud_activity_events_per_100_cases | 10.4 | 10.4161 | matches |
| Table4_LoanTakeover_change_pp_legacy | 5.13 | 5.1336 | matches |
| Eq5_aggregate_days | 47 | 65.7071 | differs |
| Eq5_Car29_days | 160 | 226.576 | differs |
| accepted_within_60_percent | 99 | 99.2744 | matches |

The exact reason for the amount means and some original p-values cannot be established without undocumented definitions. The paper's PSR time series, DDI/DIR trajectories, controller totals, and Table 7 refitting results require new implementations in later phases. They are not counted as reproduced.

**Implemented deliverables and verification**

- `src/equidrift/data/`: streaming XES ingestion, case building, exact groups, horizon labels and period definitions.
- `src/equidrift/audit/original_results.py`: descriptive headline audit, alternate periods, amount-filter diagnostics, group comparisons and case/event distinctions.
- `config/data.yaml`: pinned dataset identity, endpoints, seven groups, horizons, periods and seed.
- `data/processed/`: events, traces, cases and labels in compressed Parquet.
- `outputs/phase1/`: machine-readable cohort, audit, statistical and provenance outputs.
- `docs/protocol.md`, `endpoint_decision.md`, `provenance.md`, `input_manifest.json`, `data_dictionary.md`: scope, definitions, assumptions, frozen sources and future evaluation contract.
- `requirements.lock.txt`, `.venv/`, `scripts/run_phase1.sh`: actual runtime freeze and complete regeneration command.

**10 tests passed**, with 0 failures/errors. Tests cover typed/namespaced XES ingestion, offer IDs and event order, duplicate attribute rejection, naive timestamp rejection, exact horizon boundaries, missing immature labels including early positives, December exclusion, explicit group assignment, and real-data integrity. The environment dependency check also passed. Tests are internal checks, not independent coauthor replication.

An additional full command rerun in the same environment reproduced 10 processed data/audit files byte-for-byte. The comparison is stored in `outputs/phase1/reproduction_check.json`; this checks reproducibility within this environment, not portability to an untested platform.

**Phase 1 exit decision and Phase 2**

Phase 1's data/code/protocol deliverables are complete. No final performance advantage, causal policy attribution, verified feature availability, or journal acceptance is claimed. The requested amount means and exact original dynamic experiments remain explicit unresolved historical claims.

Next implement CSR with instability/overlap handling, a subgroup route that survives aggregate cancellation, KPI-specific provenance, sample guards, the Ratifier episode state machine and its counterexample tests. Then implement the mature-label replay before running benchmark experiments. Use the locked protocol and record any amendment. Original numerical claims must be replaced or clearly bounded when the revised manuscript is written.

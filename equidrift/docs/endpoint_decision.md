**Endpoint and population decision — Phase 1**

Use an event-defined primary endpoint: whether an application contains `O_Accepted` within 60 elapsed days of its first event. Do not call this repayment success, affordability, institutional underwriting-policy change, or an approval opportunity for every applicant. All 31,509 cases have `A_Accepted`; this extract cannot estimate the probability of initial acceptance over applicants excluded upstream.

The official DATA.xml describes multiple offers per application and labels ApplicationType, LoanGoal and RequestedAmount at trace level. It does not record change times for those trace attributes. In the parsed data, the set of cases with `O_Accepted` exactly matches the set with `A_Pending`, but this empirical alignment does not supply a causal interpretation of the event.

The primary label is defined per application, using any corresponding accepted-offer event within the horizon. It remains independent of whether another offer was created, refused or cancelled. Keep separate event-presence flags and full activity records; do not resolve contradictory offer states by arbitrary precedence. No case containing both `O_Accepted` and the tested refused/denied/cancelled application flags was found in the current extract; 98 cases have none of the selected terminal flags.

For historical manuscript auditing only, retain `accepted_any`: any `O_Accepted` in the available capture, among cases with at least 60 days of possible observation. That definition differs from fixed H60 because some accepted events occur after 60 days. The difference is measured and never silently overwritten.

The shared observation cutoff is the actual latest timestamp: 2017-02-01T14:11:03.499Z, agreeing with the official metadata timezone offset. Labels are null when the entire horizon is unavailable. Early positives are also held until common maturity in the primary evaluation. Fixed 45/75-day labels are stored separately.

LoanGoal groups follow exact listed membership, including real raw spellings. Add OtherRare for Business goal and Debt restructuring; all cases are assigned. This is a documented change from the draft's six-group presentation. The two raw categories contain 32 cases overall and 31 in H60. Mapping both to DebtRelated recreates the draft's DebtRelated total, but that mapping is unreported and is retained only as an audit diagnostic.

RequestedAmount has 3,080 zeros and no negative values. The raw trace values are preserved, their meaning is uncertain, and feature-availability timestamps remain unknown. Future predictor evaluation must explicitly disclose the static-attribute assumption and use a zero-safe transformation with sensitivity checks.

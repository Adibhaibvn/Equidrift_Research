"""Mechanism labels used for generation and episode-matching only, never detection."""
SCENARIOS={
    'S0':'stationary_null','S1':'pure_group_mix','S2':'single_group_conditional',
    'S3':'combined_mix_and_conditional','S4':'opposing_group_cancellation',
    'S5':'rare_group_conditional','S6':'gradual_and_recurring','S7':'outcome_delay_only',
    'S8':'within_group_covariate_mix_fixed_fine_mechanism',
}
GROUPS=('Car','HomeImprove','Unspecified','LoanTakeover','DebtRelated','Leisure')
SHARES=(.295,.241,.206,.177,.052,.029)
RATES=(.40,.70,.50,.55,.58,.52)

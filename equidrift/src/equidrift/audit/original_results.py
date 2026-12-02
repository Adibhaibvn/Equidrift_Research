"""Descriptive audit of printed claims; not a reconstruction of unreported controllers."""

import json
from math import sqrt
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.proportion import proportions_ztest, confint_proportions_2indep


def contrast(frame, outcome):
    a = frame.loc[frame.period.eq("pre_Jan_May"), outcome].astype(float)
    b = frame.loc[frame.period.eq("post_Jun_Nov"), outcome].astype(float)
    if not len(a) or not len(b):
        return {"n_pre": len(a), "n_post": len(b)}
    method = "two_proportion_z_pooled"
    pooled = (a.sum()+b.sum())/(len(a)+len(b))
    if pooled in (0.,1.):
        z,p=0.,1.
        method="degenerate_identical_outcomes"
    else:
        z, p = proportions_ztest([b.sum(), a.sum()], [len(b), len(a)])
    if min(len(a)*pooled,len(a)*(1-pooled),len(b)*pooled,len(b)*(1-pooled)) < 5:
        _, p = stats.fisher_exact([[int(b.sum()),len(b)-int(b.sum())],
                                  [int(a.sum()),len(a)-int(a.sum())]])
        method = "fisher_exact_two_sided_sparse"
    lo, hi = confint_proportions_2indep(int(b.sum()), len(b), int(a.sum()), len(a), method="newcomb")
    return {"n_pre": len(a), "n_post": len(b), "positive_pre": int(a.sum()), "positive_post": int(b.sum()),
            "rate_pre": a.mean(), "rate_post": b.mean(), "change_pp": 100*(b.mean()-a.mean()),
            "z": z, "p": p, "test": method, "ci95_low_pp": lo*100, "ci95_high_pp": hi*100}


def audit(config):
    out = Path(config["output_dir"])
    cases = pd.read_parquet(Path(config["processed_dir"]) / "cases.parquet")
    labels = pd.read_parquet(Path(config["processed_dir"]) / "labels.parquet")
    manifest = json.loads((out / "run_manifest.json").read_text())
    h = config["primary_horizon_days"]
    primary = labels.loc[labels.horizon_days.eq(h) & labels.eligible]
    eligible = cases.merge(primary[["case_id", "outcome", "rework"]], on="case_id", validate="one_to_one")
    explicit = eligible.loc[eligible.period.ne("outside_comparison")]
    rows = []
    def check(name, printed, recomputed, tolerance=0, detail=""):
        ok = abs(printed-recomputed) <= tolerance
        rows.append({"claim": name, "manuscript_value": printed, "recomputed_value": recomputed,
                     "tolerance": tolerance, "status": "matches" if ok else "differs", "detail": detail})
    check("raw_cases", 31509, len(cases))
    check("raw_events", 1202267, manifest["counts"]["events"])
    check("activities", 26, len(manifest["counts"]["activities"]))
    check("60day_eligible_cases", 29369, len(eligible), detail="arrival + 60 elapsed days <= maximum event timestamp")
    pre = explicit.loc[explicit.period.eq("pre_Jan_May")]
    post = explicit.loc[explicit.period.eq("post_Jun_Nov")]
    check("Table4_pre_n",11305,len(pre));check("Table4_post_n",18064,len(post))
    anycontrast = contrast(explicit, "accepted_any")
    fixedcontrast = contrast(explicit, "outcome")
    for name,value in [("rate_pre",54.42),("rate_post",55.19)]:
        check("Table2_"+name+"_percent",value,100*anycontrast[name],.005, "literal Jan-May vs Jun-Nov; ever O_Accepted among H60-eligible cases")
    check("Table2_approval_change_pp",.77,anycontrast["change_pp"],.005)
    check("Table2_approval_p",.194,anycontrast["p"],.0005)
    segment_rows=[]
    for cohort,frame in [("explicit_Jan_Nov",explicit),("all_H60_eligible",eligible)]:
        # Diagnostic alternative includes Dec 1-3 in the post period, explicitly labelled.
        frame=frame.copy()
        if cohort=="all_H60_eligible":
            frame.loc[frame.arrival.ge(pd.Timestamp(config["periods"]["split"])),"period"]="post_Jun_Nov"
        for endpoint in ["accepted_any","outcome"]:
            data=[]
            for group,g in frame.groupby("group"):
                data.append({"cohort":cohort,"endpoint":endpoint,"group":group,**contrast(g,endpoint)})
            valid=[r for r in data if "p" in r]
            if valid:
                rejected,adj,_,_=multipletests([r["p"] for r in valid],alpha=.1,method="fdr_bh")
                for r,a,b in zip(valid,adj,rejected):r.update(p_bh=a,bh_q10_significant=bool(b))
            segment_rows.extend(data)
    pd.DataFrame(segment_rows).to_csv(out/"segment_contrasts.csv",index=False)
    original_counts={"Car":8677,"HomeImprove":7090,"Unspecified":6043,"LoanTakeover":5211,"DebtRelated":1531,"Leisure":817}
    for group,n in original_counts.items():check("Table1_group_"+group,n,int(eligible.group.eq(group).sum()))
    arrival_month = cases.arrival.dt.strftime("%Y-%m")
    monthly = cases.groupby(arrival_month).agg(n_all=("case_id","size"),median_amount=("requested_amount","median"),mean_amount=("requested_amount","mean"))
    for name,frame in [("H60_eligible",eligible),("explicit_Jan_Nov",explicit)]:
        months=frame.arrival.dt.strftime("%Y-%m")
        monthly[name+"_n"]=frame.groupby(months).size()
        monthly[name+"_ever_rate"]=frame.groupby(months).accepted_any.mean()
        monthly[name+"_duration_hours"]=frame.groupby(months).duration_hours.mean()
        monthly[name+"_rework_rate"]=frame.groupby(months).rework_any.mean()
    monthly.to_csv(out/"monthly_summary.csv")
    pre_all=cases.loc[cases.period.eq("pre_Jan_May")]
    post_all=cases.loc[cases.period.eq("post_Jun_Nov")]
    check("Table2_mean_monthly_pre_all_arrivals",2261,len(pre_all)/5,.5)
    check("Table2_mean_monthly_post_all_arrivals",2973,len(post_all)/6,.5)
    check("June_vs_May_volume_percent",45,100*(monthly.loc["2016-06","n_all"]/monthly.loc["2016-05","n_all"]-1),.5)
    for name,frame,median,mean in [("pre",pre,10000,15531),("post",post,15000,18590)]:
        check("Table2_median_amount_"+name,median,float(frame.requested_amount.median()))
        check("Table2_mean_amount_"+name,mean,float(frame.requested_amount.mean()),.5)
    delays=(cases.accepted_at-cases.arrival).dt.total_seconds()/86400
    check("accepted_delay_median_days",14.8,float(delays.median()),.05)
    check("accepted_delay_mean_days",18.1,float(delays.mean()),.05)
    check("accepted_delay_p90_days",32.9,float(delays.quantile(.9)),.05)
    check("accepted_delay_p95_days",40.,float(delays.quantile(.95)),.05)
    check("fraud_activity_events_per_100_cases",10.4,100*cases.fraud_count.sum()/len(cases),.05)
    diagnostics = {
        "primary_fixed_horizon_contrast":fixedcontrast,"legacy_ever_event_contrast":anycontrast,
        "eligible_cases_outside_named_periods":int(len(eligible)-len(explicit)),
        "late_acceptance_after_horizon_eligible":int((eligible.accepted_any & eligible.outcome.eq(0)).sum()),
        "all_accepted_cases":int(cases.accepted_any.sum()),
        "accepted_delay_quantiles_days":{str(q):float(delays.quantile(q)) for q in [.5,.9,.95,.99]},
        "accepted_within_60_fraction_among_ever_accepted":float(delays.dropna().le(60).mean()),
        "fraction_with_multiple_offers":float(cases.offer_count.gt(1).mean()),
        "terminal_status_combinations":cases.groupby(["accepted_any","denied_any","refused_any","cancelled_any"],dropna=False).size().reset_index(name="n").to_dict("records"),
        "fraud_assessment_event_count":int(cases.fraud_count.sum()),
        "fraud_assessment_case_count":int(cases.fraud_any.sum()),
        "cases_with_preacceptance":int(cases.preaccepted_any.sum()),
        "accepted_vs_pending_case_disagreement":int(cases.accepted_any.ne(cases.pending_any).sum()),
        "unmapped_cases":int(cases.group.eq("Unmapped").sum()),
        "missing_requested_amount":int(cases.requested_amount.isna().sum()),
        "nonpositive_requested_amount":int(cases.requested_amount.le(0).sum()),
        "ks_amount_pre_post":float(stats.ks_2samp(pre.requested_amount,post.requested_amount).pvalue),
    }
    comp=pd.crosstab(explicit.period,explicit.loan_goal)
    diagnostics["loan_goal_chi2_p"] = float(stats.chi2_contingency(comp)[1])
    diagnostics["rare_loan_goal_counts"]=manifest["diagnostics"]["loan_goal_counts"]
    variants=[]
    for name,frame in [("explicit_Jan_Nov",explicit),("all_H60_eligible",eligible)]:
        frame=frame.copy()
        if name=="all_H60_eligible":
            frame.loc[frame.arrival.ge(pd.Timestamp(config["periods"]["split"])),"period"]="post_Jun_Nov"
        for period,g in frame.groupby("period"):
            for filt,amounts in [("all_amounts",g.requested_amount),("positive_only",g.loc[g.requested_amount.gt(0),"requested_amount"])]:
                variants.append({"cohort":name,"period":period,"amount_filter":filt,"n":len(amounts),"mean":amounts.mean(),"median":amounts.median()})
    pd.DataFrame(variants).to_csv(out/"amount_definition_variants.csv",index=False)
    fallback=eligible.copy()
    fallback.loc[fallback.group.eq("OtherRare"),"group"]="DebtRelated"
    diagnostic_group_counts=fallback.groupby("group").size().to_dict()
    diagnostics["undocumented_otherrare_to_debt_fallback_counts"]=diagnostic_group_counts
    diagnostics["undocumented_fallback_warning"]="Diagnostic only: mapping OtherRare to DebtRelated reproduces six printed group totals, but is not justified by the manuscript's listed schema. Primary schema keeps OtherRare separate."
    diagnostics["legacy_post_including_Dec_contrast"] = contrast(eligible.assign(period=np.where(eligible.arrival.lt(pd.Timestamp(config["periods"]["split"])),"pre_Jan_May","post_Jun_Nov")),"accepted_any")
    legacy=eligible.assign(period=np.where(eligible.arrival.lt(pd.Timestamp(config["periods"]["split"])),"pre_Jan_May","post_Jun_Nov"))
    loan=contrast(legacy.loc[legacy.group.eq("LoanTakeover")],"accepted_any")
    diagnostics["legacy_LoanTakeover_contrast"]=loan
    check("Table4_LoanTakeover_change_pp_legacy",5.13,loan["change_pp"],.005,"H60 eligibility, ever event, post extends through Dec 3")
    normal=NormalDist();p0,p1=.55,.58;alpha=.10/6;pbar=(p0+p1)/2
    n=((normal.inv_cdf(1-alpha/2)*sqrt(2*pbar*(1-pbar))+normal.inv_cdf(.8)*sqrt(p0*(1-p0)+p1*(1-p1)))/(p1-p0))**2
    power={"assumptions":"Literal Eq5: equal-size arms, p0=.55, p1=.58, alpha=.1/6, power=.8, lambda=87/day; not validated rolling latency", "n_per_arm":n,"aggregate_days":n/87,"Car29_days":n/(87*.29),"Leisure2_8_days":n/(87*.028)}
    (out/"printed_power_formula_check.json").write_text(json.dumps(power,indent=2)+"\n")
    check("Eq5_aggregate_days",47,power["aggregate_days"],.5,"Literal printed settings, independent formula evaluation")
    check("Eq5_Car29_days",160,power["Car29_days"],.5,"Literal printed settings, independent formula evaluation")
    check("accepted_within_60_percent",99,100*diagnostics["accepted_within_60_fraction_among_ever_accepted"],.5)
    (out/"audit_details.json").write_text(json.dumps(diagnostics,indent=2,default=str)+"\n")
    pd.DataFrame(rows).to_csv(out/"original_vs_recomputed.csv",index=False)
    print(json.dumps({"matches":sum(r["status"]=="matches" for r in rows),"differs":sum(r["status"]=="differs" for r in rows),**diagnostics},indent=2,default=str))

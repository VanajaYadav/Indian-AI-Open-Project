"""M4: A/B readout. Unit of analysis = assigned customer, including zero-order users."""
import json
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats
from common import *

d, exp = delivered(), read("experiment_assignment.csv")
p = d[d.created_ist >= LAUNCH].copy()
p["var_cm"] = p.net_revenue - p.rider_cost - p.packaging      # excludes fixed store cost
night = p[p.band == "Night"]
u = exp.set_index("customer_id")[["experiment_group"]]
def add(name, s):
    u.loc[:, name] = s.reindex(u.index).fillna(0)
add("night_converted", (night.groupby("customer_id").size() > 0).astype(float))
add("night_orders", night.groupby("customer_id").size())
add("day_orders", p[p.band == "Day"].groupby("customer_id").size())
add("all_orders", p.groupby("customer_id").size())
add("night_var_cm", night.groupby("customer_id").var_cm.sum())
add("night_loaded_cm", night.groupby("customer_id").cm.sum())
add("total_var_cm", p.groupby("customer_id").var_cm.sum())
add("total_loaded_cm", p.groupby("customer_id").cm.sum())
add("total_cm_after_refunds", p.groupby("customer_id").cm_after_refunds.sum())
add("pre_orders", d[d.created_ist < LAUNCH].groupby("customer_id").size())
u["night_aov"] = night.groupby("customer_id").gmv.mean()       # NaN for non-orderers

n = u.experiment_group.value_counts()
srm = stats.chisquare([n["free_delivery"], n["control"]])
def compare(col):
    a = u.loc[u.experiment_group == "free_delivery", col].dropna()
    b = u.loc[u.experiment_group == "control", col].dropna()
    diff = a.mean() - b.mean()
    se = np.sqrt(a.var()/len(a) + b.var()/len(b))
    pv = stats.ttest_ind(a, b, equal_var=False).pvalue
    return dict(metric=col, free=a.mean(), control=b.mean(), diff=diff, ci_low=diff-1.96*se, ci_high=diff+1.96*se,
                lift_pct=diff/abs(b.mean())*100, p_value=pv, significant_5pct=pv < .05)
r = pd.DataFrame([compare(c) for c in u.columns if c != "experiment_group"])
r.to_csv(OUT / "m4_experiment.csv", index=False)

weekly = []
for wk in range(9, 17):
    c = night[night.week == wk].groupby("customer_id").size()
    u["w"] = c.reindex(u.index).fillna(0)
    x = compare("w"); a, b = x["free"], x["control"]
    ga, gb = [u.loc[u.experiment_group == g, "w"] for g in ("free_delivery", "control")]
    se_log = np.sqrt(ga.var()/(len(ga)*a*a) + gb.var()/(len(gb)*b*b))
    weekly.append(dict(launch_week=wk-8, free=a, control=b, lift_pct=(a/b-1)*100,
        ci_low=(np.exp(np.log(a/b)-1.96*se_log)-1)*100, ci_high=(np.exp(np.log(a/b)+1.96*se_log)-1)*100, p_value=x["p_value"]))
w = pd.DataFrame(weekly); w.to_csv(OUT / "m4_weekly_lift.csv", index=False)

g = night.merge(exp, on="customer_id").groupby("experiment_group")
per = g[["var_cm", "cm", "delivery_fee", "gmv"]].mean(); per["orders"] = g.size()
per.to_csv(OUT / "m4_night_per_order.csv")
json.dump(dict(free=int(n.free_delivery), control=int(n.control), chi2=srm.statistic, p=srm.pvalue), open(OUT / "m4_srm.json", "w"))
print("SRM", n.to_dict(), srm.statistic, srm.pvalue)
print(r.round(4).to_string(index=False)); print(w.round(4).to_string(index=False)); print(per)

top = r.set_index("metric").loc[["night_converted", "night_orders", "all_orders", "night_aov"]]
err = [(top["diff"]-top.ci_low)/top.control*100, (top.ci_high-top["diff"])/top.control*100]
plt.figure(figsize=(9, 4.5)); plt.errorbar(top.lift_pct, range(len(top)), xerr=err, fmt="o", capsize=4)
plt.yticks(range(len(top)), top.index); plt.axvline(0, color="black", lw=.8)
plt.title("Free delivery vs control: lift % (95% CI)"); plt.tight_layout(); plt.savefig(CHARTS / "experiment_lift.png", dpi=180); plt.close()
plt.figure(figsize=(9, 4.5)); plt.errorbar(w.launch_week, w.lift_pct, yerr=[w.lift_pct-w.ci_low, w.ci_high-w.lift_pct], marker="o", capsize=4)
plt.axhline(0, color="black", lw=.8); plt.xlabel("Week since launch"); plt.ylabel("Lift %")
plt.title("Night orders per assigned user: weekly lift (95% CI)"); plt.tight_layout(); plt.savefig(CHARTS / "weekly_novelty_trend.png", dpi=180); plt.close()

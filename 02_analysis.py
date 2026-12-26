"""M2 unit economics and M3 twelve business questions."""
import pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from common import *

d = delivered()
stores, exp = read("stores.csv"), read("experiment_assignment.csv")
rider = read("cost_rider_by_hour.csv").set_index("hour").rider_cost_per_order
d["hour"] = d.created_ist.dt.hour
d["band"] = d.hour.lt(4).map({True: "Night", False: "Day"})
d["post"] = d.created_ist >= LAUNCH
d["week"] = (d.created_ist - START).dt.days // 7 + 1
d["net_revenue"] = COST["gross_margin_on_goods"] * (d.gmv - d.discount) + d.delivery_fee
d["rider_cost"] = d.hour.map(rider)
d["packaging"] = COST["packaging_cost_per_order"]
d["night_date"] = d.created_ist.dt.normalize()
assert d.created_ist.lt(END).all()

# Store cost: full grid of night-enabled store x night, so empty store-nights are charged too.
rate = COST["night_store_cost_per_store_per_night_inr"]
night = d.post & d.band.eq("Night")
grid = pd.MultiIndex.from_product([stores[stores.night_enabled].store_id, NIGHTS], names=["store_id", "night_date"])
counts = d[night].groupby(["store_id", "night_date"]).size().reindex(grid, fill_value=0)
assert counts.sum() == night.sum(), "night order outside the night-store grid"
zero = counts[counts.eq(0)]
store_city = stores.set_index("store_id").city
per = (rate / counts[counts > 0]).rename("c").reset_index()
d["store_cost"] = d[["store_id", "night_date"]].merge(per, how="left").c.to_numpy()
d.loc[~night, "store_cost"] = 0
# Empty store-nights: spread over that city's night orders.
for city, k in zero.reset_index().store_id.map(store_city).value_counts().items():
    m = night & d.city.eq(city)
    d.loc[m, "store_cost"] += k * rate / m.sum()
assert abs(d.store_cost.sum() - rate * len(grid)) < 1
d["cm"] = d.net_revenue - d.rider_cost - d.packaging - d.store_cost
d["cm_after_refunds"] = d.cm - d.refund_amount

p = d[d.post]
def waterfall(keys):
    g = p.groupby(keys)
    w = g[["gmv", "discount", "delivery_fee", "net_revenue", "rider_cost", "packaging", "store_cost", "cm", "refund_amount", "cm_after_refunds"]].sum()
    w.insert(0, "orders", g.size())
    w["cm_per_order"] = w.cm / w.orders
    w["cm_after_refunds_per_order"] = w.cm_after_refunds / w.orders
    return w.round(2)
for name, keys in [("band", ["band"]), ("city_band", ["city", "band"]), ("hour", ["hour"])]:
    waterfall(keys).to_csv(OUT / f"m2_waterfall_{name}.csv")
    print(waterfall(keys).T.to_string() if name == "band" else waterfall(keys)[["orders", "cm", "cm_per_order"]])

b, cb = waterfall(["band"]), waterfall(["city_band"] if False else ["city", "band"])
ncity = cb.xs("Night", level="band").cm_per_order
net = p.assign(n=p.gmv - p.refund_amount).groupby("city").n.sum().sort_values(ascending=False)
aov = p.groupby("band").gmv.mean()
ontime = p.delivered_minutes.le(p.promised_minutes).groupby(p.band).mean() * 100
refund = p.groupby("band").refund_amount.sum() / p.groupby("band").gmv.sum() * 100
per_user = p[p.band == "Night"].groupby("customer_id").size()
dq = pd.read_csv(OUT / "m1_data_quality_summary.csv").set_index("issue").rows_affected
e = p[p.band == "Night"].merge(exp, on="customer_id", validate="m:1").experiment_group.value_counts() / exp.experiment_group.value_counts()
pair = lambda s, f: f"Night {f.format(s['Night'])}; Day {f.format(s['Day'])}"

Q = [
 ("Delivered orders, 16 weeks", f"{len(d):,}", "len(delivered)"),
 ("Net GMV by city since launch (INR)", "; ".join(f"{i+1}. {c} {v:,.2f}" for i, (c, v) in enumerate(net.items())), "post: groupby(city) sum(gmv - refund_amount), sort desc"),
 ("Night share of orders since launch", f"{(p.band=='Night').mean()*100:.2f}%", "mean(post.band == 'Night')"),
 ("AOV since launch (INR)", pair(aov, "{:.2f}"), "post.groupby(band).gmv.mean()"),
 ("On-time % since launch", pair(ontime, "{:.2f}%"), "mean(delivered_minutes <= promised_minutes) by band"),
 ("Contribution margin per order (INR)", pair(b.cm_per_order, "{:.2f}"), "sum(0.22*(gmv-discount)+fee - rider - 7 - store)/orders"),
 ("Most negative night CM/order city", f"{ncity.idxmin()} ({ncity.min():.2f} INR)", "waterfall(city, band) Night cm_per_order idxmin"),
 ("Night repeat rate", f"{(per_user>=2).mean()*100:.2f}% ({(per_user>=2).sum():,} of {len(per_user):,})", "post night orders per customer >= 2, mean"),
 ("Refund rate since launch", pair(refund, "{:.3f}%"), "sum(refund_amount)/sum(gmv) by band (refunds linked to parent order)"),
 ("Duplicate rows removed", f"{dq['Duplicate order rows']:,}", "rows - drop_duplicates(order_id, status), after IST and city fixes"),
 ("Raw rows stamped in UTC", f"{dq['Mixed UTC / IST timestamps']:,}", "raw.created_at.str.endswith('Z').sum()"),
 ("Night orders per assigned user", f"Free {e['free_delivery']:.4f}; Control {e['control']:.4f}; lift {(e['free_delivery']/e['control']-1)*100:.2f}%", "post night orders by group / assigned users by group"),
]
t = pd.DataFrame(Q, columns=["question", "answer", "logic"]); t.index += 1; t.index.name = "q"
t.to_csv(OUT / "m3_answers.csv")
(OUT / "m3_answers_table.md").write_text("| # | Question | Answer | Query logic (02_analysis.py) |\n|---|---|---|---|\n" +
    "".join(f"| {i} | {r.question} | {r.answer} | `{r.logic}` |\n" for i, r in t.iterrows()), encoding="utf-8")
print(t[["answer"]].to_string()); print("zero-order store-nights", len(zero), "of", len(grid))
json.dump({"zero": len(zero), "grid": len(grid), "verdict": "negative" if b.cm_per_order["Night"] < 0 else "positive"}, open(OUT / "m2_meta.json", "w"))

keep = ["order_id","customer_id","city","band","hour","week","gmv","refund_amount","promised_minutes","delivered_minutes","cm"]
d.merge(exp[["customer_id","experiment_group"]], on="customer_id")[keep+["experiment_group"]].to_csv(OUT / "app_data.csv.gz", index=False)
d.to_csv(OUT / "delivered_orders.csv", index=False)

# Charts
def save(name, title, ylabel):
    plt.title(title); plt.ylabel(ylabel); plt.axhline(0, color="black", lw=.8); plt.tight_layout()
    plt.savefig(CHARTS / name, dpi=180); plt.close()
fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), sharey=True)
for ax, band in zip(axes, ["Night", "Day"]):
    r = b.loc[band]
    steps = [("GMV", r.gmv), ("Discount", -r.discount), ("Goods cost", -(1-COST["gross_margin_on_goods"])*(r.gmv-r.discount)), ("Delivery fee", r.delivery_fee), ("Rider", -r.rider_cost), ("Packaging", -r.packaging), ("Store", -r.store_cost)]
    run = 0
    for label, v in steps:
        v = v / r.orders
        ax.bar(label, v, bottom=run, color="#2a7f62" if v > 0 else "#c0504d"); run += v
    ax.bar("CM", run, color="#333333"); ax.text(7, max(run, 0)+8, f"{run:.2f}", ha="center")
    ax.set_title(f"{band}: INR per order"); ax.tick_params(axis="x", rotation=45); ax.axhline(0, color="black", lw=.8)
plt.tight_layout(); plt.savefig(CHARTS / "margin_waterfall.png", dpi=180); plt.close()
cb.cm_per_order.unstack().plot.bar(figsize=(8, 4.5), rot=0); save("city_comparison.png", "CM per order since launch", "INR")
waterfall(["hour"]).cm_per_order.plot.bar(figsize=(10, 4.5), rot=0); save("hour_band_analysis.png", "CM per order by IST hour since launch", "INR")

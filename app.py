"""Zippto Night Owl dashboard. Run: streamlit run app.py"""
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl", layout="wide")

@st.cache_data
def load():
    return pd.read_csv(Path(__file__).parent / "outputs" / "app_data.csv.gz")

df = load()
st.title("Zippto Night Owl")
st.sidebar.header("Filters")
pick = lambda label, col, default=None: st.sidebar.multiselect(label, sorted(df[col].unique()), default or sorted(df[col].unique()))
city = pick("City", "city")
band = pick("Hour band", "band")
week = pick("Week (9 = launch)", "week", list(range(9, 17)))
group = pick("Experiment group", "experiment_group")
f = df[df.city.isin(city) & df.band.isin(band) & df.week.isin(week) & df.experiment_group.isin(group)]
if f.empty:
    st.warning("No orders match these filters.")
    st.stop()

night = f[f.band == "Night"].groupby("customer_id").size()
kpi = st.columns(6)
kpi[0].metric("Orders", f"{len(f):,}")
kpi[1].metric("Net GMV (INR)", f"{(f.gmv - f.refund_amount).sum()/1e6:,.2f} M")
kpi[2].metric("AOV (INR)", f"{f.gmv.mean():,.2f}")
kpi[3].metric("Margin / order (INR)", f"{f.cm.mean():,.2f}")
kpi[4].metric("Night repeat rate", f"{(night >= 2).mean()*100:.2f}%" if len(night) else "n/a")
kpi[5].metric("On-time %", f"{(f.delivered_minutes <= f.promised_minutes).mean()*100:.2f}%")
st.caption("Margin is before refunds and includes night store cost allocated per store-night. "
           "Weeks 1-8 are pre-launch; experiment groups had no treatment then.")

level = st.radio("Drill down by", ["city", "band", "week", "hour"], horizontal=True)
g = f.assign(net=f.gmv - f.refund_amount).groupby([level, "experiment_group"], as_index=False).agg(
    orders=("gmv", "size"), net_gmv=("net", "sum"), total_cm=("cm", "sum"), margin_per_order=("cm", "mean"))
for col, title in [("orders", "Orders"), ("net_gmv", "Net GMV (INR)"), ("margin_per_order", "Margin per order (INR)")]:
    st.plotly_chart(px.bar(g, x=level, y=col, color="experiment_group", barmode="group", title=title))
st.dataframe(g.round(2), hide_index=True)

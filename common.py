"""Shared paths, constants and loaders."""
from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA, OUT, CHARTS = ROOT / "data", ROOT / "outputs", ROOT / "charts"
OUT.mkdir(exist_ok=True); CHARTS.mkdir(exist_ok=True)
LAUNCH = pd.Timestamp("2026-09-28")          # IST
START = pd.Timestamp("2026-08-03")           # Monday of week 1
END = pd.Timestamp("2026-11-23")             # exclusive end of week 16
NIGHTS = pd.date_range(LAUNCH, END - pd.Timedelta("1D"))
COST = json.loads((DATA / "cost_sheet.json").read_text())

def raw_orders():
    path = DATA / "orders.csv"
    if not path.exists():
        path = DATA / "orders_1.csv"
    return pd.read_csv(path, low_memory=False)

def read(name):
    return pd.read_csv(DATA / name)

def delivered():
    return pd.read_csv(OUT / "delivered_orders.csv", parse_dates=["created_ist"], low_memory=False)

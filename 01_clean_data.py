"""M1: clean raw orders and write the before/after audit."""
import pandas as pd
from common import *

CITY = {"mumbai": "Mumbai", "bombay": "Mumbai", "bengaluru": "Bengaluru", "bangalore": "Bengaluru",
        "blr": "Bengaluru", "gurugram": "Gurugram", "gurgaon": "Gurugram",
        "hyderabad": "Hyderabad", "hyd": "Hyderabad"}

o = raw_orders()
audit = []
def log(issue, affected, fix, before, after):
    audit.append(dict(issue=issue, rows_affected=int(affected), fix_applied=fix,
                      count_before=int(before), count_after=int(after)))

# 1. Timestamps: a trailing Z marks UTC (legacy_pos). Convert to naive IST.
utc = o.created_at.str.endswith("Z")
ts = pd.to_datetime(o.created_at.str.rstrip("Z").str.replace("T", " "), format="%Y-%m-%d %H:%M:%S")
o["created_ist"] = ts.where(~utc, ts + pd.Timedelta(hours=5, minutes=30))
log("Mixed UTC / IST timestamps", utc.sum(), "UTC + 05:30", utc.sum(), 0)

# 2. City spellings. Count = distinct labels before and after.
messy = ~o.city.isin(set(CITY.values()))
labels = o.city.nunique()
o["city"] = o.city.str.strip().str.lower().map(CITY)
assert o.city.notna().all(), "unmapped city label"
log("Inconsistent city spellings (counts = distinct labels)", messy.sum(), "Mapped to 4 names", labels, o.city.nunique())

# 3. Duplicates. Must run AFTER 1 and 2, or re-ingested copies look different.
n = len(o)
o = o.drop_duplicates(["order_id", "status"], keep="first")
log("Duplicate order rows", n - len(o), "One row per order_id + status", n, len(o))

# 4. Test / internal orders
n = len(o); test = o.is_test
o = o[~test]
log("Test / internal orders", test.sum(), "Removed is_test rows", n, len(o))

# 5. Refund rows (negative GMV, id = <order_id>-R): net onto the parent order.
n = len(o)
ref = o[o.status == "REFUNDED"].copy()
ref["parent"] = ref.order_id.str.replace(r"-R$", "", regex=True)
o = o[o.status != "REFUNDED"].copy()
amount = (-ref.gmv).groupby(ref.parent).sum()
parents = set(o.loc[o.status == "DELIVERED", "order_id"])
assert amount.index.isin(parents).all(), "refund without a delivered parent"
o["refund_amount"] = o.order_id.map(amount).fillna(0)
log("Negative refund rows", len(ref), "Linked by order_id minus -R; kept as refund_amount", n, len(o))

# 6. Non-delivered
o.to_csv(OUT / "cleaned_orders.csv", index=False)
d = o[o.status == "DELIVERED"]
log("Non-delivered (cancelled) orders", len(o) - len(d), "Excluded from delivered_orders.csv", len(o), len(d))
d.to_csv(OUT / "delivered_orders.csv", index=False)

a = pd.DataFrame(audit)
a.to_csv(OUT / "m1_data_quality_summary.csv", index=False)
print(a.to_string(index=False))

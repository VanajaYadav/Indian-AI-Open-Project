"""Independent cross-check of key answers from the RAW file using only the standard library."""
import csv, json
from collections import defaultdict
from datetime import datetime, timedelta
from common import DATA, OUT

path = DATA / "orders.csv"
if not path.exists(): path = DATA / "orders_1.csv"
rows, utc = {}, 0
total = 0
for r in csv.DictReader(open(path, encoding="utf-8")):
    total += 1
    z = r["created_at"].endswith("Z"); utc += z
    t = datetime.fromisoformat(r["created_at"].rstrip("Z").replace("T", " "))
    r["t"] = t + timedelta(hours=5, minutes=30) if z else t
    rows.setdefault((r["order_id"], r["status"]), r)
dups = total - len(rows)
deliv = [r for r in rows.values() if r["status"] == "DELIVERED" and r["is_test"] != "True"]
launch = datetime(2026, 9, 28)
post = [r for r in deliv if r["t"] >= launch]
night = [r for r in post if r["t"].hour < 4]
group = {r["customer_id"]: r["experiment_group"] for r in csv.DictReader(open(DATA / "experiment_assignment.csv"))}
size, got = defaultdict(int), defaultdict(int)
for g in group.values(): size[g] += 1
for r in night: got[group[r["customer_id"]]] += 1
cost = json.loads((DATA / "cost_sheet.json").read_text())
ride = {int(r["hour"]): float(r["rider_cost_per_order"]) for r in csv.DictReader(open(DATA / "cost_rider_by_hour.csv"))}
stores = sum(r["night_enabled"] == "True" for r in csv.DictReader(open(DATA / "stores.csv")))
cm = sum(.22*(float(r["gmv"])-float(r["discount"])) + float(r["delivery_fee"]) - ride[r["t"].hour] - 7 for r in night)
cm -= stores * 56 * cost["night_store_cost_per_store_per_night_inr"]

A = __import__("pandas").read_csv(OUT / "m3_answers.csv").set_index("q").answer
checks = {
    1: f"{len(deliv):,}" == A[1],
    3: f"{len(night)/len(post)*100:.2f}%" == A[3],
    6: f"Night {cm/len(night):.2f}" in A[6],
    10: f"{dups:,}" == A[10],
    11: f"{utc:,}" == A[11],
    12: all(f"{got[g]/size[g]:.4f}" in A[12] for g in size),
}
for q, ok in checks.items(): print(f"Q{q}: {'PASS' if ok else 'FAIL'}")
assert all(checks.values())

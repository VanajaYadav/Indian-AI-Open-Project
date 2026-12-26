# Zippto Night Owl

## Run locally (Windows, VS Code)
1. Install Python 3.11+ (tick "Add to PATH"), Git and VS Code.
2. Unzip, then in VS Code use File > Open Folder and open `zippto_night_owl_submission`.
3. Put the raw files in a `data` folder: `orders.csv` (or `orders_1.csv`), `customers.csv`, `stores.csv`, `riders.csv`, `experiment_assignment.csv`, `cost_rider_by_hour.csv`, `cost_sheet.json`.
4. In Terminal > New Terminal:
```
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python 01_clean_data.py
python 02_analysis.py
python 03_experiment.py
python 04_verify.py
python 05_build_report.py
streamlit run app.py
```
If activation is blocked, run `Set-ExecutionPolicy -Scope Process RemoteSigned` first.

## Push to GitHub
Create an empty public repo on github.com (no README), then:
```
git init
git add .
git commit -m "Zippto Night Owl analysis"
git branch -M main
git remote add origin https://github.com/<your-user>/zippto-night-owl.git
git push -u origin main
```
`.gitignore` keeps raw data and the two large order files out. `outputs/app_data.csv.gz` is committed because the app needs it; it holds order-level rows with customer IDs, so check the competition's data-sharing rules before making the repo public.

## Deploy
Sign in at share.streamlit.io with GitHub, choose Create app, select the repo, branch `main`, main file `app.py`, then Deploy.

<!--pagebreak-->
# Walkthrough prep sheet
**(a) Key cleaning decision.** Convert UTC to IST and normalise city names **before** de-duplicating. Re-ingested copies differ in timestamp format and city spelling: an exact-row match finds only 1,133 of the 3,702 duplicates. Also, refund rows carry `<order_id>-R`, so the suffix must be removed to link them.

**(b) Margin formula**, per delivered order:

`CM = 0.22 x (GMV - discount) + delivery_fee - rider_cost(IST hour) - 7 - store_cost`

`store_cost` = INR 2,300 / orders in that store-night (night orders since launch only; 0 by day). Empty store-nights are charged to the city's night orders. Total = 16 stores x 56 nights x 2,300 = INR 2,060,800. Refunds are not in the headline, following the cost sheet; they are shown separately.

**(c) Why the experiment result could be wrong**
- Novelty: the lift fades to about zero by week 8, so the 8-week average overstates the lasting effect.
- Spillover: both groups share stores and riders, and customers may share accounts or households.
- Only 8 weeks: no view of seasonality or long-run habit.
- Several metrics were tested without a multiple-comparison correction.
- Margin per user depends on how store cost is allocated; the variable-margin view avoids this.
- Repeat rate is measured only on people who ordered, so it is not a clean causal comparison.

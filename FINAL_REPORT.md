# Zippto Night Owl: final report
## M1 Data quality
| issue | rows_affected | fix_applied | count_before | count_after |
|---|---|---|---|---|
| Mixed UTC / IST timestamps | 102224 | UTC + 05:30 | 102224 | 0 |
| Inconsistent city spellings (counts = distinct labels) | 102359 | Mapped to 4 names | 13 | 4 |
| Duplicate order rows | 3702 | One row per order_id + status | 340249 | 336547 |
| Test / internal orders | 900 | Removed is_test rows | 336547 | 335647 |
| Negative refund rows | 10005 | Linked by order_id minus -R; kept as refund_amount | 335647 | 325642 |
| Non-delivered (cancelled) orders | 8661 | Excluded from delivered_orders.csv | 325642 | 316981 |

Refunds are linked to the parent order and inherit its time, city and band.
## M2 Unit economics (since launch, INR)
**Night orders are margin-negative.** Empty night store-nights: 0 of 896 (the full store x night grid is checked, so any would be charged).
| band | orders | gmv | discount | net_revenue | rider_cost |
|---|---|---|---|---|---|
| Day | 144383 | 83,063,651.18 | 1,693,106.82 | 20,067,264.76 | 5,026,270 |
| Night | 29343 | 13,940,154.26 | 318,078.94 | 3,336,581.57 | 1,701,894 |

| band | rider_cost | packaging | store_cost | cm | cm_per_order | cm_after_refunds_per_order |
|---|---|---|---|---|---|---|
| Day | 5,026,270 | 1,010,681 | 0 | 14,030,313.76 | 97.17 | 86.76 |
| Night | 1,701,894 | 205,401 | 2,060,800 | -631,513.43 | -21.52 | -34.44 |

| city | band | orders | net_revenue | store_cost | cm | cm_per_order |
|---|---|---|---|---|---|---|
| Bengaluru | Day | 48679 | 6,756,590.36 | 0 | 4,721,095.36 | 96.98 |
| Bengaluru | Night | 10070 | 1,151,934.28 | 515,200 | -17,815.72 | -1.77 |
| Gurugram | Day | 25770 | 3,593,260.12 | 0 | 2,515,802.12 | 97.63 |
| Gurugram | Night | 5239 | 590,355.05 | 515,200 | -265,379.95 | -50.65 |
| Hyderabad | Day | 25581 | 3,554,118.01 | 0 | 2,484,849.01 | 97.14 |
| Hyderabad | Night | 5061 | 580,268.83 | 515,200 | -263,896.17 | -52.14 |
| Mumbai | Day | 44353 | 6,163,296.26 | 0 | 4,308,567.26 | 97.14 |
| Mumbai | Night | 8973 | 1,014,023.42 | 515,200 | -84,421.58 | -9.41 |

![margin_waterfall.png](charts/margin_waterfall.png)

![city_comparison.png](charts/city_comparison.png)

![hour_band_analysis.png](charts/hour_band_analysis.png)

## M3 Twelve questions
| # | Question | Answer | Query logic (02_analysis.py) |
|---|---|---|---|
| 1 | Delivered orders, 16 weeks | 316,981 | `len(delivered)` |
| 2 | Net GMV by city since launch (INR) | 1. Bengaluru 32,123,771.74; 2. Mumbai 29,164,027.49; 3. Gurugram 17,017,372.66; 4. Hyderabad 16,815,852.52 | `post: groupby(city) sum(gmv - refund_amount), sort desc` |
| 3 | Night share of orders since launch | 16.89% | `mean(post.band == 'Night')` |
| 4 | AOV since launch (INR) | Night 475.08; Day 575.30 | `post.groupby(band).gmv.mean()` |
| 5 | On-time % since launch | Night 80.31%; Day 66.58% | `mean(delivered_minutes <= promised_minutes) by band` |
| 6 | Contribution margin per order (INR) | Night -21.52; Day 97.17 | `sum(0.22*(gmv-discount)+fee - rider - 7 - store)/orders` |
| 7 | Most negative night CM/order city | Hyderabad (-52.14 INR) | `waterfall(city, band) Night cm_per_order idxmin` |
| 8 | Night repeat rate | 85.72% (7,687 of 8,968) | `post night orders per customer >= 2, mean` |
| 9 | Refund rate since launch | Night 2.719%; Day 1.810% | `sum(refund_amount)/sum(gmv) by band (refunds linked to parent order)` |
| 10 | Duplicate rows removed | 3,702 | `rows - drop_duplicates(order_id, status), after IST and city fixes` |
| 11 | Raw rows stamped in UTC | 102,224 | `raw.created_at.str.endswith('Z').sum()` |
| 12 | Night orders per assigned user | Free 0.7467; Control 0.6501; lift 14.85% | `post night orders by group / assigned users by group` |

## M4 Experiment
SRM: 21,098 free vs 20,902 control, chi-square 0.915, p = 0.339: no mismatch. Pre-launch orders per user are also balanced. Tests are Welch t-tests with normal 95% intervals per assigned user (AOV: per ordering user). Variable CM excludes fixed store cost.
| metric | free | control | ci_low | ci_high | lift_pct | p_value | significant_5pct |
|---|---|---|---|---|---|---|---|
| night_converted | 0.2153 | 0.2118 | -0.0043 | 0.0114 | 1.6675 | 0.3773 | False |
| night_orders | 0.7467 | 0.6501 | 0.067 | 0.1262 | 14.855 | <0.0001 | True |
| day_orders | 3.4539 | 3.4213 | -0.026 | 0.0912 | 0.9537 | 0.2752 | False |
| all_orders | 4.2006 | 4.0714 | 0.0635 | 0.1949 | 3.1735 | 0.0001 | True |
| night_var_cm | 27.8211 | 40.2984 | -14.1554 | -10.7993 | -30.9625 | <0.0001 | True |
| night_loaded_cm | -24.5768 | -5.4058 | -20.5 | -17.8422 | -354.6404 | <0.0001 | True |
| total_var_cm | 364.3706 | 371.8357 | -13.772 | -1.158 | -2.0076 | 0.0204 | True |
| total_loaded_cm | 311.9727 | 326.1314 | -20.3885 | -7.9289 | -4.3414 | <0.0001 | True |
| total_cm_after_refunds | 266.4939 | 281.9602 | -21.765 | -9.1677 | -5.4853 | <0.0001 | True |
| pre_orders | 3.4076 | 3.4141 | -0.0648 | 0.0517 | -0.1918 | 0.8257 | False |
| night_aov | 473.893 | 474.338 | -6.4473 | 5.5572 | -0.0938 | 0.8845 | False |

ci_low and ci_high are for the difference (free minus control).
![experiment_lift.png](charts/experiment_lift.png)

### Weekly novelty check
| launch_week | free | control | lift_pct | ci_low | ci_high | p_value |
|---|---|---|---|---|---|---|
| 1 | 0.1084 | 0.0794 | 36.5735 | 26.9653 | 46.9088 | <0.0001 |
| 2 | 0.1003 | 0.0789 | 27.1882 | 18.2151 | 36.8424 | <0.0001 |
| 3 | 0.0954 | 0.0851 | 12.0466 | 4.1398 | 20.5537 | 0.0023 |
| 4 | 0.0904 | 0.079 | 14.4234 | 6.2344 | 23.2437 | 0.0004 |
| 5 | 0.0883 | 0.0801 | 10.1906 | 2.2289 | 18.7724 | 0.0112 |
| 6 | 0.0917 | 0.0815 | 12.5093 | 4.508 | 21.1232 | 0.0017 |
| 7 | 0.088 | 0.0819 | 7.4668 | -0.3614 | 15.9101 | 0.0620 |
| 8 | 0.0842 | 0.0843 | -0.0289 | -7.2244 | 7.7247 | 0.9940 |

![weekly_novelty_trend.png](charts/weekly_novelty_trend.png)

The lift decays from large in week 1 to none in week 8, consistent with a novelty effect.
## M5 Dashboard
`app.py` (Streamlit) has city, hour band, week and group filters, six KPIs and drill-down charts.
## M6 CFO memo
### CFO memo: Zippto night delivery

**Decision: keep selectively and change the rules.** End night free delivery. Keep Bengaluru and Mumbai under weekly review. Put Gurugram and Hyderabad on a 4-week fix-or-pause test with fewer night stores.

**Bottom line.** Night orders are **margin-negative today**: INR -21.52 per order, INR -631,513 over the 8 weeks (INR -1,010,512 after refunds). Day orders make INR +97.17.

### Evidence
1. **The loss is store density.** Before store cost a night order earns INR 48.71; store cost takes INR 70.23. Night margin per order is Bengaluru -1.77, Mumbai -9.41, Gurugram -50.65, Hyderabad -52.14. The last two run about 23 orders per store-night against 40-45 elsewhere.
2. **Free delivery bought little that lasted.** Night orders per user rose 14.85%, but the weekly lift fell from 36.57% in week 1 to -0.03% in week 8. Share of users ordering at night did not move significantly (p = 0.38). It cost INR 12.48 of night variable margin per assigned user.
3. **Habit exists without the waiver.** 85.72% of night customers ordered at night 2+ times; the paying control group alone was 83.3%. Control week-8 ordering equals free-delivery ordering.

### Actions
- Charge INR 25 at night. Holding the current mix of orders, this moves night margin to Bengaluru +11.49, Mumbai +4.26, Gurugram -37.04, Hyderabad -39.03 (before refunds).
- Gurugram and Hyderabad: test 2 night stores instead of 4. Break-even is about 37 orders per store-night at a INR 25 fee. Pause the city if it cannot keep at least about 80% of orders.
- Gate: a city stays only if margin after refunds is at or above zero.

### Risks and mitigations
| Risk | Mitigation |
|---|---|
| Demand drops when the fee returns (frequency gain was still 7-15% in weeks 3-7) | Roll out by city, keep a 10% free-delivery holdout |
| Refunds (2.72% of GMV at night, 1.81% by day) erase thin margins: about INR 12.92 per night order | Track refund reasons by store; include refunds in the gate |
| Fewer stores slow deliveries (night on-time is 80.31%) | Set an on-time floor before consolidating |
| Cannibalization or longer-term habit not visible in 8 weeks | Re-read retention and day orders at week 16 after launch |

## M7 AI judgment
- **Where AI helped:** an AI assistant (Claude) inspected the files, wrote the scripts, ran them and drafted the memo and report. The recommendation should be reviewed by the person submitting it.
- **How numbers were checked:** tables are generated from script outputs. `04_verify.py` recomputes Q1, Q3, Q6, Q10, Q11 and Q12 from the raw file with separate standard-library code. The other answers have no independent second implementation. Memo and prep-sheet numbers were typed from script output.
- **Trap: duplicates.** Exact matching finds 1,133 rows; 3,702 appear only after fixing time zone and city.
- **Trap: refunds.** Their IDs end in `-R`, so a direct join on order_id links nothing.
- **Trap: UTC.** legacy_pos times are 5.5 hours behind IST, which would misclassify night and day.
- **Trap: empty store-nights.** A group-by on orders would skip them; a full grid was built. This data has none.
- **Trap: novelty.** The average 14.85% lift hides a week-8 lift of about zero.
- **Judgment calls:** cancelled orders carry no rider or packaging cost; refunds are outside headline margin; the INR 25 scenario assumes no change in order mix or volume.
- **Not tested here:** the Streamlit app was not run or deployed, because Streamlit and Plotly were not available.
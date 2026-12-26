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

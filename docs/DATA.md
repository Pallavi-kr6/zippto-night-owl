# Data

Source: `zippto_night_owl_v1.zip` from the brief. Raw files are not committed; see the README for the download command.

| File | Contents |
|---|---|
| orders.csv | 340,249 raw order rows, 3 Aug to 22 Nov 2026 |
| customers.csv | 42,000 customers |
| experiment_assignment.csv | test group per customer |
| stores.csv | 28 stores, 16 night-enabled |
| riders.csv | 240 riders |
| cost_rider_by_hour.csv, cost_sheet.json | costs |

## Listed in the brief but missing from the download
- **items**: no order lines, so there is no product, category or basket-mix analysis, and margin uses the single 22% rate.
- **promos**: no promo master. `orders.promo_code` and `orders.discount` are used as recorded.
- **12 business questions**: not included. The official section of the report is pending. `supplementary/` holds independently developed questions.

## Derived files (committed, used by the dashboard)
- `dashboard_data/fact.parquet`: one row per cleaned order with its margin parts.
- `dashboard_data/assigned.csv`: assigned users by city and test group.

## Checksums (SHA-256) of the files used
```
4f8ba6517b8b0ee5b9c973fd2251528237cc6de68f49ccd79a35f2b010ec9340  cost_rider_by_hour.csv
fc6edd8559a59e517c8d1db386a632f9e3e6b2519b9c3c671a541ebe90a920e7  cost_sheet.json
27f8a912c85715843d158ba13d9fd1bff4f69c5de262e88b216a5da3da02323a  customers.csv
93f293de82d980d78f0d2a9793a25604db3c3939819ba5575467c3433e50a721  experiment_assignment.csv
edc4f4fe34450a0651fdc2e34a60a2aca5d440c7de36e5461391f58b191b643a  orders.csv
08f1467ad0ae74ebe0b993a83b5646badde1343a4dbf73bbf1af531f36f2bfa9  riders.csv
1cb786716e2d85a68eefa7f1b2af90df827f821b33f6dbe6423703759534adfc  stores.csv
```
The download link worked on the first run of this project. It returned 404 when retested on 21 December and again on 23 December 2026. All analysis here used the copy downloaded on the first run; the checksums above identify it. If you cannot download the data, ask the organisers for the files and compare checksums.

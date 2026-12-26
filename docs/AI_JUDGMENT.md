# Use of AI (M7)

## Where AI helped
Claude, an AI model, profiled the raw files and wrote the SQL, the Python analysis, the dashboard, the tests, the report and the memo. Later Claude passes audited that work.

## How results were checked by the AI, and how you can rerun them
| Check | Command | What it covers |
|---|---|---|
| Independent recalculation | `python verify.py` | Cleaning counts, margins, experiment differences, confidence intervals and p-values, weekly lift, all rebuilt from the raw CSVs without the project SQL. Cost constants come from `cost_sheet.json`. |
| Dashboard metrics | `python tests_dashboard.py` | All six KPIs in eight filter states against the independent rebuild |
| CSV export, page errors | `python tests_browser.py` | Real-browser download compared with the data |
| Report, memo and SQL agree | `python tests_consistency.py` | Key figures in both PDFs, city figures, the bridge, the single recommendation across memo, report, README and dashboard |

Not covered by any automated check: the regression-adjusted estimates and the forecast. These were reviewed by reading the code only. City projections, break-even and the bridge are rebuilt from raw data in `verify.py`.

## Mistakes the AI made
| Mistake | How it was found | Correction |
|---|---|---|
| 17,335 orders said to change night/day status; refund rows were counted | Independent recalculation | 16,043 clean orders |
| Legacy POS "clean" rows given as 100,118, also including refunds | Independent recalculation | 97,186 |
| CUPED-adjusted group means labelled as raw means | Re-reading the table against raw data | Raw and adjusted shown separately |
| Free-delivery lift described as fading to zero, from one week | Pooled weeks 13-16 | +7.5%, still significant |
| A margin re-calculation called independent although it reused the SQL output | Audit | `verify.py` starts from raw files |
| Dashboard showed GMV after refunds, report before refunds | Audit | Both before refunds |
| First independent check copied the 22%, ₹7 and ₹2,300 constants from the pipeline | Audit | Read from `cost_sheet.json` |
| Dashboard tests first checked only that the app ran, not that KPI values were right | Audit | KPIs reconciled with the raw rebuild |
| PDFs packaged before the last layout fix | Post-packaging text check | Rebuilt and rechecked |
| Forecast presented as a four-week forecast after its window had passed | Audit | Labelled as issued at the data cut-off; not scorable here |
| Memo and report showed two different "orders per store-night" measures (projected at ₹25 against actual) without labelling them | Your review | Both labelled and defined in the report, memo chart and dashboard; `verify.py` checks both |
| Dashboard demand chart compared actual volume (which includes free-delivery orders) with the ₹25 break-even, which flatters every city | Reconciliation of the two measures | Chart now shows projected volume against break-even, with actual alongside; test checks the values |
| The ₹0.16 lakh result was described as "roughly break-even" with no range | Review of the combined figure | 95% range −₹0.27 to +₹0.60 lakh stated everywhere it appears |
| Dashboard screenshot in the report was too small to read; KPI strip was cramped on a phone-width screen | Visual review | Larger crop; KPI strip wraps to 3 × 2 on narrow screens |

## Verification only you can do (not done yet)
Nothing below has been checked by a person. Record your result next to each item, and only then update the AI section of the report.

| # | Check | Your result |
|---|---|---|
| 1 | Open `orders.csv`, find one `-R` row and its original order. Confirm the refund is stamped 6 hours later and is netted into the original. | |
| 2 | Find one `legacy_pos` and `app` pair with the same order_id. Confirm the 5 h 30 min gap. | |
| 3 | Work one night store-night's margin by hand in a spreadsheet and compare with the dashboard's order list. | |
| 4 | Confirm that netting refunds before applying the 22% margin is how you read the cost sheet. The alternative is in the sensitivity table. | |
| 5 | Decide whether you agree with the city recommendation, and write one sentence on why. | |

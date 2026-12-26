# Change log

## 25 December 2026: reviewer feedback
- Verification count corrected from 84 to 113 in the README, the report (AI section) and `docs/AI_JUDGMENT.md`, which also no longer lists city projections and break-even as unchecked.
- Memo wording: the ₹48 lakh is described as an annualised improvement against the current policy, not a demonstrated profit.
- README explains why the raw data is not in the repository.
No calculation, figure, chart or layout changed.

## 25 December 2026: final submission audit
No calculation, figure, chart or layout changed. Two packaging fixes only:
- Removed a stray test log (`v.log`) that had been left in the repository.
- Added Streamlit Community Cloud deployment steps to the README.
Audit result: all figures reconcile across SQL, report, memo and dashboard; no placeholder is presented as finished; all deployment files are present and tracked by git.

## 24 December 2026: final review
**Found and corrected**
- Memo and report used two different "orders per store-night" measures with no labels (memo: projected if everyone paid ₹25, e.g. Bengaluru 42.6; report: actual including free-delivery orders, e.g. 45.0). Both are correct and now defined and labelled in the report city table, the memo chart and the dashboard. The report city table shows actual, projected and break-even side by side.
- The dashboard demand chart compared actual volume with the ₹25 break-even. It now compares projected volume, with actual alongside.
- The ₹0.16 lakh result for Bengaluru and Mumbai is confirmed from raw data (+₹16,110) but its 95% range is −₹0.27 to +₹0.60 lakh. Memo, report and README now say it is break-even, not a profit, and show the range.
- Added a bridge: today −₹7.15 lakh, ending free delivery +₹2.69 lakh, pausing Gurugram and Hyderabad +₹4.62 lakh, giving +₹0.16 lakh. The city rule (keep if projected volume reaches break-even, probation within 10%, otherwise pause) is stated as a judgement.
- Memo date updated to 24 December 2026.
- Annual gain uses 365/56 (about ₹48 lakh); unchanged in rounding.

**Presentation**
- Memo: break-even labels no longer overlap the bars; table headers say actual or projected.
- Report: true minus signs in tables, wider cell padding, forecast heading says "not actuals", new "Limits of this analysis" section, sections reordered so pages 5 and 6 balance, larger and cropped dashboard screenshot.
- Dashboard: recommendation line and a collapsible basis table (from `results.json`), KPI strip wraps to 3 × 2 on narrow screens, city order matches the memo.

**Tests added**
- `memo_audit.py`: every memo figure recomputed from raw data (36 figures, none unexplained), writes `docs/MEMO_FIGURE_AUDIT.md`.
- `verify.py`: now 113 comparisons, including city volumes, break-even, projected results and the bridge.
- `tests_consistency.py`: now 53 checks, including one recommendation across memo, report and README.
- `tests_dashboard.py`: checks demand-chart values and recommendation text against the report.
- `make_screenshots.py`: regenerates all screenshots.

**Not changed:** all previously validated figures (margin, experiment, cleaning counts); the official-question section (still pending); your five personal AI checks (still blank).

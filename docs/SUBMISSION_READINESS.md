# Submission readiness

Status as of 24 December 2026. Tests were run in a fresh Python 3.12 virtual environment with the pinned requirements.

**Not ready to submit.** Two required items depend on you: the official 12 answers (M3) and a live dashboard URL (M5).

## Requirements M1–M7
| # | Requirement | Evidence | Test result | Status |
|---|---|---|---|---|
| M1 | Data quality: issues, rows, fixes, before/after counts | Report §1; `sql/01_clean.sql` | `verify.py`: duplicates, resent orders (0 field conflicts), test orders, refunds, cancellations, UTC rows and night-window flips all rebuilt from raw: pass | Done. Items and promos tables were not in the download (`docs/DATA.md`) |
| M2 | Contribution margin by hour band and city; are nights positive? | Report §2; `sql/02_unit_economics.sql`, `sql/03_summaries.sql` | `verify.py`: 896 store-nights, night total, each band and each city × band margin rebuilt from raw using constants read from `cost_sheet.json`: pass. City volumes, break-even, projected results and the ₹0.16 lakh bridge also rebuilt from raw: pass | Done. Night margin −₹24.4 per order |
| M3 | Answers to the 12 questions with queries | `official/` pipeline, tested on a dry run kept outside the repository | Dry run passed. No official answer exists | **Pending: official question sheet not supplied** |
| M4 | Experiment: randomisation, conversion, frequency, AOV, margin, CIs, novelty | Report §4 | `verify.py`: sample-ratio p, raw and CUPED differences, CIs and p-values for six metrics, weekly lift for 8 weeks, pooled weeks 13–16: pass. Regression-adjusted estimates not independently rechecked | Done, with limits stated in the report |
| M5 | Dashboard: required metrics and filters, drill-down | `app.py`, `docs/screenshots/`, report §8 | `tests_dashboard.py`: 7 filter states, all six KPIs equal the raw rebuild, the demand chart and recommendation text equal the report, plus an empty-state case: pass. `tests_browser.py`: CSV export matches the data, no page errors: pass. Desktop and narrow-screen captures reviewed by eye | **Built and tested locally. Not deployed, so no public URL has been tested** |
| M6 | One-page CFO memo | `report/CFO_memo.pdf` | One page. `memo_audit.py`: 36 memo figures recomputed from raw data, none unexplained: pass. `tests_consistency.py`: 53 checks that memo, report, README and SQL runner carry the same figures and the same recommendation: pass | Done |
| M7 | AI judgment | `docs/AI_JUDGMENT.md`, report §7 | Not a test. Fourteen AI mistakes recorded | **Drafted. Your five checks are blank and your sign-off is not recorded** |

## Completed
- Cleaning, margin, experiment, forecast and supplementary analysis; figures unchanged by this round of work
- Report (6 pages) and one-page memo; both rebuilt from `results.json`. The two orders-per-store-night measures (actual, projected at ₹25) are now defined and labelled everywhere
- Dashboard with city, hour band, week and test-group filters, and city → store → order drill-down with CSV export
- Forecast labelled as issued at the 22 Nov data cut-off, with back-tests listed separately; its window has passed and the data has no later orders
- Pinned requirements, SQL runner, data notes, README, screenshots

## Needs your action
1. Provide the official question sheet. Then: paste into `official/questions.sql`, run `python official/run.py` and `python report.py`.
2. Deploy to Streamlit Community Cloud, open the public URL in a private window, check that the headline reads ₹24.4 and ₹7.15 lakh, then add the URL to the README and the submission form.
3. Publish the repository on GitHub (public, created after the brief unlocks).
4. Complete the five checks in `docs/AI_JUDGMENT.md`.
5. Ask the organisers about the dataset link (404) and the missing items and promos tables.

## Known limitations
- The dataset link returns 404; analysis used the copy from the first run (checksums in `docs/DATA.md`).
- Regression adjustment and the forecast are checked by reading the code only. City projections, break-even and the bridge are rebuilt from raw data in `verify.py`.
- No day-time store cost exists in the cost sheet, so day and night margins are not fully like for like.
- The city recommendation is a projection, not a tested change.

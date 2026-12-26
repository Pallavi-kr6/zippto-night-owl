
# Zippto Night Owl: are late-night orders making or losing money?

Losing. Night orders (00:00-04:00 IST) cost ₹24.4 each in the 8 weeks after launch, ₹7.15 lakh in total. The recommendation is to end free night delivery, keep Bengaluru, give Mumbai four weeks to break even, and pause Gurugram and Hyderabad. On the 8-week pattern that leaves about +₹0.16 lakh (95% range −₹0.27 to +₹0.60 lakh), which is break-even, not a profit. The city part is a projection, not a tested change.

![Margin view](docs/screenshots/01_margin.png)

## What is here
| Path | Contents |
|---|---|
| `report/CFO_memo.pdf` | One-page decision memo |
| `report/Zippto_Night_Owl_Report.pdf` | Data quality, unit economics, experiment, forecast, AI use |
| `sql/` | Cleaning, margin and summary queries (DuckDB) |
| `analysis.py` | Experiment, robustness, city projection, forecast; writes `results.json` |
| `app.py` | Streamlit dashboard ([more screenshots](docs/screenshots/)) |
| `rawcheck.py`, `verify.py` | Independent rebuild from raw CSVs, and 113 comparisons against `results.json` |
| `tests_dashboard.py`, `tests_browser.py`, `tests_consistency.py`, `memo_audit.py` | Dashboard KPIs and charts, CSV export, PDF and SQL consistency, memo figure audit (`docs/MEMO_FIGURE_AUDIT.md`) |
| `official/` | Pipeline for the official questions (waiting for the question sheet) |
| `supplementary/` | 12 independently developed questions (**not the official ones**) |
| `docs/` | Data notes and AI use |

The 12 official business questions were not in the dataset download and have not yet been supplied, so that section is pending. When they arrive, paste them into `official/questions.sql` (format inside) and run `python official/run.py` then `python report.py`; this writes `answers.csv`, `official/answers.md` and `report/Official_Answers.pdf`. See `docs/SUBMISSION_READINESS.md` for status.

## Method
1. **Clean:** remove exact duplicates and resent order_ids, convert `legacy_pos` UTC to IST, map 13 city spellings to 4, drop test orders, net refund rows into their original order.
2. **Margin:** 22% × (GMV − refunds − discount) + delivery fee − rider cost by hour − ₹7 packaging − night store cost (₹2,300 per store-night, split over that night's delivered orders).
3. **Experiment:** intention-to-treat by customer; Welch test, CUPED with pre-launch behaviour, and regression adjustment.
4. **Forecast:** last-28-day mean with weekday index, compared with two simple baselines.

## Run it
Python 3.11 or later (tested on 3.12). If a command prints a module error, install `requirements-analysis.txt` first. The dashboard needs only the committed files:
```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```
To reproduce the analysis from raw data:
```bash
pip install -r requirements-analysis.txt
mkdir -p data/raw
curl -fL -o d.zip https://github.com/neeraj0786/aiopen-r2-datasets/releases/download/v1/zippto_night_owl_v1.zip
unzip -o d.zip -d data/raw
# If the link returns 404 (it did on 21, 23 and 25 Dec 2026), copy your copy of the seven files into data/raw/ instead.
# The raw files are not in this repository: orders.csv alone is 37 MB, and the brief does not say they may be redistributed.
python analysis.py             # results.json, dashboard_data/
python verify.py               # independent check, exits non-zero on mismatch
python report.py               # both PDFs
python supplementary/run.py    # supplementary/answers.md
python tests_dashboard.py
python tests_consistency.py    # needs pypdf (requirements-dev.txt)
python memo_audit.py           # recomputes every memo figure from raw data
```
Browser test of the CSV export (optional): `pip install -r requirements-dev.txt && playwright install chromium && python tests_browser.py`.

## Deploy the dashboard (Streamlit Community Cloud)
The app reads only committed files (`dashboard_data/`, `results.json`), so no raw data or secrets are needed.
1. Push this repository to GitHub as a public repository.
2. At share.streamlit.io, sign in with GitHub and choose **Create app**.
3. Select the repository, branch `main` and main file `app.py`.
4. Under advanced settings choose Python 3.12, then deploy.
5. Open the public URL in a private window. The headline should read ₹24.4 each and ₹7.15 lakh with all filters at their defaults.

## SQL only
```bash
python run_sql.py                        # prints every summary
python run_sql.py --save zippto.duckdb   # also keeps the tables for ad-hoc queries
```
Files run in order: `01_clean.sql`, `02_unit_economics.sql`, `03_summaries.sql`. With the DuckDB CLI, run the same files from the repository root.

## Assumptions and limits
- `app` times are IST; `legacy_pos` times are UTC.
- Cancelled orders carry no revenue or cost. Day store costs are not in the cost sheet, so day and night margins are not fully like for like.
- The fee was randomised; night availability was not.
- Items and promos tables were not supplied (`docs/DATA.md`).
 
"# zippto-night-owl" 
 

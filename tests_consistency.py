"""python tests_consistency.py : the PDFs and the SQL layer must carry the same figures as results.json."""
import json, sys
from pathlib import Path
import duckdb
from pypdf import PdfReader
ROOT = Path(__file__).resolve().parent; R = json.loads((ROOT / 'results.json').read_text()); fails = []
def check(name, ok):
    print('PASS' if ok else 'FAIL', name); (not ok) and fails.append(name)
text = lambda f: ' '.join(p.extract_text() for p in PdfReader(ROOT / f).pages)
memo, rep = text('report/CFO_memo.pdf'), text('report/Zippto_Night_Owl_Report.pdf')
check('memo is one page', len(PdfReader(ROOT / 'report/CFO_memo.pdf').pages) == 1)
lakh = lambda v: f"{abs(v)/1e5:.2f}"
C = {c['city']: c for c in R['city']}
facts = {'night margin per order': f"₹{abs(R['night']['cm']):.1f}", 'night total, lakh': lakh(R['night']['total_cm']),
         'variable margin per order': f"₹{R['night']['variable_cm']/R['night']['orders']:.1f}",
         'night-order lift': f"{R['effects']['night_orders']['rel']:.0%}", 'night margin per user': f"₹{-R['effects']['night_cm']['diff']:.1f}",
         'late-weeks lift': f"{R['late_lift']['lift']:.1%}", **{f'{c} projected P&L': lakh(C[c]['fee_total']) for c in C}}
for k, v in facts.items(): check(f'memo carries {k} = {v}', v in memo.replace('−', '-') or v in memo)
for k, v in {'refund rows netted': f"{R['dq']['refunds']:,}", 'UTC flips': f"{R['dq']['night_flag_flips']:,}", 'clean orders': f"{R['counts']['orders_clean']:,}",
             'night orders': f"{R['night']['orders']:,}", 'sample ratio p': f"{R['balance']['srm_p']:.3f}"}.items():
    check(f'report carries {k} = {v}', v in rep)
BR, K = R['bridge'], R['keep']
for c in R['city']:
    for label, v in [('actual', c['actual_orders_per_store_night']), ('projected', c['fee_orders_per_store_night']), ('break-even', c['breakeven'])]:
        check(f"report city table: {c['city']} {label} orders per store-night = {v:.1f}", f"{v:.1f}" in rep)
for label, v in [('today', BR['today']), ('all pay', BR['all_pay']), ('keep', BR['keep']), ('keep low', K['lo']), ('keep high', K['hi'])]:
    check(f'report bridge: {label} = {abs(v)/1e5:.2f} lakh', f"{abs(v)/1e5:.2f}" in rep)
# one recommendation across memo, report, README and dashboard
norm = lambda x: ' '.join(x.replace('\u2212', '-').split())
anchors = ['Bengaluru', 'Mumbai four weeks', 'pause Gurugram and Hyderabad', 'end free night delivery']
readme = norm((ROOT / 'README.md').read_text()).lower()
for name, body in [('memo', norm(memo).lower()), ('report', norm(rep).lower()), ('README', readme)]:
    for a in anchors: check(f'{name} states: {a}', a.lower() in body)
check('README states the 0.16 lakh result and its range', '+₹0.16 lakh' in readme and '−₹0.27 to +₹0.60' in readme.replace('-', '−'))
docs = ' '.join((ROOT / f).read_text() for f in ['README.md', 'docs/AI_JUDGMENT.md', 'docs/SUBMISSION_READINESS.md'])
check('no stale "84 comparisons" in README, docs or report', '84 comparisons' not in docs and '84 comparisons' not in rep)
check('no stale ₹21 December date in memo', '21 December' not in memo)
check('report has no unreplaced NaN/None', 'nan' not in rep.lower().split() and 'None' not in rep)
# the SQL runner prints the same band table that the report uses
con = duckdb.connect(); import os; os.chdir(ROOT)
for f in ['sql/01_clean.sql', 'sql/02_unit_economics.sql']: con.execute((ROOT / f).read_text())
sql = (ROOT / 'sql/03_summaries.sql').read_text().split('-- name: by_band\n')[1].split(';')[0]
for r in con.execute(sql).df().to_dict('records'):
    exp = next(x for x in R['by_band'] if x['hour_band'] == r['hour_band'])
    check(f"SQL runner margin/order {r['hour_band']}", abs(r['cm'] - exp['cm']) < 1e-6)
sys.exit(1 if fails else 0)

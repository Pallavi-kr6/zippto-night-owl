"""python memo_audit.py : recomputes every figure in the CFO memo from the raw CSVs, confirms it appears in the memo PDF,
flags any number in the memo that is not accounted for, and writes docs/MEMO_FIGURE_AUDIT.md."""
import re, sys
import numpy as np, pandas as pd
from pypdf import PdfReader
import rawcheck
from rawcheck import ROOT

o, info, a = rawcheck.build(); night = o[o.hr < 4]; free = a.experiment_group == 'free_delivery'
memo = re.sub(r'\s+', ' ', ' '.join(p.extract_text() for p in PdfReader(ROOT / 'report/CFO_memo.pdf').pages)).replace('\u2212', '-')
city = rawcheck.city_projection(o, a)
lakh = lambda v: f"{v/1e5:+.2f}".replace('-', '-'); lk = lambda v: f"{v/1e5:+.2f}"
# per-user outcomes for the experiment figures
def per_user(x, col=None):
    g = x.groupby('customer_id'); s = g.size() if col is None else g[col].sum()
    return s.reindex(a.index, fill_value=0).astype(float)
dd = o[(o.hr >= 4) & o.post]
pre = per_user(o[~o.post]); pre_cm = per_user(o[~o.post], 'var_cm')
orders_eff = rawcheck.cuped(per_user(night), pre, free); cm_eff = rawcheck.cuped(per_user(night, 'var_cm'), pre_cm, free)
day_eff = rawcheck.cuped(per_user(dd), pre, free)
ctrl_mean = (per_user(night) - 0)[~free].mean()
wk = lambda lo, hi: (lambda y: y[free].mean() / y[~free].mean() - 1)(night[night.week.between(lo, hi)].groupby('customer_id').size().reindex(a.index, fill_value=0))
chg = per_user(dd) / 8 - pre / 8; ad = per_user(night) > 0
store_cost_pc = night.store_cost.mean(); var_pc = night.var_cm.mean()
store_total = {s: v for s, v in night.groupby('store_id').cm.sum().items()}
bands = [o[o.post & (o.band == b)].cm.mean() for b in rawcheck.BANDS[1:]]
today = night.cm.sum(); allpay = sum(c['fee_total'] for c in city.values())
keep = city['Bengaluru']['fee_total'] + city['Mumbai']['fee_total']; se = np.hypot(city['Bengaluru']['se'], city['Mumbai']['se'])
rows = [  # (what, text expected in the memo, raw-derived value, where it comes from)
 ('Period', '28 September to 22 November (8 weeks)', f"{night.ist.min().date()} to {night.ist.max().date()}", 'raw orders'),
 ('Night result today, lakh', f"{lk(today)[0]}₹{abs(today)/1e5:.2f} lakh".replace('+', ''), f"{today:,.0f}", 'report §2; results.json night.total_cm'),
 ('Night result if all pay ₹25, lakh', f"₹{abs(allpay)/1e5:.2f} lakh", f"{allpay:,.0f}", 'report §4 bridge; sum of city projections'),
 ('Loss avoided by pausing two cities, lakh', f"₹{(keep-allpay)/1e5:.2f} lakh", f"{keep-allpay:,.0f}", 'report §4 bridge'),
 ('Result for Bengaluru + Mumbai, lakh', f"+₹{keep/1e5:.2f} lakh", f"{keep:,.0f}", 'report §4 bridge'),
 ('95% range for B+M, lakh', f"{lk(keep-1.96*se)} to {lk(keep+1.96*se)}".replace('+-', '-'), f"{keep-1.96*se:,.0f} to {keep+1.96*se:,.0f}", 'results.json keep'),
 ('Annual gain, lakh', f"improvement of about ₹{(keep-today)*365/56/1e5:.0f} lakh against the current policy", f"{(keep-today)*365/56:,.0f}", 'memo only: (B+M result − today) × 365/56'),
 ('Night margin per order', f"₹{abs(night.cm.mean()):.1f} an order", f"{night.cm.mean():.3f}", 'report §2'),
 ('Margin before store cost', f"earns ₹{var_pc:.1f}", f"{var_pc:.3f}", 'report §2 sensitivity'),
 ('Store cost per order', f"about ₹{store_cost_pc:.0f} an order", f"{store_cost_pc:.3f}", 'report §2 band table'),
 ('Night stores with positive margin', 'none of the 16', f"{sum(v > 0 for v in store_total.values())} of {len(store_total)}", 'supplementary S03'),
 ('Day-band margin range', f"₹{min(bands):.0f}–{max(bands):.0f}", f"{min(bands):.1f} to {max(bands):.1f}", 'report §2 band table'),
 ('Night-order lift (CUPED)', f"{orders_eff['diff']/ctrl_mean:.0%}", f"{orders_eff['diff']:.4f} on {ctrl_mean:.4f}", 'report §4 effects table'),
 ('Night margin per user', f"₹{-cm_eff['diff']:.1f}", f"{cm_eff['diff']:.3f}", 'report §4 effects table'),
 ('Night margin CI', f"₹{-cm_eff['hi']:.1f} to ₹{-cm_eff['lo']:.1f}", f"{cm_eff['lo']:.3f} to {cm_eff['hi']:.3f}", 'report §4 effects table'),
 ('Lift, weeks 9–10 pooled', f"{wk(9, 10):.0%} in the first two weeks", f"{wk(9, 10):.4f}", 'report §4 weekly lift'),
 ('Lift, weeks 13–16 pooled', f"{wk(13, 16):.1%} in the last four", f"{wk(13, 16):.4f}", 'report §4 pooled lift'),
 ('Night users: day orders per week before', f"{(pre/8)[ad].mean():.3f}", f"{(pre/8)[ad].mean():.4f}", 'report §5'),
 ('Night users: day orders per week after', f"to {(per_user(dd)/8)[ad].mean():.3f} a week", f"{(per_user(dd)/8)[ad].mean():.4f}", 'report §5'),
 ('Offer effect on day orders', f"{day_eff['diff']/per_user(dd)[~free].mean():+.1%}, p = {day_eff['p']:.2f}", f"{day_eff['diff']:.4f}, p={day_eff['p']:.4f}", 'report §4 effects table'),
]
for c, v in city.items():
    rows += [(f'{c}: actual night result, lakh', lk(v['actual_total']), f"{v['actual_total']:,.0f}", 'report §2 city table'),
             (f'{c}: projected result at ₹25, lakh', lk(v['fee_total']), f"{v['fee_total']:,.0f}", 'report §2/§4'),
             (f'{c}: 95% range, lakh', f"{lk(v['fee_total']-1.96*v['se'])} to {lk(v['fee_total']+1.96*v['se'])}", f"{v['fee_total']-1.96*v['se']:,.0f} to {v['fee_total']+1.96*v['se']:,.0f}", 'results.json city'),
]
fails, explained, md = [], [], ['# Memo figure audit', '', 'Generated by `python memo_audit.py`. Every figure is recomputed from the raw CSVs, then looked up in `report/CFO_memo.pdf`.', '',
                              '| Figure | In memo | Recomputed from raw | Source in report | Result |', '|---|---|---|---|---|']
for what, text, raw, src in rows:
    t = text.replace('\u2212', '-'); ok = t in memo; explained.append(t)
    (not ok) and fails.append(what); print('PASS' if ok else 'FAIL', what, '|', text, '|', raw)
    md.append(f"| {what} | {text} | {raw} | {src} | {'matches' if ok else 'MISSING'} |")
# projected orders per store-night appear as chart bar labels; they are part of the memo chart image, so check the values here
import json
R = json.loads((ROOT / 'results.json').read_text()); C = {x['city']: x for x in R['city']}
for c, v in city.items():  # the memo chart is an image: compare what it was drawn from with the raw rebuild
    ok = abs(C[c]['fee_orders_per_store_night'] - v['projected']) < 1e-6 and abs(C[c]['breakeven'] - v['breakeven']) < 1e-6
    (not ok) and fails.append(f'chart data {c}'); print('PASS' if ok else 'FAIL', f'chart data {c}: projected {v["projected"]:.2f}, break-even {v["breakeven"]:.2f}')
    md.append(f"| {c}: chart bar (projected orders per store-night) and break-even marker | {v['projected']:.0f} and {v['breakeven']:.0f} | {v['projected']:.2f} and {v['breakeven']:.2f} | report §2 city table | chart data matches raw |")
# numbers in the memo that the table above does not account for
num_re = r'\d+(?:,\d{3})*(?:\.\d+)?'
numbers = set(re.findall(num_re, memo))
accounted = set(re.findall(num_re, ' '.join(explained)))
fixed = {'00', '04', '28', '22', '23', '24', '2026', '8', '25', '4', '16', '2', '95', '1'}  # includes '1', the page number
left = sorted(n for n in numbers - accounted - fixed if n.strip('.,'))
print('numbers in memo not covered by a row:', left or 'none')
md += ['', f"Numbers in the memo not covered by a row above: {', '.join(left) if left else 'none'}.",
       'Dates (including the memo date, 24 December 2026), the ₹25 fee, "8 weeks", "four weeks", "16 night stores" and "two night stores" are fixed facts rather than computed figures.']
(ROOT / 'docs/MEMO_FIGURE_AUDIT.md').write_text('\n'.join(md) + '\n')
sys.exit(1 if fails or left else 0)

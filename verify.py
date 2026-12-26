"""python verify.py : independent recalculation from the raw CSVs, compared with results.json and the dashboard data."""
import json, sys
import numpy as np, pandas as pd
from scipy import stats
import rawcheck
from rawcheck import ROOT
R = json.load(open(ROOT / 'results.json')); fails = []
def check(name, got, exp, tol=1e-6):
    ok = abs(got - exp) <= tol
    print(f"{'PASS' if ok else 'FAIL'}  {name}: independent={got:,.4f} report={exp:,.4f}")
    if not ok: fails.append(name)

o, info, a = rawcheck.build()
check('cost sheet: 22% margin, ₹7 packaging, ₹2,300 store (as used in SQL)', sum(info['consts']), .22 + 7 + 2300)
check('exact duplicates', info['raw'] - info['distinct'], R['dq']['exact'])
check('resent orders with conflicting fields', info['conflicts'], 0)
check('resent rows removed', info['distinct'] - info['dedup'], R['dq']['resent'])
check('rows after test removal', info['no_test'], R['counts']['s4_notest'])
check('clean orders', info['clean'], R['counts']['orders_clean'])
check('refund value', info['refund_value'], R['dq']['refund_value'], 0.01)
check('night/day flips from UTC fix', info['flips'], R['dq']['night_flag_flips'])
check('legacy_pos clean orders', info['legacy'], R['dq']['utc_unique'])
check('cancelled orders', info['cancelled'], R['dq']['cancelled'])
check('store-nights', info['store_nights'], 16 * 56)

night = o[o.hr < 4]; total = night.cm.sum()
check('night orders', len(night), R['night']['orders'])
check('night margin total', total, R['night']['total_cm'], 0.01)
check('night margin per order', total / len(night), R['night']['cm'])
for r in R['by_band'][1:]:
    check(f"margin/order {r['hour_band']}", o[o.post & (o.band == r['hour_band'])].cm.mean(), r['cm'])
for r in R['by_band_city']:
    check(f"margin/order {r['city']} {r['hour_band'][2:]}", o[o.post & (o.city == r['city']) & (o.band == r['hour_band'])].cm.mean(), r['cm'])

# dashboard data file must agree with the raw rebuild
f = pd.read_parquet(ROOT / 'dashboard_data/fact.parquet'); fd = f[f.status == 'DELIVERED']
check('dashboard data: delivered orders', len(fd), len(o)); check('dashboard data: gross GMV', fd.gmv.sum(), o.gmv.sum(), 0.01)
check('dashboard data: total margin', fd.cm.sum(), o.cm.sum(), 0.01)
check('dashboard data: orders in file', len(f), R['counts']['orders_clean'])

# experiment: raw and CUPED effects
def per_user(x, col=None):
    g = x.groupby('customer_id'); s = g.size() if col is None else g[col].sum()
    return s.reindex(a.index, fill_value=0).astype(float)
dd = o[o.hr >= 4]
u = pd.DataFrame({'pre_orders': per_user(o[~o.post]), 'pre_cm': per_user(o[~o.post], 'var_cm'),
    'night_orders': per_user(night), 'night_cm': per_user(night, 'var_cm'), 'all_orders': per_user(o[o.post]), 'all_cm': per_user(o[o.post], 'var_cm'),
    'day_orders': per_user(dd[dd.post]), 'day_cm': per_user(dd[dd.post], 'var_cm')})
free = a.experiment_group == 'free_delivery'
check('users per arm (free)', int(free.sum()), R['balance']['n_free']); check('users per arm (control)', int((~free).sum()), R['balance']['n_control'])
check('sample-ratio p-value', stats.chisquare([free.sum(), (~free).sum()]).pvalue, R['balance']['srm_p'])
for k, cov in [('night_orders','pre_orders'),('night_cm','pre_cm'),('day_orders','pre_orders'),('day_cm','pre_cm'),('all_orders','pre_orders'),('all_cm','pre_cm')]:
    y = u[k]; th = np.cov(y, u[cov])[0, 1] / u[cov].var(); adj = y - th * (u[cov] - u[cov].mean())
    x1, x0 = adj[free], adj[~free]; diff = x1.mean() - x0.mean(); se = np.sqrt(x1.var() / len(x1) + x0.var() / len(x0))
    e = R['effects'][k]
    check(f'CUPED diff {k}', diff, e['diff']); check(f'CUPED CI low {k}', diff - 1.96 * se, e['lo'])
    check(f'CUPED p {k}', stats.ttest_ind(x1, x0, equal_var=False).pvalue, e['p'], 1e-9)
    check(f'raw diff {k}', y[free].mean() - y[~free].mean(), e['raw_diff'])
    check(f'raw control mean {k}', y[~free].mean(), e['raw_control'])
for lo, hi, key in [(13, 16, 'late_lift')]:
    y = night[night.week.between(lo, hi)].groupby('customer_id').size().reindex(a.index, fill_value=0)
    check('pooled weeks 13-16 lift', y[free].mean() / y[~free].mean() - 1, R[key]['lift'])
for wk in R['weekly']:
    y = night[night.week == wk['week']].groupby('customer_id').size().reindex(a.index, fill_value=0)
    check(f"week {wk['week']} lift", y[free].mean() / y[~free].mean() - 1, wk['lift'])
# city figures behind the memo: actual and projected volume, break-even, projected result and its range
cp = rawcheck.city_projection(o, a)
for c in R['city']:
    v = cp[c['city']]
    check(f"{c['city']}: actual orders per store-night", v['actual'], c['actual_orders_per_store_night'])
    check(f"{c['city']}: projected orders per store-night at 25", v['projected'], c['fee_orders_per_store_night'])
    check(f"{c['city']}: break-even orders per store-night", v['breakeven'], c['breakeven'])
    check(f"{c['city']}: actual night result", v['actual_total'], c['actual_total'], 0.01)
    check(f"{c['city']}: projected result at 25", v['fee_total'], c['fee_total'], 0.01)
    check(f"{c['city']}: projected result s.e.", v['se'], c['fee_se'], 0.01)
kept = [c for c in R['city'] if not c['action'].startswith('Pause')]
check('keep scenario (Bengaluru + Mumbai) result', sum(cp[c['city']]['fee_total'] for c in kept), R['keep']['total'], 0.01)
check('keep scenario 95% low', R['keep']['total'] - 1.96 * np.hypot(*[cp[c['city']]['se'] for c in kept]), R['keep']['lo'], 0.01)
check('bridge: all-pay result', sum(v['fee_total'] for v in cp.values()), R['bridge']['all_pay'], 0.01)
check('bridge: today', sum(v['actual_total'] for v in cp.values()), R['bridge']['today'], 0.01)
check('kept cities are Bengaluru and Mumbai', sorted(R['keep']['cities']) == ['Bengaluru', 'Mumbai'], True)
print('\nFAILED:', fails or 'none'); sys.exit(1 if fails else 0)

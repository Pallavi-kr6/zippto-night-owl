"""Independent rebuild of the cleaned data and margins straight from the raw CSVs (pandas only, no project SQL).
Used by verify.py and tests_dashboard.py. Cost constants are read from the cost sheet, not copied from the pipeline."""
import json
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parent
RAW = ROOT / 'data/raw'
CANON = dict(bombay='Mumbai', mumbai='Mumbai', bengaluru='Bengaluru', bangalore='Bengaluru', blr='Bengaluru',
             gurgaon='Gurugram', gurugram='Gurugram', hyd='Hyderabad', hyderabad='Hyderabad')
BAND_EDGES, BANDS = [-1, 3, 11, 16, 21, 23], ['1 Night 00-04', '2 Morning 06-12', '3 Afternoon 12-17', '4 Evening 17-22', '5 Late 22-24']

def build():
    cs = json.loads((RAW / 'cost_sheet.json').read_text())
    rc = pd.read_csv(RAW / 'cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order
    o = pd.read_csv(RAW / 'orders.csv'); info = dict(raw=len(o)); o = o.drop_duplicates(); info['distinct'] = len(o)
    o['city'] = o.city.str.strip().str.lower().map(CANON); assert o.city.notna().all()
    t = pd.to_datetime(o.created_at.str[:19].str.replace('T', ' '))
    o['ist'] = t + pd.to_timedelta(np.where(o.source_system == 'legacy_pos', 330, 0), unit='min')
    fields = [c for c in o.columns if c not in ('order_id', 'created_at', 'source_system')]
    info['conflicts'] = int((o.groupby('order_id')[fields].nunique(dropna=False) > 1).any(axis=1).sum())
    o = o.sort_values('source_system', kind='stable').drop_duplicates('order_id')  # keep the app copy, as the SQL does
    info['dedup'] = len(o); o = o[~o.is_test]; info['no_test'] = len(o)
    ref = o[o.status == 'REFUNDED']; o = o[o.status != 'REFUNDED'].copy()
    o['refund'] = o.order_id.map(-ref.set_index(ref.order_id.str[:-2]).gmv).fillna(0)
    info.update(clean=len(o), refund_value=o.refund.sum(), cancelled=int((o.status == 'CANCELLED').sum()),
                legacy=int((o.source_system == 'legacy_pos').sum()),
                flips=int((((o.ist.dt.hour < 4) != ((o.ist - pd.Timedelta('330min')).dt.hour < 4)) & (o.source_system == 'legacy_pos')).sum()))
    a = pd.read_csv(RAW / 'experiment_assignment.csv').set_index('customer_id')
    o['grp'] = o.customer_id.map(a.experiment_group)
    o = o[o.status == 'DELIVERED'].copy()
    o['hr'] = o.ist.dt.hour; o['day'] = o.ist.dt.date; o['post'] = o.ist >= '2026-09-28'
    o['week'] = 1 + (o.ist.dt.normalize() - pd.Timestamp('2026-08-03')).dt.days // 7
    o['band'] = pd.Series(pd.cut(o.hr, BAND_EDGES, labels=False), index=o.index).map(dict(enumerate(BANDS)))
    gm, pack, store = cs['gross_margin_on_goods'], cs['packaging_cost_per_order'], cs['night_store_cost_per_store_per_night_inr']
    o['var_cm'] = gm * (o.gmv - o.refund - o.discount) + o.delivery_fee - o.hr.map(rc) - pack
    night = o.hr < 4
    cnt = o[night].groupby(['store_id', 'day']).order_id.transform('size')
    o['store_cost'] = 0.0; o.loc[night, 'store_cost'] = store / cnt
    o['cm'] = o.var_cm - o.store_cost
    info.update(store_nights=o[night].groupby(['store_id', 'day']).ngroups, consts=(gm, pack, store))
    return o, info, a

def kpis(o, cities=None, bands=None, groups=None, weeks=(9, 16)):
    """The six dashboard KPIs for a filter state, from the independent frame."""
    m = o.week.between(*weeks)
    for col, sel in [('city', cities), ('band', bands), ('grp', groups)]:
        if sel: m &= o[col].isin(sel)
    d = o[m]
    return dict(orders=len(d), gmv=d.gmv.sum(), aov=d.gmv.mean(), margin=d.cm.mean(),
                repeat=(d.customer_id.value_counts() >= 2).mean(), on_time=(d.delivered_minutes <= d.promised_minutes).mean())

def cuped(y, cov, free):
    """CUPED difference (free - control), 95% CI and Welch p, as in analysis.py."""
    from scipy import stats
    th = np.cov(y, cov)[0, 1] / cov.var(); adj = y - th * (cov - cov.mean())
    a, b = adj[free], adj[~free]; d = a.mean() - b.mean(); se = np.sqrt(a.var() / len(a) + b.var() / len(b))
    return dict(diff=d, lo=d - 1.96 * se, hi=d + 1.96 * se, p=stats.ttest_ind(a, b, equal_var=False).pvalue)

def city_projection(o, a):
    """Per city: actual and projected orders per store-night, break-even at the ₹25 fee, projected 8-week night result and its s.e."""
    cust = pd.read_csv(RAW / 'customers.csv').set_index('customer_id'); cs = json.loads((RAW / 'cost_sheet.json').read_text())
    store = cs['night_store_cost_per_store_per_night_inr']; night = o[o.hr < 4]; free = a.experiment_group == 'free_delivery'
    out = {}
    for city in ['Bengaluru', 'Mumbai', 'Gurugram', 'Hyderabad']:
        n = night[night.city == city]; sn = n.groupby(['store_id', 'day']).ngroups
        users = cust.index[cust.city == city]; ctrl = [u for u in users if not free[u]]
        per_orders = n[n.customer_id.isin(ctrl)].groupby('customer_id').size().reindex(ctrl, fill_value=0)
        per_cm = n[n.customer_id.isin(ctrl)].groupby('customer_id').var_cm.sum().reindex(ctrl, fill_value=0)
        c = n[n.grp == 'control']
        out[city] = dict(store_nights=sn, actual=len(n) / sn, projected=per_orders.mean() * len(users) / sn,
                         breakeven=store / c.var_cm.mean(), actual_total=n.cm.sum(),
                         fee_total=per_cm.mean() * len(users) - sn * store, se=per_cm.std() / np.sqrt(len(ctrl)) * len(users))
    return out

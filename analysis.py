"""Run from repo root: python analysis.py  -> results.json + dashboard_data/fact.parquet"""
import json, os
from pathlib import Path
import duckdb, numpy as np, pandas as pd
from scipy import stats
os.chdir(Path(__file__).resolve().parent); os.makedirs('dashboard_data', exist_ok=True)
con = duckdb.connect()
for f in ['sql/01_clean.sql', 'sql/02_unit_economics.sql']:
    con.execute(open(f).read())
q = lambda s: con.execute(s).df()
one = lambda s: con.execute(s).fetchone()[0]
R = {}

# ---------- data quality ----------
R['counts'] = {t: one(f'select count(*) from {t}') for t in ['s0_raw','s1_distinct','s2_std','s3_dedup','s4_notest','orders_clean']}
R['dq'] = dict(
 exact=R['counts']['s0_raw']-R['counts']['s1_distinct'],
 cross_system=one("select count(*) from (select order_id from s2_std group by 1 having count(distinct source_system)>1)"),
 resent=R['counts']['s1_distinct']-R['counts']['s3_dedup'],
 city_rows=one("select count(*) from s0_raw where city not in ('Bengaluru','Mumbai','Gurugram','Hyderabad')"),
 city_variants=one("select count(distinct city) from s0_raw"),
 utc_rows=one("select count(*) from s0_raw where source_system='legacy_pos'"),
 utc_unique=one("select count(*) from orders_clean where source_system='legacy_pos'"),
 night_flag_flips=one("select count(*) from orders_clean where source_system='legacy_pos' and (hour(created_ist)<4)<>(hour(created_ist - interval 330 minute)<4)"),
 refunds_raw=one("select count(*) from s0_raw where status='REFUNDED'"),
 refunds=one("select count(*) from refunds"),
 refund_value=one("select sum(refund) from refunds"),
 tests_raw=one("select count(*) from s0_raw where is_test"),
 tests=one("select count(*) from s3_dedup where is_test"),
 cancelled=one("select count(*) from orders_clean where status='CANCELLED'"))
assert one("select count(*)-count(distinct order_id) from orders_clean")==0
assert one("select count(*) from fact")==R['counts']['orders_clean']
assert one("select count(*) from orders_clean where refund>gmv+0.01")==0

# ---------- unit economics ----------
for block in open('sql/03_summaries.sql').read().split('-- name: ')[1:]:
    name, sql = block.split('\n', 1)
    R[name.strip()] = q(sql.split(';')[0]).to_dict('records')

# independent pandas recomputation of night margin (cross-check of the SQL)
f = q('select * from fact')
n = f[(f.hr<4)&(f.status=='DELIVERED')]
nights = n.groupby(['store_id','d']).ngroups
alt = (0.22*(n.gmv-n.refund-n.discount)+n.delivery_fee-58-7).sum() - nights*2300
assert nights == 16*56 and abs(alt-n.cm.sum())<1

night_cancel = int(((f.hr<4)&(f.status=='CANCELLED')).sum())
base = n.cm.sum()
R['night'] = dict(orders=len(n), nights=nights, total_cm=base, cm=n.cm.mean(), store_total=nights*2300,
  variable_cm=(n.cm+n.store_cost).sum(), cancelled=night_cancel)
R['sensitivity'] = {
 'Base case': base/len(n),
 'Refunds lost in full (no 22% netting)': (base-0.78*n.refund.sum())/len(n),
 'Cancelled orders still cost rider + packaging': (base-65*night_cancel)/len(n),
 'Night rider cost −10%': (base+5.8*len(n))/len(n),
 'Night rider cost +10%': (base-5.8*len(n))/len(n),
 'Gross margin 20% instead of 22%': (base-0.02*(n.gmv-n.refund-n.discount).sum())/len(n),
 'Night store cost excluded': (n.cm+n.store_cost).mean()}

# ---------- experiment ----------
u = q("select customer_id, experiment_group grp, c.city, date_diff('day', signup_date, date '2026-09-28') tenure from assignment join customers c using (customer_id)").set_index('customer_id')
d = f[f.status=='DELIVERED'].copy()
d['var_cm'] = d.cm + d.store_cost; d['night'] = d.hr<4
def agg(x, p):
    g = x.groupby('customer_id')
    u[p+'orders'] = g.size(); u[p+'cm'] = g.var_cm.sum(); u[p+'gmv'] = g.gmv.sum()
    u[[p+'orders',p+'cm',p+'gmv']] = u[[p+'orders',p+'cm',p+'gmv']].fillna(0)
    u[p+'conv'] = (u[p+'orders']>0).astype(float); u[p+'aov'] = u[p+'gmv']/u[p+'orders'].replace(0,np.nan)
agg(d[~d.post_launch],'pre_'); agg(d[d.post_launch],'all_')
agg(d[d.post_launch&d.night],'night_'); agg(d[d.post_launch&~d.night],'day_')
T, C = u[u.grp=='free_delivery'], u[u.grp=='control']
def test(col, cov=None):
    y = u[col].copy()
    rt, rc = y[u.grp=='free_delivery'].dropna(), y[u.grp=='control'].dropna()
    raw = dict(raw_control=rc.mean(), raw_free=rt.mean(), raw_diff=rt.mean()-rc.mean(),
               raw_p=float(stats.ttest_ind(rt,rc,equal_var=False).pvalue))
    if cov:  # CUPED: remove variance explained by pre-period behaviour
        m = y.notna(); theta = np.cov(y[m], u[cov][m])[0,1]/u[cov][m].var()
        y = y - theta*(u[cov]-u[cov].mean())
    a, b = y[u.grp=='free_delivery'].dropna(), y[u.grp=='control'].dropna()
    diff = a.mean()-b.mean(); se = np.sqrt(a.var()/len(a)+b.var()/len(b))
    return dict(control=b.mean(), free=a.mean(), diff=diff, lo=diff-1.96*se, hi=diff+1.96*se,
                p=float(stats.ttest_ind(a,b,equal_var=False).pvalue), rel=diff/b.mean(), **raw)
R['balance'] = dict(n_free=len(T), n_control=len(C),
  srm_p=float(stats.chisquare([len(T),len(C)]).pvalue),
  city_p=float(stats.chi2_contingency(pd.crosstab(u.grp,u.city)).pvalue),
  **{k: test(k) for k in ['tenure','pre_conv','pre_orders','pre_aov','pre_cm']})
cov = dict(night_orders='pre_orders', all_orders='pre_orders', day_orders='pre_orders', all_cm='pre_cm', day_cm='pre_cm', night_cm='pre_cm')
R['effects'] = {k: test(k, cov.get(k)) for k in ['night_conv','night_orders','night_aov','night_cm',
  'day_orders','day_cm','all_conv','all_orders','all_aov','all_cm']}

# weekly novelty check
w = d[d.post_launch&d.night].groupby(['week','grp']).size().unstack()
w['free_per_user'] = w.free_delivery/len(T); w['control_per_user'] = w.control/len(C)
w['lift'] = w.free_per_user/w.control_per_user-1
lr = stats.linregress(w.index, w.free_per_user-w.control_per_user)
R['weekly'] = w.reset_index().to_dict('records')
R['novelty'] = dict(slope=lr.slope, p=float(lr.pvalue), early=float(w.lift.iloc[:2].mean()), late=float(w.lift.iloc[-4:].mean()))

# whole-base rollout scenarios over 8 weeks (store cost is fixed)
store = nights*2300
R['scenarios'] = {}
for name, g in [('Charge Rs 25 to everyone', C), ('Free delivery to everyone', T)]:
    R['scenarios'][name] = dict(orders=g.night_orders.mean()*len(u), night_variable=g.night_cm.mean()*len(u),
      store=store, night_net=g.night_cm.mean()*len(u)-store)
v = (n.cm+n.store_cost).groupby(n.grp).mean()
R['breakeven'] = {k: 2300/v[k] for k in v.index}
R['actual_per_store_night'] = len(n)/nights

# ---------- bonus: habit (descriptive) and forecast ----------
adopt = u.night_conv==1
h = u.assign(adopter=adopt, pre=u.pre_orders/8, post_day=u.day_orders/8).groupby('adopter')[['pre','post_day']].mean()
R['habit'] = {('night users' if k else 'others'): r.to_dict() for k,r in h.iterrows()}

daily = d[d.night&d.post_launch].groupby(['city','d']).size().unstack(0); daily.index = pd.to_datetime(daily.index)
def fc(train, idx):
    last = train.iloc[-28:]
    dow = last.groupby(last.index.dayofweek).mean()/last.mean()
    return pd.DataFrame(last.mean().values*dow.loc[idx.dayofweek].values, index=idx, columns=train.columns)
bt = fc(daily.iloc[:-14], daily.index[-14:]); act = daily.iloc[-14:]
resid = act.sum(axis=1)-bt.sum(axis=1)
R['backtest_mape'] = float((resid.abs()/act.sum(axis=1)).mean())
idx = pd.date_range(daily.index[-1]+pd.Timedelta('1D'), periods=28)
p = fc(daily, idx); p['total'] = p.sum(axis=1)
wk = p.groupby(np.arange(28)//7).sum(); wk.index = [str(idx[i*7].date()) for i in range(4)]
R['forecast_meta'] = dict(data_end=str(daily.index[-1].date()), first_day=str(idx[0].date()), last_day=str(idx[-1].date()))
R['forecast'] = wk.reset_index(names='week_start').to_dict('records')
R['forecast_sd_week'] = float(np.sqrt((resid**2).mean())*np.sqrt(7))

f.to_parquet('dashboard_data/fact.parquet', index=False)
json.dump(R, open('results.json','w'), indent=1, default=float)

# ---------- robustness: regression adjustment for the pre-period imbalance ----------
X = pd.get_dummies(u[['city']], drop_first=True).astype(float)
for c in ['pre_orders','pre_conv','pre_cm','tenure']: X[c] = u[c]-u[c].mean()
X.insert(0, 'const', 1.0); X.insert(1, 'free', (u.grp=='free_delivery').astype(float))
def ols(col):
    A, y = X.values.astype(float), u[col].values.astype(float)
    inv = np.linalg.inv(A.T@A); b = inv@A.T@y; e = y-A@b
    V = inv@(A.T@(A*(e**2)[:,None]))@inv  # heteroskedasticity-robust (HC0)
    se = np.sqrt(V[1,1])
    return dict(diff=b[1], lo=b[1]-1.96*se, hi=b[1]+1.96*se, p=float(2*stats.norm.sf(abs(b[1]/se))))
R['adjusted'] = {k: ols(k) for k in ['night_conv','night_orders','night_cm','day_orders','day_cm','all_conv','all_orders','all_cm']}

# ---------- pooled late-period lift (single weeks are noisy) ----------
def lift(lo, hi):
    y = d[d.post_launch&d.night&d.week.between(lo,hi)].groupby('customer_id').size().reindex(u.index, fill_value=0)
    a, b = y[u.grp=='free_delivery'], y[u.grp=='control']
    diff = a.mean()-b.mean(); se = np.sqrt(a.var()/len(a)+b.var()/len(b))
    return dict(lift=diff/b.mean(), lo=(diff-1.96*se)/b.mean(), hi=(diff+1.96*se)/b.mean(), p=float(stats.ttest_ind(a,b,equal_var=False).pvalue))
R['late_lift'] = lift(13, 16)

# ---------- habit: change in weekly day orders, night users minus others (descriptive) ----------
chg = u.day_orders/8 - u.pre_orders/8
R['habit_did'] = dict(diff=chg[adopt].mean()-chg[~adopt].mean(), p=float(stats.ttest_ind(chg[adopt],chg[~adopt],equal_var=False).pvalue))

# ---------- forecast against simple baselines on three holdout windows ----------
tot = daily.sum(axis=1); R['forecast_check'] = []
for start, end in [(-28,-14), (-21,-7), (-14,len(tot))]:
    tr, act = daily.iloc[:start], tot.iloc[start:end]
    preds = {'model': fc(tr, act.index).sum(axis=1).values,
             'flat_28d_mean': np.full(len(act), tr.sum(axis=1).iloc[-28:].mean()),
             'repeat_last_week': np.resize(tr.sum(axis=1).iloc[-7:].values, len(act))}
    R['forecast_check'].append(dict(from_date=str(act.index[0].date()), to_date=str(act.index[-1].date()),
        **{k: float((np.abs(act.values-v)/act.values).mean()) for k,v in preds.items()}))

# ---------- operating differences and store-level result ----------
R['ops'] = q("""select case when hr<4 then 'night' else 'day' end period,
  avg((status='CANCELLED')::int) cancelled, avg((refund>0)::int) filter (where status='DELIVERED') refunded
  from fact where post_launch group by 1 order by 1 desc""").to_dict('records')
st_cm = n.groupby('store_id').cm.sum()
R['night_stores'] = dict(total=len(st_cm), profitable=int((st_cm>0).sum()))

# ---------- city view: what if everyone pays Rs 25 (control-arm behaviour) ----------
R['city'] = []
late = d[d.post_launch&d.night&(d.week>=13)].groupby('customer_id').var_cm.sum()
u['late_cm'] = late; u['late_cm'] = u.late_cm.fillna(0)
for city, g in u.groupby('city'):
    c = g[g.grp=='control']; m = n[n.city==city]; st = 4*56*2300
    R['city'].append(dict(city=city, actual_orders_per_store_night=len(m)/224, actual_cm=m.cm.mean(), actual_total=m.cm.sum(),
      fee_orders_per_store_night=c.night_orders.mean()*len(g)/224,
      fee_total=c.night_cm.mean()*len(g)-st,
      fee_se=c.night_cm.std()/np.sqrt(len(c))*len(g),
      fee_lo=c.night_cm.mean()*len(g)-st-1.96*c.night_cm.std()/np.sqrt(len(c))*len(g),
      fee_hi=c.night_cm.mean()*len(g)-st+1.96*c.night_cm.std()/np.sqrt(len(c))*len(g), fee_total_weeks13_16_x2=2*c.late_cm.mean()*len(g)-st,
      breakeven=2300/(m[m.grp=='control'].cm+m[m.grp=='control'].store_cost).mean()))
# decision rule (a judgement, stated in the report): keep if projected volume covers break-even at the Rs 25 fee,
# probation if within 10% of it, otherwise pause
for c in R['city']:
    ratio = c['fee_orders_per_store_night']/c['breakeven']; c['coverage'] = ratio
    c['action'] = 'Keep, charge ₹25' if ratio >= 1 else ('Keep for 4 weeks on probation' if ratio >= .9 else 'Pause')
kept = [c for c in R['city'] if not c['action'].startswith('Pause')]
paused = [c for c in R['city'] if c['action'].startswith('Pause')]
se = float(np.sqrt(sum(c['fee_se']**2 for c in kept))); keep_total = sum(c['fee_total'] for c in kept)
R['keep'] = dict(cities=[c['city'] for c in kept], paused=[c['city'] for c in paused], total=keep_total, lo=keep_total-1.96*se, hi=keep_total+1.96*se)
all_pay = sum(c['fee_total'] for c in R['city'])
R['bridge'] = dict(today=R['night']['total_cm'], all_pay=all_pay, keep=keep_total,
                   end_free=all_pay-R['night']['total_cm'], pause=keep_total-all_pay)
R['late_scenarios'] = {k: 2*u[u.grp==g].late_cm.mean()*len(u)-store for k,g in [('Charge Rs 25 to everyone','control'),('Free delivery to everyone','free_delivery')]}
json.dump(R, open('results.json','w'), indent=1, default=float)

# assigned users per arm and city: denominator for per-user charts in the dashboard
u.groupby(['city','grp']).size().rename('users').reset_index().to_csv('dashboard_data/assigned.csv', index=False)

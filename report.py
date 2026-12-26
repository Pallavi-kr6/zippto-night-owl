"""python report.py  -> report/CFO_memo.pdf and report/Zippto_Night_Owl_Report.pdf (all figures from results.json)"""
import csv, json, os
from pathlib import Path
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import CondPageBreak, Image, PageBreak, Paragraph, SimpleDocTemplate, Table, TableStyle, KeepTogether

os.chdir(Path(__file__).resolve().parent)
R = json.load(open('results.json'))
INK, GREEN, RED, AMBER = '#18211D', '#1F5C46', '#B23A2E', '#C97A12'
for name, file in [('Body','Carlito-Regular'), ('Body-B','Carlito-Bold'), ('Body-I','Carlito-Italic'), ('Head','DejaVuSerif-Bold')]:
    pdfmetrics.registerFont(TTFont(name, f'report/fonts/{file}.ttf'))
pdfmetrics.registerFontFamily('Body', normal='Body', bold='Body-B', italic='Body-I', boldItalic='Body-B')
font_manager.fontManager.addfont('report/fonts/Carlito-Regular.ttf')
plt.rcParams.update({'font.family':'Carlito', 'font.size':9, 'axes.spines.top':False, 'axes.spines.right':False, 'axes.edgecolor':'#8a918c'})

style = lambda name, **kw: ParagraphStyle(name, fontName=kw.pop('font','Body'), textColor=colors.HexColor(kw.pop('color',INK)), **kw)
BODY = style('body', fontSize=10.4, leading=13.6, spaceAfter=6)
NOTE = style('note', fontSize=8.6, leading=11, spaceAfter=8, color='#5d665f')
CELL = style('cell', fontSize=8.8, leading=10.6)
NUM = style('num', parent=None, fontSize=8.8, leading=10.6, alignment=2)
TITLE = style('title', font='Head', fontSize=15, leading=20, spaceAfter=4)
H1 = style('h1', font='Head', fontSize=12.5, leading=17, spaceBefore=12, spaceAfter=7)
H2 = style('h2', font='Head', fontSize=9.5, leading=13, spaceBefore=6, spaceAfter=4, color=GREEN)
P = lambda t, s=BODY: Paragraph(t, s)

def T(rows, widths, left=1):
    """Ruled table: no grid; first `left` columns are text, the rest are right-aligned figures."""
    head = lambda s: ParagraphStyle('th', parent=s, fontName='Body-B')
    data = [[P(str(c), head(CELL if j < left else NUM) if i == 0 else (CELL if j < left else NUM))
             for j, c in enumerate(r)] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1, spaceAfter=8)
    t.setStyle(TableStyle([('LINEABOVE',(0,0),(-1,0),1.2,colors.HexColor(INK)), ('LINEBELOW',(0,0),(-1,0),.6,colors.HexColor(INK)),
        ('LINEBELOW',(0,1),(-1,-1),.25,colors.HexColor('#d5d8d2')), ('VALIGN',(0,0),(-1,-1),'TOP'),
        ('LEFTPADDING',(0,0),(-1,-1),4), ('RIGHTPADDING',(0,0),(-1,-1),5), ('TOPPADDING',(0,0),(-1,-1),2.5), ('BOTTOMPADDING',(0,0),(-1,-1),3.5)]))
    return t

n, E, Q, dq = R['night'], R['effects'], R['counts'], R['dq']
C = {c['city']: c for c in R['city']}
W = R['weekly']; LL = R['late_lift']
lakh = lambda v: f"{'−' if v < 0 else '+'}₹{abs(v)/1e5:.2f} lakh"
lk = lambda v: f"{'−' if v < 0 else '+'}{abs(v)/1e5:.2f}"
red = lambda s, bad: f'<font color="{RED}">{s}</font>' if bad else s
money = lambda v, dp=1: red(f"{'−' if v < 0 else ''}{abs(v):,.{dp}f}", v < 0)
pv = lambda p: '&lt;0.001' if p < 0.001 else f'{p:.3f}'
K, BR = R['keep'], R['bridge']
keep = K['total']
ops = {o['period']: o for o in R['ops']}
day_cm = [r['cm'] for r in R['by_band'][1:]]

early_lift = sum(x['free_per_user'] for x in W[:2]) / sum(x['control_per_user'] for x in W[:2]) - 1
order = ['Bengaluru', 'Mumbai', 'Gurugram', 'Hyderabad']

# ---------- charts ----------
fig, ax = plt.subplots(figsize=(7.1, 1.75))
for i, c in enumerate(order[::-1]):
    v, be = C[c]['fee_orders_per_store_night'], C[c]['breakeven']
    ax.barh(i, v, color=GREEN if v >= be else AMBER, height=.55); ax.plot([be, be], [i-.38, i+.38], color=INK, lw=2)
    ax.text(1, i, f'{v:.0f}', va='center', color='white')
    ax.text(55, i, f'break-even {be:.0f}', va='center', ha='right', fontsize=8.5, color=INK)
ax.set_yticks(range(4), order[::-1]); ax.set_xlim(0, 56)
ax.set_title('Orders per store per night if every user paid ₹25 (projected), against break-even at ₹25', loc='left', fontsize=9.5)
plt.tight_layout(); plt.savefig('report/chart_density.png', dpi=200); plt.close()
fig, ax = plt.subplots(figsize=(7.1, 1.65))
wk = range(9, 17)
ax.plot(wk, [x['free_per_user'] for x in W], 'o-', color=AMBER, label='Free delivery')
ax.plot(wk, [x['control_per_user'] for x in W], 'o-', color=INK, label='₹25 fee')
ax.set_ylim(0, .125); ax.set_xlabel('Week'); ax.legend(frameon=False, ncol=2)
ax.set_title('Night orders per assigned user: the gap between the arms narrows', loc='left', fontsize=9.5)
plt.tight_layout(); plt.savefig('report/chart_lift.png', dpi=200); plt.close()

# ---------- CFO memo (one page) ----------
def memo():
    rows = [['City', 'Recommendation', 'Actual night P&amp;L, 8 weeks (₹ lakh)', 'Projected if all pay ₹25 (₹ lakh)', '95% range']]
    for c in order:
        x = C[c]; a = x['action']; rows.append([c, a, red(lk(x['actual_total']), x['actual_total'] < 0), red(lk(x['fee_total']), x['fee_total'] < 0), f"{lk(x['fee_lo'])} to {lk(x['fee_hi'])}"])
    return [
      P('Night delivery loses money. Charge for it, and keep it only where demand is dense.', TITLE),
      P('To: CFO · From: Data analytics · 24 December 2026 · Night orders 00:00–04:00, 28 September to 22 November (8 weeks)', NOTE),
      P(f"<b>Decision.</b> End free night delivery now. Keep nights in Bengaluru, give Mumbai four weeks to reach break-even, and pause Gurugram and Hyderabad. "
        f"On the 8-week pattern, ending free delivery moves the night result from {lakh(BR['today'])} to {lakh(BR['all_pay'])}; pausing the two thin cities removes a further projected loss of ₹{BR['pause']/1e5:.2f} lakh. "
        f"That leaves {lakh(K['total'])} in Bengaluru and Mumbai, with a 95% range of {lk(K['lo'])} to {lk(K['hi'])} lakh: break-even, not a profit. "
        f"That is an annualised improvement of about ₹{(K['total']-n['total_cm'])*365/56/1e5:.0f} lakh against the current policy, if demand and costs hold."),
      T(rows, [68, 150, 100, 100, 93], left=2),
      P(f"<b>Nights lose ₹{-n['cm']:.1f} an order.</b> Before the store cost, a night order earns ₹{n['variable_cm']/n['orders']:.1f}. Keeping stores open adds about ₹{n['store_total']/n['orders']:.0f} an order, and "
        f"{'none' if R['night_stores']['profitable']==0 else R['night_stores']['profitable']} of the {R['night_stores']['total']} night stores made money over the period. Day orders earn ₹{min(day_cm):.0f}–{max(day_cm):.0f}, before day-time store costs that we do not have."),
      P(f"<b>Free delivery costs more than it brings.</b> In a randomised test it raised night orders {E['night_orders']['rel']:.0%} but cut night margin by ₹{-E['night_cm']['diff']:.1f} a user "
        f"(95% CI ₹{-E['night_cm']['hi']:.1f} to ₹{-E['night_cm']['lo']:.1f}), before store cost. The order lift faded from {early_lift:.0%} in the first two weeks to {LL['lift']:.1%} in the last four."),
      P(f"<b>We see no daytime habit yet.</b> Night users’ day orders went from {R['habit']['night users']['pre']:.3f} to {R['habit']['night users']['post_day']:.3f} a week; other users rose slightly. "
        f"The free-delivery offer did not measurably change day orders ({E['day_orders']['rel']:+.1%}, p = {E['day_orders']['p']:.2f})."),
      Image('report/chart_density.png', width=511, height=126),
      P('<b>Risks.</b> Eight weeks may be too short to see habit or loyalty effects. The city figures are projections from users who paid ₹25, not a tested closure or price change; '
        'the ranges show sampling error only. Removing the waiver or closing a city could cost daytime orders. Before a permanent exit, test two night stores instead of four in Gurugram and Hyderabad; '
        'we have no location data to say whether demand would follow.'),
      P('<b>Review in four weeks.</b> Keep a city only if its delivered orders per store-night are above break-even at the ₹25 fee.')]

def footer(c, doc):
    c.setFont('Body', 8); c.setFillColor(colors.HexColor('#7b827d'))
    c.drawString(42, 22, 'Zippto Night Owl'); c.drawRightString(A4[0]-42, 22, str(doc.page))
def build(path, story, title):
    SimpleDocTemplate(path, pagesize=A4, leftMargin=42, rightMargin=42, topMargin=38, bottomMargin=40, title=title,
                      author='Data analytics').build(story, onFirstPage=footer, onLaterPages=footer)
build('report/CFO_memo.pdf', memo(), 'CFO memo: Zippto Night Owl')

# ---------- full report ----------
band = [['Hour band','Orders','GMV / order','Net revenue','Rider','Packaging','Night store','Margin / order']] + \
  [[r['hour_band'][2:], f"{r['orders']:,}", f"{r['gmv']:.1f}", f"{r['net_revenue']:.1f}", f"{r['rider']:.0f}", f"{r['packaging']:.0f}", f"{r['store']:.1f}", money(r['cm'])] for r in R['by_band']]
cityrows = [['City, night orders','Orders','Net revenue / order','Margin / order','Total ₹','Actual orders per store-night','Projected if all pay ₹25','Break-even at ₹25']] + \
  [[r['city'], f"{r['orders']:,}", f"{r['net_revenue']:.1f}", money(r['cm']), money(r['total_cm'],0), f"{C[r['city']]['actual_orders_per_store_night']:.1f}", f"{C[r['city']]['fee_orders_per_store_night']:.1f}", f"{C[r['city']]['breakeven']:.1f}"] for r in R['by_band_city'] if r['hour_band'].startswith('1')]
dqrows = [['Issue','Rows affected','Fix','Rows left'],
  ['Raw orders file','–','–',f"{Q['s0_raw']:,}"],
  ['Exact duplicate rows',f"{dq['exact']:,}",'Keep distinct rows',f"{Q['s1_distinct']:,}"],
  ['Same order_id sent again',f"{dq['resent']:,} extra: {dq['cross_system']:,} app and legacy pairs, {dq['resent']-dq['cross_system']:,} with only the city spelled differently",'One row per order_id, app copy first',f"{Q['s3_dedup']:,}"],
  ['Test orders (₹1, C_TEST_QA)',f"{dq['tests_raw']:,} raw, {dq['tests']:,} after de-duplication",'Removed',f"{Q['s4_notest']:,}"],
  ['Refunds as negative “-R” rows, stamped 6 hours later',f"{dq['refunds_raw']:,} raw, {dq['refunds']:,} unique, ₹{dq['refund_value']/1e5:.1f} lakh",'Netted into the original order, so a night refund stays at night',f"{Q['orders_clean']:,}"],
  ['City spellings',f"{dq['city_rows']:,} raw rows, {dq['city_variants']} variants",'Mapped to four cities','same'],
  ['UTC (legacy POS) mixed with IST (app)',f"{dq['utc_rows']:,} raw, {dq['utc_unique']:,} clean orders",f"Add 5 h 30 min; {dq['night_flag_flips']:,} orders move into or out of the night window",'same'],
  ['Cancelled orders',f"{dq['cancelled']:,}",'Kept, with no revenue or cost','same']]
names = {'night_conv':'Night conversion (share)','night_orders':'Night orders / user','night_aov':'Night AOV ₹, orderers','night_cm':'Night margin ₹ / user',
  'day_orders':'Day orders / user','day_cm':'Day margin ₹ / user','all_conv':'Any-order conversion','all_orders':'All orders / user','all_aov':'All AOV ₹, orderers','all_cm':'Total margin ₹ / user'}
def erow(k):
    e, a = E[k], R['adjusted'].get(k); d3 = lambda v: f'{v:.3f}'
    row = [names[k], d3(e['raw_control']), d3(e['raw_free']), f"{e['raw_diff']:+.3f}", pv(e['raw_p']), f"{e['diff']:+.3f}",
            f"{e['lo']:+.3f} to {e['hi']:+.3f}", pv(e['p']), f"{a['diff']:+.3f}" if a else '–']
    return [row[0]] + [c.replace('-', '−') for c in row[1:]]
bal = R['balance']
balrows = [['Check','₹25 fee','Free delivery','p'], ['Users (sample ratio)', f"{bal['n_control']:,}", f"{bal['n_free']:,}", f"{bal['srm_p']:.3f}"], ['City mix','–','–',f"{bal['city_p']:.3f}"]] + \
  [[l, f"{bal[k]['control']:.3f}", f"{bal[k]['free']:.3f}", pv(bal[k]['p'])] for k, l in [('tenure','Tenure, days'),('pre_conv','Pre-launch active share'),('pre_orders','Pre-launch orders / user'),('pre_aov','Pre-launch AOV ₹'),('pre_cm','Pre-launch margin ₹ / user')]]

story = memo() + [PageBreak(),
 P('1. Data quality', H1), T(dqrows, [130, 170, 165, 46], left=3),
 P('No unknown stores or riders, no city mismatch between orders, stores and customers, and no orders before signup. Delivery time is empty only for cancelled orders and refund rows. The download has no <b>items</b> or <b>promos</b> table, although the brief lists both; promo codes are read from orders.csv, and nothing here analyses products.'),
 P('2. Unit economics: night is the only loss-making time band', H1),
 P('Contribution margin = 22% × (GMV − refunds − discount) + delivery fee − rider cost for the hour − ₹7 packaging − night store cost. The store cost is ₹2,300 per night store per night, split across that store-night’s delivered orders. Delivered orders, 28 September to 22 November; ₹ per order.'),
 T(band, [100,52,62,64,40,52,58,66]), T(cityrows, [78,48,62,56,62,78,66,61]),
 P('<b>Two volume measures.</b> <i>Actual</i> counts every night order, including the half of users who had free delivery, over 224 store-nights (4 stores × 56 nights) per city. <i>Projected</i> applies the ₹25-fee group’s order rate to all users in the city, so it shows the volume to compare with break-even at ₹25. Free delivery added orders, so actual is higher than projected; comparing actual volume with the ₹25 break-even would flatter every city, and would put Mumbai above it.', NOTE),
 P(f"Night orders are also operationally weaker: {ops['night']['cancelled']:.1%} are cancelled against {ops['day']['cancelled']:.1%} in the day, and {ops['night']['refunded']:.1%} of delivered orders are refunded against {ops['day']['refunded']:.1%}."),
 CondPageBreak(170), P('How much the assumptions matter', H2),
 T([['Night margin per order under','₹']] + [[k, money(v)] for k, v in R['sensitivity'].items()], [280, 70]),
 P('3. The 12 business questions', H1)]
OFFICIAL = os.path.exists('answers.csv') and os.path.exists('official/answers.json')
if OFFICIAL:
    ans = list(csv.DictReader(open('answers.csv')))
    story += [P('Queries, full result tables and limitations are in report/Official_Answers.pdf and official/answers.md.'),
              T([['#','Question','Result','Interpretation']] + [[r['q'], r['question'], r['answer'], r['interpretation']] for r in ans], [24,140,140,177], left=4)]
else:
    story.append(P('<b>Pending.</b> The official question sheet was not in the dataset download and has not yet been supplied. The answer pipeline (official/run.py) is ready; the independently developed set in supplementary/ is not a substitute.'))
story += [CondPageBreak(330), P('4. Free-delivery experiment: more night orders, less margin', H1),
 P(f"Randomised by customer, analysed by assigned group (intention to treat) over all {bal['n_free']+bal['n_control']:,} users for 8 weeks. The treatment waived the ₹25 night fee; both groups paid ₹15 by day."),
 P('Randomisation', H2), T(balrows, [200,100,100,70]),
 P(f"Sample ratio, city mix, orders, AOV and margin are balanced. Tenure ({abs(bal['tenure']['diff']):.0f} days) and pre-launch active share ({bal['pre_conv']['diff']*100:.1f} points) differ at p &lt; 0.01. Both gaps are small, but the effects below are also shown with regression adjustment."),
 CondPageBreak(230), P('Effects, free delivery minus ₹25 fee', H2),
 T([['Metric','₹25 fee (raw)','Free (raw)','Raw diff.','Raw p','CUPED diff.','CUPED 95% CI','CUPED p','Regression diff.']] + [erow(k) for k in names], [102,46,46,42,36,46,93,36,64]),
 P('CUPED uses pre-launch orders or margin as a covariate (orders and margin metrics only; for conversion and AOV the CUPED columns equal the raw test). Regression controls for pre-launch orders, activity, margin, tenure and city, with robust errors. Margins here exclude the store cost. AOV is measured only among people who ordered, so it is not a clean randomised comparison. p-values are not corrected for the number of metrics.', NOTE),
 P(f"Day margin per user looks higher with free delivery after adjustment (p = {pv(E['day_cm']['p'])}) but not in the raw comparison (p = {pv(E['day_cm']['raw_p'])}), and day orders do not move. I treat it as unproven. Total margin per user is lower under free delivery in all three estimates."),
 KeepTogether([Image('report/chart_lift.png', width=511, height=119),
   P('Weekly lift, weeks 9 to 16: ' + ', '.join(f"{x['lift']:+.0%}".replace('-0%','0%') for x in W) + f". Pooled over weeks 13 to 16 it is {LL['lift']:.1%} (95% CI {LL['lo']:.1%} to {LL['hi']:.1%}, p = {pv(LL['p'])}). The effect has shrunk a lot; this data cannot say it has gone.")]),
 CondPageBreak(120), P('If everyone had the same offer, 8 weeks, 16 night stores', H2),
 T([['Policy','Night result, 8-week behaviour','Night result, weeks 13–16 doubled']] + [[k.replace('Rs ', '₹'), lakh(v['night_net']), lakh(R['late_scenarios'][k])] for k, v in R['scenarios'].items()], [200,150,150]),
 P('From today’s result to the recommendation', H2),
 T([['Step','Night result, 8 weeks']] + [['Today (half of users have free delivery)', lakh(BR['today'])], ['End free delivery, all four cities pay ₹25 (projected)', lakh(BR['all_pay'])],
    [f"Pause {' and '.join(K['paused'])} (their projected loss removed)", lakh(BR['keep'])],
    [f"Bengaluru and Mumbai at ₹25, 95% range {lk(K['lo'])} to {lk(K['hi'])} lakh", lakh(K['total'])]], [330,120]),
 P('The projected steps assume the ₹25-fee group’s behaviour holds for everyone, that paused stores cost nothing, and that daytime orders are unaffected. The range reflects sampling error only. Decision rule, a judgement rather than a statistical test: keep a city if its projected volume reaches break-even at ₹25, put it on probation if within 10%, otherwise pause.', NOTE),
 P(f"Break-even is {R['breakeven']['control']:.0f} delivered orders per store-night with the ₹25 fee and {R['breakeven']['free_delivery']:.0f} with free delivery. Today the average is {R['actual_per_store_night']:.0f}."),
 P('<b>Why the result could be wrong.</b> Both groups share riders and stores, so one can affect the other. Night availability was not randomised, only the fee, so nothing here measures what night delivery as a whole does to loyalty. Eight weeks may miss slow habit formation or churn.'),
 CondPageBreak(250), P('5. Further analysis', H1), P('Day ordering by night users', H2),
 T([['Group','Day orders / week, before launch','After launch']] + [[k.capitalize(), f"{v['pre']:.3f}", f"{v['post_day']:.3f}"] for k, v in R['habit'].items()], [200,150,100]),
 P(f"Relative to other users, night users’ weekly day orders changed by {format(R['habit_did']['diff'], '+.4f').replace('-', '−')} (p = {R['habit_did']['p']:.2f}). Users choose whether to order at night, so this describes them; it is not a causal estimate."),
CondPageBreak(230), P(f"Four-week night demand forecast (not actuals), issued at the data cut-off ({R['forecast_meta']['data_end']}) for {R['forecast_meta']['first_day']} to {R['forecast_meta']['last_day']}", H2),
 T([['Week starting','Bengaluru','Gurugram','Hyderabad','Mumbai','Total']] + [[r['week_start']] + [f"{r[c]:,.0f}" for c in ['Bengaluru','Gurugram','Hyderabad','Mumbai','total']] for r in R['forecast']], [110,75,75,75,75,75]),

 T([['Back-tests on past data (scored against actuals): mean daily error','Weekday model','Flat 28-day mean','Repeat last week']] + [[f"{r['from_date']} to {r['to_date']}", f"{r['model']:.1%}", f"{r['flat_28d_mean']:.1%}", f"{r['repeat_last_week']:.1%}"] for r in R['forecast_check']], [230,80,80,80]),
 P(f"The forecast is the last 28-day mean shaped by weekday, so the four weeks are identical. It does not clearly beat simpler baselines: night demand has little weekday pattern. Rough weekly range ±{1.96*R['forecast_sd_week']:.0f} orders. It assumes current stores and pricing, with no trend or holidays, so it does not apply if the recommendation is carried out. That window ended before this report was written and the dataset has no later orders, so the forecast itself cannot be scored here; only the back-tests above are evidence of accuracy. No forecast is given for later dates."),
CondPageBreak(150), P('6. Limits of this analysis', H1),
 P('The official question sheet is outstanding, so section 3 is pending. The download has no items or promos table, so there is no product or basket analysis. The cost sheet has no day-time store cost, which makes day and night margins not fully like for like. Eight weeks of night data cannot show slow habit effects, and night availability itself was not randomised, only the fee. The city recommendation and its ₹0.16 lakh result are projections from users who paid ₹25, not tested policies, and the ranges show sampling error only. The dataset link now returns 404, so the analysis rests on the copy downloaded earlier (checksums in docs/DATA.md).'),
 P('7. Use of AI', H1),
 P('Claude, an AI model, profiled the files, wrote the SQL, Python and dashboard, and drafted this report and memo. A second Claude pass audited that work.'),
P('<b>Checks.</b> verify.py rebuilds cleaning counts, margins, city figures, confidence intervals, p-values and weekly lifts from the raw CSVs in pandas without the project SQL (113 comparisons against results.json). tests_dashboard.py runs the dashboard under eight filter states and checks every KPI, the demand chart and the recommendation text against the same sources. tests_browser.py checks the CSV export, and tests_consistency.py checks the PDFs and the SQL runner.'),
 P(f"<b>Where the AI was wrong.</b> The first version reported 17,335 orders changing night or day status after the time-zone fix; that count included refund rows, and the figure for clean orders is {dq['night_flag_flips']:,}. It labelled CUPED-adjusted group means as raw means. It described the free-delivery lift as falling to zero, based on a single noisy week. It also called a margin re-calculation independent when it reused the SQL output. The audit found all four; verify.py covers the first and last. Further errors and the full list are in docs/AI_JUDGMENT.md. <i>The author’s own verification is not yet recorded.</i>"),
 PageBreak(), P('8. Dashboard', H1),
P('A Streamlit application (app.py) with city, hour-band, week and test-group filters; order count, GMV, AOV, margin per order, repeat rate and on-time rate; and drill-down from city to store to order with CSV export. It opens with the same recommendation as the memo, and the basis for it is one click away. On-time is measured against each order’s own promise (15 minutes at night, 10 by day). More screenshots, including a narrow-screen view, are in docs/screenshots/.'),
Image('docs/screenshots/report_overview.png', width=440, height=440*1085/1124)]
build('report/Zippto_Night_Owl_Report.pdf', story, 'Zippto Night Owl: report')

# ---------- official answers document (only when official/run.py has produced answers) ----------
if OFFICIAL:
    import textwrap
    from reportlab.platypus import Preformatted
    pdfmetrics.registerFont(TTFont('Mono', os.path.join(matplotlib.get_data_path(), 'fonts/ttf/DejaVuSansMono.ttf')))
    MONO = ParagraphStyle('mono', fontName='Mono', fontSize=7.2, leading=9, backColor=colors.HexColor('#f1f2ee'), leftIndent=4, rightIndent=4, borderPadding=4, spaceAfter=8)
    items = json.load(open('official/answers.json'))
    doc = [P('Answers to the official business questions', TITLE),
           P('Each answer was produced by the query shown, run on the cleaned dataset described in the main report. Margin uses the same definition throughout.', NOTE)]
    for o in items:
        ncol = max(len(o['columns']), 1); w = [511 / ncol] * ncol
        sql = '\n'.join(textwrap.fill(l, 118, subsequent_indent='    ') for l in o['sql'].splitlines())
        block = [P(f"{o['q']}. {o['question']}", H2), Preformatted(sql, MONO),
                 T([o['columns']] + o['rows'], w, left=1)]
        if o['n_rows'] > 25: block.append(P(f"First 25 of {o['n_rows']:,} rows.", NOTE))
        block.append(P(f"<b>Interpretation.</b> {o['interpretation'] or 'Not provided.'}"))
        if o['limitation']: block.append(P(f"<b>Limitation.</b> {o['limitation']}"))
        doc += [CondPageBreak(160)] + block
    build('report/Official_Answers.pdf', doc, 'Zippto Night Owl: official answers')

import json
from pathlib import Path
import pandas as pd, plotly.express as px, plotly.graph_objects as go, streamlit as st

ROOT = Path(__file__).resolve().parent
INK, GREEN, RED, AMBER, GREY = "#18211D", "#1F5C46", "#B23A2E", "#C97A12", "#A7ADA8"
BANDS = ["1 Night 00-04", "2 Morning 06-12", "3 Afternoon 12-17", "4 Evening 17-22", "5 Late 22-24"]
NIGHT = BANDS[0]

def rs(v, dp=1):
    return f"{'−' if v < 0 else ''}₹{abs(v):,.{dp}f}"
st.set_page_config(page_title="Zippto · Night Owl margin", layout="wide")
st.html("""<style>.block-container{padding-top:2.2rem;max-width:1280px}
.kpi{display:grid;grid-template-columns:repeat(6,1fr);gap:4px 12px;padding:10px 0 12px;border-top:2px solid #18211D;border-bottom:1px solid #cfd2cc}
.kpi small{display:block;color:#5d665f;font-size:.78rem}.kpi b{font-size:1.55rem;font-weight:600}
@media(max-width:700px){.kpi{grid-template-columns:repeat(3,1fr)}.kpi b{font-size:1.2rem}}</style>""")

@st.cache_data
def load():
    data = ROOT / "dashboard_data"
    return (pd.read_parquet(data / "fact.parquet"), pd.read_csv(data / "assigned.csv"),
            json.loads((ROOT / "results.json").read_text()))
df, assigned, R = load()

st.sidebar.header("Filters")
def pick(label, col):
    opts = sorted(df[col].unique())
    return st.sidebar.multiselect(label, opts, placeholder="All") or opts
cities, bands, groups = pick("City", "city"), pick("Hour band", "hour_band"), pick("Experiment group", "grp")
lo, hi = st.sidebar.slider("Week (night launched in week 9)", 1, 16, (9, 16))
base = df[df.city.isin(cities) & df.week.between(lo, hi)]            # city + week only
f = base[base.hour_band.isin(bands) & base.grp.isin(groups)]
d = f[f.status == "DELIVERED"]

st.title("Night Owl: late-night margin")
st.caption("Zippto finance and operations · 3 Aug to 22 Nov 2026 · contribution margin, delivered orders")
if d.empty:
    st.info("No delivered orders match these filters. Night orders start in week 9.")
    st.stop()

night, day = d[d.hour_band == NIGHT], d[d.hour_band != NIGHT]
if len(night):
    st.markdown(f"**Night orders in this view {'lose' if night.cm.mean() < 0 else 'earn'} "
                f"₹{abs(night.cm.mean()):.1f} each, ₹{abs(night.cm.sum())/1e5:.2f} lakh in total.**"
                + (f" Day orders earn ₹{day.cm.mean():.1f} each, before day-time store costs." if len(day) else ""))

CITY_ORDER = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]      # same order as the memo
acts = {c["city"]: c["action"] for c in sorted(R["city"], key=lambda c: CITY_ORDER.index(c["city"]))}
st.markdown("**Recommendation in the report:** end free night delivery. " + " · ".join(
    f"{k}: {v[0].lower() + v[1:]}" for k, v in acts.items()) + ".")
with st.expander("Basis for the recommendation (fixed figures from the report, not affected by filters)"):
    dec = pd.DataFrame([{"City": c["city"], "Action": c["action"], "Projected orders per store-night, all pay ₹25": c["fee_orders_per_store_night"],
                         "Break-even at ₹25": c["breakeven"], "Projected 8-week night result, ₹ lakh": c["fee_total"] / 1e5,
                         "95% range low": c["fee_lo"] / 1e5, "95% range high": c["fee_hi"] / 1e5} for c in sorted(R["city"], key=lambda c: CITY_ORDER.index(c["city"]))])
    st.dataframe(dec.style.format("{:.1f}", subset=dec.columns[2:4]).format("{:+.2f}", subset=dec.columns[4:]),
                 hide_index=True, width="stretch")
    K = R["keep"]
    st.caption(f"Keeping {' and '.join(K['cities'])} and pausing {' and '.join(K['paused'])}: {K['total']/1e5:+.2f} lakh over 8 weeks "
               f"(95% range {K['lo']/1e5:+.2f} to {K['hi']/1e5:+.2f}), against {R['night']['total_cm']/1e5:+.2f} lakh today. "
               "That is break-even, not a profit. The projection assumes everyone behaves like the ₹25-fee group.")

def cell(label, value, colour=INK):
    return f"<div><small>{label}</small><b style='color:{colour}'>{value}</b></div>"
st.html("<div class='kpi'>" + cell("Delivered orders", f"{len(d):,}")
        + cell("GMV, before refunds", f"₹{d.gmv.sum()/1e7:.2f} Cr") + cell("AOV", f"₹{d.gmv.mean():.0f}")
        + cell("Margin per order", rs(d.cm.mean()), RED if d.cm.mean() < 0 else GREEN)
        + cell("Repeat rate", f"{(d.customer_id.value_counts() >= 2).mean():.1%}")
        + cell("On time", f"{(d.delivered_minutes <= d.promised_minutes).mean():.1%}") + "</div>")
st.caption("Repeat rate: customers with 2 or more delivered orders inside the filters. On time: against each order's own "
           "promise, which is 15 minutes at night and 10 in the day, so night and day rates are not like for like.")

def style(fig, title, height=330):
    fig.update_layout(template="simple_white", title=dict(text=title, font_size=14, x=0), height=height,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color=INK,
                      margin=dict(l=8, r=8, t=48, b=8), legend=dict(orientation="h", y=-0.16, title=""), xaxis_title="")
    return fig
def show(where, fig):
    where.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False})
def red_negative(v):
    return f"color:{RED};font-weight:600" if v < 0 else ""

def summary(by, data=None):
    data = d if data is None else data
    return (data.assign(ot=data.delivered_minutes <= data.promised_minutes).groupby(by)
            .agg(orders=("order_id", "size"), gmv=("gmv", "sum"), aov=("gmv", "mean"),
                 margin_per_order=("cm", "mean"), total_margin=("cm", "sum"), on_time=("ot", "mean")).reset_index())
FMT = {"orders": "{:,}", "gmv": "₹{:,.0f}", "aov": "₹{:.0f}", "margin_per_order": rs,
       "total_margin": lambda v: rs(v, 0), "on_time": "{:.1%}"}
LABELS = {"city": "City", "store_id": "Store", "orders": "Orders", "gmv": "GMV", "aov": "AOV", "margin_per_order": "Margin / order",
          "total_margin": "Total margin", "on_time": "On time", "order_id": "Order", "hr": "Hour", "hour_band": "Hour band",
          "grp": "Test group", "refund": "Refund", "discount": "Discount", "delivery_fee": "Fee", "rider_cost": "Rider",
          "packaging_cost": "Packaging", "store_cost": "Night store", "cm": "Margin", "d": st.column_config.DateColumn("Date", format="DD MMM")}
def table(data):
    st.dataframe(data.style.format(FMT).map(red_negative, subset=["margin_per_order", "total_margin"]),
                 hide_index=True, width="stretch", column_config=LABELS)

margin_tab, exp_tab, store_tab = st.tabs(["Margin", "Free-delivery test", "Stores and orders"])

with margin_tab:
    st.subheader("Where each order's money goes")
    build = d.groupby("hour_band")[["gmv", "refund", "discount", "net_revenue", "rider_cost",
                                     "packaging_cost", "store_cost", "cm"]].mean()
    build.columns = ["GMV", "Refunds", "Discount", "Net revenue", "Rider", "Packaging", "Night store", "Margin"]
    build.index = [b[2:] for b in build.index]
    st.dataframe(build.style.format(rs).map(red_negative, subset=["Margin"]), width="stretch")
    st.caption("Net revenue = 22% × (GMV − refunds − discount) + delivery fee. Margin = net revenue − rider − packaging − night store.")

    a, b = st.columns(2)
    g = summary(["hour_band", "city"])
    piv = g.pivot(index="city", columns="hour_band", values="margin_per_order")
    piv.columns = [c[2:].rsplit(" ", 1)[0] for c in piv.columns]
    heat = px.imshow(piv, text_auto=".0f", aspect="auto", zmin=-100, zmax=100,
                     color_continuous_scale=[RED, "#F4F1EA", GREEN])
    heat.update_coloraxes(showscale=False)
    heat.update_yaxes(title="")
    show(a, style(heat, "Which city and time slot loses money? Margin per order, ₹"))

    nb = base[(base.hour_band == NIGHT) & (base.status == "DELIVERED")]
    if len(nb):
        sn = nb.drop_duplicates(["store_id", "d"]).groupby("city").size()            # store-nights
        actual = nb.groupby("city").size() / sn                                       # all night orders, both groups
        ctrl = nb[nb.grp == "control"]; users = assigned.groupby(["city", "grp"]).users.sum().unstack()
        projected = ctrl.groupby("city").size() / users["control"] * users.sum(axis=1) / sn   # if every user paid ₹25
        be = 2300 / (ctrl.cm + ctrl.store_cost).groupby(ctrl.city).mean()
        fig = go.Figure()
        fig.add_bar(x=actual.index, y=actual.values, name="Actual (half had free delivery)", marker_color="#E3C79A")
        fig.add_bar(x=projected.index, y=projected.values, name="Projected, all pay ₹25", marker_color=AMBER,
                    text=[f"{v:.0f}" for v in projected], textposition="inside", insidetextanchor="start")
        fig.add_scatter(x=be.index, y=be.values, mode="markers", name="Break-even at ₹25",
                        marker=dict(symbol="line-ew", size=52, line=dict(width=3, color=INK)))
        fig.update_layout(barmode="group")
        show(b, style(fig, "Is there enough night demand? Orders per store-night"))
        b.caption("Compare the dark bar with the break-even line. Actual volume includes free-delivery orders and flatters every city. "
                  "City and week filters apply.")
    else:
        b.info("No night orders in the selected weeks.")

    a, b = st.columns(2)
    colours = dict(zip(BANDS, [AMBER, "#5B7F70", "#86A093", GREY, "#4A524D"]))
    w = summary(["week", "hour_band"])
    show(a, style(px.line(w, x="week", y="margin_per_order", color="hour_band", markers=True,
         color_discrete_map=colours, labels={"margin_per_order": "₹ per order"}), "Is night margin improving? By week"))
    show(b, style(px.bar(w, x="week", y="orders", color="hour_band", color_discrete_map=colours),
         "Did night orders add to the day? Orders by week"))

with exp_tab:
    st.subheader("Free night delivery against a ₹25 night fee")
    users = assigned[assigned.city.isin(cities)].groupby("grp").users.sum()
    nb = base[(base.hour_band == NIGHT) & (base.status == "DELIVERED")]
    if len(nb):
        e = (nb.assign(var=nb.cm + nb.store_cost).groupby(["week", "grp"])
             .agg(orders=("order_id", "size"), margin=("var", "sum")).reset_index())
        e["orders"] = e.orders / e.grp.map(users)
        e["margin"] = e.margin / e.grp.map(users)
        for col, ax, title in [("orders", "orders per user", "Night orders per assigned user"),
                               ("margin", "₹ per user", "Night margin per assigned user, before store cost")]:
            fig = px.line(e, x="week", y=col, color="grp", markers=True, labels={col: ax},
                          color_discrete_map={"control": INK, "free_delivery": AMBER})
            fig.update_yaxes(rangemode="tozero")
            show(st.columns(1)[0], style(fig, title, 280))
    else:
        st.info("The test ran in weeks 9 to 16.")
    st.markdown("**Measured effect, all assigned users, 8 weeks** (fixed; filters do not apply)")
    names = {"night_conv": "Night conversion", "night_orders": "Night orders per user", "night_cm": "Night margin per user, ₹",
             "day_orders": "Day orders per user", "all_orders": "All orders per user", "all_cm": "Total margin per user, ₹"}
    rows = [{"Metric": v, "Control (raw)": R["effects"][k]["raw_control"], "Free (raw)": R["effects"][k]["raw_free"],
             "Adjusted difference": R["effects"][k]["diff"], "95% CI low": R["effects"][k]["lo"],
             "95% CI high": R["effects"][k]["hi"], "p": R["effects"][k]["p"]} for k, v in names.items()]
    st.dataframe(pd.DataFrame(rows).style.format("{:.3f}", subset=pd.IndexSlice[:, "Control (raw)":"95% CI high"])
                 .format(lambda p: "<0.001" if p < 0.001 else f"{p:.3f}", subset=["p"]),
                 hide_index=True, width="stretch")
    st.caption("Adjusted difference uses pre-launch behaviour as a covariate (CUPED) for orders and margin. "
               f"The night-order lift in weeks 13–16 was {R['late_lift']['lift']:.1%} "
               f"(95% CI {R['late_lift']['lo']:.1%} to {R['late_lift']['hi']:.1%}).")

with store_tab:
    st.subheader("City, then store, then order")
    table(summary("city"))
    city = st.selectbox("City", sorted(d.city.unique()))
    stores = summary("store_id", d[d.city == city]).sort_values("total_margin")
    table(stores)
    store = st.selectbox("Store", stores.store_id.tolist(), help="Listed from lowest total margin to highest")
    cols = ["order_id", "d", "hr", "hour_band", "grp", "gmv", "refund", "discount", "delivery_fee",
            "rider_cost", "packaging_cost", "store_cost", "cm"]
    orders = d[d.store_id == store].sort_values(["d", "hr"], ascending=False)[cols]
    st.caption(f"Latest 500 of {len(orders):,} orders. The download holds all of them.")
    st.dataframe(orders.head(500), hide_index=True, width="stretch", column_config=LABELS)
    st.download_button("Download CSV", orders.to_csv(index=False), f"{store}_orders.csv", "text/csv")

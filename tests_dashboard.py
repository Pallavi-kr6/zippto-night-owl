"""python tests_dashboard.py : runs the dashboard headless under several filter states.
Every KPI is compared with an independent rebuild from the raw CSVs (rawcheck.py)."""
import base64, json, re
import numpy as np
from pathlib import Path
from streamlit.testing.v1 import AppTest
import rawcheck

ROOT = Path(__file__).resolve().parent; APP = str(ROOT / "app.py")
R = json.loads((ROOT / "results.json").read_text())
RAW, _, _ = rawcheck.build()
NIGHT = "1 Night 00-04"

def shown(at):
    html = next(h.value for h in at.get("html") if "class='kpi'" in h.value)
    return dict(zip(["orders", "gmv", "aov", "margin", "repeat", "on_time"],
                    re.findall(r"<b[^>]*>([^<]+)</b>", html)))

def chart(at, title_part):
    """Return {trace name: (x, y)} for the plotly chart whose title contains title_part."""
    dec = lambda a: a if isinstance(a, list) else np.frombuffer(base64.b64decode(a["bdata"]), dtype=a["dtype"]).tolist()
    for pc in at.get("plotly_chart"):
        spec = json.loads(pc.proto.spec)
        if title_part in spec["layout"].get("title", {}).get("text", ""):
            return {t["name"]: (dec(t["x"]), dec(t["y"])) for t in spec["data"]}

def expected(k):
    return dict(orders=f"{k['orders']:,}", gmv=f"₹{k['gmv']/1e7:.2f} Cr", aov=f"₹{k['aov']:.0f}",
                margin=f"{'−' if k['margin'] < 0 else ''}₹{abs(k['margin']):.1f}",
                repeat=f"{k['repeat']:.1%}", on_time=f"{k['on_time']:.1%}")

def run(label, city=(), band=(), grp=(), weeks=(9, 16), headline=None):
    at = AppTest.from_file(APP, default_timeout=180).run()
    for i, sel in enumerate([city, band, grp]):
        at.sidebar.multiselect[i].set_value(list(sel))
    at.sidebar.slider[0].set_value(weeks); at.run()
    notes, ok = [], not at.exception
    empty = any("No delivered orders" in i.value for i in at.info)
    if not empty and ok:
        want = expected(rawcheck.kpis(RAW, city, band, grp, weeks)); got = shown(at)
        bad = {k: (got[k], want[k]) for k in want if got[k] != want[k]}
        ok &= not bad; notes.append("KPIs match raw rebuild" if not bad else f"KPI mismatch {bad}")
    if headline:  # default view only: chart values and recommendation must equal the report
        d = chart(at, "enough night demand")
        for name, key in [("Actual (half had free delivery)", "actual_orders_per_store_night"),
                          ("Projected, all pay ₹25", "fee_orders_per_store_night"), ("Break-even at ₹25", "breakeven")]:
            x, y = d[name]; got = dict(zip(x, y))
            bad = [c["city"] for c in R["city"] if abs(got[c["city"]] - c[key]) > 0.005]
            ok &= not bad; notes.append(f"demand chart '{name}' matches report" if not bad else f"chart mismatch {name}: {bad}")
        rec = " ".join(m.value for m in at.markdown if "Recommendation in the report" in m.value)
        ok &= all(f"{c['city']}: {c['action'][0].lower() + c['action'][1:]}" in rec for c in R["city"]); notes.append("recommendation matches report")
    if headline:
        ok &= any(headline in m.value for m in at.markdown); notes.append("headline matches results.json")
    print("PASS" if ok else f"FAIL {list(at.exception)}", label, "|", "; ".join(notes + (["empty state shown"] if empty else [])))
    return ok

headline = f"₹{abs(R['night']['cm']):.1f} each, ₹{abs(R['night']['total_cm'])/1e5:.2f} lakh"
results = [
    run("default view", headline=headline),
    run("night only", band=[NIGHT]),
    run("day band only", band=["2 Morning 06-12"]),
    run("Gurugram, control group", city=["Gurugram"], grp=["control"]),
    run("Mumbai + Bengaluru, free delivery, weeks 10-12", city=["Mumbai", "Bengaluru"], grp=["free_delivery"], weeks=(10, 12)),
    run("evening band, Hyderabad, week 16", city=["Hyderabad"], band=["4 Evening 17-22"], weeks=(16, 16)),
    run("pre-launch weeks 1-8", weeks=(1, 8)),
    run("night before launch (empty state)", band=[NIGHT], weeks=(1, 8)),
]
raise SystemExit(0 if all(results) else 1)

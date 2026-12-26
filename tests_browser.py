"""python tests_browser.py : real-browser test of the CSV export and page errors (needs: pip install -r requirements-dev.txt; playwright install chromium)."""
import csv, io, subprocess, sys, time, urllib.request
from pathlib import Path
import pandas as pd
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parent; PORT = "8597"
srv = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "app.py", "--server.headless", "true", "--server.port", PORT],
                       cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
ok = True
try:
    for _ in range(60):
        try: urllib.request.urlopen(f"http://localhost:{PORT}/_stcore/health"); break
        except Exception: time.sleep(1)
    with sync_playwright() as pw:
        b = pw.chromium.launch(); page = b.new_page(accept_downloads=True, viewport={"width": 1440, "height": 1500}); errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(f"http://localhost:{PORT}"); page.wait_for_selector(".js-plotly-plot", timeout=90000)
        page.get_by_role("tab", name="Stores and orders").click(); time.sleep(3)
        with page.expect_download() as dl:
            page.get_by_role("button", name="Download CSV").click()
        name = dl.value.suggested_filename; text = Path(dl.value.path()).read_text()
        got = pd.read_csv(io.StringIO(text))
        # the default selection is the first city, then the lowest-margin store in it
        f = pd.read_parquet(ROOT / "dashboard_data/fact.parquet")
        d = f[(f.status == "DELIVERED") & (f.week >= 9)]
        city = sorted(d.city.unique())[0]
        store = d[d.city == city].groupby("store_id").cm.sum().sort_values().index[0]
        want = d[d.store_id == store]
        checks = {"file name": name == f"{store}_orders.csv", "row count": len(got) == len(want),
                  "margin total": abs(got.cm.sum() - want.cm.sum()) < 0.01, "gmv total": abs(got.gmv.sum() - want.gmv.sum()) < 0.01,
                  "no page errors": not errors}
        for k, v in checks.items():
            print("PASS" if v else "FAIL", "CSV export:", k); ok &= v
        print(f"      {name}: {len(got):,} rows")
        b.close()
finally:
    srv.terminate()
sys.exit(0 if ok else 1)

"""python make_screenshots.py : captures the dashboard into docs/screenshots/ (needs requirements-dev.txt and `playwright install chromium`)."""
import subprocess, sys, time, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parent; OUT = ROOT / "docs/screenshots"; PORT = "8599"
srv = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "app.py", "--server.headless", "true", "--server.port", PORT],
                       cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
def ready(pg):
    pg.goto(f"http://localhost:{PORT}"); pg.wait_for_selector(".js-plotly-plot", timeout=90000); time.sleep(5)
try:
    for _ in range(60):
        try: urllib.request.urlopen(f"http://localhost:{PORT}/_stcore/health"); break
        except Exception: time.sleep(1)
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1440, "height": 1900}); ready(pg)
        pg.screenshot(path=OUT / "01_margin.png")
        pg.get_by_text("Basis for the recommendation").click(); time.sleep(2)
        pg.screenshot(path=OUT / "04_recommendation.png", clip={"x": 244, "y": 0, "width": 1196, "height": 720})
        pg.get_by_role("tab", name="Free-delivery test").click(); time.sleep(5); pg.set_viewport_size({"width": 1440, "height": 1500}); time.sleep(3)
        pg.screenshot(path=OUT / "02_experiment.png")
        pg.get_by_role("tab", name="Stores and orders").click(); time.sleep(5); pg.screenshot(path=OUT / "03_stores.png")
        # tighter crop used in the report
        rp = b.new_page(viewport={"width": 1440, "height": 1500}, device_scale_factor=2); ready(rp)
        bb = rp.locator(".block-container").bounding_box()
        rp.screenshot(path=OUT / "report_overview.png", clip={"x": bb["x"] + 8, "y": 190, "width": bb["width"] - 16, "height": 1085})
        # narrow screen
        mp = b.new_page(viewport={"width": 390, "height": 900}, device_scale_factor=2); ready(mp)
        mp.screenshot(path=OUT / "05_narrow_screen.png"); b.close()
finally:
    srv.terminate()

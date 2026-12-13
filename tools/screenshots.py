"""Capture dashboard screenshots for the report.

Start the app first (streamlit run app.py), then: python tools/screenshots.py [base-url]
Needs Playwright and a Chromium browser (pip install playwright && playwright install chromium).
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8501"
OUT = Path(__file__).resolve().parent.parent / "coursework" / "figures" / "screenshots"
VIEWS = {  # name: (path, viewport height)
    "overview": ("", 1500),
    "evidence-palmyra-c1": ("evidence?bid=palmyra&requirement=C1", 1350),
    "compare": ("compare", 1500),
    "clarifications": ("clarifications", 1200),
    "cross-check": ("cross-check", 1000),
    "knowledge-graph": ("knowledge-graph", 1100),
    "briefing": ("briefing", 1300),
    "evaluation": ("evaluation", 1500),
    "documents": ("documents", 900),
}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(**({"executable_path": sys.argv[2]} if len(sys.argv) > 2 else {}))
        page = browser.new_page(viewport={"width": 1400, "height": 900}, device_scale_factor=1.5)
        for name, (path, height) in VIEWS.items():
            page.set_viewport_size({"width": 1400, "height": height})
            page.goto(f"{BASE}/{path}", wait_until="networkidle")
            page.wait_for_timeout(5000)
            page.screenshot(path=str(OUT / f"{name}.png"))
            print("saved", name)
        browser.close()


if __name__ == "__main__":
    main()

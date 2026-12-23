"""Optional browser checks. Run from a clean copy with Playwright installed."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as folder, sync_playwright() as api:
    browser = api.chromium.launch(executable_path=os.getenv("DEMO_BROWSER"))
    tab = browser.new_page(viewport={"width": 1380, "height": 960})
    tab.goto((root / "reports/index.html").as_uri())
    tab.screenshot(path="overview.png", full_page=True)
    for name, count in [("Case queue", 53), ("Batch coverage", 172), ("Reports", 7), ("Delivery log", 4)]:
        tab.get_by_role("button", name=name, exact=True).click()
        assert tab.locator("tbody tr").count() == count
    tab.get_by_text("Review performance", exact=True).click()
    assert tab.locator("[data-review]").count() == 23
    tab.screenshot(path="performance.png")
    tab.locator("[data-review]").first.click()
    assert tab.locator("dialog").is_visible()
    tab.get_by_text("Close", exact=True).click()
    tab.set_viewport_size({"width": 390, "height": 820})
    tab.locator("nav button").first.click()
    assert tab.evaluate("document.documentElement.scrollWidth") <= 390
    tab.set_viewport_size({"width": 1380, "height": 960})
    target = Path(folder) / "test session"
    shutil.copytree(root, target, ignore=shutil.ignore_patterns("work", ".git", ".venv"))
    process = subprocess.Popen([sys.executable, "run.py", "--serve", "--no-browser"],
                               cwd=target, stdout=subprocess.PIPE, text=True)
    try:
        tab.goto(process.stdout.readline().split()[1])
        tab.get_by_text("Case queue", exact=True).click()
        tab.get_by_text("IN-20261221-1-001", exact=True).click()
        for n, action in enumerate(["Assign", "Escalate", "Confirm", "Resolve", "Reopen", "Dismiss"], 2):
            tab.select_option("#act", action)
            tab.click("#save")
            tab.locator(".log").nth(n - 1).wait_for()
            assert action in tab.locator(".log").last.inner_text()
            if action == "Resolve":
                tab.screenshot(path="review.png")
    finally:
        process.terminate()
        process.wait()
        browser.close()

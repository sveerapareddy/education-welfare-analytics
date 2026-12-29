"""Check the two local dashboard servers and capture their initial views in CI."""

from pathlib import Path
import re
from time import monotonic
from urllib.parse import urlsplit

from playwright.sync_api import TimeoutError as PlaywrightTimeout, expect, sync_playwright

SITE = Path("outputs/site")
STATIC = "http://127.0.0.1:8000/"
STREAMLIT = "http://127.0.0.1:8501/"


def dashboard(page):
    """Streamlit can mount the dashboard in the main document or an iframe."""
    deadline = monotonic() + 30
    while monotonic() < deadline:
        for frame in page.frames:
            atlas = frame.locator("#atlas")
            try:
                atlas.locator("h1").wait_for(state="visible", timeout=500)
                return atlas
            except PlaywrightTimeout:
                continue
    raise AssertionError("Dashboard did not render within 30 seconds")


def check_width(atlas):
    overflow = atlas.evaluate("""root => Math.max(
        root.scrollWidth - root.clientWidth,
        root.ownerDocument.documentElement.scrollWidth - root.ownerDocument.documentElement.clientWidth
    )""")
    assert overflow <= 1, f"Dashboard overflows horizontally by {overflow}px"


def check(browser, url, filename, width, height):
    page = browser.new_page(viewport={"width": width, "height": height}, reduced_motion="reduce")
    page.route("**/*", lambda route: route.continue_()
               if urlsplit(route.request.url).hostname == "127.0.0.1" else route.abort())
    try:
        page.goto(url, wait_until="domcontentloaded")
        atlas = dashboard(page)
        expect(atlas.locator("h1")).to_contain_text(
            re.compile(r"Education\s*&\s*public\s+welfare", re.I), use_inner_text=True
        )
        check_width(atlas)
        page.screenshot(path=SITE / filename, full_page=True, animations="disabled")

        atlas.locator("button[data-key='mobile']:visible").first.click()
        atlas.locator("button[data-view='change']:visible").first.click()
        expect(atlas).to_contain_text("7.3", use_inner_text=True)
        check_width(atlas)

        atlas.locator("button[data-view='compare']:visible").first.click()
        atlas.locator("button[data-key='coverage']:visible").first.click()
        expect(atlas).to_contain_text("91.9", use_inner_text=True)
        check_width(atlas)

        atlas.locator("button[data-view='overview']:visible").first.click()
        expect(atlas.locator("button[data-key='mobile']:visible").first).to_be_visible()
        check_width(atlas)
        print(f"Passed {url} at {width}px, saved {filename}")
    except Exception:
        page.screenshot(path=SITE.parent / f"failure-{filename}", full_page=True, timeout=5000)
        raise
    finally:
        page.close()


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            check(browser, STATIC, "dashboard.png", 1440, 1050)
            check(browser, STATIC, "mobile.png", 390, 844)
            check(browser, STREAMLIT, "streamlit.png", 1440, 1050)
        finally:
            browser.close()

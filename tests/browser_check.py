"""Check the two local dashboard servers and capture their initial views in CI."""

import csv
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


def read_download(page, button):
    """Inspect the actual file a reader receives, including quoted CSV fields."""
    with page.expect_download(timeout=12000) as event:
        button.click()
    file = event.value
    assert file.suggested_filename.endswith(".csv")
    with file.path().open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def check_exports(page, atlas):
    download = atlas.locator("#csv")
    current = read_download(page, download)
    assert len(current) == 6
    assert current[0]["Urban_percent"] == "76.7"
    assert current[0]["difference_pp"] == "19.2"
    assert current[0]["first_source"].endswith("#page=33")

    atlas.locator("#period").select_option("NFHS-5")
    earlier = read_download(page, download)
    assert len(earlier) == 5 and earlier[0]["difference_pp"] == "26.5"
    assert all(row["indicator"] != "Health coverage" for row in earlier)
    atlas.locator("#period").select_option("NFHS-6")

    atlas.locator("[data-view=change]").click()
    trends = read_download(page, download)
    assert len(trends) == 5 and trends[0]["difference_pp"] == "-7.3"
    assert trends[0]["first_source"].endswith("#page=19")

    atlas.locator("[data-view=compare]").click()
    atlas.locator("#area").select_option("rural")
    comparisons = read_download(page, download)
    assert len(comparisons) == 6
    health = next(r for r in comparisons if r["indicator"] == "Health coverage")
    assert (health["AP_percent"], health["India_percent"], health["difference_pp"]) == (
        "95.1", "62.0", "33.1"
    )
    atlas.locator("#openMethods").click()
    expect(atlas.locator("#tableRows tr")).to_have_count(17)


def check_explorer(page):
    page.get_by_text("Explore the underlying SQL results", exact=True).first.click()
    expect(page.locator("pre").filter(has_text="survey_gaps").first).to_be_visible(timeout=10000)
    result = read_download(page, page.get_by_text("Download SQL results", exact=True).first)
    assert len(result) == 10
    bank = next(r for r in result if r["survey"] == "NFHS-6" and r["measure"] == "banking")
    assert float(bank["gap"]) == -1.3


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
        check_exports(page, atlas)
        if url == STREAMLIT:
            check_explorer(page)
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

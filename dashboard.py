"""Prepare the reviewed data for both Streamlit and the offline dashboard."""
import argparse
from contextlib import closing
import json
from pathlib import Path

import pandas as pd

from analytics import ROOT, CORE, build_database, records

BENCHMARKS = ROOT / "data" / "nfhs6_benchmarks.csv"
TEMPLATE = ROOT / "dashboard.html"
AP = "Andhra Pradesh"
# Indicator row numbers and pages in the two specific PDFs in docs/sources.md.
REFS = {
    "NFHS-5": {"attendance": (1, 16), "schooling": (16, 16), "internet": (18, 16),
               "mobile": (123, 19), "banking": (122, 19)},
    "NFHS-6": {"attendance": (9, 31), "schooling": (12, 31), "internet": (14, 31),
               "mobile": (93, 33), "banking": (92, 33), "coverage": (7, 31)},
}
SOURCES = {
    "NFHS-5": "https://www.nhm.gov.in/uhc-day/Session%202/NFHS-5%20State%20Factsheet%20Compendium_Phase-I%20%281%29.pdf",
    "NFHS-6": "https://nhm.gov.in/New-Update-2025-26/NFHS-6-factsheet.pdf",
}


def check_source(row):
    """Disallow mismatched rows, pages and undocumented measures."""
    indicator, page = REFS[row["survey"]][row["measure"]]
    if row["geography"] == "India":
        page -= 5
    if (row["indicator_number"], row["pdf_page"]) != (indicator, page):
        raise ValueError(f"Review the citation for {row['measure']} in {row['survey']}.")


def read_benchmarks(path=BENCHMARKS):
    """Keep current-only series out of the paired trend table."""
    frame = pd.read_csv(path, dtype=str, keep_default_na=False)
    columns = ["geography", "measure", "urban", "rural", "total", "indicator_number", "pdf_page"]
    if list(frame.columns) != columns or not isinstance(frame.index, pd.RangeIndex):
        raise ValueError("Unexpected columns in the benchmark file.")
    expected = {("India", key) for key in CORE | {"coverage"}} | {(AP, "coverage")}
    keys = set(zip(frame.geography, frame.measure))
    if len(frame) != len(expected) or keys != expected:
        raise ValueError("Missing, duplicate or unrecognized benchmark.")
    for col in ["urban", "rural", "total"]:
        if not frame[col].str.fullmatch(r"[0-9]{1,3}\.[0-9]").all():
            raise ValueError("Missing, flagged or malformed benchmark percentage.")
        frame[col] = frame[col].astype(float)
        if not frame[col].between(0, 100).all():
            raise ValueError("Benchmark percentage is out of bounds.")
    for col in ["indicator_number", "pdf_page"]:
        if not frame[col].str.fullmatch(r"[1-9][0-9]{0,3}").all():
            raise ValueError("Invalid source location.")
        frame[col] = frame[col].astype(int)
    areas = frame[["urban", "rural"]]
    if not frame.total.between(areas.min(axis=1), areas.max(axis=1)).all():
        raise ValueError("Benchmark total falls outside the area estimates.")
    frame["gap"] = (frame.urban - frame.rural).round(1)
    frame["survey"] = "NFHS-6"
    return frame.to_dict("records")


def load_report():
    with closing(build_database()) as conn:
        state = [dict(row, geography=AP) for row in records(conn)]
        shifts = pd.read_sql_query("SELECT * FROM gap_changes ORDER BY measure", conn)
        changes = pd.read_sql_query("SELECT * FROM area_changes ORDER BY measure, area", conn)
    if set(shifts.measure) != CORE:
        raise ValueError("Unexpected measure. Review the data dictionary before release.")
    rows = state + read_benchmarks()
    for row in rows:
        check_source(row)
    return {"rows": rows, "gaps": shifts.to_dict("records"),
            "changes": changes.to_dict("records"), "sources": SOURCES}


def render(report):
    # Inputs are reviewed, typed aggregates. Prevent any string from closing the script.
    body = TEMPLATE.read_text(encoding="utf-8")
    payload = json.dumps(report, allow_nan=False, separators=(",", ":")).replace("<", r"\u003c")
    if body.count("__NFHS_PAYLOAD__") != 1:
        raise ValueError("The dashboard requires exactly one data placeholder.")
    return body.replace("__NFHS_PAYLOAD__", payload)


def export_site(folder):
    folder = Path(folder)
    page = render(load_report())
    folder.mkdir(parents=True, exist_ok=True)
    head = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="Explore schooling, connectivity, banking and health coverage in Andhra Pradesh using NFHS-5 and NFHS-6.">
<title>Education &amp; public welfare · Andhra Pradesh</title>
<style>body{margin:0;background:#f8f8f3}</style></head><body>
<noscript>Enable JavaScript to explore the dashboard or read the
<a href="https://github.com/sveerapareddy/education-welfare-analytics/blob/main/docs/analysis.md">analysis</a>.</noscript>
"""
    (folder / "index.html").write_text(head + page + "</body></html>\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "outputs" / "site")
    args = parser.parse_args()
    export_site(args.out)
    print(f"Dashboard written to {args.out / 'index.html'}")

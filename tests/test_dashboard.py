"""Regression checks that connect the statistical report to the published tables."""
from pathlib import Path
import json
from tempfile import TemporaryDirectory
import unittest

import pandas as pd

from dashboard import AP, BENCHMARKS, export_site, load_report, read_benchmarks, render


class DashboardTests(unittest.TestCase):
    def test_snapshot_coverage_cannot_enter_the_trend(self):
        report = load_report()
        self.assertEqual(len(report["rows"]), 17)
        self.assertEqual(len(report["changes"]), 15)
        self.assertEqual(len(report["gaps"]), 5)
        self.assertNotIn("coverage", {r["measure"] for r in report["gaps"]})
        covered = {r["geography"]: r["total"] for r in report["rows"]
                   if r["measure"] == "coverage"}
        self.assertEqual(covered, {AP: 91.9, "India": 60.2})

    def test_original_totals_match_later_reference_column(self):
        earlier = {r["measure"]: r["total"] for r in load_report()["rows"]
                   if r["survey"] == "NFHS-5"}
        self.assertEqual(earlier, {"attendance": 65.6, "schooling": 39.6, "internet": 21.0,
                                   "mobile": 48.9, "banking": 81.8})

    def test_main_finding_and_four_indicator_summary(self):
        report = load_report()
        women = [r for r in report["gaps"] if r["measure"] != "attendance"]
        for key, expected in (("gap_5", 17.25), ("gap_6", 13.35)):
            self.assertAlmostEqual(sum(abs(r[key]) for r in women) / len(women), expected)
        largest = max(report["gaps"], key=lambda r: abs(r["gap_6"]))
        self.assertEqual((largest["measure"], largest["gap_6"]), ("mobile", 19.2))

    def test_bad_benchmarks_stop_the_build(self):
        frame = pd.read_csv(BENCHMARKS, dtype=str)
        with TemporaryDirectory() as folder:
            path = Path(folder) / "bad.csv"
            for field, wrong in [("urban", "*"), ("rural", "101.0"), ("total", "0.0"),
                                 ("measure", "coverage"), ("geography", "unknown")]:
                broken = frame.copy()
                broken.loc[0, field] = wrong
                broken.to_csv(path, index=False)
                with self.subTest(field=field), self.assertRaises(ValueError):
                    read_benchmarks(path)

    def test_static_output_contains_the_verified_data(self):
        with TemporaryDirectory() as folder:
            export_site(folder)
            html = (Path(folder) / "index.html").read_text(encoding="utf-8")
            self.assertNotIn("__NFHS_PAYLOAD__", html)
            payload = html.split("const data = ", 1)[1].split(";\n", 1)[0]
            self.assertEqual(json.loads(payload), load_report())
            self.assertNotIn("<script src=", html)
            self.assertNotIn("</script><script>", render({"test": "</script><script>"}))


if __name__ == "__main__":
    unittest.main()

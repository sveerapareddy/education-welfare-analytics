"""Exercise the public data contract, SQL comparisons and repeatable builds."""

from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

import pandas as pd

from analytics import CORE, DEFAULT_PATH, build_database, records


class AnalyticsTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.raw = pd.read_csv(DEFAULT_PATH, dtype=str)

    def save(self, data):
        path = self.folder / "test.csv"
        data.to_csv(path, index=False)
        return path

    def test_complete_grid_and_exact_signed_gaps(self):
        with closing(build_database()) as db:
            rows = records(db)
            self.assertEqual(len(rows), len(self.raw) // 3)
            self.assertTrue(CORE <= {row["measure"] for row in rows})
            for row in rows:
                self.assertAlmostEqual(row["urban"] - row["rural"], row["gap"])
            self.assertIn({
                "survey": "NFHS-6", "measure": "schooling", "urban": 60.0, "rural": 42.5,
                "total": 48.4, "gap": 17.5, "indicator_number": 12, "pdf_page": 31,
            }, rows)
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone(), ("ok",))
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_area_changes_and_gap_reversal(self):
        with closing(build_database()) as db:
            self.assertEqual(db.execute("""
                SELECT change_pp FROM area_changes
                WHERE measure = 'internet' AND area = 'Rural'
            """).fetchone(), (42.9,))
            self.assertEqual(db.execute("""
                SELECT leader_5, leader_6, signed_change_pp, absolute_change_pp, trend
                FROM gap_changes WHERE measure = 'banking'
            """).fetchone(), ("Urban", "Rural", -8.4, -5.8, "Narrowed"))
            self.assertEqual(db.execute("""
                SELECT trend, absolute_change_pp FROM gap_changes WHERE measure = 'schooling'
            """).fetchone(), ("Widened", 0.6))

    def test_whitespace_case_and_order_are_normalized(self):
        shuffled = self.raw.sample(frac=1, random_state=7)
        shuffled["area"] = " " + shuffled["area"].str.upper() + " "
        with closing(build_database()) as original, closing(build_database(self.save(shuffled))) as db:
            self.assertEqual(records(original), records(db))

    def test_reject_partial_grid_and_duplicate_rows(self):
        for data, error in [
            (self.raw.iloc[1:], "Missing survey"),
            (self.raw[self.raw.measure != "banking"], "Missing survey"),
            (self.raw[self.raw.measure != "attendance"], "Missing survey"),
            (self.raw[self.raw.measure != "mobile"], "Missing survey"),
            (pd.concat([self.raw, self.raw.iloc[[0]]]), "Duplicate observation"),
        ]:
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                build_database(self.save(data))

    def test_reject_missing_flagged_and_mislabeled_estimates(self):
        for column, value, reason in [
            ("area", "Metro", "Unknown area"),
            ("survey", "NFHS-4", "Unknown survey"),
            ("state", "India", "Unknown state"),
            ("percent", "", "Missing value"),
            ("percent", "*", "Invalid percent"),
            ("percent", "(38.2)", "Invalid percent"),
            ("percent", "42.55", "Invalid percent"),
            ("percent", "100.1", "outside"),
            ("pdf_page", "0", "positive integer"),
            ("indicator_number", "999", "differs across areas"),
        ]:
            changed = self.raw.copy()
            changed.loc[0, column] = value
            with self.subTest(column=column, value=value), self.assertRaisesRegex(ValueError, reason):
                build_database(self.save(changed))

    def test_reject_impossible_state_total_before_writing(self):
        changed = self.raw.copy()
        changed.loc[changed.area == "Total", "percent"] = "100.0"
        target = self.folder / "invalid.sqlite"
        with self.assertRaisesRegex(ValueError, "State total"):
            build_database(self.save(changed), target)
        self.assertFalse(target.exists())

    def test_sql_constraints_protect_loaded_data(self):
        with closing(build_database()) as db:
            for query in [
                "UPDATE estimates SET tenths = 1001",
                "UPDATE estimates SET measure = 'unmatched'",
                "INSERT INTO estimates SELECT * FROM estimates",
            ]:
                with self.subTest(query=query), self.assertRaises(sqlite3.IntegrityError):
                    db.execute(query)

    def test_same_snapshot_reopens_and_unrelated_file_survives(self):
        target = self.folder / "output" / "sample.sqlite"
        with closing(build_database(db_path=target)) as first:
            expected = records(first)
        with closing(build_database(db_path=target)) as second:
            self.assertEqual(records(second), expected)
        other = self.folder / "existing.sqlite"
        other.write_bytes(b"Unrelated contents")
        with self.assertRaises(FileExistsError):
            build_database(db_path=other)
        self.assertEqual(other.read_bytes(), b"Unrelated contents")


if __name__ == "__main__":
    unittest.main()

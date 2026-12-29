"""Validate the public Andhra Pradesh extract and build the SQLite analysis."""

import argparse
import csv
import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
DEFAULT_PATH = ROOT / "data" / "andhra_pradesh_nfhs.csv"
SQL_PATH = ROOT / "sql" / "analysis.sql"
ROUNDS = ("NFHS-5", "NFHS-6")
AREAS = ("Urban", "Rural", "Total")
CORE = {"schooling", "internet", "banking", "mobile", "attendance"}
SOURCE = ["survey", "measure", "state", "indicator_number", "pdf_page"]
KEY = ["survey", "measure", "area"]


def clean_extract(csv_path=DEFAULT_PATH) -> pd.DataFrame:
    """Normalize labels, reject ambiguous cells, and check the complete survey grid."""
    # Strict CSV parsing avoids implicit index columns and skipped malformed rows.
    with Path(csv_path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        columns = [name.strip() for name in next(reader, [])]
        if sorted(columns) != sorted(SOURCE + ["area", "percent"]):
            raise ValueError("Expected the seven published extract columns exactly once.")
        rows = []
        for row in reader:
            if len(row) != len(columns):
                raise ValueError(f"Wrong field count on CSV line {reader.line_num}.")
            rows.append([cell.strip() for cell in row])
    if not rows:
        raise ValueError("The extract contains no observations.")
    data = pd.DataFrame(rows, columns=columns)
    for column in columns:
        if data[column].eq("").any():
            raise ValueError(f"Missing value in {column}.")
    data["state"] = data["state"].str.title()
    data["survey"] = data["survey"].str.upper()
    data["area"] = data["area"].str.title()
    data["measure"] = data["measure"].str.lower()
    for col, allowed in [("state", ["Andhra Pradesh"]), ("survey", ROUNDS), ("area", AREAS)]:
        unknown = set(data[col]).difference(allowed)
        if unknown:
            raise ValueError(f"Unknown {col} labels: {sorted(unknown)}")
    if not data["measure"].str.fullmatch(r"[a-z][a-z0-9_]*").all():
        raise ValueError("Invalid measure name. Use letters, numbers and underscores.")

    for col in ["indicator_number", "pdf_page"]:
        if not data[col].str.fullmatch(r"[1-9][0-9]{0,8}").all():
            raise ValueError(f"Expected a positive integer in {col}.")
        data[col] = data[col].astype(int)
    if not data["percent"].str.fullmatch(r"[0-9]{1,3}(?:\.[0-9])?").all():
        raise ValueError("Invalid percent. Check for flags, missing data or excess precision.")
    data["tenths"] = (data.pop("percent").astype(float) * 10).round().astype(int)
    if not data["tenths"].between(0, 1000).all():
        raise ValueError("A percent is outside 0 to 100.")

    duplicates = data.duplicated(KEY)
    if duplicates.any():
        raise ValueError(f"Duplicate observation: {data.loc[duplicates, KEY].iloc[0].to_dict()}")
    expected = pd.MultiIndex.from_product([ROUNDS, sorted(CORE | set(data.measure)), AREAS])
    missing = expected.difference(pd.MultiIndex.from_frame(data[KEY]))
    if len(missing):
        raise ValueError(f"Missing survey, measure and area combinations: {missing.tolist()}")

    sources = data[SOURCE].drop_duplicates()
    if sources.duplicated(["survey", "measure"]).any():
        raise ValueError("Source page or indicator differs across areas of the same measure.")
    if sources.duplicated(["survey", "indicator_number"]).any():
        raise ValueError("Multiple measures point to the same indicator within a survey.")
    return data.sort_values(KEY).reset_index(drop=True)


def _save_snapshot(conn, path):
    """Allow identical reruns. Never overwrite a different database or unrelated file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    snapshot = conn.serialize()
    try:
        with path.open("xb") as output:
            output.write(snapshot)
    except FileExistsError:
        if (
            path.is_symlink() or not path.is_file()
            or path.stat().st_size != len(snapshot) or path.read_bytes() != snapshot
        ):
            raise FileExistsError(f"Choose a new --db path. Existing file differs: {path}") from None


def build_database(csv_path=DEFAULT_PATH, db_path=":memory:") -> sqlite3.Connection:
    """Return a validated database. The caller closes the returned connection."""
    data = clean_extract(csv_path)
    sources = data[SOURCE].drop_duplicates()
    conn = sqlite3.connect(":memory:")
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.executescript(SQL_PATH.read_text(encoding="utf-8"))
        with conn:
            conn.executemany("INSERT INTO sources VALUES (?, ?, ?, ?, ?)",
                             sources.itertuples(index=False, name=None))
            conn.executemany("INSERT INTO estimates VALUES (?, ?, ?, ?)",
                             data[KEY + ["tenths"]].itertuples(index=False, name=None))

        # Cross-check SQL results against the independent pandas reshape.
        wide = data.pivot(index=["survey", "measure"], columns="area", values="tenths")
        pairs = records(conn)
        if len(pairs) != len(wide):
            raise ValueError("Unmatched survey and measure pairs after loading.")
        for row in pairs:
            key = row["survey"], row["measure"]
            values = wide.loc[key]
            low, high = sorted([row["urban"], row["rural"]])
            if not low <= row["total"] <= high:
                raise ValueError(f"State total outside urban and rural bounds for {key}.")
            expected_gap = (values.Urban - values.Rural) / 10
            if row["gap"] != expected_gap or row["total"] != values.Total / 10:
                raise ValueError(f"SQL gap or statewide total disagrees with the extract for {key}.")

        if str(db_path) != ":memory:":
            _save_snapshot(conn, db_path)
            conn.close()
            conn = sqlite3.connect(db_path)
            conn.execute("PRAGMA foreign_keys = ON")
        return conn
    except Exception:
        conn.close()
        raise


def records(conn) -> list[dict]:
    """Return one dashboard row per survey and measure, with percentages in 0–100 units."""
    query = conn.execute("""
        SELECT survey, measure, urban, rural, total, gap, indicator_number, pdf_page
        FROM survey_gaps ORDER BY survey, measure
    """)
    names = [column[0] for column in query.description]
    return [dict(zip(names, row)) for row in query]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=DEFAULT_PATH)
    parser.add_argument("--db", default=":memory:", help="New SQLite file or :memory:")
    args = parser.parse_args()
    try:
        with closing(build_database(args.csv, args.db)) as conn:
            print(f"Validated {len(records(conn))} pairs in {args.db}")
            changes = pd.read_sql_query("SELECT * FROM gap_changes ORDER BY measure", conn)
            print(changes.to_string(index=False))
    except (OSError, ValueError, csv.Error, sqlite3.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

"""Streamlit entry point. Run with streamlit run app.py."""
import sqlite3
from contextlib import closing

import pandas as pd
import streamlit as st

from analytics import build_database
from dashboard import load_report, render

st.set_page_config(page_title="Education & public welfare | Andhra Pradesh", layout="wide")
try:
    report = load_report()
except (ValueError, OSError, sqlite3.Error) as exc:
    st.error(f"Data validation failed. Review the source files before release. {exc}")
    st.stop()

# Only repository-controlled code and validated data are rendered here.
# No URL parameters, user text or third-party scripts enter this component.
# The chart needs its own document so that the controls bind after the DOM loads.
st.iframe(
    '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
    '<style>body{margin:0}</style></head><body>' + render(report) + "</body></html>",
    height="content",
)

with st.expander("Explore the underlying SQL results"):
    views = {
        "Urban and rural estimates": "SELECT * FROM survey_gaps ORDER BY measure, survey",
        "Change by area": "SELECT * FROM area_changes ORDER BY measure, area",
        "Change in the size of the gap": "SELECT * FROM gap_changes ORDER BY measure",
    }
    selected = st.selectbox("Query", list(views))
    st.caption("Five matched Andhra Pradesh indicators. Health coverage has no eligible trend.")
    with closing(build_database()) as db:
        frame = pd.read_sql_query(views[selected], db)
    measures = st.multiselect("Filter indicators", sorted(frame.measure.unique()))
    if measures:
        frame = frame[frame.measure.isin(measures)]
    st.code(views[selected], language="sql")
    st.dataframe(frame, hide_index=True, width="stretch")
    st.download_button("Download SQL results", frame.to_csv(index=False),
                       file_name="andhra_pradesh_query.csv", mime="text/csv")

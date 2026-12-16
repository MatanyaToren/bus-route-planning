"""Entry point: uv run streamlit run src/transit/viewer/Overview.py"""

import polars as pl
import streamlit as st

from transit.config import operator_name
from transit.plots import MODE_LABEL
from transit.schemas import RideQuality
from transit.store import available_days
from transit.viewer.common import load, page

page(
    "Is the data good?",
    "A summary of each processed day. The pages on the left go from a single ride to the whole day. "
    "Buses are read only inside the study area, so `stops_timed` counts only stops there.",
    "a mode or operator whose figures are far from the others, or a day far from the other days.",
)

for day in reversed(available_days(RideQuality)):
    rides = load(RideQuality, day)
    st.subheader(f"{day:%A %d %B %Y}")
    summary = rides.group_by("mode", "operator_ref").agg(
        rides=pl.len(),
        with_timetable=pl.col("has_timetable").mean(),
        stops_timed=pl.col("stops_ok").sum() / pl.col("stops_planned").sum(),
        repeated_rows=pl.col("duplicate_rows").sum() / pl.col("raw_rows").sum(),
        median_gap_s=pl.col("median_gap_s").median(),
        rides_jumping_back=(pl.col("backward_jumps") > 0).mean(),
        median_offset_m=pl.col("median_abs_offset_m").median(),
    )
    shown = summary.sort("rides", descending=True).with_columns(
        pl.col("mode").replace(MODE_LABEL),
        operator=pl.col("operator_ref").map_elements(operator_name, return_dtype=pl.String),
    )
    percent = st.column_config.NumberColumn(format="percent")
    st.dataframe(
        shown.select("mode", "operator", pl.exclude("mode", "operator", "operator_ref")),
        hide_index=True,
        width="stretch",
        height="content",
        column_config={
            c: percent for c in ("with_timetable", "stops_timed", "repeated_rows", "rides_jumping_back")
        }
        | {c: st.column_config.NumberColumn(format="%.0f") for c in ("median_gap_s", "median_offset_m")},
    )

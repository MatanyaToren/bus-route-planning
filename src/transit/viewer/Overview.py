"""Entry point: uv run streamlit run src/transit/viewer/Overview.py"""

import polars as pl
import streamlit as st

from transit.config import operator_name
from transit.plots import MODE_LABEL
from transit.schemas import RideQuality
from transit.store import available_days
from transit.viewer.columns import headings
from transit.viewer.common import load, page

page(
    "Is the data good?",
    "A summary of each processed day. The pages on the left go from a single ride to the whole day. "
    "Point at a column heading, in any table, to see exactly what it means.",
    "a mode or operator whose figures are far from the others, or a day far from the other days.",
)

for day in reversed(available_days(RideQuality)):
    rides = load(RideQuality, day)
    st.subheader(f"{day:%A %d %B %Y}")
    summary = rides.group_by("mode", "operator_ref").agg(
        rides=pl.len(),
        with_timetable=pl.col("has_timetable").mean(),
        share_timed=pl.col("stops_timed").sum() / pl.col("stops_planned").sum(),
        median_report_gap_s=pl.col("median_report_gap_s").median(),
        share_off_route=pl.col("off_route_reports").sum() / (pl.col("off_route_reports") + pl.col("used_reports")).sum(),
        share_repeated=pl.col("repeated_rows").sum() / pl.col("raw_rows").sum(),
    )
    shown = summary.sort("rides", descending=True).select(
        pl.col("mode").replace(MODE_LABEL),
        pl.col("operator_ref").map_elements(operator_name, return_dtype=pl.String).alias("operator"),
        pl.exclude("mode", "operator_ref"),
    )
    st.dataframe(shown, hide_index=True, width="stretch", height="content", column_config=headings(shown))

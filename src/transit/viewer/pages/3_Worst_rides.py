import polars as pl
import streamlit as st

from transit.config import operator_name
from transit.schemas import RideQuality
from transit.viewer.common import load, page, pick_day, pick_modes, ride_table

page(
    "Worst rides",
    "The rides at the bottom of each quality measure. Choose the measure on the left.",
    "the same operator or line filling a list, or a kind of failure that cleaning does not handle.",
)
ORDER = {
    "Longest time between two reports": pl.col("max_report_gap_s"),
    "Most reports off the route": pl.col("off_route_reports"),
    "Fewest stops timed": 1 - pl.col("stops_timed") / pl.col("stops_planned"),
    "Most rows unusable": pl.col("unusable_rows") / pl.col("raw_rows"),
    "Line not in the timetable": (~pl.col("has_timetable")).cast(pl.Int8),
}
with st.sidebar:
    day = pick_day()
    modes = pick_modes()
    measure = st.radio("Worst by", list(ORDER))
    least = st.slider("Only rides with at least this many reports", 1, 60, 10)
rows = (
    load(RideQuality, day)
    .filter(pl.col("mode").is_in(modes), pl.col("used_reports") >= least)
    .filter(ORDER[measure].is_not_null() & (ORDER[measure] > 0))
    .sort(ORDER[measure], "ride_id", descending=[True, False])
    .head(200)
    .with_columns(operator=pl.col("operator_ref").map_elements(operator_name, return_dtype=pl.String))
)
EXPLAIN = {
    "Longest time between two reports": "The longest time from one report of the ride to its next. This is between reports, not between stops. "
    "A bus that leaves the study area and comes back also shows a long time here.",
    "Most reports off the route": "Reports over 50 m from the official route.",
    "Fewest stops timed": "Share of the ride's timetable stops that got a reliable time.",
    "Most rows unusable": "Rows removed for a wrong clock, bad coordinates, being far in time from the rest of the ride, or a line that is not in the timetable.",
    "Line not in the timetable": "These rides have no official route, so no stop can be timed.",
}
SHOWN = {
    "Longest time between two reports": ["max_report_gap_s"],
    "Most reports off the route": ["off_route_reports", "used_reports"],
    "Fewest stops timed": ["stops_timed", "stops_planned"],
    "Most rows unusable": ["unusable_rows", "raw_rows"],
    "Line not in the timetable": ["has_timetable"],
}
st.subheader(measure)
st.caption(EXPLAIN[measure])
first = ["ride_id", "operator", "short_name", "start_hour", *SHOWN[measure]]
ride_table(rows.select(*first, pl.exclude(*first, "operator_ref", "line_key", "service_day")), day, key=f"worst_{measure}")

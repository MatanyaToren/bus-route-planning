import polars as pl
import streamlit as st

from transit.config import operator_name
from transit.schemas import RideQuality
from transit.viewer.common import load, page, pick_day, pick_modes, ride_table

page(
    "Worst rides",
    "The rides at the bottom of each quality measure.",
    "the same operator or line filling a list, or a kind of failure that cleaning does not handle.",
)
ORDER = {
    "Longest gap between reports": pl.col("max_gap_s"),
    "Most jumps back": pl.col("backward_jumps"),
    "Largest distance offset": pl.col("median_abs_offset_m"),
    "Fewest stops timed": 1 - pl.col("stops_ok") / pl.col("stops_planned"),
    "Most rows removed or held": (pl.col("dropped_rows") + pl.col("clamped_rows")) / pl.col("raw_rows"),
    "No timetable match": (~pl.col("has_timetable")).cast(pl.Int8),
}
with st.sidebar:
    day = pick_day()
    modes = pick_modes()
    measure = st.radio("Worst by", list(ORDER))
    least = st.slider("Only rides with at least this many reports", 1, 60, 10)
rows = (
    load(RideQuality, day)
    .filter(pl.col("mode").is_in(modes), pl.col("reports") >= least)
    .filter(ORDER[measure].is_not_null() & (ORDER[measure] > 0))
    .sort(ORDER[measure], descending=True)
    .head(200)
    .with_columns(operator=pl.col("operator_ref").map_elements(operator_name, return_dtype=pl.String))
)
SHOWN = {
    "Longest gap between reports": ["max_gap_s"],
    "Most jumps back": ["backward_jumps"],
    "Largest distance offset": ["median_abs_offset_m"],
    "Fewest stops timed": ["stops_ok", "stops_planned"],
    "Most rows removed or held": ["dropped_rows", "clamped_rows", "raw_rows"],
    "No timetable match": ["has_timetable"],
}
first = ["ride_id", "operator", "short_name", "start_hour", *SHOWN[measure]]
ride_table(rows.select(*first, pl.exclude(*first, "operator_ref", "line_key", "service_day")), day, key=f"worst_{measure}")

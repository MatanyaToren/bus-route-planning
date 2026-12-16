import polars as pl
import streamlit as st

from transit.config import operator_name
from transit.plots import miss_by_gap, miss_by_operator
from transit.schemas import HiddenReport, Ride
from transit.viewer.common import load, page, pick_day, pick_modes, ride_table, show

page(
    "Passage check",
    "How wrong are our stop times? We hide a real report, estimate when the vehicle reached that place from the reports "
    "before and after it, and compare with the truth. Hiding a report doubles the gap, so real stop times do better than this.",
    "boxes away from zero (we are always early or late), or wide boxes at short gaps.",
)
with st.sidebar:
    day = pick_day()
    modes = pick_modes()
rides = Ride.validate(load(Ride, day).filter(pl.col("mode").is_in(modes)))
hidden = HiddenReport.validate(load(HiddenReport, day).filter(pl.col("ride_id").is_in(rides["ride_id"].implode())))

st.subheader("By gap between reports")
show(miss_by_gap(hidden), "gap")
st.subheader("By operator")
show(miss_by_operator(hidden, rides), "operator")
st.subheader("Largest errors with a gap of at most 3 minutes")
worst = hidden.filter(pl.col("gap_s") <= 180).sort(pl.col("miss_s").abs(), descending=True).head(200)
worst = worst.join(rides.select("ride_id", "operator_ref", "short_name"), on="ride_id", maintain_order="left")
worst = worst.with_columns(operator=pl.col("operator_ref").map_elements(operator_name, return_dtype=pl.String))
ride_table(worst.select("ride_id", "operator", "short_name", "t", pl.col("miss_s", "miss_m", "gap_s").round()), day, key="misses")

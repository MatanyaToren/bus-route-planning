import polars as pl
import streamlit as st

from transit.config import operator_name
from transit.plots import miss_by_gap, miss_by_operator
from transit.schemas import PassageCheck, Ride
from transit.viewer.common import load, page, pick_day, pick_modes, ride_table, show

page(
    "Passage check",
    "An independent check of the passage times, which come from the distance field alone. Here GPS says where the "
    "vehicle was at the moment we estimate it passed the stop, as a distance from the stop.",
    "a large miss even where the gap between reports was short. With long gaps some miss is expected, "
    "because the GPS position is taken on a straight line between two reports and the road bends.",
)
with st.sidebar:
    day = pick_day()
    modes = pick_modes()
rides = Ride.validate(load(Ride, day).filter(pl.col("mode").is_in(modes)))
checks = PassageCheck.validate(load(PassageCheck, day).filter(pl.col("ride_id").is_in(rides["ride_id"].implode())))

st.subheader("By gap between reports")
show(miss_by_gap(checks), "gap")
st.subheader("By operator")
show(miss_by_operator(checks, rides), "operator")
st.subheader("Largest misses with a gap of at most 90 seconds")
worst = checks.filter(pl.col("gap_s") <= 90).sort("miss_m", descending=True).head(200)
worst = worst.join(rides.select("ride_id", "operator_ref", "short_name"), on="ride_id", maintain_order="left")
worst = worst.with_columns(operator=pl.col("operator_ref").map_elements(operator_name, return_dtype=pl.String))
ride_table(worst.select("ride_id", "operator", "short_name", "stop_sequence", "stop_code", pl.col("miss_m", "gap_s").round()), day, key="misses")

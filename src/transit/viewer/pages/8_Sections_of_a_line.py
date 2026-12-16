from pathlib import Path

import polars as pl
import streamlit as st

from transit.plots import stop_pair_heatmap
from transit.quality import pair_speeds, same_pairs
from transit.schemas import PairSpeed, Ride, StopPairTime
from transit.store import read_patterns, read_rows
from transit.viewer.common import figure, page
from transit.viewer.stretch import pick_line_choice, pick_lines, stretch_keys

page(
    "Sections of a line",
    "Every stop to the next along a line, through the day. Click a cell to open that section on the Travel times page.",
    "one section that is always far slower than its neighbours.",
)
with st.sidebar:
    of = pick_line_choice()

pairs = same_pairs(
    read_rows(StopPairTime, of.days, pl.col("ride_id").is_in(of.rides["ride_id"].implode()) & pl.col("from_code").is_in(of.stops["stop_code"].implode())),
    read_patterns(),
    of.pattern_id,
)
with st.sidebar:
    rides = pick_lines(of, Ride.validate(of.rides.filter(pl.col("ride_id").is_in(pairs["ride_id"].implode()))))
speeds = PairSpeed.validate(pair_speeds(StopPairTime.validate(pairs.filter(pl.col("ride_id").is_in(rides["ride_id"].implode()))), rides))
caption = (
    "Median speed in each hour. Dark is slow."
    if of.measure == "speed"
    else "Median travel time in each hour, against the same section's usual time over the chosen days. Orange is slower than usual."
)
with figure("Speed of each section" if of.measure == "speed" else "Travel time of each section", caption):
    clicked = st.plotly_chart(
        stop_pair_heatmap(speeds, rides, of.stops, of.measure), width="stretch", on_select="rerun", selection_mode="points", key=f"sections_{of.line}_{of.measure}"
    )
if clicked["selection"]["points"]:
    leaves, order = int(clicked["selection"]["points"][0]["customdata"][0]), of.stops["stop_sequence"].to_list()
    from_key, to_key = stretch_keys(of.line)
    st.session_state[from_key], st.session_state[to_key] = leaves, order[order.index(leaves) + 1]
    st.switch_page(str(Path(__file__).parent / "6_Travel_times.py"))

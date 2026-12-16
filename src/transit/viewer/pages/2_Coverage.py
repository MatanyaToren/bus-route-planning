import polars as pl
import streamlit as st

from transit.plots import gap_histogram, missing_rides_heatmap, status_bars
from transit.schemas import Passage, PlannedCoverage, Position, Ride
from transit.viewer.common import load, page, pick_day, pick_modes, show

page(
    "Coverage",
    "Where and when data is missing.",
    "dark cells in the heatmap, a gap histogram with much of its mass far above 60 seconds, or an operator with little green.",
)
with st.sidebar:
    day = pick_day()
    modes = pick_modes()
in_modes = pl.col("mode").is_in(modes)
rides = Ride.validate(load(Ride, day).filter(in_modes))
of_rides = pl.col("ride_id").is_in(rides["ride_id"].implode())

st.subheader("Planned rides that never appeared")
st.caption("Counts only lines that were seen at least once that day. A line that is missing entirely does not show here.")
show(missing_rides_heatmap(PlannedCoverage.validate(load(PlannedCoverage, day).filter(in_modes))), "missing")

st.subheader("Time between reports")
show(gap_histogram(Position.validate(load(Position, day).filter(of_rides)), rides), "gaps")

st.subheader("Stops we could time")
st.caption("Share of all timetable stops on observed rides. Bus stops outside the study area have no reports, so lines that leave the area lose stops here.")
show(status_bars(Passage.validate(load(Passage, day).filter(of_rides)), rides), "status")

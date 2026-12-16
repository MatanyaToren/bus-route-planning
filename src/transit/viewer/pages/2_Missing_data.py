import polars as pl
import streamlit as st

from transit.plots import MODE_LABEL, missing_rides_heatmap, report_gap_histogram, status_bars
from transit.schemas import CleaningAction, Passage, PlannedCoverage, Position, Ride
from transit.viewer.common import figure, load, page, pick_day, pick_modes, show

page(
    "Missing data",
    "Where and when data is missing.",
    "dark cells in the heatmap, many reports coming far more than 60 seconds after the one before, or an operator with little green.",
)
with st.sidebar:
    day = pick_day()
    modes = pick_modes()
in_modes = pl.col("mode").is_in(modes)
rides = Ride.validate(load(Ride, day).filter(in_modes))
of_rides = pl.col("ride_id").is_in(rides["ride_id"].implode())

with figure("Planned rides that never appeared", "Counts only lines that were seen at least once that day. A line that is missing entirely does not show here."):
    show(missing_rides_heatmap(PlannedCoverage.validate(load(PlannedCoverage, day).filter(in_modes))), "missing")

positions = Position.validate(load(Position, day).filter(of_rides))
actions = CleaningAction.validate(load(CleaningAction, day).filter(of_rides))
for mode in [m for m in modes if m in rides["mode"].unique()]:
    with figure(f"{MODE_LABEL[mode]}: time between reports", "From each report of a ride to its next one, on or off the route."):
        show(report_gap_histogram(positions, actions, rides, mode), f"report_gaps_{mode}")

with figure("Stops we could time", "Share of all timetable stops on observed rides. Bus stops outside the study area have no reports, so lines that leave the area lose stops here."):
    show(status_bars(Passage.validate(load(Passage, day).filter(of_rides)), rides), "status")

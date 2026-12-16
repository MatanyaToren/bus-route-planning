import polars as pl
import streamlit as st

from transit.plots import line_diagram
from transit.schemas import Pattern, PlannedRide, Position, Ride
from transit.store import read_patterns, read_rows
from transit.viewer.common import load, open_ride, page, pick_day, pick_line, pick_modes

page(
    "One line, one day",
    "Every ride of a line in one direction. Triangles mark planned departures and grey lines mark stops. Click a ride to open it.",
    "rides that stand still for a long time, move impossibly fast, or planned departures with no ride above them.",
)
with st.sidebar:
    day = pick_day()
    modes = pick_modes()
    line = pick_line(Ride.validate(load(Ride, day).filter(pl.col("mode").is_in(modes))), key="line_day")
if line is None:
    st.stop()
rides = Ride.validate(load(Ride, day).filter(pl.col("line_key") == line))
positions = read_rows(Position, [day], pl.col("ride_id").is_in(rides["ride_id"].implode()))
stops = Pattern.validate(read_patterns().filter(pl.col("pattern_id") == rides["pattern_id"][0]))
planned = PlannedRide.validate(load(PlannedRide, day).filter(pl.col("line_ref").is_in(rides["line_ref"].unique().implode())))
event = st.plotly_chart(line_diagram(positions, planned, stops), width="stretch", on_select="rerun", selection_mode="points", key=f"line_{line}")
points = event["selection"]["points"]
if points:
    open_ride(day, int(points[0]["customdata"] if not isinstance(points[0]["customdata"], (list, dict)) else points[0]["customdata"][0]))

import polars as pl
import streamlit as st

from transit.plots import line_diagram
from transit.schemas import Position, Ride, RideStop
from transit.store import read_rows
from transit.viewer.common import load, open_ride, page, pick_day, pick_line, pick_modes

page(
    "One line, one day",
    "Every ride of a line in one direction, over its timetable. Click a ride to open it.",
    "rides that stay flat for a long time, rise impossibly fast, or leave gaps where the timetable has rides.",
)
with st.sidebar:
    day = pick_day()
    modes = pick_modes()
    line = pick_line(Ride.validate(load(Ride, day).filter(pl.col("mode").is_in(modes))), key="line_day")
if line is None:
    st.stop()
rides = Ride.validate(load(Ride, day).filter(pl.col("line_key") == line))
positions = read_rows(Position, [day], pl.col("ride_id").is_in(rides["ride_id"].implode()))
stops = read_rows(RideStop, [day], pl.col("gtfs_ride_id").is_in(rides["gtfs_ride_id"].drop_nulls().implode()))
event = st.plotly_chart(line_diagram(positions, rides, stops), width="stretch", on_select="rerun", selection_mode="points", key=f"line_{line}")
points = event["selection"]["points"]
if points:
    open_ride(day, int(points[0]["customdata"] if not isinstance(points[0]["customdata"], (list, dict)) else points[0]["customdata"][0]))

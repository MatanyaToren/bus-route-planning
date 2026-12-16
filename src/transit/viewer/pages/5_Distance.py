import polars as pl
import streamlit as st

from transit.plots import offset_along_line, offset_by_operator, worst_offset_map
from transit.schemas import DistanceOffset, Ride
from transit.store import read_patterns
from transit.viewer.common import load, page, pick_day, pick_line, pick_modes, show

page(
    "Distance field",
    "Passage times rest on the distance each vehicle reports. Here it is compared with the timetable's distance "
    "for a stop, at the report closest to that stop by GPS (at most 60 m away).",
    "a box far from zero, a very wide box, or an offset that grows along the route.",
)
with st.sidebar:
    day = pick_day()
    modes = pick_modes()
    rides = Ride.validate(load(Ride, day).filter(pl.col("mode").is_in(modes)))
    line = pick_line(rides, key="distance_line")
offsets = DistanceOffset.validate(load(DistanceOffset, day).filter(pl.col("ride_id").is_in(rides["ride_id"].implode())))
stops = read_patterns()

st.subheader("By operator")
st.caption("A route that passes the same place twice can give a large offset by mistake: the closest report may be from the other pass.")
show(offset_by_operator(offsets, rides), "operator")
if line:
    st.subheader("Along the chosen line")
    of_line = Ride.validate(rides.filter(pl.col("line_key") == line))
    mine = DistanceOffset.validate(offsets.filter(pl.col("ride_id").is_in(of_line["ride_id"].implode())))
    show(offset_along_line(mine, stops, of_line), "along")
st.subheader("Stops with the largest median offset")
show(worst_offset_map(offsets, stops), "worst")

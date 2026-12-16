import polars as pl
import streamlit as st

from transit.plots import off_route_by_operator, off_route_map
from transit.schemas import CleaningAction, Position, Ride
from transit.viewer.common import load, page, pick_day, pick_modes, show

page(
    "Reports and the official route",
    "Every report is placed on the road its line follows in the official timetable, and stop times are interpolated along "
    "that road. Reports over 50 m from the road are not used. Trains have no road in the timetable, so they get straight lines between stations.",
    "an operator whose box reaches the dotted line, or a busy street on the map where buses are always off their route, which means the official route is wrong there.",
)
with st.sidebar:
    day = pick_day()
    modes = pick_modes()
rides = Ride.validate(load(Ride, day).filter(pl.col("mode").is_in(modes)))
of_rides = pl.col("ride_id").is_in(rides["ride_id"].implode())
actions = CleaningAction.validate(load(CleaningAction, day).filter(of_rides))

st.subheader("Distance from the road, by operator")
show(off_route_by_operator(Position.validate(load(Position, day).filter(of_rides)), actions, rides), "operator")
st.subheader("Where vehicles leave their route")
st.caption("The 400 squares of about 100 m with the most rides off their route.")
show(off_route_map(actions, rides), "map")

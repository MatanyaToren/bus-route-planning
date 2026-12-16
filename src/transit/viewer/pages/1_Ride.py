from datetime import date

import polars as pl
import streamlit as st

from transit.config import operator_name
from transit.days import local_wall_clock
from transit.passage import classify_locations
from transit.plots import ride_diagram, ride_map
from transit.schemas import Location, Passage, PassageCheck, Ride, RideQuality, RideStop
from transit.store import available_days, read_rows
from transit.viewer.common import load, page, pick_day, pick_line, pick_modes, show

page(
    "One ride",
    "Every raw report of one ride, what cleaning did to it, and when we estimate it passed each stop. "
    "The grey line through a passage spans the two reports it was interpolated between.",
    "a passage far from the blue reports, a path that is not smooth, passages that jump away from the "
    "timetable and back, or a kept report that is clearly off the route on the map.",
)

# A ride can be opened from another page, or by a link such as /Ride?day=2026-12-10&ride=156434065
linked = st.session_state.pop("open_ride", None)
if linked is None and "ride" in st.query_params and "day" in st.query_params:
    linked = (date.fromisoformat(st.query_params["day"]), int(st.query_params["ride"]))
    st.query_params.clear()
if linked and linked[0] in available_days(Ride):
    st.session_state["day"], st.session_state["ride_id"] = linked
    target = load(Ride, linked[0]).filter(pl.col("ride_id") == linked[1])
    if target.height:
        st.session_state["line"] = target["line_key"][0]

with st.sidebar:
    day = pick_day()
    rides = load(Ride, day)
    modes = pick_modes()
    among = Ride.validate(rides.filter(pl.col("mode").is_in(modes)))
    if st.button("Random ride", width="stretch") and among.height:
        chosen = among.sample(1)
        st.session_state["ride_id"], st.session_state["line"] = chosen["ride_id"][0], chosen["line_key"][0]
    line = pick_line(among, key="ride_line")
    current = st.session_state.get("ride_id")
    of_line = among.filter(pl.col("line_key") == line) if line else among.head(0)
    if current not in of_line["ride_id"] and st.session_state.get("ride_seen_line") == line:
        pass  # a ride without a timetable was opened directly
    options = of_line.sort("scheduled_start").with_columns(at=local_wall_clock(pl.col("scheduled_start")).dt.strftime("%H:%M"))
    names = dict(options.select("ride_id", "at").rows())
    if current is not None and current not in names and rides.filter(pl.col("ride_id") == current, pl.col("line_key").is_null()).height:
        names = {current: "no timetable"} | names
    if not names:
        st.stop()
    ids = list(names)
    ride_id = st.selectbox(
        "Ride", ids, index=ids.index(current) if current in names else 0, format_func=lambda i: f"{names[i]} · {i}"
    )
    st.session_state["ride_id"] = ride_id

this = pl.col("ride_id") == ride_id
ride = rides.filter(this).row(0, named=True)
classified = classify_locations(read_rows(Location, [day], this))
passages = read_rows(Passage, [day], this)
stops = read_rows(RideStop, [day], pl.col("gtfs_ride_id") == (ride["gtfs_ride_id"] or -1))
quality = load(RideQuality, day).filter(this).row(0, named=True)

st.subheader(f"{ride['short_name'] or 'No timetable match'} · {operator_name(ride['operator_ref'])}")
st.caption(f"{ride['long_name'] or ''} · ride {ride_id} · vehicle {ride['vehicle_ref']}")
figures = {
    "Raw rows": f"{quality['raw_rows']}",
    "Distinct reports": f"{quality['reports']}",
    "Median gap": f"{quality['median_gap_s'] or 0:.0f} s",
    "Longest gap": f"{quality['max_gap_s'] or 0:.0f} s",
    "Stops timed": f"{quality['stops_ok']} of {quality['stops_planned']}",
    "Jumps back": f"{quality['backward_jumps']}",
}
for column, (name, value) in zip(st.columns(len(figures)), figures.items()):
    column.metric(name, value)

left, right = st.columns([3, 2])
with left:
    show(ride_diagram(classified, passages, stops), "diagram")
with right:
    show(ride_map(classified, passages, stops), "map")

st.subheader("Stops")
miss = read_rows(PassageCheck, [day], this).select("stop_sequence", "miss_m")
table = passages.join(stops.select("stop_sequence", "stop_name"), on="stop_sequence").join(miss, on="stop_sequence", how="left")
clock = [local_wall_clock(pl.col(c)).dt.strftime("%H:%M:%S").alias(n) for c, n in (("sched_arrival", "timetable"), ("t_arr", "arrival"), ("t_dep", "departure"))]
st.dataframe(
    table.sort("stop_sequence").select(
        "stop_sequence", "stop_code", "stop_name", pl.col("shape_dist_m").round(), *clock, pl.col("arr_gap_s", "dep_gap_s").round(), pl.col("miss_m").round(), "status"
    ),
    hide_index=True,
    width="stretch",
)
with st.expander("Raw rows and what cleaning decided"):
    st.dataframe(classified.with_columns(local_wall_clock(pl.col("t"))).drop("ride_id"), hide_index=True, width="stretch")

from datetime import date
from zoneinfo import ZoneInfo

import polars as pl
import streamlit as st

from transit.config import LOCAL_TZ, operator_name
from transit.days import local_wall_clock
from transit.passage import classify_locations
from transit.plots import ACTION_LABEL, STATUS_LABEL, ride_diagram, ride_map
from transit.schemas import Location, Passage, Pattern, Ride, RideQuality, RoutePoint
from transit.store import available_days, read_patterns, read_road, read_rows
from transit.viewer.columns import headings
from transit.viewer.common import load, page, pick_day, pick_line, pick_modes, show

page(
    "One ride",
    "Every raw report of one ride, what cleaning did to it, and when we estimate it passed each stop. "
    "The grey line through a stop runs from the last report before it to the first report after it: the stop time is estimated between those two.",
    "a stop time far from the blue reports, a path that is not smooth, or a blue report away from the grey route on the map.",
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
road = read_road(ride["pattern_id"]) if ride["pattern_id"] else RoutePoint.empty()
classified = classify_locations(read_rows(Location, [day], this), Ride.validate(rides.filter(this)), road)
passages = read_rows(Passage, [day], this)
stops = Pattern.validate(read_patterns().filter(pl.col("pattern_id") == (ride["pattern_id"] or -1)))
quality = load(RideQuality, day).filter(this).row(0, named=True)

st.subheader(f"{ride['short_name'] or 'No timetable match'} · {operator_name(ride['operator_ref'])}")
st.caption(f"{ride['long_name'] or ''} · ride {ride_id} · vehicle {ride['vehicle_ref']} · planned start {ride['scheduled_start'].astimezone(ZoneInfo(LOCAL_TZ)):%H:%M}")
EXPLAIN = {
    "Raw rows": "Rows in the original files, repeated reports included.",
    "Reports used": "Different reports within 50 m of the official route.",
    "Typical report gap": "Median time from one report to the next.",
    "Longest report gap": "Longest time from one report to the next, on or off the route.",
    "Stops timed": "Stops with a reliable arrival (for the first stop, departure). For buses, only stops inside the study area count.",
    "Off the route": "Reports over 50 m from the official route. Not used for stop times.",
}
figures = {
    "Raw rows": f"{quality['raw_rows']}",
    "Reports used": f"{quality['used_reports']}",
    "Off the route": f"{quality['off_route_reports']}",
    "Typical report gap": f"{quality['median_report_gap_s'] or 0:.0f} s",
    "Longest report gap": f"{quality['max_report_gap_s'] or 0:.0f} s",
    "Stops timed": f"{quality['stops_timed']} of {quality['stops_planned']}",
}
for column, (name, value) in zip(st.columns(len(figures)), figures.items()):
    column.metric(name, value, help=EXPLAIN[name])

left, right = st.columns([3, 2])
with left:
    show(ride_diagram(classified, passages, stops), "diagram")
with right:
    show(ride_map(classified, passages, stops, road), "map")

st.subheader("Stops")
table = passages.join(stops.select("stop_sequence", "stop_name", "along_road_m"), on="stop_sequence")
clock = [local_wall_clock(pl.col(c)).dt.strftime("%H:%M:%S").alias(n) for c, n in (("t_arr", "arrival"), ("t_dep", "departure"))]
shown = table.sort("stop_sequence").select(
    "stop_sequence", "stop_code", "stop_name", "along_road_m", *clock, "arr_report_gap_s", pl.col("arr_status").replace(STATUS_LABEL), "dep_report_gap_s", pl.col("dep_status").replace(STATUS_LABEL)
)
st.dataframe(shown, hide_index=True, width="stretch", column_config=headings(shown))
with st.expander("Raw rows and what cleaning decided"):
    raw = classified.with_columns(local_wall_clock(pl.col("t")), pl.col("action").replace(ACTION_LABEL)).drop("ride_id")
    st.dataframe(raw, hide_index=True, width="stretch", column_config=headings(raw))

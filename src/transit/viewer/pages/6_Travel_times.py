from datetime import date

import polars as pl
import streamlit as st

from transit.config import isolated, operator_name
from transit.plots import Measure, stop_pair_heatmap, stretch_bands, stretch_histogram, stretch_scatter
from transit.quality import lines_on_stretch, pair_speeds, same_pairs, same_stretch, stretch_times
from transit.schemas import PairSpeed, Passage, Pattern, Ride, RideQuality, StopPairTime
from transit.store import available_days, read_days, read_patterns, read_rows
from transit.viewer.columns import headings
from transit.viewer.common import open_ride, page, pick_line, pick_modes, show

page(
    "Travel time and speed through the day",
    "Any run of stops, or from one stop to the next, for one line or for every line that drives it. Times run from arriving at one stop to arriving at "
    "the other, so waits at stops are included. From the first stop of a line, they run from its departure.",
    "outliers that are all dark (poor measurement, not traffic), no slowdown in the peaks, or one section that is always far slower than its neighbours.",
)
MEASURES: dict[str, Measure] = {"Travel time": "travel_time", "Speed": "speed"}
with st.sidebar:
    all_days = available_days(RideQuality)
    if {"line", "from", "to", "day"} <= set(st.query_params):  # a link to one stretch on one day
        linked = st.query_params["line"]
        st.session_state["line"] = st.session_state["times_line"] = linked
        st.session_state[f"from_{linked}"] = int(st.query_params["from"])
        st.session_state[f"to_{linked}"] = int(st.query_params["to"])
        st.session_state["times_days"] = [d for d in all_days if d == date.fromisoformat(st.query_params["day"])]
        st.query_params.clear()
    elif "times_days" not in st.session_state:
        st.session_state["times_days"] = all_days
    days = st.multiselect("Days", all_days, key="times_days", format_func=lambda d: f"{d:%a %d %b}")
    if not days:
        st.stop()
    modes = pick_modes()
    every = Ride.validate(read_days(Ride, days).filter(pl.col("mode").is_in(modes)))
    line = pick_line(every, key="times_line")
    if line is None:
        st.stop()
    of_line = Ride.validate(every.filter(pl.col("line_key") == line))
    newest = of_line.sort("scheduled_start")["pattern_id"][-1]
    stops = Pattern.validate(read_patterns().filter(pl.col("pattern_id") == newest).sort("stop_sequence"))
    names: dict[int, str] = {s: f"{s}. {isolated(n)} ({c})" for s, n, c in stops.select("stop_sequence", "stop_name", "stop_code").rows()}
    order: list[int] = list(names)
    from_key, to_key = f"from_{line}", f"to_{line}"
    if "open_pair" in st.session_state:  # a section was clicked in the map below
        leaves = st.session_state.pop("open_pair")
        if leaves in order[:-1]:
            st.session_state[from_key], st.session_state[to_key] = leaves, order[order.index(leaves) + 1]
    if st.session_state.get(from_key) not in order[:-1]:
        st.session_state[from_key] = order[min(len(order) // 3, len(order) - 2)]
    start = st.selectbox("From stop", order[:-1], format_func=names.__getitem__, key=from_key)
    later = [s for s in order if s > start]
    if st.session_state.get(to_key) not in later:
        st.session_state[to_key] = later[min(4, len(later) - 1)]
    end = st.selectbox("To stop", later, format_func=names.__getitem__, key=to_key)
    measure = MEASURES[st.radio("Show", list(MEASURES), horizontal=True)]
    together = st.toggle("Include other lines", value=True, help="Every line that drives the same stops in the same order, over the same road. A line that skips one of the stops, or starts at the first of them, is left out.")
    log = st.toggle("Log scale")

patterns = read_patterns()
rides = every if together else of_line
runs = same_stretch(patterns, newest, start, end)
ends = pl.any_horizontal(pl.col("stop_sequence").is_in(runs[c].unique().implode()) for c in ("from_sequence", "to_sequence"))
here = Ride.validate(rides.filter(pl.col("pattern_id").is_in(runs["pattern_id"].implode())))
times = stretch_times(read_rows(Passage, days, pl.col("ride_id").is_in(here["ride_id"].implode()) & ends), patterns, runs)

st.subheader(f"{names[start]} → {names[end]}")
along = dict(stops.select("stop_sequence", "along_road_m").rows())
n_lines = here["line_key"].n_unique()
st.caption(
    f"{(along[end] - along[start]) / 1000:.1f} km. {n_lines} {'lines drive' if n_lines > 1 else 'line drives'} it. "
    f"{times.height} of {here.height} rides could be timed here. Click a point to open its ride."
    + ("" if n_lines > 1 else " Darker points are less certain.")
)
event = st.plotly_chart(
    stretch_scatter(times, here, line, measure, log), width="stretch", on_select="rerun", selection_mode="points", key=f"t_{line}_{start}_{end}_{measure}_{together}"
)
points = [p for p in event["selection"]["points"] if len(p["customdata"]) > 2]
if points:
    ride_id = int(points[0]["customdata"][0])
    open_ride(times.filter(pl.col("ride_id") == ride_id)["service_day"][0], ride_id)
st.subheader("How the distribution changes through the day")
st.caption(
    "Around each moment, the rides that start within the window. A wide window mixes different conditions: if narrowing it makes the band thinner, "
    "part of the spread was the change over time." + (" Several days are mixed here. Choose one day to see its own spread." if len(days) > 1 else "")
)
window = st.radio("Window", [20, 30, 60, 120, 240], index=1, horizontal=True, format_func=lambda m: f"{m} min" if m < 60 else f"{m // 60} h")
show(stretch_bands(times, measure, window, log), "bands")

clock = [4 + i / 6 for i in range(24 * 6 + 1)]
first, last = st.select_slider("Rides that start between", clock, value=(clock[66], clock[90]), format_func=lambda h: f"{int(h + 1e-6) % 24:02d}:{round(h * 60) % 60:02d}")
show(stretch_histogram(times, measure, first - 1e-6, last - 1e-6, log), "histogram")

if n_lines > 1 and times.height:
    with st.expander(f"The {n_lines} lines side by side", expanded=True):
        table = lines_on_stretch(times, here).select(
            "short_name", pl.col("operator_ref").map_elements(operator_name, return_dtype=pl.String).alias("operator"),
            "long_name", pl.col("rides").alias("rides_timed"), "median_min", "against_others",
        )  # fmt: skip
        st.dataframe(table, hide_index=True, width="stretch", column_config=headings(table))

st.subheader("Every stop to the next, through the day")
st.caption(
    "Median speed in each hour. Dark is slow. Click a cell to show that section above."
    if measure == "speed"
    else "Median travel time in each hour, against the same section's usual time over the chosen days. Orange is slower than usual. Click a cell to show that section above."
)
pairs = same_pairs(
    read_rows(StopPairTime, days, pl.col("ride_id").is_in(rides["ride_id"].implode()) & pl.col("from_code").is_in(stops["stop_code"].implode())),
    patterns,
    newest,
)
speeds = PairSpeed.validate(pair_speeds(pairs, rides))
clicked = st.plotly_chart(
    stop_pair_heatmap(speeds, rides, stops, measure), width="stretch", on_select="rerun", selection_mode="points", key=f"pairs_{line}_{measure}_{start}_{end}_{together}"
)
if clicked["selection"]["points"]:
    st.session_state["open_pair"] = int(clicked["selection"]["points"][0]["customdata"][0])
    st.rerun()

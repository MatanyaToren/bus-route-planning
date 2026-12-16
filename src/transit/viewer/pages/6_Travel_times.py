from datetime import date

import polars as pl
import streamlit as st
from streamlit.elements.plotly_chart import PlotlyState

from transit.config import isolated, operator_name
from transit.plots import Measure, shown_range, stop_pair_heatmap, stretch_bands, stretch_height_map, stretch_histograms_by_day, stretch_medians_by_day, stretch_scatter, stretch_swarm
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
    trim = st.slider("Trim outliers, % at each end", 0.0, 10.0, 2.0, step=0.5, help="Rides left off the axis. They still count in the medians, boxes and shares.")

patterns = read_patterns()
rides = every if together else of_line
runs = same_stretch(patterns, newest, start, end)
ends = pl.any_horizontal(pl.col("stop_sequence").is_in(runs[c].unique().implode()) for c in ("from_sequence", "to_sequence"))
here = Ride.validate(rides.filter(pl.col("pattern_id").is_in(runs["pattern_id"].implode())))
times = stretch_times(read_rows(Passage, days, pl.col("ride_id").is_in(here["ride_id"].implode()) & ends), patterns, runs)

st.subheader(f"{names[start]} → {names[end]}")
along = dict(stops.select("stop_sequence", "along_road_m").rows())
n_lines = here["line_key"].n_unique()
shown = shown_range(times, measure, trim)
outside = times.filter(~(pl.col("travel_s") / 60 if measure == "travel_time" else pl.col("speed_kmh")).is_between(*shown)).height
st.caption(
    f"{(along[end] - along[start]) / 1000:.1f} km. {n_lines} {'lines drive' if n_lines > 1 else 'line drives'} it. "
    f"{times.height} of {here.height} rides could be timed here. Click a point to open its ride."
    + (f" {outside} {'lies' if outside == 1 else 'lie'} outside the axis: set Trim outliers to 0 to see {'it' if outside == 1 else 'them'}." if outside else "")
    + ("" if n_lines > 1 else " Darker points are less certain.")
)
event = st.plotly_chart(
    stretch_scatter(times, here, line, measure, shown, log), width="stretch", on_select="rerun", selection_mode="points", key=f"t_{line}_{start}_{end}_{measure}_{together}"
)


def open_clicked(event: PlotlyState) -> None:
    points = [p for p in event["selection"]["points"] if len(p["customdata"]) > 5]  # medians carry fewer values than rides
    if points:
        ride_id = int(points[0]["customdata"][0])
        open_ride(times.filter(pl.col("ride_id") == ride_id)["service_day"][0], ride_id)


open_clicked(event)
st.subheader("How the distribution changes through the day")
pick_step, pick_resolution = st.columns([2, 1])
step = pick_step.radio("Time step", [10, 15, 20, 30, 60, 120, 240], index=3, horizontal=True, format_func=lambda m: f"{m} min" if m < 60 else f"{m // 60} h")
# About 30 steps over the axis to begin with, whatever the length of the stretch.
choices = [5, 10, 15, 20, 30, 60, 120, 300] if measure == "travel_time" else [0.5, 1, 2, 5, 10]
per_unit = 60 if measure == "travel_time" else 1  # seconds to the minutes of the axis
usual = min(choices, key=lambda r: abs(r - (shown[1] - shown[0]) * per_unit / 30))
resolution = pick_resolution.select_slider(
    "Travel time resolution" if measure == "travel_time" else "Speed resolution", choices, value=usual,
    format_func=lambda r: f"{r:g} km/h" if measure == "speed" else f"{r} s" if r < 60 else f"{r // 60} min",
    help="For the height map and the histograms of single days.",
) / per_unit  # fmt: skip
several = " Several days are mixed here. Choose one day to see its own spread." if len(days) > 1 else ""
st.caption("Each ride is a point, spread sideways where many took about the same time. The box holds the middle half of the rides. Click a point to open its ride." + several)
open_clicked(
    st.plotly_chart(
        stretch_swarm(times, here, line, measure, step, shown, log), width="stretch", on_select="rerun", selection_mode="points", key=f"s_{line}_{start}_{end}_{measure}_{together}_{step}"
    )
)
st.caption("The same rides as a height map. Each column is a histogram of one time step, and darker means more of its rides took that long.")
show(stretch_height_map(times, measure, step, resolution, shown, log), "height_map")
st.caption(
    "The median and spread around each moment, from the rides within one time step of it. A wide step mixes different conditions: if a narrower one makes the band thinner, "
    "part of the spread was the change over time."
)
show(stretch_bands(times, measure, step, log), "bands")

if times.height:
    st.subheader("How alike the days are")
    seen = times["service_day"].unique().sort().to_list()
    clock = [4 + i / 6 for i in range(24 * 6 + 1)]
    left, right = st.columns([1, 3])
    first, last = right.select_slider("Rides that start between", clock, value=(clock[66], clock[90]), format_func=lambda h: f"{int(h + 1e-6) % 24:02d}:{round(h * 60) % 60:02d}")
    highlight = left.selectbox("Highlight", seen, index=len(seen) - 1, format_func=lambda d: f"{d:%a %d %b}", key="highlighted_day") or seen[-1]
    st.caption("The median of each time step, one line per day. Hover over a line to see which day it is.")
    show(stretch_medians_by_day(times, measure, step, highlight, log), "medians_by_day")
    st.caption("The distribution of each day's rides within the period chosen above.")
    show(stretch_histograms_by_day(times, measure, first - 1e-6, last - 1e-6, highlight, resolution, shown, log), "histograms_by_day")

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

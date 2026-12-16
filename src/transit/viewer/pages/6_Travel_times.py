import polars as pl
import streamlit as st

from transit.plots import Measure, stop_pair_heatmap, stretch_histograms, stretch_scatter
from transit.quality import pair_speeds, stretch_times
from transit.schemas import PairSpeed, Passage, Pattern, Ride, RideQuality, StopPairTime
from transit.store import available_days, read_days, read_patterns, read_rows
from transit.viewer.common import open_ride, page, pick_line, pick_modes, show

page(
    "Travel time and speed through the day",
    "One line, over any run of stops or from one stop to the next. Times run from arriving at one stop to arriving at "
    "the other, so waits at stops are included. From the first stop of a line, they run from its departure.",
    "outliers that are all dark (poor measurement, not traffic), no slowdown in the peaks, or one section that is always far slower than its neighbours.",
)
MEASURES: dict[str, Measure] = {"Travel time": "travel_time", "Speed": "speed"}
with st.sidebar:
    all_days = available_days(RideQuality)
    days = st.multiselect("Days", all_days, default=all_days, format_func=lambda d: f"{d:%a %d %b}")
    if not days:
        st.stop()
    modes = pick_modes()
    rides = Ride.validate(read_days(Ride, days).filter(pl.col("mode").is_in(modes)))
    line = pick_line(rides, key="times_line")
    if line is None:
        st.stop()
    rides = Ride.validate(rides.filter(pl.col("line_key") == line))
    newest = rides.sort("scheduled_start")["pattern_id"][-1]
    stops = Pattern.validate(read_patterns().filter(pl.col("pattern_id") == newest).sort("stop_sequence"))
    names: dict[int, str] = {s: f"{s}. {n} ({c})" for s, n, c in stops.select("stop_sequence", "stop_name", "stop_code").rows()}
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
    log = st.toggle("Log scale")

codes = dict(stops.select("stop_sequence", "stop_code").rows())
of_line = pl.col("ride_id").is_in(rides["ride_id"].implode())
ends = ((pl.col("stop_sequence") == start) & (pl.col("stop_code") == codes[start])) | (
    (pl.col("stop_sequence") == end) & (pl.col("stop_code") == codes[end])
)
times = stretch_times(read_rows(Passage, days, of_line & ends), read_patterns(), start, end)

st.subheader(f"{names[start]} → {names[end]}")
along = dict(stops.select("stop_sequence", "along_road_m").rows())
length = f"{(along[end] - along[start]) / 1000:.1f} km. "
st.caption(f"{length}{times.height} of {rides.height} rides could be timed here. Click a point to open its ride. Darker points are less certain.")
event = st.plotly_chart(
    stretch_scatter(times, measure, log), width="stretch", on_select="rerun", selection_mode="points", key=f"t_{line}_{start}_{end}_{measure}"
)
points = [p for p in event["selection"]["points"] if p["curve_number"] == 0]
if points:
    ride_id = int(points[0]["customdata"][0])
    open_ride(times.filter(pl.col("ride_id") == ride_id)["service_day"][0], ride_id)

st.subheader("Every stop to the next, through the day")
st.caption(
    "Median speed in each hour. Dark is slow. Click a cell to show that section above."
    if measure == "speed"
    else "Median travel time in each hour, against the same section's usual time over the chosen days. Orange is slower than usual. Click a cell to show that section above."
)
pairs = StopPairTime.validate(
    read_rows(StopPairTime, days, of_line).join(
        stops.select(from_sequence="stop_sequence", from_code="stop_code"), on=["from_sequence", "from_code"], how="semi"
    )
)
speeds = PairSpeed.validate(pair_speeds(pairs, rides))
clicked = st.plotly_chart(
    stop_pair_heatmap(speeds, stops, measure), width="stretch", on_select="rerun", selection_mode="points", key=f"pairs_{line}_{measure}_{start}_{end}"
)
if clicked["selection"]["points"]:
    st.session_state["open_pair"] = int(clicked["selection"]["points"][0]["customdata"][0])
    st.rerun()

st.subheader("Distribution by time of day, on the chosen stretch")
show(stretch_histograms(times, measure, log), "histogram")

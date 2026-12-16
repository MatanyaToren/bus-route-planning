import polars as pl
import streamlit as st

from transit.plots import stretch_histograms, stretch_scatter
from transit.quality import stretch_times
from transit.schemas import Passage, Ride, RideQuality, RideStop
from transit.store import available_days, read_days, read_rows
from transit.viewer.common import load, open_ride, page, pick_line, pick_modes, show

page(
    "Travel times on a stretch",
    "Every ride of one line between two stops, by time of day and as a distribution. Darker points were measured "
    "over a longer gap between reports. Click a point to open its ride.",
    "outliers that are all dark (poor measurement, not traffic), or times that cluster at a few fixed values.",
)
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
    pattern = rides.drop_nulls("gtfs_ride_id").sort("scheduled_start").row(-1, named=True)
    last_day = max(d for d in days if pattern["ride_id"] in load(Ride, d)["ride_id"])
    stops = read_rows(RideStop, [last_day], pl.col("gtfs_ride_id") == pattern["gtfs_ride_id"]).sort("stop_sequence")
    names: dict[int, str] = {s: f"{s}. {n} ({c})" for s, n, c in stops.select("stop_sequence", "stop_name", "stop_code").rows()}
    order: list[int] = list(names)
    third = len(order) // 3
    start = st.selectbox("From stop", order[:-1], index=min(third, len(order) - 2), format_func=names.__getitem__, key=f"from_{line}")
    later = [s for s in order if s > start]
    end = st.selectbox("To stop", later, index=min(4, len(later) - 1), format_func=names.__getitem__, key=f"to_{line}_{start}")
    log = st.toggle("Log scale")

codes = dict(stops.select("stop_sequence", "stop_code").rows())
ends = ((pl.col("stop_sequence") == start) & (pl.col("stop_code") == codes[start])) | (
    (pl.col("stop_sequence") == end) & (pl.col("stop_code") == codes[end])
)
passages = read_rows(Passage, days, pl.col("ride_id").is_in(rides["ride_id"].implode()) & ends)
times = stretch_times(passages, rides, start, end)
st.caption(f"{times.height} of {rides.height} rides could be timed on this stretch.")
event = st.plotly_chart(stretch_scatter(times, log), width="stretch", on_select="rerun", selection_mode="points", key=f"t_{line}_{start}_{end}")
points = event["selection"]["points"]
if points:
    ride_id = int(points[0]["customdata"][0])
    open_ride(times.filter(pl.col("ride_id") == ride_id)["service_day"][0], ride_id)
st.subheader("Distribution by time of day")
show(stretch_histograms(times, log), "histogram")

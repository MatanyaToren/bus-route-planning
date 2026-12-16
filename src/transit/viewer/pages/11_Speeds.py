import polars as pl
import streamlit as st

from transit.config import operator_name
from transit.plots import MODE_LABEL, speed_by_hour, speed_histogram
from transit.quality import pair_speeds
from transit.schemas import PairSpeed, Ride, StopPairTime
from transit.viewer.common import figure, load, page, pick_day, pick_modes, ride_table, show

IMPOSSIBLE_KMH = {"bus": 120, "light_rail": 180, "train": 180}

page(
    "Speeds",
    "Speed between consecutive stops, from arriving at one to arriving at the next. The wait at the first of them is included, so these are lower than driving speeds.",
    "buses that do not slow down in the morning and afternoon peaks, or speeds no vehicle can reach.",
)
with st.sidebar:
    day = pick_day()
    modes = pick_modes()
rides = load(Ride, day)
speeds = PairSpeed.validate(pair_speeds(load(StopPairTime, day), rides).filter(pl.col("mode").is_in(modes)))

present = [m for m in modes if m in speeds["mode"].unique()]
for mode in present:
    with figure(f"{MODE_LABEL[mode]}: speed by hour", "Line: median. Band: the middle 80%."):
        show(speed_by_hour(speeds, mode), f"hour_{mode}")
for mode in present:
    with figure(f"{MODE_LABEL[mode]}: distribution over the whole day"):
        show(speed_histogram(speeds, mode), f"histogram_{mode}")

limit = pl.col("mode").replace_strict(IMPOSSIBLE_KMH, return_dtype=pl.Float64)
too_fast = speeds.filter(pl.col("speed_kmh") > limit)
st.subheader("Impossible speeds")
st.caption(f"{too_fast.height:,} of {speeds.height:,} stop-to-stop times ({too_fast.height / max(1, speeds.height):.2%}): buses over 120 km/h, rail over 180 km/h.")
worst = too_fast.sort("speed_kmh", "ride_id", "from_sequence", descending=[True, False, False]).head(200).join(rides.select("ride_id", "short_name"), on="ride_id", maintain_order="left")
worst = worst.with_columns(operator=pl.col("operator_ref").map_elements(operator_name, return_dtype=pl.String))
ride_table(
    worst.select("ride_id", "mode", "operator", "short_name", "from_sequence", "from_code", "to_code", "road_length_m", "travel_s", "max_stop_report_gap_s", "speed_kmh"),
    day,
    key="fast",
)

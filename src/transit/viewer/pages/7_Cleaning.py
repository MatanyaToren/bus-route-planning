import polars as pl
import streamlit as st

from transit.config import operator_name
from transit.plots import ACTION_LABEL, cleaning_bars
from transit.schemas import CleaningAction, Ride, RideQuality
from transit.viewer.common import load, page, pick_day, pick_modes, ride_table, show

EXPLAIN = {
    "duplicate": "The archive stores a vehicle's last report again every minute until a new one arrives. Only the first copy is kept. Nothing is lost.",
    "bad_clock": "The vehicle says it measured the report over a minute after we received it, so its clock is wrong. Some are minutes ahead, some show dates years away.",
    "no_distance": "The report has no distance from the start, or a negative one, so it cannot be placed along the route.",
    "bad_coordinates": "The coordinates are missing or outside Israel.",
    "clamped": "The distance fell by at most 50 m from the furthest point so far. We treat it as GPS noise and hold it at that point.",
    "new_run": "The distance fell by more than 50 m. We start a new run and never interpolate across the fall.",
}
page(
    "Cleaning",
    "What each cleaning rule did, how often, and examples to judge it by.",
    "a rule that touches many rows of one operator, or examples where the removed or held report looks right.",
)
with st.sidebar:
    day = pick_day()
    modes = pick_modes()
    action = st.radio("Rule", list(EXPLAIN), format_func=ACTION_LABEL.__getitem__)
rides = Ride.validate(load(Ride, day).filter(pl.col("mode").is_in(modes)))
actions = load(CleaningAction, day)
raw = load(RideQuality, day).filter(pl.col("mode").is_in(modes)).group_by("operator_ref").agg(pl.col("raw_rows").sum())

st.subheader(ACTION_LABEL[action])
st.markdown(EXPLAIN[action])
show(cleaning_bars(actions, rides, action, dict(raw.rows())), "bars")

st.subheader("Random examples")
if st.button("Other examples"):
    st.session_state["cleaning_seed"] = st.session_state.get("cleaning_seed", 0) + 1
touched = actions.filter(pl.col("action") == action).join(rides.select("ride_id", "operator_ref", "short_name"), on="ride_id")
if touched.is_empty():
    st.info("This rule touched nothing here.")
else:
    some = touched.sample(min(20, touched.height), seed=st.session_state.get("cleaning_seed", 0))
    some = some.with_columns(operator=pl.col("operator_ref").map_elements(operator_name, return_dtype=pl.String))
    columns = ["ride_id", "operator", "short_name", "t", "raw_distance_m", "clean_distance_m", "location_id"]
    ride_table(some.select(columns), day, key=f"examples_{action}")

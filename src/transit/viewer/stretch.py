"""Choosing a line and a run of its stops. Shared by the pages about travel times, which keep the choice between them."""

from dataclasses import dataclass
from datetime import date

import polars as pl
import streamlit as st
from pandera.typing.polars import DataFrame

from transit.config import isolated
from transit.plots import Measure, Shown, shown_range
from transit.quality import same_stretch, stretch_times
from transit.schemas import Passage, Pattern, Ride, RideQuality, StretchTime
from transit.store import available_days, read_days, read_patterns, read_rows
from transit.viewer.common import pick_line

MEASURES: dict[str, Measure] = {"Travel time": "travel_time", "Speed": "speed"}
STEPS = [10, 15, 20, 30, 45, 60, 90, 120]


@dataclass
class LineChoice:
    days: list[date]
    line: str
    pattern_id: int
    stops: DataFrame[Pattern]
    rides: DataFrame[Ride]
    """Of every line. Without trains: their stop times are not usable yet."""
    measure: Measure

    @property
    def names(self) -> dict[int, str]:
        rows = self.stops.select("stop_sequence", "stop_name", "stop_code").rows()
        return {s: f"{s}. {isolated(n)} ({c})" for s, n, c in rows}


@dataclass
class StretchChoice:
    of: LineChoice
    start: int
    end: int
    rides: DataFrame[Ride]
    """Every ride over the stretch."""
    times: DataFrame[StretchTime]

    @property
    def key(self) -> str:
        return f"{self.of.line}_{self.start}_{self.end}_{self.of.measure}"

    def describe(self) -> None:
        along = dict(self.of.stops.select("stop_sequence", "along_road_m").rows())
        lines = self.rides["line_key"].n_unique()
        st.header(f"{self.of.names[self.start]} → {self.of.names[self.end]}")
        st.caption(
            f"{(along[self.end] - along[self.start]) / 1000:.1f} km. {lines} {'line drives' if lines == 1 else 'lines drive'} it. "
            f"{self.times.height} of {self.rides.height} rides could be timed here."
        )


def stretch_keys(line: str) -> tuple[str, str]:
    return f"shared_from_{line}", f"shared_to_{line}"


def _follow_link(all_days: list[date]) -> None:
    """A link such as /Travel_times?line=…&from=19&to=22&day=2026-12-15 opens one stretch. Without a day, all days."""
    asked = st.query_params
    if not {"line", "from", "to"} <= set(asked):
        return
    line = asked["line"]
    st.session_state["line"] = line
    for key, name in zip(stretch_keys(line), ("from", "to")):
        st.session_state[key] = int(asked[name])
    st.session_state["shared_days"] = [d for d in all_days if "day" not in asked or d == date.fromisoformat(asked["day"])]
    st.query_params.clear()


def pick_line_choice() -> LineChoice:
    all_days = available_days(RideQuality)
    _follow_link(all_days)
    st.session_state.setdefault("shared_days", all_days)
    st.session_state.setdefault("shared_together", True)
    st.session_state.setdefault("shared_measure", "Travel time")
    days = st.multiselect("Days", all_days, key="shared_days", format_func=lambda d: f"{d:%a %d %b}")
    if not days:
        st.stop()
    rides = Ride.validate(read_days(Ride, days).filter(pl.col("mode") != "train"))
    line = pick_line(rides, key="stretch_line")
    if line is None:
        st.stop()
    pattern_id = rides.filter(pl.col("line_key") == line).sort("scheduled_start")["pattern_id"][-1]
    stops = Pattern.validate(read_patterns().filter(pl.col("pattern_id") == pattern_id).sort("stop_sequence"))
    measure = MEASURES[st.radio("Show", list(MEASURES), key="shared_measure", horizontal=True)]
    return LineChoice(days, line, pattern_id, stops, rides, measure)


def pick_lines(of: LineChoice, rides: DataFrame[Ride]) -> DataFrame[Ride]:
    """Offers to leave out the other lines among these rides, if there are any."""
    alone = Ride.validate(rides.filter(pl.col("line_key") == of.line))
    if alone.height == rides.height:
        return rides
    together = st.toggle(
        "Include other lines", key="shared_together",
        help="Every line that drives the same stops in the same order, over the same road. A line that skips one of the stops, or starts at the first of them, is left out.",
    )  # fmt: skip
    return rides if together else alone


def pick_stretch() -> StretchChoice:
    of = pick_line_choice()
    names = of.names
    order = list(names)
    from_key, to_key = stretch_keys(of.line)
    if st.session_state.get(from_key) not in order[:-1]:
        st.session_state[from_key] = order[min(len(order) // 3, len(order) - 2)]
    start = st.selectbox("From stop", order[:-1], format_func=names.__getitem__, key=from_key)
    later = [s for s in order if s > start]
    if st.session_state.get(to_key) not in later:
        st.session_state[to_key] = later[min(4, len(later) - 1)]
    end = st.selectbox("To stop", later, format_func=names.__getitem__, key=to_key)

    patterns = read_patterns()
    runs = same_stretch(patterns, of.pattern_id, start, end)
    rides = pick_lines(of, Ride.validate(of.rides.filter(pl.col("pattern_id").is_in(runs["pattern_id"].implode()))))
    ends = pl.any_horizontal(pl.col("stop_sequence").is_in(runs[c].unique().implode()) for c in ("from_sequence", "to_sequence"))
    times = stretch_times(read_rows(Passage, of.days, pl.col("ride_id").is_in(rides["ride_id"].implode()) & ends), patterns, runs)
    return StretchChoice(of, start, end, rides, times)


# --- controls of a single figure --------------------------------------------------------------


def pick_step(key: str, label: str = "Time step") -> int:
    return st.radio(label, STEPS, index=3, horizontal=True, key=f"{key}_step", format_func=lambda m: f"{m} min")


def pick_log(key: str) -> bool:
    return st.toggle("Log scale", key=f"{key}_log")


def pick_shown(times: DataFrame[StretchTime], measure: Measure, key: str) -> Shown:
    trim = st.slider(
        "Trim outliers, % at each end", 0.0, 10.0, 2.0, step=0.5, key=f"{key}_trim",
        help="Rides left off the axis. They still count in the medians, boxes and shares.",
    )  # fmt: skip
    shown = shown_range(times, measure, trim)
    value = pl.col("travel_s") / 60 if measure == "travel_time" else pl.col("speed_kmh")
    st.caption(f"{times.filter(~value.is_between(*shown)).height} of {times.height} rides are off the axis.")
    return shown


def pick_resolution(shown: Shown, measure: Measure, key: str) -> float:
    """In the unit of the axis. Starts near 30 steps over the axis, whatever the length of the stretch."""
    choices = list(range(5, 181, 5)) if measure == "travel_time" else [k / 2 for k in range(1, 21)]
    per_unit = 60 if measure == "travel_time" else 1  # seconds to the minutes of the axis
    usual = min(choices, key=lambda r: abs(r - (shown[1] - shown[0]) * per_unit / 30))
    chosen = st.select_slider(
        "Travel time resolution" if measure == "travel_time" else "Speed resolution", choices, value=usual, key=f"{key}_{measure}_resolution",
        format_func=lambda r: f"{r:g} km/h" if measure == "speed" else f"{r} s",
    )  # fmt: skip
    return chosen / per_unit


def pick_smoothing(rule: float, measure: Measure, key: str) -> float:
    """Width of the Gaussian kernel, in the unit of the axis. Follows the rule until it is moved by hand."""
    choices = list(range(5, 181, 5)) if measure == "travel_time" else [k / 4 for k in range(1, 21)]
    per_unit, unit = (60, "s") if measure == "travel_time" else (1, "km/h")  # seconds to the minutes of the axis
    slider, moved = f"{key}_smoothing", f"{key}_smoothing_moved"
    if slider not in st.session_state:
        st.session_state[moved] = False
    if not st.session_state[moved]:
        st.session_state[slider] = min(choices, key=lambda w: abs(w - rule * per_unit))
    chosen = st.select_slider(
        "Smoothing", choices, key=slider, format_func=lambda w: f"{w:g} {unit}", on_change=lambda: st.session_state.update({moved: True}),
        help="Each ride counts as a small bell curve around its value, and the curves are added up. This is the standard deviation of that bell. "
        "Too narrow shows every single ride as a bump; too wide merges separate groups of rides.",
    )  # fmt: skip
    st.caption(f"Silverman's rule gives {rule * per_unit:.{0 if unit == 's' else 1}f} {unit}. It smooths too much where there are two peaks.")
    return chosen / per_unit

from datetime import date

import polars as pl
import streamlit as st
from pandera.typing.polars import DataFrame

from transit.plots import SPEED_COLORS, average_speeds, congestion_map
from transit.schemas import Passage, Pattern, Ride, RoutePoint, Section, SectionPoint, SectionTime, StopPairTime
from transit.sections import BIN_MIN, find_sections, section_roads, section_times
from transit.store import PATTERNS_PATH, ROADS_PATH, available_days, day_path, read_day, read_patterns, read_table
from transit.viewer.common import page

page(
    "Congestion map",
    "Average speed of the buses between every stop and the next: the length of the road over the average time it took them, waits at stops included. "
    "All lines that drive the same two stops over the same road count together. Point at a stretch for its figures.",
    "a street that stays red at night, or neighbouring stretches of one street with very different colours.",
    full_window=True,
)


@st.cache_resource(max_entries=1, show_spinner="Cutting the roads into stretches…")
def roads(written_at: int) -> tuple[DataFrame[Pattern], DataFrame[Section], DataFrame[SectionPoint]]:
    patterns = read_patterns()
    sections = find_sections(patterns)
    return patterns, sections, section_roads(sections, read_table(RoutePoint, ROADS_PATH))


@st.cache_resource(max_entries=40, show_spinner="Reading the day…")
def times_of(day: date, written_at: int, roads_written_at: int) -> DataFrame[SectionTime]:
    return section_times(read_day(StopPairTime, day), read_day(Passage, day), read_day(Ride, day), roads(roads_written_at)[1])


def clock(minute: int) -> str:
    return f"{minute // 60 % 24:02d}:{minute % 60:02d}"


days = available_days(StopPairTime)
with st.sidebar:
    day = st.selectbox("Day", [None, *reversed(days)], format_func=lambda d: f"{d:%a %d %b %Y}" if d else f"All {len(days)} days together")
    window = st.radio("Buses within", [20, 30, 60, 120], index=2, horizontal=True, format_func=lambda m: f"{m} min")
left, right = st.columns([3, 1], vertical_alignment="center", gap="large")
middle = left.select_slider("Time of day", range(4 * 60, 28 * 60 + 1, BIN_MIN), value=8 * 60, format_func=clock, key="time_of_day")
start = max(4 * 60, round((middle - window / 2) / BIN_MIN) * BIN_MIN)
end = min(start + window, 28 * 60)
# Streamlit fills a slider from its start to the handle. Here only the period that is averaged is filled.
a, b = (100 * (m - 4 * 60) / (24 * 60) for m in (start, end))
st.html(
    "<style>.st-key-time_of_day [role=group] > div > div:first-child {background: "
    f"linear-gradient(to right, #e7e7e7 {a:.2f}%, #257de0 {a:.2f}% {b:.2f}%, #e7e7e7 {b:.2f}%) !important}}</style>"
)

written_at = PATTERNS_PATH.stat().st_mtime_ns
patterns, sections, points = roads(written_at)
chosen = [times_of(d, day_path(StopPairTime, d).stat().st_mtime_ns, written_at) for d in ([day] if day else days)]
speeds = average_speeds(SectionTime.validate(pl.concat(chosen).group_by("section_id", "minute").sum().select(chosen[0].columns)), start, end)

ticks = list(SPEED_COLORS)
place = {v: 100 * (v - ticks[0]) / (ticks[-1] - ticks[0]) for v in ticks}
gradient = ", ".join(f"{c} {place[v]:.0f}%" for v, c in SPEED_COLORS.items())
labels = "".join(f"<span style='position:absolute; left:{place[v]:.0f}%; transform:translateX(-50%)'>{v}{'+' if v == ticks[-1] else ''}</span>" for v in ticks)
st.sidebar.caption(
    f"{clock(start)} to {clock(end)}: {speeds['rides'].sum():,} trips between stops on {speeds.height:,} stretches. "
    "A stretch is missing when no bus could be timed on it then."
)
right.html(
    f"<div style='font-size:13px; margin:0 14px'>km/h<div style='height:10px; border-radius:5px; background:linear-gradient(to right, {gradient})'></div>"
    f"<div style='position:relative; height:18px'>{labels}</div></div>"
)
# The map takes what is left of the window under the slider.
MAP = "[data-testid=stDeckGlJsonChart]"
st.html(
    f"<style>{MAP}, {MAP} > div:last-child, [data-testid=stFullScreenFrame]:has({MAP}), [data-testid=stElementContainer]:has({MAP}) "
    "{height: calc(100vh - 8.5rem) !important}</style>"
)
st.pydeck_chart(congestion_map(speeds, sections, points, patterns), height=760, key="congestion")

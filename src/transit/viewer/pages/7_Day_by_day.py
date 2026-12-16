import streamlit as st

from transit.plots import HOUR_OF_DAY, stretch_histograms_by_day, stretch_medians_by_day
from transit.schemas import RideQuality, StretchTime
from transit.store import available_days
from transit.viewer.common import figure, page, show
from transit.viewer.stretch import StretchChoice, pick_log, pick_resolution, pick_shown, pick_step, pick_stretch

page(
    "Day by day",
    "How alike the days are on one stretch. Click a day in a legend to hide it, or double-click to see it alone.",
    "a day far from all the others, at all hours.",
)
with st.sidebar:
    stretch = pick_stretch()
stretch.describe()
if stretch.times.is_empty():
    st.stop()
all_days = available_days(RideQuality)


@st.fragment
def medians(stretch: StretchChoice) -> None:
    with figure("Median through the day", "One line per day. A step with few rides is less certain: hover to see how many it has."):
        left, right = st.columns([3, 1])
        with left:
            step = pick_step("medians")
        with right:
            log = pick_log("medians")
        show(stretch_medians_by_day(stretch.times, stretch.of.measure, step, all_days, log), "medians")


@st.fragment
def histograms(stretch: StretchChoice) -> None:
    measure = stretch.of.measure
    with figure("Distribution within a period", "One line per day, of the rides that start within the period. Each point is the share of rides in one step of the resolution."):
        clock = [4 + i / 6 for i in range(24 * 6 + 1)]
        first, last = st.select_slider(
            "Period", clock, value=(clock[66], clock[90]), key="histograms_period",
            format_func=lambda h: f"{int(h + 1e-6) % 24:02d}:{round(h * 60) % 60:02d}",
        )  # fmt: skip
        times = StretchTime.validate(stretch.times.filter(HOUR_OF_DAY.is_between(first - 1e-6, last - 1e-6, closed="left")))
        if times.is_empty():
            st.info("No rides start within this period.")
            return
        left, middle, right = st.columns([2, 2, 1])
        with left:
            shown = pick_shown(times, measure, "histograms")
        with middle:
            resolution = pick_resolution(shown, measure, f"histograms_{stretch.key}")
        with right:
            log = pick_log("histograms")
        show(stretch_histograms_by_day(times, measure, resolution, all_days, shown, log), "histograms")


medians(stretch)
histograms(stretch)

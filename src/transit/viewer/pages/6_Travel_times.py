import polars as pl
import streamlit as st
from streamlit.elements.plotly_chart import PlotlyState

from transit.config import operator_name
from transit.plots import stretch_bands, stretch_height_map, stretch_scatter, stretch_swarm
from transit.quality import lines_on_stretch
from transit.viewer.columns import headings
from transit.viewer.common import figure, open_ride, page, show
from transit.viewer.stretch import StretchChoice, pick_log, pick_resolution, pick_shown, pick_step, pick_stretch

page(
    "Travel times on a stretch",
    "Any run of stops, for one line or for every line that drives it. Times run from arriving at one stop to arriving at "
    "the other, so waits at stops are included. From the first stop of a line, they run from its departure.",
    "no slowdown in the peaks, or single rides far from all the others.",
)
with st.sidebar:
    stretch = pick_stretch()
stretch.describe()
if stretch.times.is_empty():
    st.stop()
mixed = " Several days are mixed here." if len(stretch.of.days) > 1 else ""


def open_clicked(stretch: StretchChoice, event: PlotlyState) -> None:
    points = [p for p in event["selection"]["points"] if len(p["customdata"]) > 5]  # medians carry fewer values than rides
    if points:
        ride_id = int(points[0]["customdata"][0])
        open_ride(stretch.times.filter(pl.col("ride_id") == ride_id)["service_day"][0], ride_id)


# Each figure is a fragment: its controls redraw it alone.


@st.fragment
def every_ride(stretch: StretchChoice) -> None:
    measure = stretch.of.measure
    with figure("Every ride", "Click a point to open its ride."):
        left, right = st.columns([3, 1])
        with left:
            shown = pick_shown(stretch.times, measure, "rides")
        with right:
            log = pick_log("rides")
        fig = stretch_scatter(stretch.times, stretch.rides, stretch.of.line, measure, shown, log)
        open_clicked(stretch, st.plotly_chart(fig, width="stretch", on_select="rerun", selection_mode="points", key=f"rides_{stretch.key}"))


@st.fragment
def box_plots(stretch: StretchChoice) -> None:
    measure = stretch.of.measure
    with figure(
        "Box plots by time of day",
        "Each ride is a point, spread sideways where many took about the same time. The box holds the middle half of the rides, and needs 5 of them. Click a point to open its ride." + mixed,
    ):
        step = pick_step("box")
        left, right = st.columns([3, 1])
        with left:
            shown = pick_shown(stretch.times, measure, "box")
        with right:
            log = pick_log("box")
        fig = stretch_swarm(stretch.times, stretch.rides, stretch.of.line, measure, step, shown, log)
        open_clicked(stretch, st.plotly_chart(fig, width="stretch", on_select="rerun", selection_mode="points", key=f"box_{stretch.key}_{step}"))


@st.fragment
def height_map(stretch: StretchChoice) -> None:
    measure = stretch.of.measure
    with figure("Height map", "Each column is a histogram of one time step. Red means more of its rides took that long. A step with few rides is less certain: hover to see how many it has." + mixed):
        step = pick_step("map")
        left, middle, right = st.columns([2, 2, 1])
        with left:
            shown = pick_shown(stretch.times, measure, "map")
        with middle:
            resolution = pick_resolution(shown, measure, f"map_{stretch.key}")
        with right:
            log = pick_log("map")
        show(stretch_height_map(stretch.times, measure, step, resolution, shown, log), "height_map")


@st.fragment
def spread(stretch: StretchChoice) -> None:
    with figure(
        "Median and spread around each moment",
        "From the rides within a window that slides through the day. If a narrower window makes the band thinner, part of the spread was the change over time. The band needs 8 rides in the window." + mixed,
    ):
        left, right = st.columns([3, 1])
        with left:
            window = pick_step("band", "Window")
        with right:
            log = pick_log("band")
        show(stretch_bands(stretch.times, stretch.of.measure, window, log), "bands")


every_ride(stretch)
box_plots(stretch)
height_map(stretch)
spread(stretch)

if stretch.rides["line_key"].n_unique() > 1:
    with figure("The lines side by side", "Each line against the other lines in the same hour of the same day."):
        table = lines_on_stretch(stretch.times, stretch.rides).select(
            "short_name", pl.col("operator_ref").map_elements(operator_name, return_dtype=pl.String).alias("operator"),
            "long_name", pl.col("rides").alias("rides_timed"), "median_min", "against_others",
        )  # fmt: skip
        st.dataframe(table, hide_index=True, width="stretch", column_config=headings(table))

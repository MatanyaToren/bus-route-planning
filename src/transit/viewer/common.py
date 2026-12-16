"""Pieces shared by the viewer pages."""

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date
from pathlib import Path

import pandera.polars as pa
import plotly.graph_objects as go
import polars as pl
import streamlit as st
from pandera.typing.polars import DataFrame

from transit.config import MODES, isolated, operator_name
from transit.days import local_wall_clock
from transit.plots import MODE_LABEL
from transit.schemas import Ride, RideQuality
from transit.store import available_days, day_path, read_day
from transit.viewer.columns import headings

RIDE_PAGE = str(Path(__file__).parent / "pages" / "1_Ride.py")


def page(title: str, shows: str, trouble: str, full_window: bool = False) -> None:
    """Page header: what is shown, and what a problem would look like. A full-window page has it in the sidebar, to leave room."""
    st.set_page_config(page_title=title, layout="wide")
    for key in st.session_state:  # Streamlit forgets a widget's value on pages without it, unless it is set again
        if str(key).startswith("shared_"):
            st.session_state[key] = st.session_state[key]
    about = f"{shows}\n\n**A problem would look like:** {trouble}"
    if full_window:
        st.html("<style>.stMainBlockContainer {padding: 1.5rem 1.5rem 0.5rem !important} [data-testid=stMain] {overflow: hidden !important}</style>")
        st.sidebar.subheader(title)
        st.sidebar.expander("What is this?").markdown(about)
    else:
        st.title(title)
        st.markdown(about)
    if not available_days(RideQuality):
        st.warning("No processed days yet. Run `uv run python -m transit.pipeline --days ...` first.")
        st.stop()


@st.cache_resource(max_entries=24, show_spinner="Reading…")
def _load[S: pa.DataFrameModel](schema: type[S], day: date, written_at: int) -> DataFrame[S]:
    return read_day(schema, day)


def load[S: pa.DataFrameModel](schema: type[S], day: date) -> DataFrame[S]:
    """Kept in memory until the pipeline writes the table again."""
    return _load(schema, day, day_path(schema, day).stat().st_mtime_ns)


@contextmanager
def figure(title: str, caption: str = "") -> Iterator[None]:
    """A frame around one figure and the controls that belong to it alone."""
    with st.container(border=True):
        st.subheader(title)
        if caption:
            st.caption(caption)
        yield


def show(fig: go.Figure, key: str) -> None:
    st.plotly_chart(fig, width="stretch", key=key)


def pick_day() -> date:
    days = available_days(RideQuality)
    if st.session_state.get("day") not in days:
        st.session_state["day"] = days[-1]
    # A widget's own key is cleared when the page changes, so the choice is kept separately.
    day = st.selectbox("Day", days, index=days.index(st.session_state["day"]), format_func=lambda d: f"{d:%a %d %b %Y}")
    st.session_state["day"] = day
    return day


def pick_modes() -> list[str]:
    # Trains are off by default: their stop times are not usable yet.
    return st.multiselect("Mode", MODES, default=["bus", "light_rail"], format_func=lambda m: MODE_LABEL[m])


def pick_line(rides: DataFrame[Ride], key: str) -> str | None:
    """Choose a line by its number, operator and route. Busiest first."""
    lines = (
        rides.drop_nulls("line_key")
        .group_by("line_key")
        .agg(pl.len().alias("n"), pl.col("short_name", "long_name", "operator_ref").first())
        .sort("n", "line_key", descending=[True, False])
    )
    if lines.is_empty():
        st.info("No lines with a timetable here.")
        return None
    names = {
        k: f"{short or '–'} · {operator_name(op)} · {isolated(long)} · {n} rides"
        for k, n, short, long, op in lines.rows()
    }
    keys = list(names)

    def remember() -> None:
        st.session_state["line"] = st.session_state[key]

    # "line" may have been set elsewhere, by a link or a random ride, so the list follows it.
    if st.session_state.get("line") not in names:
        st.session_state["line"] = keys[0]
    st.session_state[key] = st.session_state["line"]
    return st.selectbox("Line", keys, format_func=names.__getitem__, key=key, on_change=remember)


def open_ride(day: date, ride_id: int) -> None:
    st.session_state["open_ride"] = (day, ride_id)
    st.switch_page(RIDE_PAGE)


def ride_table(rows: pl.DataFrame, day: date, key: str) -> None:
    """A sortable table. Selecting a row offers to open its ride. Needs a `ride_id` column."""
    times = [c for c, t in rows.schema.items() if t == pl.Datetime("us", "UTC")]
    shown = rows.with_columns(local_wall_clock(pl.col(c)) for c in times)
    picked = st.dataframe(shown, hide_index=True, on_select="rerun", selection_mode="single-row", key=key, width="stretch", column_config=headings(shown))
    chosen = picked["selection"]["rows"]
    if chosen:
        ride_id = int(rows["ride_id"][chosen[0]])
        if st.button(f"Open ride {ride_id}", type="primary", key=f"{key}_open"):
            open_ride(day, ride_id)
    else:
        st.caption("Select a row to open the ride.")

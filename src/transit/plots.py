"""Figures for the viewer. Each function takes typed tables and returns a plotly figure."""

import math
from datetime import date
from typing import Literal

import numpy as np
import pandera.polars as pa
import plotly.graph_objects as go
import polars as pl
from pandera.typing.polars import DataFrame
from plotly.subplots import make_subplots

from transit.config import MODES, ON_ROUTE_M, isolated, operator_name
from transit.days import local_wall_clock
from transit.schemas import (
    PASSAGE_STATUSES,
    ClassifiedLocation,
    CleaningAction,
    HiddenReport,
    PairSpeed,
    Passage,
    Pattern,
    PlannedCoverage,
    PlannedRide,
    Position,
    Ride,
    RoutePoint,
    StretchTime,
)

BLUE, ORANGE, AQUA, VIOLET = "#257de0", "#f47230", "#00b894", "#6a4ce2"
INK, INK_2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
GOOD, WARNING, CRITICAL, NEUTRAL = "#0aac23", "#fbb315", "#dc3c3d", "#9c9c9c"
BLUES = ["#f4f9ff", "#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]

MODE_COLOR = {"bus": BLUE, "light_rail": ORANGE, "train": AQUA}
MODE_LABEL = {"bus": "Bus", "light_rail": "Light rail", "train": "Train"}
STATUS_COLOR = {"timed": GOOD, "long_report_gap": WARNING, "detour": VIOLET, "no_report_on_one_side": CRITICAL}
STATUS_LABEL = {
    "timed": "timed",
    "long_report_gap": "unreliable, over 10 min between reports",
    "detour": "not timed, vehicle off its route",
    "no_report_on_one_side": "not timed, no report before or after it",
}
STATUS_SYMBOL = {"timed": "circle", "long_report_gap": "diamond", "detour": "square", "no_report_on_one_side": "x"}
ACTION_LABEL = {
    "repeated": "Repeated report, removed",
    "bad_clock": "Vehicle clock wrong, removed",
    "bad_coordinates": "Bad coordinates, removed",
    "line_not_in_timetable": "Line not in the timetable, removed",
    "far_in_time": "Far in time from its ride, removed",
    "off_route": "Off its route, not used",
    "used": "Used",
}

MAP_WIDTH_PX = 340  # narrower than the map is drawn, so the whole route fits
CUT_M = 500  # detours reach kilometres, which would flatten every box
CUT_S = 90

GAP_BINS = [0, 30, 60, 90, 120, 180, 300, 600]
GAP_LABELS = ["up to 30 s", "30–60 s", "60–90 s", "90–120 s", "2–3 min", "3–5 min", "5–10 min", "over 10 min"]


def _style(fig: go.Figure, x: str, y: str, height: int = 420) -> go.Figure:
    fig.update_layout(
        height=height,
        margin={"l": 10, "r": 10, "t": 40, "b": 10},
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
        font={"family": 'system-ui, -apple-system, "Segoe UI", sans-serif', "color": INK_2, "size": 12},
        legend={"orientation": "h", "y": 1.02, "yanchor": "bottom", "x": 0, "font": {"color": INK_2}},
        hoverlabel={"bgcolor": "#ffffff", "font": {"color": INK}},
        bargap=0.25,
    )
    axis = {"gridcolor": GRID, "linecolor": AXIS, "zeroline": False, "automargin": True}
    fig.update_xaxes(title_text=x, **axis)
    fig.update_yaxes(title_text=y, **axis)
    return fig


def _share_axis(fig: go.Figure, axis: str = "y") -> None:
    getattr(fig, f"update_{axis}axes")(tickformat=".0%", rangemode="tozero")


def _quantile_box(values: pl.DataFrame, by: str, value: str) -> pl.DataFrame:
    """5, 25, 50, 75 and 95% points per group, so the browser never receives the raw rows."""
    q = {name: pl.col(value).quantile(p) for name, p in (("p5", 0.05), ("p25", 0.25), ("p50", 0.5))}
    q |= {"p75": pl.col(value).quantile(0.75), "p95": pl.col(value).quantile(0.95)}
    return values.group_by(by).agg(**q, n=pl.len())


def _add_box(fig: go.Figure, box: pl.DataFrame, labels: list[str], color: str, name: str, horizontal: bool) -> None:
    stats = {"q1": box["p25"], "median": box["p50"], "q3": box["p75"], "lowerfence": box["p5"], "upperfence": box["p95"]}
    place = {"y": labels, "orientation": "h"} if horizontal else {"x": labels}
    fig.add_trace(
        go.Box(
            **{k: v.to_list() for k, v in stats.items()},
            **place,
            name=name,
            line={"color": color, "width": 2},
            fillcolor="rgba(37,125,224,0.12)" if color == BLUE else "rgba(102,102,102,0.10)",
            whiskerwidth=0.4,
        )
    )


# --- one ride ---------------------------------------------------------------------------


def _brackets(reports: pl.DataFrame, passages: pl.DataFrame) -> pl.DataFrame:
    """The two reports each stop time was interpolated between."""
    times = reports.select("t").sort("t")
    timed = passages.filter(pl.col("stop_time").is_not_null()).sort("stop_time")
    out = timed.join_asof(times.with_columns(after="t"), left_on="stop_time", right_on="t", strategy="forward")
    out = out.join_asof(times.with_columns(before="t"), left_on="stop_time", right_on="t")
    gap = pl.duration(microseconds=pl.col("report_gap_s") * 1_000_000)
    departs = pl.col("stop_sequence") == pl.col("stop_sequence").min()
    return out.with_columns(
        t_a=pl.when(departs).then("before").otherwise(pl.col("after") - gap),
        t_b=pl.when(departs).then(pl.col("before") + gap).otherwise("after"),
    )


@pa.check_types
def ride_diagram(
    classified: DataFrame[ClassifiedLocation], passages: DataFrame[Passage], stops: DataFrame[Pattern]
) -> go.Figure:
    """Distance along the road against local time for one ride: every raw report, and every estimated passage."""
    fig = go.Figure()
    rows = classified.sort("t").with_columns(local=local_wall_clock(pl.col("t")))
    used = rows.filter(pl.col("action") == "used")
    counter = rows.filter(pl.col("action").is_in(["used", "off_route"]), pl.col("vehicle_counter_m").is_not_null())
    fig.add_scatter(
        x=counter["local"], y=counter["vehicle_counter_m"], mode="lines", name="vehicle's own counter, not used",
        line={"color": NEUTRAL, "width": 1.5, "dash": "dot"}, hoverinfo="skip",
    )  # fmt: skip
    fig.add_scatter(
        x=used["local"], y=used["along_road_m"], mode="lines", line={"color": BLUE, "width": 2},
        opacity=0.35, showlegend=False, hoverinfo="skip",
    )  # fmt: skip
    for action, name, color, symbol in (("used", "report", BLUE, "circle"), ("off_route", "report off the route", VIOLET, "x")):
        some = rows.filter(pl.col("action") == action)
        if some.height:
            fig.add_scatter(
                x=some["local"], y=some["along_road_m"], mode="markers", name=name,
                marker={"size": 8, "color": color, "symbol": symbol, "line": {"color": "#ffffff", "width": 1}},
                customdata=some.select("location_id", "from_road_m").rows(),
                hovertemplate=name + " %{x|%H:%M:%S}<br>%{y:,.0f} m along, %{customdata[1]:,.0f} m from the road<br>id %{customdata[0]}<extra></extra>",
            )  # fmt: skip
    # A wrong counter can claim 100 km on a 10 km route. The axis follows the route.
    top = max([*stops["along_road_m"], *used["along_road_m"], 1.0]) * 1.05
    named = passages.join(stops.select("stop_sequence", "stop_name", at_m="along_road_m"), on="stop_sequence")

    bracket = _brackets(used, passages).join(stops.select("stop_sequence", at_m="along_road_m"), on="stop_sequence")
    bracket = bracket.with_columns(
        a=local_wall_clock(pl.col("t_a")),
        b=local_wall_clock(pl.col("t_b")),
    )
    xs = [v for a, b in bracket.select("a", "b").rows() for v in (a, b, None)]
    ys = [v for (d,) in bracket.select("at_m").rows() for v in (d, d, None)]
    fig.add_scatter(
        x=xs, y=ys, mode="lines+markers", name="from the report before to the report after", hoverinfo="skip",
        line={"color": AXIS, "width": 1.5}, marker={"symbol": "line-ns-open", "size": 6, "color": AXIS},
    )  # fmt: skip
    for status in PASSAGE_STATUSES:
        some = named.filter(pl.col("status") == status, pl.col("stop_time").is_not_null())
        if some.is_empty():
            continue
        fig.add_scatter(
            x=some.select(local_wall_clock(pl.col("stop_time")))["stop_time"], y=some["at_m"],
            mode="markers", name=f"stop {STATUS_LABEL[status]}",
            marker={"size": 9, "color": STATUS_COLOR[status], "symbol": STATUS_SYMBOL[status]},
            customdata=some.select("stop_sequence", "stop_name", "stop_code", "report_gap_s").rows(),
            hovertemplate="estimated %{x|%H:%M:%S}<br>stop %{customdata[0]} %{customdata[1]} (%{customdata[2]})"
            "<br>%{customdata[3]:.0f} s between the reports around it<extra></extra>",
        )  # fmt: skip
    _style(fig, "local time", "distance along the route, m", height=620)
    fig.update_yaxes(range=[-0.04 * top, top])
    return fig


@pa.check_types
def ride_map(
    classified: DataFrame[ClassifiedLocation],
    passages: DataFrame[Passage],
    stops: DataFrame[Pattern],
    road: DataFrame[RoutePoint],
) -> go.Figure:
    fig = go.Figure()
    fig.add_scattermap(
        lat=road["lat"], lon=road["lon"], mode="lines", name="official route",
        line={"color": NEUTRAL, "width": 4}, opacity=0.7, hoverinfo="skip",
    )  # fmt: skip
    reports = classified.filter(pl.col("action").is_in(["used", "off_route"])).sort("t")
    reports = reports.with_columns(local=local_wall_clock(pl.col("t")))
    placed = stops.join(passages.select("stop_sequence", "status"), on="stop_sequence", how="left")
    for status in PASSAGE_STATUSES:
        some = placed.filter(pl.col("status") == status)
        if some.height:
            fig.add_scattermap(
                lat=some["stop_lat"], lon=some["stop_lon"], mode="markers", name=f"stop {STATUS_LABEL[status]}",
                marker={"size": 13, "color": STATUS_COLOR[status], "opacity": 0.75},
                customdata=some.select("stop_sequence", "stop_name", "stop_code").rows(),
                hovertemplate="stop %{customdata[0]} %{customdata[1]} (%{customdata[2]})<extra></extra>",
            )  # fmt: skip
    for action, name, color in (("used", "report", BLUE), ("off_route", "report off the route", VIOLET)):
        some = reports.filter(pl.col("action") == action)
        if some.height:
            fig.add_scattermap(
                lat=some["lat"], lon=some["lon"], mode="markers", name=name, marker={"size": 8, "color": color},
                customdata=some.select(pl.col("local").dt.strftime("%H:%M:%S"), "along_road_m", "from_road_m").rows(),
                hovertemplate=name + " %{customdata[0]}<br>%{customdata[1]:,.0f} m along, %{customdata[2]:,.0f} m from the road<extra></extra>",
            )  # fmt: skip
    _fit_map(fig, pl.concat([reports["lat"], stops["stop_lat"]]), pl.concat([reports["lon"], stops["stop_lon"]]), 620)
    return fig


def _fit_map(fig: go.Figure, lat: pl.Series, lon: pl.Series, height: int) -> None:
    if lat.len() == 0:
        center, zoom = {"lat": 32.07, "lon": 34.82}, 10.0
    else:
        box = [float(v) for v in (lat.min(), lat.max(), lon.min(), lon.max())]  # pyright: ignore[reportArgumentType]
        # At zoom z the world is 512 * 2**z pixels wide. A degree of latitude is about 1.18 times taller here.
        across = (box[3] - box[2]) / MAP_WIDTH_PX
        down = 1.18 * (box[1] - box[0]) / (height - 220)  # the legend takes up to 160
        center = {"lat": (box[0] + box[1]) / 2, "lon": (box[2] + box[3]) / 2}
        zoom = min(15.0, math.log2(360 / (512 * max(across, down, 1e-6))))
    _style(fig, "", "", height)
    fig.update_layout(map={"style": "carto-positron", "center": center, "zoom": zoom})


# --- coverage ---------------------------------------------------------------------------


@pa.check_types
def missing_rides_heatmap(coverage: DataFrame[PlannedCoverage]) -> go.Figure:
    """Share of planned rides that never appeared, by operator and start hour. Dark means missing."""
    totals = (
        coverage.with_columns(hour=(pl.col("start_hour").cast(pl.Int64) - 4) % 24 + 4)
        .group_by("operator_ref", "hour")
        .agg(pl.col("planned", "observed").sum())
        .with_columns(missing=1 - pl.col("observed") / pl.col("planned"))
    )
    size = totals.group_by("operator_ref").agg(pl.col("planned").sum()).sort("planned")
    operators, hours = size["operator_ref"].to_list(), list(range(4, 28))
    cells = {(o, h): (m, p, s) for o, h, m, p, s in totals.select("operator_ref", "hour", "missing", "planned", "observed").rows()}
    nothing = (None, 0, 0)
    fig = go.Figure(
        go.Heatmap(
            x=[f"{h % 24:02d}" for h in hours],
            y=[operator_name(o) for o in operators],
            z=[[cells.get((o, h), nothing)[0] for h in hours] for o in operators],
            customdata=[[cells.get((o, h), nothing)[1:] for h in hours] for o in operators],
            colorscale=BLUES, zmin=0, zmax=1, xgap=2, ygap=2, hoverongaps=False,
            colorbar={"title": "missing", "tickformat": ".0%", "thickness": 12},
            hovertemplate="%{y}, starts at %{x}:00<br>%{z:.0%} missing<br>%{customdata[1]} of %{customdata[0]} seen<extra></extra>",
        )
    )  # fmt: skip
    _style(fig, "planned start hour", "", height=120 + 28 * len(operators))
    fig.update_xaxes(showgrid=False, type="category")
    fig.update_yaxes(showgrid=False)
    return fig


@pa.check_types
def report_gap_histogram(
    positions: DataFrame[Position], actions: DataFrame[CleaningAction], rides: DataFrame[Ride]
) -> go.Figure:
    """Time between consecutive reports of a ride, on or off its route, one panel per mode."""
    away = actions.filter(pl.col("action") == "off_route").select("ride_id", "t")
    gaps = (
        pl.concat([positions.select("ride_id", "t"), away]).join(rides.select("ride_id", "mode"), on="ride_id")
        .sort("ride_id", "t")
        .select("mode", gap=pl.col("t").diff().over("ride_id").dt.total_seconds())
        .drop_nulls()
        .with_columns(bin=pl.col("gap").clip(0, 309) // 10 * 10)
    )
    modes = [m for m in MODES if m in gaps["mode"].unique()]
    fig = make_subplots(cols=max(1, len(modes)), rows=1, shared_yaxes=True, subplot_titles=[MODE_LABEL[m] for m in modes])
    for i, mode in enumerate(modes, 1):
        one = gaps.filter(pl.col("mode") == mode)
        bars = one.group_by("bin").agg(n=pl.len()).with_columns(share=pl.col("n") / one.height).sort("bin")
        label = [f"{b}–{b + 10} s" if b < 300 else "over 300 s" for b in bars["bin"]]
        fig.add_bar(
            x=bars["bin"] + 5, y=bars["share"], width=8, marker_color=MODE_COLOR[mode], row=1, col=i, showlegend=False,
            customdata=list(zip(label, bars["n"])),
            hovertemplate="%{customdata[0]}<br>%{y:.1%} (%{customdata[1]:,} pairs of reports)<extra></extra>",
        )  # fmt: skip
    _style(fig, "seconds between reports (last bar: over 300)", "", height=340)
    _share_axis(fig)
    return fig


def _share_bars(counts: pl.DataFrame, kinds: list[str], labels: dict[str, str], colors: dict[str, str]) -> go.Figure:
    """Stacked shares per operator. `counts` has operator_ref, kind, n and total."""
    order = counts.group_by("operator_ref").agg(pl.col("total").first()).sort("total")["operator_ref"].to_list()
    fig = go.Figure()
    for kind in kinds:
        n = {o: (c, t) for o, c, t in counts.filter(pl.col("kind") == kind).select("operator_ref", "n", "total").rows()}
        pairs = [n.get(o, (0, 1)) for o in order]
        fig.add_bar(
            y=[operator_name(o) for o in order], x=[c / t for c, t in pairs], orientation="h", name=labels[kind],
            marker={"color": colors[kind], "line": {"color": "#ffffff", "width": 1}}, customdata=pairs,
            hovertemplate=f"%{{y}}<br>{labels[kind]}: %{{x:.1%}} (%{{customdata[0]:,}} of %{{customdata[1]:,}})<extra></extra>",
        )  # fmt: skip
    _style(fig, "", "", height=120 + 28 * len(order))
    fig.update_layout(barmode="stack")
    _share_axis(fig, "x")
    return fig


@pa.check_types
def status_bars(passages: DataFrame[Passage], rides: DataFrame[Ride]) -> go.Figure:
    """Share of timetable stops by result, per operator."""
    counts = (
        passages.join(rides.select("ride_id", "operator_ref"), on="ride_id")
        .group_by("operator_ref", kind="status")
        .agg(n=pl.len())
        .with_columns(total=pl.col("n").sum().over("operator_ref"))
    )
    return _share_bars(counts, PASSAGE_STATUSES, STATUS_LABEL, STATUS_COLOR)


# --- one line on one day ----------------------------------------------------------------


@pa.check_types
def line_diagram(
    positions: DataFrame[Position], planned: DataFrame[PlannedRide], stops: DataFrame[Pattern]
) -> go.Figure:
    """Every ride of a line on a day, with the planned departures along the bottom and the stops as grey lines."""
    fig = go.Figure()
    starts = planned.select(local=local_wall_clock(pl.col("start_time")))["local"]
    fig.add_scatter(
        x=starts, y=[0] * len(starts), mode="markers", name="planned departure",
        marker={"symbol": "triangle-up", "size": 11, "color": ORANGE},
        hovertemplate="planned %{x|%H:%M}<extra></extra>",
    )  # fmt: skip
    for at in stops["along_road_m"].drop_nulls():
        fig.add_hline(y=at, line={"color": GRID, "width": 1}, layer="below")
    seen = positions.sort("ride_id", "t").with_columns(local=local_wall_clock(pl.col("t")))
    first = True
    for (ride_id,), ride in seen.group_by("ride_id", maintain_order=True):
        x, y = [], []
        for at, distance, detour in ride.select("local", "along_road_m", "after_detour").rows():
            x += [None, at] if detour else [at]  # no line across a detour
            y += [None, distance] if detour else [distance]
        ids = [ride_id] * len(x)
        fig.add_scatter(
            x=x, y=y, mode="lines+markers", name="observed ride", legendgroup="observed", showlegend=first, customdata=ids,
            line={"color": BLUE, "width": 1.5}, marker={"size": 4, "color": BLUE}, opacity=0.75,
            hovertemplate="ride %{customdata}<br>%{x|%H:%M:%S}, %{y:,.0f} m<extra></extra>",
        )  # fmt: skip
        first = False
    return _style(fig, "local time", "distance along the route, m", height=640)


# --- the route --------------------------------------------------------------------------


@pa.check_types
def off_route_by_operator(positions: DataFrame[Position], actions: DataFrame[CleaningAction], rides: DataFrame[Ride]) -> go.Figure:
    """How far reports are from the road their line follows, whether they were used or not."""
    both = pl.concat([positions.select("ride_id", "from_road_m"), actions.filter(pl.col("action") == "off_route").select("ride_id", "from_road_m")])
    box = _quantile_box(both.join(rides, on="ride_id"), "operator_ref", "from_road_m").sort("n")
    labels = [f"{operator_name(o)} (median {m:,.0f} m)" for o, m in box.select("operator_ref", "p50").rows()]
    fig = go.Figure()
    _add_box(fig, box, labels, BLUE, "distance from the road", horizontal=True)
    _style(fig, "distance from the road, m (box: middle half, whiskers: 5–95%, cut at 500 m)", "", 120 + 30 * box.height)
    fig.add_vline(x=ON_ROUTE_M, line={"color": INK_2, "width": 1, "dash": "dot"}, annotation_text="used up to here")
    fig.update_xaxes(range=[0, CUT_M])
    fig.update_layout(showlegend=False)
    return fig


@pa.check_types
def off_route_map(actions: DataFrame[CleaningAction], rides: DataFrame[Ride]) -> go.Figure:
    """Places where many different rides were off their route, in squares of about 100 m."""
    spots = (
        actions.filter(pl.col("action") == "off_route", pl.col("from_road_m") < 3000)
        .join(rides.select("ride_id", "short_name"), on="ride_id")
        .group_by(y=(pl.col("lat") * 1000).round(), x=(pl.col("lon") * 1000).round())
        .agg(
            rides=pl.col("ride_id").n_unique(), median=pl.col("from_road_m").median(),
            lines=pl.col("short_name").drop_nulls().unique().sort().head(6).str.join(", "),
        )
        .sort("rides", descending=True).head(400)
        .with_columns(lat=pl.col("y") / 1000, lon=pl.col("x") / 1000)
    )  # fmt: skip
    fig = go.Figure(
        go.Scattermap(
            lat=spots["lat"], lon=spots["lon"], mode="markers",
            marker={"size": 11, "color": spots["rides"], "colorscale": BLUES[1:], "colorbar": {"title": "rides", "thickness": 12}},
            customdata=spots.select("rides", "median", "lines").rows(),
            hovertemplate="%{customdata[0]} rides off route here<br>median %{customdata[1]:.0f} m from their road<br>lines %{customdata[2]}<extra></extra>",
        )
    )  # fmt: skip
    _fit_map(fig, spots["lat"], spots["lon"], 620)
    return fig


# --- travel times -----------------------------------------------------------------------


type Measure = Literal["travel_time", "speed"]
MEASURE_TITLE: dict[Measure, str] = {"travel_time": "travel time, min", "speed": "speed, km/h"}
ENOUGH_FOR_A_MEDIAN = 3


def _measured(measure: Measure) -> pl.Expr:
    return pl.col("travel_s") / 60 if measure == "travel_time" else pl.col("speed_kmh")


_local = local_wall_clock(pl.col("started_at"))
HOUR_OF_DAY = (_local.dt.hour().cast(pl.Float64) - 4) % 24 + 4 + _local.dt.minute() / 60  # 4 to 28, like the service day


def _hour_axis(fig: go.Figure, title: str) -> None:
    ticks = list(range(4, 29, 2))
    fig.update_xaxes(title_text=title, tickvals=ticks, ticktext=[f"{h % 24:02d}" for h in ticks], range=[3.5, 28.5])


VALUE_TICKS = [m * 10.0**e for e in range(-1, 4) for m in (1, 2, 3, 5, 7)]  # for log scales, where plotly labels 20 as "2"


Shown = tuple[float, float]
"""Lowest and highest value on the axis, the same in every chart of a stretch."""


def shown_range(times: pl.DataFrame, measure: Measure, trim_percent: float) -> Shown:
    """The range of the values without the given percentage at each end."""
    values = times.select(v=_measured(measure)).filter(pl.col("v") > 0)["v"].to_numpy()
    if not len(values):
        return (1.0, 2.0)
    low, high = np.quantile(values, [trim_percent / 100, 1 - trim_percent / 100])
    return float(low) * 0.97, float(high) * 1.03


def _value_axis(fig: go.Figure, log: bool, shown: Shown | None, axis: Literal["x", "y"] = "y") -> None:
    """Without a range, the axis fits what is drawn."""
    update = fig.update_yaxes if axis == "y" else fig.update_xaxes
    if log:
        update(type="log", tickvals=VALUE_TICKS, ticktext=[f"{t:g}" for t in VALUE_TICKS], range=[math.log10(v) for v in shown] if shown else None)
    else:
        update(range=list(shown) if shown else None)


def _hourly_median(rows: pl.DataFrame, name: str, color: str) -> go.Scatter:
    hourly = (
        rows.group_by(h=pl.col("hour").floor().cast(pl.Int64)).agg(median=pl.col("value").median(), n=pl.len())
        .filter(pl.col("n") >= ENOUGH_FOR_A_MEDIAN).sort("h")
    )  # fmt: skip
    hourly = pl.DataFrame({"h": range(4, 28)}).join(hourly, on="h", how="left", maintain_order="left")  # gaps stay gaps
    return go.Scatter(
        x=hourly["h"] + 0.5, y=hourly["median"], mode="lines+markers", name=name,
        line={"color": color, "width": 2}, marker={"size": 8, "line": {"color": "#ffffff", "width": 1}},
        customdata=hourly.select(pl.col("h") % 24, "n").rows(),
        hovertemplate=name + "<br>%{y:.1f}, from %{customdata[0]:02.0f}:00, %{customdata[1]} rides<extra></extra>",
    )  # fmt: skip


def _with_lines(times: pl.DataFrame, rides: pl.DataFrame, measure: Measure) -> pl.DataFrame:
    return times.join(
        rides.select("ride_id", "line_key", "short_name", "operator_ref"), on="ride_id", maintain_order="left"
    ).with_columns(local=_local, value=_measured(measure), hour=HOUR_OF_DAY)


def _ride_points(some: pl.DataFrame, x: str, name: str, marker: dict[str, object]) -> go.Scatter:
    """One point per ride. Its customdata starts with the ride's id, which is how a click finds the ride."""
    return go.Scatter(
        x=some[x], y=some["value"], mode="markers", name=name, marker=marker,
        customdata=[
            (ride, str(day), at, gap, s / 60, v, f"{line or '–'} · {operator_name(op)}")
            for ride, day, at, gap, s, v, line, op in some.select(
                "ride_id", "service_day", pl.col("local").dt.strftime("%H:%M"),
                "max_stop_report_gap_s", "travel_s", "speed_kmh", "short_name", "operator_ref",
            ).rows()
        ],
        hovertemplate="line %{customdata[6]}<br>%{customdata[4]:.1f} min, %{customdata[5]:.0f} km/h<br>%{customdata[1]} at %{customdata[2]}"
        "<br>%{customdata[3]:.0f} s between the reports at its ends<br>ride %{customdata[0]}<extra></extra>",
    )  # fmt: skip


@pa.check_types
def stretch_scatter(times: DataFrame[StretchTime], rides: DataFrame[Ride], line_key: str, measure: Measure, shown: Shown, log: bool) -> go.Figure:
    """Every ride over the stretch by time of day, and the median of each hour.

    One line alone is darker where it was measured over a longer gap. Next to other lines, the chosen one stands out.
    The customdata of a ride starts with its id; that of a median has two values only.
    """
    rows = _with_lines(times, rides, measure)
    mine = rows.filter(pl.col("line_key") == line_key)
    others = rows.filter(pl.col("line_key") != line_key)
    fig = go.Figure()
    edge = {"color": "#ffffff", "width": 1}
    if others.is_empty():
        shade = {
            "size": 9, "color": mine["max_stop_report_gap_s"], "cmin": 0, "cmax": 300, "colorscale": BLUES[1:], "line": edge,
            "colorbar": {"title": "s between<br>reports", "thickness": 12},
        }  # fmt: skip
        fig.add_trace(_ride_points(mine, "hour", "one ride", shade))
        fig.add_trace(_hourly_median(mine, "median of the hour", ORANGE))
    else:
        fig.add_trace(_ride_points(others, "hour", "other lines", {"size": 7, "color": NEUTRAL, "opacity": 0.45}))
        fig.add_trace(_ride_points(mine, "hour", "this line", {"size": 9, "color": BLUE, "line": edge}))
        fig.add_trace(_hourly_median(rows, "median of the hour, all lines", ORANGE))
        fig.add_trace(_hourly_median(mine, "median of the hour, this line", BLUE))
    _style(fig, "", MEASURE_TITLE[measure])
    _hour_axis(fig, "local hour at the start of the stretch")
    _value_axis(fig, log, shown)
    return fig


@pa.check_types
def stop_pair_heatmap(
    speeds: DataFrame[PairSpeed], rides: DataFrame[Ride], stops: DataFrame[Pattern], measure: Measure
) -> go.Figure:
    """Each stop to the next (rows, in driving order) through the day (columns).

    Speed is shown as it is. Travel time is shown against that pair's own median over the whole day, since distances differ.
    Invisible markers over the cells make them clickable; their customdata starts with the stop the pair leaves from.
    """
    cells = (
        speeds.with_columns(hour=(pl.col("local_hour").cast(pl.Int64) - 4) % 24 + 4, usual=pl.col("travel_s").median().over("from_sequence"))
        .group_by("from_sequence", "hour")
        .agg(
            speed=pl.col("speed_kmh").median(), minutes=pl.col("travel_s").median() / 60,
            times_usual=(pl.col("travel_s").median() / pl.col("usual").first()), n=pl.len(),
        )
        .sort("from_sequence", "hour")  # a chart that changes on every redraw would forget the click
    )  # fmt: skip
    lines = dict(speeds.join(rides.select("ride_id", "line_key"), on="ride_id").group_by("from_sequence").agg(pl.col("line_key").n_unique()).rows())
    names = [f"{s}. {isolated((n or '')[:32])}" for s, n in stops.sort("stop_sequence").select("stop_sequence", "stop_name").rows()]
    order = stops.sort("stop_sequence")["stop_sequence"].to_list()
    rows, hours = {s: i for i, s in enumerate(order[:-1])}, list(range(4, 28))
    found = {(r["from_sequence"], r["hour"]): r for r in cells.iter_rows(named=True) if r["from_sequence"] in rows}
    if measure == "speed":
        values = [r["speed"] for r in found.values()]
        low, high = np.quantile(values, [0.05, 0.95]) if values else (0, 1)
        color = {"colorscale": BLUES[::-1], "zmin": low, "zmax": high, "colorbar": {"title": "km/h", "thickness": 12}}
        z = [[found[s, h]["speed"] if (s, h) in found else None for h in hours] for s in rows]
    else:
        color = {
            "colorscale": [[0, BLUE], [0.5, "#f0f0f0"], [1, ORANGE]], "zmin": -1, "zmax": 1,
            "colorbar": {"title": "against<br>its usual", "thickness": 12, "tickvals": [-1, 0, 1], "ticktext": ["half", "usual", "double"]},
        }  # fmt: skip
        z = [[math.log2(found[s, h]["times_usual"]) if (s, h) in found else None for h in hours] for s in rows]
    fig = go.Figure(go.Heatmap(x=hours, y=list(rows.values()), z=z, xgap=2, ygap=2, hoverinfo="skip", **color))
    fig.add_scatter(
        x=[h for _, h in found], y=[rows[s] for s, _ in found], mode="markers", showlegend=False,
        marker={"symbol": "square", "size": 20, "opacity": 0},
        customdata=[
            (s, names[rows[s]], names[rows[s] + 1], h % 24, r["minutes"], r["speed"], r["times_usual"], r["n"], lines[s])
            for (s, h), r in found.items()
        ],
        hovertemplate="%{customdata[1]}<br>to %{customdata[2]}<br>from %{customdata[3]:02.0f}:00, median of %{customdata[7]} rides"
        "<br>lines on this section: %{customdata[8]}"
        "<br>%{customdata[4]:.1f} min, %{customdata[5]:.0f} km/h<br>%{customdata[6]:.2f} times its usual travel time<extra></extra>",
    )  # fmt: skip
    _style(fig, "", "", height=110 + 22 * len(rows))
    _hour_axis(fig, "local hour at the first of the two stops")
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(showgrid=False, tickvals=list(rows.values()), ticktext=[f"{n} · {lines[s]} lines" if lines.get(s, 1) > 1 else n for s, n in zip(rows, names)], range=[len(rows) - 0.5, -0.5])
    return fig


ENOUGH_FOR_A_SPREAD = 8
ENOUGH_FOR_A_BOX = 5


def _resolution_edges(shown: Shown, resolution: float) -> np.ndarray:
    """Whole multiples of the resolution that cover the axis, in the unit of the axis."""
    edges = np.arange(math.floor(shown[0] / resolution), math.ceil(shown[1] / resolution) + 1) * resolution
    return np.maximum(edges, shown[0] / 2)  # zero has no place on a log scale


def _clock(hour: float) -> str:
    minutes = round(hour * 60)
    return f"{minutes // 60 % 24:02d}:{minutes % 60:02d}"


def _swarm_offsets(step: np.ndarray, level: np.ndarray, width: float) -> np.ndarray:
    """Spreads points of the same time step and height sideways from the middle: 0, +1, -1, +2, ... so a wide row is a common value."""
    offsets = np.zeros(len(step))
    for s in np.unique(step):
        inside = np.flatnonzero(step == s)
        rank = np.zeros(len(inside))
        for h in np.unique(level[inside]):
            row = level[inside] == h
            rank[row] = np.arange(row.sum())
        sides = np.where(rank % 2 == 1, 1, -1) * np.ceil(rank / 2)
        offsets[inside] = sides * min(SWARM_PITCH_H, 0.45 * width / max(1, np.abs(sides).max()))
    return offsets


SWARM_PITCH_H = 0.13
"""Sideways distance between neighbouring points, in hours: about the size of a point at the usual chart width."""


@pa.check_types
def stretch_swarm(
    times: DataFrame[StretchTime], rides: DataFrame[Ride], line_key: str, measure: Measure, step_min: int, shown: Shown, log: bool
) -> go.Figure:
    """Every ride, gathered into time steps and spread sideways where many took the same time, under a box plot of each step.

    Boxes hold the middle half of all rides in the step, whiskers reach the last ride within 1.5 box heights.
    """
    rows = _with_lines(times, rides, measure).filter(pl.col("value") > 0)
    fig = go.Figure()
    if rows.height:
        width = step_min / 60
        values, step = rows["value"].to_numpy(), np.floor((rows["hour"].to_numpy() - 4) / width + 1e-9).astype(int)
        middle = 4 + (step + 0.5) * width
        level = np.digitize(values, np.geomspace(*shown, 71) if log else np.linspace(*shown, 71))  # rows about one point high
        rows = rows.with_columns(x=pl.Series(middle + _swarm_offsets(step, level, width)))
        alone = rows["line_key"].n_unique() == 1
        if not alone:
            fig.add_trace(_ride_points(rows.filter(pl.col("line_key") != line_key), "x", "other lines", {"size": 5, "color": NEUTRAL, "opacity": 0.5}))
        fig.add_trace(_ride_points(rows.filter(pl.col("line_key") == line_key), "x", "one ride" if alone else "this line", {"size": 5, "color": BLUE, "opacity": 0.8}))
        boxes = []
        for s in np.unique(step):
            v = np.sort(values[step == s])
            if len(v) >= ENOUGH_FOR_A_BOX:
                q1, q2, q3 = np.quantile(v, [0.25, 0.5, 0.75])
                reach = 1.5 * (q3 - q1)
                boxes.append((4 + (s + 0.5) * width, q1, q2, q3, v[v >= q1 - reach][0], v[v <= q3 + reach][-1], len(v)))
        if boxes:
            x, q1, q2, q3, low, high, n = (list(c) for c in zip(*boxes))
            fig.add_box(
                x=x, q1=q1, median=q2, q3=q3, lowerfence=low, upperfence=high, width=0.8 * width, name="all rides in the step" if not alone else "box plot",
                line={"color": INK_2, "width": 1.3}, fillcolor="rgba(255,255,255,0.35)", hoverinfo="skip",
            )  # fmt: skip
            fig.add_scatter(
                x=x, y=q2, mode="lines", name="median", line={"color": ORANGE, "width": 2},
                customdata=[(_clock(c - width / 2), _clock(c + width / 2), k, a, b) for c, k, a, b in zip(x, n, q1, q3)],
                hovertemplate="%{customdata[0]}–%{customdata[1]}, %{customdata[2]} rides<br>median %{y:.1f}"
                "<br>middle half %{customdata[3]:.1f}–%{customdata[4]:.1f}<extra></extra>",
            )  # fmt: skip
    _style(fig, "", MEASURE_TITLE[measure], height=500)
    _hour_axis(fig, "local hour at the start of the stretch")
    _value_axis(fig, log, shown)
    return fig


@pa.check_types
def stretch_height_map(times: DataFrame[StretchTime], measure: Measure, step_min: int, resolution: float, shown: Shown, log: bool) -> go.Figure:
    """A histogram in every column: the share of the rides of that time step that took each time. Steps with few rides stay empty."""
    rows = times.select(hour=HOUR_OF_DAY, value=_measured(measure)).filter(pl.col("value") > 0)
    fig = go.Figure()
    if rows.height:
        hours, values = rows["hour"].to_numpy(), rows["value"].to_numpy()
        across = 4 + np.arange(24 * 60 // step_min + 1) * step_min / 60
        up = _resolution_edges(shown, resolution)
        n, _, _ = np.histogram2d(values, hours + 1e-9, bins=[up, across])
        total = n.sum(0)
        share = np.where((n > 0) & (total >= ENOUGH_FOR_A_BOX), n / np.maximum(total, 1), np.nan)
        if np.isfinite(share).any():
            fig.add_heatmap(
                x=across, y=up, z=share, colorscale=BLUES[1:], zmin=0, zmax=np.nanquantile(share, 0.98),
                colorbar={  # above the chart, so that its columns line up with the box plots
                    "title": {"text": "share of the step's rides ", "side": "top"}, "orientation": "h", "thickness": 10, "len": 0.3, "x": 0, "xanchor": "left",
                    "y": 1.02, "yanchor": "bottom", "tickformat": ".0%",
                },
                customdata=[
                    [(_clock(a), _clock(b), low, high, int(k), int(t)) for a, b, k, t in zip(across, across[1:], row, total)]
                    for low, high, row in zip(up, up[1:], n)
                ],
                hovertemplate="%{customdata[0]}–%{customdata[1]}<br>%{customdata[2]:.1f}–%{customdata[3]:.1f}: %{customdata[4]} of %{customdata[5]} rides (%{z:.0%})<extra></extra>",
                hoverongaps=False,
            )  # fmt: skip
    _style(fig, "", MEASURE_TITLE[measure])
    _hour_axis(fig, "local hour at the start of the stretch")
    fig.update_xaxes(showgrid=False)
    _value_axis(fig, log, shown)
    return fig


@pa.check_types
def stretch_bands(times: DataFrame[StretchTime], measure: Measure, window_min: int, log: bool) -> go.Figure:
    """Median and spread of the rides within a window that slides through the day, every ten minutes."""
    rows = times.select(hour=HOUR_OF_DAY, value=_measured(measure))
    hours, values = rows["hour"].to_numpy(), rows["value"].to_numpy()
    centres = np.arange(4, 28 + 1e-9, 1 / 6)
    near = [values[np.abs(hours - c) <= window_min / 120] for c in centres]
    marks = np.array([np.quantile(v, [0.1, 0.25, 0.5, 0.75, 0.9]) if len(v) >= ENOUGH_FOR_A_SPREAD else [np.nan] * 5 for v in near])
    fig = go.Figure()
    # A band is drawn per unbroken run of windows, so hours without enough rides stay empty.
    known = ~np.isnan(marks[:, 0])
    runs = [r for r in np.split(np.arange(len(centres)), np.flatnonzero(np.diff(known)) + 1) if known[r[0]]]
    for low, high, fill, name in ((0, 4, "rgba(37,125,224,0.15)", "8 of 10 rides"), (1, 3, "rgba(37,125,224,0.30)", "half of the rides")):
        for i, run in enumerate(runs):
            fig.add_scatter(
                x=np.concatenate([centres[run], centres[run][::-1]]), y=np.concatenate([marks[run, high], marks[run, low][::-1]]),
                fill="toself", fillcolor=fill, line={"width": 0}, mode="lines", hoverinfo="skip", name=name, legendgroup=name, showlegend=i == 0,
            )  # fmt: skip
    fig.add_scatter(
        x=centres, y=marks[:, 2], mode="lines", name="median", line={"color": BLUE, "width": 2},
        customdata=[(_clock(c), len(v), m[0], m[4]) for c, v, m in zip(centres, near, marks)],
        hovertemplate="around %{customdata[0]}, %{customdata[1]} rides<br>median %{y:.1f}<br>8 of 10 rides: %{customdata[2]:.1f}–%{customdata[3]:.1f}<extra></extra>",
    )  # fmt: skip
    _style(fig, "", MEASURE_TITLE[measure])
    _hour_axis(fig, "local hour at the start of the stretch")
    _value_axis(fig, log, None)
    return fig


DAY_COLORS = ["#257de0", "#f47230", "#00a383", "#dc3c3d", "#6a4ce2", "#8c5a2b", "#e055a8", "#5f6b76", "#9aa800", "#00b5d8"]
DAY_DASHES = ["solid", "dash", "dot"]
"""Ten colours, then the same ones dashed. A day keeps its look whichever other days are shown."""


@pa.check_types
def stretch_by_day(
    times: DataFrame[StretchTime], measure: Measure, step_min: int, start: float, end: float, resolution: float, all_days: list[date], shown: Shown, log: bool
) -> go.Figure:
    """Each day in its own colour: its median through the day, and the histogram of its rides that start between two hours.

    Both belong to one legend entry, so hiding a day hides it in both.
    """
    width = step_min / 60
    rows = times.with_columns(value=_measured(measure), hour=HOUR_OF_DAY).filter(pl.col("value") > 0)
    rows = rows.with_columns(step=((pl.col("hour") - 4) / width + 1e-9).floor().cast(pl.Int64))
    every = pl.DataFrame({"step": range(24 * 60 // step_min)})
    edges = _resolution_edges(shown, resolution)
    period = f"{_clock(start)}–{_clock(end)}"
    fig = make_subplots(rows=2, cols=1, vertical_spacing=0.14, subplot_titles=["Median of each time step", f"Rides that start {period}"])
    for day in rows["service_day"].unique().sort():
        of_day, name, look = rows.filter(pl.col("service_day") == day), f"{day:%a %d %b}", all_days.index(day)
        line = {"color": DAY_COLORS[look % len(DAY_COLORS)], "dash": DAY_DASHES[look // len(DAY_COLORS) % len(DAY_DASHES)], "width": 2}
        steps = of_day.group_by("step").agg(median=pl.col("value").median(), n=pl.len()).filter(pl.col("n") >= ENOUGH_FOR_A_MEDIAN)
        steps = every.join(steps, on="step", how="left", maintain_order="left")  # gaps stay gaps
        begins = 4 + steps["step"].to_numpy() * width
        fig.add_scatter(
            x=begins + width / 2, y=steps["median"], mode="lines+markers", marker={"size": 5}, line=line, name=name, legendgroup=name,
            customdata=[(_clock(h), _clock(h + width), n) for h, n in zip(begins, steps["n"])],
            hovertemplate=f"<b>{name}</b><br>" + "%{customdata[0]}–%{customdata[1]}, %{customdata[2]} rides<br>median %{y:.1f}<extra></extra>",
            row=1, col=1,
        )  # fmt: skip
        values = of_day.filter(pl.col("hour").is_between(start - 1e-6, end - 1e-6, closed="left"))["value"].to_numpy()
        if not len(values):
            continue
        n, _ = np.histogram(values, edges)
        bins = [(a, b, k) for a, b, k in zip(edges, edges[1:], n)]
        fig.add_scatter(
            # An outline that starts and ends at zero. Each value is drawn from the lower edge of its bin to the next.
            x=np.r_[edges[0], edges, edges[-1]], y=np.r_[0, n, n[-1], 0] / len(values), mode="lines", line={**line, "shape": "hv"},
            name=name, legendgroup=name, showlegend=False, customdata=[bins[0], *bins, bins[-1], bins[-1]],
            hovertemplate=f"<b>{name}</b>, {len(values)} rides, median {np.median(values):.1f}<br>"
            + "%{customdata[0]:.1f}–%{customdata[1]:.1f}: %{customdata[2]} rides<extra></extra>",
            row=2, col=1,
        )  # fmt: skip
    _style(fig, "", "", height=900)
    _value_axis(fig, log, None)
    _hour_axis(fig, "local hour at the start of the stretch")
    fig.update_yaxes(title_text=MEASURE_TITLE[measure], row=1, col=1)
    fig.update_xaxes(title_text=MEASURE_TITLE[measure], tickvals=None, ticktext=None, row=2, col=1)
    if log:
        ticks = [f"{t:g}" for t in VALUE_TICKS]
        fig.update_xaxes(type="log", tickvals=VALUE_TICKS, ticktext=ticks, range=[math.log10(v) for v in shown], row=2, col=1)
    else:
        fig.update_xaxes(range=list(shown), row=2, col=1)
    fig.update_yaxes(type="linear", tickvals=None, ticktext=None, tickformat=".0%", rangemode="tozero", title_text="share of the day's rides", row=2, col=1)
    fig.update_layout(legend={"orientation": "v", "x": 1.01, "xanchor": "left", "y": 1, "yanchor": "top", "groupclick": "togglegroup", "font": {"size": 13}})
    return fig


# --- cleaning, stop time accuracy, speeds ----------------------------------------------------


@pa.check_types
def cleaning_bars(actions: DataFrame[CleaningAction], rides: DataFrame[Ride], action: str, raw_rows: dict[int, int]) -> go.Figure:
    """Share of raw rows one rule touched, per operator. `raw_rows` is the total per operator."""
    touched = actions.filter(pl.col("action") == action).join(rides.select("ride_id", "operator_ref"), on="ride_id")
    n = dict(touched.group_by("operator_ref").agg(pl.len()).rows())
    order = sorted(raw_rows, key=lambda o: raw_rows[o])
    fig = go.Figure(
        go.Bar(
            y=[operator_name(o) for o in order], x=[n.get(o, 0) / raw_rows[o] for o in order], orientation="h", marker_color=BLUE,
            customdata=[(n.get(o, 0), raw_rows[o]) for o in order],
            hovertemplate="%{y}<br>%{x:.2%} (%{customdata[0]:,} of %{customdata[1]:,} rows)<extra></extra>",
        )
    )  # fmt: skip
    _style(fig, "share of raw rows", "", height=100 + 24 * len(order))
    _share_axis(fig, "x")
    fig.update_xaxes(tickformat=".1%")
    return fig


def _gap_label(column: str) -> pl.Expr:
    label = pl.lit(GAP_LABELS[0])
    for edge, name in zip(GAP_BINS[1:], GAP_LABELS[1:]):
        label = pl.when(pl.col(column) > edge).then(pl.lit(name)).otherwise(label)
    return label


def _error_figure(box: pl.DataFrame, labels: list[str], x: str, y: str, horizontal: bool, height: int) -> go.Figure:
    fig = go.Figure()
    _add_box(fig, box, labels, BLUE, "error", horizontal)
    _style(fig, x, y, height)
    fig.update_layout(showlegend=False)
    along = fig.update_xaxes if horizontal else fig.update_yaxes
    along(zeroline=True, zerolinecolor=INK_2, range=[-CUT_S, CUT_S])
    return fig


@pa.check_types
def error_by_report_gap(hidden: DataFrame[HiddenReport]) -> go.Figure:
    box = _quantile_box(hidden.with_columns(gap=_gap_label("report_gap_s")), "gap", "error_s")
    rows = {r["gap"]: r for r in box.iter_rows(named=True)}
    order = [g for g in GAP_LABELS if g in rows]
    ordered = pl.DataFrame([rows[g] for g in order]) if order else box
    labels = [f"{g}<br>n = {rows[g]['n']:,}" for g in order]
    return _error_figure(ordered, labels, "time between the reports before and after", "estimated minus true time, s", False, 420)


@pa.check_types
def error_by_operator(hidden: DataFrame[HiddenReport], rides: DataFrame[Ride]) -> go.Figure:
    box = _quantile_box(hidden.join(rides, on="ride_id"), "operator_ref", "error_s").sort("n")
    labels = [f"{operator_name(o)} ({n:,})" for o, n in box.select("operator_ref", "n").rows()]
    title = f"estimated minus true time, s (box: middle half, whiskers: 5–95%, cut at ±{CUT_S} s)"
    return _error_figure(box, labels, title, "", True, 120 + 30 * box.height)


@pa.check_types
def speed_by_hour(speeds: DataFrame[PairSpeed]) -> go.Figure:
    """Median speed between stops by hour, with the middle 80% shaded."""
    by_hour = speeds.with_columns(hour=(pl.col("local_hour").cast(pl.Int64) - 4) % 24 + 4)
    modes = [m for m in MODES if m in speeds["mode"].unique()]
    fig = make_subplots(cols=max(1, len(modes)), rows=1, subplot_titles=[MODE_LABEL[m] for m in modes])
    fills = {"bus": "rgba(37,125,224,0.15)", "light_rail": "rgba(244,114,48,0.15)", "train": "rgba(0,184,148,0.15)"}
    for i, mode in enumerate(modes, 1):
        q = (
            by_hour.filter(pl.col("mode") == mode).group_by("hour")
            .agg(p10=pl.col("speed_kmh").quantile(0.1), p50=pl.col("speed_kmh").median(), p90=pl.col("speed_kmh").quantile(0.9), n=pl.len())
            .filter(pl.col("n") >= 20).sort("hour")
        )  # fmt: skip
        fig.add_scatter(x=q["hour"], y=q["p90"], mode="lines", line={"width": 0}, hoverinfo="skip", showlegend=False, row=1, col=i)
        fig.add_scatter(
            x=q["hour"], y=q["p10"], mode="lines", line={"width": 0}, fill="tonexty", fillcolor=fills[mode],
            hoverinfo="skip", showlegend=False, row=1, col=i,
        )  # fmt: skip
        fig.add_scatter(
            x=q["hour"], y=q["p50"], mode="lines", line={"width": 2, "color": MODE_COLOR[mode]}, showlegend=False, row=1, col=i,
            customdata=q.select("p10", "p90", "n", pl.col("hour") % 24).rows(),
            hovertemplate="%{customdata[3]}:00<br>median %{y:.0f} km/h<br>10–90%: %{customdata[0]:.0f}–%{customdata[1]:.0f}<br>n = %{customdata[2]:,}<extra></extra>",
        )  # fmt: skip
    _style(fig, "local hour", "", height=360)
    fig.update_yaxes(title_text="km/h", col=1)
    fig.update_yaxes(rangemode="tozero")
    fig.update_xaxes(tickvals=list(range(4, 29, 4)), ticktext=[f"{h % 24:02d}" for h in range(4, 29, 4)])
    return fig


@pa.check_types
def speed_histogram(speeds: DataFrame[PairSpeed]) -> go.Figure:
    binned = speeds.with_columns(bin=(pl.col("speed_kmh").clip(0, 199) // 5 * 5).cast(pl.Int64))
    modes = [m for m in MODES if m in speeds["mode"].unique()]
    fig = make_subplots(cols=max(1, len(modes)), rows=1, subplot_titles=[MODE_LABEL[m] for m in modes])
    for i, mode in enumerate(modes, 1):
        one = binned.filter(pl.col("mode") == mode)
        bars = one.group_by("bin").agg(n=pl.len()).sort("bin")
        fig.add_bar(
            x=bars["bin"] + 2.5, y=bars["n"] / one.height, width=4, marker_color=MODE_COLOR[mode], showlegend=False, row=1, col=i,
            customdata=bars.select("bin", (pl.col("bin") + 5).alias("to"), "n").rows(),
            hovertemplate="%{customdata[0]}–%{customdata[1]} km/h<br>%{y:.1%} (%{customdata[2]:,})<extra></extra>",
        )  # fmt: skip
    _style(fig, "km/h between stops (last bar: 195 and over)", "", height=340)
    _share_axis(fig)
    return fig

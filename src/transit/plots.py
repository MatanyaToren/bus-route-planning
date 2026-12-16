"""Figures for the viewer. Each function takes typed tables and returns a plotly figure."""

import math

import numpy as np
import pandera.polars as pa
import plotly.graph_objects as go
import polars as pl
from pandera.typing.polars import DataFrame
from plotly.subplots import make_subplots

from transit.config import MODES, operator_name
from transit.days import local_wall_clock
from transit.schemas import (
    PASSAGE_STATUSES,
    ClassifiedLocation,
    CleaningAction,
    DistanceOffset,
    PairSpeed,
    Passage,
    PassageCheck,
    PlannedCoverage,
    Position,
    Ride,
    RideStop,
    StretchTime,
)

BLUE, ORANGE, AQUA, VIOLET = "#257de0", "#f47230", "#00b894", "#6a4ce2"
INK, INK_2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
GOOD, WARNING, CRITICAL, NEUTRAL = "#0aac23", "#fbb315", "#dc3c3d", "#9c9c9c"
BLUES = ["#f4f9ff", "#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]

MODE_COLOR = {"bus": BLUE, "light_rail": ORANGE, "train": AQUA}
MODE_LABEL = {"bus": "Bus", "light_rail": "Light rail", "train": "Train"}
STATUS_COLOR = {"ok": GOOD, "long_gap": WARNING, "not_bracketed": CRITICAL, "no_distance": NEUTRAL}
STATUS_LABEL = {
    "ok": "ok",
    "long_gap": "gap over 10 min",
    "not_bracketed": "no report on one side",
    "no_distance": "no distance in timetable",
}
STATUS_SYMBOL = {"ok": "circle", "long_gap": "diamond", "not_bracketed": "x", "no_distance": "circle-open"}
ACTION_LABEL = {
    "duplicate": "Repeated report, removed",
    "bad_clock": "Vehicle clock wrong, removed",
    "no_distance": "No distance, removed",
    "bad_coordinates": "Bad coordinates, removed",
    "clamped": "Small step back, held",
    "new_run": "Jump back, new run",
}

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


def _brackets(classified: DataFrame[ClassifiedLocation], passages: DataFrame[Passage]) -> pl.DataFrame:
    """The two reports each passage time was interpolated between."""
    reports = classified.filter(pl.col("run_id").is_not_null()).select("run_id", "t").sort("t")
    timed = passages.with_columns(at=pl.coalesce("t_arr", "t_dep")).filter(pl.col("at").is_not_null()).sort("at")
    out = timed.join_asof(
        reports.with_columns(t_a=pl.col("t")), left_on="at", right_on="t", by="run_id", check_sortedness=False
    )
    return out.join_asof(
        reports.with_columns(t_b=pl.col("t")),
        left_on="at",
        right_on="t",
        by="run_id",
        strategy="forward",
        check_sortedness=False,
    )


@pa.check_types
def ride_diagram(
    classified: DataFrame[ClassifiedLocation], passages: DataFrame[Passage], stops: DataFrame[RideStop]
) -> go.Figure:
    """Distance against local time for one ride: every raw report, and every estimated passage."""
    fig = go.Figure()
    rows = classified.sort("t").with_columns(local=local_wall_clock(pl.col("t")))
    kept = rows.filter(pl.col("run_id").is_not_null())

    for _, run in kept.group_by("run_id", maintain_order=True):
        fig.add_scatter(
            x=run["local"], y=run["clean_distance_m"], mode="lines", line={"color": BLUE, "width": 2},
            opacity=0.35, showlegend=False, hoverinfo="skip",
        )  # fmt: skip
    named = passages.join(stops.select("stop_sequence", "stop_name"), on="stop_sequence", how="left").with_columns(
        at_m=pl.col("shape_dist_m").fill_null(0), sched=local_wall_clock(pl.col("sched_arrival"))
    )
    if named.height:
        fig.add_scatter(
            x=named["sched"], y=named["at_m"], mode="markers", name="timetable",
            marker={"symbol": "line-ns-open", "size": 10, "color": NEUTRAL, "line": {"width": 2}},
            customdata=named.select("stop_sequence", "stop_name", "stop_code").rows(),
            hovertemplate="timetable %{x|%H:%M:%S}<br>stop %{customdata[0]} %{customdata[1]} (%{customdata[2]})<extra></extra>",
        )  # fmt: skip
    reports = kept.filter(pl.col("action") == "kept")
    fig.add_scatter(
        x=reports["local"], y=reports["raw_distance_m"], mode="markers", name="report",
        marker={"size": 8, "color": BLUE, "line": {"color": "#ffffff", "width": 1}},
        customdata=reports.select("location_id", "velocity").rows(),
        hovertemplate="report %{x|%H:%M:%S}<br>%{y:,.0f} m, speed field %{customdata[1]}<br>id %{customdata[0]}<extra></extra>",
    )  # fmt: skip
    looks = {"clamped": (VIOLET, "diamond-open"), "new_run": (VIOLET, "triangle-down")}
    looks |= {"no_distance": (INK, "x-thin-open"), "bad_coordinates": (INK, "square-open")}
    # Reports with a wrong clock are left out: they would stretch the time axis by minutes or years.
    for action, (color, symbol) in looks.items():
        some = rows.filter(pl.col("action") == action)
        if some.height:
            fig.add_scatter(
                x=some["local"], y=some["raw_distance_m"].fill_null(0), mode="markers", name=ACTION_LABEL[action],
                marker={"size": 11, "color": color, "symbol": symbol, "line": {"width": 2}},
                customdata=some.select("location_id", "raw_distance_m").rows(),
                hovertemplate=f"{ACTION_LABEL[action]}<br>%{{x|%H:%M:%S}}, %{{customdata[1]}} m<br>id %{{customdata[0]}}<extra></extra>",
            )  # fmt: skip

    bracket = _brackets(classified, passages).with_columns(
        at_m=pl.col("shape_dist_m").fill_null(0),
        a=local_wall_clock(pl.col("t_a")),
        b=local_wall_clock(pl.col("t_b")),
    )
    xs = [v for a, b in bracket.select("a", "b").rows() for v in (a, b, None)]
    ys = [v for (d,) in bracket.select("at_m").rows() for v in (d, d, None)]
    fig.add_scatter(
        x=xs, y=ys, mode="lines+markers", name="gap it was interpolated over", hoverinfo="skip",
        line={"color": AXIS, "width": 1.5}, marker={"symbol": "line-ns-open", "size": 6, "color": AXIS},
    )  # fmt: skip
    for status in PASSAGE_STATUSES:
        some = named.filter(pl.col("status") == status).with_columns(
            arr=local_wall_clock(pl.col("t_arr")), dep=local_wall_clock(pl.col("t_dep"))
        )
        some = some.with_columns(at=pl.coalesce("arr", "dep"), until=pl.coalesce("dep", "arr")).drop_nulls("at")
        if some.is_empty():
            continue
        fig.add_scatter(
            x=[v for a, b in some.select("at", "until").rows() for v in (a, b, None)],
            y=[v for (d,) in some.select("at_m").rows() for v in (d, d, None)],
            mode="lines+markers", name=f"passage, {STATUS_LABEL[status]}",
            line={"color": STATUS_COLOR[status], "width": 3},
            marker={"size": 9, "color": STATUS_COLOR[status], "symbol": STATUS_SYMBOL[status]},
            customdata=[
                v
                for seq, name, code, gap in some.select(
                    "stop_sequence", "stop_name", "stop_code", pl.max_horizontal("arr_gap_s", "dep_gap_s")
                ).rows()
                for v in ((seq, name, code, gap), (seq, name, code, gap), (None,) * 4)
            ],
            hovertemplate="passage %{x|%H:%M:%S}<br>stop %{customdata[0]} %{customdata[1]} (%{customdata[2]})"
            "<br>gap %{customdata[3]:.0f} s<extra></extra>",
        )  # fmt: skip
    _style(fig, "local time", "distance from start, m", height=620)
    return fig


@pa.check_types
def ride_map(
    classified: DataFrame[ClassifiedLocation], passages: DataFrame[Passage], stops: DataFrame[RideStop]
) -> go.Figure:
    fig = go.Figure()
    reports = (
        classified.filter(pl.col("run_id").is_not_null()).sort("t").with_columns(local=local_wall_clock(pl.col("t")))
    )
    fig.add_scattermap(
        lat=reports["lat"], lon=reports["lon"], mode="lines+markers", name="report",
        line={"color": BLUE, "width": 1.5}, marker={"size": 8, "color": BLUE},
        customdata=reports.select(pl.col("local").dt.strftime("%H:%M:%S"), "clean_distance_m").rows(),
        hovertemplate="report %{customdata[0]}<br>%{customdata[1]:,.0f} m<extra></extra>",
    )  # fmt: skip
    placed = stops.join(passages.select("stop_sequence", "status", "t_arr"), on="stop_sequence", how="left")
    for status in PASSAGE_STATUSES:
        some = placed.filter(pl.col("status") == status)
        if some.height:
            fig.add_scattermap(
                lat=some["stop_lat"], lon=some["stop_lon"], mode="markers", name=f"stop, {STATUS_LABEL[status]}",
                marker={"size": 13, "color": STATUS_COLOR[status], "opacity": 0.75},
                customdata=some.select("stop_sequence", "stop_name", "stop_code").rows(),
                hovertemplate="stop %{customdata[0]} %{customdata[1]} (%{customdata[2]})<extra></extra>",
            )  # fmt: skip
    _fit_map(fig, pl.concat([reports["lat"], stops["stop_lat"]]), pl.concat([reports["lon"], stops["stop_lon"]]), 620)
    return fig


def _fit_map(fig: go.Figure, lat: pl.Series, lon: pl.Series, height: int) -> None:
    if lat.len() == 0:
        center, zoom = {"lat": 32.07, "lon": 34.82}, 10.0
    else:
        box = [float(v) for v in (lat.min(), lat.max(), lon.min(), lon.max())]  # pyright: ignore[reportArgumentType]
        center = {"lat": (box[0] + box[1]) / 2, "lon": (box[2] + box[3]) / 2}
        zoom = min(15.0, math.log2(360 / max(box[1] - box[0], box[3] - box[2], 0.004)) - 0.1)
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
def gap_histogram(positions: DataFrame[Position], rides: DataFrame[Ride]) -> go.Figure:
    """Time between consecutive reports of a ride, one panel per mode."""
    gaps = (
        positions.join(rides.select("ride_id", "mode"), on="ride_id")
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
            hovertemplate="%{customdata[0]}<br>%{y:.1%} of gaps (%{customdata[1]:,})<extra></extra>",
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
    """Share of timetable stops by passage status, per operator."""
    counts = (
        passages.join(rides.select("ride_id", "operator_ref"), on="ride_id")
        .group_by("operator_ref", kind="status")
        .agg(n=pl.len())
        .with_columns(total=pl.col("n").sum().over("operator_ref"))
    )
    return _share_bars(counts, PASSAGE_STATUSES, STATUS_LABEL, STATUS_COLOR)


# --- one line on one day ----------------------------------------------------------------


@pa.check_types
def line_diagram(positions: DataFrame[Position], rides: DataFrame[Ride], stops: DataFrame[RideStop]) -> go.Figure:
    """Every ride of a line on a day, over the timetable."""
    fig = go.Figure()
    planned = (
        rides.select("ride_id", "gtfs_ride_id")
        .join(stops, on="gtfs_ride_id")
        .sort("ride_id", "stop_sequence")
        .with_columns(local=local_wall_clock(pl.col("sched_arrival")), at_m=pl.col("shape_dist_m").fill_null(0))
    )
    xs, ys = [], []
    for _, ride in planned.group_by("ride_id", maintain_order=True):
        xs += [*ride["local"], None]
        ys += [*ride["at_m"], None]
    fig.add_scatter(x=xs, y=ys, mode="lines", name="timetable", line={"color": AXIS, "width": 1}, hoverinfo="skip")
    seen = positions.sort("ride_id", "t").with_columns(local=local_wall_clock(pl.col("t")))
    first = True
    for (ride_id,), ride in seen.group_by("ride_id", maintain_order=True):
        x, y, ids = [], [], []
        for _, run in ride.group_by("run_id", maintain_order=True):
            x += [*run["local"], None]
            y += [*run["distance_m"], None]
            ids += [ride_id] * (run.height + 1)
        fig.add_scatter(
            x=x, y=y, mode="lines+markers", name="observed ride", legendgroup="observed", showlegend=first, customdata=ids,
            line={"color": BLUE, "width": 1.5}, marker={"size": 4, "color": BLUE}, opacity=0.75,
            hovertemplate="ride %{customdata}<br>%{x|%H:%M:%S}, %{y:,.0f} m<extra></extra>",
        )  # fmt: skip
        first = False
    return _style(fig, "local time", "distance from start, m", height=640)


# --- distance field ---------------------------------------------------------------------


@pa.check_types
def offset_by_operator(offsets: DataFrame[DistanceOffset], rides: DataFrame[Ride]) -> go.Figure:
    box = _quantile_box(offsets.join(rides, on="ride_id"), "operator_ref", "offset_m").sort("n")
    labels = [f"{operator_name(o)} ({n:,})" for o, n in box.select("operator_ref", "n").rows()]
    fig = go.Figure()
    _add_box(fig, box, labels, BLUE, "offset", horizontal=True)
    _style(fig, "vehicle's distance minus stop's distance, m (box: middle half, whiskers: 5–95%)", "", 120 + 30 * box.height)
    fig.update_xaxes(zeroline=True, zerolinecolor=INK_2)
    fig.update_layout(showlegend=False)
    return fig


@pa.check_types
def offset_along_line(offsets: DataFrame[DistanceOffset], stops: DataFrame[RideStop], rides: DataFrame[Ride]) -> go.Figure:
    at = (
        offsets.join(rides.select("ride_id", "gtfs_ride_id"), on="ride_id")
        .join(stops.select("gtfs_ride_id", "stop_sequence", "stop_name", "shape_dist_m"), on=["gtfs_ride_id", "stop_sequence"])
    )  # fmt: skip
    fig = go.Figure(
        go.Scatter(
            x=at["shape_dist_m"], y=at["offset_m"], mode="markers", marker={"size": 8, "color": BLUE, "opacity": 0.4},
            customdata=at.select("ride_id", "stop_sequence", "stop_name").rows(),
            hovertemplate="stop %{customdata[1]} %{customdata[2]}<br>offset %{y:.0f} m<br>ride %{customdata[0]}<extra></extra>",
        )
    )  # fmt: skip
    _style(fig, "stop's distance along the route, m", "offset, m")
    fig.update_yaxes(zeroline=True, zerolinecolor=INK_2)
    return fig


@pa.check_types
def worst_offset_map(offsets: DataFrame[DistanceOffset], stops: DataFrame[RideStop]) -> go.Figure:
    """The 300 stops whose median offset is furthest from zero, among stops passed at least 5 times."""
    place = stops.group_by("stop_code").agg(pl.col("stop_lat", "stop_lon", "stop_name").first())
    worst = (
        offsets.group_by("stop_code").agg(median=pl.col("offset_m").median(), n=pl.len()).filter(pl.col("n") >= 5)
        .sort(pl.col("median").abs(), descending=True).head(300).join(place, on="stop_code")
    )  # fmt: skip
    fig = go.Figure(
        go.Scattermap(
            lat=worst["stop_lat"], lon=worst["stop_lon"], mode="markers",
            marker={
                "size": 11, "color": worst["median"], "cmid": 0, "cmin": -500, "cmax": 500,
                "colorscale": [[0, "#1b64be"], [0.5, "#efefef"], [1, "#dc3c3d"]],
                "colorbar": {"title": "median, m", "thickness": 12},
            },
            customdata=worst.select("stop_name", "stop_code", "median", "n").rows(),
            hovertemplate="%{customdata[0]} (%{customdata[1]})<br>median offset %{customdata[2]:.0f} m over %{customdata[3]} passages<extra></extra>",
        )
    )  # fmt: skip
    _fit_map(fig, worst["stop_lat"], worst["stop_lon"], 560)
    return fig


# --- travel times -----------------------------------------------------------------------


@pa.check_types
def stretch_scatter(times: DataFrame[StretchTime], log: bool) -> go.Figure:
    """Every ride over the stretch by time of day, darker where it was measured over a longer gap."""
    rows = times.with_columns(local=local_wall_clock(pl.col("t_dep"))).with_columns(
        hour=(pl.col("local").dt.hour().cast(pl.Float64) - 4) % 24 + 4 + pl.col("local").dt.minute() / 60
    )
    fig = go.Figure(
        go.Scatter(
            x=rows["hour"], y=rows["travel_s"] / 60, mode="markers",
            marker={
                "size": 9, "color": rows["max_gap_s"], "cmin": 0, "cmax": 300, "colorscale": BLUES[1:],
                "colorbar": {"title": "gap, s", "thickness": 12}, "line": {"color": "#ffffff", "width": 1},
            },
            customdata=rows.select("ride_id", pl.col("service_day").cast(pl.String), pl.col("local").dt.strftime("%H:%M"), "max_gap_s").rows(),
            hovertemplate="%{y:.1f} min<br>%{customdata[1]} at %{customdata[2]}<br>gap %{customdata[3]:.0f} s<br>ride %{customdata[0]}<extra></extra>",
        )
    )  # fmt: skip
    _style(fig, "local hour at departure", "travel time, min")
    fig.update_xaxes(tickvals=list(range(4, 29, 2)), ticktext=[f"{h % 24:02d}" for h in range(4, 29, 2)])
    if log:
        fig.update_yaxes(type="log")
    else:
        fig.update_yaxes(rangemode="tozero")
    return fig


DAY_PARTS = {"06–09": (6, 9), "09–15": (9, 15), "15–19": (15, 19), "19–24": (19, 24)}


@pa.check_types
def stretch_histograms(times: DataFrame[StretchTime], log: bool) -> go.Figure:
    """Distribution of the same travel times in four parts of the day, on a shared axis."""
    minutes = times.with_columns(m=pl.col("travel_s") / 60).filter(pl.col("m") > 0)
    fig = make_subplots(rows=len(DAY_PARTS), cols=1, shared_xaxes=True, vertical_spacing=0.06)
    values = minutes["m"].to_numpy()
    if len(values):
        low, high = np.quantile(values, [0.0, 0.995])
        edges = np.geomspace(low, high, 31) if log else np.linspace(0, high, 31)
        for i, (name, (start, end)) in enumerate(DAY_PARTS.items(), 1):
            part = minutes.filter(pl.col("local_hour").is_between(start, end, closed="left"))["m"].to_numpy()
            n, _ = np.histogram(part, edges)
            middle = np.sqrt(edges[1:] * edges[:-1]) if log else (edges[1:] + edges[:-1]) / 2
            fig.add_bar(
                x=middle, y=n / max(1, len(part)), width=np.diff(edges) * 0.9, marker_color=BLUE, row=i, col=1, showlegend=False,
                customdata=[(a, b, c) for a, b, c in zip(edges[:-1], edges[1:], n)],
                hovertemplate="%{customdata[0]:.1f}–%{customdata[1]:.1f} min<br>%{customdata[2]} rides (%{y:.0%})<extra></extra>",
            )  # fmt: skip
    _style(fig, "", "", height=620)
    for i, name in enumerate(DAY_PARTS, 1):
        fig.update_yaxes(title_text=f"{name}", row=i, col=1)
    fig.update_xaxes(title_text="travel time, min", row=len(DAY_PARTS), col=1)
    if log:
        fig.update_xaxes(type="log")
    _share_axis(fig)
    return fig


# --- cleaning, passage check, speeds ----------------------------------------------------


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


@pa.check_types
def miss_by_gap(checks: DataFrame[PassageCheck]) -> go.Figure:
    box = _quantile_box(checks.with_columns(gap=_gap_label("gap_s")), "gap", "miss_m")
    rows = {r["gap"]: r for r in box.iter_rows(named=True)}
    order = [g for g in GAP_LABELS if g in rows]
    ordered = pl.DataFrame([rows[g] for g in order]) if order else box
    fig = go.Figure()
    _add_box(fig, ordered, [f"{g}<br>n = {rows[g]['n']:,}" for g in order], BLUE, "miss", horizontal=False)
    _style(fig, "gap the time was interpolated over", "distance from stop at passage, m")
    fig.update_layout(showlegend=False)
    fig.update_yaxes(rangemode="tozero")
    return fig


@pa.check_types
def miss_by_operator(checks: DataFrame[PassageCheck], rides: DataFrame[Ride]) -> go.Figure:
    box = _quantile_box(checks.join(rides, on="ride_id"), "operator_ref", "miss_m").sort("n")
    labels = [f"{operator_name(o)} ({n:,})" for o, n in box.select("operator_ref", "n").rows()]
    fig = go.Figure()
    _add_box(fig, box, labels, BLUE, "miss", horizontal=True)
    _style(fig, "distance from stop at passage, m (box: middle half, whiskers: 5–95%)", "", 120 + 30 * box.height)
    fig.update_layout(showlegend=False)
    fig.update_xaxes(rangemode="tozero")
    return fig


@pa.check_types
def speed_by_hour(speeds: DataFrame[PairSpeed]) -> go.Figure:
    """Median speed between stops by hour, with the middle 80% of traversals shaded."""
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
            customdata=bars.select("bin", pl.col("bin") + 5, "n").rows(),
            hovertemplate="%{customdata[0]}–%{customdata[1]} km/h<br>%{y:.1%} (%{customdata[2]:,})<extra></extra>",
        )  # fmt: skip
    _style(fig, "km/h between stops (last bar: 195 and over)", "", height=340)
    _share_axis(fig)
    return fig

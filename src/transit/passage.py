"""From raw vehicle positions to the time each ride passed each stop.

Each report is placed on the road its line follows, and passage times are interpolated along that road.
"""

from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import numpy as np
import pandera.polars as pa
import polars as pl
from numpy.typing import NDArray
from pandera.typing.polars import DataFrame

from transit.config import (
    AT_STOP_M,
    BRAKING_M_S2,
    CELL_KM,
    KM_PER_DEGREE_LAT,
    KM_PER_DEGREE_LON,
    LONG_GAP_S,
    MAX_CLOCK_AHEAD_S,
    MAX_SILENCE_S,
    ON_ROUTE_M,
)
from transit.days import day_part
from transit.route import Path, place_on_road, to_metres
from transit.schemas import ClassifiedLocation, CleaningAction, Location, Passage, Pattern, Position, Ride, RoutePoint

type Floats = NDArray[np.float64]
type Ints = NDArray[np.int64]
type Job = tuple[Floats, list[Floats]]

US_PER_S = 1_000_000
FEW_RIDES = 50


@pa.check_types
def classify_locations(
    locations: DataFrame[Location], rides: DataFrame[Ride], roads: DataFrame[RoutePoint]
) -> DataFrame[ClassifiedLocation]:
    """Decide for every raw row whether it is used, and place the usable ones on the road."""
    good_place = pl.col("lat").is_between(29, 34) & pl.col("lon").is_between(34, 36)
    clock_ahead = (pl.col("recorded_at") - pl.col("snapshot_at")).dt.total_seconds()
    unusable = (
        pl.when(clock_ahead > MAX_CLOCK_AHEAD_S)
        .then(pl.lit("bad_clock"))
        .when(~good_place.fill_null(False))
        .then(pl.lit("bad_coordinates"))
        .when(pl.col("pattern_id").is_null())
        .then(pl.lit("line_not_in_timetable"))
    )
    rows = (
        locations.join(rides.select("ride_id", "pattern_id"), on="ride_id", how="left")
        .sort("ride_id", "recorded_at", "id")
        .with_columns(action=unusable)
        .with_columns(usable=pl.col("action").is_null())
        .with_columns(first=pl.int_range(pl.len()).over("ride_id", "recorded_at", "usable") == 0)
        .with_columns(
            action=pl.when(pl.col("usable") & ~pl.col("first")).then(pl.lit("repeated")).otherwise(pl.col("action"))
        )
    )
    silence = pl.col("recorded_at").diff().over("ride_id").dt.total_seconds()
    reports = rows.filter(pl.col("action").is_null()).with_columns(
        part=((pl.col("ride_id").diff() != 0) | (silence > MAX_SILENCE_S)).fill_null(True).cum_sum().cast(pl.Int64)
    )
    placed = _kept_parts(reports.join(_place(reports, roads), on="id", maintain_order="left"))
    real_road = pl.col("pattern_id").is_in(roads.filter("has_road")["pattern_id"].unique().implode())
    away = real_road & (pl.col("from_road_m") > ON_ROUTE_M)
    return ClassifiedLocation.validate(
        rows.join(placed, on="id", how="left", maintain_order="left").select(
            pl.col("id").alias("location_id"),
            "ride_id",
            pl.col("recorded_at").alias("t"),
            "lat",
            "lon",
            "velocity",
            "vehicle_counter_m",
            "along_road_m",
            "from_road_m",
            pl.coalesce(
                "action",
                pl.when(~pl.col("in_kept_part"))
                .then(pl.lit("far_in_time"))
                .when(away)
                .then(pl.lit("off_route"))
                .otherwise(pl.lit("used")),
            ),
        )
    )


def _kept_parts(reports: pl.DataFrame) -> pl.DataFrame:
    """Marks, for each ride cut by long silences, the part that drove the most of the route: that part is the ride."""
    near = pl.col("along_road_m").filter(pl.col("from_road_m") <= ON_ROUTE_M)
    best = (
        reports.group_by("ride_id", "part")
        .agg(covered=(near.max() - near.min()).fill_null(0), n=pl.len())
        .sort("covered", "n", "part", descending=[True, True, False])
        .unique("ride_id", keep="first", maintain_order=True)
        .select("ride_id", kept_part="part")
    )
    marked = reports.join(best, on="ride_id", maintain_order="left")
    return marked.select("id", "along_road_m", "from_road_m", in_kept_part=pl.col("part") == pl.col("kept_part"))


def _place(reports: pl.DataFrame, roads: pl.DataFrame) -> pl.DataFrame:
    """Where each report is along its road, and how far from it. Reports are ordered by ride and time,
    and each `part` of a ride is placed on its own, so that a false part cannot pull a true one out of place."""
    corners = {
        p: to_metres(g["lat"].to_numpy(), g["lon"].to_numpy())
        for (p,), g in roads.sort("pattern_id", "point").group_by("pattern_id")
    }
    ids: list[pl.Series] = []
    jobs: list[Job] = []
    for (pattern,), same_road in reports.group_by("pattern_id", maintain_order=True):
        ids.append(same_road["id"])
        where = to_metres(same_road["lat"].to_numpy(), same_road["lon"].to_numpy())
        jobs.append((corners[pattern], [where[part] for _, part in slices(same_road["part"].to_numpy())]))
    if reports["ride_id"].n_unique() <= FEW_RIDES:
        found = [_place_rides(job) for job in jobs]
    else:
        with ProcessPoolExecutor(mp_context=get_context("spawn")) as pool:  # polars can hang after a fork
            found = list(pool.map(_place_rides, jobs, chunksize=8))
    if not found:
        return pl.DataFrame(schema={"id": pl.Int64, "along_road_m": pl.Float64, "from_road_m": pl.Float64})
    along, off = (np.concatenate(v) for v in zip(*found))
    return pl.DataFrame({"id": pl.concat(ids), "along_road_m": along, "from_road_m": off})


def _place_rides(job: Job) -> tuple[Floats, Floats]:
    corners, rides = job
    road = Path(corners)
    along, off = zip(*(place_on_road(ride, road) for ride in rides))
    return np.concatenate(along), np.concatenate(off)


@pa.check_types
def positions_from(classified: DataFrame[ClassifiedLocation]) -> DataFrame[Position]:
    on_the_road = classified.filter(pl.col("action").is_in(["used", "off_route"])).sort("ride_id", "t")
    seen_away = (pl.col("action") == "off_route").cast(pl.Int32).cum_sum().over("ride_id")
    return Position.validate(
        on_the_road.with_columns(away=seen_away)
        .filter(pl.col("action") == "used")
        .with_columns(after_detour=(pl.col("away").diff().over("ride_id") > 0).fill_null(False))
        .select(Position.empty().columns)
    )


@pa.check_types
def cleaning_actions(classified: DataFrame[ClassifiedLocation]) -> DataFrame[CleaningAction]:
    """The rows cleaning did not use."""
    return CleaningAction.validate(
        classified.filter(pl.col("action") != "used").select(CleaningAction.empty().columns)
    )


def _crossing(distance: Floats, t: Ints, detour: NDArray[np.bool_], stops: Floats, side: str) -> tuple[Floats, Floats, Floats]:
    """Time each stop is crossed, the gap it was interpolated over, and 1 if a detour lies in that gap.

    NaN where no report lies on one side of the stop.
    "left" gives arrival: between the last report before the stop and the first at or past it.
    "right" gives departure: between the last report at or before the stop and the first past it.
    """
    if len(distance) < 2:
        nothing = np.full(len(stops), np.nan)
        return nothing, nothing, nothing
    after = np.searchsorted(distance, stops, side=side)  # pyright: ignore[reportArgumentType, reportCallIssue]
    bracketed = (after > 0) & (after < len(distance))
    b = np.where(bracketed, after, 1)
    a = b - 1
    gap = (t[b] - t[a]).astype(float)
    step = np.where(bracketed, distance[b] - distance[a], 1.0)
    time = t[a] + (stops - distance[a]) / step * gap
    return tuple(np.where(bracketed, v, np.nan) for v in (time, gap, detour[b].astype(float)))  # pyright: ignore[reportReturnType]


def _kept_speed(arrival: Floats, raw: Floats, distance: Floats, t: Ints, standing: NDArray[np.bool_], stops: Floats, braking: float) -> Floats:
    """Arrivals in a gap between two reports where the second finds the bus standing at a stop: within AT_STOP_M, with a speed of 0.

    The bus came to that stop somewhere in the gap, and may have stood there for most of it. So it is taken to have kept the
    speed v it had between the two reports before, through any stop it passed on the way, and then to have slowed down at
    `braking` (m/s²) for the stop where it stands, which takes v / (2 braking) longer than driving on. No arrival is put later
    than it was by interpolation, so the stops keep their order.
    """
    if len(distance) < 3:
        return arrival
    first = np.searchsorted(distance, stops, side="left")  # pyright: ignore[reportArgumentType, reportCallIssue]
    b = np.clip(first, 2, len(distance) - 1)
    a = b - 1
    stands = standing[b] & (np.abs(raw[b] - distance[b]) <= AT_STOP_M) & np.isin(distance[b], stops)
    step, took = distance[a] - distance[a - 1], (t[a] - t[a - 1]).astype(float)
    moving = (first == b) & stands & (distance[a] < stops) & (step > 0) & (took > 0) & ~np.isnan(arrival)
    per_m = np.divide(took, step, out=np.full(len(stops), np.inf), where=moving)  # microseconds per metre
    speed = np.divide(US_PER_S, per_m, out=np.zeros(len(stops)), where=moving)  # metres per second
    brake = np.where(stops == distance[b], US_PER_S * speed / (2 * braking), 0.0)
    with np.errstate(invalid="ignore"):  # inf times 0 where nothing moves; those are not used
        kept = t[a] + np.where(moving, (stops - distance[a]) * per_m + brake, np.inf)
    return np.where(moving, np.minimum(arrival, kept), arrival)


def at_stops(distance: Floats, stops: Floats) -> Floats:
    """Reports close to a stop are put exactly at it, so that GPS noise there does not look like driving."""
    order = np.sort(stops)
    right = np.clip(np.searchsorted(order, distance), 1, max(len(order) - 1, 1))
    if len(order) < 2:
        return distance
    nearest = np.where(distance - order[right - 1] <= order[right] - distance, order[right - 1], order[right])
    return np.where(np.abs(nearest - distance) <= AT_STOP_M, nearest, distance)


def slices(keys: Ints) -> Iterator[tuple[int, slice]]:
    """The contiguous blocks of equal keys in a sorted array."""
    if len(keys) == 0:
        return
    starts = np.flatnonzero(np.r_[True, keys[1:] != keys[:-1]])
    for start, end in zip(starts, np.r_[starts[1:], len(keys)]):
        yield int(keys[start]), slice(int(start), int(end))


@pa.check_types
def passage_times(
    positions: DataFrame[Position], rides: DataFrame[Ride], patterns: DataFrame[Pattern], keep_speed: bool = True, braking: float = BRAKING_M_S2
) -> DataFrame[Passage]:
    """One row per ride and stop of its pattern. Rides without a pattern give no rows.

    A stop's time is the arrival, and at the first stop the departure, since vehicles wait there before setting off.
    There is no departure from the other stops: reports a minute apart cannot tell waiting from driving.
    Where the first report at a stop finds the bus standing there, the arrival is put earlier: see _kept_speed.
    keep_speed=False takes the time of that report instead, as before 18 December 2026, and braking=inf leaves out the slowing down;
    both only for comparing.
    A stop the vehicle may have skipped on a detour is not timed.
    """
    stop_rows = (
        rides.select("ride_id", "pattern_id", day="service_day")
        .join(patterns, on="pattern_id")
        .sort("ride_id", "stop_sequence")
        .with_columns(is_first=pl.col("stop_sequence") == pl.col("stop_sequence").min().over("ride_id"))
    )
    reports = positions.sort("ride_id", "t")
    report_t = reports["t"].dt.epoch("us").to_numpy()
    report_d = reports["along_road_m"].to_numpy()
    report_detour = reports["after_detour"].to_numpy()
    report_still = (reports["velocity"] == 0).fill_null(False).to_numpy()
    reports_of = dict(slices(reports["ride_id"].to_numpy()))

    n = stop_rows.height
    at = stop_rows["along_road_m"].to_numpy()
    is_first = stop_rows["is_first"].to_numpy()
    time, gap, away = (np.full(n, np.nan) for _ in range(3))
    for ride, here in slices(stop_rows["ride_id"].to_numpy()):
        rows = reports_of.get(ride)
        if rows is None:
            continue
        distance = at_stops(report_d[rows], at[here])
        arrival = _crossing(distance, report_t[rows], report_detour[rows], at[here], "left")
        if keep_speed:
            arrival = (_kept_speed(arrival[0], report_d[rows], distance, report_t[rows], report_still[rows], at[here], braking), *arrival[1:])
        departure = _crossing(distance, report_t[rows], report_detour[rows], at[here], "right")
        passed = ~np.isin(at[here], distance)  # no report at the stop: the bus is taken to have driven through, so it left when it came
        departure = (np.where(passed, arrival[0], departure[0]), *departure[1:])
        time[here], gap[here], away[here] = (np.where(is_first[here], d, a) for a, d in zip(arrival, departure))

    time[away == 1] = np.nan
    status = np.select(
        [away == 1, np.isnan(time), gap > LONG_GAP_S * US_PER_S],
        ["detour", "no_report_on_one_side", "long_report_gap"],
        default="timed",
    )

    def moment(values: Floats) -> pl.Series:
        us = pl.Series(values).fill_nan(None).round().cast(pl.Int64)
        return us.cast(pl.Datetime("us", "UTC"))

    def seconds(values: Floats) -> pl.Series:
        return pl.Series(values / US_PER_S).fill_nan(None)

    timed = stop_rows.with_columns(
            stop_time=moment(time),
            report_gap_s=seconds(gap),
            status=pl.Series(status, dtype=pl.String),
            cell_y=(pl.col("stop_lat") * KM_PER_DEGREE_LAT / CELL_KM).floor().cast(pl.Int32),
            cell_x=(pl.col("stop_lon") * KM_PER_DEGREE_LON / CELL_KM).floor().cast(pl.Int32),
    ).with_columns(day_part=day_part(pl.col("stop_time")))
    return Passage.validate(
        timed.select(Passage.empty().columns).sort("pattern_id", "stop_sequence", "stop_time")
    )

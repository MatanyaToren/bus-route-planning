"""From raw vehicle positions to the time each ride passed each stop.

Cleaning removes repeated and unusable reports and splits a ride into runs, within which the
distance travelled never decreases. Passage times are interpolated along distance inside one run.
"""

from collections.abc import Iterator

import numpy as np
import pandera.polars as pa
import polars as pl
from numpy.typing import NDArray
from pandera.typing.polars import DataFrame

from transit.config import (
    CELL_KM,
    KM_PER_DEGREE_LAT,
    KM_PER_DEGREE_LON,
    LONG_GAP_S,
    MAX_BACKWARD_NOISE_M,
    MAX_CLOCK_AHEAD_S,
)
from transit.days import day_part
from transit.schemas import ClassifiedLocation, CleaningAction, Location, Passage, Pattern, Position, Ride

type Floats = NDArray[np.float64]
type Ints = NDArray[np.int64]

US_PER_S = 1_000_000


@pa.check_types
def classify_locations(locations: DataFrame[Location]) -> DataFrame[ClassifiedLocation]:
    """Decide for every raw row whether it is kept, dropped, held back, or starts a new run."""
    good_place = pl.col("lat").is_between(29, 34) & pl.col("lon").is_between(34, 36)
    clock_ahead = (pl.col("recorded_at") - pl.col("snapshot_at")).dt.total_seconds()
    unusable = (
        pl.when(clock_ahead > MAX_CLOCK_AHEAD_S)
        .then(pl.lit("bad_clock"))
        .when(~good_place.fill_null(False))
        .then(pl.lit("bad_coordinates"))
        .when((pl.col("distance_m") >= 0).fill_null(False).not_())
        .then(pl.lit("no_distance"))
    )
    rows = (
        locations.sort("ride_id", "recorded_at", "id")
        .with_columns(action=unusable)
        .with_columns(usable=pl.col("action").is_null())
        .with_columns(first=pl.int_range(pl.len()).over("ride_id", "recorded_at", "usable") == 0)
        .with_columns(
            action=pl.when(pl.col("usable") & ~pl.col("first")).then(pl.lit("duplicate")).otherwise(pl.col("action"))
        )
    )
    reports = rows.filter(pl.col("action").is_null())
    distance, run, action = _split_into_runs(reports["ride_id"].to_numpy(), reports["distance_m"].to_numpy())
    decided = pl.DataFrame(
        {"id": reports["id"], "clean_distance_m": distance, "run_id": run, "decision": action},
        schema_overrides={"run_id": pl.Int32, "decision": pl.String},
    )
    return ClassifiedLocation.validate(
        rows.join(decided, on="id", how="left", maintain_order="left").select(
            pl.col("id").alias("location_id"),
            "ride_id",
            pl.col("recorded_at").alias("t"),
            "lat",
            "lon",
            "velocity",
            pl.col("distance_m").alias("raw_distance_m"),
            "clean_distance_m",
            "run_id",
            pl.coalesce("action", "decision"),
        )
    )


def _split_into_runs(ride: Ints, distance: Floats) -> tuple[list[float], list[int], list[str]]:
    """Reports are ordered by ride and time. The maximum restarts with every run, so this is a loop."""
    clean: list[float] = []
    runs: list[int] = []
    actions: list[str] = []
    current_ride, run, furthest = None, 0, 0.0
    for r, d in zip(ride.tolist(), distance.tolist()):
        action = "kept"
        if r != current_ride:
            current_ride, run, furthest = r, 0, d
        elif d >= furthest:
            furthest = d
        elif d >= furthest - MAX_BACKWARD_NOISE_M:
            action = "clamped"
        else:
            action, run, furthest = "new_run", run + 1, d
        clean.append(furthest)
        runs.append(run)
        actions.append(action)
    return clean, runs, actions


@pa.check_types
def positions_from(classified: DataFrame[ClassifiedLocation]) -> DataFrame[Position]:
    kept = classified.filter(pl.col("run_id").is_not_null())
    return Position.validate(
        kept.select("ride_id", "t", "lat", "lon", pl.col("clean_distance_m").alias("distance_m"), "velocity", "run_id")
    )


@pa.check_types
def clean_positions(locations: DataFrame[Location]) -> DataFrame[Position]:
    return positions_from(classify_locations(locations))


@pa.check_types
def cleaning_actions(classified: DataFrame[ClassifiedLocation]) -> DataFrame[CleaningAction]:
    """The rows cleaning removed or changed, or that started a new run."""
    return CleaningAction.validate(
        classified.filter(pl.col("action") != "kept").select(
            "location_id", "ride_id", "t", "action", "raw_distance_m", "clean_distance_m"
        )
    )


def _crossing(distance: Floats, t: Ints, stops: Floats, side: str) -> tuple[Floats, Floats]:
    """Time each stop distance is crossed, and the gap it was interpolated over. NaN if not bracketed.

    "left" gives arrival: between the last report before the stop and the first at or past it.
    "right" gives departure: between the last report at or before the stop and the first past it.
    """
    after = np.searchsorted(distance, stops, side=side)  # pyright: ignore[reportArgumentType, reportCallIssue]
    bracketed = (after > 0) & (after < len(distance))
    b = np.where(bracketed, after, 1)
    a = b - 1
    if len(distance) < 2:
        nothing = np.full(len(stops), np.nan)
        return nothing, nothing
    gap = (t[b] - t[a]).astype(float)
    step = np.where(bracketed, distance[b] - distance[a], 1.0)
    time = t[a] + (stops - distance[a]) / step * gap
    return np.where(bracketed, time, np.nan), np.where(bracketed, gap, np.nan)


def _slices(keys: Ints) -> Iterator[tuple[int, slice]]:
    """The contiguous blocks of equal keys in a sorted array."""
    if len(keys) == 0:
        return
    starts = np.flatnonzero(np.r_[True, keys[1:] != keys[:-1]])
    for start, end in zip(starts, np.r_[starts[1:], len(keys)]):
        yield int(keys[start]), slice(int(start), int(end))


@pa.check_types
def passage_times(
    positions: DataFrame[Position], rides: DataFrame[Ride], patterns: DataFrame[Pattern]
) -> DataFrame[Passage]:
    """One row per ride and stop of its pattern. Rides without a pattern give no rows."""
    stop_rows = (
        rides.select("ride_id", "pattern_id", day="service_day")
        .join(patterns, on="pattern_id")
        .sort("ride_id", "stop_sequence")
        .with_columns(
            is_first=pl.col("stop_sequence") == pl.col("stop_sequence").min().over("ride_id"),
            is_last=pl.col("stop_sequence") == pl.col("stop_sequence").max().over("ride_id"),
        )
    )
    reports = positions.sort("ride_id", "run_id", "t")
    report_t = reports["t"].dt.epoch("us").to_numpy()
    report_d = reports["distance_m"].to_numpy()
    report_run = reports["run_id"].cast(pl.Int64).to_numpy()
    reports_of = dict(_slices(reports["ride_id"].to_numpy()))

    n = stop_rows.height
    at = stop_rows["distance_m"].fill_null(float("nan")).to_numpy()
    needs_arrival = ~stop_rows["is_first"].to_numpy()
    needs_departure = ~stop_rows["is_last"].to_numpy()
    arr, dep, arr_gap, dep_gap = (np.full(n, np.nan) for _ in range(4))
    run_of = np.full(n, -1, dtype=np.int64)
    rank = np.zeros(n, dtype=np.int64)  # 0 nothing found, 1 one of two times missing, 2 complete

    for ride, here in _slices(stop_rows["ride_id"].to_numpy()):
        reports_here = reports_of.get(ride)
        if reports_here is None:
            continue
        for run, part in _slices(report_run[reports_here]):
            rows = slice(reports_here.start + part.start, reports_here.start + part.stop)
            a, a_gap = _crossing(report_d[rows], report_t[rows], at[here], "left")
            d, d_gap = _crossing(report_d[rows], report_t[rows], at[here], "right")
            has_a, has_d = ~np.isnan(a), ~np.isnan(d)
            complete = (has_a | ~needs_arrival[here]) & (has_d | ~needs_departure[here])
            run_rank = np.where(complete, 2, np.where(has_a | has_d, 1, 0))
            better = (run_rank > 0) & (run_rank >= rank[here])  # a later run wins a tie
            for whole, new in ((arr, a), (dep, d), (arr_gap, a_gap), (dep_gap, d_gap)):
                whole[here] = np.where(better, new, whole[here])
            run_of[here] = np.where(better, run, run_of[here])
            rank[here] = np.where(better, run_rank, rank[here])

    longest_gap = np.fmax(np.where(needs_arrival, arr_gap, np.nan), np.where(needs_departure, dep_gap, np.nan))
    status = np.select(
        [np.isnan(at), rank < 2, longest_gap > LONG_GAP_S * US_PER_S],
        ["no_distance", "not_bracketed", "long_gap"],
        default="ok",
    )

    def moment(values: Floats) -> pl.Series:
        us = pl.Series(values).fill_nan(None).round().cast(pl.Int64)
        return us.cast(pl.Datetime("us", "UTC"))

    def seconds(values: Floats) -> pl.Series:
        return pl.Series(values / US_PER_S).fill_nan(None)

    timed = stop_rows.with_columns(
            run_id=pl.Series(np.where(rank > 0, run_of, -1)).replace(-1, None).cast(pl.Int32),
            t_arr=moment(arr),
            t_dep=moment(dep),
            arr_gap_s=seconds(arr_gap),
            dep_gap_s=seconds(dep_gap),
            status=pl.Series(status, dtype=pl.String),
            cell_y=(pl.col("stop_lat") * KM_PER_DEGREE_LAT / CELL_KM).floor().cast(pl.Int32),
            cell_x=(pl.col("stop_lon") * KM_PER_DEGREE_LON / CELL_KM).floor().cast(pl.Int32),
    ).with_columns(day_part=day_part(pl.coalesce("t_arr", "t_dep")))
    return Passage.validate(
        timed.select(Passage.empty().columns).sort("pattern_id", "stop_sequence", pl.coalesce("t_arr", "t_dep"))
    )

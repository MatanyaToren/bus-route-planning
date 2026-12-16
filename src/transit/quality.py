"""Tables that describe how good the data is. The viewer draws these."""

import numpy as np
import pandera.polars as pa
import polars as pl
from numpy.typing import NDArray
from pandera.typing.polars import DataFrame

from transit.config import AREA, MAX_GPS_TO_STOP_M
from transit.days import local_hour, service_day
from transit.schemas import (
    ClassifiedLocation,
    DistanceOffset,
    PairSpeed,
    Passage,
    PassageCheck,
    Pattern,
    PlannedCoverage,
    PlannedRide,
    Position,
    Ride,
    RideQuality,
    StopPairTime,
    StretchTime,
)

EARTH_RADIUS_M = 6_371_000.0

type Floats = NDArray[np.float64]


def haversine_m(lat1: Floats, lon1: Floats, lat2: Floats, lon2: Floats) -> Floats:
    la1, lo1, la2, lo2 = (np.radians(v) for v in (lat1, lon1, lat2, lon2))
    h = np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin((lo2 - lo1) / 2) ** 2
    return 2 * EARTH_RADIUS_M * np.arcsin(np.sqrt(h))


@pa.check_types
def distance_offsets(
    positions: DataFrame[Position], rides: DataFrame[Ride], patterns: DataFrame[Pattern]
) -> DataFrame[DistanceOffset]:
    """The vehicle's own distance minus the stop's, at the report closest to the stop by GPS."""
    stops_of_ride = (
        rides.select("ride_id", "pattern_id")
        .join(patterns.filter(pl.col("distance_m").is_not_null()), on="pattern_id")
        .select("ride_id", "stop_sequence", "stop_code", "stop_lat", "stop_lon", "distance_m")
    )
    reports_of = positions.select("ride_id", "lat", "lon", "distance_m").partition_by("ride_id", as_dict=True)
    parts: list[pl.DataFrame] = []
    for ride, at in stops_of_ride.partition_by("ride_id", as_dict=True).items():
        reports = reports_of.get(ride)
        if reports is None:
            continue
        lat, lon, distance = (reports[c].to_numpy() for c in ("lat", "lon", "distance_m"))
        away = haversine_m(lat[:, None], lon[:, None], at["stop_lat"].to_numpy(), at["stop_lon"].to_numpy())
        nearest = away.argmin(axis=0)
        parts.append(
            at.select(
                "ride_id",
                "stop_sequence",
                "stop_code",
                gps_to_stop_m=pl.Series(away[nearest, np.arange(at.height)]),
                offset_m=pl.Series(distance[nearest]) - pl.col("distance_m"),
            )
        )
    if not parts:
        return DistanceOffset.empty()
    return DistanceOffset.validate(pl.concat(parts).filter(pl.col("gps_to_stop_m") <= MAX_GPS_TO_STOP_M))


@pa.check_types
def passage_check(
    positions: DataFrame[Position], passages: DataFrame[Passage], patterns: DataFrame[Pattern]
) -> DataFrame[PassageCheck]:
    """Where GPS puts the vehicle at the estimated passage time, as a distance from the stop."""
    timed = (
        passages.filter(pl.col("status").is_in(["ok", "long_gap"]))
        .join(patterns.select("pattern_id", "stop_sequence", "stop_lat", "stop_lon"), on=["pattern_id", "stop_sequence"])
        .with_columns(t=pl.coalesce("t_arr", "t_dep"), gap_s=pl.coalesce("arr_gap_s", "dep_gap_s"))
        .sort("t")
    )
    report = positions.select("ride_id", "run_id", "t", "lat", "lon").sort("t")
    before = report.rename({"lat": "lat_a", "lon": "lon_a"}).with_columns(t_a=pl.col("t"))
    after = report.rename({"lat": "lat_b", "lon": "lon_b"}).with_columns(t_b=pl.col("t"))
    near = timed.join_asof(before, on="t", by=["ride_id", "run_id"], strategy="backward", check_sortedness=False)
    near = near.join_asof(after, on="t", by=["ride_id", "run_id"], strategy="forward", check_sortedness=False)
    span = (pl.col("t_b") - pl.col("t_a")).dt.total_microseconds()
    part = pl.when(span > 0).then((pl.col("t") - pl.col("t_a")).dt.total_microseconds() / span).otherwise(0.0)
    near = near.with_columns(
        lat=pl.col("lat_a") + part * (pl.col("lat_b") - pl.col("lat_a")),
        lon=pl.col("lon_a") + part * (pl.col("lon_b") - pl.col("lon_a")),
    )
    miss = haversine_m(*(near[c].to_numpy() for c in ("lat", "lon", "stop_lat", "stop_lon")))
    return PassageCheck.validate(
        near.select("ride_id", "stop_sequence", "stop_code", miss_m=pl.Series(miss, dtype=pl.Float64), gap_s="gap_s")
    )


@pa.check_types
def ride_quality(
    classified: DataFrame[ClassifiedLocation],
    rides: DataFrame[Ride],
    passages: DataFrame[Passage],
    offsets: DataFrame[DistanceOffset],
    stops: DataFrame[Pattern],
) -> DataFrame[RideQuality]:
    """Buses are read only inside the study area, so only stops there count as planned."""
    action = pl.col("action")
    rows = classified.group_by("ride_id").agg(
        raw_rows=pl.len().cast(pl.Int64),
        duplicate_rows=(action == "duplicate").sum().cast(pl.Int64),
        dropped_rows=action.is_in(["bad_clock", "no_distance", "bad_coordinates"]).sum().cast(pl.Int64),
        clamped_rows=(action == "clamped").sum().cast(pl.Int64),
        backward_jumps=(action == "new_run").sum().cast(pl.Int64),
        reports=pl.col("run_id").is_not_null().sum().cast(pl.Int64),
    )
    gap = (
        classified.filter(pl.col("run_id").is_not_null())
        .sort("ride_id", "t")
        .select("ride_id", gap=pl.col("t").diff().over("ride_id").dt.total_seconds(fractional=True))
        .group_by("ride_id")
        .agg(median_gap_s=pl.col("gap").median(), max_gap_s=pl.col("gap").max())
    )
    covered = pl.col("mode") != "bus"
    covered |= pl.col("stop_lat").is_between(AREA["lat_min"], AREA["lat_max"]) & pl.col("stop_lon").is_between(
        AREA["lon_min"], AREA["lon_max"]
    )
    placed = passages.join(rides.select("ride_id", "mode"), on="ride_id").join(
        stops.select("pattern_id", "stop_sequence", "stop_lat", "stop_lon"), on=["pattern_id", "stop_sequence"]
    )
    timed = placed.filter(covered).group_by("ride_id").agg(
        stops_planned=pl.len().cast(pl.Int64), stops_ok=(pl.col("status") == "ok").sum().cast(pl.Int64)
    )
    offset = offsets.group_by("ride_id").agg(median_abs_offset_m=pl.col("offset_m").abs().median())
    return RideQuality.validate(
        rides.join(rows, on="ride_id")
        .join(gap, on="ride_id", how="left")
        .join(timed, on="ride_id", how="left")
        .join(offset, on="ride_id", how="left")
        .select(
            "ride_id",
            "service_day",
            local_hour(pl.col("scheduled_start")).alias("start_hour"),
            "mode",
            "operator_ref",
            "line_key",
            "short_name",
            pl.col("pattern_id").is_not_null().alias("has_timetable"),
            "raw_rows",
            "duplicate_rows",
            "dropped_rows",
            "clamped_rows",
            "reports",
            "backward_jumps",
            "median_gap_s",
            "max_gap_s",
            pl.col("stops_planned").fill_null(0),
            pl.col("stops_ok").fill_null(0),
            "median_abs_offset_m",
        )
    )


@pa.check_types
def planned_coverage(planned: DataFrame[PlannedRide], rides: DataFrame[Ride]) -> DataFrame[PlannedCoverage]:
    """A planned ride counts as observed when a ride of its line had the same scheduled start."""
    seen = rides.select("line_ref", start_time="scheduled_start", seen=pl.lit(True)).unique()
    return PlannedCoverage.validate(
        planned.join(seen, on=["line_ref", "start_time"], how="left")
        .group_by(
            service_day(pl.col("start_time")).alias("service_day"),
            local_hour(pl.col("start_time")).alias("start_hour"),
            "mode",
            "operator_ref",
        )
        .agg(planned=pl.len().cast(pl.Int64), observed=pl.col("seen").is_not_null().sum().cast(pl.Int64))
        .sort("service_day", "start_hour", "mode", "operator_ref")
    )


@pa.check_types
def stop_pair_times(passages: DataFrame[Passage], patterns: DataFrame[Pattern]) -> DataFrame[StopPairTime]:
    """Departure from one stop to arrival at the next, both timed well and inside the same run."""

    def following(column: str) -> pl.Expr:
        return pl.col(column).shift(-1).over("ride_id", order_by="stop_sequence")

    return StopPairTime.validate(
        passages.join(patterns.select("pattern_id", "stop_sequence", "distance_m"), on=["pattern_id", "stop_sequence"])
        .with_columns(
            to_code=following("stop_code"),
            next_m=following("distance_m"),
            next_arr=following("t_arr"),
            next_gap=following("arr_gap_s"),
            next_run=following("run_id"),
            next_status=following("status"),
        )
        .filter(
            pl.col("status") == "ok",
            pl.col("next_status") == "ok",
            pl.col("run_id") == pl.col("next_run"),
            pl.col("t_dep").is_not_null(),
            pl.col("next_arr").is_not_null(),
        )
        .select(
            "ride_id",
            "pattern_id",
            pl.col("day").alias("service_day"),
            local_hour(pl.col("t_dep")).alias("local_hour"),
            pl.col("stop_sequence").alias("from_sequence"),
            pl.col("stop_code").alias("from_code"),
            "to_code",
            (pl.col("next_m") - pl.col("distance_m")).alias("distance_m"),
            (pl.col("next_arr") - pl.col("t_dep")).dt.total_seconds(fractional=True).alias("travel_s"),
            pl.max_horizontal("dep_gap_s", "next_gap").alias("max_gap_s"),
        )
    )


@pa.check_types
def stretch_times(
    passages: DataFrame[Passage], from_sequence: int, to_sequence: int
) -> DataFrame[StretchTime]:
    """Travel time over a run of stops: from leaving the first to arriving at the last, in one run."""
    ok = passages.filter(pl.col("status") == "ok")
    start = ok.filter(pl.col("stop_sequence") == from_sequence).select("ride_id", "day", "run_id", "t_dep", "dep_gap_s")
    end = ok.filter(pl.col("stop_sequence") == to_sequence).select("ride_id", "run_id", "t_arr", "arr_gap_s")
    return StretchTime.validate(
        start.join(end, on=["ride_id", "run_id"])
        .drop_nulls(["t_dep", "t_arr"])
        .select(
            "ride_id",
            pl.col("day").alias("service_day"),
            "t_dep",
            local_hour(pl.col("t_dep")).alias("local_hour"),
            (pl.col("t_arr") - pl.col("t_dep")).dt.total_seconds(fractional=True).alias("travel_s"),
            pl.max_horizontal("dep_gap_s", "arr_gap_s").alias("max_gap_s"),
        )
    )


@pa.check_types
def pair_speeds(pairs: DataFrame[StopPairTime], rides: DataFrame[Ride]) -> DataFrame[PairSpeed]:
    """Speed between consecutive stops. Pairs under 50 m are left out: their times are mostly noise."""
    return PairSpeed.validate(
        pairs.filter(pl.col("travel_s") > 0, pl.col("distance_m") >= 50)
        .join(rides.select("ride_id", "mode", "operator_ref"), on="ride_id")
        .with_columns(speed_kmh=pl.col("distance_m") / pl.col("travel_s") * 3.6)
        .select(list(PairSpeed.empty().columns))
    )

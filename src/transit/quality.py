"""Tables that describe how good the data is. The viewer draws these."""

import pandera.polars as pa
import polars as pl
from pandera.typing.polars import DataFrame

from transit.config import AREA
from transit.days import local_hour, service_day
from transit.schemas import (
    ClassifiedLocation,
    HiddenReport,
    PairSpeed,
    Passage,
    Pattern,
    PlannedCoverage,
    PlannedRide,
    Position,
    Ride,
    RideQuality,
    StopPairTime,
    StretchTime,
)


def has_stop_time() -> pl.Expr:
    """Whether a passage has a good arrival. The first stop has none, so there it is the departure."""
    return pl.coalesce("arr_status", "dep_status") == "timed"


def stop_result() -> pl.Expr:
    """One word for a stop, out of the verdicts on its arrival and its departure."""
    arr, dep = pl.col("arr_status"), pl.col("dep_status")
    good = pl.sum_horizontal((arr == "timed").fill_null(False), (dep == "timed").fill_null(False))
    asked = pl.sum_horizontal(arr.is_not_null(), dep.is_not_null())
    return pl.when(good == asked).then(pl.lit("timed")).when(good > 0).then(pl.lit("one_side_timed")).otherwise(pl.coalesce(arr, dep))


@pa.check_types
def hidden_reports(positions: DataFrame[Position]) -> DataFrame[HiddenReport]:
    """Hides each report in turn and estimates it from its neighbours, exactly as passage times are estimated.

    This is the true error of interpolation, at about twice the usual gap. Only moving vehicles count: where
    a vehicle stands, the time of reaching a place is not defined by one report.
    """

    def near(column: str, step: int) -> pl.Expr:
        return pl.col(column).shift(step).over("ride_id", order_by="t")

    rows = positions.select(
        "ride_id",
        "t",
        d="along_road_m",
        d0=near("along_road_m", 1),
        d1=near("along_road_m", -1),
        before_s=(pl.col("t") - near("t", 1)).dt.total_seconds(fractional=True),
        after_s=(near("t", -1) - pl.col("t")).dt.total_seconds(fractional=True),
        detour=pl.col("after_detour") | near("after_detour", -1),
    ).filter(~pl.col("detour"), pl.col("d") > pl.col("d0"), pl.col("d1") > pl.col("d"))
    gap, length = pl.col("before_s") + pl.col("after_s"), pl.col("d1") - pl.col("d0")
    return HiddenReport.validate(
        rows.select(
            "ride_id",
            "t",
            report_gap_s=gap,
            error_m=pl.col("d0") + length * pl.col("before_s") / gap - pl.col("d"),
            error_s=gap * (pl.col("d") - pl.col("d0")) / length - pl.col("before_s"),
        )
    )


@pa.check_types
def ride_quality(
    classified: DataFrame[ClassifiedLocation],
    rides: DataFrame[Ride],
    passages: DataFrame[Passage],
    stops: DataFrame[Pattern],
) -> DataFrame[RideQuality]:
    """Buses are read only inside the study area, so only stops there count as planned.

    Gaps count reports off the route too: a bus on a detour that keeps reporting is not silent.
    """
    action = pl.col("action")
    rows = classified.group_by("ride_id").agg(
        raw_rows=pl.len().cast(pl.Int64),
        repeated_rows=(action == "repeated").sum().cast(pl.Int64),
        unusable_rows=action.is_in(["bad_clock", "bad_coordinates", "line_not_in_timetable", "far_in_time"]).sum().cast(pl.Int64),
        off_route_reports=(action == "off_route").sum().cast(pl.Int64),
        used_reports=(action == "used").sum().cast(pl.Int64),
    )
    gap = (
        classified.filter(action.is_in(["used", "off_route"]))
        .sort("ride_id", "t")
        .select("ride_id", gap=pl.col("t").diff().over("ride_id").dt.total_seconds(fractional=True))
        .group_by("ride_id")
        .agg(median_report_gap_s=pl.col("gap").median(), max_report_gap_s=pl.col("gap").max())
    )
    covered = pl.col("mode") != "bus"
    covered |= pl.col("stop_lat").is_between(AREA["lat_min"], AREA["lat_max"]) & pl.col("stop_lon").is_between(
        AREA["lon_min"], AREA["lon_max"]
    )
    placed = passages.join(rides.select("ride_id", "mode"), on="ride_id").join(
        stops.select("pattern_id", "stop_sequence", "stop_lat", "stop_lon"), on=["pattern_id", "stop_sequence"]
    )
    timed = placed.filter(covered).group_by("ride_id").agg(
        stops_planned=pl.len().cast(pl.Int64), stops_timed=has_stop_time().sum().cast(pl.Int64)
    )
    return RideQuality.validate(
        rides.join(rows, on="ride_id")
        .join(gap, on="ride_id", how="left")
        .join(timed, on="ride_id", how="left")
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
            "repeated_rows",
            "unusable_rows",
            "off_route_reports",
            "used_reports",
            "median_report_gap_s",
            "max_report_gap_s",
            pl.col("stops_planned").fill_null(0),
            pl.col("stops_timed").fill_null(0),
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
    """Departure from one stop to arrival at the next, where both of those are timed."""

    def following(column: str) -> pl.Expr:
        return pl.col(column).shift(-1).over("ride_id", order_by="stop_sequence")

    return StopPairTime.validate(
        passages.join(patterns.select("pattern_id", "stop_sequence", "along_road_m"), on=["pattern_id", "stop_sequence"])
        .with_columns(
            to_code=following("stop_code"),
            next_m=following("along_road_m"),
            next_arr=following("t_arr"),
            next_gap=following("arr_report_gap_s"),
            next_status=following("arr_status"),
        )
        .filter(
            pl.col("dep_status") == "timed",
            pl.col("next_status") == "timed",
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
            (pl.col("next_m") - pl.col("along_road_m")).alias("road_length_m"),
            (pl.col("next_arr") - pl.col("t_dep")).dt.total_seconds(fractional=True).alias("travel_s"),
            pl.max_horizontal("dep_report_gap_s", "next_gap").alias("max_stop_report_gap_s"),
        )
    )


@pa.check_types
def stretch_times(
    passages: DataFrame[Passage], from_sequence: int, to_sequence: int
) -> DataFrame[StretchTime]:
    """Travel time over a run of stops: from leaving the first to arriving at the last."""
    start = passages.filter(pl.col("stop_sequence") == from_sequence, pl.col("dep_status") == "timed").select("ride_id", "day", "t_dep", "dep_report_gap_s")
    end = passages.filter(pl.col("stop_sequence") == to_sequence, pl.col("arr_status") == "timed").select("ride_id", "t_arr", "arr_report_gap_s")
    return StretchTime.validate(
        start.join(end, on="ride_id")
        .drop_nulls(["t_dep", "t_arr"])
        .select(
            "ride_id",
            pl.col("day").alias("service_day"),
            "t_dep",
            local_hour(pl.col("t_dep")).alias("local_hour"),
            (pl.col("t_arr") - pl.col("t_dep")).dt.total_seconds(fractional=True).alias("travel_s"),
            pl.max_horizontal("dep_report_gap_s", "arr_report_gap_s").alias("max_stop_report_gap_s"),
        )
    )


@pa.check_types
def pair_speeds(pairs: DataFrame[StopPairTime], rides: DataFrame[Ride]) -> DataFrame[PairSpeed]:
    """Speed between consecutive stops. Pairs under 50 m are left out: their times are mostly noise."""
    return PairSpeed.validate(
        pairs.filter(pl.col("travel_s") > 0, pl.col("road_length_m") >= 50)
        .join(rides.select("ride_id", "mode", "operator_ref"), on="ride_id")
        .with_columns(speed_kmh=pl.col("road_length_m") / pl.col("travel_s") * 3.6)
        .select(list(PairSpeed.empty().columns))
    )

"""Tables that describe how good the data is. The viewer draws these."""

import pandera.polars as pa
import polars as pl
from pandera.typing.polars import DataFrame

from transit.config import AREA, SAME_ROAD_M
from transit.days import local_hour, service_day
from transit.schemas import (
    ClassifiedLocation,
    HiddenReport,
    LineOnStretch,
    PairSpeed,
    Passage,
    Pattern,
    PlannedCoverage,
    PlannedRide,
    Position,
    Ride,
    RideQuality,
    StopPairTime,
    StretchRun,
    StretchTime,
)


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
        stops_planned=pl.len().cast(pl.Int64), stops_timed=(pl.col("status") == "timed").sum().cast(pl.Int64)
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
    """Arrival to arrival at the next stop (from the first stop: departure to arrival), where both are timed."""

    def following(column: str) -> pl.Expr:
        return pl.col(column).shift(-1).over("ride_id", order_by="stop_sequence")

    return StopPairTime.validate(
        passages.join(patterns.select("pattern_id", "stop_sequence", "along_road_m"), on=["pattern_id", "stop_sequence"])
        .with_columns(
            to_code=following("stop_code"),
            next_m=following("along_road_m"),
            next_time=following("stop_time"),
            next_gap=following("report_gap_s"),
            next_status=following("status"),
        )
        .filter(
            pl.col("status") == "timed",
            pl.col("next_status") == "timed",
        )
        .select(
            "ride_id",
            "pattern_id",
            pl.col("day").alias("service_day"),
            local_hour(pl.col("stop_time")).alias("local_hour"),
            pl.col("stop_sequence").alias("from_sequence"),
            pl.col("stop_code").alias("from_code"),
            "to_code",
            (pl.col("next_m") - pl.col("along_road_m")).alias("road_length_m"),
            (pl.col("next_time") - pl.col("stop_time")).dt.total_seconds(fractional=True).alias("travel_s"),
            pl.max_horizontal("report_gap_s", "next_gap").alias("max_stop_report_gap_s"),
        )
    )


@pa.check_types
def same_stretch(
    patterns: DataFrame[Pattern], pattern_id: int, from_sequence: int, to_sequence: int
) -> DataFrame[StretchRun]:
    """Every pattern that drives the chosen run of stops: the same stops in the same order, over the same road.

    A pattern that starts at the first of these stops is left out, unless the chosen one does too: there the time is
    a departure, not an arrival.
    """
    placed = patterns.sort("pattern_id", "stop_sequence").with_columns(i=pl.int_range(pl.len()).over("pattern_id"))
    chosen = placed.filter(
        pl.col("pattern_id") == pattern_id, pl.col("stop_sequence").is_between(from_sequence, to_sequence)
    ).select("stop_code", k=pl.int_range(pl.len()), starts_here=pl.col("i").first() == 0, m="along_road_m")
    length = pl.col("m").last() - pl.col("m").first()
    found = (
        placed.join(chosen.with_columns(length=length), on="stop_code")
        .with_columns(begins=pl.col("i") - pl.col("k"))
        .sort("pattern_id", "begins", "k")
        .group_by("pattern_id", "begins", maintain_order=True)
        .agg(
            pl.len(),
            pl.col("stop_sequence").first().alias("from_sequence"),
            pl.col("stop_sequence").last().alias("to_sequence"),
            same_start=((pl.col("begins") == 0) == pl.col("starts_here")).first(),
            differs=(pl.col("along_road_m").last() - pl.col("along_road_m").first() - pl.col("length").first()).abs(),
        )
        .filter(pl.col("len") == chosen.height, "same_start", pl.col("differs") <= SAME_ROAD_M)
    )
    # A loop can drive the same stops twice. The chosen pattern keeps the chosen pass, others their first.
    mine = (pl.col("pattern_id") == pattern_id) & (pl.col("from_sequence") == from_sequence)
    return StretchRun.validate(
        found.sort(mine, "from_sequence", descending=[True, False])
        .unique("pattern_id", keep="first", maintain_order=True)
        .select("pattern_id", "from_sequence", "to_sequence")
    )


@pa.check_types
def same_pairs(
    pairs: DataFrame[StopPairTime], patterns: DataFrame[Pattern], pattern_id: int
) -> DataFrame[StopPairTime]:
    """Times of any line between consecutive stops of the chosen pattern, over the same road.

    `from_sequence` becomes that of the chosen pattern.
    """
    starts = patterns.group_by("pattern_id").agg(pl.col("stop_sequence").min().alias("start"))
    wanted = (
        patterns.filter(pl.col("pattern_id") == pattern_id)
        .sort("stop_sequence")
        .select(
            "pattern_id",
            from_code="stop_code",
            to_code=pl.col("stop_code").shift(-1),
            sequence="stop_sequence",
            length=pl.col("along_road_m").shift(-1) - pl.col("along_road_m"),
        )
        .drop_nulls()
        .with_columns(starts_here=pl.col("sequence") == pl.col("sequence").min())
    )
    mine = (pl.col("pattern_id") != pattern_id) | (pl.col("from_sequence") == pl.col("sequence"))
    return StopPairTime.validate(
        pairs.join(starts, on="pattern_id")
        .join(wanted.drop("pattern_id"), on=["from_code", "to_code"])
        .filter(
            mine,
            (pl.col("from_sequence") == pl.col("start")) == pl.col("starts_here"),
            (pl.col("road_length_m") - pl.col("length")).abs() <= SAME_ROAD_M,
        )
        .with_columns(from_sequence="sequence")
        .sort("ride_id", "from_sequence")
        .unique(["ride_id", "from_sequence"], keep="first", maintain_order=True)
        .select(list(StopPairTime.empty().columns))
    )


@pa.check_types
def lines_on_stretch(times: DataFrame[StretchTime], rides: DataFrame[Ride]) -> DataFrame[LineOnStretch]:
    """Each line's travel time, and how it compares with the other lines in the same hour of the same day."""
    cell = ["service_day", "local_hour"]
    named = times.join(rides.select("ride_id", "line_key", "short_name", "long_name", "operator_ref"), on="ride_id")
    others = (
        named.select("line_key", *cell, "ride_id")
        .join(named.select(*cell, other="line_key", s="travel_s"), on=cell)
        .filter(pl.col("other") != pl.col("line_key"))
        .group_by("ride_id")
        .agg(others_s=pl.col("s").median())
    )
    return LineOnStretch.validate(
        named.join(others, on="ride_id", how="left")
        .group_by("line_key")
        .agg(
            pl.col("short_name", "operator_ref", "long_name").first(),
            rides=pl.len().cast(pl.Int64),
            median_min=pl.col("travel_s").median() / 60,
            against_others=(pl.col("travel_s") / pl.col("others_s")).median(),
        )
        .sort("rides", "line_key", descending=[True, False])
        .select(list(LineOnStretch.empty().columns))
    )


@pa.check_types
def stretch_times(
    passages: DataFrame[Passage], patterns: DataFrame[Pattern], runs: DataFrame[StretchRun]
) -> DataFrame[StretchTime]:
    """Travel time and speed over a run of stops, arrival to arrival. A run from the first stop starts at its departure."""
    timed = (
        passages.filter(pl.col("status") == "timed")
        .join(patterns, on=["pattern_id", "stop_sequence"])
        .join(runs, on="pattern_id")
        .select("ride_id", "day", "stop_sequence", "from_sequence", "to_sequence", "stop_time", "report_gap_s", "along_road_m")
    )
    start = timed.filter(pl.col("stop_sequence") == pl.col("from_sequence"))
    end = timed.filter(pl.col("stop_sequence") == pl.col("to_sequence"))
    return StretchTime.validate(
        start.join(end, on="ride_id", suffix="_end")
        .with_columns(
            road_length_m=pl.col("along_road_m_end") - pl.col("along_road_m"),
            travel_s=(pl.col("stop_time_end") - pl.col("stop_time")).dt.total_seconds(fractional=True),
        )
        .filter(pl.col("travel_s") > 0)
        .select(
            "ride_id",
            pl.col("day").alias("service_day"),
            pl.col("stop_time").alias("started_at"),
            local_hour(pl.col("stop_time")).alias("local_hour"),
            "road_length_m",
            "travel_s",
            (pl.col("road_length_m") / pl.col("travel_s") * 3.6).alias("speed_kmh"),
            pl.max_horizontal("report_gap_s", "report_gap_s_end").alias("max_stop_report_gap_s"),
        )
        .sort("started_at", "ride_id")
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

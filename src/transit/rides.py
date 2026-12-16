"""Finds the rides in a day of snapshot files.

The Open Bus database merges separate rides when an operator sends no journey number, so rides
are defined here from the original reports instead.

Between rides a vehicle often sends one or two reports with journey number 0, a made-up start time and
sometimes another line. Those are not rides. They are told apart from real rides that lack a number by
one fact: their distance along the route never advances.
"""

from datetime import date

import pandera.polars as pa
import polars as pl
from pandera.typing.polars import DataFrame

from transit.config import AREA, RAIL_MODES
from transit.days import service_day_bounds
from transit.schemas import Line, Location, Ride, SnapshotReport
from transit.gtfs import mode_of, stable_id

NO_JOURNEY = "-0"
KEY = ["operator_ref", "line_ref", "journey_ref", "vehicle_ref", "scheduled_start"]


@pa.check_types
def observed_rides(reports: DataFrame[SnapshotReport], day: date) -> DataFrame[Ride]:
    """Rides scheduled to start in this service day and seen on rails or inside the study area."""
    inside = pl.col("lat").is_between(AREA["lat_min"], AREA["lat_max"])
    inside &= pl.col("lon").is_between(AREA["lon_min"], AREA["lon_max"])
    rides = (
        reports.filter(pl.col("scheduled_start").is_between(*service_day_bounds(day), closed="left"))
        .filter(pl.col("operator_ref").is_in(list(RAIL_MODES)) | inside)
        .group_by(KEY)
        .agg(advanced=(pl.col("vehicle_counter_m").max() > pl.col("vehicle_counter_m").min()).fill_null(False))
        .filter(pl.col("advanced") | ~pl.col("journey_ref").str.ends_with(NO_JOURNEY))
        .select(KEY)
        .sort(KEY)
    )
    names = [f"{op}|{line}|{journey}|{vehicle}|{start.isoformat()}" for op, line, journey, vehicle, start in rides.rows()]
    nothing = pl.lit(None, pl.String)
    return Ride.validate(
        rides.select(
            pl.Series("ride_id", [stable_id(n) for n in names], dtype=pl.Int64),
            pl.lit(day).alias("service_day"),
            pl.lit(None, pl.Int64).alias("pattern_id"),
            *KEY,
            pl.Series("mode", [mode_of(op) for op in rides["operator_ref"]], dtype=pl.String),
            nothing.alias("line_key"),
            nothing.alias("short_name"),
            nothing.alias("long_name"),
        )
    )


@pa.check_types
def with_lines(rides: DataFrame[Ride], lines: DataFrame[Line]) -> DataFrame[Ride]:
    """Adds each ride's stop pattern and line name, where the timetable has its line."""
    known = rides.drop("pattern_id", "line_key", "short_name", "long_name").join(
        lines, on="line_ref", how="left", maintain_order="left"
    )
    return Ride.validate(known.select(Ride.empty().columns))


@pa.check_types
def locations_of(reports: DataFrame[SnapshotReport], rides: DataFrame[Ride]) -> DataFrame[Location]:
    found = reports.join(rides.select("ride_id", *KEY), on=KEY)
    return Location.validate(found.select(Location.empty().columns).sort("ride_id", "recorded_at", "id"))

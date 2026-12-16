"""Schema of every table in the pipeline.

Tables read straight from the raw files check structure only (columns, types, keys), so that one
bad GPS value does not stop the pipeline. Computed tables also check values. `strict` forbids undeclared columns.
"""

from typing import Annotated

import pandera.polars as pa
import polars as pl
from pandera.api.polars.model_config import BaseConfig
from pandera.api.polars.types import PolarsData

from transit.config import DAY_PARTS, MAX_GPS_TO_STOP_M, MODES

UTC = Annotated[pl.Datetime, "us", "UTC"]

PASSAGE_STATUSES = ["ok", "long_gap", "not_bracketed", "no_distance"]
CLEANING_ACTIONS = ["duplicate", "bad_clock", "no_distance", "bad_coordinates", "clamped", "new_run"]
CALENDAR_KINDS = ["holiday", "school_vacation", "disruption"]


class Table(pa.DataFrameModel):
    class Config(BaseConfig):
        strict = True


def _check(data: PolarsData, condition: pl.Expr) -> pl.LazyFrame:
    return data.lazyframe.select(condition.alias("ok"))


# --- read from the raw files: structure is checked, odd values are left for cleaning ------


class Location(Table):
    """One vehicle report of a ride in the study. Open Bus repeats a report until a new one arrives."""

    id: int
    ride_id: int
    snapshot_at: UTC = pa.Field(description="when Open Bus received it")
    recorded_at: UTC = pa.Field(description="when the vehicle says it was measured")
    lat: float = pa.Field(nullable=True)
    lon: float = pa.Field(nullable=True)
    distance_m: float = pa.Field(nullable=True, description="distance from journey start")
    velocity: float = pa.Field(nullable=True)

    class Config(Table.Config):
        unique = ["id"]


class SnapshotReport(Table):
    """One row of a snapshot file, before it is matched to a ride."""

    id: int
    snapshot_at: UTC
    recorded_at: UTC
    operator_ref: int
    line_ref: int
    journey_ref: str
    vehicle_ref: str
    scheduled_start: UTC
    lat: float = pa.Field(nullable=True)
    lon: float = pa.Field(nullable=True)
    distance_m: float = pa.Field(nullable=True)
    velocity: float = pa.Field(nullable=True)

    class Config(Table.Config):
        unique = ["id"]


class Ride(Table):
    """One observed ride: an operator, line, journey number, vehicle and scheduled start."""

    ride_id: int = pa.Field(description="hash of the five columns that define the ride")
    service_day: pl.Date
    pattern_id: int = pa.Field(nullable=True)
    operator_ref: int
    line_ref: int
    journey_ref: str
    vehicle_ref: str
    scheduled_start: UTC
    mode: str = pa.Field(isin=MODES)
    line_key: str = pa.Field(nullable=True, description="operator|mkt|direction|alternative, stable between days")
    short_name: str = pa.Field(nullable=True)
    long_name: str = pa.Field(nullable=True)

    class Config(Table.Config):
        unique = ["ride_id"]


class Pattern(Table):
    """One stop of one distinct stop sequence."""

    pattern_id: int = pa.Field(description="hash of the ordered stop codes and their distances")
    stop_sequence: int
    stop_code: int
    stop_name: str = pa.Field(nullable=True)
    stop_lat: float
    stop_lon: float
    distance_m: float = pa.Field(nullable=True, ge=0)

    class Config(Table.Config):
        unique = ["pattern_id", "stop_sequence"]


class Line(Table):
    """A line as the timetable had it on one day, with its stop pattern."""

    line_ref: int
    pattern_id: int
    line_key: str
    short_name: str = pa.Field(nullable=True)
    long_name: str = pa.Field(nullable=True)

    class Config(Table.Config):
        unique = ["line_ref"]


class PlannedRide(Table):
    """One ride in the timetable, on a line that was observed that day."""

    gtfs_ride_id: int
    operator_ref: int
    line_ref: int
    mode: str = pa.Field(isin=MODES)
    start_time: UTC

    class Config(Table.Config):
        unique = ["gtfs_ride_id"]


# --- computed: values are checked too ------------------------------------------------------


class Position(Table):
    """One cleaned vehicle report. Distance never decreases within a run."""

    ride_id: int
    t: UTC
    lat: float = pa.Field(ge=29, le=34)
    lon: float = pa.Field(ge=34, le=36)
    distance_m: float = pa.Field(ge=0)
    velocity: float = pa.Field(nullable=True)
    run_id: pl.Int32 = pa.Field(ge=0)

    class Config(Table.Config):
        unique = ["ride_id", "t"]

    @pa.dataframe_check
    def distance_never_decreases_within_run(cls, data: PolarsData) -> pl.LazyFrame:
        step = pl.col("distance_m").diff().over("ride_id", "run_id", order_by="t")
        return _check(data, step.fill_null(0) >= 0)


class ClassifiedLocation(Table):
    """Every raw row with what cleaning decided about it. Positions and actions both come from this."""

    location_id: int
    ride_id: int
    t: UTC
    lat: float = pa.Field(nullable=True)
    lon: float = pa.Field(nullable=True)
    velocity: float = pa.Field(nullable=True)
    raw_distance_m: float = pa.Field(nullable=True)
    clean_distance_m: float = pa.Field(nullable=True)
    run_id: pl.Int32 = pa.Field(nullable=True)
    action: str = pa.Field(isin=["kept", *CLEANING_ACTIONS])

    class Config(Table.Config):
        unique = ["location_id"]


class CleaningAction(Table):
    """One raw row that cleaning removed or changed, or that started a new run."""

    location_id: int
    ride_id: int
    t: UTC
    action: str = pa.Field(isin=CLEANING_ACTIONS)
    raw_distance_m: float = pa.Field(nullable=True)
    clean_distance_m: float = pa.Field(nullable=True)

    class Config(Table.Config):
        unique = ["location_id"]


class Passage(Table):
    """Estimated passage of one ride at one timetable stop, with the gap it was interpolated over."""

    pattern_id: int
    stop_sequence: int
    stop_code: int
    ride_id: int
    day: pl.Date
    day_part: str = pa.Field(isin=DAY_PARTS, nullable=True, description="null when no time was found")
    cell_y: pl.Int32
    cell_x: pl.Int32
    run_id: pl.Int32 = pa.Field(nullable=True)
    t_arr: UTC = pa.Field(nullable=True)
    t_dep: UTC = pa.Field(nullable=True)
    arr_gap_s: float = pa.Field(nullable=True, ge=0)
    dep_gap_s: float = pa.Field(nullable=True, ge=0)
    status: str = pa.Field(isin=PASSAGE_STATUSES)

    class Config(Table.Config):
        unique = ["ride_id", "stop_sequence"]

    @pa.dataframe_check
    def arrives_before_departing(cls, data: PolarsData) -> pl.LazyFrame:
        return _check(data, (pl.col("t_arr") <= pl.col("t_dep")).fill_null(True))

    @pa.dataframe_check
    def ok_has_a_time(cls, data: PolarsData) -> pl.LazyFrame:
        has_time = pl.col("t_arr").is_not_null() | pl.col("t_dep").is_not_null()
        return _check(data, (pl.col("status") != "ok") | has_time)


class DistanceOffset(Table):
    """Vehicle's own distance minus the stop's distance, at the report nearest the stop."""

    ride_id: int
    stop_sequence: int
    stop_code: int
    gps_to_stop_m: float = pa.Field(ge=0, le=MAX_GPS_TO_STOP_M)
    offset_m: float

    class Config(Table.Config):
        unique = ["ride_id", "stop_sequence"]


class PassageCheck(Table):
    """How far GPS puts the vehicle from the stop at the estimated passage time."""

    ride_id: int
    stop_sequence: int
    stop_code: int
    miss_m: float = pa.Field(ge=0)
    gap_s: float = pa.Field(ge=0)

    class Config(Table.Config):
        unique = ["ride_id", "stop_sequence"]


class RideQuality(Table):
    """One row of quality figures per observed ride. For buses, stops count only inside the study area."""

    ride_id: int
    service_day: pl.Date
    start_hour: pl.Int8 = pa.Field(ge=0, le=23)
    mode: str = pa.Field(isin=MODES)
    operator_ref: int
    line_key: str = pa.Field(nullable=True)
    short_name: str = pa.Field(nullable=True)
    has_timetable: bool
    raw_rows: int = pa.Field(ge=0)
    duplicate_rows: int = pa.Field(ge=0)
    dropped_rows: int = pa.Field(ge=0)
    clamped_rows: int = pa.Field(ge=0)
    reports: int = pa.Field(ge=0)
    backward_jumps: int = pa.Field(ge=0)
    median_gap_s: float = pa.Field(nullable=True, ge=0)
    max_gap_s: float = pa.Field(nullable=True, ge=0)
    stops_planned: int = pa.Field(ge=0)
    stops_ok: int = pa.Field(ge=0)
    median_abs_offset_m: float = pa.Field(nullable=True, ge=0)

    class Config(Table.Config):
        unique = ["ride_id"]

    @pa.dataframe_check
    def every_raw_row_is_accounted_for(cls, data: PolarsData) -> pl.LazyFrame:
        return _check(data, pl.col("raw_rows") == pl.col("duplicate_rows") + pl.col("dropped_rows") + pl.col("reports"))

    @pa.dataframe_check
    def ok_stops_are_planned(cls, data: PolarsData) -> pl.LazyFrame:
        return _check(data, pl.col("stops_ok") <= pl.col("stops_planned"))


class PlannedCoverage(Table):
    """Planned and observed rides per start hour and operator."""

    service_day: pl.Date
    start_hour: pl.Int8 = pa.Field(ge=0, le=23)
    mode: str = pa.Field(isin=MODES)
    operator_ref: int
    planned: int = pa.Field(ge=1)
    observed: int = pa.Field(ge=0)

    class Config(Table.Config):
        unique = ["service_day", "start_hour", "mode", "operator_ref"]

    @pa.dataframe_check
    def observed_is_part_of_planned(cls, data: PolarsData) -> pl.LazyFrame:
        return _check(data, pl.col("observed") <= pl.col("planned"))


class StopPairTime(Table):
    """Travel time from departing one stop to arriving at the next, within one run."""

    ride_id: int
    pattern_id: int
    service_day: pl.Date
    local_hour: pl.Int8 = pa.Field(ge=0, le=23)
    from_sequence: int
    from_code: int
    to_code: int
    distance_m: float = pa.Field(ge=0)
    travel_s: float = pa.Field(ge=0)
    max_gap_s: float = pa.Field(ge=0)

    class Config(Table.Config):
        unique = ["ride_id", "from_sequence"]


class PairSpeed(Table):
    """Speed between two consecutive stops. Computed on demand, not stored."""

    ride_id: int
    mode: str = pa.Field(isin=MODES)
    operator_ref: int
    local_hour: pl.Int8 = pa.Field(ge=0, le=23)
    from_sequence: int
    from_code: int
    to_code: int
    distance_m: float = pa.Field(ge=0)
    travel_s: float = pa.Field(gt=0)
    max_gap_s: float = pa.Field(ge=0)
    speed_kmh: float = pa.Field(ge=0)

    class Config(Table.Config):
        unique = ["ride_id", "from_sequence"]


class StretchTime(Table):
    """Travel time of one ride over a chosen run of stops. Computed on demand, not stored."""

    ride_id: int
    service_day: pl.Date
    t_dep: UTC
    local_hour: pl.Int8 = pa.Field(ge=0, le=23)
    travel_s: float = pa.Field(ge=0)
    max_gap_s: float = pa.Field(ge=0, description="the longer of the gaps at the two ends")

    class Config(Table.Config):
        unique = ["ride_id"]


class Slowdown(Table):
    """Share of stop-pair traversals much slower than usual for their line, pair and hour."""

    service_day: pl.Date
    local_hour: pl.Int8 = pa.Field(ge=0, le=23)
    n: int = pa.Field(ge=1)
    share_slow: float = pa.Field(ge=0, le=1)

    class Config(Table.Config):
        unique = ["service_day", "local_hour"]


class CalendarDay(Table):
    """A day kept out of fitting, and why."""

    date: pl.Date
    kind: str = pa.Field(isin=CALENDAR_KINDS)
    note: str = pa.Field(nullable=True)

    class Config(Table.Config):
        unique = ["date"]

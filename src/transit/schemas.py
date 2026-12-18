"""Schema of every table in the pipeline.

Tables read straight from the raw files check structure only (columns, types, keys), so that one
bad GPS value does not stop the pipeline. Computed tables also check values. `strict` forbids undeclared columns.
"""

from typing import Annotated

import pandera.polars as pa
import polars as pl
from pandera.api.polars.model_config import BaseConfig
from pandera.api.polars.types import PolarsData

from transit.config import DAY_PARTS, MODES

UTC = Annotated[pl.Datetime, "us", "UTC"]

PASSAGE_STATUSES = ["timed", "long_report_gap", "detour", "no_report_on_one_side"]
"""Whether a stop got a reliable time, and if not, why."""
CLEANING_ACTIONS = ["repeated", "bad_clock", "bad_coordinates", "line_not_in_timetable", "far_in_time", "off_route"]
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
    vehicle_counter_m: float = pa.Field(nullable=True, description="the vehicle's own counter. Not used: it freezes, jumps, and on light rail only counts stops")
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
    vehicle_counter_m: float = pa.Field(nullable=True)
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
    line_key: str = pa.Field(nullable=True, description="operator|line-direction-alternative, stable between days")
    short_name: str = pa.Field(nullable=True)
    long_name: str = pa.Field(nullable=True)

    class Config(Table.Config):
        unique = ["ride_id"]


class Pattern(Table):
    """One stop of one distinct stop sequence."""

    pattern_id: int = pa.Field(description="hash of the ordered stop codes and their distances along the road")
    stop_sequence: int
    stop_code: int
    stop_name: str = pa.Field(nullable=True)
    stop_lat: float
    stop_lon: float
    along_road_m: float = pa.Field(ge=0, description="along the road")

    class Config(Table.Config):
        unique = ["pattern_id", "stop_sequence"]


class RoutePoint(Table):
    """One corner of the road a stop pattern follows."""

    pattern_id: int
    point: int = pa.Field(ge=0)
    lat: float
    lon: float
    has_road: bool = pa.Field(description="false for trains, which get straight lines between stations")

    class Config(Table.Config):
        unique = ["pattern_id", "point"]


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

    trip_id: str
    operator_ref: int
    line_ref: int
    mode: str = pa.Field(isin=MODES)
    start_time: UTC

    class Config(Table.Config):
        unique = ["trip_id", "start_time"]


# --- computed: values are checked too ------------------------------------------------------


class Position(Table):
    """One usable vehicle report, placed on its line's road. Distance never decreases within a ride."""

    ride_id: int
    t: UTC
    lat: float = pa.Field(ge=29, le=34)
    lon: float = pa.Field(ge=34, le=36)
    along_road_m: float = pa.Field(ge=0, description="along the road")
    from_road_m: float = pa.Field(ge=0, description="distance from the road")
    velocity: float = pa.Field(nullable=True)
    after_detour: bool = pa.Field(description="the vehicle was off its route between the previous report and this one")

    class Config(Table.Config):
        unique = ["ride_id", "t"]

    @pa.dataframe_check
    def distance_never_decreases(cls, data: PolarsData) -> pl.LazyFrame:
        step = pl.col("along_road_m").diff().over("ride_id", order_by="t")
        return _check(data, step.fill_null(0) >= 0)


class ClassifiedLocation(Table):
    """Every raw row with what cleaning decided about it. Positions and actions both come from this."""

    location_id: int
    ride_id: int
    t: UTC
    lat: float = pa.Field(nullable=True)
    lon: float = pa.Field(nullable=True)
    velocity: float = pa.Field(nullable=True)
    vehicle_counter_m: float = pa.Field(nullable=True, description="the vehicle's own counter")
    along_road_m: float = pa.Field(nullable=True, description="along the road")
    from_road_m: float = pa.Field(nullable=True)
    action: str = pa.Field(isin=["used", *CLEANING_ACTIONS])

    class Config(Table.Config):
        unique = ["location_id"]


class CleaningAction(Table):
    """One raw row that cleaning did not use, and why."""

    location_id: int
    ride_id: int
    t: UTC
    lat: float = pa.Field(nullable=True)
    lon: float = pa.Field(nullable=True)
    action: str = pa.Field(isin=CLEANING_ACTIONS)
    from_road_m: float = pa.Field(nullable=True)

    class Config(Table.Config):
        unique = ["location_id"]


class Passage(Table):
    """When one ride reached one timetable stop.

    The time is interpolated between two reports, the last before the moment and the first after it.
    `report_gap_s` is the time between those two reports.
    """

    pattern_id: int
    stop_sequence: int
    stop_code: int
    ride_id: int
    day: pl.Date
    day_part: str = pa.Field(isin=DAY_PARTS, nullable=True, description="null when no time was found")
    cell_y: pl.Int32
    cell_x: pl.Int32
    stop_time: UTC = pa.Field(nullable=True, description="arrival; at the first stop, departure")
    report_gap_s: float = pa.Field(nullable=True, ge=0)
    status: str = pa.Field(isin=PASSAGE_STATUSES)

    class Config(Table.Config):
        unique = ["ride_id", "stop_sequence"]

    @pa.dataframe_check
    def timed_has_a_time(cls, data: PolarsData) -> pl.LazyFrame:
        return _check(data, (pl.col("status") != "timed") | pl.col("stop_time").is_not_null())


class HiddenReport(Table):
    """One real report, hidden and then estimated from the reports before and after it."""

    ride_id: int
    t: UTC
    report_gap_s: float = pa.Field(gt=0, description="between the reports before and after")
    error_m: float = pa.Field(description="estimated minus true distance at that moment")
    error_s: float = pa.Field(description="estimated minus true time of reaching that place")

    class Config(Table.Config):
        unique = ["ride_id", "t"]


class StopHiddenReport(Table):
    """A report that found the bus at a stop (within AT_STOP_M), with the reports before and after it, so that the stop time can be
    estimated as if this report were missing and compared with what it saw. Times are seconds from the hidden report, distances metres
    along the road from the stop, speeds metres per second (null where not reported)."""

    ride_id: int
    stop_code: int
    stop_sequence: int
    t: UTC = pa.Field(description="the hidden report")
    a_s: float = pa.Field(lt=0, description="the report before, seconds before the hidden one")
    b_s: float = pa.Field(gt=0, description="the report after")
    z_s: float = pa.Field(nullable=True, lt=0, description="the report before that one, if any")
    a_m: float = pa.Field(gt=0, description="how far before the stop the report before was")
    b_m: float = pa.Field(gt=0, description="how far past the stop the report after was")
    z_m: float = pa.Field(nullable=True, description="how far before the stop the report before that was")
    r_m: float = pa.Field(description="how far before the stop the hidden report itself really was (negative: past it)")
    v_a: float = pa.Field(nullable=True, ge=0)
    v_r: float = pa.Field(nullable=True, ge=0)
    v_b: float = pa.Field(nullable=True, ge=0)
    v_z: float = pa.Field(nullable=True, ge=0)

    class Config(Table.Config):
        unique = ["ride_id", "t"]


class RideQuality(Table):
    """One row of quality figures per observed ride. For buses, stops count only inside the study area.

    Report gaps are the time between consecutive reports, whether the vehicle was on its route or not.
    """

    ride_id: int
    service_day: pl.Date
    start_hour: pl.Int8 = pa.Field(ge=0, le=23)
    mode: str = pa.Field(isin=MODES)
    operator_ref: int
    line_key: str = pa.Field(nullable=True)
    short_name: str = pa.Field(nullable=True)
    has_timetable: bool
    raw_rows: int = pa.Field(ge=0)
    repeated_rows: int = pa.Field(ge=0)
    unusable_rows: int = pa.Field(ge=0)
    off_route_reports: int = pa.Field(ge=0)
    used_reports: int = pa.Field(ge=0)
    median_report_gap_s: float = pa.Field(nullable=True, ge=0)
    max_report_gap_s: float = pa.Field(nullable=True, ge=0)
    stops_planned: int = pa.Field(ge=0)
    stops_timed: int = pa.Field(ge=0)

    class Config(Table.Config):
        unique = ["ride_id"]

    @pa.dataframe_check
    def every_raw_row_is_accounted_for(cls, data: PolarsData) -> pl.LazyFrame:
        return _check(data, pl.col("raw_rows") == pl.sum_horizontal("repeated_rows", "unusable_rows", "off_route_reports", "used_reports"))

    @pa.dataframe_check
    def timed_stops_are_planned(cls, data: PolarsData) -> pl.LazyFrame:
        return _check(data, pl.col("stops_timed") <= pl.col("stops_planned"))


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
    """Travel time from arriving at one stop to arriving at the next, so it includes the wait at the first of them.

    The first stop of a ride counts from its departure.
    """

    ride_id: int
    pattern_id: int
    service_day: pl.Date
    local_hour: pl.Int8 = pa.Field(ge=0, le=23)
    from_sequence: int
    from_code: int
    to_code: int
    road_length_m: float = pa.Field(ge=0)
    travel_s: float = pa.Field(ge=0)
    max_stop_report_gap_s: float = pa.Field(ge=0)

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
    road_length_m: float = pa.Field(ge=0)
    travel_s: float = pa.Field(gt=0)
    max_stop_report_gap_s: float = pa.Field(ge=0)
    speed_kmh: float = pa.Field(ge=0)

    class Config(Table.Config):
        unique = ["ride_id", "from_sequence"]


class StretchRun(Table):
    """Where one stop pattern drives a chosen run of stops. Computed on demand, not stored."""

    pattern_id: int
    from_sequence: int
    to_sequence: int

    class Config(Table.Config):
        unique = ["pattern_id"]


class LineOnStretch(Table):
    """One line on a stretch, next to the other lines that drive it. Computed on demand, not stored."""

    short_name: str = pa.Field(nullable=True)
    operator_ref: int
    long_name: str = pa.Field(nullable=True)
    rides: int = pa.Field(ge=1)
    median_min: float = pa.Field(gt=0)
    against_others: float = pa.Field(nullable=True, gt=0, description="median of its travel times over the other lines' median in the same hour and day")


class StretchTime(Table):
    """Travel time of one ride over a chosen run of stops. Computed on demand, not stored."""

    ride_id: int
    service_day: pl.Date
    started_at: UTC
    local_hour: pl.Int8 = pa.Field(ge=0, le=23)
    road_length_m: float = pa.Field(ge=0)
    travel_s: float = pa.Field(gt=0)
    speed_kmh: float = pa.Field(ge=0, description="waits at stops along the way included")
    max_stop_report_gap_s: float = pa.Field(ge=0, description="time between the two reports around either stop time, whichever is longer")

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


class Section(Table):
    """The road from one stop to the next. Patterns that drive the same two stops over the same road share a section."""

    section_id: int
    pattern_id: int
    from_sequence: int
    from_code: int
    to_code: int
    from_m: float = pa.Field(ge=0, description="along the road of the pattern")
    length_m: float = pa.Field(gt=0)

    class Config(Table.Config):
        unique = ["pattern_id", "from_sequence"]


class SectionPoint(Table):
    """One corner of the road of a section, in driving order."""

    section_id: int
    point: int = pa.Field(ge=0)
    lat: float
    lon: float

    class Config(Table.Config):
        unique = ["section_id", "point"]


class SectionTime(Table):
    """The buses that left the first stop of a section within ten minutes of one day."""

    section_id: int
    minute: int = pa.Field(ge=240, lt=1680, description="start of the ten minutes, from midnight; the service day starts at 04:00")
    rides: int = pa.Field(gt=0)
    road_m: float = pa.Field(gt=0, description="driven by all of them together")
    travel_s: float = pa.Field(gt=0, description="of all of them together")

    class Config(Table.Config):
        unique = ["section_id", "minute"]


class SectionSpeed(Table):
    """Average speed over each section in one period of the day. Computed on demand, not stored."""

    section_id: int = pa.Field(unique=True)
    rides: int = pa.Field(gt=0)
    minutes: float = pa.Field(gt=0, description="average time over the section")
    kmh: float = pa.Field(gt=0, description="length over average time")

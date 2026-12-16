"""The planned rides and stop patterns of a day, from the Open Bus API."""

import hashlib
from datetime import date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import pandera.polars as pa
import polars as pl
from pandera.typing.polars import DataFrame

from transit.config import DAY, LOCAL_TZ, RAIL_MODES
from transit.days import service_day_bounds
from transit.schemas import Line, Pattern, PlannedRide
from transit.stride import Params, Row, StrideClient, StrideError

PLANNED_BATCH_LINES = 100
STOP_BATCH_RIDES = 200


def stable_id(text: str) -> int:
    """The same text always gives the same number. 52 bits, so a browser can hold it exactly."""
    return int(hashlib.sha256(text.encode()).hexdigest()[:13], 16)


def mode_of(operator_ref: int) -> str:
    return RAIL_MODES.get(operator_ref, "bus")


def to_table[S: pa.DataFrameModel](schema: type[S], rows: list[dict[str, Any]]) -> DataFrame[S]:
    """Build a table from plain rows. A value that does not fit its column raises."""
    types = schema.empty().schema
    if not rows:
        return schema.empty()
    raw = pl.DataFrame({c: [r[c] for r in rows] for c in types}, infer_schema_length=None)
    is_time = [c for c, t in types.items() if t == pl.Datetime("us", "UTC") and raw.schema[c] == pl.String]
    parsed = raw.with_columns(pl.col(is_time).str.to_datetime(time_unit="us", time_zone="UTC"))
    return schema.validate(parsed.select(pl.col(c).cast(t) for c, t in types.items()))


def _pattern(stops: list[Row]) -> tuple[int, list[Row]]:
    """The first stop is the start of the route, so its missing distance is 0."""
    stops = sorted(stops, key=lambda r: r["stop_sequence"])
    distances = [r["shape_dist_traveled"] for r in stops]
    distances[0] = distances[0] or 0
    codes = [r["gtfs_stop__code"] for r in stops]
    pattern_id = stable_id(";".join(f"{c}@{'' if d is None else round(d)}" for c, d in zip(codes, distances)))
    return pattern_id, [
        {
            "pattern_id": pattern_id,
            "stop_sequence": r["stop_sequence"],
            "stop_code": r["gtfs_stop__code"],
            "stop_name": r["gtfs_stop__name"],
            "stop_lat": r["gtfs_stop__lat"],
            "stop_lon": r["gtfs_stop__lon"],
            "distance_m": d,
        }
        for r, d in zip(stops, distances)
    ]


def read_timetable(
    client: StrideClient, day: date, lines: list[int]
) -> tuple[DataFrame[Line], DataFrame[Pattern], DataFrame[PlannedRide]]:
    """Asks the API once; afterwards the same answers come from data/raw."""
    start, end = service_day_bounds(day)
    # Filtered by date here and by time below: the API's own start_time filter silently drops rides.
    # Rides after midnight belong to the next date. Open Bus fills in start times only once a date is
    # over, and answers are saved for good, so a date that is not over yet is never asked for.
    today = datetime.now(ZoneInfo(LOCAL_TZ)).date()
    if day >= today:
        raise StrideError(f"the timetable of {day} is complete only after the day is over")
    rows: list[Row] = []
    for d in (day, day + DAY):
        if d >= today:
            print(f"  {day}: planned rides after midnight are not available until {d + DAY}", flush=True)
            continue
        one: Params = {"gtfs_route__date_from": d.isoformat(), "gtfs_route__date_to": d.isoformat()}
        rows += client.list_batched("/gtfs_rides/list", one, "gtfs_route__line_refs", lines, PLANNED_BATCH_LINES)
    without_start = sum(r["start_time"] is None for r in rows)
    if without_start:
        print(f"  {day}: {without_start:,} planned rides without a start time left out", flush=True)
        rows = [r for r in rows if r["start_time"] is not None]
    planned = to_table(
        PlannedRide,
        [
            {
                "gtfs_ride_id": r["id"],
                "operator_ref": r["gtfs_route__operator_ref"],
                "line_ref": r["gtfs_route__line_ref"],
                "mode": mode_of(r["gtfs_route__operator_ref"]),
                "start_time": r["start_time"],
            }
            for r in rows
        ],
    ).filter(pl.col("start_time").is_between(start, end, closed="left"))

    # All rides of a line share one stop sequence (checked on 2026-12-10), so one ride is enough.
    starts_today = set(planned["gtfs_ride_id"])
    example: dict[int, Row] = {}
    for r in sorted((r for r in rows if r["id"] in starts_today), key=lambda r: r["id"]):
        example.setdefault(r["gtfs_route__line_ref"], r)
    arrivals: Params = {
        "arrival_time_from": start.isoformat(),
        "arrival_time_to": (end + timedelta(hours=4)).isoformat(),
    }
    ids = sorted(r["id"] for r in example.values())
    stops_of: dict[int, list[Row]] = {}
    for r in client.list_batched("/gtfs_ride_stops/list", arrivals, "gtfs_ride_ids", ids, STOP_BATCH_RIDES):
        stops_of.setdefault(r["gtfs_ride_id"], []).append(r)

    line_rows: list[Row] = []
    pattern_rows: dict[int, list[Row]] = {}
    for line_ref, ride in example.items():
        if ride["id"] not in stops_of:
            continue
        pattern_id, stops = _pattern(stops_of[ride["id"]])
        pattern_rows[pattern_id] = stops
        route = [ride[f"gtfs_route__{c}"] for c in ("operator_ref", "route_mkt", "route_direction", "route_alternative")]
        if route[1] is None:  # trains have no line number, so each train is its own line
            route = [route[0], f"line_ref {line_ref}"]
        short_name = ride["gtfs_route__route_short_name"]
        line_rows.append(
            {
                "line_ref": line_ref,
                "pattern_id": pattern_id,
                "line_key": "|".join(map(str, route)),
                "short_name": None if short_name == "NaN" else short_name,
                "long_name": ride["gtfs_route__route_long_name"],
            }
        )
    return (
        to_table(Line, line_rows),
        to_table(Pattern, [stop for stops in pattern_rows.values() for stop in stops]),
        PlannedRide.validate(planned),
    )

"""Downloads one service day of raw tables from Open Bus.

    uv run python -m transit.download 2026-11-01 2026-12-10      every Sunday-Thursday in the range
    uv run python -m transit.download --days 2026-12-02 2026-12-10
"""

import time
from datetime import date, datetime, timedelta, timezone
from typing import Any

import pandera.polars as pa
import polars as pl
from pandera.typing.polars import DataFrame

from transit.config import AREA, STRIDE_DIR, DAY, RAIL_MODES
from transit.days import days_from_command_line, service_day_bounds
from transit.schemas import Location, PlannedRide, Ride, RideStop
from transit.snapshots import fetch_day, read_day_of_snapshots, share_saved
from transit.store import has_raw, write_day
from transit.stride import Params, Row, StrideClient

HOUR = timedelta(hours=1)
ENOUGH_SNAPSHOTS = 0.95
STOP_BATCH_RIDES = 200
PLANNED_BATCH_LINES = 100

IN_AREA: Params = {
    "lat__greater_or_equal": AREA["lat_min"],
    "lat__lower_or_equal": AREA["lat_max"],
    "lon__greater_or_equal": AREA["lon_min"],
    "lon__lower_or_equal": AREA["lon_max"],
}


def to_table[S: pa.DataFrameModel](schema: type[S], rows: list[dict[str, Any]]) -> DataFrame[S]:
    """Build a table from plain rows. A value that does not fit its column raises."""
    types = schema.empty().schema
    if not rows:
        return schema.validate(pl.DataFrame(schema=types))
    raw = pl.DataFrame({c: [r[c] for r in rows] for c in types}, infer_schema_length=None)
    is_time = [c for c, t in types.items() if t == pl.Datetime("us", "UTC") and raw.schema[c] == pl.String]
    parsed = raw.with_columns(pl.col(is_time).str.to_datetime(time_unit="us", time_zone="UTC"))
    return schema.validate(parsed.select(pl.col(c).cast(t) for c, t in types.items()))


def mode_of(operator_ref: int) -> str:
    return RAIL_MODES.get(operator_ref, "bus")


def _location(r: Row) -> Row:
    return {
        "id": r["id"],
        "ride_id": r["siri_ride__id"],
        "snapshot_at": datetime.strptime(r["siri_snapshot__snapshot_id"], "%Y/%m/%d/%H/%M").replace(tzinfo=timezone.utc),
        "recorded_at": r["recorded_at_time"],
        "lat": r["lat"],
        "lon": r["lon"],
        "distance_m": r["distance_from_journey_start"],
        "velocity": r["velocity"],
        "operator_ref": r["siri_route__operator_ref"],
        "line_ref": r["siri_route__line_ref"],
    }


def _ride(r: Row) -> Row:
    key = [r["gtfs_route__operator_ref"], r["gtfs_route__route_mkt"]]
    key += [r["gtfs_route__route_direction"], r["gtfs_route__route_alternative"]]
    return {
        "ride_id": r["id"],
        "gtfs_ride_id": r["gtfs_ride_id"],
        "journey_ref": r["journey_ref"],
        "vehicle_ref": r["vehicle_ref"],
        "scheduled_start": r["scheduled_start_time"],
        "operator_ref": r["siri_route__operator_ref"],
        "line_ref": r["siri_route__line_ref"],
        "mode": mode_of(r["siri_route__operator_ref"]),
        "line_key": None if None in key else "|".join(map(str, key)),
        "short_name": r["gtfs_route__route_short_name"],
        "long_name": r["gtfs_route__route_long_name"],
    }


def _ride_stop(r: Row) -> Row:
    return {
        "gtfs_ride_id": r["gtfs_ride_id"],
        "stop_sequence": r["stop_sequence"],
        "stop_code": r["gtfs_stop__code"],
        "stop_name": r["gtfs_stop__name"],
        "stop_lat": r["gtfs_stop__lat"],
        "stop_lon": r["gtfs_stop__lon"],
        "sched_arrival": r["arrival_time"],
        "shape_dist_m": r["shape_dist_traveled"],
    }


def _planned_ride(r: Row) -> Row:
    return {
        "gtfs_ride_id": r["id"],
        "operator_ref": r["gtfs_route__operator_ref"],
        "line_ref": r["gtfs_route__line_ref"],
        "mode": mode_of(r["gtfs_route__operator_ref"]),
        "start_time": r["start_time"],
    }


def locations_from_api(client: StrideClient, start: datetime, end: datetime) -> DataFrame[Location]:
    """Buses inside the area, and rail everywhere."""
    path = "/siri_vehicle_locations/list"
    parts: list[pl.DataFrame] = []
    at = start
    while at < end:  # converted hour by hour: a whole day of API rows does not fit in memory
        until = min(at + HOUR, end)
        rows = client.list_window(path, IN_AREA, "recorded_at_time", at, until, timedelta(minutes=5))
        for operator in RAIL_MODES:
            rows += client.list_window(
                path, {"siri_routes__operator_ref": operator}, "recorded_at_time", at, until, HOUR
            )
        unique = {r["id"]: r for r in rows}  # rail inside the area is found by both queries
        parts.append(to_table(Location, [_location(r) for r in unique.values()]))
        print(f"  positions to {until:%H:%M} UTC, {client.requests_sent} requests", flush=True)
        at = until
    return Location.validate(pl.concat(parts).unique("id", keep="first", maintain_order=True))


def locations_from_snapshots(day: date, rides: DataFrame[Ride]) -> DataFrame[Location]:
    """Same content as the API gives, from the snapshot files, matched to rides by journey."""
    reports = read_day_of_snapshots(day)
    key = ["operator_ref", "line_ref", "journey_ref", "vehicle_ref", "scheduled_start"]
    starts_today = reports.filter(pl.col("scheduled_start").is_between(*service_day_bounds(day), closed="left"))
    matched = starts_today.join(
        rides.with_columns(pl.col("vehicle_ref").fill_null("")).select("ride_id", *key), on=key, maintain_order="left"
    )
    inside = pl.col("operator_ref").is_in(list(RAIL_MODES)) | pl.col("lat").is_between(AREA["lat_min"], AREA["lat_max"])
    seen_inside = matched.filter(inside)["ride_id"].unique().implode()
    print(f"  {reports.height:,} reports; {starts_today.height - matched.height:,} of today's matched no ride", flush=True)
    return Location.validate(
        matched.filter(pl.col("ride_id").is_in(seen_inside)).select(list(Location.empty().columns))
    )


def download_day(client: StrideClient, day: date) -> None:
    start, end = service_day_bounds(day)
    began, sent = time.monotonic(), client.requests_sent
    # A window's end is inclusive in the API, so the first moment of the next day is cut off here.
    ride_rows = client.list_window("/siri_rides/list", {}, "scheduled_start_time", start, end, HOUR)
    all_rides = Ride.validate(to_table(Ride, [_ride(r) for r in ride_rows]).filter(pl.col("scheduled_start") < end))
    if share_saved(day) < ENOUGH_SNAPSHOTS:
        fetch_day(day)
    if share_saved(day) >= ENOUGH_SNAPSHOTS:
        locations = locations_from_snapshots(day, all_rides)
    else:
        print(f"  {day}: only {share_saved(day):.0%} of snapshot files available, using the slow API", flush=True)
        locations = locations_from_api(client, start, end)
    rides = Ride.validate(all_rides.filter(pl.col("ride_id").is_in(locations["ride_id"].unique().implode())))
    kept = Location.validate(locations.filter(pl.col("ride_id").is_in(rides["ride_id"].implode())))

    gtfs_ids = rides["gtfs_ride_id"].drop_nulls().unique().sort().to_list()
    arrivals: Params = {
        "arrival_time_from": start.isoformat(),
        "arrival_time_to": (end + 4 * HOUR).isoformat(),
    }
    stop_rows = client.list_batched("/gtfs_ride_stops/list", arrivals, "gtfs_ride_ids", gtfs_ids, STOP_BATCH_RIDES)
    stops = to_table(RideStop, [_ride_stop(r) for r in stop_rows])

    # Filtered by date here and by time below: the API's own start_time filter silently drops rides.
    dates: Params = {
        "gtfs_route__date_from": day.isoformat(),
        "gtfs_route__date_to": (day + DAY).isoformat(),
    }
    lines = rides["line_ref"].unique().sort().to_list()
    planned_rows = client.list_batched(
        "/gtfs_rides/list", dates, "gtfs_route__line_refs", lines, PLANNED_BATCH_LINES
    )
    planned = PlannedRide.validate(
        to_table(PlannedRide, [_planned_ride(r) for r in planned_rows]).filter(
            pl.col("start_time").is_between(start, end, closed="left")
        )
    )

    write_day(Location, day, kept)
    write_day(Ride, day, rides)
    write_day(RideStop, day, stops)
    write_day(PlannedRide, day, planned)
    print(
        f"{day}: {kept.height:,} positions ({locations.height - kept.height:,} of rides from another day left out), "
        f"{rides.height:,} rides, {stops.height:,} stops, {planned.height:,} planned rides; "
        f"{client.requests_sent - sent} requests, {(time.monotonic() - began) / 60:.0f} minutes",
        flush=True,
    )


def main() -> None:
    client = StrideClient(STRIDE_DIR)
    for day in days_from_command_line("Download raw tables"):
        if has_raw(day):
            print(f"{day}: already downloaded")
        else:
            download_day(client, day)


if __name__ == "__main__":
    main()

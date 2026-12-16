"""The official timetable of a day: lines, stops, the road each line follows, and planned departures.

The Ministry of Transport publishes one file for the whole country, and Open Bus keeps every day's file.
"""

import hashlib
import tempfile
import urllib.request
import zipfile
from datetime import date, datetime, time
from pathlib import Path

import numpy as np
import pandera.polars as pa
import polars as pl
from pandera.typing.polars import DataFrame

from transit.config import DAY, GTFS_DIR, GTFS_URL, LOCAL_TZ, RAIL_MODES
from transit.days import service_day_bounds
from transit.route import Path as Road
from transit.route import place_on_road, to_lat_lon, to_metres
from transit.schemas import Line, Pattern, PlannedRide, RoutePoint


WEEKDAYS = ["sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday"]
WHOLE = ["route_id", "agency_id", "service_id", "stop_id", "stop_code", "stop_sequence", "shape_pt_sequence"]
NUMBERS = {c: pl.Int64 for c in [*WHOLE, "start_date", "end_date", *WEEKDAYS]}
NUMBERS |= {c: pl.Float64 for c in ["stop_lat", "stop_lon", "shape_pt_lat", "shape_pt_lon"]}
"""Every other column is text. Guessing types from the first rows goes wrong on names that start with numbers."""


def stable_id(text: str) -> int:
    """The same text always gives the same number. 52 bits, so a browser can hold it exactly."""
    return int(hashlib.sha256(text.encode()).hexdigest()[:13], 16)


def mode_of(operator_ref: int) -> str:
    return RAIL_MODES.get(operator_ref, "bus")


def gtfs_path(day: date) -> Path:
    return GTFS_DIR / f"{day.isoformat()}.zip"


def fetch_timetable(day: date) -> None:
    path = gtfs_path(day)
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(GTFS_URL.format(day=day), headers={"User-Agent": "transit-research/0.1"})
    partial = path.with_suffix(".partial")
    with urllib.request.urlopen(request, timeout=300) as answer, partial.open("wb") as out:
        while block := answer.read(1 << 20):
            out.write(block)
    with zipfile.ZipFile(partial) as archive:  # a cut-off file has no index and raises here
        archive.getinfo("stop_times.txt")
    partial.rename(path)


def _starts(trips: pl.DataFrame, services: pl.DataFrame, first_stops: pl.DataFrame, day: date) -> pl.DataFrame:
    """Trips that run on a date, with their start. Times may pass 24:00, which means the next morning."""
    number = int(f"{day:%Y%m%d}")
    running = services.filter(
        pl.col(f"{day:%A}".lower()) == 1, pl.col("start_date") <= number, pl.col("end_date") >= number
    )
    clock = pl.col("departure_time").str.split(":").list.eval(pl.element().cast(pl.Int64))
    seconds = clock.list.get(0) * 3600 + clock.list.get(1) * 60 + clock.list.get(2)
    midnight = pl.lit(datetime.combine(day, time()))
    local = midnight + pl.duration(seconds=seconds)
    return (
        trips.join(running.select("service_id"), on="service_id")
        .join(first_stops, on="trip_id")
        .with_columns(
            local.dt.replace_time_zone(LOCAL_TZ, ambiguous="earliest", non_existent="null")
            .dt.convert_time_zone("UTC")
            .cast(pl.Datetime("us", "UTC"))
            .alias("start_time")
        )
    )


def _mended(path: Path) -> Path:
    """Puts rows back on one line. On 29 November 2026 two stop names held line breaks."""
    header, *lines = path.read_text("utf-8-sig").split("\n")
    rows: list[str] = []
    for line in lines:
        if rows and rows[-1].count(",") < header.count(","):
            rows[-1] = f"{rows[-1].rstrip()} {line}"
        else:
            rows.append(line)
    path.write_text("\n".join([header, *rows]))
    return path


@pa.check_types
def read_timetable(
    day: date, line_refs: list[int]
) -> tuple[DataFrame[Line], DataFrame[Pattern], DataFrame[RoutePoint], DataFrame[PlannedRide]]:
    start, end = service_day_bounds(day)
    with tempfile.TemporaryDirectory() as folder, zipfile.ZipFile(gtfs_path(day)) as archive:

        def table(name: str) -> pl.LazyFrame:
            # Names hold bare quote marks and never commas, so quoting is switched off.
            path = Path(archive.extract(name, folder))
            return pl.scan_csv(_mended(path) if name == "stops.txt" else path, quote_char=None, schema_overrides=NUMBERS, infer_schema=False)

        routes = table("routes.txt").filter(pl.col("route_id").is_in(line_refs)).collect()
        trips = table("trips.txt").filter(pl.col("route_id").is_in(line_refs)).collect()
        stop_times = (
            table("stop_times.txt")
            .select("trip_id", "departure_time", "stop_id", "stop_sequence")
            .join(trips.lazy().select("trip_id"), on="trip_id", how="semi")
        ).collect()
        first_stops = stop_times.sort("stop_sequence").group_by("trip_id").first().select("trip_id", "departure_time")
        services = table("calendar.txt").collect()
        # Rides after midnight belong to the next date, and this file already holds them.
        running = pl.concat([_starts(trips, services, first_stops, d) for d in (day, day + DAY)]).filter(
            pl.col("start_time").is_between(start, end, closed="left")
        )
        # Every ride of a line follows one road and one stop sequence on a given day.
        example = running.sort("start_time", "trip_id").unique("route_id", keep="first", maintain_order=True)
        stops = table("stops.txt").select("stop_id", "stop_code", "stop_name", "stop_lat", "stop_lon").collect()
        roads = (
            table("shapes.txt")
            .join(example.lazy().select("shape_id").drop_nulls().unique(), on="shape_id", how="semi")
            .sort("shape_id", "shape_pt_sequence")
            .collect()
        )

    road_of = {
        str(shape): to_metres(road["shape_pt_lat"].to_numpy(), road["shape_pt_lon"].to_numpy())
        for (shape,), road in roads.group_by("shape_id", maintain_order=True)
    }
    on_line = stop_times.join(example.select("trip_id"), on="trip_id", how="semi").join(stops, on="stop_id")
    stops_of = {str(t): g for (t,), g in on_line.sort("trip_id", "stop_sequence").group_by("trip_id")}
    info = {r["route_id"]: r for r in routes.iter_rows(named=True)}
    lines, patterns, points = [], {}, {}
    for line_ref, trip, shape in example.select("route_id", "trip_id", "shape_id").rows():
        at = stops_of[trip].sort("stop_sequence")
        places = to_metres(at["stop_lat"].to_numpy(), at["stop_lon"].to_numpy())
        corners = road_of.get(shape, places)  # trains have no road in the file: straight lines between stations
        road = Road(corners)
        along, _ = place_on_road(places, road)
        key = ";".join(f"{c}@{round(d)}" for c, d in zip(at["stop_code"], along))
        pattern_id = stable_id(key)
        patterns[pattern_id] = at.select(
            pl.lit(pattern_id).alias("pattern_id"), "stop_sequence", "stop_code", "stop_name", "stop_lat", "stop_lon",
            pl.Series("along_road_m", along),
        )  # fmt: skip
        lat, lon = to_lat_lon(corners)
        points[pattern_id] = pl.DataFrame(
            {"pattern_id": pattern_id, "point": np.arange(len(corners)), "lat": lat, "lon": lon, "has_road": shape in road_of}
        )
        route = info[line_ref]
        lines.append(
            {
                "line_ref": line_ref,
                "pattern_id": pattern_id,
                "line_key": f"{route['agency_id']}|{route['route_desc'] or f'line_ref {line_ref}'}",
                "short_name": route["route_short_name"] or None,
                "long_name": route["route_long_name"],
            }
        )
    operator = dict(routes.select("route_id", "agency_id").rows())
    planned = running.select(
        "trip_id",
        pl.col("route_id").replace_strict(operator, return_dtype=pl.Int64).alias("operator_ref"),
        pl.col("route_id").alias("line_ref"),
        "start_time",
    ).with_columns(mode=pl.col("operator_ref").replace_strict(RAIL_MODES, default="bus", return_dtype=pl.String))
    return (
        Line.validate(pl.DataFrame(lines, schema=Line.empty().schema)),
        Pattern.validate(pl.concat(patterns.values())) if patterns else Pattern.empty(),
        RoutePoint.validate(pl.concat(points.values())) if points else RoutePoint.empty(),
        PlannedRide.validate(planned.select(PlannedRide.empty().columns)),
    )

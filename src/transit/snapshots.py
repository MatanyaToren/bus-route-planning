"""Vehicle positions from the per-minute SIRI snapshot files that Open Bus publishes.

These are the files the API's database is built from. They are static, so fetching them is
fast and puts no load on the database, but only about the last seven days are kept online.

Saved files are the project's permanent source: whole country, every field, exactly as received.
They are made read-only, and `checksums.txt` records each one, so any change can be detected.

    uv run python -m transit.snapshots 2026-12-10 2026-12-16       save files before they expire
    cd data/raw/snapshots && sha256sum --quiet -c checksums.txt    check that nothing changed
"""

import hashlib
import http.client
import json
import time
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import brotli
import pandera.polars as pa
import polars as pl
from pandera.typing.polars import DataFrame

from transit.config import AREA, RAIL_MODES, SNAPSHOT_DIR, SNAPSHOT_HOST, SNAPSHOT_PAUSE_S
from transit.days import days_from_command_line, service_day_bounds
from transit.schemas import SnapshotReport

MINUTE = timedelta(minutes=1)
HEADERS = {"User-Agent": "transit-research/0.1"}


class SnapshotError(Exception):
    pass


def snapshot_times(day: date) -> Iterator[datetime]:
    """Every minute of the service day, in UTC."""
    at, end = service_day_bounds(day)
    while at < end:
        yield at
        at += MINUTE


def snapshot_path(at: datetime) -> Path:
    return SNAPSHOT_DIR / f"{at:%Y/%m/%d/%H/%M}.br"


def _save(path: Path, body: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(".partial")
    partial.write_bytes(body)
    partial.chmod(0o444)
    partial.rename(path)
    with (SNAPSHOT_DIR / "checksums.txt").open("a") as record:
        record.write(f"{hashlib.sha256(body).hexdigest()}  {path.relative_to(SNAPSHOT_DIR)}\n")


def fetch_day(day: date) -> tuple[int, int]:
    """Save the day's snapshot files that are not saved yet. Returns how many exist and how many are missing."""
    connection: http.client.HTTPSConnection | None = None
    missing = 0
    now = datetime.now(timezone.utc)
    times = [t for t in snapshot_times(day) if t < now - 2 * MINUTE]
    for at in times:
        path = snapshot_path(at)
        if path.exists():
            continue
        for attempt in range(4):
            time.sleep(SNAPSHOT_PAUSE_S if attempt == 0 else 15 * attempt)
            try:
                connection = connection or http.client.HTTPSConnection(SNAPSHOT_HOST, timeout=60)
                connection.request("GET", f"/{at:%Y/%m/%d/%H/%M}.br", headers=HEADERS)
                response = connection.getresponse()
                body = response.read()
            except (OSError, http.client.HTTPException):
                connection = None
                continue
            if response.status == 404:  # the recorder missed this minute, or the file has expired
                missing += 1
                break
            if response.status == 200:
                _save(path, body)
                break
        else:
            raise SnapshotError(f"no answer for {at}")
    return len(times) - missing, missing


def _number(value: object) -> float | None:
    return None if value in (None, "") else float(str(value))


def _read_snapshot(at: datetime) -> pl.DataFrame:
    """Rail everywhere, buses inside the area, and buses that gave no usable position."""
    delivery = json.loads(brotli.decompress(snapshot_path(at).read_bytes()))["Siri"]["ServiceDelivery"]
    visits = [v for part in delivery["StopMonitoringDelivery"] for v in part.get("MonitoredStopVisit", [])]
    rows: list[dict[str, Any]] = []
    for i, visit in enumerate(visits):
        journey = visit["MonitoredVehicleJourney"]
        place = journey.get("VehicleLocation") or {}
        ride = journey["FramedVehicleJourneyRef"]
        rows.append(
            {
                "id": int(at.timestamp()) // 60 * 100_000 + i,
                "snapshot_at": at,
                "recorded_at": datetime.fromisoformat(visit["RecordedAtTime"]).astimezone(timezone.utc),
                "operator_ref": int(journey["OperatorRef"]),
                "line_ref": int(journey["LineRef"]),
                "journey_ref": f"{ride['DataFrameRef']}-{ride['DatedVehicleJourneyRef']}",
                "vehicle_ref": journey.get("VehicleRef") or "",
                "scheduled_start": datetime.fromisoformat(journey["OriginAimedDepartureTime"]).astimezone(timezone.utc),
                "lat": _number(place.get("Latitude")),
                "lon": _number(place.get("Longitude")),
                "distance_m": _number((journey.get("MonitoredCall") or {}).get("DistanceFromStop")),
                "velocity": _number(journey.get("Velocity")),
            }
        )
    inside = pl.col("lat").is_between(AREA["lat_min"], AREA["lat_max"]) & pl.col("lon").is_between(
        AREA["lon_min"], AREA["lon_max"]
    )
    nowhere = pl.col("lat").is_null() | pl.col("lon").is_null() | (pl.col("lat") < 1)
    rail = pl.col("operator_ref").is_in(list(RAIL_MODES))
    return pl.DataFrame(rows, schema=SnapshotReport.empty().schema).filter(rail | inside | nowhere)


@pa.check_types
def read_day_of_snapshots(day: date) -> DataFrame[SnapshotReport]:
    saved = [t for t in snapshot_times(day) if snapshot_path(t).exists()]
    with ProcessPoolExecutor(mp_context=get_context("spawn")) as pool:  # polars can hang after a fork
        return SnapshotReport.validate(pl.concat(pool.map(_read_snapshot, saved, chunksize=20)))


def share_saved(day: date) -> float:
    times = list(snapshot_times(day))
    return sum(snapshot_path(t).exists() for t in times) / len(times)


def main() -> None:
    for day in days_from_command_line("Save snapshot files"):
        began = time.monotonic()
        found, missing = fetch_day(day)
        print(f"{day}: {found} snapshots, {missing} missing, {(time.monotonic() - began) / 60:.1f} min", flush=True)


if __name__ == "__main__":
    main()

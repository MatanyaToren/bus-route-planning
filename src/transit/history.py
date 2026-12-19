"""Vehicle positions of days whose snapshot files have expired, from Open Bus's history service (the Stride API).

It holds the same reports: over four minutes of 15 December, 7,883 of 7,883 distinct reports matched the files, with the same
vehicles and journeys. Three differences: only reports inside the study area are asked for, trains are left out (they run beyond
it, and their stop times are not usable), and reports without a position are missing.

The service is run by volunteers, so only two requests run at a time, with pauses, and every answer is saved and never asked for again.

    uv run python -m transit.history 2026-11-22 2026-12-03
"""

import gzip
import http.client
import json
import time
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from multiprocessing import get_context
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import brotli
import pandera.polars as pa
import polars as pl
from pandera.typing.polars import DataFrame

from transit.config import AREA, HISTORY_AT_ONCE, HISTORY_DIR, HISTORY_HOST, HISTORY_PAUSE_S, RAIL_MODES
from transit.days import days_from_command_line, service_day_bounds
from transit.gtfs import fetch_timetable
from transit.schemas import SnapshotReport
from transit.snapshots import HEADERS

ROW_LIMIT = 15_000
WINDOW = timedelta(minutes=4)

Rows = list[dict[str, Any]]


class HistoryError(Exception):
    pass


def fetch_window(
    start: datetime, end: datetime, ask: Callable[[datetime, datetime], Rows], keep: Callable[[datetime, datetime, Rows], None]
) -> None:
    """Ask for a window, and for its halves when the answer reached the limit and may have been cut."""
    rows = ask(start, end)
    if len(rows) < ROW_LIMIT:
        keep(start, end, rows)
        return
    if end - start < timedelta(seconds=1):  # reports carry whole seconds: no shorter window would hold fewer of them
        raise HistoryError(f"over {ROW_LIMIT:,} rows at one instant, {end}: the service repeats a report there, and the day cannot be saved whole")
    middle = start + (end - start) / 2
    fetch_window(start, middle, ask, keep)
    fetch_window(middle, end, ask, keep)


def _ask(start: datetime, end: datetime) -> Rows:
    query = urlencode(
        {
            "limit": ROW_LIMIT, "order_by": "id asc", "recorded_at_time_from": start.isoformat(), "recorded_at_time_to": end.isoformat(),
            "lat__greater_or_equal": AREA["lat_min"], "lat__lower_or_equal": AREA["lat_max"],
            "lon__greater_or_equal": AREA["lon_min"], "lon__lower_or_equal": AREA["lon_max"],
        }
    )  # fmt: skip
    problem = ""
    for attempt in range(5):
        time.sleep(HISTORY_PAUSE_S if attempt == 0 else 30 * attempt)
        connection = http.client.HTTPSConnection(HISTORY_HOST, timeout=180)
        try:
            connection.request("GET", f"/siri_vehicle_locations/list?{query}", headers={**HEADERS, "Accept-Encoding": "gzip"})
            response = connection.getresponse()
            body = response.read()
            if response.getheader("Content-Encoding") == "gzip":
                body = gzip.decompress(body)
            if response.status == 200:
                return json.loads(body)
            problem = f"{response.status} {body[:200]!r}"
        except (OSError, EOFError, http.client.HTTPException, json.JSONDecodeError) as error:
            problem = repr(error)
        finally:
            connection.close()
    raise HistoryError(f"no answer for {start}: {problem}")


def day_dir(day: date) -> Path:
    return HISTORY_DIR / f"{day}"


def _windows(day: date) -> list[tuple[datetime, datetime]]:
    start, end = service_day_bounds(day)
    return [(start + i * WINDOW, min(start + (i + 1) * WINDOW, end)) for i in range(-(-(end - start) // WINDOW))]


def _path(day: date, start: datetime) -> Path:
    return day_dir(day) / f"{start:%Y-%m-%dT%H%M%S}.json.br"


def _save_window(path: Path, start: datetime, end: datetime) -> None:
    rows: Rows = []
    fetch_window(start, end, _ask, lambda a, b, part: rows.extend(part))
    partial = path.with_suffix(".partial")
    partial.write_bytes(brotli.compress(json.dumps(rows, ensure_ascii=False).encode(), quality=5))
    partial.rename(path)


def fetch_history(day: date) -> None:
    """Save the day's answers that are not saved yet, one file per window."""
    day_dir(day).mkdir(parents=True, exist_ok=True)
    missing = [(_path(day, start), start, end) for start, end in _windows(day) if not _path(day, start).exists()]
    with ThreadPoolExecutor(HISTORY_AT_ONCE) as pool:
        asked = [pool.submit(_save_window, *window) for window in missing]
        try:
            for one in asked:
                one.result()
        except BaseException:
            pool.shutdown(cancel_futures=True)  # the service is in trouble: do not go on asking
            raise


def has_history(day: date) -> bool:
    return all(_path(day, start).exists() for start, _ in _windows(day))


def _utc(text: str) -> datetime:
    return datetime.fromisoformat(text).astimezone(timezone.utc)


def _read(path: Path) -> pl.DataFrame:
    rows = [
        {
            "id": r["id"],
            "snapshot_at": datetime.strptime(r["siri_snapshot__snapshot_id"], "%Y/%m/%d/%H/%M").replace(tzinfo=timezone.utc),
            "recorded_at": _utc(r["recorded_at_time"]),
            "operator_ref": r["siri_route__operator_ref"],
            "line_ref": r["siri_route__line_ref"],
            "journey_ref": r["siri_ride__journey_ref"],
            "vehicle_ref": r["siri_ride__vehicle_ref"] or "",
            "scheduled_start": _utc(r["siri_ride__scheduled_start_time"]),
            "lat": r["lat"],
            "lon": r["lon"],
            "vehicle_counter_m": r["distance_from_journey_start"],
            "velocity": r["velocity"],
        }
        for r in json.loads(brotli.decompress(path.read_bytes()))
        if RAIL_MODES.get(r["siri_route__operator_ref"]) != "train"
    ]
    return pl.DataFrame(rows, schema=SnapshotReport.empty().schema)


@pa.check_types
def read_day_of_history(day: date) -> DataFrame[SnapshotReport]:
    paths = sorted(day_dir(day).glob("*.json.br"))
    with ProcessPoolExecutor(mp_context=get_context("spawn")) as pool:  # polars can hang after a fork
        # Windows share their edges, so a report on an edge comes twice.
        return SnapshotReport.validate(pl.concat(pool.map(_read, paths, chunksize=10)).unique("id", keep="first", maintain_order=True))


def main() -> None:
    for day in days_from_command_line("Download the history of expired days"):
        began = time.monotonic()
        fetch_timetable(day)
        fetch_history(day)
        print(f"{day}: history and timetable saved, {(time.monotonic() - began) / 60:.1f} min", flush=True)


if __name__ == "__main__":
    main()

# Stage 1: Data Pipeline and Data-Quality Viewer — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn Open Bus data into passage times for every ride at every stop, and give the user a local viewer in which they can judge the quality of that data for themselves (spec goals G1 and G2).

**Architecture:** A Python package `transit` downloads each day once into Parquet, cleans the vehicle positions and interpolates stop passage times. Every table has a declared schema that is checked at runtime whenever a function receives or returns it. A Streamlit app reads the resulting tables and shows them from the single ride up to the whole period.

**Tech Stack:** uv, Python 3.12, polars, pandera (polars backend), plotly, streamlit, pyright, pytest. Standard-library `urllib` for HTTP.

**Spec:** `docs/superpowers/specs/2026-12-14-segment-dependence-measurement-design.md`

**Scope.** Stage 1 of 3. Stage 2 (stretches, neighbourhood, pairs, measurement error, descriptive distributions) and stage 3 (models and their comparison) get their own plans once the user has inspected this stage's data.

## Revision of 2026-12-16: data model

This section overrides anything below that contradicts it. The reasons and measurements are in spec section 6.10.

**Raw data** (`data/raw/`, never changed by the pipeline): `snapshots/YYYY/MM/DD/HH/MM.br`, the whole country as received, with `checksums.txt`; and `stride/`, the timetable responses as received.

**Derived data** (`data/derived/`, can always be deleted and rebuilt):

| Table | Layout | Replaces |
|---|---|---|
| `patterns` | one file. `pattern_id` is a hash of the ordered stop codes | `RideStop` (one row per ride and stop) |
| `rides/<day>` | one file per day. A ride is operator, line, journey number, vehicle and scheduled start; `ride_id` is a hash of these; it carries its `pattern_id` | `Ride` taken from the Open Bus database, which merges rides without a journey number |
| `positions/<day>`, quality tables | one file per day. Used by the viewer only | unchanged |
| `passages/by_line/<day>` | one file per day, sorted by pattern, stop, time | `Passage`, plus `pattern_id`, `day`, `day_part`, `cell_y`, `cell_x` |
| `passages/by_place/cell_y=/cell_x=/day_part=` | Parquet folder partitions, sorted by stop and time; rebuilt from `by_line` | new |

**Task changes**

- **Task 2:** positions come from the snapshot files (`transit.snapshots`). The API is used only for the timetable: planned rides by line and date, and the stops of one ride per line. Pilot days are 2026-12-10 and 2026-12-15.
- **Task 3:** `passage_times` takes positions, rides and patterns. A new command, `uv run python -m transit.index`, rebuilds the by-place copy.
- **Task 4:** `StopPairTime` is keyed by `pattern_id` instead of `line_key`.
- **Task 6:** the study period starts on 2026-12-10, because snapshot files stay online for about 7 days. The earlier weeks proposed below are dropped unless the user asks for them.
- Stretches, traversals and neighbours remain in stage 2 and use the layout in spec 6.10.
- Pages 7 to 9 of the viewer (cleaning, passage check, speeds) stay as approved.

## Revision of 2026-12-16 (evening): the real road

This overrides everything in this document that contradicts it. Reasons and measurements are in spec section 6.10.

- Reports are placed on the road from the official timetable file (`transit.gtfs`, `transit.route`). The vehicle's distance counter, runs, and the `clamped`, `new_run` and `no_distance` cleaning rules are gone; `off_route` and `no_route` are new.
- `data/raw/gtfs/<day>.zip` replaces the Stride API. `transit.stride` and its tests are removed.
- The passage check hides real reports and estimates them, instead of comparing with straight lines between GPS points. The Distance page became the Route page.
- Unit tests: service days, interpolation along the road, detours, a street used twice, and reports hours away from their ride.
- Reports over 30 minutes of silence away from the rest of their ride are removed (`far_in_time`).
- Names were made explicit after the user's review. "Report gap" always means the time between two consecutive reports. The current names are in `src/transit/schemas.py`, and the viewer's headings in `src/transit/viewer/columns.py`; older names in this document are out of date.

## How quality is checked

1. **By eye, in the viewer.** This is the main check. Every processing task ends with something to look at, on real data. The full download waits until the user has inspected the pilot days (Task 5).
2. **By schema, at runtime.** Wrong columns, types, time zones, duplicate keys or impossible values stop the pipeline with an error.
3. **By unit test, for five things only.** These are errors that would give plausible-looking but wrong data, which neither a schema nor a plot would reveal. Do not add tests beyond these five.

## Global Constraints

- All Python commands go through `uv run`; dependencies are added with `uv add`.
- **Typed tables.** Every function that takes or returns a table uses `DataFrame[Schema]` from `pandera.typing.polars` and is decorated with `@pa.check_types`. A bare `pl.DataFrame` in a public signature is a defect. Schemas are `strict` (no undeclared columns).
- `uv run pyright` reports 0 errors at every commit. It flags passing the wrong table, or an unvalidated one, before the code runs.
- Stride API: `https://open-bus-stride-api.hasadna.org.il`, at most 15,000 rows per request. It is volunteer-run: at least 2 s between requests, back off on HTTP 429 and 5xx, cache every response, never fetch twice. Header `User-Agent: transit-research/0.1`, with no personal details.
- Timestamps are stored as `Datetime("us", "UTC")`. Hour and service day are computed in `Asia/Jerusalem`. A service day runs from local 04:00 to the next 04:00.
- Area: buses inside lat 31.93–32.20, lon 34.72–34.97; operators 2 (Israel Railways) and 22 (Tel Aviv light rail) everywhere.
- Days: Sunday to Thursday. Holidays, school vacations and disrupted days are downloaded and labelled, never dropped.
- `data/` is not committed, except `data/reference/`.
- Read the `dataviz` skill before writing any chart code.

## Review Focus

| Failure that would go unnoticed | Guard |
|---|---|
| A request returns exactly 15,000 rows because it was cut off | Test 1 |
| The API returns an error object with status 200, which gets cached as data | Test 2 |
| Rides after midnight, or after a clock change, land on the wrong day or hour | Test 3 |
| A bus standing at a stop makes arrival and departure times wrong | Test 4 |
| Passage times are interpolated across a backward jump in distance | Test 5 |

Rides without a timetable match, missing stop distances and long gaps are not errors to hide. They get a status in the tables and are shown in the viewer.

## File Structure

```
pyproject.toml, .gitignore
src/transit/config.py       constants above, plus DATA_DIR
src/transit/schemas.py      every table's schema; the single place to look up a table's columns
src/transit/store.py        typed reading and writing of Parquet tables by day
src/transit/stride.py       paced, cached API client
src/transit/days.py         service days, calendar, slowdown statistic
src/transit/download.py     per-day download and its command
src/transit/passage.py      cleaning of positions, stop passage times
src/transit/quality.py      tables that feed the viewer
src/transit/pipeline.py     command: raw tables to derived tables
src/transit/plots.py        functions from typed tables to plotly figures
src/transit/viewer/Overview.py   streamlit entry point; one file per page in viewer/pages/
data/reference/calendar.csv
tests/test_stride.py, tests/test_days.py, tests/test_passage.py
```

## Schemas

These are defined in `schemas.py` in Task 1. `?` means nullable, `UTC` means `pl.Datetime("us", "UTC")`.

**Raw tables** check structure only: columns, types, keys. One bad GPS value must not abort a download, so values are checked after cleaning.

| Schema (file) | Columns | Unique key |
|---|---|---|
| `Location` (`locations`) | `id: int, ride_id: int, recorded_at: UTC, lat: float?, lon: float?, distance_m: float?, velocity: float?, operator_ref: int, line_ref: int, gtfs_ride_id: int?` | `id` |
| `Ride` (`rides`) | `ride_id: int, gtfs_ride_id: int?, vehicle_ref: str?, scheduled_start: UTC, operator_ref: int, line_ref: int, mode: str, line_key: str?, short_name: str?, long_name: str?` | `ride_id` |
| `RideStop` (`ride_stops`) | `gtfs_ride_id: int, stop_sequence: int, stop_code: int, stop_name: str?, stop_lat: float, stop_lon: float, sched_arrival: UTC, shape_dist_m: float?` | `gtfs_ride_id, stop_sequence` |
| `PlannedRide` (`planned_rides`) | `gtfs_ride_id: int, operator_ref: int, line_ref: int, mode: str, start_time: UTC` | `gtfs_ride_id` |

`mode` is `train` for operator 2, `light_rail` for 22, otherwise `bus`. `line_key` is `"{operator_ref}|{route_mkt}|{route_direction}|{route_alternative}"`. It is stable from day to day, unlike database ids.

**Derived tables** also check values.

| Schema (file) | Columns | Key and checks |
|---|---|---|
| `Position` (`positions`) | `ride_id: int, t: UTC, lat: float, lon: float, distance_m: float, velocity: float?, run_id: Int32` | key `ride_id, t`; lat 29–34, lon 34–36; `distance_m ≥ 0` and never decreasing within a run |
| `Passage` (`passages`) | `ride_id: int, stop_sequence: int, stop_code: int, shape_dist_m: float?, sched_arrival: UTC, run_id: Int32?, t_arr: UTC?, t_dep: UTC?, arr_gap_s: float?, dep_gap_s: float?, status: str` | key `ride_id, stop_sequence`; status in the list in Task 3; `t_arr ≤ t_dep`; `ok` implies at least one time |
| `DistanceOffset` (`offsets`) | `ride_id: int, stop_sequence: int, stop_code: int, gps_to_stop_m: float, offset_m: float` | key `ride_id, stop_sequence`; `0 ≤ gps_to_stop_m ≤ 60` |
| `RideQuality` (`ride_quality`) | `ride_id: int, service_day: Date, start_hour: Int8, mode: str, operator_ref: int, line_key: str?, short_name: str?, has_timetable: bool, raw_rows: int, duplicate_rows: int, dropped_rows: int, clamped_rows: int, reports: int, backward_jumps: int, median_gap_s: float?, max_gap_s: float?, stops_planned: int, stops_ok: int, median_abs_offset_m: float?` | key `ride_id`; counts ≥ 0; `raw_rows = duplicate_rows + dropped_rows + reports`; `stops_ok ≤ stops_planned` |
| `CleaningAction` (`cleaning`) | `location_id: int, ride_id: int, t: UTC, action: str, raw_distance_m: float?, clean_distance_m: float?` | key `location_id`; action in `duplicate, no_distance, bad_coordinates, clamped, new_run`. One row per raw row that cleaning removed or changed, or that started a new run |
| `PassageCheck` (`passage_check`) | `ride_id: int, stop_sequence: int, stop_code: int, miss_m: float, gap_s: float` | key `ride_id, stop_sequence`; both ≥ 0 |
| `PlannedCoverage` (`planned_coverage`) | `service_day: Date, start_hour: Int8, mode: str, operator_ref: int, planned: int, observed: int` | key is the first four columns; `observed ≤ planned` |
| `StopPairTime` (`pair_times`) | `ride_id: int, line_key: str, service_day: Date, local_hour: Int8, from_sequence: int, from_code: int, to_code: int, distance_m: float, travel_s: float, max_gap_s: float` | key `ride_id, from_sequence`; `distance_m ≥ 0`, `travel_s ≥ 0` |
| `Slowdown` (`data/derived/slowdown`, all days) | `service_day: Date, local_hour: Int8, n: int, share_slow: float` | key `service_day, local_hour`; share 0–1 |
| `CalendarDay` (`calendar.csv`) | `date: Date, kind: str, note: str?` | key `date`; kind in `holiday, school_vacation, disruption` |

---

### Task 1: Project, schemas and API client

**Files:** Create `pyproject.toml`, `.gitignore`, `src/transit/{__init__,config,schemas,store,stride}.py`, `tests/test_stride.py`

**Interfaces — Produces:**
- The schemas above.
- `read_day[S: pa.DataFrameModel](schema: type[S], day: date) -> DataFrame[S]` and `write_day[S: pa.DataFrameModel](schema: type[S], day: date, df: DataFrame[S]) -> None`. Both validate. The path is `data/raw/<day>/<file>.parquet` or `data/derived/<day>/<file>.parquet`, depending on the schema.
- `class StrideError(Exception)`
- `class StrideClient(cache_dir: Path, fetch: Callable[[str], tuple[int, bytes]] | None = None, min_interval_s: float = 2.0)`
- `StrideClient.get(path: str, params: dict[str, str | int | float]) -> list[dict[str, Any]]`
- `StrideClient.list_window(path: str, params: dict[str, str | int | float], time_key: str, start: datetime, end: datetime, window: timedelta) -> list[dict[str, Any]]`, which sends `{time_key}_from` and `{time_key}_to`.

- [ ] **Step 1: Scaffold.** `git init`; `uv init --package --name transit --python 3.12`; `uv add polars 'pandera[polars]' plotly streamlit`; `uv add --dev pytest pyright`. `.gitignore`: `data/*`, `!data/reference/`, `.venv/`, `__pycache__/`, `*.zip`, `*:Zone.Identifier`. Write `config.py`, `schemas.py` and `store.py`.

- [ ] **Step 2: Write tests 1 and 2**

```python
# tests/test_stride.py
import json
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlparse
import pytest
from transit.stride import StrideClient, StrideError

T0 = datetime(2026, 12, 10, 6, tzinfo=timezone.utc)

def test_truncated_windows_are_split_and_no_row_is_lost(tmp_path):
    """40,000 rows over 10 minutes, behind a server that silently cuts at 15,000."""
    times = [T0 + timedelta(seconds=600 * i / 40_000) for i in range(40_000)]
    def server(url):
        q = parse_qs(urlparse(url).query)
        lo, hi = (datetime.fromisoformat(q[k][0]) for k in ("t_from", "t_to"))
        rows = [{"id": i} for i, t in enumerate(times) if lo <= t <= hi]
        return 200, json.dumps(rows[:15_000]).encode()
    client = StrideClient(tmp_path, fetch=server, min_interval_s=0)
    rows = client.list_window("/x", {}, "t", T0, T0 + timedelta(minutes=10), timedelta(minutes=10))
    assert sorted(r["id"] for r in rows) == list(range(40_000))      # complete, no duplicates

def test_error_payload_raises_and_is_never_cached(tmp_path):
    answers = [(200, b'{"message": "error", "traceback": []}'), (200, b'[{"id": 1}]')]
    client = StrideClient(tmp_path, fetch=lambda url: answers.pop(0), min_interval_s=0)
    with pytest.raises(StrideError):
        client.get("/x", {})
    assert client.get("/x", {}) == [{"id": 1}]      # asked again, not served the cached error
    assert client.get("/x", {}) == [{"id": 1}]      # now cached: the server has no answers left
```

Run `uv run pytest`. Expected: both fail on import.

- [ ] **Step 3: Implement `StrideClient`.** Cache file: gzipped JSON named by the SHA-256 of the path and sorted parameters. On 429 or 5xx, wait 30 s × attempt, at most 4 attempts, then raise. A body that is not a list raises. `list_window` halves the window and retries the same start when a response has 15,000 rows, raises `StrideError` if the window would fall below 1 s, and removes duplicates by `id`.

- [ ] **Step 4: Verify.** `uv run pytest` → 2 passed. `uv run pyright` → 0 errors.

- [ ] **Step 5: Commit.** `feat: project scaffold, table schemas and Stride client`

---

### Task 2: Download, and the first two real days

**Files:** Create `src/transit/days.py`, `src/transit/download.py`, `tests/test_days.py`

**Interfaces — Produces:**
- `service_day_bounds(day: date) -> tuple[datetime, datetime]` in UTC
- `service_day(ts: pl.Expr) -> pl.Expr` and `local_hour(ts: pl.Expr) -> pl.Expr`
- `study_days(start: date, end: date) -> list[date]`, Sunday to Thursday
- `download_day(client: StrideClient, day: date) -> None`, which writes the four raw tables
- Command: `uv run python -m transit.download START END`, or `--days D1 D2 ...`. It skips days already on disk and prints the rows, requests and minutes per day.

- [ ] **Step 1: Write test 3**

```python
# tests/test_days.py
from datetime import date, datetime, timezone
import polars as pl
from transit.days import local_hour, service_day, service_day_bounds

def utc(*a): return datetime(*a, tzinfo=timezone.utc)

def test_service_day_and_hour_across_midnight_and_clock_change():
    cases = [  # UTC time, expected service day, expected local hour
        (utc(2026, 12, 11, 0, 30), date(2026, 12, 10), 2),    # 02:30 belongs to the previous day
        (utc(2026, 12, 11, 2, 30), date(2026, 12, 11), 4),    # 04:30 starts the new day
        (utc(2026, 10, 24, 6), date(2026, 10, 24), 9),        # summer time, UTC+3
        (utc(2026, 10, 25, 1, 30), date(2026, 10, 24), 3),    # 03:30, hours after the clocks went back
        (utc(2026, 10, 25, 2, 30), date(2026, 10, 25), 4),    # 04:30 on the day of the change
        (utc(2026, 10, 26, 6), date(2026, 10, 26), 8),        # winter time, UTC+2
    ]
    out = pl.DataFrame({"t": [c[0] for c in cases]}).select(d=service_day(pl.col("t")), h=local_hour(pl.col("t")))
    assert out.rows() == [(c[1], c[2]) for c in cases]
    assert service_day_bounds(date(2026, 10, 24)) == (utc(2026, 10, 24, 1), utc(2026, 10, 25, 2))   # 25 hours
```

- [ ] **Step 2: Implement `days.py`.** Compute the service day from the local wall-clock time: convert to the local zone, drop the zone, then subtract 4 hours. Run `uv run pytest` → 3 passed.

- [ ] **Step 3: Implement `download_day`**, in this order, because later queries use ids from earlier ones:

| Table | Path | Query |
|---|---|---|
| locations | `/siri_vehicle_locations/list` | area: `lat__/lon__greater_or_equal/lower_or_equal`, 5-minute windows on `recorded_at_time`; rail: `siri_routes__operator_ref` = 2, then 22, 60-minute windows. Union, unique by `id` |
| rides | `/siri_rides/list` | 60-minute windows on `scheduled_start_time`, from 3 h before the service day to its end; keep rides seen in locations |
| ride_stops | `/gtfs_ride_stops/list` | `gtfs_ride_ids` in batches of 200, with `arrival_time` from the service-day start − 3 h to its end + 3 h (the API requires the window) |
| planned_rides | `/gtfs_rides/list` | 60-minute windows on `start_time` over the service day; keep lines (`line_ref`) seen in rides |

A batch that returns 15,000 rows is split in half, like a time window. API names: `siri_ride__id → ride_id`, `distance_from_journey_start → distance_m`, `siri_ride__gtfs_ride_id → gtfs_ride_id`, `siri_route__operator_ref/line_ref → operator_ref/line_ref`, `gtfs_stop__code/name/lat/lon → stop_*`, `shape_dist_traveled → shape_dist_m`.

Checked against the API on 2026-12-16: 142 rides in one batch returned all 142 with 5,576 stops, while the same table without a ride filter is cut off even for a 5-minute window. The area query returned 13,136 rows for 5 minutes at 08:00 local.

- [ ] **Step 4: Confirm the rail operators.** Query `/gtfs_agencies/list` for 2026-12-10 and check that 2 is Israel Railways and 22 is the Tel Aviv light rail. Correct `config.py` if not.

- [ ] **Step 5: Download the pilot.** `uv run python -m transit.download --days 2026-12-02 2026-12-10`. The first is an ordinary Wednesday. The second falls in Hanukkah and has earlier manual checks to compare with. Record the minutes per day in the commit message, because they set the length of the full download. Expect up to about an hour per day, judging by response times of up to 9 s.

- [ ] **Step 6: Commit.** `feat: per-day download`

---

### Task 3: Passage times, and the ride page

**Files:** Create `src/transit/passage.py`, `src/transit/pipeline.py`, `src/transit/plots.py`, `src/transit/viewer/Overview.py`, `src/transit/viewer/pages/1_Ride.py`, `tests/test_passage.py`

**Interfaces — Produces:**
- `clean_positions(locations: DataFrame[Location]) -> DataFrame[Position]`
- `cleaning_actions(locations: DataFrame[Location]) -> DataFrame[CleaningAction]`, from the same internal classification as `clean_positions`, so the two cannot disagree
- `passage_times(positions: DataFrame[Position], rides: DataFrame[Ride], stops: DataFrame[RideStop]) -> DataFrame[Passage]`
- `ride_diagram(positions: DataFrame[Position], passages: DataFrame[Passage], stops: DataFrame[RideStop]) -> go.Figure` and `ride_map(...)` with the same parameters
- Command: `uv run python -m transit.pipeline START END` (or `--days`), raw to derived
- Viewer: `uv run streamlit run src/transit/viewer/Overview.py`

**Cleaning rules.** One row per `(ride_id, recorded_at)`. Rows with no distance, negative distance, or coordinates missing or outside the schema's range are dropped. If distance falls by at most 50 m below the running maximum, it is GPS noise and is held at the maximum. If it falls further, a new run starts (`run_id` + 1) and the maximum restarts.

**Passage rules**, per ride and run, for a stop at distance d (a missing distance on the first stop counts as 0):

```
arrival:   a = last report with distance <  d,  b = first report with distance >= d
departure: a = last report with distance <= d,  b = first report with distance >  d
time = a.t + (d - a.distance) / (b.distance - a.distance) * (b.t - a.t);   gap = b.t - a.t
```

If several runs can time the stop, the latest is used. The first stop needs only a departure, the last only an arrival, and the others both. Rides without a timetable produce no passages and are counted in `RideQuality`.

| status | meaning |
|---|---|
| `ok` | required times found, gaps up to 600 s |
| `long_gap` | required times found, but a gap is over 600 s; times are kept |
| `not_bracketed` | no report on one side of the stop; whatever time was found is kept |
| `no_distance` | the timetable has no distance for this stop |

- [ ] **Step 1: Write tests 4 and 5**

```python
# tests/test_passage.py
from datetime import datetime, timedelta, timezone
import polars as pl
import pytest
from transit.passage import clean_positions, passage_times
from transit.schemas import Location, Ride, RideStop

T0 = datetime(2026, 12, 10, 6, tzinfo=timezone.utc)

def passages(reports: list[tuple[int, float]], stop_distances: list[float | None]):
    """One ride through cleaning and interpolation; returns (arrival s, departure s, status) per stop."""
    n, m = len(reports), len(stop_distances)
    def table(schema, data): return schema.validate(pl.DataFrame(data, schema=schema.empty().schema))
    loc = table(Location, {"id": range(n), "ride_id": [1] * n, "recorded_at": [T0 + timedelta(seconds=s) for s, _ in reports],
        "lat": [32.0] * n, "lon": [34.8] * n, "distance_m": [float(d) for _, d in reports], "velocity": [None] * n,
        "operator_ref": [5] * n, "line_ref": [7] * n, "gtfs_ride_id": [9] * n})
    ride = table(Ride, {"ride_id": [1], "gtfs_ride_id": [9], "vehicle_ref": ["v"], "scheduled_start": [T0], "operator_ref": [5],
        "line_ref": [7], "mode": ["bus"], "line_key": ["5|1|1|0"], "short_name": ["1"], "long_name": ["x"]})
    stops = table(RideStop, {"gtfs_ride_id": [9] * m, "stop_sequence": range(1, m + 1), "stop_code": range(100, 100 + m),
        "stop_name": ["s"] * m, "stop_lat": [32.0] * m, "stop_lon": [34.8] * m, "sched_arrival": [T0] * m, "shape_dist_m": stop_distances})
    out = passage_times(clean_positions(loc), ride, stops).sort("stop_sequence")
    sec = lambda t: None if t is None else (t - T0).total_seconds()
    return [(sec(r["t_arr"]), sec(r["t_dep"]), r["status"]) for r in out.iter_rows(named=True)]

def test_moving_past_one_stop_and_standing_at_another():
    reports = [(0, 0), (60, 600), (120, 900), (120, 900), (180, 900), (240, 1500)]   # one duplicate report
    _, moving, standing, _ = passages(reports, [None, 300.0, 900.0, 1500.0])
    assert moving == (pytest.approx(30), pytest.approx(30), "ok")
    assert standing == (pytest.approx(120), pytest.approx(180), "ok")

def test_backward_jump_is_never_interpolated_across():
    reports = [(0, 0), (60, 500), (120, 100), (180, 700), (240, 1000)]
    _, stop, _ = passages(reports, [None, 400.0, 1000.0])
    assert stop == (pytest.approx(150), pytest.approx(150), "ok")    # only from the run after the jump
```

- [ ] **Step 2: Implement `passage.py` and `pipeline.py`.** Use `numpy.searchsorted` on each run's distances, `side="left"` for arrival and `side="right"` for departure. Run `uv run pytest` → 5 passed; `uv run pyright` → 0 errors.

- [ ] **Step 3: Build the ride page.** Pickers: day, mode, line, ride, plus a "random ride" button. It shows:

```
┌ distance ────────────────────────────────────┐  ┌ map ────────────────┐
│ ─ ─ stop 5 ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─●━━●─ ─ ─  │  │  • raw reports       │
│ ─ ─ stop 4 ─ ─ ─ ─ ─ ─ ─•●•─ ─ ─ ─ ─ ─ ─ ─   │  │  ○ stops, by status  │
│ ─ ─ stop 3 ─ ─ ─•─├●┤─•─ ─ ─ ─ ─ ─ ─ ─ ─ ─   │  │                      │
└──────────────────────────────────── time ────┘  └──────────────────────┘
  • report   ● estimated passage   ├┤ the two reports it lies between   ×  schedule
table: every stop with its times, gaps and status
```

Points dropped or held back by cleaning stay visible in their own colour, so the user can judge the cleaning as well. Hovering on a point shows its time, distance and id. Hovering on a stop in either view gives its name and code.

- [ ] **Step 4: Verify on real data.** Run the pipeline on the two pilot days, open the viewer and view ten random rides, including at least two trains and two light-rail rides. Compare ride 156434065 (Dan line 119, 2026-12-10) with the earlier manual check: 50 raw rows, 29 distinct times, 27 stops. Investigate anything odd before continuing.

- [ ] **Step 5: Commit.** `feat: stop passage times and ride page`

---

### Task 4: Quality tables, and the overview pages

**Files:** Create `src/transit/quality.py`, `src/transit/viewer/pages/{2_Coverage,3_Worst_rides,4_Line_day,5_Distance,6_Travel_times,7_Cleaning,8_Passage_check,9_Speeds}.py`; modify `pipeline.py`, `plots.py`

**Interfaces — Produces:**
- `distance_offsets(positions: DataFrame[Position], rides: DataFrame[Ride], stops: DataFrame[RideStop]) -> DataFrame[DistanceOffset]`: for each stop, the report nearest to it by GPS, if within 60 m; `offset_m` is the report's distance minus the stop's
- `ride_quality(locations: DataFrame[Location], positions: DataFrame[Position], rides: DataFrame[Ride], passages: DataFrame[Passage], offsets: DataFrame[DistanceOffset]) -> DataFrame[RideQuality]`
- `planned_coverage(planned: DataFrame[PlannedRide], rides: DataFrame[Ride]) -> DataFrame[PlannedCoverage]`
- `passage_check(positions: DataFrame[Position], passages: DataFrame[Passage], rides: DataFrame[Ride], stops: DataFrame[RideStop]) -> DataFrame[PassageCheck]`: GPS position interpolated linearly in time at the estimated arrival (departure for the first stop); `miss_m` is its distance to the stop, `gap_s` the bracketing gap. Only `ok` and `long_gap` passages
- `stop_pair_times(passages: DataFrame[Passage], rides: DataFrame[Ride]) -> DataFrame[StopPairTime]`: departure from one stop to arrival at the next, both `ok` and in the same run

Each page states at the top what it shows and what a problem would look like. Pages filter by day, mode and operator.

| Page | Shows | Question it answers |
|---|---|---|
| Coverage | heatmap of planned rides observed, by hour and operator; histogram of gaps between reports by mode; share of stops per status by operator | Where and when is data missing? |
| Worst rides | `RideQuality` as a sortable table; presets for longest gap, most backward jumps, largest distance offset, fewest stops timed; each row opens in the ride page | What do the failures look like? |
| Line day | every ride of one line and direction on one day, time against distance, with scheduled rides behind | Do the rides look physically sensible together? Are any missing, crossing strangely or frozen? |
| Distance | distribution of `offset_m` by operator; offset along the route for one line; map of the stops with the largest median offset | Can the vehicles' distance field be trusted, and for which operators? |
| Travel times | for one line and a run of stops: travel time of every ride by time of day, on linear or log scale, with points coloured by bracketing gap; clicking a point opens the ride. Below it, the histogram of the same travel times by hour, linear and log | Are outliers real traffic or measurement artefacts? Is the distribution skewed, or does it have several bumps? |
| Cleaning | rows removed or changed by each rule, as counts and shares by operator; random examples of each rule, each opening in the ride page | Does each rule remove only what it should? |
| Passage check | distribution of `miss_m` by operator and by gap length; worst cases, each opening in the ride page | Was the vehicle really at the stop when we say it was? A straight line between reports cuts corners, so misses should shrink as gaps get shorter |
| Speeds | speed between stops (`distance_m / travel_s`) by mode and hour: distribution, and median by hour; list of impossible speeds (bus over 120 km/h, rail over 180 km/h) | Are speeds physically possible, and do buses slow in rush hour? |

- [ ] **Step 1: Implement `quality.py`**, extend the pipeline and run it on the pilot days. The schema checks must pass on both days. If one fails, find the cause in the data. Do not loosen a schema without recording why next to it.
- [ ] **Step 2: Build the pages.** Aggregate in polars before plotting, so that no page sends more than about 50,000 points to the browser.
- [ ] **Step 3: Verify.** Open every page for both days and each mode. Check the numbers against the earlier manual check of 2026-12-10, Dan, 08:00–08:25 local: 38% duplicate rows, median gap 66 s, 95th percentile 195 s.
- [ ] **Step 4: Commit.** `feat: data-quality tables and overview pages`

---

### Task 5: The user inspects the pilot (checkpoint)

- [ ] **Step 1: Hand over.** Give the user the viewer command, a short list of what was found in the pilot with a ride or line to open for each finding, the operators that look unusable, and the measured time for the full download.
- [ ] **Step 2: Stop and wait.** The user decides what needs fixing, whether any operator is excluded, and the period to download. Do not start Task 6 without their go-ahead.

---

### Task 6: Full period, and unusual days

**Files:** Create `data/reference/calendar.csv`, `src/transit/viewer/pages/10_Days.py`, `reports/data_quality.md`; modify `days.py`, `pipeline.py`, `plots.py`

**Interfaces — Produces:**
- `load_calendar() -> DataFrame[CalendarDay]`
- `slowdown(pair_times: DataFrame[StopPairTime], calendar: DataFrame[CalendarDay]) -> DataFrame[Slowdown]`: the share of stop-pair traversals slower than 1.5 × the median for the same line, stop pair and hour. Medians come only from days not in the calendar.

- [ ] **Step 1: Write the calendar.** List the Jewish holidays and school-vacation weekdays that fall in the chosen period, from an authoritative source named in `note`.
- [ ] **Step 2: Download and process** the agreed period (proposed: 2026-11-01 to 2026-12-10) in the background. It can be interrupted and resumed.
- [ ] **Step 3: Build the Days page.** A heatmap of `share_slow` by day and hour, with calendar days marked, and one row per day of rides, coverage and median gap, to reveal days when the recording itself failed.
- [ ] **Step 4: Propose disrupted days.** Compare the days that stand out with news and operator alerts. Present the list to the user and add the confirmed ones to the calendar as `disruption`. The decision uses no model results, as the spec requires.
- [ ] **Step 5: Write `reports/data_quality.md`**, two pages at most: what is usable per mode and operator, known defects, the labelled days, and what this implies for the stretch length and measurement error in stage 2.
- [ ] **Step 6: Commit.** `feat: full study period, day labels and data-quality summary`

---

## Notes for the stage 2 plan

- Stride has no endpoint for GTFS shapes, which spec 6.4b needs for partial overlap. Use the Ministry's GTFS file (current timetable only) or the vehicle tracks.
- Terminal and layover stretches (spec 6.8) are flagged when stretches are built.

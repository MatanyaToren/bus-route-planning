from collections.abc import Sequence
from datetime import datetime, timedelta, timezone
import polars as pl
import pytest
from transit.passage import clean_positions, passage_times
from transit.schemas import Location, Pattern, Ride

T0 = datetime(2026, 12, 10, 6, tzinfo=timezone.utc)

def passages(reports: Sequence[tuple[int, float]], stop_distances: Sequence[float]):
    """One ride through cleaning and interpolation; returns (arrival s, departure s, status) per stop."""
    n, m = len(reports), len(stop_distances)
    def table(schema, data): return schema.validate(pl.DataFrame(data, schema=schema.empty().schema))
    loc = table(Location, {"id": range(n), "ride_id": [1] * n, "snapshot_at": [T0 + timedelta(seconds=s) for s, _ in reports],
        "recorded_at": [T0 + timedelta(seconds=s) for s, _ in reports], "lat": [32.0] * n, "lon": [34.8] * n,
        "distance_m": [float(d) for _, d in reports], "velocity": [None] * n})
    ride = table(Ride, {"ride_id": [1], "service_day": [T0.date()], "pattern_id": [9], "operator_ref": [5], "line_ref": [7],
        "journey_ref": ["j"], "vehicle_ref": ["v"], "scheduled_start": [T0], "mode": ["bus"], "line_key": ["5|1|1|0"],
        "short_name": ["1"], "long_name": ["x"]})
    stops = table(Pattern, {"pattern_id": [9] * m, "stop_sequence": range(1, m + 1), "stop_code": range(100, 100 + m),
        "stop_name": ["s"] * m, "stop_lat": [32.0] * m, "stop_lon": [34.8] * m, "distance_m": stop_distances})
    out = passage_times(clean_positions(loc), ride, stops).sort("stop_sequence")
    sec = lambda t: None if t is None else (t - T0).total_seconds()
    return [(sec(r["t_arr"]), sec(r["t_dep"]), r["status"]) for r in out.iter_rows(named=True)]

def test_moving_past_one_stop_and_standing_at_another():
    reports = [(0, 0), (60, 600), (120, 900), (120, 900), (180, 900), (240, 1500)]   # one duplicate report
    _, moving, standing, _ = passages(reports, [0.0, 300.0, 900.0, 1500.0])
    assert moving == (pytest.approx(30), pytest.approx(30), "ok")
    assert standing == (pytest.approx(120), pytest.approx(180), "ok")

def test_backward_jump_is_never_interpolated_across():
    reports = [(0, 0), (60, 500), (120, 100), (180, 700), (240, 1000)]
    _, stop, _ = passages(reports, [0.0, 400.0, 1000.0])
    assert stop == (pytest.approx(150), pytest.approx(150), "ok")    # only from the run after the jump

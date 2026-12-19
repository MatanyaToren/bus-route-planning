from collections.abc import Sequence
from datetime import datetime, timedelta, timezone
import polars as pl
import pytest
from transit.config import KM_PER_DEGREE_LAT, KM_PER_DEGREE_LON
from transit.passage import classify_locations, passage_times, positions_from
from transit.quality import same_stretch
from transit.schemas import Location, Pattern, Ride, RoutePoint

T0 = datetime(2026, 12, 10, 6, tzinfo=timezone.utc)
def lat(north): return 32 + north / (KM_PER_DEGREE_LAT * 1000)
def lon(east): return 34.8 + east / (KM_PER_DEGREE_LON * 1000)

def passages(road, reports: Sequence[tuple[int, float, float]], stops: Sequence[tuple[float, float, float]], still: Sequence[int] = ()):
    """One ride on a road of (east, north) corners, reports (s, east, north), stops (east, north, distance along). Reports at `still` say speed 0."""
    n, m, k = len(reports), len(stops), len(road)
    def table(schema, data): return schema.validate(pl.DataFrame(data, schema=schema.empty().schema))
    at = [T0 + timedelta(seconds=s) for s, _, _ in reports]
    loc = table(Location, {"id": range(n), "ride_id": [1] * n, "snapshot_at": at, "recorded_at": at,
        "lat": [lat(y) for _, _, y in reports], "lon": [lon(x) for _, x, _ in reports], "vehicle_counter_m": [None] * n, "velocity": [0.0 if i in still else 30.0 for i in range(n)]})
    ride = table(Ride, {"ride_id": [1], "service_day": [T0.date()], "pattern_id": [9], "operator_ref": [5], "line_ref": [7],
        "journey_ref": ["j"], "vehicle_ref": ["v"], "scheduled_start": [T0], "mode": ["bus"], "line_key": ["5|1"],
        "short_name": ["1"], "long_name": ["x"]})
    pattern = table(Pattern, {"pattern_id": [9] * m, "stop_sequence": range(1, m + 1), "stop_code": range(100, 100 + m),
        "stop_name": ["s"] * m, "stop_lat": [lat(y) for _, y, _ in stops], "stop_lon": [lon(x) for x, _, _ in stops],
        "along_road_m": [float(d) for _, _, d in stops]})
    points = table(RoutePoint, {"pattern_id": [9] * k, "point": range(k), "lat": [lat(y) for _, y in road],
        "lon": [lon(x) for x, _ in road], "has_road": [True] * k})
    out = passage_times(positions_from(classify_locations(loc, ride, points)), ride, pattern).sort("stop_sequence")
    sec = lambda t: None if t is None else (t - T0).total_seconds()
    return [(sec(r["stop_time"]), r["status"]) for r in out.iter_rows(named=True)]

CORNER = [(0, 0), (0, 1000), (1000, 1000)]      # north, then a right turn east

def test_interpolates_along_the_road_and_sees_standing_at_a_stop():
    reports = [(0, 0, 0), (60, 0, 600), (120, 400, 1000), (180, 900, 1003), (240, 906, 1000), (300, 1000, 1000)]
    stops = [(0, 0, 0), (0, 1000, 1000), (900, 1000, 1900), (1000, 1000, 2000)]
    _, bend, standing, _ = passages(CORNER, reports, stops, still=[3, 4])
    assert bend == (pytest.approx(90), "timed")             # 400 of 800 m by road, not the straight line
    assert standing == (pytest.approx(157.5 + 40 / 3 / 2.4), "timed")   # at its speed before (800 m a minute), braking at 1.2 m/s², not when first seen standing there
    assert passages(CORNER, reports, stops)[2] == (pytest.approx(180), "timed")   # still moving when seen there: it just came
    _, bend, passed, standing, _ = passages(CORNER, reports, stops[:2] + [(700, 1000, 1700)] + stops[2:], still=[3, 4])
    assert passed[0] == pytest.approx(142.5) and standing[0] == pytest.approx(157.5 + 40 / 3 / 2.4)   # a stop passed on the way keeps the order
    first, standing, _ = passages(CORNER, reports, [(700, 1000, 1700)] + stops[2:], still=[3, 4])
    assert first[0] == pytest.approx(142.5) and standing[0] == pytest.approx(157.5 + 40 / 3 / 2.4)    # also where the ride's first stop is the one passed

def test_stops_skipped_on_a_detour_are_not_timed():
    reports = [(0, 0, 0), (60, 0, 500), (120, 300, 600), (180, 500, 800), (240, 700, 1000), (300, 1000, 1000)]
    first, skipped, _ = passages(CORNER, reports, [(0, 0, 0), (0, 1000, 1000), (1000, 1000, 2000)])
    assert first[1] == "timed" and skipped == (None, "detour")

def test_street_used_twice_is_matched_to_the_right_pass():
    there_and_back = [(0, 0), (0, 1000), (0, 0)]
    reports = [(60 * i, 0, y) for i, y in enumerate([0, 400, 800, 900, 500, 100, 0])]
    _, out, back, _ = passages(there_and_back, reports, [(0, 0, 0), (0, 600, 600), (0, 300, 1700), (0, 0, 2000)])
    assert out[0] == pytest.approx(90) and back[0] == pytest.approx(270)

def test_reports_hours_from_the_ride_are_removed():
    old, parked = [(-50_000, 0, 900)], [(20_000 + 60 * i, 1000, 1000) for i in range(9)]   # a stored position; the same number kept on later
    ride = [(0, 0, 0), (60, 0, 500), (120, 0, 1000), (180, 500, 1000)]
    first, middle, last = passages(CORNER, old + ride + parked, [(0, 0, 0), (0, 750, 750), (1000, 1000, 2000)])
    assert middle == (pytest.approx(90), "timed")
    assert first[1] == "timed" and last[1] == "no_report_on_one_side"      # missing, not reached hours later

def test_a_stop_has_its_arrival_and_the_first_stop_its_departure():
    reports = [(0, 0, 0), (30, 0, 5), (90, 0, 500), (100, 0, 600), (890, 0, 800), (950, 0, 1000), (1010, 500, 1000)]
    first, stop, _, _ = passages(CORNER, reports, [(0, 0, 0), (0, 600, 600), (0, 1000, 1000), (1000, 1000, 2000)])
    assert first == (pytest.approx(30), "timed")
    assert stop == (pytest.approx(100), "timed")       # known, although 13 minutes of silence follow

def test_a_stretch_is_shared_only_by_lines_with_the_same_stops_and_road():
    lines = {1: ([10, 11, 12, 13], [0, 500, 900, 1500]), 2: ([9, 11, 12, 13, 14], [0, 300, 700, 1300, 1800]),   # same stops and road
             3: ([9, 11, 13], [0, 300, 1300]), 4: ([9, 11, 12, 13], [0, 300, 700, 2300]),                        # skips a stop; a longer road
             5: ([11, 12, 13], [0, 400, 1000])}                                                                   # starts here, so it leaves instead of arriving
    rows = [(p, i, c, "s", 32.0, 34.8, float(d)) for p, (codes, at) in lines.items() for i, (c, d) in enumerate(zip(codes, at), 1)]
    patterns = Pattern.validate(pl.DataFrame(rows, schema=Pattern.empty().schema, orient="row"))
    assert sorted(same_stretch(patterns, 1, 2, 4).rows()) == [(1, 2, 4), (2, 2, 4)]

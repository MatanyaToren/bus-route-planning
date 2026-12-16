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

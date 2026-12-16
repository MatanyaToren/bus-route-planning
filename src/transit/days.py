"""Service days and local hours. A service day runs from 04:00 to 04:00 local time."""

from datetime import date, datetime, time, timezone
from zoneinfo import ZoneInfo

import polars as pl

from transit.config import DAY, LOCAL_TZ, SERVICE_DAY_START_HOUR


def service_day_bounds(day: date) -> tuple[datetime, datetime]:
    """Start and end of a service day, in UTC."""

    def start(d: date) -> datetime:
        return datetime.combine(d, time(SERVICE_DAY_START_HOUR), ZoneInfo(LOCAL_TZ)).astimezone(timezone.utc)

    return start(day), start(day + DAY)


def local_wall_clock(ts: pl.Expr) -> pl.Expr:
    return ts.dt.convert_time_zone(LOCAL_TZ).dt.replace_time_zone(None)


def service_day(ts: pl.Expr) -> pl.Expr:
    # Shifting the wall clock, not the instant, keeps this right on days the clocks change.
    return (local_wall_clock(ts) - pl.duration(hours=SERVICE_DAY_START_HOUR)).dt.date()


def local_hour(ts: pl.Expr) -> pl.Expr:
    return local_wall_clock(ts).dt.hour()


def study_days(start: date, end: date) -> list[date]:
    """Sunday to Thursday between start and end, both included."""
    days = [start + i * DAY for i in range((end - start).days + 1)]
    return [d for d in days if d.isoweekday() not in (5, 6)]

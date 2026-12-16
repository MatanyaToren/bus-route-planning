"""Service days and local hours. A service day runs from 04:00 to 04:00 local time."""

import argparse
from datetime import date, datetime, time, timezone
from zoneinfo import ZoneInfo

import polars as pl

from transit.config import DAY, DAY_PARTS, LOCAL_TZ, SERVICE_DAY_START_HOUR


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


def day_part(ts: pl.Expr) -> pl.Expr:
    hour = local_hour(ts)
    label = pl.when(hour.is_null()).then(None)
    for name in DAY_PARTS:
        start, end = (int(h) for h in name.split("-"))
        label = label.when(hour.is_between(start, end, closed="left")).then(pl.lit(name))
    return label.otherwise(None)


def study_days(start: date, end: date) -> list[date]:
    """Sunday to Thursday between start and end, both included."""
    days = [start + i * DAY for i in range((end - start).days + 1)]
    return [d for d in days if d.isoweekday() not in (5, 6)]


def days_from_command_line(description: str) -> list[date]:
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("start", nargs="?", type=date.fromisoformat)
    parser.add_argument("end", nargs="?", type=date.fromisoformat)
    parser.add_argument("--days", nargs="+", type=date.fromisoformat)
    args = parser.parse_args()
    if args.days:
        return args.days
    if args.start is None or args.end is None:
        parser.error("give START and END, or --days")
    return study_days(args.start, args.end)

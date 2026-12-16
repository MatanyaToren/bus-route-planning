"""Downloads the original files of each day: vehicle snapshots, and the official timetable.

    uv run python -m transit.download 2026-12-10 2026-12-16      every Sunday-Thursday in the range
    uv run python -m transit.download --days 2026-12-10 2026-12-15

Snapshots stay online for about seven days. Everything is saved under data/raw and fetched once.
"""

import time
from datetime import date

from transit.days import days_from_command_line
from transit.gtfs import fetch_timetable
from transit.snapshots import fetch_day


def download_day(day: date) -> None:
    began = time.monotonic()
    found, missing = fetch_day(day)
    fetch_timetable(day)
    minutes = (time.monotonic() - began) / 60
    print(f"{day}: {found} snapshots ({missing} missing) and the timetable, {minutes:.1f} min", flush=True)


def main() -> None:
    for day in days_from_command_line("Download original files"):
        download_day(day)


if __name__ == "__main__":
    main()

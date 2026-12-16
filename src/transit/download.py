"""Downloads the original files of each day: vehicle snapshots, then the timetable of the lines seen.

    uv run python -m transit.download 2026-12-10 2026-12-16      every Sunday-Thursday in the range
    uv run python -m transit.download --days 2026-12-10 2026-12-15

Snapshots stay online for about seven days. Everything is saved under data/raw and fetched once.
"""

import time
from datetime import date

from transit.config import STRIDE_DIR
from transit.days import days_from_command_line
from transit.rides import observed_rides
from transit.snapshots import fetch_day, read_day_of_snapshots
from transit.stride import StrideClient
from transit.timetable import read_timetable


def download_day(client: StrideClient, day: date) -> None:
    began, sent = time.monotonic(), client.requests_sent
    found, missing = fetch_day(day)
    rides = observed_rides(read_day_of_snapshots(day), day)
    lines, _, planned = read_timetable(client, day, rides["line_ref"].unique().sort().to_list())
    print(
        f"{day}: {found} snapshots ({missing} missing), {rides.height:,} rides on {rides['line_ref'].n_unique():,} lines, "
        f"{lines.height:,} of them in the timetable, {planned.height:,} planned rides; "
        f"{client.requests_sent - sent} timetable requests, {(time.monotonic() - began) / 60:.1f} min",
        flush=True,
    )


def main() -> None:
    client = StrideClient(STRIDE_DIR)
    for day in days_from_command_line("Download original files"):
        download_day(client, day)


if __name__ == "__main__":
    main()

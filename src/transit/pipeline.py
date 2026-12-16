"""Builds every derived table of a day from the original files in data/raw.

    uv run python -m transit.pipeline 2026-12-10 2026-12-16
    uv run python -m transit.pipeline --days 2026-12-10 2026-12-15
"""

import time
from datetime import date

from transit import schemas as s
from transit.config import STRIDE_DIR
from transit.days import days_from_command_line
from transit.index import build_by_place
from transit.passage import classify_locations, cleaning_actions, passage_times, positions_from
from transit.quality import distance_offsets, passage_check, planned_coverage, ride_quality, stop_pair_times
from transit.rides import locations_of, observed_rides, with_lines
from transit.snapshots import read_day_of_snapshots
from transit.store import add_patterns, available_days, write_day
from transit.stride import StrideClient
from transit.timetable import read_timetable


def process_day(client: StrideClient, day: date) -> None:
    began = time.monotonic()
    reports = read_day_of_snapshots(day)
    seen = observed_rides(reports, day)
    lines, patterns, planned = read_timetable(client, day, seen["line_ref"].unique().sort().to_list())
    rides = with_lines(seen, lines)
    locations = locations_of(reports, rides)

    classified = classify_locations(locations)
    positions = positions_from(classified)
    passages = passage_times(positions, rides, patterns)
    offsets = distance_offsets(positions, rides, patterns)

    add_patterns(patterns)
    write_day(s.Location, day, locations)
    write_day(s.Ride, day, rides)
    write_day(s.PlannedRide, day, planned)
    write_day(s.Position, day, positions)
    write_day(s.CleaningAction, day, cleaning_actions(classified))
    write_day(s.Passage, day, passages)
    write_day(s.DistanceOffset, day, offsets)
    write_day(s.PassageCheck, day, passage_check(positions, passages, patterns))
    write_day(s.RideQuality, day, ride_quality(classified, rides, passages, offsets, patterns))
    write_day(s.PlannedCoverage, day, planned_coverage(planned, rides))
    write_day(s.StopPairTime, day, stop_pair_times(passages, patterns))
    timed = (passages["status"] == "ok").mean()
    print(
        f"{day}: {locations.height:,} reports, {rides.height:,} rides, {passages.height:,} passages, "
        f"{timed:.0%} ok, {time.monotonic() - began:.0f} s",
        flush=True,
    )


def main() -> None:
    client = StrideClient(STRIDE_DIR)
    for day in days_from_command_line("Build derived tables"):
        process_day(client, day)
    rows = build_by_place(available_days(s.Passage))
    print(f"by-place copy rebuilt: {rows:,} passages")


if __name__ == "__main__":
    main()

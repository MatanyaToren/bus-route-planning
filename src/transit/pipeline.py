"""Turns downloaded raw tables into the derived tables.

    uv run python -m transit.pipeline 2026-11-01 2026-12-10
    uv run python -m transit.pipeline --days 2026-12-02 2026-12-10
"""

import time
from datetime import date

from transit.days import days_from_command_line
from transit.passage import classify_locations, cleaning_actions, passage_times, positions_from
from transit.quality import distance_offsets, passage_check, planned_coverage, ride_quality, stop_pair_times
from transit.schemas import (
    CleaningAction,
    DistanceOffset,
    Location,
    Passage,
    PassageCheck,
    PlannedCoverage,
    PlannedRide,
    Position,
    Ride,
    RideQuality,
    RideStop,
    StopPairTime,
)
from transit.store import has_raw, read_day, write_day


def process_day(day: date) -> None:
    began = time.monotonic()
    rides, stops = read_day(Ride, day), read_day(RideStop, day)

    classified = classify_locations(read_day(Location, day))
    positions = positions_from(classified)
    passages = passage_times(positions, rides, stops)
    offsets = distance_offsets(positions, rides, stops)

    write_day(Position, day, positions)
    write_day(CleaningAction, day, cleaning_actions(classified))
    write_day(Passage, day, passages)
    write_day(DistanceOffset, day, offsets)
    write_day(PassageCheck, day, passage_check(positions, passages, rides, stops))
    write_day(RideQuality, day, ride_quality(classified, rides, passages, offsets))
    write_day(PlannedCoverage, day, planned_coverage(read_day(PlannedRide, day), rides))
    write_day(StopPairTime, day, stop_pair_times(passages, rides))
    timed = (passages["status"] == "ok").mean()
    print(f"{day}: {passages.height:,} passages, {timed:.0%} ok, {time.monotonic() - began:.0f} s", flush=True)


def main() -> None:
    for day in days_from_command_line("Build derived tables"):
        if has_raw(day):
            process_day(day)
        else:
            print(f"{day}: not downloaded, skipped")


if __name__ == "__main__":
    main()

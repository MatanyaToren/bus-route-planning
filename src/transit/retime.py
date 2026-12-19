"""Works out the stop times again from the stored positions, and what depends on them, without reading the raw files.

Used when the way stop times are found changes (18 December 2026: buses first seen standing at a stop, and then the first stop
where the bus drove through it in the same gap). A day whose times all stay the same is not written again, so its caches stay valid.

    uv run python -m transit.retime            all processed days
    uv run python -m transit.retime --check    first checks that the old way gives the stored times back
"""

import sys
import time

import polars as pl
from pandera.typing.polars import DataFrame

from transit import schemas as s
from transit.index import build_by_place
from transit.passage import passage_times
from transit.quality import stop_pair_times
from transit.store import available_days, read_day, read_patterns, write_day


def used(patterns: DataFrame[s.Pattern], rides: pl.DataFrame) -> DataFrame[s.Pattern]:
    """The patterns of these rides."""
    return s.Pattern.validate(patterns.join(rides.select("pattern_id").unique(), on="pattern_id", how="semi"))


def main() -> None:
    days = available_days(s.Position)
    patterns = read_patterns()
    if "--check" in sys.argv:
        d = days[-1]
        stored = read_day(s.Passage, d)
        again = passage_times(read_day(s.Position, d), read_day(s.Ride, d), used(patterns, stored), keep_speed=False)
        same = stored.join(again, on=["ride_id", "stop_sequence"], suffix="_again")
        differ = same.filter(pl.col("stop_time").ne_missing(pl.col("stop_time_again")) | (pl.col("status") != pl.col("status_again"))).height
        print(f"{d}: {stored.height:,} stored, {again.height:,} again, {same.height:,} matched, {differ:,} differ", flush=True)
        if differ or same.height != stored.height:
            raise SystemExit("the old way does not give the stored times back")
    for d in days:
        began = time.monotonic()
        rides = read_day(s.Ride, d)
        mine = used(patterns, rides)
        passages = passage_times(read_day(s.Position, d), rides, mine)
        key = ["ride_id", "stop_sequence"]
        before, after = (t.select(*key, "stop_time", "status").sort(key) for t in (read_day(s.Passage, d), passages))
        changed = not before.equals(after)
        if changed:
            write_day(s.Passage, d, passages)
            write_day(s.StopPairTime, d, stop_pair_times(passages, mine))
        print(f"{d}: {passages.height:,} passages, {'written' if changed else 'unchanged'}, {time.monotonic() - began:.0f} s", flush=True)
    print(f"by-place copy rebuilt: {build_by_place(available_days(s.Passage)):,} passages")


if __name__ == "__main__":
    main()

"""Rebuilds the copy of the passages that is laid out by place and time of day.

    uv run python -m transit.index
"""

import shutil
import time
from datetime import date

import pandera.polars as pa
import polars as pl
from pandera.typing.polars import DataFrame

from transit.schemas import Passage
from transit.store import BY_PLACE_DIR, available_days, read_rows

KEYS = ["cell_y", "cell_x", "day_part"]
PARTS = 24


def build_by_place(days: list[date]) -> int:
    """Folders by map cell and part of day, sorted by stop and time inside. Only timed passages.

    Some rows of cells at a time: all passages of many days do not fit in memory.
    """
    new = BY_PLACE_DIR.with_name("by_place.partial")
    shutil.rmtree(new, ignore_errors=True)
    new.mkdir(parents=True)
    written = 0
    for part in range(PARTS):
        timed = read_rows(Passage, days, pl.col("day_part").is_not_null() & (pl.col("cell_y") % PARTS == part))
        if timed.height:
            in_order = timed.sort("stop_code", "stop_time")
            in_order.lazy().sink_parquet(pl.PartitionBy(new, key=KEYS, include_key=False), mkdir=True)
            written += timed.height
    shutil.rmtree(BY_PLACE_DIR, ignore_errors=True)
    new.rename(BY_PLACE_DIR)
    return written


def read_by_place(condition: pl.Expr) -> DataFrame[Passage]:
    """Passages that match. Conditions on cell_y, cell_x and day_part skip whole folders."""
    types = Passage.empty().schema
    found = pl.scan_parquet(
        BY_PLACE_DIR / "**" / "*.parquet", hive_partitioning=True, hive_schema={k: types[k] for k in KEYS}
    )
    return Passage.validate(found.filter(condition).select(list(types)).collect())


def main() -> None:
    began = time.monotonic()
    days = available_days(Passage)
    rows = build_by_place(days)
    files = sum(1 for _ in BY_PLACE_DIR.rglob("*.parquet"))
    print(f"{rows:,} passages of {len(days)} days in {files:,} files, {time.monotonic() - began:.1f} s")


if __name__ == "__main__":
    main()

"""Counts the pairs that look like a queue: the curve steepens (over 3 standard errors) and ends in a clear rise (slope over 0.3).

uv run python analysis/queues.py        from the last run of bends.py and roads_that_meet.py
"""

import polars as pl

from transit.config import DATA_DIR

SETS = {
    "same line, the section behind": "bends_plain_behind", "same line, the section ahead": "bends_plain_ahead", "over 8 km apart": "bends_plain_far",
    "no common line, the section behind": "meet_1_earlier", "no common line, the section ahead": "meet_1_later", "roads end together": "meet_2_later",
    "roads start together": "meet_3_later", "roads cross": "meet_4_later", "near, roads do not touch": "meet_7_later",
}  # fmt: skip

for name, file in SETS.items():
    t = pl.read_parquet(DATA_DIR / "analysis" / f"{file}.parquet")
    n = [t.filter(pl.col(f"{p}bend") > 3 * pl.col(f"{p}bend_error"), pl.col(f"{p}slope_slow") > 0.3).height for p in ("", "made_up_")]
    wide = t.filter(pl.col("high") >= 2)
    w = wide.filter(pl.col("bend") > 3 * pl.col("bend_error"), pl.col("slope_slow") > 0.3).height
    print(f"{name:36s} {t.height:6,d} pairs  {n[0]:4d} ({n[0] / t.height:.1%}), by luck {n[1]:3d}   |  where the first gets 2 times slower: {w} of {wide.height} ({w / wide.height:.1%})")

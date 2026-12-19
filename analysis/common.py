"""Shared by the exploratory measurements. A stretch here is a run of three sections in a row (four stops), as in the stretch cache
(stretches.py, runs of k = 3): the sections of transit/sections.py, so the first stop of a line and stops under 50 m apart break a run."""

import numpy as np
import polars as pl
from stretches import ensure, read

from transit.config import CELL_KM, KM_PER_DEGREE_LAT, KM_PER_DEGREE_LON
from transit.store import read_patterns

SECTIONS = 3


def _ends() -> pl.DataFrame:
    """For the stretch that starts at each stop of each pattern: the stop where it ends, and the map cell of the stop where it starts
    (the cells of the Passage table)."""
    p = read_patterns().select(
        "pattern_id", "stop_code", seq=pl.col("stop_sequence").cast(pl.Int32),
        cell_y=(pl.col("stop_lat") * KM_PER_DEGREE_LAT / CELL_KM).floor().cast(pl.Int32), cell_x=(pl.col("stop_lon") * KM_PER_DEGREE_LON / CELL_KM).floor().cast(pl.Int32),
    )  # fmt: skip
    return p.select("pattern_id", "seq", "cell_y", "cell_x").join(p.select("pattern_id", seq=pl.col("seq") - SECTIONS, last_stop="stop_code"), on=["pattern_id", "seq"])


def stretches(day, least_m=800, most_m=5000, most_gap_s=200):
    """One row per ride and stretch on one day (all hours), with x = log travel time: only stretches of
    `least_m` to `most_m` metres of road, whose larger report gap at the two ends is under `most_gap_s`, and that took over 30 s.
    `key` is the stretch (its three section numbers), `ride` and `line` are hashes, `minute` is the local minute of the day when the bus
    reached the first stop, `start_s` the moment in seconds and `h` the local hour (all hours of the day, as before the stretch cache)."""
    ensure([day], say=lambda *_: None)
    r = read(SECTIONS, [day], columns=["pattern_id", "seq", "from_code", "ride", "line", "minute", "start_s", "t", "metres", "gap0", "gap1"], all_hours=True)
    r = r.filter(pl.col("metres").is_between(least_m, most_m), pl.max_horizontal("gap0", "gap1") < most_gap_s, pl.col("t") > 30)
    return (
        r.join(_ends().lazy(), on=["pattern_id", "seq"])
        .select("key", "ride", "line", "pattern_id", "seq", "minute", "cell_y", "cell_x", "last_stop", "start_s", first_stop="from_code", h=pl.col("minute") // 60,
                seconds=pl.col("t").cast(pl.Float64), road_m=pl.col("metres").cast(pl.Float64), x=pl.col("t").cast(pl.Float64).log())
        .collect()
    )  # fmt: skip


def centred(values, cells):
    """Values minus the mean of their cell, and the size of that cell."""
    _, cell = np.unique(cells, return_inverse=True)
    size = np.bincount(cell)
    return values - np.bincount(cell, values)[cell] / size[cell], size[cell]


def by_place(place, group, groups, *parts):
    """Sums of each part per place and group, for resampling whole places."""
    places, at = np.unique(place, return_inverse=True)
    sums = np.zeros((len(places), groups, len(parts)))
    for q, part in enumerate(parts):
        np.add.at(sums, (at, group, q), part)
    return sums


def with_interval(sums, estimate, draws=400):
    """The estimate, and a 90% interval from resampling places. It does not cover differences between days."""
    rng = np.random.default_rng(0)
    again = [estimate(sums[rng.integers(0, len(sums), len(sums))].sum(0)) for _ in range(draws)]
    return estimate(sums.sum(0)), np.nanquantile(again, 0.05, axis=0), np.nanquantile(again, 0.95, axis=0)

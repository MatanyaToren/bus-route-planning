"""Shared by the exploratory measurements. A stretch here is a run of three sections (four stops), cut the same way for every line."""

import numpy as np
import polars as pl

from transit.schemas import Passage, Ride
from transit.store import read_days, read_patterns

SECTIONS = 3
GROUP = pl.struct("stops", (pl.col("road_m") / 50).round()).hash()  # same stops over the same road


def timed_stops(day):
    rides = read_days(Ride, [day]).filter(pl.col("mode") == "bus").select("ride_id", "line_key")
    road = read_patterns().select("pattern_id", "stop_sequence", "along_road_m")
    return (
        read_days(Passage, [day]).join(rides, on="ride_id").filter(pl.col("status") == "timed")
        .join(road, on=["pattern_id", "stop_sequence"]).sort("ride_id", "stop_sequence")
        .with_columns(
            starts_here=pl.col("stop_sequence") == pl.col("stop_sequence").min().over("pattern_id"),
            t=pl.col("stop_time").dt.epoch("s"),
            h=pl.col("stop_time").dt.convert_time_zone("Asia/Jerusalem").dt.hour(),
        )
    )  # fmt: skip


def later(column, k):
    """The value `k` timed stops further along the same ride."""
    return pl.col(column).shift(-k).over("ride_id")


def stretches(day, least_m=800, most_m=5000):
    """One row per ride and stretch, with x = log travel time. The first stop of a line is left out: waiting there is not driving."""
    k = SECTIONS
    return (
        timed_stops(day)
        .with_columns(
            stops=pl.concat_list([later("stop_code", i) for i in range(k + 1)]).hash(),
            first_stop="stop_code", last_stop=later("stop_code", k),
            seconds=(later("stop_time", k) - pl.col("stop_time")).dt.total_seconds(),
            road_m=later("along_road_m", k) - pl.col("along_road_m"),
            unbroken=later("stop_sequence", k) - pl.col("stop_sequence") == k,
            gap=pl.max_horizontal("report_gap_s", later("report_gap_s", k)),
        )
        .filter(~pl.col("starts_here"), "unbroken", pl.col("road_m").is_between(least_m, most_m), pl.col("gap") < 200, pl.col("seconds") > 30)
        .with_columns(key=GROUP, x=pl.col("seconds").cast(pl.Float64).log())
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

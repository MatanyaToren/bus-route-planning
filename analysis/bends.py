"""Pairs of neighbouring sections whose travel times do not grow in proportion.

For each pair, every cell (half hour of one day) has some true travel time X on the first section and Y on the second, both relative
to a free road. We fit  Y = c0 + c1 X + c2 X^2  over the cells. A bend is c2 different from zero.

X is never seen, only single buses that scatter around it, and that scatter flattens and bends a plain fit. But for different buses i, k
of one cell, x_i x_k is X^2 on average, and so on up to X^4, and y_j x_i x_k is Y X^2. So the fit uses only products of different buses.
The certainty comes from leaving out one day at a time.

Two versions: "plain" travel times, and "departures" from what is usual for the half hour, taken from the other days.
To know how many bends luck alone gives, the same is done on made-up data: the same first section, and a second that follows the straight
fit, with whole days of real deviations from that fit dealt out again in random order and with random sign.

uv run python analysis/bends.py            prints the counts and saves data/analysis/bends_*.parquet
"""

import sys

import numpy as np
import polars as pl
from departures import CLIP, along_a_line, load, ordinary_days, rides_of, usual, without_a_common_line

from transit.config import DATA_DIR

OUT = DATA_DIR / "analysis"
LEAST = 4  # buses of the first section in a cell
CELLS, DAYS = 120, 15  # cells and days a pair needs
SPREAD = 0.08  # true spread of the first section's travel time, so that there is something to follow


def prepare(days):
    """Single passages with the travel time relative to a free road, and the sections."""
    data = load(days)
    level, above = usual(data)
    free = np.nanmin(level - above, axis=1)  # relative to the section's median
    sections = data.sections.with_columns(free=pl.Series(free)).filter(pl.col("free").is_finite())
    rides = pl.concat([rides_of(d, data.on_patterns).with_columns(pl.col("ride_id").hash(), day=pl.lit(k, pl.Int32)) for k, d in enumerate(days)])
    rides = rides.with_columns(x=(pl.col("x") - pl.col("x").median().over("section_id")).clip(-CLIP, CLIP)).join(sections.select("section_id", "s", "free"), on="section_id")
    return data, rides.select("s", "ride_id", pl.col("bin").cast(pl.Int32), "day", v=(pl.col("x") - pl.col("free")).exp())


def as_departures(rides, shape):
    """Each travel time less the mean of the same half hour on the other days."""
    total, count = (np.zeros(shape) for _ in range(2))
    cells = rides.group_by("s", "bin", "day").agg(pl.col("v").mean())
    at = tuple(cells[c].to_numpy() for c in ("s", "bin", "day"))
    total[at], count[at] = cells["v"].to_numpy(), 1
    rest = count.sum(2, keepdims=True) - count
    level = np.where(rest >= 5, (total.sum(2, keepdims=True) - total) / np.maximum(rest, 1), np.nan)
    at = tuple(rides[c].to_numpy() for c in ("s", "bin", "day"))
    return rides.with_columns(v=pl.Series(rides["v"].to_numpy() - level[at])).filter(pl.col("v").is_not_nan())


class Cells:
    """Sums over the buses of every cell, from which the products of different buses follow."""

    def __init__(self, rides, shape, a, b):
        self.a, self.b, self.shape = a, b, shape
        centre = rides.group_by("s").agg(c=pl.col("v").mean())
        rides = rides.join(centre, on="s").with_columns(pl.col("v") - pl.col("c"))
        self.centre = np.full(shape[0], np.nan)
        self.centre[centre["s"].to_numpy()] = centre["c"].to_numpy()
        sums = rides.group_by("s", "bin", "day").agg(pl.len().alias("n"), *((pl.col("v") ** k).sum().alias(f"p{k}") for k in (1, 2, 3, 4)))
        at = tuple(sums[c].to_numpy() for c in ("s", "bin", "day"))
        self.p = np.zeros((5, *shape))
        for k, name in enumerate(("n", "p1", "p2", "p3", "p4")):
            self.p[k][at] = sums[name].to_numpy()
        # Buses that drove both sections in the cell: their products with themselves must be taken out.
        pairs = pl.DataFrame({"pair": np.arange(len(a)), "s": a, "s2": b}, schema={"pair": pl.Int64, "s": rides.schema["s"], "s2": rides.schema["s"]})
        self.same = np.zeros((4, len(a), *shape[1:]), np.float32)  # n, sum y, sum x y, sum x^2 y
        self.same_x = np.zeros((2, len(a), *shape[1:]), np.float32)  # sum x, sum x^2
        for (day,), part in rides.group_by("day"):
            both = part.join(pairs, on="s").join(part.select("ride_id", "bin", s2="s", y="v"), on=["ride_id", "bin", "s2"])
            both = both.group_by("pair", "bin").agg(n=pl.len(), y=pl.col("y").sum(), xy=(pl.col("v") * pl.col("y")).sum(), xxy=(pl.col("v") ** 2 * pl.col("y")).sum(), x=pl.col("v").sum(), xx=(pl.col("v") ** 2).sum())
            at = both["pair"].to_numpy(), both["bin"].to_numpy(), day
            for k, name in enumerate(("n", "y", "xy", "xxy")):
                self.same[k][at] = both[name].to_numpy()
            for k, name in enumerate(("x", "xx")):
                self.same_x[k][at] = both[name].to_numpy()

    def moments(self, i):
        """Per cell of pair i: weight, X..X^4, Y, YX, YX^2, each without bias, and the sums needed to change Y."""
        n, p1, p2, p3, p4 = self.p[:, self.a[i]]
        m, py = self.p[0, self.b[i]], self.p[1, self.b[i]]
        nb, _, q11, q21 = self.same[:, i].astype(float)
        with np.errstate(all="ignore"):
            x = [p1 / n, (p1**2 - p2) / (n * (n - 1)), (p1**3 - 3 * p1 * p2 + 2 * p3) / (n * (n - 1) * (n - 2)),
                 (p1**4 - 6 * p1**2 * p2 + 3 * p2**2 + 8 * p1 * p3 - 6 * p4) / (n * (n - 1) * (n - 2) * (n - 3))]  # fmt: skip
        ok = (n >= LEAST) & (m >= 2)
        return np.where(ok, np.minimum(n, 12), 0), x, (n, p1, p2, m, py, nb, q11, q21, *self.same_x[:, i].astype(float))

    @staticmethod
    def with_y(parts, shift=0.0):
        """Y, YX and YX^2 without bias, after adding `shift` to every bus of the second section in the cell."""
        n, p1, p2, m, py, nb, q11, q21, sx, sxx = parts
        py, q11, q21 = py + shift * m, q11 + shift * sx, q21 + shift * sxx
        with np.errstate(all="ignore"):
            return [py / m, (p1 * py - q11) / (n * m - nb), (py * (p1**2 - p2) - 2 * (p1 * q11 - q21)) / (m * n * (n - 1) - 2 * nb * (n - 1))]


def fit(w, x, y, bend=True):
    """Coefficients from all days, then with each day left out. [1 + days, 3 or 2]"""
    use = w > 0
    one = np.ones_like(w)
    terms = [one, *x]
    size = 3 if bend else 2
    total = lambda v: (np.where(use, v, 0) * w).sum(0)
    matrix = np.array([[total(terms[r + c]) for c in range(size)] for r in range(size)])
    vector = np.array([total(v) for v in y[:size]])
    drop = lambda v: np.concatenate([v.sum(-1, keepdims=True), v.sum(-1, keepdims=True) - v], axis=-1)
    return np.linalg.solve(np.moveaxis(drop(matrix), -1, 0), np.moveaxis(drop(vector), -1, 0)[..., None])[..., 0]


def error(each):
    return np.sqrt((len(each) - 1) / len(each) * ((each - each.mean(0)) ** 2).sum(0))


def measure(cells, rng):
    """One row per pair that has enough: the slope where the first section is clear (its 10th percentile) and where it is slow (90th)."""
    rows = []
    for i in range(len(cells.a)):
        w, x, parts = cells.moments(i)
        there = (w > 0).any(0)
        if (w > 0).sum() < CELLS or there.sum() < DAYS:
            continue
        w, x, parts = w[:, there], [v[:, there] for v in x], [v[:, there] for v in parts]
        mean = lambda v: (np.where(w > 0, v, 0) * w).sum() / w.sum()
        variance = mean(x[1]) - mean(x[0]) ** 2
        if variance < SPREAD**2:
            continue
        y = cells.with_y(parts)
        # Cell means scatter a little more than X does. Shrink them, so that the percentiles are those of X.
        means = x[0][w > 0]
        low, high = mean(x[0]) + (np.quantile(means, (0.1, 0.9)) - mean(x[0])) * np.sqrt(variance / means.var())
        row = {"pair": i, "cells": int((w > 0).sum()), "days": int(there.sum()), "spread": np.sqrt(variance), "low": low + cells.centre[cells.a[i]], "high": high + cells.centre[cells.a[i]]}
        straight = fit(w, x, y, bend=False)
        follow = straight[0, 0] + straight[0, 1] * np.nan_to_num(x[0])
        for name in ("", "made_up_"):
            if name:
                off = np.where(w > 0, np.nan_to_num(y[0]) - follow, 0)
                order = rng.permutation(off.shape[1])
                new = off[:, order] * rng.choice((-1, 1), off.shape[1])
                y_now = cells.with_y(parts, np.where(w > 0, new - off, 0))
            else:
                y_now = y
            c = fit(w, x, y_now)
            slopes = np.stack([c[:, 1] + 2 * c[:, 2] * low, c[:, 1] + 2 * c[:, 2] * high, 2 * c[:, 2] * (high - low)], axis=1)
            se = error(slopes[1:])
            row |= {f"{name}slope_clear": slopes[0, 0], f"{name}slope_slow": slopes[0, 1], f"{name}bend": slopes[0, 2], f"{name}bend_error": se[2], f"{name}c0": c[0, 0], f"{name}c1": c[0, 1], f"{name}c2": c[0, 2],
                    f"{name}one_sign": bool((np.sign(slopes[:, 2]) == np.sign(slopes[0, 2])).all())}  # fmt: skip
        s = fit(w, x, y, bend=False)
        rows.append(row | {"slope": s[0, 1], "slope_error": error(s[1:])[1]})
    found = pl.DataFrame(rows)
    return found.with_columns(a=pl.Series(cells.a[found["pair"].to_numpy()].astype(np.int64)), b=pl.Series(cells.b[found["pair"].to_numpy()].astype(np.int64)),
                              centre_a=pl.Series(cells.centre[cells.a[found["pair"].to_numpy()]]), centre_b=pl.Series(cells.centre[cells.b[found["pair"].to_numpy()]]))  # fmt: skip


def say(name, t):
    print(f"\n{name}: {len(t):,} pairs. Middle pair: slope {t['slope'].median():.2f}; where clear {t['slope_clear'].median():.2f}, where slow {t['slope_slow'].median():.2f}")
    for limit in (2, 3, 4):
        counts = []
        for prefix in ("", "made_up_"):
            z = t[f"{prefix}bend"] / t[f"{prefix}bend_error"]
            counts += [(z > limit).sum(), (z < -limit).sum()]
        print(f"  over {limit} standard errors: steeper when slow {counts[0]:4d}, flatter {counts[1]:4d}   |  in made-up straight data {counts[2]:4d} and {counts[3]:4d}", flush=True)


def main():
    days = ordinary_days()
    data, rides = prepare(days)
    shape = (len(data.sections), data.total.shape[2], len(days))
    a, b, _ = along_a_line(data, 1)
    far = without_a_common_line(data, 8000, 16000, len(a))
    print(f"{len(days)} days, {len(a):,} pairs of neighbours")
    for version, table in (("plain", rides), ("departures", as_departures(rides, shape))):
        for place, one, two in (("ahead", a, b), ("behind", b, a), ("far", *far)):
            t = measure(Cells(table, shape, np.asarray(one), np.asarray(two)), np.random.default_rng(0))
            # By stops and length: section numbers change when a new day brings new routes.
            for side in "ab":
                t = t.join(data.sections.select(pl.col("s").cast(pl.Int64).alias(side), pl.col("from_code", "to_code", "length_m").name.suffix(f"_{side}")), on=side, how="left")
            t.write_parquet(OUT / f"bends_{version}_{place}.parquet")
            say(f"{version}, the second section is {place}", t)


if __name__ == "__main__":
    sys.exit(main())

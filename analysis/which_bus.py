"""Two buses on the same road at the same time differ. How much of that could we have known: from the line, or from how the ride went so far?

Each bus is compared with the other buses of its section and half hour on that day, in log travel time. What the road does is out of it, then.
Then we guess this difference for days that were not used to learn from:
  from the line: how this line usually differs from the others on this section (on the other half of the days)
  from the ride as well: how much slower than its line the same bus was on five sections before this one. The very last section is left out,
  since it shares a stop time with this one, and an error in that would be in both.
What no guess takes away is left to the single pass: lights, passengers, and our own errors in the stop times.

Done for one section, and for rides of 3 and 8. Only buses with at least six sections behind them count, in all three guesses.

uv run python analysis/which_bus.py
"""

import numpy as np
import polars as pl
from departures import CAP, LEFT_OUT, ordinary_days
from one_section import BLOCKS, CACHE, LEAST_CELL, write_runs
from provenance import save

RUNS, STEADY, BEFORE = [1, 3, 8], 20, (2, 7)  # STEADY: a line's usual counts fully only when it rests on many more buses than this


def of_day(k, d):
    """One day: every bus less the mean of the others in its half hour."""
    x = pl.col("x")
    r = pl.read_parquet(CACHE / f"{k}_{d:03d}.parquet", columns=["key", "ride", "line", "seq", "bin", "t"]).with_columns(x=pl.col("t").cast(pl.Float64).log(), n=pl.len().over("key", "bin")).filter(pl.col("n") >= LEAST_CELL)
    return r.select("key", "ride", "line", "seq", "n", off=(x - (x.sum().over("key", "bin") - x) / (pl.col("n") - 1)).clip(-1.5, 1.5))


def usual_of_lines(k, days):
    """How each line usually differs on each stretch, for the two halves of the days apart."""
    sums = [pl.concat([of_day(k, d).group_by("key", "line").agg(s=pl.col("off").sum(), c=pl.len()) for d in days if d % 2 == half]).group_by("key", "line").agg(pl.col("s", "c").sum()) for half in (0, 1)]
    return [s.select("key", "line", usual=pl.col("s") / (pl.col("c") + STEADY)) for s in sums]


def main():
    days = ordinary_days()
    write_runs(days, RUNS)
    n_days = range(len(days))
    single = usual_of_lines(1, n_days)
    out = {}
    for k in RUNS:
        lines = single if k == 1 else usual_of_lines(k, n_days)
        sums = np.zeros((len(days), 8))
        for d in n_days:
            learnt = 1 - d % 2
            behind = of_day(1, d).join(single[learnt], on=["key", "line"], how="left").select("ride", "seq", own=pl.col("off") - pl.col("usual").fill_null(0)).sort("ride", "seq")
            behind = behind.with_columns(behind=pl.mean_horizontal(*(pl.col("own").shift(i).over("ride") for i in range(*BEFORE))), whole=pl.col("seq") - pl.col("seq").shift(BEFORE[1] - 1).over("ride") == BEFORE[1] - 1).filter("whole")
            r = of_day(k, d).join(lines[learnt], on=["key", "line"], how="left").with_columns(pl.col("usual").fill_null(0)).join(behind.select("ride", "seq", "behind"), on=["ride", "seq"]).drop_nulls()
            y, n, usual, b = (r[c].to_numpy().astype(float) for c in ("off", "n", "usual", "behind"))
            left = y - usual
            # buses, variance of a bus, taken away by the line, and the sums for the ride's slope
            sums[d] = len(y), (y * y * (n - 1) / n).sum(), (y * y - left * left).sum(), (left * b).sum(), (b * b).sum(), b.sum(), left.sum(), 0

        def result(which):
            s = sums[which]
            slope = {h: s[which % 2 == h, 3].sum() / s[which % 2 == h, 4].sum() for h in (0, 1)}
            other = np.array([slope[1 - d % 2] for d in which])
            by_ride = 2 * other * s[:, 3] - other**2 * s[:, 4]
            total = s[:, 1].sum()
            return np.array([s[:, 2].sum() / total, by_ride.sum() / total, 1 - (s[:, 2].sum() + by_ride.sum()) / total, total / s[:, 0].sum(), slope[0] / 2 + slope[1] / 2])

        every = np.arange(len(days))
        full, rest = result(every), np.array([result(every[every % BLOCKS != b]) for b in range(BLOCKS)])
        error = np.sqrt((BLOCKS - 1) / BLOCKS * ((rest - rest.mean(0)) ** 2).sum(0))
        out[str(k)] = {"buses": int(sums[:, 0].sum()), **{n: [float(v), float(e)] for n, v, e in zip(("line", "ride", "pass", "variance", "slope"), full, error)}}
        print(f"{k} sections, {sums[:, 0].sum():,.0f} buses: line {full[0]:.1%} ±{error[0]:.1%}, ride {full[1]:.1%} ±{error[1]:.1%}, the rest {full[2]:.1%}; standard deviation {full[3] ** 0.5:.3f} -> {(full[3] * full[2]) ** 0.5:.3f}; slope {full[4]:.2f}", flush=True)
    save("which_bus", out, __file__, days, LEFT_OUT, cap=CAP, least_others=LEAST_CELL, steady=STEADY, sections_before=[BEFORE[0], BEFORE[1] - 1])


if __name__ == "__main__":
    main()

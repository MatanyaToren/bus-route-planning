"""Which tells more, in advance, about how long a bus will take: the usual time of that half hour of the day, or how congested the section
was in the half hour before? Each section by itself, in seconds.

This replaces the comparison of 2.2 as evidence about the hour (that one sorted buses by the congestion of their own half hour, which is
known only afterwards). Both things compared here are known before the bus:
  usual           the mean log travel time of the section at that half hour of the day, learnt on the other half of the days
  half hour before   the mean log travel time of the section's buses in the half hour before, on the same day (at least LEAST_IN buses)
Forecasts of a bus's log travel time, each learnt on the other half of the days, section by section: the section's mean (nothing known),
the usual time, a straight line in the half hour before, and a straight line in both. Errors are in seconds: the bus's time less the
exponent of the forecast. The floor is what no forecast of the half hour can remove, the differences between buses of the same half hour
(their variance about its mean, from half hours of two or more buses). A forecast's share is how much of the error above the floor it
removes, against knowing nothing. Only buses that have all of these, on sections with at least LEAST of them.
The buses are also split by what was known before them, never by how their own half hour turned out: the congestion of the half hour
before (clear, slow, jammed, as in within_levels.py).

uv run python analysis/hour_or_before.py        (reads the stretches of stretches.py)
"""

import numpy as np
import polars as pl
import stretches
from departures import LEFT_OUT, ordinary_days
from next_section import Q
from provenance import save
from stretches import LEAST_IN, PIECES

LEAST, LEAST_CLASS = 200, 50  # buses of a section; of a section in one class of the half hour before
CLASSES, NAMES = [1.25, 1.8], ["clear", "slow", "jammed"]
WAYS = ["nothing", "usual", "half hour before", "both"]


def fitted(r, xs):
    """A straight line in the columns `xs`, fitted per section on one half of the days and given on the other: least squares from sums."""
    cols = ["one", *xs]
    t = r.with_columns(one=pl.lit(1.0))
    sums = t.group_by("key", "half").agg(*[(pl.col(a) * pl.col(b)).sum().alias(f"{a}*{b}") for i, a in enumerate(cols) for b in cols[i:]], *[(pl.col(a) * pl.col("lx")).sum().alias(f"{a}*y") for a in cols])
    k = len(cols)
    A = np.zeros((sums.height, k, k))
    for i, a in enumerate(cols):
        for j, b in enumerate(cols[i:], i):
            A[:, i, j] = A[:, j, i] = sums[f"{a}*{b}"].to_numpy()
    y = np.stack([sums[f"{a}*y"].to_numpy() for a in cols], 1)
    beta = np.linalg.solve(A + 1e-9 * np.eye(k), y[..., None])[..., 0]
    learnt = sums.select("key", half=1 - pl.col("half")).with_columns(*[pl.Series(f"b_{a}", beta[:, i]) for i, a in enumerate(cols)])
    t = t.join(learnt, on=["key", "half"], how="left")
    return sum(pl.col(f"b_{a}") * pl.col(a) for a in cols), t


def buses(days):
    """Every bus with the four forecasts, its own time and the variance between the buses of its half hour."""
    out = []
    for b in stretches.pieces(PIECES):
        r = stretches.prepare(stretches.read(1, days, b, ["bin", "t"]), len(days)).collect()
        cells = r.group_by("key", "day", "bin").agg(m=pl.col("lx").mean(), n=pl.len(), vx=pl.col("x").var())
        before = cells.filter(pl.col("n") >= LEAST_IN).select("key", "day", bin=pl.col("bin") + 1, before="m")
        r = r.join(before, on=["key", "day", "bin"], how="inner").join(cells.select("key", "day", "bin", "n", "vx"), on=["key", "day", "bin"])
        r = stretches.held_out(r.lazy(), ["key", "bin"], "lx", "usual_lx", least=10)
        r = stretches.held_out(r, ["key"], "lx", "mean_lx", least=50).collect().drop_nulls(["usual_lx", "mean_lx"])
        line_before, r = fitted(r, ["before"])
        r = r.with_columns(f_before=line_before).drop(pl.selectors.starts_with("b_"))
        line_both, r = fitted(r, ["before", "usual_lx"])
        r = r.with_columns(f_both=line_both).drop(pl.selectors.starts_with("b_"))
        r = r.drop_nulls(["f_before", "f_both"]).filter(pl.col("n") >= 2)
        e = {w: (pl.col("x") - pl.col(f).exp()) ** 2 for w, f in zip(WAYS, ("mean_lx", "usual_lx", "f_before", "f_both"))}
        known = pl.col("before") - pl.col("free")
        out.append(r.select("key", c=known.exp().cut(CLASSES).to_physical().cast(pl.Int8), floor=pl.col("vx"), **e))
    return pl.concat(out)


def shares(g):
    """Per row: the mean squared error of each way, the floor, and the share of the error above the floor that each way removes."""
    rest = pl.col("nothing") - pl.col("floor")
    return g.with_columns(*[((pl.col("nothing") - pl.col(w)) / rest).alias(f"share {w}") for w in WAYS[1:]])


def summary(t):
    return {"sections": t.height, "buses": int(t["buses"].sum()),
            "error_s": {w: np.quantile(np.sqrt(t[w]), Q) for w in [*WAYS, "floor"]},
            "share": {w: np.quantile(t[f"share {w}"], Q) for w in WAYS[1:]},
            "before_beats_usual": float((t["half hour before"] < t["usual"]).mean()),
            "both_beats_usual": float((t["both"] < t["usual"]).mean()), "both_beats_before": float((t["both"] < t["half hour before"]).mean())}  # fmt: skip


def main():
    days = ordinary_days()
    stretches.ensure(days)
    every = buses(days)
    mean = lambda: [pl.col(w).mean() for w in [*WAYS, "floor"]]
    per = shares(every.group_by("key").agg(*mean(), buses=pl.len()).filter(pl.col("buses") >= LEAST))
    result = {"all": summary(per), "by_before": {}}
    print("all", {w: np.round(v[2], 1) for w, v in result["all"]["error_s"].items()}, {w: np.round(v[2], 2) for w, v in result["all"]["share"].items()}, result["all"]["before_beats_usual"])
    by = shares(every.group_by("key", "c").agg(*mean(), buses=pl.len()).filter(pl.col("buses") >= LEAST_CLASS))
    for c, name in enumerate(NAMES):
        g = by.filter(pl.col("c") == c)
        result["by_before"][name] = summary(g)
        print(name, g.height, {w: np.round(v[2], 1) for w, v in result["by_before"][name]["error_s"].items()}, {w: np.round(v[2], 2) for w, v in result["by_before"][name]["share"].items()}, result["by_before"][name]["before_beats_usual"])
    save("hour_or_before", result, __file__, days, LEFT_OUT, least_buses=LEAST, least_in_class=LEAST_CLASS, least_before=LEAST_IN, classes=CLASSES)


if __name__ == "__main__":
    main()

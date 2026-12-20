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
Also the neighbour: the section before it on a line (next_section.pairs_of), in its half hour before, alone and with the others.
Limits for the slowest 5%: each forecast plus the 95th percentile of its errors (in logs), learnt on the other half of the days per section,
and per class of the half hour before where the forecast knows it (at least LEAST_LIMIT buses, or the section's). Judged by how many buses
pass it, by what was known before them, and by how high it is: its mean height above the forecast's median, in seconds, and how many
seconds the buses that pass it are late by.

uv run python analysis/hour_or_before.py        (reads the stretches of stretches.py)
"""

import numpy as np
import polars as pl
import stretches
from departures import LEFT_OUT, ordinary_days
from next_section import Q, pairs_of
from provenance import save
from stretches import LEAST_IN, PIECES

LEAST, LEAST_CLASS = 200, 50  # buses of a section; of a section in one class of the half hour before
CLASSES, NAMES = [1.25, 1.8], ["clear", "slow", "jammed"]
WAYS = ["nothing", "usual", "half hour before", "both", "neighbour before", "itself and neighbour", "all three"]
FORECASTS = {"nothing": "mean_lx", "usual": "usual_lx", "half hour before": "f_before", "both": "f_both", "neighbour before": "f_neighbour", "itself and neighbour": "f_two", "all three": "f_all"}
LINES = {"f_before": ["before"], "f_both": ["before", "usual_lx"], "f_neighbour": ["neighbour"], "f_two": ["before", "neighbour"], "f_all": ["before", "neighbour", "usual_lx"]}
LIMITED, LEAST_LIMIT = ["usual", "half hour before", "both"], 30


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


def all_cells(days):
    """Every half hour of every section on every day: the mean log travel time of its buses and how many."""
    out = []
    for b in stretches.pieces(PIECES):
        r = stretches.prepare(stretches.read(1, days, b, ["bin", "t"]), len(days))
        out.append(r.group_by("key", "day", "bin").agg(m=pl.col("lx").mean(), n=pl.len()).collect())
    return pl.concat(out)


def limits(r):
    """For each forecast in LIMITED: whether the bus passed its 95% limit, how high the limit is above the forecast's median, and by how much."""
    out = []
    for w in LIMITED:
        f = FORECASTS[w]
        t = r.with_columns(e=pl.col("lx") - pl.col(f))
        by = ["key"] if w == "usual" else ["key", "c"]  # a forecast that knows the half hour before may widen its limit after a jam
        q = lambda by: t.group_by(*by, "half").agg(q95=pl.col("e").quantile(0.95), q50=pl.col("e").quantile(0.5), k=pl.len()).filter(pl.col("k") >= LEAST_LIMIT).with_columns(half=1 - pl.col("half")).drop("k")
        t = t.join(q(by), on=[*by, "half"], how="left").join(q(["key"]).rename({"q95": "q95_s", "q50": "q50_s"}), on=["key", "half"], how="left")
        t = t.with_columns(limit=(pl.col(f) + pl.coalesce("q95", "q95_s")).exp(), middle=(pl.col(f) + pl.coalesce("q50", "q50_s")).exp())
        out.append(t.select(**{f"pass {w}": (pl.col("x") > pl.col("limit")).cast(pl.Float64), f"height {w}": pl.col("limit") - pl.col("middle"), f"late {w}": pl.when(pl.col("x") > pl.col("limit")).then(pl.col("x") - pl.col("limit"))}))
    return pl.concat(out, how="horizontal")


def buses(days):
    """Every bus with the forecasts, its own time, the variance between the buses of its half hour, and the limits."""
    cells = all_cells(days)
    pairs = pairs_of(days, cells.select("key").unique())[1].unique("b", keep="first", maintain_order=True)
    neighbour = cells.filter(pl.col("n") >= LEAST_IN).join(pairs.select("a", "b"), left_on="key", right_on="a").select(key="b", day="day", bin=pl.col("bin") + 1, neighbour="m")
    before = cells.filter(pl.col("n") >= LEAST_IN).select("key", "day", bin=pl.col("bin") + 1, before="m")
    out = []
    for b in stretches.pieces(PIECES):
        r = stretches.prepare(stretches.read(1, days, b, ["bin", "t"]), len(days)).collect()
        within = r.group_by("key", "day", "bin").agg(n=pl.len(), vx=pl.col("x").var())
        r = r.join(before, on=["key", "day", "bin"], how="inner").join(neighbour, on=["key", "day", "bin"], how="inner").join(within, on=["key", "day", "bin"])
        r = stretches.held_out(r.lazy(), ["key", "bin"], "lx", "usual_lx", least=10)
        r = stretches.held_out(r, ["key"], "lx", "mean_lx", least=50).collect().drop_nulls(["usual_lx", "mean_lx"])
        for name, xs in LINES.items():
            line, r = fitted(r, xs)
            r = r.with_columns(line.alias(name)).drop(pl.selectors.starts_with("b_"))
        r = r.drop_nulls(list(LINES)).filter(pl.col("n") >= 2)
        known = pl.col("before") - pl.col("free")
        r = r.with_columns(c=known.exp().cut(CLASSES).to_physical().cast(pl.Int8))
        e = {w: (pl.col("x") - pl.col(f).exp()) ** 2 for w, f in FORECASTS.items()}
        out.append(pl.concat([r.select("key", "c", floor=pl.col("vx"), **e), limits(r)], how="horizontal"))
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
            "both_beats_usual": float((t["both"] < t["usual"]).mean()), "both_beats_before": float((t["both"] < t["half hour before"]).mean()),
            "limits": {w: {k: np.quantile(t[f"{k} {w}"].drop_nulls(), Q) for k in ("pass", "height", "late")} for w in LIMITED}}  # fmt: skip


def main():
    days = ordinary_days()
    stretches.ensure(days)
    every = buses(days)
    mean = lambda: [pl.col(w).mean() for w in [*WAYS, "floor", *(f"{k} {w}" for w in LIMITED for k in ("pass", "height", "late"))]]
    per = shares(every.group_by("key").agg(*mean(), buses=pl.len()).filter(pl.col("buses") >= LEAST))
    result = {"all": summary(per), "by_before": {}}
    print("limits", {w: {k: np.round(v[2], 3) for k, v in x.items()} for w, x in result["all"]["limits"].items()})
    print("all", {w: np.round(v[2], 1) for w, v in result["all"]["error_s"].items()}, {w: np.round(v[2], 2) for w, v in result["all"]["share"].items()}, result["all"]["before_beats_usual"])
    by = shares(every.group_by("key", "c").agg(*mean(), buses=pl.len()).filter(pl.col("buses") >= LEAST_CLASS))
    for c, name in enumerate(NAMES):
        g = by.filter(pl.col("c") == c)
        result["by_before"][name] = summary(g)
        print(name, "limits", {w: {k: np.round(v[2], 3) for k, v in x.items()} for w, x in result["by_before"][name]["limits"].items()})
        print(name, g.height, {w: np.round(v[2], 1) for w, v in result["by_before"][name]["error_s"].items()}, {w: np.round(v[2], 2) for w, v in result["by_before"][name]["share"].items()}, result["by_before"][name]["before_beats_usual"])
    save("hour_or_before", result, __file__, days, LEFT_OUT, least_buses=LEAST, least_in_class=LEAST_CLASS, least_before=LEAST_IN, classes=CLASSES, least_for_a_limit=LEAST_LIMIT)


if __name__ == "__main__":
    main()

"""Pairs of neighbouring sections whose travel times do not grow in proportion.

For each pair, every cell (half hour of one day) has some true travel time X on the first section and Y on the second, both relative
to a free road. We fit  Y = c0 + c1 X + c2 X^2  over the cells. A bend is c2 different from zero.

X is never seen, only single buses that scatter around it, and that scatter flattens and bends a plain fit. But for different buses i, k
of one cell, x_i x_k is X^2 on average, and so on up to X^4, and y_j x_i x_k is Y X^2. So the fit uses only products of different buses.
The certainty comes from leaving out one day at a time.

To know how many bends luck alone gives, the same is done on made-up data: the same first section, and a second that follows the straight
fit, with whole days of real deviations from that fit dealt out again in random order and with random sign.

Or is it just the rush hour, in which both sections get slow for reasons of their own? (`at_the_same_hour`) Pairs that bend on one half of
the days are looked at on the other half: at the same half hour of the day, how congested is the second section on the days when the first
one is clear, slow and jammed (AHEAD)? If only the hour counted, it would be the same. Congestion and buses as in next_section.py.

The travel times are those of departures.load (the stretch cache), relative to the free road of departures.usual: the 10th percentile of
a section's usual levels over the half hours of the day. They are kept in a folder of single passages per day while the script runs,
one folder per script and cap (data/analysis/cache/bends, bends_cap4, roads_that_meet), so that no run overwrites another one's files.

uv run python analysis/bends.py            prints the counts, and saves them with the histograms of some pairs. Every pair goes to
                                           data/analysis/bends_*.parquet, to look a pair up by hand (nothing reads these files)
"""

import sys

import numpy as np
import polars as pl
from departures import BIN_MIN, CAP, CLIP, FIRST_MIN, LEFT_OUT, VARIANT, Days, along_a_line, load, ordinary_days, rides_of, usual, without_a_common_line
from next_section import Q, half_hours, together
from provenance import save
from stretches import jackknife, stop_names

from transit.config import DATA_DIR

OUT = DATA_DIR / "analysis"
CACHE = OUT / "cache"
LEAST = 4  # buses of the first section in a cell
CELLS, DAYS = 120, 15  # cells and days a pair needs
SPREAD = 0.08  # true spread of the first section's travel time, so that there is something to follow


class Rides:
    """Single passages (s, ride_id, bin, v) kept in one file a day, and read one day at a time: the days `which` (places in `files`).
    `level` is taken off, where given."""

    def __init__(self, files, which=None, level=None):
        self.files, self.n_days, self.level = files, len(files), level
        self.which = list(range(len(files))) if which is None else which

    def each(self, sections=None):
        for k in self.which:
            r = pl.scan_parquet(self.files[k])
            r = (r if sections is None else r.filter(pl.col("s").is_in(list(sections)))).collect()
            if self.level is not None:
                r = r.with_columns(v=pl.Series(r["v"].to_numpy() - self.level[r["s"].to_numpy(), r["bin"].to_numpy(), k])).filter(pl.col("v").is_not_nan())
            yield k, r


def prepare(data: Days, name: str) -> Rides:
    """Single passages with the travel time relative to the free road of departures.usual, written to the folder of `name` (the script)
    and of the cap, one file a date."""
    level, above = usual(data)
    free = np.nanmin(level - above, axis=1)  # relative to the section's median
    sections = data.sections.with_columns(free=pl.Series(free)).filter(pl.col("free").is_finite()).select("section_id", "s", "free", "median")
    folder = CACHE / f"{name}{VARIANT}"
    folder.mkdir(parents=True, exist_ok=True)
    files = [folder / f"{d}.parquet" for d in data.days]
    for d, path in zip(data.days, files):
        r = rides_of(d).join(sections, on="section_id")
        r.select("s", pl.col("ride_id").hash(), pl.col("bin").cast(pl.Int32), v=((pl.col("x") - pl.col("median")).clip(-CLIP, CLIP) - pl.col("free")).exp()).write_parquet(path)
    return Rides(files)


class Cells:
    """Sums over the buses of every cell, from which the products of different buses follow."""

    def __init__(self, rides, shape, a, b):
        self.a, self.b, self.shape = a, b, shape
        sums, number = np.zeros(shape[0]), np.zeros(shape[0])
        for _, r in rides.each():
            c = r.group_by("s").agg(pl.col("v").sum(), n=pl.len())
            sums[c["s"].to_numpy()] += c["v"].to_numpy()
            number[c["s"].to_numpy()] += c["n"].to_numpy()
        self.centre = np.where(number > 0, sums / np.maximum(number, 1), np.nan)
        self.p = np.zeros((5, *shape))
        # Buses that drove both sections in the cell: their products with themselves must be taken out.
        pairs = pl.DataFrame({"pair": np.arange(len(a)), "s": a, "s2": b}, schema={"pair": pl.Int64, "s": pl.UInt32, "s2": pl.UInt32})
        self.same = np.zeros((4, len(a), *shape[1:]), np.float32)  # n, sum y, sum x y, sum x^2 y
        self.same_x = np.zeros((2, len(a), *shape[1:]), np.float32)  # sum x, sum x^2
        for day, part in rides.each():
            part = part.with_columns(v=pl.col("v") - pl.Series(self.centre[part["s"].to_numpy()]))
            c = part.group_by("s", "bin").agg(pl.len().alias("n"), *((pl.col("v") ** k).sum().alias(f"p{k}") for k in (1, 2, 3, 4)))
            at = c["s"].to_numpy(), c["bin"].to_numpy(), day
            for k, name in enumerate(("n", "p1", "p2", "p3", "p4")):
                self.p[k][at] = c[name].to_numpy()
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


def measure(cells, rng, least_cells=CELLS, least_days=DAYS):
    """One row per pair that has enough: the slope where the first section is clear (its 10th percentile) and where it is slow (90th)."""
    rows = []
    for i in range(len(cells.a)):
        w, x, parts = cells.moments(i)
        there = (w > 0).any(0)
        if (w > 0).sum() < least_cells or there.sum() < least_days:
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
            se = jackknife(slopes[1:])
            row |= {f"{name}slope_clear": slopes[0, 0], f"{name}slope_slow": slopes[0, 1], f"{name}bend": slopes[0, 2], f"{name}bend_error": se[2], f"{name}c0": c[0, 0], f"{name}c1": c[0, 1], f"{name}c2": c[0, 2],
                    f"{name}one_sign": bool((np.sign(slopes[:, 2]) == np.sign(slopes[0, 2])).all())}  # fmt: skip
        s = fit(w, x, y, bend=False)
        rows.append(row | {"slope": s[0, 1], "slope_error": jackknife(s[1:])[1]})
    found = pl.DataFrame(rows)
    return found.with_columns(a=pl.Series(cells.a[found["pair"].to_numpy()].astype(np.int64)), b=pl.Series(cells.b[found["pair"].to_numpy()].astype(np.int64)),
                              centre_a=pl.Series(cells.centre[cells.a[found["pair"].to_numpy()]]), centre_b=pl.Series(cells.centre[cells.b[found["pair"].to_numpy()]]))  # fmt: skip


AHEAD, LEAST_SAME = [1.25, 1.8], 10  # clear, slow and jammed; half hours with the first section slow (or jammed) and other days at the same time to compare with
LEAST_SHOWN = 3  # days behind every point of the example
RISE = 0.3  # a queue ends in a clear rise: the slope where the first section is slow


def with_stops(t, data):
    """Names the sections by stops and length: section numbers change when a new day brings new routes."""
    for side in "ab":
        t = t.join(data.sections.select(pl.col("s").cast(pl.Int64).alias(side), pl.col("from_code", "to_code", "length_m").name.suffix(f"_{side}")), on=side, how="left", maintain_order="left")
    return t


def summary(t):
    bent = lambda prefix, limit, sign: t[f"{prefix}bend"] * sign > limit * t[f"{prefix}bend_error"]
    queue = lambda prefix: bent(prefix, 3, 1) & (t[f"{prefix}slope_slow"] > RISE)
    highs = [0, 1.3, 1.6, 2, 3, 99]
    return {
        "pairs": len(t), "slope": t["slope"].median(), "slope_clear": t["slope_clear"].median(), "slope_slow": t["slope_slow"].median(),
        "bent": {str(k): {"steeper": bent("", k, 1).sum(), "flatter": bent("", k, -1).sum(), "steeper_by_luck": bent("made_up_", k, 1).sum(), "flatter_by_luck": bent("made_up_", k, -1).sum()} for k in (2, 3, 4)},
        "queues": queue("").sum(), "queues_by_luck": queue("made_up_").sum(),
        "by_slowest": [{"from": a, "to": b, "pairs": (here := t["high"].is_between(a, b, closed="left")).sum(), "queues": (queue("") & here).sum(), "queues_by_luck": (queue("made_up_") & here).sum()} for a, b in zip(highs[:-1], highs[1:])],
    }  # fmt: skip


def say(name, r):
    print(f"\n{name}: {r['pairs']:,} pairs. Middle pair: slope {r['slope']:.2f}; where clear {r['slope_clear']:.2f}, where slow {r['slope_slow']:.2f}")
    for limit, c in r["bent"].items():
        print(f"  over {limit} standard errors: steeper when slow {c['steeper']:4d}, flatter {c['flatter']:4d}   |  in made-up straight data {c['steeper_by_luck']:4d} and {c['flatter_by_luck']:4d}")
    print(f"  look like a queue: {r['queues']}, by luck {r['queues_by_luck']}", flush=True)


def examples(t, how, rides, shown=6):
    """Clear cases for a figure, no section twice: histogram of different buses in one half hour, the fitted curve, and measured averages."""
    t = t.with_columns(z=pl.col("bend") / pl.col("bend_error"))
    if how == "queue":
        t = t.filter(pl.col("one_sign"), pl.col("z") > 3, pl.col("bend") > 0.6, pl.col("slope_slow") > RISE, pl.col("high") > 1.6).sort("z", descending=True)
    elif how == "flatter":
        t = t.filter(pl.col("one_sign"), pl.col("z") < -3, pl.col("bend") < -0.6, pl.col("slope_slow") < pl.col("slope_clear") / 2).sort("z")
    else:
        t = t.filter(pl.col("z").abs() < 0.5, pl.col("slope") > 0.5, pl.col("bend_error") < 0.15).sort("spread", descending=True)
    names = stop_names()
    taken, found = set(), []
    for r in t.to_dicts():
        if len(found) == shown or {r["a"], r["b"]} & taken:
            continue
        taken |= {r["a"], r["b"]}
        some = pl.concat([part.with_columns(day=pl.lit(k)) for k, part in rides.each({r["a"], r["b"]})])
        x, y = (some.filter(pl.col("s") == r[k]).select("ride_id", "bin", "day", "v") for k in "ab")
        both = x.join(y, on=["day", "bin"], suffix="2").filter(pl.col("ride_id") != pl.col("ride_id2")).with_columns(w=1 / pl.len().over("day", "bin"))
        u, v = both["v"].to_numpy(), both["v2"].to_numpy()
        edges = [np.linspace(min(0.5, np.quantile(k, 0.01)), np.quantile(k, 0.985), 46) for k in (u, v)]
        h = np.histogram2d(u, v, bins=edges, weights=both["w"].to_numpy())[0]
        at = np.linspace(r["low"], max(r["high"], r["low"] + 0.1), 30)
        z = at - r["centre_a"]
        found.append({"stops": [names[r[k]] for k in ("from_code_b", "to_code_b", "from_code_a", "to_code_a")], "length_a": r["length_m_a"], "length_b": r["length_m_b"], "slope_clear": r["slope_clear"], "slope_slow": r["slope_slow"],
                      "x": [edges[0][0], edges[0][-1]], "y": [edges[1][0], edges[1][-1]], "histogram": np.round(h, 1), "curve": [at, r["centre_b"] + r["c0"] + r["c1"] * z + r["c2"] * z**2], "points": measured(x, y)})  # fmt: skip
    return found


def measured(x, y, edges=(0.2, 0.4, 0.6, 0.75, 0.85, 0.91, 0.95, 0.98)):
    """Mean travel times on both sections in half hours sorted by how slow the first one is. A third of the buses
    sorts, another third is averaged on the first section, and the last third on the second."""
    group = pl.col("ride_id").hash(3) % 3
    cell = lambda t, k, name: t.filter(group == k).group_by("day", "bin").agg(pl.col("v").mean().alias(name))
    cells = cell(x, 0, "sorts").join(cell(x, 1, "own"), on=["day", "bin"]).join(cell(y, 2, "other"), on=["day", "bin"]).sort("sorts")
    cells = cells.with_columns(part=pl.Series(np.digitize(np.arange(len(cells)) / len(cells), edges))).group_by("part").agg(pl.col("own", "other").mean()).sort("part")
    return [cells["own"].to_numpy(), cells["other"].to_numpy()]


def again(table, shape, one, two):
    """Pairs that steepen clearly on every other day: how many do so on the remaining days?"""
    found = []
    for k in (0, 1):
        t = measure(Cells(Rides(table.files, table.which[k::2], table.level), shape, one, two), np.random.default_rng(k), CELLS // 2, DAYS // 2)
        found.append(t.select("pair", z=pl.col("bend") / pl.col("bend_error"), end="slope_slow"))
    out, picked = [], []
    for first, then in ((0, 1), (1, 0)):
        j = found[first].join(found[then], on="pair", suffix="2")
        bends = (pl.col("z") > 3) & (pl.col("end") > RISE)
        q = j.filter(bends)
        out.append({"found": len(q), "again": q.filter(pl.col("z2") > 2).height, "all": len(j), "all_over_2": j.filter(pl.col("z2") > 2).height})
        picked.append({"queues": found[first].filter(bends)["pair"].to_numpy(), "straight": found[first].filter(pl.col("z").abs() < 1)["pair"].to_numpy()})
    return out, picked


def by_hour_and_ahead(cells, first, second, half):
    """Per pair and half hour of the day, on one half of the days: the second section when the first is clear, slow or jammed (`ahead` 0, 1, 2);
    n is the number of days."""
    pairs = pl.DataFrame({"a": first, "b": second}, schema={"a": pl.UInt64, "b": pl.UInt64}).unique()
    r = together(cells.filter(pl.col("half") == half), pairs).with_columns(ahead=pl.col("now_a").cut(AHEAD).to_physical().cast(pl.Int8), log=pl.col("now_b").log().cast(pl.Float64))
    return r.group_by("a", "b", "bin", "ahead").agg(m=pl.col("log").mean(), s=pl.col("seconds").mean(), over=(pl.col("now_b") > 1.8).mean(), n=pl.len() / 2)


def at_the_same_hour(by):
    """Per pair, the second section's congestion when the first is slow against clear, and jammed against slow: at any hour, and compared
    at the same half hour of the day, where every half hour of the day counts by how many days of both kinds it has."""
    out = []
    for name, low, high in (("slow", 0, 1), ("jammed", 1, 2)):
        two = by.filter(pl.col("ahead") == low).join(by.filter(pl.col("ahead") == high), on=["a", "b", "bin"], how="full", coalesce=True, suffix="_high").with_columns(w=(pl.col("n") * pl.col("n_high") / (pl.col("n") + pl.col("n_high"))).fill_null(0))
        mean = lambda c, w: (pl.col(c) * pl.col(w)).sum() / pl.col(w).sum()
        g = two.group_by("a", "b").agg(
            days=pl.col("n_high").filter(pl.col("w") > 0).sum(), weight=pl.col("w").sum(),
            any_hour=(mean("m_high", "n_high") - mean("m", "n")).exp(), same_hour=(mean("m_high", "w") - mean("m", "w")).exp(), seconds=mean("s_high", "w") - mean("s", "w"), over=mean("over", "w"), over_high=mean("over_high", "w"))  # fmt: skip
        out.append(g.filter(pl.col("days") >= LEAST_SAME, pl.col("weight") >= LEAST_SAME / 2).with_columns(step=pl.lit(name)))
    return pl.concat(out)


def main():
    days = ordinary_days()
    data = load(days)
    rides = prepare(data, "bends")
    shape = (len(data.sections), data.total.shape[2], len(days))
    a, b, _ = along_a_line(data, 1)
    far = without_a_common_line(data, 8000, 16000, len(a))
    print(f"{len(days)} days, {len(a):,} pairs of neighbours")
    result, kept = {"neighbours": len(a)}, {}
    for place, one, two in (("ahead", a, b), ("behind", b, a), ("far", *far)):
        one, two = np.asarray(one), np.asarray(two)
        t = with_stops(measure(Cells(rides, shape, one, two), np.random.default_rng(0)), data)
        t.write_parquet(OUT / f"bends_plain_{place}{VARIANT}.parquet")
        r = result[f"plain_{place}"] = summary(t)
        say(f"the second section is {place}", r)
        r["again"], picked = again(rides, shape, one, two)
        print("  found on half of the days, and again on the other half:", *(f"{v['again']} of {v['found']} (of all pairs {v['all_over_2'] / v['all']:.0%})" for v in r["again"]), flush=True)
        kept[place] = t, picked
    t, picked = kept["behind"]
    z = pl.col("bend") / pl.col("bend_error")
    if not VARIANT:
        half_hour, ids = half_hours(days), data.sections["section_id"].to_numpy().astype(np.uint64)
        result["same_hour"] = {}
        for kind in ("queues", "straight"):
            # picked on the days of one half (the even places, then the odd ones), measured on the other
            hours = [by_hour_and_ahead(half_hour, ids[b[p[kind]]], ids[a[p[kind]]], 1 - k) for k, p in enumerate(picked)]
            v = pl.concat([at_the_same_hour(by) for by in hours]).group_by("a", "b", "step").mean()
            if kind == "queues":  # in full: the pair with the most days to compare at the same half hour, with the section ahead slow and jammed
                top = v.filter(pl.col("step") == "jammed").sort("weight", "a", descending=True).row(0, named=True)
                shown = next(h for by in hours if len(h := by.filter(pl.col("a") == top["a"], pl.col("b") == top["b"]))).filter(pl.col("n") >= LEAST_SHOWN).sort("ahead", "bin")
                code = {int(i): (f, t) for i, f, t in data.sections.select("section_id", "from_code", "to_code").iter_rows()}
                ends = [stop_names()[c] for c in (*code[top["b"]], code[top["a"]][1])]  # the buses drive from the section behind (b) to the one ahead (a)
                result["same_hour_example"] = {"stops": ends, **{c: top[c] for c in ("same_hour", "any_hour", "seconds")}, "ahead": [{"hour": (FIRST_MIN + (g["bin"].to_numpy() + 0.5) * BIN_MIN) / 60, "congestion": g["m"].exp().to_numpy(), "days": g["n"].to_numpy()} for _, g in shown.group_by("ahead", maintain_order=True)], "ahead_levels": shown["ahead"].unique().sort().to_list()}
                print("  example:", ends, {c: round(top[c], 2) for c in ("same_hour", "any_hour", "seconds", "weight")})
            result["same_hour"][kind] = {}
            for step in ("slow", "jammed"):
                g = v.filter(pl.col("step") == step)
                row = result["same_hour"][kind][step] = {"pairs": g.height, "more": float((g["same_hour"] > 1).mean())} | {c: np.quantile(g[c], Q) for c in ("any_hour", "same_hour", "seconds", "over", "over_high")}
                print(f"  {kind}, the one ahead {step}: {g.height} pairs; the one behind, same hour {np.round(row['same_hour'], 2)}, any hour {np.round(row['any_hour'], 2)}, seconds {np.round(row['seconds'], 1)}, over 1.8 {row['over'][2]:.0%} -> {row['over_high'][2]:.0%}; more congested in {row['more']:.0%}")
    places, seen = 0, set()
    for r in t.filter((z > 3) & (pl.col("slope_slow") > RISE)).sort(z, descending=True).to_dicts():
        places += not {r["a"], r["b"]} & seen
        seen |= {r["a"], r["b"]}
    result["places"] = places
    print(f"\n{places} separate places")
    if not VARIANT:
        result["examples"] = {how: examples(t, how, rides) for how in ("queue", "flatter", "straight")}
    save(f"bends{VARIANT}", result, __file__, days, LEFT_OUT, cap=CAP, least_buses=LEAST, least_cells=CELLS, least_days=DAYS, least_spread=SPREAD, rise=RISE, ahead=AHEAD, least_same_hour=LEAST_SAME, least_shown=LEAST_SHOWN)


if __name__ == "__main__":
    sys.exit(main())

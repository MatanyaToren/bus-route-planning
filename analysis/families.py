"""Which family of distributions does the travel time of a bus on a section belong to, and what changes in it with congestion?

The passages of one section are split by how congested the road was at that moment, as the other buses of the same half hour show against
the stretch's free road (stretches.prepare, `state`; only buses in half hours of at least five buses are used), whatever the hour and the
day. The hour of the day would put clear and jammed days together (same_hour_or_level.py).
Each family is fitted by greatest likelihood on every other day, and judged on the days between: the average log score of a bus,
how far the share of buses under a time is from the real one, how many seconds its 1st, 5th, 50th, 95th and 99th percentiles are
from those of the judging days (TAILS), and how often buses exceed the family's own limits, early and late. As a yardstick for the
seconds: how far the learning days' own percentiles are from the judging days' ("raw_off"), which is what chance and the differences
between days allow; a family can't be shown to be better than that. Every family gets the same small background (0.3%, spread evenly in log time), so that
single wrong records do not decide. For reference: a smoothed histogram of the same passages, which has no family at all.

Done for single sections and for runs of three.

For a fair check of what splitting by the hour of the day would do instead, SPLIT=hour takes each hour by itself, labelled by its typical
congestion, and SAME=n takes n random buses for learning and n for judging in every cell, so that both ways have as many buses. These are
saved as families_<split>_<n>, on single sections only.

uv run python analysis/families.py
"""

import os
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import numpy as np
import polars as pl
import stretches
from departures import CAP, LEFT_OUT, ordinary_days
from provenance import save
from scipy import optimize, special
from stretches import LEAST_IN, STATE_NAMES, STATES

LEAST, MOST_STRETCHES, BACKGROUND = 250, 700, 0.003
LIMITS = (0.5, 0.8, 0.9, 0.95, 0.99, 0.05, 0.01)  # the last two for buses that are early: what is not over them is under
LENGTHS = [300, 500, 800]
SPLIT, SAME = os.environ.get("SPLIT", "state"), int(os.environ.get("SAME", 0))
TAILS = (0.01, 0.05, 0.5, 0.95, 0.99)  # where each family's times are compared with the judging days, in seconds
CLEARLY = 0.05  # gain per bus from which two groups of buses are plain to see in a histogram

# Every density takes times in units of the cell's middle time, and free parameters in (-inf, inf).
E = np.exp
_norm = lambda z: E(-z * z / 2) / np.sqrt(2 * np.pi)
_lognormal = lambda t, m, s: _norm((np.log(t) - m) / s) / (s * t)


def _shifted(t, p):
    left = special.expit(p[2])  # of the least time seen
    over = t - left * _shifted.least
    return np.where(over > 0, _lognormal(np.maximum(over, 1e-9), p[0], E(p[1])), 0)


def _burr(t, p):
    c, k, size = E(p[0]), E(p[1]), E(p[2])
    u = c * np.log(t / size)
    return E(np.log(c * k) - np.log(t) + u - (k + 1) * np.logaddexp(0, u))


def _student(t, p):
    s, v = E(p[1]), 1 + E(min(p[2], 5))  # over 150 it is a lognormal, and beyond millions the gamma functions lose their precision
    z = (np.log(t) - p[0]) / s
    return E(special.gammaln((v + 1) / 2) - special.gammaln(v / 2) - np.log(np.pi * v) / 2 - (v + 1) / 2 * np.log1p(z * z / v)) / (s * t)


def _two(t, p):
    # Neither part may be narrower than 5%: a few equal times would otherwise make a needle.
    return special.expit(p[4]) * _lognormal(t, p[0], 0.05 + E(p[1])) + special.expit(-p[4]) * _lognormal(t, p[0] + E(p[2]), 0.05 + E(p[3]))


def _skew(t, p):
    s = E(p[1])
    z = (np.log(t) - p[0]) / s
    return 2 * _norm(z) * special.ndtr(p[2] * z) / (s * t)


FAMILIES = {  # density, starting points, names of the parameters and how to read them
    "normal": (lambda t, p: _norm((t - p[0]) / E(p[1])) / E(p[1]), [[1, -1.2]], {"middle": lambda p: p[0], "spread": lambda p: E(p[1])}),
    "Weibull": (lambda t, p: E(p[0] - np.log(t) + E(p[0]) * (np.log(t) - p[1]) - E(np.minimum(E(p[0]) * (np.log(t) - p[1]), 700))), [[1.2, 0.1]], {"shape": lambda p: E(p[0]), "scale": lambda p: E(p[1])}),
    "gamma": (lambda t, p: E(E(p[0]) * (np.log(t) + p[1]) - np.log(t) - t * E(p[1]) - special.gammaln(E(p[0]))), [[2.3, 2.3]], {"shape": lambda p: E(p[0]), "rate": lambda p: E(p[1])}),
    "inverse Gaussian": (lambda t, p: np.sqrt(E(p[1]) / (2 * np.pi * t**3)) * E(-E(p[1]) * (t - E(p[0])) ** 2 / (2 * E(2 * p[0]) * t)), [[0.05, 2.3]], {"mean": lambda p: E(p[0]), "shape": lambda p: E(p[1])}),
    "lognormal": (lambda t, p: _lognormal(t, p[0], E(p[1])), [[0, -1.2]], {"middle": lambda p: E(p[0]), "spread of the log": lambda p: E(p[1])}),
    "log-logistic": (lambda t, p: E(p[1] - np.log(t) - E(p[1]) * (np.log(t) - p[0]) - 2 * np.logaddexp(0, -E(p[1]) * (np.log(t) - p[0]))), [[0, 1.8]], {"middle": lambda p: E(p[0]), "shape": lambda p: E(p[1])}),
    "Burr": (_burr, [[1.8, 0, 0], [2.2, -0.7, -0.1]], {"lower shape": lambda p: E(p[0]), "upper shape": lambda p: E(p[1]), "scale": lambda p: E(p[2])}),
    "lognormal from a least time": (_shifted, [[0, -1.2, -3], [-0.7, -0.7, 0.5]], {"middle of the excess": lambda p: E(p[0]), "spread of the log": lambda p: E(p[1]), "least time": lambda p: float(special.expit(p[2]))}),
    "skewed lognormal": (_skew, [[0, -1.2, 0], [-0.2, -1, 1.5]], {"place": lambda p: E(p[0]), "spread": lambda p: E(p[1]), "skew": lambda p: p[2]}),
    "log Student": (_student, [[0, -1.4, 1.5]], {"middle": lambda p: E(p[0]), "spread of the log": lambda p: E(p[1]), "tail": lambda p: 1 + E(min(p[2], 5))}),
    "two lognormals": (
        _two,
        [[-0.1, -1.6, -0.9, -1, 1], [0, -1.6, -3, -0.5, 1.5], [-0.18, -1.5, -1.4, -2.3, 0], [-0.05, -1.5, -2.2, -2.3, 0.4]],  # several, since some fits stay at a poor one
        {"first middle": lambda p: E(p[0]), "first spread": lambda p: 0.05 + E(p[1]), "second over first": lambda p: E(E(p[2])), "second spread": lambda p: 0.05 + E(p[3]), "share of the first": lambda p: float(special.expit(p[4]))},
    ),
}  # fmt: skip
SMOOTH = "no family (smoothed)"


def density_from(name, shown, t, least):
    """The density at t (in middle times) from the parameters as they are saved."""
    v = list(shown.values())
    if name == "two lognormals":
        return v[4] * _lognormal(t, np.log(v[0]), v[1]) + (1 - v[4]) * _lognormal(t, np.log(v[0] * v[2]), v[3])
    if name == "lognormal from a least time":
        over = t - v[2] * least
        return np.where(over > 0, _lognormal(np.maximum(over, 1e-9), np.log(v[0]), v[1]), 0)
    return {"lognormal": lambda: _lognormal(t, np.log(v[0]), v[1]), "normal": lambda: _norm((t - v[0]) / v[1]) / v[1]}[name]()


def judge(task):
    """One stretch in one state: every family, fitted on the one half of the days and scored on the other. Times in seconds."""
    train, test, info = task
    unit = float(np.median(train))
    train, test = (np.clip(v, unit / CAP, unit * CAP) / unit for v in (train, test))
    _shifted.least = float(np.quantile(train, 0.005))
    step = 1 / unit  # one second
    grid = np.arange(1 / CAP, CAP + step, step)
    back = 1 / (grid * 2 * np.log(CAP))
    place = lambda v: np.round((v - grid[0]) / step).astype(int).clip(0, len(grid) - 1)
    many = np.bincount(place(train), minlength=len(grid))
    seen = np.flatnonzero(many)
    tested = place(test)
    real = np.cumsum(np.bincount(tested, minlength=len(grid))) / len(tested)
    out, whole, each = {}, [], []

    def score(pdf):
        pdf = np.nan_to_num(pdf, nan=0, posinf=0)
        whole.append(pdf.sum() * step)
        pdf = (1 - BACKGROUND) * pdf / max(whole[-1], 1e-9) + BACKGROUND * back
        cdf = np.cumsum(pdf) * step
        cdf /= cdf[-1]
        middle = cdf - np.diff(cdf, prepend=0) / 2  # a whole second is half below
        each.append(np.log(np.maximum(pdf[tested], 1e-12)))
        # Against the buses themselves: the largest difference in the share of buses under a time, and how many seconds the early, middle and late times are off.
        off = float(np.abs(cdf - real).max())
        seconds = [float((grid[np.searchsorted(cdf, q)] - grid[np.searchsorted(real, q)]) * unit) for q in TAILS]
        return {"score": float(each[-1].mean()), "over": [float((middle[tested] > q).mean()) for q in LIMITS], "off": off, "seconds_off": seconds}

    with np.errstate(all="ignore"):
        for name, (density, starts, readable) in FAMILIES.items():
            loss = lambda p: -float(many[seen] @ np.log(np.maximum((1 - BACKGROUND) * np.nan_to_num(density(grid[seen], p)) + BACKGROUND * back[seen], 1e-300)))
            found = min((optimize.minimize(loss, s, method="Nelder-Mead", options={"maxiter": 250 * len(s), "xatol": 1e-3, "fatol": 1e-2}) for s in starts), key=lambda r: r.fun)
            out[name] = {**score(density(grid, found.x)), "parameters": {k: float(f(found.x)) for k, f in readable.items()}}
        x, width = np.log(grid), 1.06 * np.std(np.log(train)) * len(train) ** -0.2
        smooth = np.zeros(len(grid))
        for i in seen:
            smooth += many[i] * _norm((x - x[i]) / width)
        out[SMOOTH] = {**score(smooth / (width * len(train) * grid)), "parameters": {}}
    names = list(FAMILIES)
    gain = each[names.index("two lognormals")] - each[names.index("lognormal")]
    x = np.log(np.concatenate([train, test]))
    q05, q50, q95 = np.quantile(x, (0.05, 0.5, 0.95))
    core = x[np.abs(x - q50) < 1.5]
    z = (core - core.mean()) / core.std()
    raw = [float((np.quantile(train, q) - np.quantile(test, q)) * unit) for q in TAILS]  # the learning days' own times: what chance and the days allow
    return {**info, "seconds": unit, "train": len(train), "test": len(test), "families": out, "raw_off": raw, "log_spread": float(core.std()), "log_skew": float((z**3).mean()), "log_kurtosis": float((z**4).mean() - 3), "lean": float((q95 + q05 - 2 * q50) / (q95 - q05)), "area": [min(whole), max(whole)], "two_errors": float(gain.mean() / (gain.std() / np.sqrt(len(gain))))}


def tasks(k, days):
    """Stretches seen often enough at two levels of congestion (or hours of the day) or more, a random sample of them."""
    files = stretches.read(k, days, None, ["bin", "t", "metres", "minute"])
    often = files.group_by("key").agg(n=pl.len()).filter(pl.col("n") >= 8 * LEAST).collect().sort("key")
    taken = often.sample(min(len(often), 3 * MOST_STRETCHES), seed=1)["key"]
    r = stretches.prepare(files.filter(pl.col("key").is_in(taken.implode())), len(days)).filter(pl.col("now").is_not_null()).collect()
    r = r.with_columns(hour=pl.col("minute") // 60 if SPLIT == "hour" else pl.col("state"))
    good = r.group_by("key", "hour").agg(a=(pl.col("half") == 0).sum(), b=(pl.col("half") == 1).sum()).filter(pl.col("a") >= LEAST, pl.col("b") >= LEAST)
    good = good.filter(pl.len().over("key") >= 2)
    picked = good["key"].unique().sort()
    picked = picked.sample(min(len(picked), MOST_STRETCHES), seed=2)
    r = r.join(good.filter(pl.col("key").is_in(picked.implode())), on=["key", "hour"], how="semi").sort("key", "hour", "day", "minute", "t")
    for (key, hour), g in r.group_by("key", "hour", maintain_order=True):
        t, half, now = g["t"].to_numpy().astype(float), g["half"].to_numpy(), float(g["now"].median())
        a, b = t[half == 0], t[half == 1]
        if SAME:
            rng = np.random.default_rng(int(key % 2**32) + int(hour))
            a, b = rng.permutation(a)[:SAME], rng.permutation(b)[:SAME]
        yield a, b, {"stretch": int(key % 2**53), "hour": int(hour), "state": int(np.digitize(now, STATES)) if SPLIT == "hour" else int(hour), "metres": float(g["metres"].median()), "now": now}


def summary(cells, which=lambda c: True):
    """Per state: the gain of each family over the lognormal per bus, how often it is the best, and how often its limits are exceeded."""
    out = {}
    names = [*FAMILIES, SMOOTH]
    for s, state in enumerate(STATE_NAMES):
        here = [c for c in cells if c["state"] == s and which(c)]
        if len(here) < 25:
            continue
        w = np.array([c["test"] for c in here], float)
        scores = np.array([[c["families"][n]["score"] for n in names] for c in here])
        gain = scores - scores[:, [names.index("lognormal")]]
        best = scores[:, :-1].argmax(1)
        mean = (w @ gain) / w.sum()
        rng = np.random.default_rng(0)
        again = np.array([(w[i] @ gain[i]) / w[i].sum() for i in rng.integers(0, len(here), (200, len(here)))])
        two = names.index("two lognormals")
        out[state] = {"raw_off": np.quantile(np.abs([c["raw_off"] for c in here]), (0.25, 0.5, 0.75), axis=0), "cells": len(here), "two_groups": float((gain[:, two] > CLEARLY).mean()), "two_better": float(np.mean([c["two_errors"] > 2 for c in here])), "buses": int(w.sum()), **{k: np.quantile([c[k] for c in here], (0.25, 0.5, 0.75)) for k in ("log_spread", "log_skew", "log_kurtosis", "lean", "now")},
            "families": {n: {"gain": float(mean[i]), "gain_error": float(again[:, i].std()), "best": float((best == i).mean()) if n != SMOOTH else None, "over": w @ np.array([c["families"][n]["over"] for c in here]) / w.sum(), "off": np.quantile([c["families"][n]["off"] for c in here], (0.1, 0.25, 0.5, 0.75, 0.9)), "seconds_off": np.quantile(np.abs([c["families"][n]["seconds_off"] for c in here]), (0.25, 0.5, 0.75), axis=0), "over_by_cell": np.quantile([c["families"][n]["over"] for c in here], (0.1, 0.25, 0.5, 0.75, 0.9), axis=0),
                             "parameters": {p: np.quantile([c["families"][n]["parameters"][p] for c in here], (0.25, 0.5, 0.75)) for p in here[0]["families"][n]["parameters"]}} for i, n in enumerate(names)}}  # fmt: skip
    return out


def known():
    """Made-up times from four known families: does the comparison name the right one?"""
    rng, out = np.random.default_rng(0), {}
    made = {
        "lognormal": lambda n: rng.lognormal(4.5, 0.3, n), "gamma": lambda n: rng.gamma(9, 10, n), "lognormal from a least time": lambda n: 50 + rng.lognormal(3.4, 0.7, n),
        "two lognormals": lambda n: np.where(rng.random(n) < 0.7, rng.lognormal(4.3, 0.15, n), rng.lognormal(5, 0.3, n)),
    }  # fmt: skip
    for name, draw in made.items():
        f = judge((np.round(draw(1500)), np.round(draw(4000)), {}))["families"]
        order = sorted((n for n in f if n != SMOOTH), key=lambda n: -f[n]["score"])
        out[name] = {"best": order[0], "behind": f[order[0]]["score"] - f[name]["score"], "gain_over_lognormal": f[name]["score"] - f["lognormal"]["score"]}
        print(f"made-up {name}: best {order[0]}, the true family is {out[name]['behind']:.4f} behind")
    return out


def main():
    days = ordinary_days()
    saved_as = "families" if SPLIT == "state" and not SAME else f"families_{SPLIT}_{SAME}"
    stretches.ensure(days)
    result = {"known": known()}
    for k in (1, 3) if saved_as == "families" else (1,):
        work = list(tasks(k, days))
        with ProcessPoolExecutor(8, mp_context=get_context("spawn")) as pool:
            cells = list(pool.map(judge, work, chunksize=4))
        every = summary(cells)
        row = result[str(k)] = {"stretches": len({c["stretch"] for c in cells}), "cells": len(cells), "limits": LIMITS, "by_state": every, "by_length": {}}
        row["area"] = np.quantile([c["area"] for c in cells], (0, 0.01, 0.99, 1))  # every density must add up to 1
        print("areas", row["area"])
        print(f"\n{'one section' if k == 1 else 'three sections'}: {row['stretches']} stretches, {len(cells)} cells of stretch and state, {sum(c['test'] for c in cells):,} buses judged")
        for a, b in zip([0, *LENGTHS], [*LENGTHS, 1e9]):
            if k == 1:
                row["by_length"][f"{a}–{b:.0f} m" if b < 1e9 else f"over {a} m"] = summary(cells, lambda c: a <= c["metres"] < b)
        for state, r in every.items():
            print(f"\n  now {state}: {r['cells']} cells, {r['buses']:,} buses; spread of the log {r['log_spread'][1]:.2f}, skew {r['log_skew'][1]:+.2f}, lean {r['lean'][1]:+.2f}, kurtosis {r['log_kurtosis'][1]:+.1f}; two groups in {r['two_groups']:.0%}")
            for n, f in sorted(r["families"].items(), key=lambda v: -v[1]["gain"]):
                p = "  ".join(f"{a} {v[1]:.2f}" for a, v in f["parameters"].items())
                print(f"    {n:28s} {f['gain']:+.4f} ±{f['gain_error']:.4f}  best {f['best'] or 0:4.0%}  off {f['off'][2]:.1%}, seconds {np.round(f['seconds_off'][1], 1)}  over 95%: {f['over'][3]:.1%}, 99%: {f['over'][4]:.1%}, under 5%: {1 - f['over'][5]:.1%}, 1%: {1 - f['over'][6]:.1%}   {p}")
        # The same stretch, clear and jammed.
        by = {}
        for c in cells:
            by.setdefault(c["stretch"], {})[c["state"]] = c
        row["same_stretch"] = [[v[0][m], v[max(v)][m], v[max(v)]["state"]] for v in by.values() if 0 in v and max(v) >= 3 for m in ("log_spread",)]
        row["same_stretch_skew"] = [[v[0]["log_skew"], v[max(v)]["log_skew"], v[max(v)]["state"]] for v in by.values() if 0 in v and max(v) >= 3]
        print(f"\n  {len(row['same_stretch'])} stretches seen both under 1.1 and over 1.5: spread {np.median([v[0] for v in row['same_stretch']]):.2f} -> {np.median([v[1] for v in row['same_stretch']]):.2f}, skew {np.median([v[0] for v in row['same_stretch_skew']]):+.2f} -> {np.median([v[1] for v in row['same_stretch_skew']]):+.2f}")
        # For the picture, in every state they have: the most typical stretch by how much a lognormal leaves to gain, and the busiest.
        if k == 1:
            wide = [v for v in by.values() if len(v) >= 4]
            left = lambda v: np.mean([c["families"][SMOOTH]["score"] - c["families"]["lognormal"]["score"] for c in v.values()])
            middle = np.median([left(v) for v in by.values()])
            picks = {"typical": min(wide, key=lambda v: abs(left(v) - middle)), "busiest": max(wide, key=lambda v: sum(c["test"] for c in v.values()))}
            row["examples"] = {}
            for name, v in picks.items():
                chosen, found = next(iter(v.values()))["stretch"], []
                for (train, test, info), c in zip(work, cells):
                    if info["stretch"] == chosen and c["state"] not in {f["level"] for f in found}:  # with SPLIT=hour, one hour for each level of congestion
                        t = np.concatenate([train, test])
                        least = float(np.quantile(np.clip(train / c["seconds"], 1 / CAP, CAP), 0.005))
                        found.append({"stretch": chosen, "level": c["state"], "state": STATE_NAMES[c["state"]], "hour": c["hour"], "metres": c["metres"], "seconds": c["seconds"], "least": least, "n": len(t), "times": np.bincount(t.astype(int).clip(max=900), minlength=901), "parameters": {n: c["families"][n]["parameters"] for n in FAMILIES}})
                row["examples"][name] = sorted(found, key=lambda f: f["level"])
    save(saved_as, result, __file__, days, LEFT_OUT, split=SPLIT, same_size=SAME, cap=CAP, least_others=LEAST_IN - 1, least_buses_per_half=LEAST, most_stretches=MOST_STRETCHES, background=BACKGROUND, two_groups_from=CLEARLY)


if __name__ == "__main__":
    main()

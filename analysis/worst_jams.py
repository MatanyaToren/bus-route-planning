"""The worst sections in the worst jams: are the predicted distributions right there, or too optimistic?

Ordinary traffic and ordinary sections are left out: there the time of day is about the best that can be done. The buses are those for which the last 30 minutes, as known SEEN_AT minutes before
they started, took at least 5 times the free road, split into 5 to 7 times and over 7 (CLASSES). Each section by itself, with at least E.LEAST_JUDGED such buses on at least T.LEAST_DAYS days.
The buses are the same at every lead. They are picked by what was known before every prediction, so no way gains by always saying "slow".
`worst` are the WORST part of the sections of the class "over 5" with the most seconds lost there: the mean time of these buses less the free road. The sections are chosen by what the jams cost, on
all days, so there the actual times may be a little high by chance.

Ways, all learnt on the other half of the section's days:
  clock          the time of day only
  formula        the last half hour, the usual then and the usual now, with the 200 nearest past buses (jam_ahead "seen, nearest")
  jam formula    the same line and whether it is growing, learnt only from past buses after a jam of over N.JAM (jam_neighbours "growing"); the formula where the jam had gone by then, or
                 where there are fewer than N.LEAST_LEARN such buses
  levels         the congestion levels (road_levels.py, borders up to 7, any step down)
Measures, for each section and way:
  beyond   the share of the buses slower than the predicted slowest 5% and 1% (and quicker than the fastest)
  shift    by how many seconds these limits would have to move to be right for these buses: later is positive, and means that the prediction was too optimistic
  whole, range (whole.py), and the quantile loss at each limit
  within   every predicted distribution is cut into 20 parts of 5% each, from its fastest to its slowest: the share of the buses that fell in each. 5% in each is right
`examples`: the EXAMPLES worst sections: the travel times of the buses and, at the ends of BARS equal bars up to the slowest 0.5%, the share of the buses predicted to be quicker: the mean over the
buses of what was predicted for each. A distribution is known from its 1% to its 99%; what is beyond is put at these limits.

LIMIT=20G bash analysis/run.sh worst_jams
"""

from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import extreme_jams as E
import jam_ahead as J
import jam_neighbours as N
import numpy as np
import polars as pl
import stretches
import tails_ahead as T
import whole as W
from departures import LEFT_OUT, ordinary_days
from provenance import save

SEEN_AT, LEADS = 30, (0, 10, 30)
E.LEADS = LEADS  # of_formula and of_chains go over these
E.CHAINS = {"levels": E.CHAINS["levels to 7, any"]}
CLASSES = {"over 5": (5.0, np.inf), "5–7": (5.0, 7.0), "over 7": (7.0, np.inf)}
WAYS = ["clock", "formula", "jam formula", "levels"]
WORST, EXAMPLES, BARS = 0.25, 6, 40
Q, WORKERS = (0.1, 0.25, 0.5, 0.75, 0.9), 4
SORTED, PARTS = np.argsort(T.P), np.arange(1, 20) / 20
BETWEEN = np.array([np.interp(PARTS, T.P[SORTED], row) for row in np.eye(len(T.P))]).T  # turns the sorted percentiles into the ends of the 20 parts


def within(x, q):
    """The share of the buses x in each 5% of their predicted distributions q (buses, percentiles)."""
    return np.bincount((x[:, None] > q[:, SORTED] @ BETWEEN.T).sum(1), minlength=len(PARTS) + 1) / len(x)


def predicted_under(q, grid):
    """The share of the buses predicted to be quicker than each of `grid`."""
    return np.mean([np.interp(grid, row, T.P[SORTED], left=0, right=1) for row in q[:, SORTED]], 0)


def of_jams(g, free, formula):
    """The jam formula, (leads, buses, percentiles), and how many buses it could be used for at each lead; elsewhere it is `formula`."""
    q, used, usual = formula.copy(), np.zeros((len(LEADS), len(g["x"])), bool), J.usual_of(g)
    for i, m in enumerate(LEADS):
        jam = (g[f"m{m}"] >= T.LEAST_BEFORE) & (np.exp(g[f"a{m}"]) / free >= N.JAM)
        for h in (0, 1):
            learn, judge = jam & (g["half"] != h), jam & (g["half"] == h)
            if learn.sum() < N.LEAST_LEARN or not judge.any():
                continue
            c = J.known(g, m, usual[h])
            z = np.column_stack([c["seen"], c["then"], c["usual"], g[f"trend{m}"]])
            q[i, judge], used[i, judge] = J.line(z[learn], g["lx"][learn], z[judge]), True
    return q, used


def piece(args):
    pl.Config.set_engine_affinity("in-memory")
    r = J.buses(*args, LEADS)
    known = pl.all_horizontal(pl.col(f"m{m}") >= T.LEAST_BEFORE for m in LEADS)
    r = r.with_columns(jam=pl.when(known).then((pl.col(f"a{SEEN_AT}") - pl.col("free")).exp()).otherwise(0.0).fill_nan(0.0).fill_null(0.0))
    heavy = pl.col("jam") >= CLASSES["over 5"][0]
    r = r.filter(heavy.sum().over("key") >= E.LEAST_JUDGED, pl.col("day").filter(heavy).n_unique().over("key") >= T.LEAST_DAYS)
    if not len(r):
        return []
    keys, key_of = np.unique(r["key"].to_numpy(), return_inverse=True)
    free_of = np.exp(r.group_by("key").agg(pl.col("free").first()).sort("key")["free"].to_numpy())
    cq, _, _ = E.of_chains(r, key_of, len(keys), free_of, np.repeat((r["jam"].to_numpy() >= CLASSES["over 5"][0])[None], len(LEADS), 0))
    out = []
    for w, key in enumerate(keys):
        rows = np.flatnonzero(key_of == w)
        t = r[rows]
        g = {c: t[c].to_numpy() for c in ("x", "lx", "half", "bin", "day", "jam", "start_s", *(f"{c}{m}" for c in ("a", "m", "trend") for m in LEADS))}
        two = E.of_formula(g, free_of[w])[0][:2]
        jams, used = of_jams(g, free_of[w], two[1])
        q = np.concatenate([two, jams[None], cq[:, :, rows]])
        for name, (low, high) in CLASSES.items():
            s = (g["jam"] >= low) & (g["jam"] < high)
            if s.sum() < E.LEAST_JUDGED or len(np.unique(g["day"][s])) < T.LEAST_DAYS:
                continue
            x = g["x"][s]
            j = [W.judged(x, q[:, i, s]) for i in range(len(LEADS))]
            one = {"key": int(key), "class": name, "buses": len(x), "days": len(np.unique(g["day"][s])), "free": free_of[w], "lost": x.mean() - free_of[w], "took": np.quantile(x, W.ENDS), "used": used[:, s].mean(1),
                   **{k: np.array([v[k] for v in j]) for k in ("beyond", "shift", "loss", "whole", "range")}, "within": np.array([[within(x, q[k, i, s]) for k in range(len(WAYS))] for i in range(len(LEADS))])}  # fmt: skip
            if name == "over 5":
                grid = np.linspace(0, np.quantile(x, 0.995), BARS + 1)
                one["example"] = {"seconds": np.sort(x), "grid": grid, "under": np.array([[predicted_under(q[k, i, s], grid) for k in range(len(WAYS))] for i in range(len(LEADS))])}
            out.append(one)
    return out


def summary(rows):
    over = lambda v: np.moveaxis(np.quantile(v, Q, axis=0), 0, -1)
    a = {k: np.array([r[k] for r in rows]) for k in ("beyond", "shift", "loss", "whole", "range", "within", "used")}  # sections, leads, ways, ...
    out = {"sections": len(rows), "buses": sum(r["buses"] for r in rows), "days": over([r["days"] for r in rows]), "lost": over([r["lost"] for r in rows]), "free": over([r["free"] for r in rows]), "took": over([r["took"] for r in rows]), "leads": {}}
    for i, m in enumerate(LEADS):
        out["leads"][str(m)] = {"jam_formula_used": over(a["used"][:, i])}
        for k, w in enumerate(WAYS):
            out["leads"][str(m)][w] = {**{c: over(a[c][:, i, k]) for c in ("beyond", "shift", "whole", "range", "within")}, "optimistic": (a["beyond"][:, i, k, 3] > 0.05).mean(), "optimistic_1": (a["beyond"][:, i, k, 4] > 0.01).mean(),
                                       "whole_gain": over(1 - a["whole"][:, i, k] / a["whole"][:, i, 0]), "slow_gain": over(1 - a["loss"][:, i, k] / a["loss"][:, i, 0]),
                                       "beats": {o: (a["whole"][:, i, k] < a["whole"][:, i, n]).mean() for n, o in enumerate(WAYS)}, "slow_beats": {o: (a["loss"][:, i, k, 3] < a["loss"][:, i, n, 3]).mean() for n, o in enumerate(WAYS)}}  # fmt: skip
    return out


def main():
    days = ordinary_days()
    stretches.ensure(days)
    with ProcessPoolExecutor(WORKERS, mp_context=get_context("spawn")) as pool:
        rows = [r for part in pool.map(piece, [(days, b) for b in stretches.pieces(16)], chunksize=1) for r in part]
    every = sorted((r for r in rows if r["class"] == "over 5"), key=lambda r: -r["lost"])
    worst = {r["key"] for r in every[: round(WORST * len(every))]}
    groups = {**{f"all, {c}": [r for r in rows if r["class"] == c] for c in CLASSES}, **{f"worst, {c}": [r for r in rows if r["class"] == c and r["key"] in worst] for c in CLASSES}}
    out = {"leads": LEADS, "ways": WAYS, "percentiles": W.ENDS, "groups": {n: summary(v) for n, v in groups.items() if len(v) >= 10}}
    for n, v in out["groups"].items():
        print(f"\n{n}: {v['sections']} sections, {v['buses']:,} buses on {v['days'][2]:.0f} days, free {v['free'][2]:.0f} s, lost {v['lost'][2]:.0f} s, took at 5, 50, 95, 99% {np.round(v['took'][1:, 2])}")
        for m, s in v["leads"].items():
            print(f"  {m} min before (jam formula used for {s['jam_formula_used'][2]:.0%})")
            for w in WAYS:
                o = s[w]
                print(f"    {w:12s} over the 95% {100 * o['beyond'][3, 2]:4.1f}% (middle half {100 * o['beyond'][3, 1]:.1f} to {100 * o['beyond'][3, 3]:.1f}; over 5% on {o['optimistic']:.0%}), over the 99% {100 * o['beyond'][4, 2]:.1f}%, under the 5% {100 * o['beyond'][1, 2]:.1f}%; 95% must move {o['shift'][3, 2]:+.0f} s, 99% {o['shift'][4, 2]:+.0f} s; "
                      f"range {o['range'][2]:.0f}; whole {o['whole'][2]:.0f} s, less than clock {100 * o['whole_gain'][2]:.0f}%; slow 5% less {100 * o['slow_gain'][3, 2]:.0f}%, 1% {100 * o['slow_gain'][4, 2]:.0f}%; beats at 95% {({k: round(100 * b) for k, b in o['slow_beats'].items()})}")
    shown = every[:EXAMPLES]
    names = stretches.stretch_names(1, [r["key"] for r in shown])
    out["examples"] = [{"key": r["key"], "stops": list(names[r["key"]]), "free": r["free"], "days": r["days"], "seconds": np.round(r["example"]["seconds"], 1), "grid": np.round(r["example"]["grid"], 1), "under": np.round(r["example"]["under"], 4), "beyond": r["beyond"], "shift": r["shift"]} for r in shown]
    for e in out["examples"]:
        print(e["key"], e["stops"], f"free {e['free']:.0f} s, {len(e['seconds'])} buses on {e['days']} days; over the 95%, by lead and way:\n", np.round(100 * e["beyond"][:, :, 3], 1), "\n 95% must move (s)\n", np.round(e["shift"][:, :, 3]))
    save("worst_jams", out, __file__, days, LEFT_OUT, seen_at=SEEN_AT, worst=WORST, jam=N.JAM, least_judged=E.LEAST_JUDGED, least_learn=N.LEAST_LEARN, least_days=T.LEAST_DAYS, k=T.K, levels=E.MORE)


if __name__ == "__main__":
    main()

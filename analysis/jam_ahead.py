"""Can we tell better how congested a section will be when the bus gets there, from fresher news: the buses still on it, and whether it is getting slower or quicker?

As in lead_time.py: a bus starts the section now, and we say its time as we would have `lead` minutes before. Then we knew what the buses had shown that came to the end of
the section in the 30 minutes before that moment (seen), what is usual at that earlier time, and what is usual when the bus itself comes. Added to it, one at a time:
  trend     the mean log time of the buses of the last 15 minutes less that of the 15 before (0 where one of them has no bus)
  waiting   the buses that had entered the section and not come out. The one that had been on it longest had already taken e seconds, so in the end it takes longer than e: by how much
            the mean log time of the section's past buses that took longer than e is above that of all of them (0 if no bus is on it). No number has to be chosen for it
Two ways to turn what is known into a distribution, both learnt on the other half of the section's days:
  nearest   as in lead_time.py: one line in what is known, fitted on all buses, and the K past buses with the nearest value
  own line  the line fitted only on past buses of the same group (after a jam: only on buses after a jam), and the spread of those buses around it
`clock` knows only the usual time, `known` also the congestion of the bus's own half hour, which nobody can know before. The groups are those of lead_time.py, by what was seen then.

LIMIT=16G bash analysis/run.sh jam_ahead
"""

import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import numpy as np
import polars as pl
import stretches
import tails_ahead as T
from departures import LEFT_OUT, ordinary_days
from provenance import save

LEADS, WINDOW, BACK = (0, 10, 20, 30, 60), 30, 12
GROUPS = {"all": ("seen", 0, np.inf), "jam": ("seen", 2.5, np.inf), "slow": ("seen", 1.8, 2.5), "unusual": ("unusual", 1.6, np.inf)}
ADDED = {"seen": [], "trend": ["trend"], "waiting": ["waiting"], "both": ["trend", "waiting"]}
WAYS = ["clock", "known", "seen, nearest", "both, nearest", *(f"{k}, own line" for k in ADDED), "known, own line"]
AGAINST = [("both, nearest", "seen, nearest"), ("seen, own line", "seen, nearest"), *((f"{k}, own line", "seen, own line") for k in ("trend", "waiting", "both"))]
Q, WORKERS = (0.1, 0.25, 0.5, 0.75, 0.9), 6


def longest(group, start, end, now):
    """For every bus, the seconds that the bus longest on the section had been there at `now`, of the last BACK that had entered (0 if none is on it). Sorted by group and start."""
    entered = group * 1e6 + start
    last = np.searchsorted(entered, group * 1e6 + now, "right")
    out = np.zeros(len(now))
    for j in range(1, BACK + 1):
        i = np.maximum(last - j, 0)
        there = (last - j >= 0) & (group[i] == group) & (end[i] > now)
        out = np.where(there, np.maximum(out, now - start[i]), out)
    return out


def buses(days, b, leads=LEADS):
    r = stretches.prepare(stretches.read(1, days, b, ["ride", "bin", "start_s", "t"]), len(days)).select("key", "day", "half", "bin", "ride", "start_s", "t", "x", "lx", "free", "others", "now", "level").collect()
    r = T.before(r, days, None, leads)
    start, end = T.moments(r)
    group = r.select(pl.struct("key", "day").rle_id()).to_series().to_numpy().astype(float)
    own, out = (group, end, r["lx"].to_numpy()), {}
    for m in leads:
        then = start - 60 * m
        new, n = T.seen_before(own, group, then, 15)
        old, o = T.seen_before(own, group, then - 900, 15)
        out[f"trend{m}"] = np.where((n > 0) & (o > 0), new - old, 0.0)
        out[f"on{m}"] = longest(group, start, end, then)
    r = r.with_columns(**{k: pl.Series(v) for k, v in out.items()}).filter(pl.col("n30") >= T.LEAST_BEFORE, pl.col("n15") >= 1, pl.col("now").is_not_null())
    return r.filter(pl.len().over("key", "half").min().over("key") >= T.LEAST // 2, pl.col("half").n_unique().over("key") == 2).sort("key", "day", "start_s", "ride")


def still_on(e, lx):
    """By how much the mean log time of the past buses that took longer than e is above that of all past buses."""
    s = np.sort(lx)
    above = np.cumsum(s[::-1])[::-1] / np.arange(len(s), 0, -1)
    i = np.minimum(np.searchsorted(s, np.log(np.maximum(e, 1e-9)), "right"), len(s) - 1)
    return np.where(e > 0, above[i] - s.mean(), 0.0)


def line(z, y, at):
    """The percentiles T.P at `at` from a straight line in z and the misses of the learning buses around it."""
    a = np.column_stack([np.ones(len(z)), z])
    m = np.linalg.lstsq(a, y, rcond=None)[0]
    return np.exp((np.column_stack([np.ones(len(at)), at]) @ m)[:, None] + np.quantile(y - a @ m, T.P, method="weibull"))


def usual_of(g):
    """For each half h (0, 1), the usual log time of each half hour of the day, learnt on the days of the other half (the mean of all of them where a half hour has none)."""
    lx, half, clock, usual = g["lx"], g["half"], g["bin"].astype(int), {}
    for h in (0, 1):
        learn = half != h
        n = np.bincount(clock[learn], minlength=clock.max() + 1)
        usual[h] = np.where(n > 0, np.bincount(clock[learn], lx[learn], minlength=clock.max() + 1) / np.maximum(n, 1), lx[learn].mean())
    return usual


def known(g, m, usual):
    """What is known m minutes before each bus, with `usual` from usual_of: the mean log time of the last WINDOW minutes (seen; the usual then if no bus), the usual
    of the half hour in the middle of that window (then), and the usual of the bus's own half hour (usual)."""
    clock = g["bin"].astype(int)
    then = np.clip(clock + np.floor((g["start_s"] % 1800 - 60 * (m + WINDOW / 2)) / 1800).astype(int), 0, None)
    return {"seen": np.where(np.isnan(g[f"a{m}"]), usual[then], g[f"a{m}"]), "then": usual[then], "usual": usual[clock]}


def fit(columns, lx, learn):
    """The straight line a + columns @ w fitted to lx by least squares on the buses `learn`: its value for every bus, and (a, *w)."""
    a = np.column_stack([np.ones(len(lx)), columns])
    weights = np.linalg.lstsq(a[learn], lx[learn], rcond=None)[0]
    return a @ weights, weights


def section(g, free, leads=LEADS):
    """Per lead and group with enough buses: the measures of tails_ahead.judged for every way."""
    x, lx, half, clock, out = g["x"], g["lx"], g["half"], g["bin"].astype(int), {}
    usual = usual_of(g)
    fixed = np.empty((2, len(x), len(T.P)))
    for h in (0, 1):
        learn, judge = half != h, half == h
        fixed[0, judge] = T.estimates(usual[h][clock[learn]], x[learn], usual[h][clock[judge]], T.K)
        fixed[1, judge] = T.estimates(g["others"][learn], x[learn], g["others"][judge], T.K)
    for m in leads:
        near, unusual, knows = np.empty((2, len(x), len(T.P))), np.empty(len(x)), {}
        for h in (0, 1):
            learn, judge = half != h, half == h
            c = known(g, m, usual[h]) | {"trend": g[f"trend{m}"], "waiting": still_on(g[f"on{m}"], lx[learn])}
            unusual[judge] = np.exp(c["seen"] - c["then"])[judge]
            knows[h] = {k: np.column_stack([c["seen"], c["then"], c["usual"], *(c[a] for a in more)]) for k, more in ADDED.items()} | {"known": np.column_stack([c["seen"], c["then"], c["usual"], g["others"]])}
            for i, k in enumerate(("seen", "both")):
                index, _ = fit(knows[h][k], lx, learn)
                near[i, judge] = T.estimates(index[learn], x[learn], index[judge], T.K)
        level = np.exp(g[f"a{m}"]) / free
        for name, (by, low, high) in GROUPS.items():
            v = level if by == "seen" else unusual
            some = (g[f"m{m}"] >= T.LEAST_BEFORE) & (v >= low) & (v < high)
            if some.sum() < T.LEAST_CLASS or min((some & (half == h)).sum() for h in (0, 1)) < T.LEAST_CLASS // 3 or len(np.unique(g["day"][some])) < T.LEAST_DAYS:
                continue
            q = np.empty((len(WAYS), len(x), len(T.P)))
            q[:2], q[2:4] = fixed, near
            for h in (0, 1):
                learn, judge = some & (half != h), some & (half == h)
                for i, k in enumerate((*ADDED, "known")):
                    q[4 + i, judge] = line(knows[h][k][learn], lx[learn], knows[h][k][judge])
            j = T.judged(x[some], q[:, some])
            out[m, name] = {"buses": some.sum(), "loss": j["loss"], "beyond": j["beyond"], "on": (g[f"on{m}"][some] > 0).mean()}
    return out


def piece(args):
    pl.Config.set_engine_affinity("in-memory")
    r, out = buses(*args), []
    for (key,), t in r.group_by("key", maintain_order=True):
        g = {c: t[c].to_numpy() for c in ("x", "lx", "half", "bin", "others", "day", "start_s", *(f"{c}{m}" for c in ("a", "m", "trend", "on") for m in LEADS))}
        found = section(g, float(np.exp(t["free"][0])))
        out += [(name, key, [found[m, name] for m in LEADS]) for name in GROUPS if all((m, name) in found for m in LEADS)]
    return out


def summary(rows):
    over = lambda v: np.moveaxis(np.quantile(v, Q, axis=0), 0, -1)
    loss = np.array([[v["loss"] for v in r] for r in rows])  # sections, leads, ways, percentiles
    beyond = np.array([[v["beyond"] for v in r] for r in rows])
    out = {"sections": len(rows), "buses": np.array([[v["buses"] for v in r] for r in rows]).sum(0), "on": np.median([[v["on"] for v in r] for r in rows], 0), "ways": {}, "against": {}}
    for i, way in enumerate(WAYS):
        out["ways"][way] = {"loss_of_clock": over(loss[:, :, i] / loss[:, :, 0]), "beyond": over(beyond[:, :, i])}
    for a, b in AGAINST:
        change = loss[:, :, WAYS.index(a)] / loss[:, :, WAYS.index(b)] - 1
        out["against"][f"{a} / {b}"] = {"better": (change < 0).mean(0), "change": over(change)}
    return out


def main(parts=16):
    days = ordinary_days()
    stretches.ensure(days)
    with ProcessPoolExecutor(WORKERS, mp_context=get_context("spawn")) as pool:
        found = [r for part in pool.map(piece, [(days, b) for b in stretches.pieces(16)[:parts]]) for r in part]
    out = {"leads": LEADS, "percentiles": T.P, "groups": {}}
    for name in GROUPS:
        rows = [r[2] for r in found if r[0] == name]
        if len(rows) < 10:
            continue
        s = out["groups"][name] = summary(rows)
        print(f"\n{name}: {s['sections']:,} sections, buses {s['buses']}, a bus on the section before {np.round(100 * s['on'])}% of them. Gain on the clock in % at 5, 50, 95, 99%, per lead {LEADS}; later than the 5% limit")
        for way, v in s["ways"].items():
            print(f"  {way:18s}", "  ".join(str(np.round(100 * (1 - v["loss_of_clock"][i][[1, 2, 3, 4], 2]), 1)) for i in range(len(LEADS))), np.round(100 * v["beyond"][:, 3, 2], 1))
        for way, v in s["against"].items():
            print(f"    {way}: better at 95% on {np.round(100 * v['better'][:, 3])}% of the sections, change at 50% {np.round(100 * v['change'][:, 2, 2], 1)} at 95% {np.round(100 * v['change'][:, 3, 2], 1)}")
    if parts == 16:
        save("jam_ahead", out, __file__, days, LEFT_OUT, window=WINDOW, least_before=T.LEAST_BEFORE, back=BACK, k=T.K, least_class=T.LEAST_CLASS, least_days=T.LEAST_DAYS, groups={k: v[0] for k, v in GROUPS.items()})


if __name__ == "__main__":
    main(*(int(a) for a in sys.argv[1:]))

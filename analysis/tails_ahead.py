"""How well can we give the whole distribution of a bus's travel time, and above all its two ends, from how congested the section was just before it?

Each section by itself, in seconds. For a bus that starts the section now, the congestion is that of the buses that came to the end of the
section within the last WINDOWS minutes (their mean log time, over the free road): only what is really known at that moment. A bus still
under way is not counted, and the bus itself never is.

Every estimate is learnt on the section's own buses on the other half of the days and has two parts.
What it knows, as one number per bus (`index`):
  clock          the usual time of the section at that half hour of the day
  last 15, 30, 60, 120   the congestion shown by the buses of the last so many minutes
  both           a straight line in the last 30 minutes, the last 120 and the clock, fitted on the learning days
  +neighbours    the same line with the last 30 minutes of the section before and of the section after on the line (next_section.pairs_of; the learning
                 days' mean where no bus finished there); `30+neighbours` without the clock and the 120 minutes
  known          the congestion of the bus's own half hour, from the other buses in it (known only afterwards: the best a congestion could do)
How it turns that into a distribution:
  nearest        the K learning buses with the nearest index, as they are: no shape is assumed. The same K for all, so none has more to learn from
  lognormal      one lognormal whose middle is a straight line in the index and whose spread is another (4 numbers a section)
  own shape      the same two lines, but with the section's own shape around them, the same at every congestion
  two lognormals a quick and a slow group, each with a straight line for its middle and one spread, and the share of the slow group growing or shrinking
                 with the index (8 numbers a section)
`nothing` knows nothing: all buses of the section. All are judged on the same buses: those with LEAST_BEFORE buses in the last 30 minutes and
one in the last 15. The two halves are learnt and judged in turn.

Per section, and per section and class of the congestion of the last 30 minutes (known before the bus, so a fair way to split them):
The buses are also split by the last 30 minutes against what is usual at that half hour of the day (`by_usual`), for roads clearer or slower than usual, and
two quiet times of the day are taken by themselves (`by_hour`).
  beyond     the share of the buses beyond each percentile (1, 5, 50, 5 and 1% if it is right)
  shift      by how many seconds the percentile would have to move to be right for these buses (later is positive)
  away       how far the percentile is from the estimated median
  loss       the quantile loss, in seconds: the score that is lowest for the true percentile, so it rewards estimates that are narrow and right
`chance`: the last 30 minutes and the nearest buses again, with the buses and not the days split at random: what is left when the days are alike.
SIZES gives the same for other K, with the last 30 minutes.

uv run python analysis/tails_ahead.py        (reads the stretches of stretches.py)
"""

from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import numpy as np
import polars as pl
import stretches
from departures import CAP, LEFT_OUT, ordinary_days
from next_section import pairs_of
from provenance import save
from scipy import special

WINDOWS, LEAST_BEFORE = (15, 30, 60, 120), 3
K, SIZES, GRID = 200, (100, 400), 80
LEAST, LEAST_CLASS, LEAST_DAYS = 1000, 300, 10  # buses of a section, and of a section in one class, over both halves
P = np.array([0.01, 0.05, 0.5, 0.95, 0.99])
CLASSES, NAMES = [1.0, 1.25, 1.8, 2.5], ["under 1", "1–1.25", "1.25–1.8", "1.8–2.5", "over 2.5"]
USUAL_CLASSES, USUAL_NAMES = [0.8, 1.0, 1.25, 1.6], ["under 0.8", "0.8–1", "1–1.25", "1.25–1.6", "over 1.6"]
WAYS = [("nothing", "nearest"), ("clock", "nearest"), *((f"last {w}", "nearest") for w in WINDOWS), ("both", "nearest"), ("30+neighbours", "nearest"), ("both+neighbours", "nearest"), ("known", "nearest"),
        ("chance", "nearest"), *(("last 30", f"nearest {n}") for n in SIZES), *((x, how) for x in ("last 30", "both", "known") for how in ("lognormal", "own shape", "two lognormals")),
        ("clock", "lognormal"), ("both+neighbours", "lognormal"), ("both+neighbours", "two lognormals")]  # fmt: skip
N = "nearest"
AGAINST = [(("30+neighbours", N), ("last 30", N)), (("both+neighbours", N), ("both", N)), (("both", N), ("last 30", N)), *((("both", how), ("both", N)) for how in ("lognormal", "own shape", "two lognormals")),
           (("both", "two lognormals"), ("both", "lognormal")), (("both+neighbours", "lognormal"), ("both", "lognormal"))]  # fmt: skip
LINES = {"both": ["b30", "b120", "usual"], "30+neighbours": ["b30", "up", "down"], "both+neighbours": ["b30", "b120", "usual", "up", "down"]}
HOURS = {"6:00–7:00": (0, 2), "21:00–23:00": (30, 34)}  # half hours of the day, for the emptiest roads of the day
Q = (0.1, 0.25, 0.5, 0.75, 0.9)
WORKERS = 4


def moments(r):
    """Per bus of `r` (sorted by section and day), when it starts and when it ends the section, on one clock on which the days of the sections of
    `r` lie far apart from each other, and the number of each section and day."""
    start = r["start_s"].to_numpy() % 86400 + 43200  # the service day never crosses noon UTC of the next
    return start, start + r["t"].to_numpy()


def seen_before(source, group, now, minutes):
    """The mean log time of the buses in `source` (group, end, lx) of the same group that ended within `minutes` before `now`, and how many."""
    order = np.argsort(source[0] * 1e6 + source[1], kind="stable")
    ends, total = (source[0] * 1e6 + source[1])[order], np.concatenate([[0.0], np.cumsum(source[2][order])])
    at = group * 1e6 + now
    hi = np.searchsorted(ends, at, "right")
    lo = np.minimum(np.searchsorted(ends, at - 60 * minutes, "left"), hi)
    return np.where(hi > lo, (total[hi] - total[lo]) / np.maximum(hi - lo, 1), np.nan), hi - lo


def before(r, days, beside, leads=()):
    """Adds b15, b30, ... and n15, n30, ... (the buses of the section itself), and up and down (the last 30 minutes of the sections beside it:
    `beside` has key, up_key, down_key; without it only the section itself).
    For each of `leads`, a0, a10, ... and m0, m10, ...: what the buses of 30 minutes had shown so many minutes before the bus started."""
    alone = beside is None
    beside = r.select("key", up_key=pl.lit(None, pl.Int64), down_key=pl.lit(None, pl.Int64)).unique() if alone else beside
    r = r.join(beside, on="key", how="left").sort("key", "day", "start_s", "ride")
    start, end = moments(r)
    names = np.unique(np.concatenate([r[c].drop_nulls().to_numpy() for c in ("key", "up_key", "down_key")]))
    code = lambda t, c: np.searchsorted(names, t[c].fill_null(0).to_numpy()) * 100.0 + t["day"].to_numpy()  # fewer than 100 days
    out = {}
    own = (code(r, "key"), end, r["lx"].to_numpy())
    for w in WINDOWS:
        out[f"b{w}"], out[f"n{w}"] = seen_before(own, own[0], start, w)
    for m in leads:
        out[f"a{m}"], out[f"m{m}"] = seen_before(own, own[0], start - 60 * m, 30)
    if alone:
        return r.with_columns(**{c: pl.Series(v) for c, v in out.items()})
    near = stretches.read(1, days, None, ["start_s", "t"]).filter(pl.col("key").is_in(pl.concat([r["up_key"], r["down_key"]]).drop_nulls().unique().implode())).select("key", "day", "start_s", "t").collect(engine="streaming")
    middle = pl.col("t").median().over("key")
    near = near.with_columns(lx=pl.col("t").cast(pl.Float64).clip(middle / CAP, middle * CAP).log())  # capped as everywhere (stretches.with_others)
    source = (code(near, "key"), moments(near)[1], near["lx"].to_numpy())
    for c in ("up", "down"):
        v, _ = seen_before(source, code(r, f"{c}_key"), start, 30)
        out[c] = np.where(r[f"{c}_key"].is_null().to_numpy(), np.nan, v)
    return r.with_columns(**{c: pl.Series(v) for c, v in out.items()})


def estimates(index, x, at, k):
    """The percentiles P of the k learning buses whose `index` is nearest to each of `at`: worked out at GRID places along the index."""
    order = np.argsort(index, kind="stable")
    index, x = index[order], x[order]
    k = min(k, len(x))
    first = np.unique(np.linspace(0, len(x) - k, GRID).astype(int))
    q = np.quantile(x[first[:, None] + np.arange(k)], P, axis=1, method="weibull").T  # percentile k / (n + 1): unbiased shares beyond, also at 1%
    middle = index[first + k // 2]
    i = np.searchsorted(middle, at)
    low, high = np.clip(i - 1, 0, len(middle) - 1), np.clip(i, 0, len(middle) - 1)
    return q[np.where(np.abs(middle[high] - at) < np.abs(middle[low] - at), high, low)]


def lines(z, y):
    """The straight lines of the middle and of the log spread of y in z, by least squares, the spread from the misses in 20 equal groups of z."""
    a = np.column_stack([np.ones(len(z)), z])
    m = np.linalg.lstsq(a, y, rcond=None)[0]
    miss = y - a @ m
    groups = np.array_split(np.argsort(z, kind="stable"), 20)
    v = np.polyfit([z[g].mean() for g in groups], [np.log(max(miss[g].std(), 0.02)) for g in groups], 1)
    return m, v[::-1]


def two_groups(z, y, rounds=60):
    """Two lognormals by expectation-maximisation: the middles are lines in z, the spreads fixed, the share of the slow one a logistic line in z."""
    a = np.column_stack([np.ones(len(z)), z])
    m, _ = lines(z, y)
    miss = y - a @ m
    sd = miss.std()
    m1, m2, s1, s2, p = m - [0.5 * sd, 0], m + [0.8 * sd, 0], 0.6 * sd, sd, np.zeros(2)
    for _ in range(rounds):
        share = special.expit(a @ p)
        d1, d2 = (1 - share) * np.exp(-(((y - a @ m1) / s1) ** 2) / 2) / s1, share * np.exp(-(((y - a @ m2) / s2) ** 2) / 2) / s2
        w = d2 / np.maximum(d1 + d2, 1e-300)
        fit = lambda w: np.linalg.solve((a * w[:, None]).T @ a + 1e-6 * np.eye(2), (a * w[:, None]).T @ y)
        m1, m2 = fit(1 - w), fit(w)
        s1, s2 = (max(0.05, np.sqrt((v * (y - a @ q) ** 2).sum() / max(v.sum(), 1))) for v, q in ((1 - w, m1), (w, m2)))
        h = share * (1 - share)
        p = np.clip(p + np.linalg.solve((a * h[:, None]).T @ a + 1e-3 * np.eye(2), a.T @ (w - share) - 1e-3 * p), -30, 30)
    return m1, m2, s1, s2, p


def scaled(z, at):
    middle, wide = z.mean(), z.std() + 1e-9
    return (z - middle) / wide, np.clip((at - middle) / wide, -3, 6)


def share_under(z, y, at, how, times):
    """The share of buses that take less than each of `times` (seconds; one row a bus of `at`, or one row for all) by the family `how`, as in `fitted`."""
    z, at = scaled(z, at)
    line = lambda q: (q[0] + q[1] * at)[:, None]
    if how == "two lognormals":
        m1, m2, s1, s2, p = two_groups(z, y)
        slow = special.expit(line(p))
        return (1 - slow) * special.ndtr((np.log(times) - line(m1)) / s1) + slow * special.ndtr((np.log(times) - line(m2)) / s2)
    m, v = lines(z, y)
    return special.ndtr((np.log(times) - line(m)) / np.exp(line(v)))


def fitted(z, y, at, how):
    """The percentiles P of the family `how`, fitted to log times y at index z, for the index values `at`."""
    z, at = scaled(z, at)
    if how == "two lognormals":
        m1, m2, s1, s2, p = two_groups(z, y)
        grid = np.linspace(at.min(), at.max() + 1e-9, 200)
        c1, c2, share = m1[0] + m1[1] * grid, m2[0] + m2[1] * grid, special.expit(p[0] + p[1] * grid)
        low, high = np.minimum(c1, c2) - 6 * max(s1, s2), np.maximum(c1, c2) + 6 * max(s1, s2)
        low, high = np.repeat(low[:, None], len(P), 1), np.repeat(high[:, None], len(P), 1)
        for _ in range(40):
            half = (low + high) / 2
            under = (1 - share[:, None]) * special.ndtr((half - c1[:, None]) / s1) + share[:, None] * special.ndtr((half - c2[:, None]) / s2) < P
            low, high = np.where(under, half, low), np.where(under, high, half)
        return np.exp(np.stack([np.interp(at, grid, low[:, j]) for j in range(len(P))], 1))
    m, v = lines(z, y)
    around = special.ndtri(P) if how == "lognormal" else np.quantile((y - m[0] - m[1] * z) / np.exp(v[0] + v[1] * z), P, method="weibull")
    return np.exp((m[0] + m[1] * at)[:, None] + np.exp(v[0] + v[1] * at)[:, None] * around)


def one_section(g, rng):
    """The estimated percentiles of every bus of a section, per way: an array of ways, buses, percentiles."""
    x, half, clock = g["x"], g["half"], g["bin"].astype(int)
    out = np.empty((len(WAYS), len(x), len(P)))
    dealt = rng.permutation(len(x)) % 2
    for h in (0, 1):
        learn = half != h
        n = np.bincount(clock[learn], minlength=clock.max() + 1)
        usual = np.bincount(clock[learn], g["lx"][learn], minlength=clock.max() + 1)
        v = {**g, "usual": np.where(n > 0, usual / np.maximum(n, 1), g["lx"][learn].mean())[clock]}
        for c in ("up", "down"):
            v[c] = np.where(np.isnan(g[c]), np.nanmean(g[c][learn]) if np.isfinite(g[c][learn]).any() else 0, g[c])
        index = {"clock": v["usual"], "known": g["others"], "chance": g["b30"], **{f"last {w}": g[f"b{w}"] for w in WINDOWS}}
        for name, columns in LINES.items():
            a = np.column_stack([np.ones(len(x)), *(v[c] for c in columns)])
            index[name] = a @ np.linalg.lstsq(a[learn], g["lx"][learn], rcond=None)[0]
        for i, (knows, how) in enumerate(WAYS):
            learn, judge = (dealt != h, dealt == h) if knows == "chance" else (half != h, half == h)
            if knows == "nothing":
                out[i, judge] = np.quantile(x[learn], P, method="weibull")
            elif how.startswith("nearest"):
                out[i, judge] = estimates(index[knows][learn], x[learn], index[knows][judge], int(how.split()[1]) if " " in how else K)
            else:
                out[i, judge] = fitted(index[knows][learn], g["lx"][learn], index[knows][judge], how)
    return out


def judged(x, q):
    """beyond, shift, away and loss of the estimates q (ways, buses, percentiles) for the buses x."""
    d = x[None, :, None] - q
    early = np.arange(len(P)) < 2
    beyond = np.where(early, d < 0, d > 0).mean(1)
    shift = np.stack([np.quantile(d[..., j], p, axis=1, method="weibull") for j, p in enumerate(P)], 1)
    return {"beyond": beyond, "shift": shift, "away": np.abs(q - q[..., 2:3]).mean(1), "loss": np.where(d > 0, P * d, (P - 1) * d).mean(1)}


def buses_of(days, b, beside=None, leads=()):
    """The buses that can be judged in the sections of the piece `b`, with what the buses before them showed (`before`), and how many each section has in all."""
    r = stretches.prepare(stretches.read(1, days, b, ["ride", "bin", "start_s", "t"]), len(days)).select("key", "day", "half", "bin", "ride", "start_s", "t", "x", "lx", "free", "others", "now", "level").collect()
    every = r.group_by("key").agg(every=pl.len())
    r = before(r, days, beside, leads).filter(pl.col("n30") >= LEAST_BEFORE, pl.col("n15") >= 1, pl.col("now").is_not_null())
    r = r.filter(pl.len().over("key", "half").min().over("key") >= LEAST // 2, pl.col("half").n_unique().over("key") == 2).with_columns(c=(pl.col("b30") - pl.col("free")).exp().cut(CLASSES).to_physical(), u=(pl.col("b30") - pl.col("level")).exp().cut(USUAL_CLASSES).to_physical())
    return r.sort("key", "day", "start_s", "ride"), every


def piece(args):
    pl.Config.set_engine_affinity("in-memory")
    r, every = buses_of(*args)
    out = []
    for (key,), g in r.group_by("key", maintain_order=True):
        v = {c: g[c].to_numpy() for c in ("x", "lx", "half", "bin", "others", "day", "up", "down", *(f"b{w}" for w in WINDOWS))}
        q = one_section(v, np.random.default_rng(key))
        c, u, now, last = g["c"].to_numpy(), g["u"].fill_null(99).to_numpy(), g["now"].to_numpy(), np.exp(v["b30"] - g["free"][0])
        rows = [(None, np.ones(len(c), bool)), *((i, c == i) for i in range(len(NAMES))), *((10 + i, u == i) for i in range(len(USUAL_NAMES))),
                *((20 + i, (v["bin"] >= a) & (v["bin"] < z)) for i, (a, z) in enumerate(HOURS.values()))]  # fmt: skip
        for i, some in rows:
            if some.sum() >= (LEAST if i is None else LEAST_CLASS) and len(np.unique(v["day"][some])) >= LEAST_DAYS:
                out.append({"key": key, "class": i, "buses": int(some.sum()), "before": float(g["n30"].to_numpy()[some].mean()), "beside": float(np.isfinite(v["up"][some]).mean() + np.isfinite(v["down"][some]).mean()) / 2, "free": float(np.exp(g["free"][0])), "now": float(np.median(now[some])),
                            "last": float(np.median(last[some])), "actual": np.quantile(v["x"][some], P, method="weibull"), **judged(v["x"][some], q[:, some])})  # fmt: skip
    return out, every.join(r.group_by("key").len(), on="key", how="left").select(pl.col("every").sum(), pl.col("len").sum()).row(0)


def summary(rows):
    out = {"sections": len(rows), "buses": sum(r["buses"] for r in rows), "before": np.median([r["before"] for r in rows]), "beside": np.median([r["beside"] for r in rows]), "ways": {},
                 **{k: np.quantile([r[k] for r in rows], Q) for k in ("free", "now", "last")}, "actual": np.quantile([r["actual"] for r in rows], Q, axis=0).T}  # fmt: skip
    clock = np.array([r["loss"][WAYS.index(("clock", "nearest"))] for r in rows])
    for i, (knows, how) in enumerate(WAYS):
        way = f"{knows}, {how}"
        at = lambda m: np.array([r[m][i] for r in rows])
        out["ways"][way] = {m: np.quantile(at(m), Q, axis=0).T for m in ("beyond", "shift", "away", "loss")}
        out["ways"][way]["off"] = np.quantile(np.abs(at("shift")), Q, axis=0).T
        out["ways"][way]["better"] = (at("loss") < clock).mean(0)  # than the clock
        out["ways"][way]["loss_of_clock"] = np.quantile(at("loss") / clock, Q, axis=0).T
    loss = np.array([r["loss"] for r in rows])
    out["against"] = {}  # section by section: how often one way does better than another, and by how much at the typical section
    for a, b in AGAINST:
        change = loss[:, WAYS.index(a)] / loss[:, WAYS.index(b)] - 1
        out["against"][f"{', '.join(a)} / {', '.join(b)}"] = {"better": (change < 0).mean(0), "change": np.quantile(change, Q, axis=0).T}
    return out


def main():
    days = ordinary_days()
    stretches.ensure(days)
    cells = pl.concat([stretches.read(1, days, b, ["bin"]).group_by("key").len().collect() for b in stretches.pieces()]).select("key")
    pairs = pairs_of(days, cells)[1]
    beside = cells.join(pairs.unique("b", keep="first", maintain_order=True).select(key="b", up_key="a"), on="key", how="left").join(pairs.unique("a", keep="first", maintain_order=True).select(key="a", down_key="b"), on="key", how="left")
    with ProcessPoolExecutor(WORKERS, mp_context=get_context("spawn")) as pool:
        found = list(pool.map(piece, [(days, b, beside) for b in stretches.pieces(16)]))
    rows = [r for part, _ in found for r in part]
    every, used = (sum(n[i] or 0 for _, n in found) for i in (0, 1))
    out = {"percentiles": P, "ways": [", ".join(w) for w in WAYS], "share_of_buses": used / every, "all": summary([r for r in rows if r["class"] is None]), "by_before": {}, "by_usual": {}, "by_hour": {}}
    print(f"{used / every:.0%} of all buses can be judged")
    for kind, names, at in (("by_before", NAMES, 0), ("by_usual", USUAL_NAMES, 10), ("by_hour", list(HOURS), 20)):
        for i, name in enumerate(names):
            some = [r for r in rows if r["class"] == at + i]
            if len(some) >= 20:
                out[kind][name] = summary(some)
    for name, v in (("all", out["all"]), *out["by_before"].items(), *((f"{n} of the usual", v) for n, v in out["by_usual"].items()), *out["by_hour"].items()):
        print(f"\n{name}: {v['sections']:,} sections, {v['buses']:,} buses, {v['before']:.1f} buses in the last 30 min, congestion there {v['last'][2]:.2f} and in the bus's half hour {v['now'][2]:.2f}; free road {v['free'][2]:.0f} s, percentiles {np.round(v['actual'][:, 2])}. At 1, 5, 50, 95, 99%:")
        for way, w in v["ways"].items():
            m = lambda k: np.asarray(w[k])[:, 2]
            print(f"  {way:32s} beyond {np.round(100 * m('beyond'), 1)}  shift {np.round(m('shift'), 1)}  off {np.round(m('off'), 1)}  away {np.round(m('away'), 0)}  loss/clock {np.round(m('loss_of_clock'), 3)} better on {np.round(100 * w['better'])}")
        for way, w in v["against"].items():
            print(f"    {way}: better on {np.round(100 * w['better'])}%, by {np.round(100 * np.asarray(w['change'])[:, 2], 1)}%")
    save("tails_ahead", out, __file__, days, LEFT_OUT, cap=CAP, windows=WINDOWS, least_before=LEAST_BEFORE, k=K, sizes=SIZES, grid=GRID, least=LEAST, least_class=LEAST_CLASS, least_days=LEAST_DAYS, classes=CLASSES, usual_classes=USUAL_CLASSES, hours=HOURS)


if __name__ == "__main__":
    main()

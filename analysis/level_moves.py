"""Can we tell where the congestion of a section goes from its level now, if we also look at its last buses, at the sections beside it, or at all the sections nearby?

Every 10 minutes of every day, for each section by itself: the level now is the mean congestion of the buses that came out of it in the last NOW minutes (time over the free road, at least
LEAST_NOW buses). Later is the mean congestion of the buses that start the section in the 10 minutes from `lead` minutes on (at least LEAST_LATER buses). QUESTIONS are asked
apart by the level now. For each, a logistic regression gives the chance, learnt on the section's own moments at that level on one half of the days and judged on the other. What it knows:
  level       the congestion now, the usual at this hour, and the usual at the later hour
  trend       level, and the change from the NOW minutes before
  waiting     level, and how long the bus that has been on the section the longest has been there, if over the free road's time
  beside      level, and for the next section and the one before: how far they are over their usual at this hour, and how that changed in the last NOW minutes
  beside far  the same numbers for two sections drawn at random at least FAR_M metres away: a check, because on a bad day all roads are slow
  nearby      level, and the same two numbers for the mean of all sections whose middle is within NEAR_M metres (these may share its road, with other buses)
  nearby far  the same for as many sections drawn at random at least FAR_M metres away: the check for nearby
  all         trend, waiting, beside and nearby
The features are put on one scale. The weights of `level` are held by a ridge of 1 (as strong as one moment), so that a fit on few moments stays finite. The weights of what is added are held by
the one of HOLDS that does best within the learning days (learnt on every other of them, judged on the rest, and the other way round). The strongest leaves `level` nearly as it is, so evidence
that tells nothing should cost next to nothing, and a gain is not hidden by the noise of learning more weights. Measures, on the days not learnt from:
  score       how much lower the mean log score (surprise) is than when only the share of the learning days is known, or than another way
  order       of two moments, one after which it happened and one after which it didn't, how often the first was given the higher chance (0.5: a coin; 1: always)
A section counts with at least LEAST_EVENTS moments of each outcome in each half, on at least LEAST_DAYS days.

LIMIT=16G bash analysis/run.sh level_moves
"""

import itertools
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import jam_neighbours as N
import numpy as np
import polars as pl
import stretches
from departures import LEFT_OUT, ordinary_days
from provenance import save
from scipy.spatial import cKDTree
from scipy.stats import rankdata

NOW, LEAST_NOW, LEAST_LATER, LEADS = 15, 2, 2, (10, 30, 60)
NEAR_M, FAR_M, LEAST_EVENTS, LEAST_DAYS, SEED, WORKERS = 1000, 5000, 20, 10, 1, 5
BIN, FIRST, LAST = 5, 360, 1440  # minutes
GRID = np.arange(FIRST + 30, LAST - 10, 10)
QUESTIONS = {  # level now from, to; what is asked of the congestion later: at least / under
    "over 3.5: still over 3.5?": (3.5, np.inf, ">", 3.5),
    "over 3.5: still over 1.8?": (3.5, np.inf, ">", 1.8),
    "1.8 to 3.5: up to over 3.5?": (1.8, 3.5, ">", 3.5),
    "1.8 to 3.5: down to under 1.8?": (1.8, 3.5, "<", 1.8),
    "under 1.8: up to over 2.5?": (0, 1.8, ">", 2.5),
}
WAYS = {
    "level": [], "trend": ["trend"], "waiting": ["waiting"], "beside": ["beside"], "beside far": ["beside_far"], "nearby": ["nearby"], "nearby far": ["nearby_far"],
    "all": ["trend", "waiting", "beside", "nearby"],
}  # fmt: skip
CHECK = {"beside": "beside far", "nearby": "nearby far"}
HOLDS, LEAST_FOLD = (1.0, 10.0, 100.0, 1000.0, 10000.0), 5
Q = (0.1, 0.25, 0.5, 0.75, 0.9)


def tables(days):
    """Per section, day and time of the grid: the mean log congestion of the buses that came out in the last NOW minutes and in the NOW before; per lead that of the buses that start then;
    the longest wait; and the usual per half of the days, section and half hour."""
    found = []
    bins = (LAST - FIRST) // BIN
    for b in stretches.pieces(16):
        r = stretches.prepare(stretches.read(1, days, b, ["bin", "t", "minute"]), len(days)).select("key", "day", "half", "minute", "t", "free", c=pl.col("lx") - pl.col("free")).drop_nulls("c").collect()
        keys, k = np.unique(r["key"].to_numpy(), return_inverse=True)
        shape = (len(keys), len(days), bins)
        day, minute, c = r["day"].to_numpy().astype(int), r["minute"].to_numpy().astype(float), r["c"].to_numpy()
        end = minute + 1 + r["t"].to_numpy() / 60  # the minute is rounded down: a bus is never counted before it was out
        sums = []
        for at in (minute, end):
            i = ((at - FIRST) // BIN).astype(int)
            ok = (i >= 0) & (i < bins)
            flat = np.ravel_multi_index((k[ok], day[ok], i[ok]), shape)
            sums.append([np.concatenate([np.zeros((*shape[:2], 1)), np.cumsum(np.bincount(flat, w, minlength=np.prod(shape)).reshape(shape), 2)], 2) for w in (None, c[ok])])
        over = lambda s, a, z: (s[0][:, :, z] - s[0][:, :, a], s[1][:, :, z] - s[1][:, :, a])
        mean = lambda s, a, z, least: np.where((v := over(s, a, z))[0] >= least, v[1] / np.maximum(v[0], 1), np.nan).astype(np.float32)
        g, w = (GRID - FIRST) // BIN, NOW // BIN
        # the longest that a bus on the section has been there, at each time of the grid
        first = np.maximum(np.ceil((minute + 1 - GRID[0]) / 10).astype(int), 0)
        n = np.clip(np.minimum(np.ceil((end - GRID[0]) / 10).astype(int), len(GRID)) - first, 0, None)
        bus = np.repeat(np.arange(len(k)), n)
        at = first[bus] + np.arange(len(bus)) - np.repeat(np.cumsum(n) - n, n)
        wait = np.zeros((len(keys), len(days), len(GRID)))
        free = r["free"].to_numpy()
        np.maximum.at(wait, (k[bus], day[bus], at), np.maximum(np.log(np.maximum(60 * (GRID[at] - minute[bus] - 1), 1)) - free[bus], 0))
        half_of = np.zeros((len(keys), len(days)), np.int8)
        half_of[k, day] = r["half"].to_numpy()
        usual = np.empty((2, len(keys), 48), np.float32)
        for h in (0, 1):
            learn = r["half"].to_numpy() != h
            flat = k[learn] * 48 + np.clip(minute[learn] // 30, 0, 47).astype(int)
            m, s = np.bincount(flat, minlength=len(keys) * 48), np.bincount(flat, c[learn], minlength=len(keys) * 48)
            usual[h] = np.where(m > 0, s / np.maximum(m, 1), np.nan).reshape(-1, 48)
        found.append({"keys": keys, "now": mean(sums[1], g - w, g, LEAST_NOW), "before": mean(sums[1], g - 2 * w, g - w, LEAST_NOW), "wait": wait.astype(np.float32), "half": half_of, "usual": usual,
                      **{f"later{m}": mean(sums[0], np.minimum(g + m // BIN, bins), np.minimum(g + (m + 10) // BIN, bins), LEAST_LATER) for m in LEADS}})  # fmt: skip
    return {k: np.concatenate([f[k] for f in found], 1 if k == "usual" else 0) for k in found[0]}


def middles(keys):
    """The middle of each section, in metres east and north, from its two stops."""
    stops = stretches.patterns().group_by("stop_code").agg(pl.col("stop_lat").first(), pl.col("stop_lon").first())
    s = stretches.sections().unique("section_id").join(stops, left_on="from_code", right_on="stop_code").join(stops, left_on="to_code", right_on="stop_code", suffix="_to")
    at = {k: v for k, *v in s.select("section_id", (pl.col("stop_lat") + pl.col("stop_lat_to")) / 2, (pl.col("stop_lon") + pl.col("stop_lon_to")) / 2).iter_rows()}
    ll = np.array([at[int(k)] for k in keys])
    return np.column_stack([ll[:, 1] * 111320 * np.cos(np.radians(32.05)), ll[:, 0] * 110570])


def logistic(z, y, at, hold=1.0, first=3):
    """The chance at `at`; the weights of the columns from `first` on are held by a ridge of `hold`, the others by 1."""
    mean, sd = z.mean(0), z.std(0)
    use = sd > 1e-9
    scale = lambda v: np.column_stack([np.ones(len(v)), (v[:, use] - mean[use]) / sd[use]])
    a, w = scale(z), np.zeros(use.sum() + 1)
    w[0] = np.log(y.mean() / (1 - y.mean()))
    ridge = np.diag(np.r_[0.0, np.where(np.arange(len(use)) < first, 1.0, hold)[use]])
    for _ in range(25):
        p = 1 / (1 + np.exp(-np.clip(a @ w, -30, 30)))
        step = np.linalg.solve(a.T @ (a * (p * (1 - p))[:, None]) + ridge + 1e-9 * np.eye(len(w)), a.T @ (y - p) - ridge @ w)
        w += np.clip(step, -3, 3)
        if np.abs(step).max() < 1e-5:
            break
    return 1 / (1 + np.exp(-np.clip(scale(at) @ w, -30, 30)))


def held(z, y, day, at):
    """The same, with the hold of the added columns chosen within the learning days."""
    if z.shape[1] == 3:
        return logistic(z, y, at)
    fold = np.searchsorted(np.unique(day), day) % 2
    hold = HOLDS[-1]
    if all(min(y[fold == f].sum(), (1 - y[fold == f]).sum()) >= LEAST_FOLD for f in (0, 1)):
        hold = min(HOLDS, key=lambda c: sum(surprise(logistic(z[fold != f], y[fold != f], z[fold == f], c), y[fold == f]) * (fold == f).sum() for f in (0, 1)))
    return logistic(z, y, at, hold)


def surprise(p, y):
    p = np.clip(p, 1e-4, 1 - 1e-4)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p)).mean()


def order(p, y):
    n = y.sum()
    return (rankdata(p)[y].sum() - n * (n + 1) / 2) / (n * (len(y) - n))


def section(args):
    d = args
    out = []
    half = np.broadcast_to(d["half"][:, None], d["now"].shape)
    day = np.broadcast_to(np.arange(len(d["half"]))[:, None], d["now"].shape)
    u = lambda x, minutes: np.stack([x[h][np.clip(minutes // 30, 0, 47)] for h in (0, 1)])[d["half"]]  # days, grid
    now_usual = u(d["usual"], GRID)
    zero = np.nan_to_num
    level = np.exp(d["now"])
    for m in LEADS:
        later = np.exp(d[f"later{m}"])
        base = [d["now"], zero(now_usual), zero(u(d["usual"], GRID + m))]
        parts = {"trend": [zero(d["now"] - d["before"])], "waiting": [d["wait"]], **{k: d[k] for k in ("beside", "beside_far", "nearby", "nearby_far")}}
        for name, (low, high, side, limit) in QUESTIONS.items():
            some = (level >= low) & (level < high) & np.isfinite(later)
            y = (later >= limit if side == ">" else later < limit)[some]
            hf, dy = half[some], day[some]
            if any(min(y[hf == h].sum(), (~y[hf == h]).sum()) < LEAST_EVENTS for h in (0, 1)) or min(len(np.unique(dy[y])), len(np.unique(dy[~y]))) < LEAST_DAYS:
                continue
            share, p = np.empty(len(y)), np.empty((len(WAYS), len(y)))
            for h in (0, 1):
                learn, judge = hf != h, hf == h
                share[judge] = y[learn].mean()
                for i, more in enumerate(WAYS.values()):
                    z = np.column_stack([v[some] for v in [*base, *(v for k in more for v in parts[k])]])
                    p[i, judge] = held(z[learn], y[learn].astype(float), dy[learn], z[judge])
            out.append({"question": name, "lead": m, "moments": len(y), "share": y.mean(), "nothing": surprise(share, y), "score": [surprise(v, y) for v in p],
                        "order": [np.mean([order(v[hf == h], y[hf == h]) for h in (0, 1)]) for v in p]})  # fmt: skip
    return out


def main():
    days = ordinary_days()
    stretches.ensure(days)
    t = tables(days)
    keys = t["keys"]
    place = {int(k): i for i, k in enumerate(keys)}
    beside = {k: (a, b) for k, a, b in N.beside_of(days).select("key", "ahead", "behind").iter_rows() if k in place and a in place and b in place}
    xy = middles(keys)
    near = cKDTree(xy).query_ball_point(xy, NEAR_M)
    rng = np.random.default_rng(SEED)
    # how far each section is over its usual at this hour, with the usual of the half of the days that the day is not in
    usual = t["usual"][:, :, np.clip(GRID // 30, 0, 47)]
    rows = np.arange(len(keys))
    over = np.stack([t["now"][:, d] - usual[t["half"][:, d].astype(int), rows] for d in range(len(days))], 1)
    change = t["now"] - t["before"]
    zero = np.nan_to_num

    def jobs():
        for k, (a, b) in beside.items():
            i = place[k]
            others = [j for j in near[i] if j != i]
            far = np.flatnonzero(np.hypot(*(xy - xy[i]).T) >= FAR_M)
            r1, r2 = rng.choice(far, 2, replace=False)
            mean = lambda v, js: np.nansum(v[js], 0) / np.maximum(np.isfinite(v[js]).sum(0), 1) if len(js) else np.zeros(v.shape[1:])
            around = lambda js: [mean(over, js), mean(change, js)]
            pair = lambda *js: [zero(v[j]) for j in js for v in (over, change)]
            yield {"now": t["now"][i], "before": t["before"][i], "wait": t["wait"][i], "half": t["half"][i].astype(int), "usual": t["usual"][:, i], **{f"later{m}": t[f"later{m}"][i] for m in LEADS},
                   "beside": pair(place[a], place[b]), "beside_far": pair(r1, r2), "nearby": around(others), "nearby_far": around(rng.choice(far, len(others), replace=False))}  # fmt: skip

    with ProcessPoolExecutor(WORKERS, mp_context=get_context("spawn")) as pool:
        found, todo = [], jobs()
        while batch := list(itertools.islice(todo, 400)):
            found += [r for s in pool.map(section, batch, chunksize=10) for r in s]
    ways, over_q = list(WAYS), lambda v: np.quantile(v, Q, axis=0).T
    out = {"ways": ways, "leads": LEADS, "questions": {}, "sections": len(beside), "nearby": float(np.median([len(near[place[k]]) - 1 for k in beside]))}
    print(f"{len(beside)} sections, {out['nearby']:.0f} sections nearby on the typical one")
    for name in QUESTIONS:
        out["questions"][name] = {}
        for m in LEADS:
            some = [r for r in found if r["question"] == name and r["lead"] == m]
            if len(some) < 10:
                print(name, m, "only", len(some), "sections")
                continue
            score, nothing, right = np.array([r["score"] for r in some]), np.array([r["nothing"] for r in some]), np.array([r["order"] for r in some])
            gain, added = 1 - score / nothing[:, None], 1 - score / score[:, :1]
            s = out["questions"][name][str(m)] = {"sections": len(some), "moments": sum(r["moments"] for r in some), "share": over_q([r["share"] for r in some]), "ways": {}}
            print(f"\n{name} {m} min later: {len(some)} sections, happened {s['share'][2]:.0%}")
            for i, w in enumerate(ways):
                s["ways"][w] = {"gain": over_q(gain[:, i]), "added": over_q(added[:, i]), "better": float((added[:, i] > 0).mean()), "order": over_q(right[:, i])}
                if w in CHECK:
                    c = 1 - score[:, i] / score[:, ways.index(CHECK[w])]
                    s["ways"][w] |= {"than_check": over_q(c), "better_than_check": float((c > 0).mean())}
                v = s["ways"][w]
                print(f"  {w:16s} surprise less than knowing nothing {100 * v['gain'][2]:5.1f}%; than the level {100 * v['added'][2]:5.1f}% (tenths {100 * v['added'][0]:.1f} to {100 * v['added'][4]:.1f}), better on {v['better']:.0%}; order {v['order'][2]:.3f}" + (f"; than its check {100 * v['than_check'][2]:.1f}%, better on {v['better_than_check']:.0%}" if w in CHECK else ""))
    save("level_moves", out, __file__, days, LEFT_OUT, now=NOW, least_now=LEAST_NOW, least_later=LEAST_LATER, near_m=NEAR_M, far_m=FAR_M, least_events=LEAST_EVENTS, least_days=LEAST_DAYS, seed=SEED, holds=HOLDS)


if __name__ == "__main__":
    main()

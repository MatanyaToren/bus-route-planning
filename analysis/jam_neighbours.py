"""Once a jam is visible, what tells a jam that lasts from one that clears? Tried: whether it is growing, how long it has lasted, and the sections beside it.

Only predictions made when the buses that came out of the section in the last 30 minutes took at least JAM times its free road; judged apart where that was at least EXTREME and
at least 5 times. Each section by itself. All ways are the same straight line in the logs, fitted by least squares on the section's own buses after such a jam on one half of the days and
judged on the other, with the spread of the learning buses around it (jam_ahead.line):
  own        the last 30 minutes, the usual then, and the usual of the bus's own half hour (the formula of jam_ahead.py, fitted on jams only)
and, added to it, one at a time and together:
  growing    the last 15 minutes less the 15 before
  lasted     the log of the minutes since the section was last under STAY times the free road, in blocks of BLOCK minutes, at most BLOCK * BACK (blocks without a bus are stepped over)
  ahead, behind        the last 30 minutes of the next section and of the one before, less what is usual there at that hour (0 when no bus was seen there)
  ahead growing        the last 15 minutes less the 15 before, there
  two ahead            as ahead, for the section after the next
  elsewhere            as ahead, for a section drawn at random among all those of the same piece: a check, because all roads are slower on a bad day
Beside them, on the same buses:
  clock      the time of day only
  formula    the formula of jam_ahead.py as it is, fitted on all buses, with the 200 nearest past buses
  known      own, and the congestion that the other buses of the bus's own half hour showed, which nobody can know before: how much there is to gain at most
Only sections that have a next section, one before and one two ahead, so that every way is judged on the same buses.

LIMIT=16G bash analysis/run.sh jam_neighbours
"""

from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import jam_ahead as J
import numpy as np
import polars as pl
import stretches
import tails_ahead as T
import whole as W
from departures import CAP, LEFT_OUT, ordinary_days
from provenance import save

LEADS = (0, 10, 20, 30, 60)
JAM, GROUPS, STAY, BLOCK, BACK = 2.5, {"seen, over 3.5": 3.5, "seen, over 5": 5.0}, 1.8, 10, 12
LEAST_JUDGED, LEAST_LEARN = 100, 100
BESIDE = ("ahead", "behind", "two_ahead", "elsewhere")
WAYS = {
    "own": [], "growing": ["growing"], "lasted": ["lasted"], "ahead": ["ahead"], "ahead, growing too": ["ahead", "ahead_growing"], "behind": ["behind"], "two ahead": ["two_ahead"],
    "elsewhere": ["elsewhere"], "growing and lasted": ["growing", "lasted"], "all": ["growing", "lasted", "ahead", "ahead_growing", "behind"],
}  # fmt: skip
REFERENCE = ["known", "formula", "clock"]
Q, WORKERS = (0.1, 0.25, 0.5, 0.75, 0.9), 5


def beside_of(days):
    """For every section, the next one, the one before and the one two ahead: those that most buses go on to, or come from."""
    cells = pl.concat([stretches.read(1, days, b, ["bin"]).group_by("key").len().collect() for b in stretches.pieces()]).select("key")
    pairs = T.pairs_of(days, cells)[1]
    ahead, behind = (pairs.unique(a, keep="first", maintain_order=True).select(key=a, other=b) for a, b in (("a", "b"), ("b", "a")))
    return (
        cells.join(ahead.rename({"other": "ahead"}), on="key").join(behind.rename({"other": "behind"}), on="key")
        .join(ahead.select(ahead="key", two_ahead="other"), on="ahead").filter(pl.col("two_ahead") != pl.col("key"))
    )  # fmt: skip


def piece(args):
    pl.Config.set_engine_affinity("in-memory")
    days, b, beside = args
    r = J.buses(days, b, LEADS).join(beside, on="key")
    seen = lambda m: (pl.col(f"a{m}") - pl.col("free")).exp()
    enough = pl.any_horizontal(((seen(m) >= GROUPS["seen, over 3.5"]) & (pl.col(f"m{m}") >= T.LEAST_BEFORE)).sum().over("key") >= LEAST_JUDGED for m in LEADS)
    r = r.filter(enough)
    if not len(r):
        return []
    keys = r["key"].unique().sort()
    r = r.join(pl.DataFrame({"key": keys, "elsewhere": np.random.default_rng(b[0]).permutation(np.unique(beside["key"].to_numpy()))[: len(keys)]}, schema={"key": r["key"].dtype, "elsewhere": r["ahead"].dtype}), on="key").sort("key", "day", "start_s", "ride")
    # the buses of the sections beside
    others = pl.concat([r[c] for c in BESIDE]).unique()
    near = stretches.read(1, days, None, ["bin", "start_s", "t"]).filter(pl.col("key").is_in(others.implode())).select("key", "day", "half", "bin", "start_s", "t").collect(engine="streaming")
    middle = pl.col("t").median().over("key")
    near = near.with_columns(lx=pl.col("t").cast(pl.Float64).clip(middle / CAP, middle * CAP).log())
    names = np.sort(others.to_numpy())
    code = lambda k, d: np.searchsorted(names, k) * 100.0 + d
    source = (code(near["key"].to_numpy(), near["day"].to_numpy()), T.moments(near)[1], near["lx"].to_numpy())
    n_bins = int(max(near["bin"].max(), r["bin"].max())) + 1
    slot, nh = np.searchsorted(names, near["key"].to_numpy()) * n_bins + near["bin"].to_numpy(), near["half"].to_numpy()
    usual = []
    for h in (0, 1):  # the usual there, from the days of the other half
        n, s = (np.bincount(slot[nh != h], w, minlength=len(names) * n_bins) for w in (None, near["lx"].to_numpy()[nh != h]))
        usual.append(np.where(n > 0, s / np.maximum(n, 1), np.nan))
    start, end = T.moments(r)
    group = r.select(pl.struct("key", "day").rle_id()).to_series().to_numpy().astype(float)
    own, bins, half, free = (group, end, r["lx"].to_numpy()), r["bin"].to_numpy().astype(int), r["half"].to_numpy(), r["free"].to_numpy()
    out_of = {}
    for m in LEADS:
        then = start - 60 * m
        blocks = np.array([T.seen_before(own, group, then - 60 * BLOCK * j, BLOCK)[0] - free for j in range(BACK)])
        clear = blocks < np.log(STAY)  # a block without a bus is not clear
        out_of["lasted", m] = np.log(BLOCK * np.where(clear.any(0), np.maximum(clear.argmax(0), 1), BACK))
        at = np.clip(bins + np.floor((r["start_s"].to_numpy() % 1800 - 60 * (m + 15)) / 1800).astype(int), 0, None)
        for c in BESIDE:
            other = code(r[c].to_numpy(), r["day"].to_numpy())
            level = T.seen_before(source, other, then, 30)[0]
            u = np.stack([usual[h][np.searchsorted(names, r[c].to_numpy()) * n_bins + at] for h in (0, 1)])[half, np.arange(len(r))]
            out_of[c, m] = np.nan_to_num(level - u)
            if c == "ahead":
                out_of["ahead_growing", m] = np.nan_to_num(T.seen_before(source, other, then, 15)[0] - T.seen_before(source, other, then - 900, 15)[0])
    out = []
    for (key,), t in r.with_row_index("row").group_by("key", maintain_order=True):
        rows = t["row"].to_numpy()
        g = {c: t[c].to_numpy() for c in ("x", "lx", "half", "bin", "day", "start_s", "others", *(f"{c}{m}" for c in ("a", "m", "trend") for m in LEADS))}
        road, clock = np.exp(t["free"][0]), J.usual_of(g)
        for m in LEADS:
            level = np.where(g[f"m{m}"] >= T.LEAST_BEFORE, np.exp(g[f"a{m}"]) / road, 0.0)
            jam = level >= JAM
            if min((jam & (g["half"] == h)).sum() for h in (0, 1)) < LEAST_LEARN:
                continue
            q = np.full((len(WAYS) + len(REFERENCE), len(rows), len(T.P)), np.nan)
            for h in (0, 1):
                learn, judge = jam & (g["half"] != h), jam & (g["half"] == h)
                c = J.known(g, m, clock[h])
                more = {"growing": g[f"trend{m}"], **{k: v[rows] for (k, lead), v in out_of.items() if lead == m}}
                base = [c["seen"], c["then"], c["usual"]]
                for i, extra in enumerate(WAYS.values()):
                    z = np.column_stack([*base, *(more[k] for k in extra)])
                    q[i, judge] = J.line(z[learn], g["lx"][learn], z[judge])
                every = g["half"] != h
                z = np.column_stack([*base, g["others"]])
                q[-3, judge] = J.line(z[learn], g["lx"][learn], z[judge])
                index, _ = J.fit(np.column_stack(base), g["lx"], every)
                q[-2, judge] = T.estimates(index[every], g["x"][every], index[judge], T.K)
                q[-1, judge] = T.estimates(clock[h][g["bin"][every].astype(int)], g["x"][every], clock[h][g["bin"][judge].astype(int)], T.K)
            for name, low in GROUPS.items():
                some = level >= low
                if some.sum() < LEAST_JUDGED or len(np.unique(g["day"][some])) < T.LEAST_DAYS:
                    continue
                j = W.judged(g["x"][some], q[:, some])
                out.append({"key": int(key), "group": name, "lead": m, "buses": int(some.sum()), "loss": j["loss"], "beyond": j["beyond"], "whole": j["whole"], "range": j["range"]})
    return out


def main():
    days = ordinary_days()
    stretches.ensure(days)
    beside = beside_of(days)
    with ProcessPoolExecutor(WORKERS, mp_context=get_context("spawn")) as pool:
        rows = [r for part in pool.map(piece, [(days, b, beside) for b in stretches.pieces(16)], chunksize=1) for r in part]
    names = [*WAYS, *REFERENCE]
    out = {"ways": names, "leads": LEADS, "percentiles": W.ENDS, "groups": {}}
    over = lambda v: np.quantile(v, Q, axis=0).T
    for g in GROUPS:
        out["groups"][g] = {}
        for m in LEADS:
            some = [r for r in rows if r["group"] == g and r["lead"] == m]
            if len(some) < 10:
                continue
            loss, beyond, whole, wide = (np.array([r[k] for r in some]) for k in ("loss", "beyond", "whole", "range"))
            s = out["groups"][g][str(m)] = {"sections": len(some), "buses": sum(r["buses"] for r in some), "ways": {}}
            print(f"\n{g}, {m} min ahead: {len(some)} sections, {s['buses']:,} buses")
            for i, way in enumerate(names):
                v = s["ways"][way] = {"miss": over(2 * loss[:, i, 2]), "gain": over(1 - loss[:, i] / loss[:, -1]), "added": over(1 - loss[:, i] / loss[:, 0]), "better": (loss[:, i] < loss[:, 0]).mean(0), "beats_formula": (loss[:, i] < loss[:, -2]).mean(0), "of_formula": over(1 - loss[:, i] / loss[:, -2]), "beyond": over(beyond[:, i]),
                                      "whole": over(whole[:, i]), "whole_added": over(1 - whole[:, i] / whole[:, 0]), "whole_better": (whole[:, i] < whole[:, 0]).mean(), "whole_gain": over(1 - whole[:, i] / whole[:, -1]), "whole_beats_formula": (whole[:, i] < whole[:, -2]).mean(), "range": over(wide[:, i])}  # fmt: skip
                print(f"  {way:20s} whole {v['whole'][2]:4.0f} s, less than own {100 * v['whole_added'][2]:.1f}% (better on {v['whole_better']:.0%}), than the clock {100 * v['whole_gain'][2]:.1f}%, beats formula {v['whole_beats_formula']:.0%}, range {v['range'][2]:.0f}; less than the clock at 50, 95%: {np.round(100 * v['gain'][[2, 3], 2], 1)}; less than own: {np.round(100 * v['added'][[2, 3], 2], 1)}, better than own on {np.round(100 * v['better'][[2, 3]])}; over the 95% {100 * v['beyond'][3, 2]:.1f}; less than the formula {np.round(100 * v['of_formula'][[2, 3], 2], 1)}, better on {np.round(100 * v['beats_formula'][[2, 3]])}")
    save("jam_neighbours", out, __file__, days, LEFT_OUT, jam=JAM, stay=STAY, block=BLOCK, back=BACK, least_judged=LEAST_JUDGED, least_learn=LEAST_LEARN, least_days=T.LEAST_DAYS, ways=list(WAYS))


if __name__ == "__main__":
    main()

"""How long does a section stay at a congestion level before it moves to another, and is that time exponential? Each section by itself.

The buses are put in blocks of BLOCK minutes, as in jam_length.py, with at least LEAST_BLOCK buses; a block's level is that of its mean congestion (the levels of
road_levels.py, up to over 7). Only blocks right after each other are compared, so nothing is assumed about a block without buses.
  leaving   the chance that the next block is at another level, by how many blocks the road has been at this one: the same whatever that number is, if the time is
            exponential. Per section and level with at least LEAST_AT_RISK blocks at both numbers; stays that began before the first block seen are left out.
  moves     where a block that leaves a level goes: down or up, by one level or more; and how often the block after that is back at the first level
  ahead     the chance to be over 3.5, over 1.8, and at the same level or higher, 10 to 60 minutes after a block over 3.5 (or over 5): as seen, and as the levels say when the
            steps of 10 minutes, counted on the other half of the days, are taken one after the other (which is what exponential times mean); and `direct`, the share counted
            on the other half of the days at that distance itself, which assumes nothing about the times in between
Levels with fewer than LEAST_ROW blocks to learn from are joined to the one below, but over 3.5 stays apart from under it.

LIMIT=12G bash analysis/run.sh level_times
"""

from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import jam_length as D
import numpy as np
import polars as pl
import stretches
from departures import LEFT_OUT, ordinary_days
from extreme_jams import MORE, Q
from provenance import save

BLOCK, LEAST_BLOCK = D.BLOCK, D.CHECK_BLOCK
EDGES = np.array(MORE)
K = len(EDGES) + 1
HEAVY, JAM = int(np.searchsorted(EDGES, 3.5, "right")), int(np.searchsorted(EDGES, 1.8, "right"))
STARTS = {"over 3.5": HEAVY, "over 5": int(np.searchsorted(EDGES, 5.0, "right"))}
AHEAD, STAYED = (1, 2, 3, 6), (1, 2, 3, 4)  # blocks
LEAST_AT_RISK, LEAST_ROW, LEAST_START, LEAST_DAYS, WORKERS = 10, 10, 40, 10, 4
WHAT = ("still over 3.5", "still over 1.8")


def matrix(a, b, k=K):
    n = np.zeros((k, k))
    np.add.at(n, (a, b), 1)
    return n


def section(day, block, level, half):
    """`day`, `block`, `level` of one section, sorted."""
    follows = lambda n: np.flatnonzero((day[n:] == day[:-n]) & (block[n:] - block[:-n] == n)) if len(day) > n else np.array([], int)
    out = {"ahead": {}, "leaving": [], "moves": None}
    # how long it has been at its level
    same = np.r_[False, (day[1:] == day[:-1]) & (block[1:] - block[:-1] == 1) & (level[1:] == level[:-1])]
    began = np.r_[False, (day[1:] == day[:-1]) & (block[1:] - block[:-1] == 1) & (level[1:] != level[:-1])]
    age = np.zeros(len(day), int)
    for i in range(len(day)):
        age[i] = 1 if began[i] else age[i - 1] + 1 if same[i] and age[i - 1] else 0  # 0: we don't know when it came to this level
    one = follows(1)
    left = level[one + 1] != level[one]
    for k in range(K):
        here = (level[one] == k) & (age[one] > 0)
        at = [here & ((age[one] == s) if s < STAYED[-1] else (age[one] >= s)) for s in STAYED]
        out["leaving"].append([left[a].mean() if a.sum() >= LEAST_AT_RISK else np.nan for a in at])
    two = one[np.isin(one + 1, one)]
    move, back = level[two + 1] - level[two], level[two + 2] == level[two]
    out["moves"] = {n: [((move <= -2) & s).sum(), ((move == -1) & s).sum(), ((move == 1) & s).sum(), ((move >= 2) & s).sum(), ((move != 0) & back & s).sum()] for n, low in STARTS.items() for s in [level[two] >= low]}
    out["n_moves"] = {n: int(((move != 0) & (level[two] >= low)).sum()) for n, low in STARTS.items()}
    for name, low in STARTS.items():
        first = level >= low
        if min((first[one] & (half[one] == h)).sum() for h in (0, 1)) < LEAST_START // 2 or len(np.unique(day[one][first[one]])) < LEAST_DAYS:
            continue
        got = {n: [[], [], []] for n in AHEAD}
        for h in (0, 1):
            learn = one[half[one] != h]
            joined = np.arange(K)
            n1 = matrix(level[learn], level[learn + 1])
            for k in range(K - 1, 0, -1):  # a level with too few blocks is joined to the one below
                if k != HEAVY and n1[k].sum() < LEAST_ROW:
                    joined[joined == k] = k - 1
                    n1[k - 1] += n1[k]
                    n1[:, k - 1] += n1[:, k]
                    n1[k], n1[:, k] = 0, 0
            if n1[HEAVY].sum() < LEAST_ROW:
                return out
            lev = joined[level]
            P = n1 / np.maximum(n1.sum(1, keepdims=True), 1)
            for n in AHEAD:
                pairs = follows(n)
                a = pairs[(half[pairs] == h) & (level[pairs] >= low)]
                b = pairs[half[pairs] != h]
                nn = matrix(lev[b], lev[b + n])
                Pn, Dn = np.linalg.matrix_power(P, n), nn / np.maximum(nn.sum(1, keepdims=True), 1)
                got[n][0].append(np.column_stack([level[a + n] >= HEAVY, level[a + n] >= JAM]))
                got[n][1].append(np.column_stack([Pn[lev[a]][:, HEAVY:].sum(1), Pn[lev[a]][:, JAM:].sum(1)]))
                got[n][2].append(np.column_stack([Dn[lev[a]][:, HEAVY:].sum(1), Dn[lev[a]][:, JAM:].sum(1)]))
        res = {n: [np.concatenate(v) for v in got[n]] for n in AHEAD}
        if min(len(v[0]) for v in res.values()) < LEAST_START // 2:
            continue
        out["ahead"][name] = {n: {"seen": v[0].mean(0), "steps": v[1].mean(0), "direct": v[2].mean(0), "blocks": len(v[0])} for n, v in res.items()}
    return out


def piece(args):
    pl.Config.set_engine_affinity("in-memory")
    days, buckets = args
    r = stretches.prepare(stretches.read(1, days, buckets, ["bin", "t", "minute"]), len(days)).select("key", "day", "half", "minute", "lx", "free")
    b = r.group_by("key", "day", "half", block=pl.col("minute") // BLOCK).agg(c=(pl.col("lx") - pl.col("free")).mean().exp(), n=pl.len()).filter(pl.col("n") >= LEAST_BLOCK)
    b = b.filter((pl.col("c") >= 3.5).sum().over("key") >= LEAST_START).collect().sort("key", "day", "block")
    # consecutive blocks only matter through day and block, so pairs further apart than n rows are found by position; keep only runs without gaps
    out = []
    for (key,), t in b.group_by("key", maintain_order=True):
        out.append((int(key), section(t["day"].to_numpy().astype(int), t["block"].to_numpy().astype(int), np.searchsorted(EDGES, t["c"].to_numpy(), side="right"), t["half"].to_numpy())))
    return out


def main():
    days = ordinary_days()
    stretches.ensure(days)
    with ProcessPoolExecutor(WORKERS, mp_context=get_context("spawn")) as pool:
        found = [s for p in pool.map(piece, [(days, b) for b in stretches.pieces(16)]) for _, s in p]
    names = [f"under {EDGES[0]:g}", *[f"{a:g}–{b:g}" for a, b in zip(EDGES[:-1], EDGES[1:])], f"over {EDGES[-1]:g}"]
    out = {"levels": names, "sections": len(found), "stayed": [BLOCK * s for s in STAYED], "minutes": [BLOCK * n for n in AHEAD], "what": WHAT, "leaving": {}, "moves": {}, "ahead": {}}
    leaving = np.array([s["leaving"] for s in found])  # sections, levels, stayed
    print(f"{len(found)} sections. Chance to leave the level in the next {BLOCK} minutes, after {out['stayed']} minutes there")
    for k, n in enumerate(names):
        v = leaving[:, k]
        ok = ~np.isnan(v[:, 0])
        if ok.sum() < 10:
            continue
        change = [(v[:, i] - v[:, 0])[~np.isnan(v[:, i]) & ok] for i in range(len(STAYED))]
        out["leaving"][n] = {"sections": int(ok.sum()), "first": np.quantile(v[ok, 0], Q), "sections_at": [len(c) for c in change], "change": [np.quantile(c, Q) if len(c) >= 10 else None for c in change], "lower": [float((c < 0).mean()) if len(c) >= 10 else None for c in change]}
        print(f"  {n:10s} {ok.sum():4d} sections, first block {np.median(v[ok, 0]):.2f}; change after longer {[None if len(c) < 10 else round(float(np.median(c)), 2) for c in change]} on {[len(c) for c in change]} sections, lower on {[None if x is None else round(x, 2) for x in out['leaving'][n]['lower']]}")
    for name in STARTS:
        m = np.array([np.array(s["moves"][name]) / s["n_moves"][name] for s in found if s["n_moves"][name] >= 20])
        out["moves"][name] = {"sections": len(m), "share": np.quantile(m, Q, axis=0).T, "names": ["down two or more", "down one", "up one", "up two or more", "back in the next block"]}
        print(f"moves from {name}, {len(m)} sections: " + ", ".join(f"{a} {b:.0%}" for a, b in zip(out["moves"][name]["names"], np.median(m, 0))))
        some = [s["ahead"][name] for s in found if name in s["ahead"]]
        o = out["ahead"][name] = {"sections": len(some)}
        for n in AHEAD:
            v = {k: np.array([s[n][k] for s in some]) for k in ("seen", "steps", "direct")}
            o[str(BLOCK * n)] = {k: np.quantile(x, Q, axis=0).T for k, x in v.items()} | {f"{k}_off": np.quantile(v[k] - v["seen"], Q, axis=0).T for k in ("steps", "direct")} | {"steps_low": (v["steps"] < v["seen"]).mean(0)}
            print(f"  {name}, {BLOCK * n} min later, {len(some)} sections: " + "; ".join(f"{w}: seen {np.median(v['seen'][:, i]):.2f}, by steps {np.median(v['steps'][:, i]):.2f} (off {np.median(v['steps'][:, i] - v['seen'][:, i]):+.2f}, too low on {(v['steps'][:, i] < v['seen'][:, i]).mean():.0%}), direct {np.median(v['direct'][:, i]):.2f} (off {np.median(v['direct'][:, i] - v['seen'][:, i]):+.2f})" for i, w in enumerate(WHAT)))
    save("level_times", out, __file__, days, LEFT_OUT, block=BLOCK, least_block=LEAST_BLOCK, levels=MORE, least_at_risk=LEAST_AT_RISK, least_row=LEAST_ROW, least_start=LEAST_START, least_days=LEAST_DAYS)


if __name__ == "__main__":
    main()

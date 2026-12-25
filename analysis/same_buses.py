"""How much better is a bus in a jam predicted as it comes nearer? The same buses at every lead: each set of buses is fixed once, and all of it is predicted 60, 30, 10 and 0
minutes before the bus starts the section, by the time of day only and by the formula of the last half hour (extreme_jams.of_formula).

Sets, on each section by itself:
  jam seen 60 before   the last 30 minutes, as known 60 minutes before the bus started, took over HEAVY times the free road. Known at every one of the leads, so it is fair.
  jam seen 30 before   the same, known 30 minutes before; judged from 30 minutes on
  drove in a jam       the other buses of the bus's own half hour took over HEAVY times the free road. Known only afterwards, so a way that always says "slow" would look good:
                       it shows how far off the predictions were for the buses that matter, and is fair only between leads of one way.
Every prediction is judged as a whole distribution (whole.py): its error over all percentiles, the share of the buses under each percentile, and its two ends.
Also the congestion levels (road_levels.py, borders up to 7, any step down), and `level known`: the lognormal of the level that the other buses of the bus's own half hour showed, which
nobody can know before. It has the model's lognormals without its forecast of the level. `lognormals`: how often the buses of each level fall outside that lognormal's limits, over all buses of these sections.
Only buses with at least T.LEAST_BEFORE buses in the 30 minutes before every lead.

LIMIT=12G bash analysis/run.sh same_buses
"""

from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import extreme_jams as E
import jam_ahead as J
import numpy as np
import polars as pl
import road_levels as L
import stretches
import tails_ahead as T
import whole as W
from departures import LEFT_OUT, ordinary_days
from provenance import save
from scipy.stats import norm

HEAVY, LEADS = 5.0, (0, 10, 30, 60)
E.LEADS = LEADS  # of_formula goes over these
SETS = {"jam seen 60 before": 60, "jam seen 30 before": 30, "drove in a jam": None}
E.CHAINS = {"levels": E.CHAINS["levels to 7, any"]}
WAYS = ["clock", "formula", "levels", "level known"]
Q, WORKERS = (0.1, 0.25, 0.5, 0.75, 0.9), 4


def piece(args):
    pl.Config.set_engine_affinity("in-memory")
    r = J.buses(*args, LEADS)
    seen = lambda m: (pl.col(f"a{m}") - pl.col("free")).exp()
    known = pl.all_horizontal(pl.col(f"m{m}") >= T.LEAST_BEFORE for m in LEADS)
    r = r.with_columns(**{n: (known & ((pl.col("now") if m is None else seen(m)) >= HEAVY)).fill_null(False) for n, m in SETS.items()})
    r = r.filter(pl.any_horizontal((pl.col(n).sum().over("key") >= E.LEAST_JUDGED) & (pl.col("day").filter(pl.col(n)).n_unique().over("key") >= T.LEAST_DAYS) for n in SETS))
    if not len(r):
        return [], []
    keys, key_of = np.unique(r["key"].to_numpy(), return_inverse=True)
    free_of = np.exp(r.group_by("key").agg(pl.col("free").first()).sort("key")["free"].to_numpy())
    need = r.select(pl.any_horizontal(list(SETS))).to_series().to_numpy()
    cq, _, info = E.of_chains(r, key_of, len(keys), free_of, np.repeat(need[None], len(LEADS), 0))
    # the lognormal of the level that the bus's own half hour had; where the section never learnt that level, the highest one under it that it did
    level, half = np.searchsorted(L.EDGES, r["now"].to_numpy(), side="right"), r["half"].to_numpy()
    own = np.empty((len(r), len(T.P)))
    for h in (0, 1):
        v, j = info["levels", h], half == h
        ranks = np.where(v["there"][key_of[j]] & (np.arange(L.K) <= level[j][:, None]), np.arange(L.K), -1).max(1)
        k = np.where(ranks < 0, v["there"][key_of[j]].argmax(1), ranks)
        own[j] = np.exp(v["m"][key_of[j], k][:, None] + norm.ppf(T.P) * v["sd"][key_of[j], k][:, None])
    out, fit = [], []
    for w, key in enumerate(keys):
        rows = np.flatnonzero(key_of == w)
        t = r[rows]
        g = {c: t[c].to_numpy() for c in ("x", "lx", "half", "bin", "day", "now", "start_s", *(f"{c}{m}" for c in "am" for m in LEADS))}
        for k in range(L.K):
            s = level[rows] == k
            if s.sum() >= E.LEAST_JUDGED and len(np.unique(g["day"][s])) >= T.LEAST_DAYS:
                fit.append({"level": k, "beyond": W.judged(g["x"][s], own[rows][s][None])["beyond"][0]})
        q = np.concatenate([E.of_formula(g, free_of[w])[0][:2], cq[:, :, rows], np.repeat(own[rows][None, None], len(LEADS), 1)])
        for n in SETS:
            s = t[n].to_numpy()
            if s.sum() < E.LEAST_JUDGED or len(np.unique(g["day"][s])) < T.LEAST_DAYS:
                continue
            j = [W.judged(g["x"][s], q[:, i, s]) for i in range(len(LEADS))]
            out.append({"set": n, "key": int(key), "buses": int(s.sum()), "took": np.median(g["x"][s]), "said": np.median(q[:, :, s, 2], 2).T, "loss": [v["loss"] for v in j], "beyond": [v["beyond"] for v in j], "whole": [v["whole"] for v in j], "under": [v["under"] for v in j], "range": [v["range"] for v in j]})
    return out, fit


def main():
    days = ordinary_days()
    stretches.ensure(days)
    with ProcessPoolExecutor(WORKERS, mp_context=get_context("spawn")) as pool:
        parts = list(pool.map(piece, [(days, b) for b in stretches.pieces(16)], chunksize=1))
    rows, fit = ([r for p in parts for r in p[i]] for i in (0, 1))
    out = {"leads": LEADS, "ways": WAYS, "fine": W.FINE, "sets": {}}
    over = lambda v: np.quantile(v, Q, axis=0)
    for n, m in SETS.items():
        some = [r for r in rows if r["set"] == n]
        loss, beyond, said, whole, under, wide = (np.array([r[k] for r in some]) for k in ("loss", "beyond", "said", "whole", "under", "range"))  # sections, leads, ways, (percentiles)
        s = out["sets"][n] = {"sections": len(some), "buses": sum(r["buses"] for r in some), "took": over([r["took"] for r in some]), "leads": {}}
        print(f"\n{n}: {len(some)} sections, {s['buses']:,} buses, took {s['took'][2]:.0f} s")
        for i, lead in enumerate(LEADS):
            if m is not None and lead > m:
                continue
            s["leads"][str(lead)] = {w: {"whole": over(whole[:, i, k]), "under": over(under[:, i, k]).T, "range": over(wide[:, i, k]), "slow": over(loss[:, i, k, 3]), "slowest": over(loss[:, i, k, 4]), "fast": over(loss[:, i, k, 1]), "late": over(beyond[:, i, k, 3]), "early": over(beyond[:, i, k, 1]), "said": over(said[:, i, k]),
                                       "whole_gain": over(1 - whole[:, i, k] / whole[:, i, 0]), "beats_clock": (whole[:, i, k] < whole[:, i, 0]).mean(), "beats_formula": (whole[:, i, k] < whole[:, i, 1]).mean()} for k, w in enumerate(WAYS)}  # fmt: skip
            s["leads"][str(lead)] |= {"gain": over(1 - loss[:, i, 1, 3] / loss[:, i, 0, 3]), "beats": (loss[:, i, 1] < loss[:, i, 0]).mean(0)[[2, 3]], "levels_beat": {o: (loss[:, i, 2] < loss[:, i, k]).mean(0)[[2, 3]] for k, o in enumerate(("clock", "formula"))}}
            print(f"  {lead:3d} min: " + "; ".join(f"{w} said {v['said'][2]:.0f}, whole {v['whole'][2]:.0f} s (less than clock {100 * v['whole_gain'][2]:.0f}%, beats clock {v['beats_clock']:.0%} formula {v['beats_formula']:.0%}), range {v['range'][2]:.0f}, under the 5% {100 * v['early'][2]:.1f}%, over the 95% {100 * v['late'][2]:.1f}%" for w, v in list(s["leads"][str(lead)].items())[: len(WAYS)]) + f"; gain at 95% {100 * s['leads'][str(lead)]['gain'][2]:.0f}%, better on {np.round(100 * s['leads'][str(lead)]['beats'])}; levels better than clock, formula on {[np.round(100 * v).tolist() for v in s['leads'][str(lead)]['levels_beat'].values()]}")
    L.use(E.MORE, "all")
    out["lognormals"] = {L.NAMES[k]: {"sections": len(v), "beyond": over(v).T} for k in range(L.K) if len(v := np.array([f["beyond"] for f in fit if f["level"] == k])) >= 10}
    for n, v in out["lognormals"].items():
        print(f"level {n}: {v['sections']} sections, outside the 1, 5, 50, 95, 99% limits {np.round(100 * v['beyond'][:, 2], 1)}")
    save("same_buses", out, __file__, days, LEFT_OUT, heavy=HEAVY, least_judged=E.LEAST_JUDGED, least_days=T.LEAST_DAYS, k=T.K, levels=E.MORE)


if __name__ == "__main__":
    main()

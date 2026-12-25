"""How good are the predictions in the extreme jams, such as that of figure 2.11 (Aluf Sade Street, 15 December, up to 7 times the free road)? In ordinary traffic no way
of predicting can do much better than the time of day, so nothing is judged there.

Only the sections that get there: at least LEAST_EXTREME buses whose half hour (the other buses of it) took at least EXTREME times the free road, on at least
T.LEAST_DAYS days. Each section by itself, learnt on one half of the days and judged on the other. The buses that are judged, for each lead:
  seen, 3.5–5 / over 5   the buses that came out in the 30 minutes before the prediction was made took so many times the free road. This is known when predicting, so
                         the comparison is fair: no way gains by always saying "slow".
  jam hours              buses in the half hours of the day in which at least JAM_HOUR of the learning days' buses were in an extreme jam, whatever was seen. Also known
                         before. Here the chance that the bus takes over EXTREME times the free road is judged too (Brier score).
  met, seen / not seen   the buses that did drive in an extreme jam, split by whether the last 30 minutes had shown at least 1.8 times the free road. Chosen by what happened, so
                         a way that always says "slow" looks good here: it says how far off the predictions were, not which way is best.
  ordinary               every ORDINARY-th bus with the last 30 minutes under 1.8 times the free road, on the same sections: here a way only has to be no worse than the time of day.
`regular`: whether the extreme jams come at the same time every day: the share of a section's half hours in an extreme jam that fall in half hours of the day in which it had one
on at least half of its days (a day's half hour counts with at least REGULAR_BUSES buses, and is in a jam when their median congestion is at least EXTREME).
Ways: the time of day only (clock); the formula of the last half hour with the 200 nearest past buses (jam_ahead.py); the same with weights fitted apart by
congestion (SPLIT); and the chain of congestion levels (road_levels.py), with the highest level over 3.5 as first tried, or with levels up to over 7 and the spread of all the
buses of each level.

LIMIT=20G bash analysis/run.sh extreme_jams
"""

from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import formula_day as F
import jam_ahead as J
import numpy as np
import polars as pl
import road_levels as L
import stretches
import tails_ahead as T
import whole as W
from departures import LEFT_OUT, ordinary_days
from provenance import save
from scipy.special import ndtr

LEADS = (0, 10, 30, 60, 120)
EXTREME, LEAST_EXTREME, JAM_HOUR, SEEN_JAM = 3.5, 60, 0.1, 1.8
LEAST_JUDGED = 100  # buses a section needs in a group, at every lead (on T.LEAST_DAYS days)
SPLIT, LEAST_SPLIT = (1.25, 1.8, 2.5, 3.5), 100
FEW, MORE = (0.9, 1.0, 1.1, 1.25, 1.5, 1.8, 2.5, 3.5), (0.9, 1.0, 1.1, 1.25, 1.5, 1.8, 2.5, 3.5, 5.0, 7.0)
CHAINS = {"levels to 3.5, single": (FEW, "bus", "single"), "levels to 3.5, any": (FEW, "bus", "any"), "levels to 7, single": (MORE, "all", "single"), "levels to 7, any": (MORE, "all", "any")}
WAYS = ["clock", "formula", "formula by congestion", *CHAINS]
GROUPS = ["seen, 3.5–5", "seen, over 5", "jam hours", "met, seen", "met, not seen", "ordinary"]
ORDINARY, REGULAR_BUSES = 5, 3
OFTEN = {"under 200": (0, 200), "200–300": (200, 300), "over 300": (300, np.inf)}  # buses a day on the section
STEP, Q, WORKERS = 60, (0.1, 0.25, 0.5, 0.75, 0.9), 4


def chance(index, x, at, k, limit):
    """The share of the k learning buses nearest to each of `at` that took over `limit`, at the same places as tails_ahead.estimates."""
    order = np.argsort(index, kind="stable")
    index, over = index[order], np.concatenate([[0.0], np.cumsum(x[order] > limit)])
    k = min(k, len(x))
    first = np.unique(np.linspace(0, len(x) - k, T.GRID).astype(int))
    middle, share = index[first + k // 2], (over[first + k] - over[first]) / k
    i = np.searchsorted(middle, at)
    low, high = np.clip(i - 1, 0, len(middle) - 1), np.clip(i, 0, len(middle) - 1)
    return share[np.where(np.abs(middle[high] - at) < np.abs(middle[low] - at), high, low)]


def of_formula(g, free):
    """q (ways, leads, buses, percentiles) and the chance of an extreme time (ways, leads, buses), for the first three ways."""
    x, lx, half, clock = g["x"], g["lx"], g["half"], g["bin"].astype(int)
    q, over = np.empty((3, len(LEADS), len(x), len(T.P))), np.empty((3, len(LEADS), len(x)))
    usual = J.usual_of(g)
    for h in (0, 1):
        learn, judge = half != h, half == h
        for i, m in enumerate(LEADS):
            c = J.known(g, m, usual[h])
            columns = np.column_stack([c["seen"], c["then"], c["usual"]])
            index, _ = J.fit(columns, lx, learn)
            split, cls = index.copy(), np.searchsorted(SPLIT, np.exp(c["seen"]) / free, side="right")
            for k in np.unique(cls):
                if ((cls == k) & learn).sum() >= LEAST_SPLIT:
                    split[cls == k] = J.fit(columns, lx, learn & (cls == k))[0][cls == k]
            for w, z in enumerate((usual[h][clock], index, split)):
                q[w, i, judge] = T.estimates(z[learn], x[learn], z[judge], T.K)
                over[w, i, judge] = chance(z[learn], x[learn], z[judge], T.K, EXTREME * free)
    return q, over


def of_chains(r, key_of, n_keys, free_of, need):
    """The same for the chains, for the buses `need` (leads, buses); and the chains' rates."""
    start, end = T.moments(r)
    first = start.min()
    element = r.select(pl.struct("key", "day").rle_id()).to_series().to_numpy()
    first_of = np.flatnonzero(np.diff(element, prepend=-1))
    which, half = key_of[first_of], r["half"].to_numpy()
    steps = int((end.max() - first) // STEP) + 2
    step_end, step_start = ((end - first) // STEP).astype(int), ((start - first) // STEP).astype(int)
    lx, now, others = (r[c].to_numpy().astype(float) for c in ("lx", "now", "others"))
    q, over, info = np.full((len(CHAINS), len(LEADS), len(lx), len(T.P)), np.nan, np.float32), np.full((len(CHAINS), len(LEADS), len(lx)), np.nan), {}
    for c, (name, (edges, spread, kind)) in enumerate(CHAINS.items()):
        L.use(edges, spread)
        for h in (0, 1):
            chain = L.learn_chain(element, step_end, step_start, key_of, lx, now, half != h, which, half[first_of] != h, n_keys, steps, kind, others)
            alpha, _ = L.forward(chain["A"], which, chain["obs"], chain["usual"][:, 0], chain["there"])
            for i, m in enumerate(LEADS):
                rows = np.flatnonzero(need[i] & (half == h))
                p = L.forecast(chain, alpha, which, element, step_start, ((start - 60 * m - first) // STEP - 1).astype(int), rows)
                mean, sd = chain["m"][key_of[rows]], chain["sd"][key_of[rows]]
                q[c, i, rows] = np.exp(L.percentiles(p, mean, sd, T.P))
                over[c, i, rows] = (p * ndtr((mean - np.log(EXTREME * free_of[key_of[rows]])[:, None]) / sd)).sum(1)
            info[name, h] = {k: chain[k] for k in ("there", "m", "sd", "buses")} | {"down": chain["down"].sum(2)}
    return q, over, info


def piece(args):
    pl.Config.set_engine_affinity("in-memory")
    days, b, shown = args
    r = J.buses(days, b, LEADS)
    r = r.filter((pl.col("now") >= EXTREME).sum().over("key") >= LEAST_EXTREME, pl.col("day").filter(pl.col("now") >= EXTREME).n_unique().over("key") >= T.LEAST_DAYS)
    if not len(r):
        return [], {}, 0
    keys, key_of = np.unique(r["key"].to_numpy(), return_inverse=True)
    free_of = np.exp(r.group_by("key").agg(pl.col("free").first()).sort("key")["free"].to_numpy())
    now, half, bins, x, day = (r[c].to_numpy() for c in ("now", "half", "bin", "x", "day"))
    seen = np.array([np.where(r[f"m{m}"].to_numpy() >= T.LEAST_BEFORE, np.exp(r[f"a{m}"].to_numpy()) / free_of[key_of], np.nan) for m in LEADS])
    # the half hours of the day with extreme jams on the learning days
    slot = key_of * 100 + bins.astype(int)
    hour = np.zeros(len(x), bool)
    for h in (0, 1):
        n, k = (np.bincount(slot[half != h], w, minlength=slot.max() + 1) for w in (None, (now[half != h] >= EXTREME).astype(float)))
        hour[half == h] = (k / np.maximum(n, 1))[slot[half == h]] >= JAM_HOUR
    known = ~np.isnan(seen)
    of = {"seen, 3.5–5": (seen >= EXTREME) & (seen < 5), "seen, over 5": seen >= 5, "jam hours": hour & known,
          "met, seen": (now >= EXTREME) & (seen >= SEEN_JAM), "met, not seen": (now >= EXTREME) & (seen < SEEN_JAM), "ordinary": (seen < SEEN_JAM) & (np.arange(len(x)) % ORDINARY == 0)}  # fmt: skip
    today = (day == days.index(F.DAY)) & np.isin(r["key"].to_numpy(), shown)
    need = np.any(list(of.values()), 0) | today
    cq, cover, info = of_chains(r, key_of, len(keys), free_of, need)
    out, day_out = [], {}
    for w, key in enumerate(keys):
        rows = np.flatnonzero(key_of == w)
        t = r[rows]
        g = {c: t[c].to_numpy() for c in ("x", "lx", "half", "bin", "start_s", *(f"{c}{m}" for c in "am" for m in LEADS))}
        q, over = of_formula(g, free_of[w])
        q, over = np.concatenate([q, cq[:, :, rows]]), np.concatenate([over, cover[:, :, rows]])
        for name, chosen in of.items():
            here = chosen[:, rows]
            for i, m in enumerate(LEADS):
                s = here[i]
                if s.sum() < LEAST_JUDGED or len(np.unique(day[rows][s])) < T.LEAST_DAYS:
                    continue
                j = W.judged(g["x"][s], q[:, i, s])
                event = g["x"][s] > EXTREME * free_of[w]
                out.append({"key": int(key), "group": name, "lead": m, "buses": int(s.sum()), "days": len(np.unique(day[rows][s])), "free": free_of[w], "per_day": len(rows) / len(np.unique(day[rows])), "loss": j["loss"], "beyond": j["beyond"], "whole": j["whole"], "under": j["under"], "range": j["range"],
                            "off": (q[:, i, s, 2] - g["x"][s]).mean(1), "actual": np.quantile(g["x"][s], W.ENDS), "over": np.maximum(g["x"][s] - q[:, i, s, 3], 0).mean(1),
                            "brier": ((over[:, i, s] - event) ** 2).mean(1), "said": over[:, i, s].mean(1), "event": event.mean()})  # fmt: skip
        if key in shown:
            on = today[rows]
            day_out[str(key)] = {"minute": (((g["start_s"][on] + 2 * 3600) % 86400) / 60), "seconds": g["x"][on], "free": free_of[w], "q": q[:, :, on]}
    cells = r.group_by("key", "day", "bin").agg(n=pl.len(), c=pl.col("now").median()).filter(pl.col("n") >= REGULAR_BUSES)
    cells = cells.with_columns(jam=pl.col("c") >= EXTREME).with_columns(often=pl.col("jam").mean().over("key", "bin"))
    regular = cells.filter("jam").group_by("key").agg(jams=pl.len(), half=(pl.col("often") >= 0.5).mean(), most=pl.col("often").max()).filter(pl.col("jams") >= T.LEAST_DAYS)
    return out, day_out, (len(keys), regular)


def summary(rows):
    """Over the sections of one group and lead: how the ways compare with the time of day only and with the formula."""
    loss, beyond, whole, under, wide = (np.array([r[k] for r in rows]) for k in ("loss", "beyond", "whole", "under", "range"))  # sections, ways, (percentiles)
    over = lambda v: np.quantile(v, Q, axis=0)
    out = {"sections": len(rows), "buses": sum(r["buses"] for r in rows), "actual": over([r["actual"] for r in rows]).T, "ways": {}}
    clock, formula = loss[:, :1], loss[:, WAYS.index("formula")][:, None]
    for i, way in enumerate(WAYS):
        out["ways"][way] = {
            "miss": over(2 * loss[:, i, 2]), "gain": over(1 - loss[:, i] / clock[:, 0]).T, "beyond": over(beyond[:, i]).T, "beats_clock": (loss[:, i] < clock[:, 0]).mean(0),
            "beats_formula": (loss[:, i] < formula[:, 0]).mean(0), "of_formula": over(loss[:, i] / formula[:, 0] - 1).T,
            "whole": over(whole[:, i]), "whole_gain": over(1 - whole[:, i] / whole[:, 0]), "whole_beats_clock": (whole[:, i] < whole[:, 0]).mean(), "whole_beats_formula": (whole[:, i] < whole[:, 1]).mean(),
            "under": over(under[:, i]).T, "range": over(wide[:, i]),
        }  # fmt: skip
    per_day = np.array([r["per_day"] for r in rows])
    out["by_buses"] = {n: {"sections": int(k.sum()), "beats_formula": {way: (loss[k, i] < formula[k, 0]).mean(0) for i, way in enumerate(WAYS)}, "whole_beats_formula": {way: (whole[k, i] < whole[k, 1]).mean() for i, way in enumerate(WAYS)}} for n, (a, b) in OFTEN.items() if (k := (per_day >= a) & (per_day < b)).sum() >= 10}
    return out


def main():
    days = ordinary_days()
    stretches.ensure(days)
    shown = np.array(F.stretch()[0])
    with ProcessPoolExecutor(WORKERS, mp_context=get_context("spawn")) as pool:
        parts = list(pool.map(piece, [(days, b, shown) for b in stretches.pieces(16)], chunksize=1))
    rows = [r for p in parts for r in p[0]]
    regular = pl.concat([p[2][1] for p in parts if p[2]])
    out = {"ways": WAYS, "leads": LEADS, "percentiles": W.ENDS, "fine": W.FINE, "sections": sum(p[2][0] for p in parts if p[2]), "groups": {}, "shown": [int(k) for k in shown],
           "examples": [r for r in rows if r["key"] in shown[1:]], "regular": {"sections": len(regular), "half": np.quantile(regular["half"].to_numpy(), Q), "none": float((regular["half"] == 0).mean()),
           "most": np.quantile(regular["most"].to_numpy(), Q), "mostly": float((regular["half"] >= 0.5).mean()), "all": float((regular["half"] * regular["jams"]).sum() / regular["jams"].sum())}}  # fmt: skip
    print("regular", out["regular"])
    for g in GROUPS:
        out["groups"][g] = {}
        for m in LEADS:
            some = [r for r in rows if r["group"] == g and r["lead"] == m]
            if len(some) < 10:
                continue
            s = out["groups"][g][str(m)] = summary(some)
            print(f"\n{g}, {m} min ahead: {s['sections']} sections, {s['buses']:,} buses")
            for w, v in s["ways"].items():
                print(f"  {w:24s} whole {v['whole'][2]:4.0f} s, less than clock {100 * v['whole_gain'][2]:.1f}% (worst tenth {100 * v['whole_gain'][0]:.1f}), beats clock {v['whole_beats_clock']:.0%} formula {v['whole_beats_formula']:.0%}, range {v['range'][2]:.0f}; gain at 5, 50, 95% {np.round(100 * v['gain'][[1, 2, 3], 2], 1)}, at 95% worst tenth {100 * v['gain'][3, 0]:.1f}; over 95% {100 * v['beyond'][3, 2]:.1f}; beats clock {np.round(100 * v['beats_clock'][[2, 3]])} formula {np.round(100 * v['beats_formula'][[2, 3]])}")
    save("extreme_jams", out, __file__, days, LEFT_OUT, extreme=EXTREME, least_extreme=LEAST_EXTREME, jam_hour=JAM_HOUR, least_judged=LEAST_JUDGED, least_days=T.LEAST_DAYS, k=T.K, levels=MORE, first_levels=FEW, ordinary=ORDINARY)


if __name__ == "__main__":
    main()

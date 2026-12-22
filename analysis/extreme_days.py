"""The predictions of extreme_jams.py bus by bus, on days with an extreme jam: what each way said for every bus of the day, next to what the bus took.

Which days and sections:
  the day of figure 2.11 (15 December) on sections 2 and 3 of its stretch on Aluf Sade Street, the two that jammed;
  OTHER_DAYS other days of section 2: those with the most buses in a jam of at least HEAVY times the free road;
  RANDOM sections drawn at random (SEED) from all those that had at least LEAST_EXTREME buses in such a jam on at least T.LEAST_DAYS days; of each, the day with the most such buses.
A day is always predicted from the other half of the days.

LIMIT=8G bash analysis/run.sh extreme_days
"""

from datetime import datetime
from zoneinfo import ZoneInfo

import extreme_jams as E
import formula_day as F
import jam_ahead as J
import numpy as np
import polars as pl
import stretches
import tails_ahead as T
from departures import LEFT_OUT, ordinary_days
from provenance import save

SHOWN_WAYS, SHOWN_LEADS = ("clock", "formula", "levels to 3.5, any", "levels to 7, any"), (10, 30, 60)  # what is saved, with the percentiles 5, 50 and 95
HEAVY, OTHER_DAYS, RANDOM, SEED = 5.0, 4, 5, 1


def candidates(days):
    """The sections with enough buses in heavy jams, with the group of the cache each is in."""
    out = []
    for b in stretches.pieces(16):
        r = stretches.prepare(stretches.read(1, days, b, ["ride", "bin", "start_s", "t"]), len(days)).filter(pl.col("now") >= HEAVY).group_by("key").agg(n=pl.len(), days=pl.col("day").n_unique()).collect()
        out.append(r.filter(pl.col("n") >= E.LEAST_EXTREME, pl.col("days") >= T.LEAST_DAYS))
    return np.sort(pl.concat(out)["key"].to_numpy())


def main():
    days = ordinary_days()
    stretches.ensure(days)
    shown, buckets = F.stretch()
    every = candidates(days)
    drawn = np.random.default_rng(SEED).choice(np.setdiff1d(every, shown), RANDOM, replace=False)
    s = stretches.sections().unique("section_id")
    code = dict(zip(s["section_id"].to_list(), s["from_code"].to_list()))
    buckets = sorted({*buckets, *(code[k] % stretches.BUCKETS for k in drawn)})
    keep = [int(k) for k in (*shown, *drawn)]
    r = pl.concat([J.buses(days, [b], E.LEADS).filter(pl.col("key").is_in(keep)) for b in buckets]).sort("key", "day", "start_s", "ride")
    keys, key_of = np.unique(r["key"].to_numpy(), return_inverse=True)
    free_of = np.exp(r.group_by("key").agg(pl.col("free").first()).sort("key")["free"].to_numpy())
    heavy = r.filter(pl.col("now") >= HEAVY).group_by("key", "day").len().sort("key", "len", "day", descending=[False, True, False])
    worst = lambda k: heavy.filter(pl.col("key") == k)["day"].to_list()
    the_day = days.index(F.DAY)
    cases = [("the day", shown[1], the_day), ("the day", shown[2], the_day), *(("other days", shown[1], d) for d in [d for d in worst(shown[1]) if d != the_day][:OTHER_DAYS]), *(("random", k, worst(k)[0]) for k in drawn)]
    key, day = r["key"].to_numpy(), r["day"].to_numpy()
    need = np.zeros(len(r), bool)
    for _, k, d in cases:
        need |= (key == k) & (day == d)
    cq, _, _ = E.of_chains(r, key_of, len(keys), free_of, np.repeat(need[None], len(E.LEADS), 0))
    names = stretches.stretch_names(1, keep)
    w_at, m_at, p_at = [E.WAYS.index(w) for w in SHOWN_WAYS], [E.LEADS.index(m) for m in SHOWN_LEADS], [1, 2, 3]
    out = {"ways": SHOWN_WAYS, "leads": SHOWN_LEADS, "percentiles": T.P[p_at], "candidates": len(every), "cases": []}
    for kind, k, d in cases:
        w = int(np.searchsorted(keys, k))
        rows = np.flatnonzero(key_of == w)
        t = r[rows]
        g = {c: t[c].to_numpy() for c in ("x", "lx", "half", "bin", "start_s", *(f"{c}{m}" for c in "am" for m in E.LEADS))}
        q = np.concatenate([E.of_formula(g, free_of[w])[0], cq[:, :, rows]])
        on = np.flatnonzero(day[rows] == d)
        shift = ZoneInfo("Asia/Jerusalem").utcoffset(datetime(days[d].year, days[d].month, days[d].day, 12)).total_seconds()
        hour = ((g["start_s"][on] + shift) % 86400) / 3600
        seen = np.array([np.exp(g[f"a{m}"][on]) / free_of[w] for m in E.LEADS])
        out["cases"].append({"kind": kind, "key": int(k), "stops": list(names[int(k)]), "code": int(code[k]), "day": str(days[d]), "free": free_of[w], "hour": np.round(hour, 4), "seconds": np.round(g["x"][on], 1), "seen": np.round(seen[m_at], 3), "q": np.round(q[np.ix_(w_at, m_at, on, p_at)], 1)})
        jam = seen[1] >= E.EXTREME
        print(kind, k, days[d], f"free {free_of[w]:.0f} s, {len(on)} buses, {jam.sum()} with a jam seen 10 min ahead: median of buses {np.median(g['x'][on][jam]) / 60 if jam.any() else np.nan:.1f} min; " + "; ".join(f"{n} {np.median(q[i, 1, on][jam, 2]) / 60 if jam.any() else np.nan:.1f} ({np.mean(g['x'][on][jam] > q[i, 1, on][jam, 3]) if jam.any() else np.nan:.0%} over the 95%)" for i, n in enumerate(E.WAYS)))
    save("extreme_days", out, __file__, days, LEFT_OUT, heavy=HEAVY, extreme=E.EXTREME, least_extreme=E.LEAST_EXTREME, least_days=T.LEAST_DAYS, other_days=OTHER_DAYS, random=RANDOM, seed=SEED)


if __name__ == "__main__":
    main()

"""How long in advance do the buses on a section say more than the usual time at that time of day, and how much of the uncertainty do they take away?

Each section by itself, in seconds. A bus starts the section now; what do we know about its time if we had to say it `lead` minutes ago? The road was then as
the buses showed that came to the end of the section in the 30 minutes before that moment (seen). Everything is as in tails_ahead.py: the same buses, learnt on
the other half of the days, the distribution being the K past buses with the nearest value of one number, a line fitted on the learning days in
  what was seen, what is usual for the section at that earlier time, and what is usual at the time of the bus.
A bus with nothing seen gets the usual of the earlier time, so it adds nothing. `clock` knows only what is usual at the time of the bus; `known` knows the congestion
of the bus's own half hour, from its other buses, which nobody can know before: about the best a congestion could do.

The buses are split by what was seen at that lead (at least LEAST_BEFORE buses), so by something known then: by its congestion (`seen`) and by how it compared with the usual
of that time (`unusual`). At another lead these are other buses, so every way is compared with the clock on the same buses. A section counts in a class only if
it has enough buses there at every lead, so that a line does not change because its sections do.
  loss      the quantile loss at each percentile as a part of the clock's
  range     how many seconds wide the range from the 5th to the 95th percentile has to be for these buses, once both ends are moved to where 5% are beyond them:
            what we do not know about the bus. Without that, a range too narrow to be true would count as knowledge
  given     where the typical bus is given each percentile, and `actual` where the buses of the class really have it
  middle    how far the bus is from the median given for it, on the mean, in seconds

LIMIT=12G bash analysis/run.sh lead_time
"""

from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import numpy as np
import polars as pl
import stretches
import tails_ahead as T
from departures import LEFT_OUT, ordinary_days
from provenance import save

LEADS, WINDOW = (0, 10, 20, 30, 45, 60, 90, 120, 180), 30
WAYS = ["clock", "known", *(f"lead {m}" for m in LEADS)]
SEEN = {"under 1.25": (0, 1.25), "1.25–1.8": (1.25, 1.8), "1.8–2.5": (1.8, 2.5), "over 2.5": (2.5, np.inf)}
UNUSUAL = {"under 0.8": (0, 0.8), "0.8–1.25": (0.8, 1.25), "1.25–1.6": (1.25, 1.6), "over 1.6": (1.6, np.inf)}
Q, WORKERS = (0.1, 0.25, 0.5, 0.75, 0.9), 6


def one_section(g):
    """The percentiles of every bus per way, and what was seen at every lead, over the free road and over the usual of that time."""
    x, half, clock = g["x"], g["half"], g["bin"].astype(int)
    q, unusual = np.empty((len(WAYS), len(x), len(T.P))), np.empty((len(LEADS), len(x)))
    then = [np.clip(clock + np.floor((g["start_s"] % 1800 - 60 * (m + WINDOW / 2)) / 1800).astype(int), 0, None) for m in LEADS]  # the half hour of the day in the middle of the window
    for h in (0, 1):
        learn, judge = half != h, half == h
        n = np.bincount(clock[learn], minlength=clock.max() + 1)
        usual = np.where(n > 0, np.bincount(clock[learn], g["lx"][learn], minlength=clock.max() + 1) / np.maximum(n, 1), g["lx"][learn].mean())
        index = {"clock": usual[clock], "known": g["others"]}
        for i, m in enumerate(LEADS):
            seen = np.where(np.isnan(g[f"a{m}"]), usual[then[i]], g[f"a{m}"])
            unusual[i, judge] = np.exp(seen - usual[then[i]])[judge]
            a = np.column_stack([np.ones(len(x)), seen, usual[then[i]], usual[clock]])
            index[f"lead {m}"] = a @ np.linalg.lstsq(a[learn], g["lx"][learn], rcond=None)[0]
        for i, way in enumerate(WAYS):
            q[i, judge] = T.estimates(index[way][learn], x[learn], index[way][judge], T.K)
    return q, unusual


def piece(args):
    pl.Config.set_engine_affinity("in-memory")
    r, _ = T.buses_of(*args, leads=LEADS)
    out = []
    for (key,), t in r.group_by("key", maintain_order=True):
        g = {c: t[c].to_numpy() for c in ("x", "lx", "half", "bin", "others", "day", "start_s", *(f"{c}{m}" for c in "am" for m in LEADS))}
        q, unusual = one_section(g)
        for kind, classes in (("all", {"all": None}), ("seen", SEEN), ("unusual", UNUSUAL)):
            for name, limits in classes.items():
                per_lead = []
                for i, m in enumerate(LEADS):
                    v = np.exp(g[f"a{m}"]) / np.exp(t["free"][0]) if kind == "seen" else unusual[i]
                    some = np.ones(len(v), bool) if limits is None else (g[f"m{m}"] >= T.LEAST_BEFORE) & (v >= limits[0]) & (v < limits[1])
                    if some.sum() < T.LEAST_CLASS or len(np.unique(g["day"][some])) < T.LEAST_DAYS:
                        break
                    j = T.judged(g["x"][some], q[[0, 1, 2 + i]][:, some])
                    per_lead.append({"buses": some.sum(), "loss": j["loss"], "range": j["away"][:, 1] + j["away"][:, 3] + j["shift"][:, 3] - j["shift"][:, 1], "beyond": j["beyond"],
                                     "given": np.median(q[[0, 1, 2 + i]][:, some], 1), "actual": np.quantile(g["x"][some], T.P, method="weibull")})  # fmt: skip
                if len(per_lead) == len(LEADS):
                    out.append((kind, name, key, {k: np.array([p[k] for p in per_lead]) for k in per_lead[0]}))
    return out


def summary(rows):
    """Per lead: quantiles over sections. Ways in the order clock, known, seen."""
    at = lambda k: np.array([r[k] for r in rows])
    over = lambda v: np.moveaxis(np.quantile(v, Q, axis=0), 0, -1)
    loss, wide = at("loss"), at("range")
    return {"sections": len(rows), "buses": at("buses").sum(0), "range": over(wide), "middle": over(2 * loss[..., 2]), "beyond": over(at("beyond")), "given": over(at("given")), "actual": over(at("actual")),
            "loss_seen": over(loss[:, :, 2] / loss[:, :, 0]), "loss_known": over(loss[:, :, 1] / loss[:, :, 0]), "better": (loss[:, :, 2] < loss[:, :, 0]).mean(0),
            "narrower": over(wide[:, :, 0] - wide[:, :, 2]), "narrower_part": over(1 - wide[:, :, 2] / wide[:, :, 0]), "narrower_known": over(wide[:, :, 0] - wide[:, :, 1]),
            "closer": over(2 * (loss[:, :, 0, 2] - loss[:, :, 2, 2])), "closer_known": over(2 * (loss[:, :, 0, 2] - loss[:, :, 1, 2]))}  # fmt: skip


def main():
    days = ordinary_days()
    stretches.ensure(days)
    with ProcessPoolExecutor(WORKERS, mp_context=get_context("spawn")) as pool:
        found = [r for part in pool.map(piece, [(days, b) for b in stretches.pieces(16)]) for r in part]
    out = {"leads": LEADS, "percentiles": T.P, "ways": ["clock", "known", "seen"]}
    for kind, classes in (("all", ["all"]), ("seen", SEEN), ("unusual", UNUSUAL)):
        out[kind] = {}
        for name in classes:
            rows = [r[3] for r in found if r[:2] == (kind, name)]
            if len(rows) < 20:
                print(f"\n{kind} {name}: only {len(rows)} sections")
                continue
            s = out[kind][name] = summary(rows)
            print(f"\n{kind} {name}: {s['sections']:,} sections. Per lead: gain in % on the clock at 5, 50, 95, 99% | known | better at 95% on | range clock, known, seen (s) | narrower | middle | middle, slowest 5% begin: clock, seen, actual")
            for i, m in enumerate(LEADS):
                g = lambda k: np.round(100 * (1 - s[k][i][[1, 2, 3, 4], 2]), 1)
                print(f"  {m:4d} min {s['buses'][i]:>10,}  {g('loss_seen')}  {g('loss_known')}  {100 * s['better'][i][3]:.0f}%  {np.round(s['range'][i][:, 2])}  {s['narrower'][i][2]:.1f} s {100 * s['narrower_part'][i][2]:.1f}%  {np.round(s['middle'][i][:, 2], 1)}  {np.round([*s['given'][i][[0, 2], 2, 2], s['actual'][i][2, 2]])} {np.round([*s['given'][i][[0, 2], 3, 2], s['actual'][i][3, 2]])}  beyond95 {np.round(100 * s['beyond'][i][:, 3, 2], 1)}")
    save("lead_time", out, __file__, days, LEFT_OUT, window=WINDOW, least_before=T.LEAST_BEFORE, k=T.K, least_class=T.LEAST_CLASS, least_days=T.LEAST_DAYS, seen=SEEN, unusual=UNUSUAL)


if __name__ == "__main__":
    main()

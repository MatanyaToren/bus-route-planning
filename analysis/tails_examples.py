"""The whole distribution of the travel times on single sections, next to the lognormals the buses of the last 30 minutes give, and the same check on every section.

The buses, the congestion of the last 30 minutes and the two families are those of tails_ahead.py (`last 30`, one and two lognormals), learnt for each section
by itself on the other half of its days.

`examples`: single sections, each at LEVELS, narrow ranges of the congestion of the last 30 minutes. Not picked by eye: of all sections with at least LEAST buses at every
level, those at PICK of the ranking by the error of two lognormals at the slowest 5% after the heaviest jam (a good one, the middle one, a bad one). For each level: the
actual times, sorted, whether they have evenly spaced peaks (`spacing`), and the share of buses the families put under each time of a grid, the mean over the buses of the level.
`ends`: for all sections, by the classes of tails_ahead: the share of buses beyond the point where a family puts the fastest (`early`) and the slowest (`late`) SHARES;
quantiles Q over sections. Right is the share itself.

LIMIT=12G bash analysis/run.sh tails_examples
"""

from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import numpy as np
import polars as pl
import stretches
import tails_ahead as T
from departures import LEFT_OUT, ordinary_days
from provenance import save
from scipy.ndimage import gaussian_filter1d

HOWS = ("lognormal", "two lognormals")
LEVELS = {"0.85–0.95": (0.85, 0.95), "1.2–1.4": (1.2, 1.4), "1.8–2.2": (1.8, 2.2), "2.7–3.3": (2.7, 3.3)}
LEAST, PICK = 200, {"good": 0.25, "middle": 0.5, "bad": 0.9}
SHARES = np.array([0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.5])
GRID, Q, WORKERS = 400, (0.1, 0.25, 0.5, 0.75, 0.9), 4


def by_halves(g, how, times):
    """share_under for every bus of the section, learnt on the other half of the days. `times`: a row a bus, or one row for all."""
    x = g["b30"]
    out = np.empty((len(x), np.shape(times)[-1]))
    for h in (0, 1):
        judge = g["half"] == h
        out[judge] = T.share_under(x[~judge], g["lx"][~judge], x[judge], how, times[judge] if len(times) == len(x) else times)
    return out


def spacing(x):
    """Do the times x (seconds) have peaks at an even distance? The distance (50 to 200 s) at which their histogram, without its broad shape, is most like itself, and how alike (1 is the same)."""
    h = np.histogram(x, np.arange(0, x.max() + 2, 2))[0].astype(float)
    d = gaussian_filter1d(h, 4) - gaussian_filter1d(h, 25)
    alike = np.correlate(d, d, "full")[len(d) - 1 :]
    lags = np.arange(len(d)) * 2
    some = (lags >= 50) & (lags <= 200)
    i = np.argmax(alike[some])
    return {"seconds": lags[some][i], "alike": alike[some][i] / alike[0]}


def piece(args):
    pl.Config.set_engine_affinity("in-memory")
    r, _ = T.buses_of(*args)
    ends, examples = [], []
    for (key,), t in r.group_by("key", maintain_order=True):
        g = {c: t[c].to_numpy() for c in ("x", "lx", "half", "day", "b30", "c")}
        free = float(np.exp(t["free"][0]))
        rank = {how: by_halves(g, how, g["x"][:, None])[:, 0] for how in HOWS}  # where each bus falls in the distribution given for it
        for c in range(len(T.NAMES)):
            some = g["c"] == c
            if some.sum() >= T.LEAST_CLASS and len(np.unique(g["day"][some])) >= T.LEAST_DAYS:
                ends.append({"class": c, **{how: [[(u[some] < p).mean() for p in SHARES], [(u[some] > 1 - p).mean() for p in SHARES]] for how, u in rank.items()}})
        last = np.exp(g["b30"]) / free
        at = {name: (last >= a) & (last < z) for name, (a, z) in LEVELS.items()}
        if min(s.sum() for s in at.values()) < LEAST:
            continue
        one = {"key": key, "free": free, "levels": {}}
        for name, some in at.items():
            x = np.sort(g["x"][some])
            times = np.linspace(0.3 * free, 1.6 * x[-1], GRID)
            one["levels"][name] = {"times": np.round(x, 1), "days": len(np.unique(g["day"][some])), "spacing": spacing(x), "grid": times, **{how: by_halves(g, how, times[None])[some].mean(0) for how in HOWS}}
        v = one["levels"][list(LEVELS)[-1]]
        one["off"] = abs(np.quantile(v["times"], 0.95, method="weibull") - np.interp(0.95, v["two lognormals"], v["grid"]))
        examples.append(one)
    return ends, examples


def main():
    days = ordinary_days()
    stretches.ensure(days)
    with ProcessPoolExecutor(WORKERS, mp_context=get_context("spawn")) as pool:
        found = list(pool.map(piece, [(days, b) for b in stretches.pieces(16)]))
    ends, examples = [e for a, _ in found for e in a], sorted((e for _, b in found for e in b), key=lambda e: (e["off"], e["key"]))
    out = {"shares": SHARES, "ends": {}, "could_be_shown": len(examples), "examples": {}}
    for c, name in enumerate(T.NAMES):
        some = [e for e in ends if e["class"] == c]
        out["ends"][name] = {"sections": len(some), **{how: dict(zip(("early", "late"), np.quantile([e[how] for e in some], Q, axis=0).transpose(1, 2, 0))) for how in HOWS}}
        print(f"{name}: {len(some):,} sections", *(f"\n  {how:15s} {end:5s} {np.round(100 * out['ends'][name][how][end][:, 2], 1)}" for how in HOWS for end in ("early", "late")))
    names = stretches.stretch_names(1, [e["key"] for e in examples])
    for kind, p in PICK.items():
        e = examples[round(p * (len(examples) - 1))]
        out["examples"][kind] = {**e, "name": names[e["key"]]}
        print(kind, e["key"], names[e["key"]], f"free {e['free']:.0f} s, off {e['off']:.0f} s", {n: (len(v["times"]), v["days"]) for n, v in e["levels"].items()})
    print(f"{len(examples)} sections have {LEAST} buses at every level")
    save("tails_examples", out, __file__, days, LEFT_OUT, least_before=T.LEAST_BEFORE, levels=LEVELS, least=LEAST, pick=PICK, least_class=T.LEAST_CLASS, least_days=T.LEAST_DAYS)


if __name__ == "__main__":
    main()

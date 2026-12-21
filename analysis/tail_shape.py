"""How heavy is the slow end of a bus's travel time on a section? Is it a power law, or heavier, as a log-Pareto or a log Student distribution would have it?

Each section by itself, at each level of congestion (stretches.prepare, `state`, as in families.py). Of its buses we take the slowest TOP and look at how far they are beyond the point where
the slowest TOP begin, in the log of the travel time. Whatever the distribution, such excesses follow nearly a generalised Pareto distribution, and its shape says which kind of end it is:
  under 0   lighter than any power law: the lognormal is of this kind
  0         a power law: Pareto, log-logistic, Burr, log-Laplace
  over 0    heavier than any power law: log-Pareto, log Student (1 over its degrees of freedom), log-Cauchy
The shape is found from the first two L-moments of the excesses, 2 - l1 / l2, which stays steady with few buses.
`normal`: the same for as many made-up buses from one lognormal, section by section, so that what the estimate itself does with few buses is in it. `power`: from a power law.
`within`: the same for each bus against the other buses of its half hour, so that a class of many depths of jam can't make the end look heavy.
`seconds`: the shape of the excesses in seconds, not logs (0 is an exponential end, over 0 a power law).
Only the slowest TOP of a section with at least LEAST buses at the level. Times over CAP times the median are cut there (stretches.with_others) and `cut` is the share of them.

LIMIT=12G bash analysis/run.sh tail_shape
"""

from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import numpy as np
import polars as pl
import stretches
from departures import CAP, LEFT_OUT, ordinary_days
from provenance import save

TOPS, LEAST, REPEATS = (0.1, 0.05), 500, 20
Q, WORKERS = (0.1, 0.25, 0.5, 0.75, 0.9), 6


def shape(x, top):
    """The generalised Pareto shape of the excesses of the largest `top` of x (along the last axis)."""
    x = np.sort(x, axis=-1)
    n = round(top * x.shape[-1])
    over = x[..., -n:] - x[..., [-n - 1]]
    l1 = over.mean(-1)
    l2 = 2 * (over * (np.arange(n) / (n - 1))).mean(-1) - l1
    return 2 - l1 / l2


def piece(args):
    days, b = args
    pl.Config.set_engine_affinity("in-memory")
    r = stretches.prepare(stretches.read(1, days, b, ["bin", "t"]), len(days)).filter(pl.col("now").is_not_null()).select("key", "day", "state", "x", "lx", "others").collect()
    r = r.filter(pl.len().over("key", "state") >= LEAST, pl.col("day").n_unique().over("key", "state") >= 10).sort("key", "state", "day", "x")
    out = []
    for (key, state), g in r.group_by("key", "state", maintain_order=True):
        lx, x = g["lx"].to_numpy(), g["x"].to_numpy()
        rng = np.random.default_rng([key, state])
        # Times are whole seconds; spread each over its second, so that equal times do not count as a shape.
        lx = lx + rng.uniform(-0.5, 0.5, len(x)) / x
        made = rng.standard_normal((REPEATS, len(x))) * lx.std() + lx.mean()
        for top in TOPS:
            power = rng.exponential(size=(REPEATS, len(x)))
            out.append({"key": key, "state": state, "top": top, "buses": len(x), "log": shape(lx, top), "within": shape(lx - g["others"].to_numpy(), top), "seconds": shape(np.exp(lx), top), "normal": shape(made, top), "normal_seconds": shape(np.exp(made), top), "power": shape(power, top), "cut": float((x >= CAP * np.median(x)).mean())})
    return out


def main():
    days = ordinary_days()
    stretches.ensure(days)
    with ProcessPoolExecutor(WORKERS, mp_context=get_context("spawn")) as pool:
        rows = [r for part in pool.map(piece, [(days, b) for b in stretches.pieces(16)]) for r in part]
    out = {}
    for top in TOPS:
        here = out[f"{top:g}"] = {}
        for s, name in enumerate(stretches.STATE_NAMES):
            some = [r for r in rows if r["state"] == s and r["top"] == top]
            if len(some) < 20:
                continue
            at = lambda k: np.array([r[k] for r in some])
            here[name] = {"sections": len(some), "buses": np.quantile(at("buses"), Q), "cut": at("cut").mean(), **{k: np.quantile(at(k), Q) for k in ("log", "within", "seconds", "normal", "normal_seconds", "power")}, "over_power": {k: float((at(k) > 0).mean()) for k in ("log", "within", "normal", "power")}}
            v = here[name]
            print(f"top {top:.0%} {name}: {len(some):,} sections, {v['buses'][2]:.0f} buses, cut {v['cut']:.2%}; over 0: { {k: f'{x:.0%}' for k, x in v['over_power'].items()} }")
            for k in ("log", "within", "normal", "power", "seconds", "normal_seconds"):
                print(f"    {k:15s} {np.round(v[k], 2)}")
    save("tail_shape", out, __file__, days, LEFT_OUT, cap=CAP, tops=TOPS, least=LEAST, repeats=REPEATS)


if __name__ == "__main__":
    main()

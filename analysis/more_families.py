"""Would another family do better than two lognormals in a heavy jam: one with a heavier slow end, or one built from how a bus is held up?

The fitting and the judging are those of families.py (fitted by greatest likelihood on every other day, judged on the days between), with NEW added to its families. In
families.py few sections are jammed enough, so here all sections are taken that have enough buses over 2.5, and up to SOME random ones at 1.8–2.5 and under 1.1.
Heavier slow ends:
  lognormal with a Pareto end        a lognormal times a Pareto: beyond its bulk, a power law
  lognormal with a log-Pareto end    a lognormal up to the slowest 10% of the learning days, then a generalised Pareto in the log with a shape over 0: heavier than any power law
  lognormal with a fitted end        the same with the shape free, also under 0, which is lighter than a power law
  log-Laplace                        a power law on both sides
Lighter ones:
  generalised gamma                  holds the gamma, the Weibull and, as a limit, the lognormal
  two gammas                         as two lognormals, but each group with the lighter end of a gamma
From how a bus is held up:
  driving and one long wait          a normal driving time and an exponential wait
  driving and rounds of a light      a lognormal driving time and a whole number of rounds of one length (40 to 200 s), negative binomial in number

LIMIT=14G bash analysis/run.sh more_families
"""

from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import families as F
import numpy as np
import stretches
from departures import CAP, LEFT_OUT, ordinary_days
from provenance import save
from scipy import special

SOME, JAMMED, WORKERS = 600, 5, 10
E, ROUNDS, SHORT, LONG = np.exp, np.arange(12), 40, 200
now = {"unit": 100.0, "from": 1.5}  # of the section being fitted: seconds in its middle time, and where its slowest 10% begin


def _general(t, p):
    c, k, u = E(p[0]), E(p[1]), np.log(t) - p[2]
    return E(np.log(c) - np.log(t) + k * c * u - E(np.minimum(c * u, 50)) - special.gammaln(k))


def _held(x, m, s, a):
    """A normal and an exponential of rate a added: the density at x."""
    return E(np.log(a) + a * (m - x) + (a * s) ** 2 / 2 + special.log_ndtr((x - m) / s - a * s))


def _end(t, p, xi):
    m, s, size, u = p[0], E(p[1]), E(p[2]), np.log(now["from"])
    z = np.log(t)
    body = 0.9 * F._lognormal(t, m, s) / max(special.ndtr((u - m) / s), 1e-9)
    over = np.maximum(1 + xi * np.maximum(z - u, 0) / size, 0)
    with np.errstate(all="ignore"):
        end = 0.1 / size * np.where(over > 0, over ** (-1 / xi - 1), 0) / t
    return np.where(z <= u, body, end)


def _laplace(t, p):
    z, a, b = np.log(t) - p[0], E(p[1]), E(p[2])
    return a * b / (a + b) * E(np.where(z < 0, a * z, -b * z)) / t


def _gammas(t, p):
    one = lambda middle, k: E(k * np.log(k * t / middle) - np.log(t) - k * t / middle - special.gammaln(k))
    k1, k2 = 400 * special.expit(p[1]), 400 * special.expit(p[3])  # not narrower than 5%, as two lognormals
    return special.expit(p[4]) * one(E(p[0]), k1) + special.expit(-p[4]) * one(E(p[0] + E(p[2])), k2)


_round = lambda p: (SHORT + (LONG - SHORT) * special.expit(p[2])) / now["unit"]


def _rounds(t, p):
    r, mean = E(np.clip(p[4], -3, 5)), E(np.clip(p[3], -5, 2.5))
    share = E(special.gammaln(ROUNDS + r) - special.gammaln(r) - special.gammaln(ROUNDS + 1) + r * np.log(r / (r + mean)) + ROUNDS * np.log(mean / (r + mean)))
    left = t[:, None] - ROUNDS * _round(p)
    return (share * np.where(left > 0, F._lognormal(np.maximum(left, 1e-9), p[0], 0.05 + E(p[1])), 0)).sum(1) / share.sum()


_free = lambda q: 0.02 + 0.98 * np.tanh(q) if q > 0 else -0.02 + 0.98 * np.tanh(q)
NEW = {
    "lognormal with a Pareto end": (lambda t, p: _held(np.log(t), p[0], E(p[1]), E(min(p[2], 4))) / t, [[-0.2, -1.4, 1.2], [0, -1.2, 2.5]], {"middle of the bulk": lambda p: E(p[0]), "spread of the log": lambda p: E(p[1]), "power": lambda p: E(min(p[2], 4))}),
    "lognormal with a log-Pareto end": (lambda t, p: _end(t, p, 0.02 + E(np.minimum(p[3], 1))), [[0, -1.2, -1.5, -2]], {"middle": lambda p: E(p[0]), "spread of the log": lambda p: E(p[1]), "size of the end": lambda p: E(p[2]), "shape of the end": lambda p: 0.02 + E(min(p[3], 1))}),
    "lognormal with a fitted end": (lambda t, p: _end(t, p, _free(p[3])), [[0, -1.2, -1.5, -0.2], [0, -1.2, -1.5, 0.1]], {"middle": lambda p: E(p[0]), "spread of the log": lambda p: E(p[1]), "size of the end": lambda p: E(p[2]), "shape of the end": lambda p: _free(p[3])}),
    "log-Laplace": (_laplace, [[0, 1.2, 1.2]], {"middle": lambda p: E(p[0]), "power of the fast end": lambda p: E(p[1]), "power of the slow end": lambda p: E(p[2])}),
    "generalised gamma": (_general, [[0.5, 1, -0.5], [0, 2, -2]], {"power": lambda p: E(p[0]), "shape": lambda p: E(p[1]), "scale": lambda p: E(p[2])}),
    "two gammas": (_gammas, [[-0.1, -2.3, -0.9, -3, 1], [-0.18, -2.5, -1, -2.3, 0], [-0.4, -3, -0.4, -3, -0.5]], {"first mean": lambda p: E(p[0]), "first shape": lambda p: 400 * special.expit(p[1]), "second over first": lambda p: E(E(p[2])), "second shape": lambda p: 400 * special.expit(p[3]), "share of the first": lambda p: special.expit(p[4])}),
    "driving and one long wait": (lambda t, p: _held(t, p[0], E(p[1]), E(np.clip(p[2], -3, 4))), [[0.7, -1.8, 1.2], [0.5, -1.5, 0.5]], {"driving": lambda p: p[0], "spread of driving": lambda p: E(p[1]), "mean wait": lambda p: E(-np.clip(p[2], -3, 4))}),
    "driving and rounds of a light": (_rounds, [[-0.4, -1.2, q, -0.3, 0.5] for q in (-1.5, -0.4, 0.5)], {"driving": lambda p: E(p[0]), "spread of driving": lambda p: 0.05 + E(p[1]), "round, seconds": lambda p: _round(p) * now["unit"], "mean number of rounds": lambda p: E(np.clip(p[3], -5, 2.5))}),
}  # fmt: skip
F.FAMILIES.update(NEW)


def judge(task):
    now["unit"] = float(np.median(task[0]))
    now["from"] = float(np.quantile(np.clip(task[0] / now["unit"], 1 / CAP, CAP), 0.9))
    return F.judge(task)


def known():
    """Made-up times from three of the new families: are they told from the others?"""
    rng, out = np.random.default_rng(0), {}
    made = {
        "lognormal with a Pareto end": lambda n: E(rng.normal(4.4, 0.2, n) + rng.exponential(1 / 3, n)), "driving and one long wait": lambda n: rng.normal(80, 10, n) + rng.exponential(60, n),
        "driving and rounds of a light": lambda n: rng.lognormal(4.3, 0.25, n) + 120 * rng.poisson(1.2, n),
    }  # fmt: skip
    tasks = [(np.round(draw(1500)).astype(float), np.round(draw(4000)).astype(float), {}) for draw in made.values()]
    for name, task in zip(made, tasks):
        f = judge(task)["families"]
        order = sorted((n for n in f if n != F.SMOOTH), key=lambda n: -f[n]["score"])
        out[name] = {"best": order[0], "behind": f[order[0]]["score"] - f[name]["score"], "parameters": f[name]["parameters"]}
        print(f"made-up {name}: best {order[0]}, the true family is {out[name]['behind']:.4f} behind, {({k: round(v, 2) for k, v in f[name]['parameters'].items()})}")
    return out


def main():
    days = ordinary_days()
    stretches.ensure(days)
    out = {"known": known()}
    F.MOST_STRETCHES = 10**6
    work = [t for t in F.tasks(1, days) if t[2]["state"] in (0, 4, 5)]
    rng = np.random.default_rng(3)
    kept = []
    for s in (0, 4, 5):
        here = [t for t in work if t[2]["state"] == s]
        kept += here if s == JAMMED else [here[i] for i in sorted(rng.permutation(len(here))[:SOME])]
    print(len(kept), "cases", flush=True)
    with ProcessPoolExecutor(WORKERS, mp_context=get_context("spawn")) as pool:
        cells = list(pool.map(judge, kept, chunksize=2))
    out |= {"new": list(NEW), "by_state": F.summary(cells)}
    names, two = [*F.FAMILIES], "two lognormals"
    for state, v in out["by_state"].items():
        here = [c for c in cells if F.STATE_NAMES[c["state"]] == state]
        for n in names:  # section by section against two lognormals, by the score of a bus
            v["families"][n]["beats_two"] = float(np.mean([c["families"][n]["score"] > c["families"][two]["score"] for c in here]))
        print(f"\n{state}: {v['cells']} sections, {v['buses']:,} buses judged; the learning days' own times are {np.round(v['raw_off'][1], 1)} s off")
        for n, f in sorted(v["families"].items(), key=lambda q: -q[1]["gain"]):
            print(f"  {n:32s} gain {f['gain']:+.4f} ±{f['gain_error']:.4f} best {f['best'] or 0:4.0%} beats two {f.get('beats_two', 0):4.0%} off {f['off'][2]:.1%} seconds {np.round(f['seconds_off'][1], 1)} later than 95, 99%: {f['over'][3]:.1%} {f['over'][4]:.1%}  {'  '.join(f'{a} {q[1]:.2f}' for a, q in f['parameters'].items())}")
    save("more_families", out, __file__, days, LEFT_OUT, cap=CAP, some=SOME, least_buses_per_half=F.LEAST, background=F.BACKGROUND, rounds=[SHORT, LONG])


if __name__ == "__main__":
    main()

"""Where in the gap between two reports does a bus really reach a stop, and which distribution family describes that best?

The bus reaches the stop after the report before it (time tA) and before the report after it (tB). We write its arrival as the
fraction u of that gap that had passed: 0 at tA, 1 at tB. Constant speed puts it at u0, where the stop lies between the two
reports by distance. A bus that drove through should arrive near u0; one that waited at the stop arrived earlier.

To see u, we hide a report that caught the bus at a stop (within AT_STOP_M) and take the reports on either side as A and B.
  rolling past (speed > 0)   the true arrival is known: the moment of that report, corrected by the few metres to the stop.
  standing (speed 0)         we only know the arrival came before that report: u lies between 0 and that report's fraction.
Families, each confined to 0 < u < 1 and placed relative to u0: truncated normal, truncated Laplace, beta, and a mixture of two
truncated normals. "uniform" (u anywhere in the gap) is the reference with nothing fitted. Each family is fitted by maximum
likelihood on half of the days (exact values and ranges together, each counting for what it tells) and judged on the other half,
both ways round. The score is the mean log-likelihood per held-out case; higher is better.

Gaps are matched to the usual ones by what is hidden: hiding a report of a bus that reports every ~30 s leaves a gap of ~60 s,
the usual one; hiding one of a bus that reports every ~60 s leaves ~2 minutes. Each gap length is fitted by itself.

uv run python analysis/stop_error.py
"""

from datetime import date

import numpy as np
import polars as pl
from departures import LEFT_OUT, ordinary_days
from provenance import save
from scipy.optimize import minimize
from scipy.special import betainc, expit
from scipy.stats import beta as beta_dist
from scipy.stats import norm

from transit.config import AT_STOP_M
from transit.passage import _at_stops, _slices
from transit.schemas import Position, Ride
from transit.store import read_day, read_patterns

DAYS = 7  # the last ordinary days
KMH = 3.6
GAPS = {"1 min": (45, 75), "2 min": (105, 135)}  # seconds between the two reports left after hiding one
MOST = 300_000  # cases per gap and half of the days used for fitting (chosen at random); all are used for judging
EPS = 1e-4
BINS = np.linspace(0, 1, 41)


def one_day(day: date, d: int) -> pl.DataFrame:
    rides = read_day(Ride, day).filter(pl.col("mode") == "bus", pl.col("pattern_id").is_not_null())
    positions = read_day(Position, day).join(rides.select("ride_id"), on="ride_id", how="semi").sort("ride_id", "t")
    stops = read_patterns().join(rides.select("ride_id", "pattern_id"), on="pattern_id").sort("ride_id", "stop_sequence")
    stops = stops.filter(pl.col("stop_sequence") > pl.col("stop_sequence").min().over("ride_id"))
    t = positions["t"].dt.epoch("us").to_numpy() / 1e6
    raw = positions["along_road_m"].to_numpy()
    v = positions["velocity"].fill_null(np.nan).to_numpy() / KMH
    of = dict(_slices(positions["ride_id"].to_numpy()))
    at = stops["along_road_m"].to_numpy()
    out = []
    for ride, here in _slices(stops["ride_id"].to_numpy()):
        rows = of.get(ride)
        if rows is None or rows.stop - rows.start < 3:
            continue
        s = at[here]
        dd, tr, vr, rr = _at_stops(raw[rows], s), t[rows], v[rows], raw[rows]
        k = np.arange(1, len(dd) - 1)
        k = k[np.isin(dd[k], s) & (dd[k - 1] < dd[k]) & (dd[k + 1] > dd[k])]
        if not len(k):
            continue
        gap = tr[k + 1] - tr[k - 1]
        u0 = (dd[k] - dd[k - 1]) / (dd[k + 1] - dd[k - 1])
        with np.errstate(divide="ignore", invalid="ignore"):
            truth = np.where(vr[k] > 0, tr[k] + (dd[k] - rr[k]) / vr[k], tr[k])
        out.append(pl.DataFrame({"day": np.full(len(k), d), "gap": gap, "u0": u0, "u": (truth - tr[k - 1]) / gap, "standing": vr[k] == 0}))
    return pl.concat(out)


# Each family: (number of parameters, start, cdf(u, u0, p), logpdf(u, u0, p)), on 0 < u < 1.
def _tn(m, s):
    return norm.cdf(-m / s), norm.cdf((1 - m) / s)


def tn_cdf(u, u0, p):
    m, s = u0 + p[0], np.exp(p[1])
    lo, hi = _tn(m, s)
    return (norm.cdf((u - m) / s) - lo) / (hi - lo)


def tn_logpdf(u, u0, p):
    m, s = u0 + p[0], np.exp(p[1])
    lo, hi = _tn(m, s)
    return norm.logpdf(u, m, s) - np.log(hi - lo)


def _lap(x, m, b):
    return np.where(x < m, 0.5 * np.exp(np.minimum(x - m, 0) / b), 1 - 0.5 * np.exp(-np.maximum(x - m, 0) / b))


def lap_cdf(u, u0, p):
    m, b = u0 + p[0], np.exp(p[1])
    lo, hi = _lap(0, m, b), _lap(1, m, b)
    return (_lap(u, m, b) - lo) / (hi - lo)


def lap_logpdf(u, u0, p):
    m, b = u0 + p[0], np.exp(p[1])
    return -np.abs(u - m) / b - np.log(2 * b) - np.log(_lap(1, m, b) - _lap(0, m, b))


def _ab(u0, p):
    mean, k = np.clip(u0 + p[0], 0.01, 0.99), np.exp(p[1])
    return mean * k, (1 - mean) * k


def beta_cdf(u, u0, p):
    return betainc(*_ab(u0, p), u)


def beta_logpdf(u, u0, p):
    return beta_dist.logpdf(u, *_ab(u0, p))


def mix_cdf(u, u0, p):
    w = expit(p[4])
    return w * tn_cdf(u, u0, p[0:2]) + (1 - w) * tn_cdf(u, u0, p[2:4])


def mix_logpdf(u, u0, p):
    w = expit(p[4])
    return np.logaddexp(np.log(w) + tn_logpdf(u, u0, p[0:2]), np.log1p(-w) + tn_logpdf(u, u0, p[2:4]))


FAMILIES = {
    "truncated normal": ([0.0, np.log(0.2)], tn_cdf, tn_logpdf),
    "truncated Laplace": ([0.0, np.log(0.1)], lap_cdf, lap_logpdf),
    "beta": ([0.0, np.log(5.0)], beta_cdf, beta_logpdf),
    "two truncated normals": ([0.0, np.log(0.05), -0.2, np.log(0.2), 0.0], mix_cdf, mix_logpdf),
}


def loglik(x: pl.DataFrame, cdf, logpdf, p) -> np.ndarray:
    """Per case: the log density at u for a bus rolling past, the log probability of 0 < u < uR for one found standing."""
    u0, u, standing = x["u0"].to_numpy(), np.clip(x["u"].to_numpy(), EPS, 1 - EPS), x["standing"].to_numpy()
    with np.errstate(all="ignore"):
        exact = logpdf(u, u0, p)
        ranged = np.log(np.clip(cdf(u, u0, p), 1e-300, 1))
    return np.where(standing, ranged, exact)


def uniform(x: pl.DataFrame) -> np.ndarray:
    u, standing = np.clip(x["u"].to_numpy(), EPS, 1 - EPS), x["standing"].to_numpy()
    return np.where(standing, np.log(u), 0.0)


def fit(x: pl.DataFrame, start, cdf, logpdf) -> np.ndarray:
    def cost(p):
        v = loglik(x, cdf, logpdf, p)
        return -np.mean(v) if np.all(np.isfinite(v)) else 1e9

    return minimize(cost, start, method="Nelder-Mead", options={"maxiter": 4000, "xatol": 1e-4, "fatol": 1e-7}).x


def main():
    days = ordinary_days()[-DAYS:]
    cases = pl.concat([one_day(day, d) for d, day in enumerate(days)]).filter(pl.col("u0").is_between(0, 1), pl.col("u").is_finite())
    rng = np.random.default_rng(0)
    out = {"gaps": {}, "bins": BINS}
    for name, (lo, hi) in GAPS.items():
        x = cases.filter(pl.col("gap").is_between(lo, hi))
        halves = [x.filter(pl.col("day") % 2 == h) for h in (0, 1)]
        scores = {f: [] for f in ["uniform", *FAMILIES]}
        params = {f: [] for f in FAMILIES}
        for h in (0, 1):
            learn, judge = halves[h], halves[1 - h]
            learn = learn.sample(min(MOST, len(learn)), seed=int(rng.integers(1 << 30)))
            scores["uniform"].append(float(uniform(judge).mean()))
            for f, (start, cdf, logpdf) in FAMILIES.items():
                p = fit(learn, start, cdf, logpdf)
                params[f].append(p.tolist())
                scores[f].append(float(loglik(judge, cdf, logpdf, p).mean()))
        moving = x.filter(~pl.col("standing"))
        out["gaps"][name] = {
            "cases": len(x), "standing_share": float(np.mean(x["standing"].to_numpy())), "gap_s": float(x["gap"].median()),
            "score": {f: float(np.mean(v)) for f, v in scores.items()}, "params": params,
            "moving_minus_u0": np.histogram(np.clip((moving["u"] - moving["u0"]).to_numpy(), -0.999, 0.999), np.linspace(-1, 1, 41))[0],
            "standing_bound": np.histogram(np.clip(x.filter("standing")["u"].to_numpy(), 0, 0.999), BINS)[0],
        }  # fmt: skip
        best = max(FAMILIES, key=lambda f: out["gaps"][name]["score"][f])
        print(f"gap {name} ({len(x):,} cases, {out['gaps'][name]['standing_share']:.0%} standing, median gap {out['gaps'][name]['gap_s']:.0f} s): "
              + ", ".join(f"{f} {s:+.3f}" for f, s in out["gaps"][name]["score"].items()) + f"; best: {best}", flush=True)  # fmt: skip
    save("stop_error", out, __file__, days, LEFT_OUT, gaps=GAPS, most_cases=MOST, at_stop_m=AT_STOP_M)


if __name__ == "__main__":
    main()

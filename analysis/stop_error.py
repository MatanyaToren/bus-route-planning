"""Where in the gap between two reports does a bus really reach a stop, and which distribution family describes that best?

The bus reaches the stop after the report before it (time tA) and before the report after it (tB). We write its arrival as the
fraction u of that gap that had passed: 0 at tA, 1 at tB. Constant speed puts it at u0, where the stop lies between the two
reports by distance. A bus that drove through should arrive near u0; one that waited at the stop arrived earlier.

To see u, we hide a report that caught the bus at a stop (within AT_STOP_M) and take the reports on either side as A and B
(the pipeline keeps these reports in the StopHiddenReport table, transit/stop_reports.py).
  rolling past (speed > 0)   the true arrival is known: the moment of that report, corrected by the few metres to the stop.
  standing (speed 0)         we only know the arrival came before that report: u lies between 0 and that report's fraction.
Families, each confined to 0 < u < 1 and placed relative to u0: truncated normal, truncated Laplace, beta, a mixture of two
truncated normals, and, for r = u / u0 (the time from the report before to the arrival, as a share of what constant speed gives),
lognormal and exponential. Poisson is left out: it counts events, and its continuous partner is the exponential. "uniform" (u anywhere in the gap) is the reference with nothing fitted. Each family is fitted by maximum
likelihood on half of the days (exact values and ranges together, each counting for what it tells) and judged on the other half,
both ways round. The score is the mean log-likelihood per held-out case; higher is better.

Gaps are matched to the usual ones by what is hidden: hiding a report of a bus that reports every ~30 s leaves a gap of ~60 s,
the usual one; hiding one of a bus that reports every ~60 s leaves ~2 minutes. Each gap length is fitted by itself.

Each stop by itself, never stops together: a few stops chosen by a rule (the one with the most cases, and those where buses are
caught standing rarely, typically and often) are fitted and drawn in full; then every stop with at least LEAST cases is fitted by
itself, to show how much stops differ: as seen, how much of that is real (the two halves of the days are fitted apart; chance does
not repeat between them, so their covariance over stops is what the stops really differ by), and whether the share of buses caught
standing goes with it. Stops with enough cases at both gap lengths show, each by itself, whether the error grows with the gap.

Histograms, in seconds from the time constant speed gives: the arrivals of buses rolling past (exact), the latest possible arrival
of buses found standing, and the Turnbull estimate, the histogram that makes all cases, exact values and ranges, most probable
together. Each family's fitted distribution is drawn over it for the same cases.

uv run python analysis/stop_error.py
"""

from concurrent.futures import ProcessPoolExecutor
from datetime import date
from multiprocessing import get_context

import numpy as np
import polars as pl
from departures import LEFT_OUT, ordinary_days
from provenance import save
from scipy import stats
from scipy.optimize import minimize
from scipy.special import betainc, expit, log_ndtr, ndtr
from scipy.stats import beta as beta_dist
from stretches import stop_names

from transit.config import AT_STOP_M
from transit.schemas import StopHiddenReport
from transit.stop_reports import KNOWN, STANDING, TRUTH_S
from transit.store import read_day

LEAST = 600  # cases of one stop at one gap length, for the stop to count (300 per half of the days)
SELECTED = 3000  # cases, for a stop to be one of the examples drawn in full
GAPS = {"1 min": (45, 75), "2 min": (105, 135)}  # seconds between the two reports left after hiding one
EPS = 1e-4
BINS = np.linspace(0, 1, 41)
QS = (0.1, 0.25, 0.5, 0.75, 0.9)


def one_day(day: date, d: int) -> pl.DataFrame:
    """The hidden reports of one day at gaps of about 1 and 2 minutes: stop, gap, where the stop lies in it (u0), and when the bus really
    got there (u: for a bus found standing, the latest it can have arrived)."""
    h = read_day(StopHiddenReport, day).filter(KNOWN)
    gap = pl.col("b_s") - pl.col("a_s")
    out = h.select(stop="stop_code", day=pl.lit(d), gap=gap, u0=pl.col("a_m") / (pl.col("a_m") + pl.col("b_m")), u=(TRUTH_S - pl.col("a_s")) / gap, standing=STANDING)
    banded = out.filter(pl.any_horizontal(pl.col("gap").is_between(lo, hi) for lo, hi in GAPS.values()))
    return banded.with_columns(band=pl.when(pl.col("gap") < 90).then(pl.lit("1 min")).otherwise(pl.lit("2 min")))


# Each family: (number of parameters, start, cdf(u, u0, p), logpdf(u, u0, p)), on 0 < u < 1.
# Report times are whole seconds, so no family may be narrower than about a second: 1% of a gap of one to two minutes.
# Without this floor a part of the mixture can shrink onto a few repeated values and its likelihood grows without bound.
NARROWEST = 0.01


def _width(q):
    return np.maximum(np.exp(q), NARROWEST)


def _normal_logpdf(x, m, s):
    return -0.5 * ((x - m) / s) ** 2 - np.log(s) - 0.5 * np.log(2 * np.pi)


def _log1mexp(x):
    """log(1 - e^x) for x <= 0, accurate at both ends."""
    return np.where(x > -0.693, np.log(-np.expm1(x)), np.log1p(-np.exp(x)))


def _log_mass(logcdf, a, b):
    """log of the probability between a < b for a distribution symmetric about 0, given its log cdf.
    Taken from the smaller tail, so that a narrow distribution far outside the window still gives a finite number."""
    with np.errstate(all="ignore"):
        right = logcdf(-a) + _log1mexp(logcdf(-b) - logcdf(-a))  # both on the right of the centre: from the upper tail
        left = logcdf(b) + _log1mexp(logcdf(a) - logcdf(b))  # both on the left: from the lower tail
        middle = np.log1p(-np.exp(logcdf(a)) - np.exp(logcdf(-b)))
    return np.where(a >= 0, right, np.where(b <= 0, left, middle))


def _laplace_logcdf(z):
    return np.where(z < 0, np.log(0.5) + np.minimum(z, 0), np.log1p(-0.5 * np.exp(-np.maximum(z, 0))))


def _truncated_cdf(logcdf, u, m, s):
    a, b = -m / s, (1 - m) / s
    z = np.clip((u - m) / s, a, b)
    with np.errstate(all="ignore"):
        return np.nan_to_num(np.exp(_log_mass(logcdf, a, z) - _log_mass(logcdf, a, b)), nan=0.0)


def tn_cdf(u, u0, p):
    return _truncated_cdf(log_ndtr, u, u0 + p[0], _width(p[1]))


def tn_logpdf(u, u0, p):
    m, s = u0 + p[0], _width(p[1])
    return _normal_logpdf(u, m, s) - _log_mass(log_ndtr, -m / s, (1 - m) / s)


GRID = np.linspace(0, 1, 2001)


def tn_moments(u0: float, p) -> tuple[float, float]:
    """Mean and standard deviation of the truncated normal itself, inside the gap. At some stops the best normal has its centre far
    outside the gap and only its tail is used; its own centre and width then say nothing, but these two still do."""
    m, s = u0 + p[0], _width(p[1])
    log = GRID * (m / s) / s - GRID**2 / 2 / s / s  # the normal density up to a constant, safe for any centre and width
    w = np.exp(log - log.max())
    w[[0, -1]] /= 2
    w /= w.sum()
    mean = float(w @ GRID)
    return mean, float(np.sqrt(w @ (GRID - mean) ** 2))


def lap_cdf(u, u0, p):
    return _truncated_cdf(_laplace_logcdf, u, u0 + p[0], _width(p[1]))


def lap_logpdf(u, u0, p):
    m, b = u0 + p[0], _width(p[1])
    return -np.abs(u - m) / b - np.log(2 * b) - _log_mass(_laplace_logcdf, -m / b, (1 - m) / b)


def _ab(u0, p):
    mean, k = np.clip(u0 + p[0], 0.01, 0.99), np.minimum(np.exp(p[1]), 0.25 / NARROWEST**2)  # spread at least NARROWEST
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


def logn_cdf(u, u0, p):
    m, sd = p[0], _width(p[1])
    with np.errstate(divide="ignore"):
        return ndtr((np.log(np.maximum(u, 1e-12) / u0) - m) / sd) / ndtr((np.log(1 / u0) - m) / sd)


def logn_logpdf(u, u0, p):
    m, sd = p[0], _width(p[1])
    return _normal_logpdf(np.log(u / u0), m, sd) - np.log(u) - np.log(ndtr((np.log(1 / u0) - m) / sd))


def exp_cdf(u, u0, p):
    scale = u0 * np.exp(p[0])
    return -np.expm1(-u / scale) / -np.expm1(-1 / scale)


def exp_logpdf(u, u0, p):
    scale = u0 * np.exp(p[0])
    return -u / scale - np.log(scale) - np.log(-np.expm1(-1 / scale))


FAMILIES = {
    "truncated normal": ([0.0, np.log(0.2)], tn_cdf, tn_logpdf),
    "truncated Laplace": ([0.0, np.log(0.1)], lap_cdf, lap_logpdf),
    "beta": ([0.0, np.log(5.0)], beta_cdf, beta_logpdf),
    "two truncated normals": ([0.0, np.log(0.05), -0.2, np.log(0.2), 0.0], mix_cdf, mix_logpdf),
    "lognormal": ([0.0, np.log(0.4)], logn_cdf, logn_logpdf),
    "exponential": ([0.0], exp_cdf, exp_logpdf),
}
EDGES = np.arange(-90, 61, 3.0)  # seconds from the time constant speed gives
U0 = (0.02, 0.98)  # stops this close to a report are left out: there the share of the gap hardly tells anything


def turnbull(x: pl.DataFrame, rounds: int = 300) -> np.ndarray:
    """Share of cases in each bin of EDGES (seconds from constant speed), from exact values and ranges together (self-consistency)."""
    g, u0, u, standing = x["gap"].to_numpy(), x["u0"].to_numpy(), x["u"].to_numpy(), x["standing"].to_numpy()
    nb = len(EDGES) - 1
    where = lambda sec: np.clip(np.searchsorted(EDGES, sec, side="right") - 1, 0, nb - 1)
    lo = np.where(standing, where(-u0 * g), where((u - u0) * g))
    hi = np.where(standing, where((u - u0) * g), lo)
    p = np.full(nb, 1 / nb)
    for _ in range(rounds):
        c = np.r_[0, np.cumsum(p)]
        mass = c[hi + 1] - c[lo]
        w = np.zeros(nb + 1)
        np.add.at(w, lo, 1 / mass)
        np.add.at(w, hi + 1, -1 / mass)
        p = p * np.cumsum(w)[:nb] / len(x)
        p /= p.sum()
    return p


def predicted(x: pl.DataFrame, cdf, params) -> np.ndarray:
    """Share of cases in each bin of EDGES that the family, fitted on each half of the days, gives these cases (averaged)."""
    g, u0 = x["gap"].to_numpy()[:, None], x["u0"].to_numpy()[:, None]
    u = np.clip(u0 + EDGES[None, :] / g, 0, 1)
    with np.errstate(all="ignore"):
        return np.mean([np.nanmean(np.diff(np.nan_to_num(cdf(u, u0, p), nan=0.0), axis=1), axis=0) for p in params], axis=0)


def loglik(x: pl.DataFrame, cdf, logpdf, p) -> np.ndarray:
    """Per case: the log density at u for a bus rolling past, the log probability of 0 < u < uR for one found standing."""
    u0, u, standing = x["u0"].to_numpy(), np.clip(x["u"].to_numpy(), EPS, 1 - EPS), x["standing"].to_numpy()
    out, moving = np.empty(len(u)), ~standing
    with np.errstate(all="ignore"):
        out[moving] = logpdf(u[moving], u0[moving], p)
        out[standing] = np.log(np.clip(cdf(u[standing], u0[standing], p), 1e-300, 1))
    return out


def uniform(x: pl.DataFrame) -> np.ndarray:
    u, standing = np.clip(x["u"].to_numpy(), EPS, 1 - EPS), x["standing"].to_numpy()
    return np.where(standing, np.log(u), 0.0)


def fit(x: pl.DataFrame, starts, cdf, logpdf) -> np.ndarray:
    """The best of several starting points: Nelder-Mead can stop at a poor local best, as it did at some stops."""

    def cost(p):
        v = loglik(x, cdf, logpdf, p)
        return -np.mean(v) if np.all(np.isfinite(v)) else 1e9

    found = [minimize(cost, q, method="Nelder-Mead", options={"maxiter": 4000, "xatol": 1e-4, "fatol": 1e-7}) for q in starts]
    return min(found, key=lambda r: r.fun).x


def starts(f: str, normal) -> list:
    """Starting points for a family: its own, and ones taken from the truncated normal already fitted to the same cases."""
    own = [FAMILIES[f][0]]
    if normal is None:
        return own
    shift, width = normal
    return own + {
        "truncated Laplace": [[shift, width - 0.35]],
        "beta": [[shift, np.log(max(0.25 / np.exp(width) ** 2, 1.5))]],
        "two truncated normals": [[shift, width, shift, width, 0.0], [shift, width - 1, shift, width + 0.7, 0.5], [shift, width, shift - 0.15, width + 1, 1.5]],
        "lognormal": [[0.0, np.log(0.2)], [-0.5, np.log(0.8)]],
        "exponential": [],
    }[f]  # fmt: skip


def frame(columns: dict) -> pl.DataFrame:
    return pl.DataFrame(columns)


def one_stop(columns: dict) -> dict:
    """Every family fitted to one stop at one gap length on each half of the days, and judged on the other half."""
    x = frame(columns)
    halves = [x.filter(pl.col("day") % 2 == h) for h in (0, 1)]
    scores, params = {f: [] for f in ["uniform", *FAMILIES]}, {f: [] for f in FAMILIES}
    for h in (0, 1):
        learn, judge = halves[h], halves[1 - h]
        scores["uniform"].append(float(uniform(judge).mean()))
        normal = None
        for f, (_, cdf, logpdf) in FAMILIES.items():  # the truncated normal comes first and gives the others a start
            q = fit(learn, starts(f, normal), cdf, logpdf)
            if f == "truncated normal":
                normal = q
            params[f].append(q.tolist())
            scores[f].append(float(loglik(judge, cdf, logpdf, q).mean()))
    return {"cases": len(x), "standing_share": float(np.mean(x["standing"].to_numpy())), "gap_s": float(np.median(x["gap"].to_numpy())),
            "u0": (u0 := float(np.median(x["u0"].to_numpy()))), "normal": [tn_moments(u0, p) for p in params["truncated normal"]],
            "score": {f: float(np.mean(v)) for f, v in scores.items()}, "params": params}  # fmt: skip


def in_full(x: pl.DataFrame, r: dict) -> dict:
    """Histograms of one stop: exact arrivals of buses rolling past, latest possible arrivals of buses standing, the Turnbull
    estimate from both, and what each fitted family gives the same cases."""
    moving, standing = x.filter(~pl.col("standing")), x.filter("standing")
    sec = lambda y: np.clip(((y["u"] - y["u0"]) * y["gap"]).to_numpy(), EDGES[0], EDGES[-1] - 1e-9)
    return r | {"edges_s": EDGES, "rolling_s": np.histogram(sec(moving), EDGES)[0], "standing_latest_s": np.histogram(sec(standing), EDGES)[0],
                "turnbull": turnbull(x), "predicted": {f: predicted(x, FAMILIES[f][1], r["params"][f]) for f in FAMILIES}}  # fmt: skip


def chosen(sizes: pl.DataFrame) -> list[int]:
    """The examples: the stop with the most cases, and among stops with at least SELECTED cases, those at the 10th, 50th and
    90th percentile of the share of buses caught standing."""
    big = sizes.filter(pl.col("cases") >= SELECTED).sort("standing")
    picks = [int(sizes.sort("cases")["stop"][-1])]
    for q in (0.1, 0.5, 0.9):
        stop = int(big["stop"][min(int(q * len(big)), len(big) - 1)])
        if stop not in picks:
            picks.append(stop)
    return picks


def early(r: dict) -> np.ndarray:
    """For each half of the days: how many seconds before the time constant speed gives the fitted normal puts the arrival on average, and its spread in seconds."""
    return np.array([[(r["u0"] - mean) * r["gap_s"], sd * r["gap_s"]] for mean, sd in r["normal"]])


def differ(halves: np.ndarray, standing: np.ndarray) -> dict:
    """How a number differs over stops, from its value in each half of the days (stops x 2): the standard deviation really between
    stops and the one from chance, and the rank correlation with the share of buses caught standing."""
    real = np.cov(halves[:, 0], halves[:, 1])[0, 1]
    return {"real_sd": float(np.sqrt(max(real, 0))), "chance_sd": float(np.sqrt(np.mean((halves[:, 0] - halves[:, 1]) ** 2) / 4)),
            "with_standing": float(stats.spearmanr(halves.mean(1), standing)[0])}  # fmt: skip


def main():
    days = ordinary_days()
    cases = pl.concat([one_day(day, d) for d, day in enumerate(days)]).filter(pl.col("u0").is_between(*U0), pl.col("u").is_finite())
    names = stop_names()
    out = {"bins": BINS, "selected": [], "stops": {}}
    sizes = cases.filter(pl.col("band") == "2 min").group_by("stop").agg(cases=pl.len(), standing=pl.col("standing").mean())
    for stop in chosen(sizes):
        row = {"stop": stop, "name": names.get(stop, ""), "bands": {}}
        for band in GAPS:
            x = cases.filter(pl.col("stop") == stop, pl.col("band") == band)
            if len(x) >= LEAST:
                row["bands"][band] = in_full(x, one_stop(x.to_dict(as_series=False)))
                sc = row["bands"][band]["score"]
                print(f"stop {stop} {row['name']}, gaps of {band}: {len(x):,} cases, {row['bands'][band]['standing_share']:.0%} standing; "
                      + ", ".join(f"{f} {v - sc['uniform']:+.3f}" for f, v in sc.items() if f != "uniform"), flush=True)  # fmt: skip
        out["selected"].append(row)
    every = {}
    for band in GAPS:
        x = cases.filter(pl.col("band") == band)
        big = x.group_by("stop").len().filter(pl.col("len") >= LEAST)["stop"].to_list()
        groups = {k[0]: g.select("day", "gap", "u0", "u", "standing").to_dict(as_series=False) for k, g in x.filter(pl.col("stop").is_in(big)).group_by("stop")}
        with ProcessPoolExecutor(8, mp_context=get_context("spawn")) as pool:
            fits = dict(zip(groups, pool.map(one_stop, groups.values(), chunksize=4)))
        if not fits:
            continue
        every[band] = fits
        fams = list(FAMILIES)
        gain = {f: np.array([r["score"][f] - r["score"]["uniform"] for r in fits.values()]) for f in fams}
        best = [max(fams, key=lambda f: r["score"][f]) for r in fits.values()]
        by_half = np.array([early(r) for r in fits.values()])  # stops x halves x (seconds before constant speed, spread in seconds)
        shift_s, sd_s = by_half.mean(1).T
        gap_s = np.array([r["gap_s"] for r in fits.values()])
        caught = np.array([r["standing_share"] for r in fits.values()])
        out["stops"][band] = {
            "stops": len(fits), "best_share": {f: best.count(f) / len(best) for f in fams},
            "gain": {f: np.quantile(gain[f], QS) for f in fams},
            "vs_normal": {f: np.quantile(gain[f] - gain["truncated normal"], QS) for f in fams},
            "shift": np.quantile(shift_s / gap_s, QS), "sd": np.quantile(sd_s / gap_s, QS), "shift_s": np.quantile(shift_s, QS), "sd_s": np.quantile(sd_s, QS),
            "shift_s_histogram": np.histogram(np.clip(shift_s, -20, 59.9), np.arange(-20, 61, 2.5))[0],
            "sd_s_histogram": np.histogram(np.clip(sd_s, 0, 59.9), np.arange(0, 61, 2.5))[0],
            "differ": {"shift_s": differ(by_half[..., 0], caught), "sd_s": differ(by_half[..., 1], caught)} if len(fits) >= 30 else None,
            "standing": np.quantile(caught, QS),
        }  # fmt: skip
        print(f"every stop, gaps of {band}: {len(fits):,} stops; best: " + ", ".join(f"{f} {v:.0%}" for f, v in out["stops"][band]["best_share"].items()), flush=True)
    short, long = (every.get(b, {}) for b in GAPS)
    number = lambda r: {"cases": r["cases"], "gap_s": r["gap_s"], "shift_s": float(early(r).mean(0)[0]), "sd_s": float(early(r).mean(0)[1])}
    out["both_gaps"] = [{"stop": k, "name": names.get(k, ""), **{b: number(every[b][k]) for b in GAPS}} for k in short if k in long]
    print("stops with both gaps:", [(b["name"], [(round(b[g]["shift_s"]), round(b[g]["sd_s"])) for g in GAPS]) for b in out["both_gaps"]])
    save("stop_error", out, __file__, days, LEFT_OUT, gaps=GAPS, least_cases=LEAST, selected_cases=SELECTED, at_stop_m=AT_STOP_M, u0_kept=U0)


if __name__ == "__main__":
    main()

"""What can tell us how long one bus will take on one section?

Each section by itself, in seconds. Learnt on every other day and judged on the days between, then the other way round, so every
bus is judged by a forecast that never saw its day. Step by step, each adds one thing that we could know:

  the section       its average time
  the hour          its average at this half hour of the day
  the line          its average for this line, over the day
  line and hour     its average for this line at this half hour (a line's own average where it has fewer than LEAST buses there; the same rule for every average)
  the road now      how much slower than that forecast the last buses of any line were, up to three of them in the half hour before
  the ride so far   how much slower than forecast this same bus was on its five sections before (if it is the driver or the bus, it shows here)
  the gap           how long since the last bus of its own line came, against what is usual for the line there at that half hour

Then the same within one level of congestion, the user's way of comparing like with like: every half hour of a day on the section gets
a level, from the other buses of that half hour (not the bus itself), against the section's free road, in the classes of
by_congestion.py. Within each level of each section the forecasts start from the level's own average, then add the hour, the line,
the ride so far, the road now and the gap. This is not a forecast that could be made in advance (it knows the level of the half hour);
it asks what still tells buses apart once the congestion is known.

The last three are weighed by a least-squares fit on the section's own learning days. What a forecast explains is the share of the
section's variance (around its average) that it removes, on days it has not seen. Its standard error comes from leaving out one day at a time.

uv run python analysis/predict.py        (reads the travel times that one_section.py or in_seconds.py keep in data/analysis/runs)
"""

import numpy as np
import polars as pl
from departures import CAP, LEFT_OUT, ordinary_days
from one_section import CACHE, PIECES
from by_congestion import LEAST_IN, NAMES, STATES
from provenance import save

from transit.config import DATA_DIR

WORK = DATA_DIR / "analysis" / "predict"
LEAST, BEFORE, ROAD, ROAD_MIN, LEAST_SECTION = 20, 5, 3, 30, 400  # LEAST_SECTION: buses in each half of the days
STEPS = ["the section", "the hour", "the line", "line and hour", "+ the road now", "+ the ride so far", "+ road and ride", "+ road, ride and gap"]
FITTED = {"+ the road now": ["road"], "+ the ride so far": ["ride"], "+ road and ride": ["road", "ride"], "+ road, ride and gap": ["road", "ride", "gap"]}
LEVEL_STEPS = ["the level", "level and hour", "level and line", "level, line and hour", "+ the ride so far", "+ the road now", "+ ride, road and gap"]
LEVEL_FITTED = {"+ the ride so far": ["ride"], "+ the road now": ["road"], "+ ride, road and gap": ["ride", "road", "gap"]}
LEAST_LEVEL = 100  # buses of a section at one level, in each half of the days
Q = (0.1, 0.25, 0.5, 0.75, 0.9)


def averages(p):
    """Pass 1, an eighth of the sections: the forecasts that are averages, each learnt on the other half of the days."""
    r = pl.scan_parquet(CACHE / "1_*.parquet").filter(pl.col("key").hash(3) % PIECES == p).select("key", "ride", "line", "seq", "minute", "bin", "day", "t").collect()
    middle = pl.col("t").median().over("key")
    r = r.with_columns(x=pl.col("t").cast(pl.Float64).clip(middle / CAP, middle * CAP), half=pl.col("day") % 2)
    r = r.filter(pl.len().over("key", "half").min().over("key") >= LEAST_SECTION)
    cell = ["key", "bin", "day"]  # the level of the half hour, from its other buses
    r = r.with_columns(lx=pl.col("x").log(), n_cell=pl.len().over(cell)).with_columns(others=((pl.col("lx").sum().over(cell) - pl.col("lx")) / (pl.col("n_cell") - 1)))
    free = r.filter(pl.col("n_cell") >= LEAST_IN).group_by(cell).agg(m=pl.col("lx").mean()).group_by("key").agg(free=pl.col("m").quantile(0.1), periods=pl.len()).filter(pl.col("periods") >= 40)
    r = r.join(free, on="key", how="left").with_columns(state=pl.when(pl.col("n_cell") > LEAST_IN).then((pl.col("others") - pl.col("free")).exp().cut(STATES).to_physical().cast(pl.Int32)))
    out = []
    for h in (0, 1):
        learn, judge = r.filter(pl.col("half") != h), r.filter(pl.col("half") == h)
        mean = lambda *by, name: learn.group_by(*by).agg(pl.col("x").mean().alias(name), pl.len().alias(f"n_{name}"))
        gaps = learn.sort("key", "day", "line", "minute").with_columns(g=pl.col("minute").diff().over("key", "day", "line")).filter(pl.col("g") > 0).group_by("key", "line", "bin").agg(usual=pl.col("g").median())
        j = judge.join(mean("key", name="p_section"), on="key", how="left").join(mean("key", "bin", name="p_hour"), on=["key", "bin"], how="left")
        j = j.join(mean("key", "line", name="p_line"), on=["key", "line"], how="left").join(mean("key", "line", "bin", name="p_both"), on=["key", "line", "bin"], how="left").join(gaps, on=["key", "line", "bin"], how="left")
        lv = ["key", "state"]
        j = j.join(mean(*lv, name="q_level"), on=lv, how="left").join(mean(*lv, "bin", name="q_hour"), on=[*lv, "bin"], how="left")
        j = j.join(mean(*lv, "line", name="q_line"), on=[*lv, "line"], how="left").join(mean(*lv, "line", "bin", name="q_both"), on=[*lv, "line", "bin"], how="left")
        enough = lambda c, else_: pl.when(pl.col(f"n_{c}") >= LEAST).then(pl.col(c)).otherwise(else_)
        j = j.with_columns(p_hour=enough("p_hour", pl.col("p_section")), q_hour=enough("q_hour", pl.col("q_level"))).with_columns(p_line=enough("p_line", pl.col("p_section")), q_line=enough("q_line", pl.col("q_level")))
        j = j.with_columns(p_both=enough("p_both", pl.col("p_line") * pl.col("p_hour") / pl.col("p_section")), q_both=enough("q_both", pl.col("q_line") * pl.col("q_hour") / pl.col("q_level")))
        out.append(j.select("key", "ride", "line", "seq", "minute", "day", "half", "x", "state", "p_section", "p_hour", "p_line", "p_both", "usual", "q_level", "q_hour", "q_line", "q_both"))
    return pl.concat(out).with_columns(res=pl.col("x") / pl.col("p_both") - 1)


def features(r):
    """Pass 2: the road now, the ride so far and the gap, as shares of the line-and-hour forecast."""
    rides = r.select("key", "ride", "seq", "res").sort("ride", "seq")
    shifted = [pl.when(pl.col("seq") - pl.col("seq").shift(i).over("ride") <= BEFORE).then(pl.col("res").shift(i).over("ride")) for i in range(1, BEFORE + 1)]
    return rides.with_columns(ride_n=pl.sum_horizontal(*(s.is_not_null() for s in shifted)), before=pl.mean_horizontal(*shifted)).select("key", "ride", "seq", "ride_n", "before")


def fit(x, base, f, names, half):
    """Base plus a least-squares fit of the named features (as shares of the base), learnt on one half of the days and used on the other."""
    guess = np.empty(len(x))
    for h in (0, 1):
        learn, there = half != h, half == h
        a = np.column_stack([f[n][learn] * base[learn] for n in names])  # no constant: the base is already an average, and one learnt on the other half
        w = np.linalg.lstsq(a, x[learn] - base[learn], rcond=None)[0]
        guess[there] = base[there] + np.column_stack([f[n][there] * base[there] for n in names]) @ w
    return guess


def within_levels(key, g, f):
    """Per level of one section: the squared errors of the steps that start from the level's own average, summed per day."""
    out = []
    state = g["state"].fill_null(-1).to_numpy()
    for s in np.unique(state[state >= 0]):
        at = state == s
        x, half, day = g["x"].to_numpy()[at], g["half"].to_numpy()[at], g["day"].to_numpy()[at]
        if min((half == 0).sum(), (half == 1).sum()) < LEAST_LEVEL:
            continue
        here = {n: v[at] for n, v in f.items()}
        guesses = {st: g[c].to_numpy()[at] for st, c in zip(LEVEL_STEPS[:4], ("q_level", "q_hour", "q_line", "q_both"))}
        for step, names in LEVEL_FITTED.items():
            guesses[step] = fit(x, guesses["level, line and hour"], here, names, half)
        guesses |= {"the section": g["p_section"].to_numpy()[at], "the hour": g["p_hour"].to_numpy()[at]}
        sse = np.array([[np.square(x[day == d] - guesses[st][day == d]).sum() for st in [*LEVEL_STEPS, "the section", "the hour"]] for d in np.unique(day)])
        out.append((key, int(s), int(at.sum()), sse))
    return out


def judge(r):
    """Per section: the squared errors of every step, summed per day; and the same within each level."""
    out, levels = [], []
    for key, g in r.sort("key", "half", "day", "minute").group_by("key", maintain_order=True):
        x, half, day = g["x"].to_numpy(), g["half"].to_numpy(), g["day"].to_numpy()
        f = {"road": g["road"].fill_null(0).to_numpy(), "ride": g["before"].fill_null(0).to_numpy(), "gap": g["gap"].fill_null(0).to_numpy()}
        base = g["p_both"].to_numpy()
        guesses = {s: g[c].to_numpy() for s, c in zip(STEPS[:4], ("p_section", "p_hour", "p_line", "p_both"))}
        for step, names in FITTED.items():
            guesses[step] = fit(x, base, f, names, half)
        days = np.unique(day)
        sse = np.array([[np.square(x[day == d] - guesses[s][day == d]).sum() for s in STEPS] for d in days])
        out.append((int(key[0]) % 2**53, len(x), sse))
        levels += within_levels(int(key[0]) % 2**53, g, f)
    return out, levels


def main():
    days = ordinary_days()
    WORK.mkdir(parents=True, exist_ok=True)
    for p in range(PIECES):
        averages(p).write_parquet(WORK / f"{p}.parquet")
    for j in range(PIECES):  # the ride so far, in pieces by ride, then kept by section like everything else
        found_j = features(pl.scan_parquet(WORK / "[0-9].parquet").select("key", "ride", "seq", "res").filter(pl.col("ride").hash(5) % PIECES == j).collect())
        for p in range(PIECES):
            found_j.filter(pl.col("key").hash(3) % PIECES == p).drop("key").write_parquet(WORK / f"before_{p}_{j}.parquet")
    found, levels = [], []
    for p in range(PIECES):
        before = pl.read_parquet(WORK / f"before_{p}_*.parquet")
        r = pl.read_parquet(WORK / f"{p}.parquet").join(before, on=["ride", "seq"], how="left").with_columns(before=pl.when(pl.col("ride_n") >= 2).then(pl.col("before")))
        r = r.sort("key", "day", "minute", "ride")
        last = [pl.when((pl.col("minute") - pl.col("minute").shift(i).over("key", "day")).is_between(1, ROAD_MIN)).then(pl.col("res").shift(i).over("key", "day")) for i in range(1, ROAD + 1)]
        r = r.with_columns(road=pl.mean_horizontal(*last))
        since = (pl.col("minute") - pl.col("minute").shift(1).over("key", "day", "line")).cast(pl.Float64)
        r = r.sort("key", "day", "line", "minute").with_columns(gap=(since / pl.col("usual")).clip(0.1, 10).log())
        a, b = judge(r)
        found += a
        levels += b
        print(f"piece {p}: {len(found):,} sections so far", flush=True)
    out = {"sections": len(found), "buses": int(sum(n for _, n, _ in found)), "steps": STEPS}
    share, error, rmse = [], [], []
    for _, n, sse in found:
        total = sse.sum(0)
        share.append(1 - total / total[0])
        each = np.array([1 - (total - sse[i]) / (total[0] - sse[i, 0]) for i in range(len(sse))])
        error.append(np.sqrt((len(each) - 1) / len(each) * ((each - each.mean(0)) ** 2).sum(0)))
        rmse.append(np.sqrt(total / n))
    share, error, rmse = np.array(share), np.array(error), np.array(rmse)
    out["share"] = {s: np.quantile(share[:, i], Q) for i, s in enumerate(STEPS)}
    out["seconds"] = {s: np.quantile(rmse[:, i], Q) for i, s in enumerate(STEPS)}
    out["typical_error"] = {s: float(np.median(error[:, i])) for i, s in enumerate(STEPS)}
    out["each"] = {"share": share.round(4), "seconds": rmse.round(2)}
    for i, s in enumerate(STEPS):
        print(f"{s:24s} explains, 10/25/50/75/90% of sections: " + " ".join(f"{v:6.1%}" for v in out["share"][s]) + f"   typical error {out['typical_error'][s]:.1%};  error of the forecast, typical section: {out['seconds'][s][2]:.1f} s", flush=True)
    by_key = {}
    for key, _, n, sse in levels:
        by_key[key] = by_key.get(key, 0) + sse.sum(0)
    t = np.array(list(by_key.values()))  # columns: the level steps, then the section's and the hour's averages, on the same buses
    known = {"the hour": 1 - t[:, -1] / t[:, -2], "the level of the half hour": 1 - t[:, 0] / t[:, -2], "level, line and hour": 1 - t[:, 3] / t[:, -2]}
    out["level_known"] = {"sections": len(t), **{k: np.quantile(v, Q) for k, v in known.items()}}
    print(f"{len(t)} sections, share explained (10/25/50/75/90%) on the buses whose level is known: " + "; ".join(f"{k} " + " ".join(f"{q:.1%}" for q in np.quantile(v, Q)) for k, v in known.items()), flush=True)
    out["levels"] = {}
    for s, name in enumerate(NAMES):
        here = [(n, sse) for _, lv, n, sse in levels if lv == s]
        if not here:
            continue
        sh = np.array([1 - sse.sum(0)[:-2] / sse.sum(0)[0] for _, sse in here])
        sec = np.array([np.sqrt(sse.sum(0)[:-2] / n) for n, sse in here])
        out["levels"][name] = {"sections": len(here), "share": {st: np.quantile(sh[:, i], Q) for i, st in enumerate(LEVEL_STEPS)}, "seconds": {st: np.quantile(sec[:, i], Q) for i, st in enumerate(LEVEL_STEPS)}}
        print(f"level {name}: {len(here)} sections; explains (median section) " + ", ".join(f"{st} {np.median(sh[:, i]):.1%}" for i, st in enumerate(LEVEL_STEPS[1:], 1)) + f"; error {np.median(sec[:, 0]):.1f} -> {np.median(sec[:, -1]):.1f} s", flush=True)
    save("predict", out, __file__, days, LEFT_OUT, cap=CAP, least_buses=LEAST, sections_before=BEFORE, road_buses=ROAD, road_minutes=ROAD_MIN, least_buses_per_half=LEAST_SECTION, least_buses_per_level_half=LEAST_LEVEL, levels=STATES)


if __name__ == "__main__":
    main()

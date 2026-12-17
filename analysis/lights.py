"""Is it the traffic lights that make one bus slower than the next?

A light comes back to the same point every cycle. So two buses that reach it a whole cycle apart should have the same luck, and two buses
half a cycle apart should not. Nothing else that slows a bus (passengers, the driver, traffic) keeps such a clock.

We take pairs of buses of any lines on the same section and day, by the seconds between their arrivals at its first stop, and correlate how much
slower each was than the other buses of its half hour, after taking away what is usual for its line. From every correlation we take the one we get when the times
are dealt out at random among the buses of the half hour. Buses report about once a minute, so as a check we also take only pairs that report at
different moments of the minute: if the reports made the pattern, it would not be there. Per section, the cycle is looked for on every other day and tested on the days between.

Uses the buses and sections that two_groups.py wrote down.

uv run python analysis/lights.py
"""

import numpy as np
import polars as pl
from departures import CAP, LEFT_OUT, ordinary_days
from provenance import save
from two_groups import ENDS, SAMPLE

STEP, FAR, OTHERS, NEXT = 10, 300, 5, 12  # seconds; buses in the half hour; how many buses ahead to look
CYCLES = np.arange(70, 160, STEP)  # where a cycle is looked for
CLEARLY, LEAST_PAIRS, BLOCKS = 2, 2000, 7
PERIODS = {"6–10": (0, 8), "10–14": (8, 16), "14–19": (16, 26), "19–23": (26, 34)}  # half hours from 6:00
OUT_OF_STEP = 15  # seconds of the minute between the reports of the two buses


def buses(rng):
    r = pl.read_parquet(ENDS / "*.parquet").drop_nulls().with_columns(t=(pl.col("b") - pl.col("a")).cast(pl.Float64)).filter(pl.col("t") > 0)
    cell = ["section_id", "day", "bin"]
    r = r.with_columns(x=pl.col("t").log()).with_columns(x=pl.col("x") - pl.col("x").mean().over("section_id", "line"), n=pl.len().over(cell)).filter(pl.col("n") > OTHERS)
    n, x = pl.col("n"), pl.col("x")
    r = r.with_columns(x=(x - x.mean().over(cell)) * (n / (n - 1)).sqrt()).filter(x.abs() < 1.5)
    r = r.sort(*cell, "moment", "line", "t").with_columns(tick=(pl.col("moment") + (pl.col("a1") - pl.col("a")).cast(pl.Float64)) % 60)
    place = r.select(pl.int_range(pl.len()).alias("i"), *cell, u=pl.Series(rng.random(len(r)))).sort(*cell, "u")["i"].to_numpy()
    return r.with_columns(dealt=pl.Series(r["x"].to_numpy()[place])).sort("section_id", "day", "moment", "line", "t")


def pairs(r, *keep):
    """Sums of products by section, day and seconds between the two buses."""
    ahead = lambda c, i: pl.col(c).shift(-i).over("section_id", "day")
    out = []
    for i in range(1, NEXT + 1):
        j = r.with_columns(apart=ahead("moment", i) - pl.col("moment"), x2=ahead("x", i), dealt2=ahead("dealt", i), tick2=ahead("tick", i), same=(ahead("t", i) == pl.col("t")) & (ahead("a1", i) == pl.col("a1"))).filter(pl.col("apart") < FAR, ~pl.col("same"))  # the same bus may be recorded under two rides
        out.append(j.select("section_id", "day", "bin", step=pl.col("apart") // STEP, p=pl.col("x") * pl.col("x2"), more=pl.col("x") * pl.col("x2") - pl.col("dealt") * pl.col("dealt2"), out_of_step=((pl.col("tick2") - pl.col("tick") + 30) % 60 - 30).abs() > OUT_OF_STEP))
    return pl.concat(out)


def curve(p, variance, n_days):
    """Correlation by seconds apart, above that of times dealt out at random, with the error from leaving out a seventh of the days at a time."""
    s = np.zeros((n_days, FAR // STEP, 2))
    for d, k, total, c in p.group_by("day", "step").agg(pl.col("more").sum(), pl.len()).rows():
        s[d, k] = total, c
    of = lambda v: v[..., 0].sum(0) / np.maximum(v[..., 1].sum(0), 1) / variance
    rest = np.array([of(s[np.arange(n_days) % BLOCKS != b]) for b in range(BLOCKS)])
    return {"correlation": of(s), "error": np.sqrt((BLOCKS - 1) / BLOCKS * ((rest - rest.mean(0)) ** 2).sum(0)), "pairs": s[..., 1].sum(0)}


def by_section(r, p, n_days):
    """For every section: the cycle that fits best on the one half of the days, and on the other half the correlation a cycle apart less that half a cycle off."""
    rows = []
    variance = dict(r.group_by("section_id").agg(pl.col("x").var()).rows())
    for (section,), g in p.group_by("section_id", maintain_order=True):
        if len(g) < LEAST_PAIRS:
            continue
        s = np.zeros((n_days, FAR // STEP, 2))
        np.add.at(s, (g["day"].to_numpy(), g["step"].to_numpy()), np.column_stack([g["p"].to_numpy(), np.ones(len(g))]))
        s[..., 0] /= variance[section]

        def contrast(v, cycle):  # the mean within 10 s of the cycle, less the mean within 10 s of a half and of one and a half
            mean = lambda at: (w := v[:, max(at // STEP - 1, 0) : at // STEP + 1].sum((0, 1)))[0] / max(w[1], 1)
            return mean(cycle) - (mean(cycle // 2 // STEP * STEP) + mean(cycle * 3 // 2 // STEP * STEP)) / 2

        half = np.arange(n_days) % 2
        found = []
        for h in (0, 1):
            cycle = int(max(CYCLES, key=lambda c: contrast(s[half == h], int(c))))
            test = np.flatnonzero(half != h)
            each = np.array([contrast(s[test[np.arange(len(test)) % BLOCKS != b]], cycle) for b in range(BLOCKS)])
            found.append((cycle, contrast(s[test], cycle), np.sqrt((BLOCKS - 1) / BLOCKS * ((each - each.mean()) ** 2).sum())))
        size, error = np.mean([f[1] for f in found]), np.hypot(found[0][2], found[1][2]) / 2
        rows.append([int(section), found[0][0], found[1][0], float(size), float(error), len(g)])
    return rows


def main():
    days = ordinary_days()
    assert len(list(ENDS.glob("*.parquet"))) == len(days), "run two_groups.py first"
    r = buses(np.random.default_rng(0))
    p = pairs(r)
    variance, n = r["x"].var(), len(days)
    out = {
        "step": STEP, "sections": r["section_id"].n_unique(), "buses": len(r), "all": curve(p, variance, n), "out_of_step": curve(p.filter("out_of_step"), variance, n),
        "by_period": {k: curve(p.filter(pl.col("bin").is_between(a, b - 1)), r.filter(pl.col("bin").is_between(a, b - 1))["x"].var(), n) for k, (a, b) in PERIODS.items()},
    }  # fmt: skip
    rows = out["by_section"] = by_section(r, p, n)
    v = np.array(rows, float)
    sure = v[:, 3] > CLEARLY * v[:, 4]
    agree = np.abs(v[:, 1] - v[:, 2]) <= STEP
    out["share_clear"], out["share_against"], out["tested"] = float(sure.mean()), float((v[:, 3] < -CLEARLY * v[:, 4]).mean()), len(v)
    out["cycles"] = np.bincount(((v[sure & agree, 1] + v[sure & agree, 2]) / 2 // STEP).astype(int), minlength=17)
    for k in ("all", "out_of_step"):
        print(k, " ".join(f"{i * STEP}:{c:+.2f}±{e:.2f}" for i, (c, e) in enumerate(zip(out[k]["correlation"], out[k]["error"]))))
    for k, c in out["by_period"].items():
        print(k, " ".join(f"{i * STEP}:{v:+.2f}" for i, v in enumerate(c["correlation"])))
    print({k: out[k] for k in ("sections", "buses", "tested", "share_clear", "share_against")}, out["cycles"], "agree", agree.mean(), "strongest", v[np.argsort(-v[:, 3])][:8].round(2).tolist())
    save("lights", out, __file__, days, LEFT_OUT, cap=CAP, sections_sampled=SAMPLE, least_others=OTHERS, out_of_step_s=OUT_OF_STEP, least_pairs=LEAST_PAIRS)


if __name__ == "__main__":
    main()

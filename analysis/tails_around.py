"""Are the tails in a heavy jam the tails of buses on a jammed road, or of half hours in which the road changed?

tails.py and families.py give each bus the congestion of its half hour, from the other buses of that half hour. The top class, over 2.5,
holds everything from 2.5 to 15 times the free road, and the road changes within half an hour. So a bus that met a quicker moment of a
jammed half hour adds to the fast tail, and sorting by the class could make a fast tail at the top and a slow one at the bottom with no
change in how buses behave. Here each bus gets instead the road around it: the other buses of its section within AROUND_MIN minutes
before or after it, at least AROUND_LEAST of them, the bus itself left out (stretches.around). And the top is split finer (CLASSES).
Per section and class, for both ways of labelling (at least LEAST buses on LEAST_DAYS days), in seconds from the class's median:
  the tails      the 1st, 5th, 95th and 99th percentiles
  the lean       (q95 + q05 - 2 q50) / (q95 - q05): above 0 a longer slow side, below 0 a longer fast side
  near free      the share of buses under NEAR_FREE times the free road
Then the quantiles over sections, also on only the sections that have the class both ways.

uv run python analysis/tails_around.py        (reads the stretches of stretches.py)
"""

import numpy as np
import polars as pl
import stretches
from departures import CAP, LEFT_OUT, ordinary_days
from provenance import save
from stretches import AROUND_LEAST, AROUND_MIN, LEAST_IN, PIECES

CLASSES = [1.1, 1.25, 1.5, 1.8, 2.5, 3.5, 5.0]
NAMES = ["under 1.1", "1.1–1.25", "1.25–1.5", "1.5–1.8", "1.8–2.5", "2.5–3.5", "3.5–5", "over 5"]
LEAST, LEAST_DAYS, NEAR_FREE = 200, 10, 1.25
Q = (0.1, 0.25, 0.5, 0.75, 0.9)
WAYS = {"half hour": "now", "around": "road_now"}


def per_section(r, level):
    s = r.filter(pl.col(level).is_not_null()).with_columns(c=pl.col(level).cut(CLASSES).to_physical().cast(pl.Int8))
    s = s.filter(pl.len().over("key", "c") >= LEAST, pl.col("day").n_unique().over("key", "c") >= LEAST_DAYS)
    q = lambda p: pl.col("x").quantile(p, "linear")
    g = s.group_by("key", "c").agg(pl.len(), q01=q(0.01), q05=q(0.05), q50=q(0.5), q95=q(0.95), q99=q(0.99), near=(pl.col("x") < NEAR_FREE * pl.col("free").exp()).mean())
    return g.with_columns(late_99=pl.col("q99") - pl.col("q50"), late_95=pl.col("q95") - pl.col("q50"), early_95=pl.col("q50") - pl.col("q05"), early_99=pl.col("q50") - pl.col("q01"),
                          lean=(pl.col("q95") + pl.col("q05") - 2 * pl.col("q50")) / (pl.col("q95") - pl.col("q05")))  # fmt: skip


COLUMNS = ["q50", "late_95", "late_99", "early_95", "early_99", "lean", "near"]


def summary(v):
    return {NAMES[c]: {"sections": g.height, **{k: np.quantile(g[k], Q) for k in COLUMNS}} for (c,), g in sorted(v.group_by("c")) if g.height >= 20}


def main():
    days = ordinary_days()
    stretches.ensure(days)
    found = {w: [] for w in WAYS}
    for b in stretches.pieces(PIECES):
        r = stretches.prepare(stretches.read(1, days, b, ["ride", "start_s", "bin", "t"]), len(days)).collect()
        r = stretches.around(r)
        for w, level in WAYS.items():
            found[w].append(per_section(r, level))
    found = {w: pl.concat(v) for w, v in found.items()}
    out = {"classes": NAMES, "ways": {w: summary(v) for w, v in found.items()}}
    both = found["half hour"].join(found["around"], on=["key", "c"], suffix="_around")
    out["same_sections"] = {NAMES[c]: {"sections": g.height, **{f"{k}{s}": np.quantile(g[k + s], Q) for k in COLUMNS for s in ("", "_around")}} for (c,), g in sorted(both.group_by("c")) if g.height >= 20}
    for name, v in out["same_sections"].items():
        print(f"{name:9s} {v['sections']:5d} sections, half hour / around: median {v['q50'][2]:.0f}/{v['q50_around'][2]:.0f} s; 99% late +{v['late_99'][2]:.0f}/+{v['late_99_around'][2]:.0f}; 95% late +{v['late_95'][2]:.0f}/+{v['late_95_around'][2]:.0f};"
              f" 5% early -{v['early_95'][2]:.0f}/-{v['early_95_around'][2]:.0f}; 1% early -{v['early_99'][2]:.0f}/-{v['early_99_around'][2]:.0f}; lean {v['lean'][2]:+.2f}/{v['lean_around'][2]:+.2f}; near free {v['near'][2]:.1%}/{v['near_around'][2]:.1%}")  # fmt: skip
    save("tails_around", out, __file__, days, LEFT_OUT, cap=CAP, classes=CLASSES, least_buses=LEAST, least_days=LEAST_DAYS, near_free=NEAR_FREE, around_minutes=AROUND_MIN, around_least=AROUND_LEAST, least_in_half_hour=LEAST_IN)


if __name__ == "__main__":
    main()

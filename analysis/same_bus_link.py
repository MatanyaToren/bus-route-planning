"""Does a bus that is slow on one stretch stay slow on a nearby one, once the congestion of both stretches is known?

Congestion of each stretch is judged from other buses within 15 minutes, against its daily median. The two stretches are one
section apart, so they share no estimated stop time, whose error would link them.

uv run python analysis/same_bus_link.py --days 2026-12-15
"""

import numpy as np
import polars as pl
from common import GROUP, SECTIONS, by_place, centred, later, timed_stops, with_interval

from transit.days import days_from_command_line

STATES, EDGES = ["clear", "usual", "slow"], np.log([0.85, 1.15])
NEAR_S, K, SECOND, LAST = 900, SECTIONS, SECTIONS + 1, 2 * SECTIONS + 1


def both_stretches(day):
    time = lambda a, b: (later("stop_time", b) - later("stop_time", a)).dt.total_seconds()
    road = lambda a, b: later("along_road_m", b) - later("along_road_m", a)
    return (
        timed_stops(day)
        .with_columns(
            stops=pl.concat_list([later("stop_code", k) for k in range(LAST + 1)]).hash(),
            s1=time(0, K), s2=time(SECOND, LAST), m1=road(0, K), m2=road(SECOND, LAST), road_m=road(0, LAST), t2=later("t", SECOND),
            unbroken=later("stop_sequence", LAST) - pl.col("stop_sequence") == LAST,
            gap=pl.max_horizontal(*[later("report_gap_s", k) for k in (0, K, SECOND, LAST)]),
        )
        .filter(
            ~pl.col("starts_here"), "unbroken", pl.col("m1").is_between(800, 5000), pl.col("m2").is_between(800, 5000),
            pl.col("gap") < 150, pl.col("s1") > 30, pl.col("s2") > 30,
        )
        .with_columns(key=GROUP, x1=pl.col("s1").cast(pl.Float64).log(), x2=pl.col("s2").cast(pl.Float64).log())
        .filter(pl.len().over("key") >= 80)
    )  # fmt: skip


def measure(day):
    rows = []
    for n, (_, g) in enumerate(both_stretches(day).sort("key", "t").group_by("key", maintain_order=True)):
        x1, x2, t1, t2 = (g[c].to_numpy() for c in ("x1", "x2", "t", "t2"))
        near1, near2 = (np.abs(t[:, None] - t[None]) <= NEAR_S for t in (t1, t2))
        for near in (near1, near2):
            np.fill_diagonal(near, False)
        for i in np.flatnonzero((near1.sum(1) >= 3) & (near2.sum(1) >= 3) & (g["h"].to_numpy() >= 6)):
            c1, c2 = np.median(x1[near1[i]]) - np.median(x1), np.median(x2[near2[i]]) - np.median(x2)
            rows.append((n, g["cell_y"][0] * 100000 + g["cell_x"][0], c1, c2, x1[i], x2[i]))
    pair, place, c1, c2, x1, x2 = np.array(rows).T
    state = np.digitize(c1, EDGES) * 3 + np.digitize(c2, EDGES)
    (x1, size), (x2, _) = centred(x1, pair * 10 + state), centred(x2, pair * 10 + state)
    ok = size >= 5
    sums = by_place(place[ok], state[ok], 9, (x1 * x2)[ok], (x1**2)[ok], (x2**2)[ok])
    est, low, high = with_interval(sums, lambda s: s[:, 0] / np.sqrt(s[:, 1] * s[:, 2]))
    return {"estimate": est.tolist(), "low": low.tolist(), "high": high.tolist()}


def main():
    for day in days_from_command_line(__doc__):
        r = measure(day)
        est, low, high = r["estimate"], r["low"], r["high"]
        print(f"\n{day}: correlation [90% interval], rows: first stretch, columns: second")
        for a in range(3):
            print(f"  {STATES[a]:6s}" + "  ".join(f"{STATES[b]}: {est[a * 3 + b]:.2f} [{low[a * 3 + b]:.2f}, {high[a * 3 + b]:.2f}]" for b in range(3)))


if __name__ == "__main__":
    main()

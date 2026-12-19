"""Does a bus that is slow on one stretch stay slow on a nearby one, once the congestion of both stretches is known?

Congestion of each stretch is judged from other buses within 15 minutes, against its daily median. The two stretches are one
section apart, so they share no estimated stop time, whose error would link them. Both are runs of three sections of the stretch cache
(common.stretches), at all hours, with times to the second.

uv run python analysis/same_bus_link.py --days 2026-12-15
"""

import numpy as np
import polars as pl
from common import SECTIONS, by_place, centred, stretches, with_interval

from transit.days import days_from_command_line

STATES, EDGES = ["clear", "usual", "slow"], np.log([0.85, 1.15])
NEAR_S, SECOND = 900, SECTIONS + 1  # the second stretch starts one section after the first ends


def both_stretches(day):
    """Rides over two stretches of the cache one section apart: both 800 to 5000 m long and over 30 s, report gaps under 150 s at all four
    ends. `key` is the pair of stretches."""
    one = stretches(day, most_gap_s=150)
    two = one.select("ride", "pattern_id", seq=pl.col("seq") - SECOND, key2="key", x2="x", t2="start_s")
    return (
        one.join(two, on=["ride", "pattern_id", "seq"]).rename({"x": "x1", "start_s": "t"})
        .with_columns(key=pl.struct("key", "key2").hash()).filter(pl.len().over("key") >= 80)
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

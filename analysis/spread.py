"""How alike are two buses on the same stretch, by the time between them? And does bus-to-bus scatter depend on congestion?

uv run python analysis/spread.py --days 2026-12-15
"""

import numpy as np
import polars as pl
from common import stretches

from transit.days import days_from_command_line

GAPS = [0, 5, 10, 20, 30, 45, 60, 90, 120, 180]
LEVELS = [0.5, 0.7, 0.85, 1.15, 1.5, 2, 4]


def measure(day):
    rides = stretches(day, least_m=1200).filter(pl.len().over("key") >= 100)
    pairs, scatter = [], []
    for _, g in rides.sort("key", "start_s").group_by("key", maintain_order=True):
        t, x = g["start_s"].to_numpy() / 60, g["x"].to_numpy()  # minutes, to the second
        i, j = np.triu_indices(len(t), 1)
        bin_, half = np.digitize(t[j] - t[i], GAPS) - 1, (x[j] - x[i]) ** 2 / 2
        pairs.append([half[bin_ == b].mean() if (bin_ == b).sum() >= 20 else np.nan for b in range(len(GAPS) - 1)])
        near = np.abs(t[:, None] - t[None]) <= 10
        np.fill_diagonal(near, False)
        for k in np.flatnonzero(near.sum(1) >= 4):
            level = np.median(x[near[k]])
            scatter.append((level - np.median(x), x[k] - level))
    level, rest = np.array(scatter).T
    by_level = []
    for a, b in zip(LEVELS, LEVELS[1:]):
        low, high = np.quantile(rest[(level >= np.log(a)) & (level < np.log(b))], [0.1, 0.9])
        by_level.append((high - low) / 2.563)
    return {"stretches": len(pairs), "by_gap": np.sqrt(np.nanmean(pairs, 0)).tolist(), "by_level": by_level}


def main():
    for day in days_from_command_line(__doc__):
        r = measure(day)
        print(f"\n{day}: {r['stretches']} stretches. Typical difference between two buses, log scale")
        print("  " + "  ".join(f"{a}-{b} min {v:.3f}" for a, b, v in zip(GAPS, GAPS[1:], r["by_gap"])))
        print("  Scatter around the buses within 10 min, by how slow the road is against its daily median")
        print("  " + "  ".join(f"x{a}-{b}: {v:.3f}" for a, b, v in zip(LEVELS, LEVELS[1:], r["by_level"])))


if __name__ == "__main__":
    main()

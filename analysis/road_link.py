"""When one stretch is slow, how slow is a touching one, seen through different buses of any line?

The slope of one stretch's log travel time on the other's congestion, by that congestion. Congestion is measured from the
evening level of the same stretch (21:00 to 23:59), and buses count as near each other to the second. Buses are split into four groups that never mix: one is timed on the first stretch; on the second, one
sets the bin and two give the slope, so the noise of single buses does not weaken it. Stretches over 8 km apart are
the control: they can only share the city's daily rhythm.

uv run python analysis/road_link.py --days 2026-12-15
"""

import numpy as np
import polars as pl
from common import by_place, centred, stretches, with_interval

from transit.days import days_from_command_line

EDGES, NAMES = np.log([1.1, 1.3, 1.6]), ["near empty", "1.1-1.3", "1.3-1.6", "over 1.6"]
NEAR_S, FAR_CELLS = 600, 4


def compare(rng, stretch, pairs):
    rows = []
    for n, (j, i) in enumerate(pairs):
        a, b = stretch[j], stretch[i]
        near = np.abs(b["start_s"][:, None] - a["start_s"][None]) <= NEAR_S
        for r in range(4):
            mine = (b["group"] == r) & (b["h"] >= 6)
            level, count = [], []
            for g in (1, 2, 3):
                use = near[mine] & (a["group"] == (r + g) % 4)
                count.append(use.sum(1))
                level.append(use @ a["c"] / np.maximum(count[-1], 1))
            ok = (count[0] >= 2) & (count[1] >= 1) & (count[2] >= 1)
            same = np.ones(ok.sum())
            rows.append(np.c_[n * same, (a["cell"][0] * 100000 + a["cell"][1]) * same, *(v[ok] for v in level), b["c"][mine][ok]])
    return np.concatenate(rows)


def measure(day):
    rng = np.random.default_rng(1)  # draws the far stretches from the list of stretches, so that list must have a fixed order
    rides = stretches(day).sort("key").with_columns(evening=pl.col("h").is_in([21, 22, 23]))
    rides = rides.filter(pl.len().over("key") >= 150, pl.col("evening").sum().over("key") >= 12)
    rides = rides.with_columns(c=pl.col("x") - pl.col("x").filter(pl.col("evening")).median().over("key"), group=pl.col("ride").hash(7) % 4)
    stretch, starting = {}, {}
    for (key,), g in rides.group_by("key", maintain_order=True):
        stretch[key] = {c: g[c].to_numpy() for c in ("start_s", "c", "h", "group")} | {"cell": (g["cell_y"][0], g["cell_x"][0]), "ends": g["last_stop"][0]}
        starting.setdefault(g["first_stop"][0], []).append(key)
    keys = list(stretch)
    touching = [(j, i) for j in keys for i in starting.get(stretch[j]["ends"], [])]
    far = []
    for j, _ in touching:
        for k in rng.integers(0, len(keys), 20):
            if max(abs(p - q) for p, q in zip(stretch[keys[k]]["cell"], stretch[j]["cell"])) >= FAR_CELLS:
                far.append((j, keys[k]))
                break
    found = {"stretches": len(keys), "touching": len(touching)}
    for name, pairs in (("touching, downstream", touching), ("touching, upstream", [(i, j) for j, i in touching]), ("over 8 km apart", far)):
        pair, place, sets_bin, one, two, y = compare(rng, stretch, pairs).T
        bin_ = np.digitize(sets_bin, EDGES)
        (one, size), (two, _), (y, _) = (centred(v, pair * 10 + bin_) for v in (one, two, y))
        ok = size >= 4
        sums = by_place(place[ok], bin_[ok], 4, ((one + two) * y)[ok], (2 * one * two)[ok])
        est, low, high = with_interval(sums, lambda s: s[:, 0] / s[:, 1])
        found[name] = [est.tolist(), low.tolist(), high.tolist()]
    return found


def main():
    for day in days_from_command_line(__doc__):
        r = measure(day)
        print(f"\n{day}: {r.pop('stretches')} stretches, {r.pop('touching')} touching pairs. Slope [90% interval], by congestion on the other stretch")
        for name, (est, low, high) in r.items():
            print(f"  {name:22s}" + "  ".join(f"{NAMES[b]}: {est[b]:.2f} [{low[b]:.2f}, {high[b]:.2f}]" for b in range(4)))


if __name__ == "__main__":
    main()

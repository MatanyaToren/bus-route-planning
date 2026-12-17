"""How uncertain is a coming bus, given what the buses before it have just shown?

For every bus: its log travel time less the usual of that section and half hour (from the other days), against the mean departure of the
buses on the same section one or four half hours earlier, the same day. Then the spread of the coming buses, split into
  luck    the spread between buses of one half hour
  state   what stays unknown about the road: the rest
a comparison with the usual spread of the very same sections and half hours on the other days, since some are always erratic;
and the test of a forecast of fixed width: the best straight-line forecast, with the width that is right on average for that usual
congestion. If the width may really be fixed, 5% of the buses exceed its 95% limit whatever the last buses showed.

uv run python analysis/spread_ahead.py
"""

import json

import numpy as np
import polars as pl
import departures
from departures import load, ordinary_days, rides_of, usual

from transit.config import DATA_DIR

CLIP = departures.CLIP = np.log(15)  # looser than elsewhere: a cap at four times the median cuts off the slow buses of a jam
LAGS = {1: "the next half hour", 4: "two hours later"}
STATES = ["usually clear (under 1.25)", "in between", "usually congested (over 1.5)"]
SEEN = np.array([-0.2, -0.1, -0.03, 0.03, 0.1, 0.2, 0.4])
LEAST = 4  # buses that show the state
GRID = np.linspace(-4, 4, 3201)


def quantile(h, q):
    return GRID[np.minimum(np.searchsorted(np.cumsum(h) / h.sum(), q), len(GRID) - 1)]


def main():
    days = ordinary_days()
    data = load(days)
    short = [rides_of(d, data.on_patterns).select(pl.col("section_id").cast(pl.Int32), pl.col("x").cast(pl.Float32)) for d in days]
    medians = pl.concat(short).group_by("section_id").agg(c=pl.col("x").median())
    del short
    total, count = data.total.sum(0).astype(float), data.count.sum(0).astype(float)
    mean = np.where(count > 0, total / np.maximum(count, 1), np.nan)
    rest = (count > 0).sum(2, keepdims=True) - (count > 0)
    others = np.where(rest >= 8, (np.nansum(mean, axis=2, keepdims=True) - np.nan_to_num(mean)) / np.maximum(rest, 1), np.nan)
    above = np.exp(usual(data)[1])
    state = np.where(np.isfinite(above), np.digitize(above, [1.25, 1.5]), -1)
    seen = np.where(count >= LEAST, mean - others, np.nan)
    shape = (len(LAGS), len(STATES), len(SEEN) + 1)
    index = data.sections.select(pl.col("section_id").cast(pl.Int32), "s")

    def each_day():
        for k, d in enumerate(days):
            r = rides_of(d, data.on_patterns).select(pl.col("section_id").cast(pl.Int32), "bin", "x").join(medians, on="section_id").join(index, on="section_id")
            s, b, x = r["s"].to_numpy(), r["bin"].to_numpy(), (r["x"] - r["c"]).clip(-CLIP, CLIP).to_numpy()
            for j, lag in enumerate(LAGS):
                before = np.where(b >= lag, seen[s, np.maximum(b - lag, 0), k], np.nan)
                y = x - others[s, b, k]
                ok = np.isfinite(before) & np.isfinite(y) & (state[s, b] >= 0) & (count[s, b, k] >= 2)
                yield j, s[ok], b[ok], k, state[s[ok], b[ok]], before[ok], y[ok]

    # How far buses of this section and half hour usually are from their usual, squared, on the other days.
    square, number = np.zeros(count.shape, np.float32), np.zeros(count.shape, np.float32)
    for j, s, b, k, _, _, y in each_day():
        if j == 0:
            np.add.at(square, (s, b, k), y**2), np.add.at(number, (s, b, k), 1)
    other_number = number.sum(2, keepdims=True) - number
    own_usual = np.where(other_number >= 60, (square.sum(2, keepdims=True) - square) / np.maximum(other_number, 1), np.nan)
    against = np.zeros((*shape, 2))

    hist, luck, fits = np.zeros((*shape, len(GRID))), np.zeros((*shape, 2)), np.zeros((len(LAGS), len(STATES), 5))
    moments = np.zeros((*shape, 4))
    for j, s, b, k, c, before, y in each_day():
        part = np.digitize(before, SEEN)
        np.add.at(hist, (j, c, part, np.digitize(y, GRID).clip(max=len(GRID) - 1)), 1)
        off = y - (mean[s, b, k] - others[s, b, k])
        n = count[s, b, k]
        for q, v in enumerate((off**2 * n / (n - 1), np.ones(len(y)))):
            np.add.at(luck[..., q], (j, c, part), v)
        for q, v in enumerate((np.ones(len(y)), before, y, y**2)):
            np.add.at(moments[..., q], (j, c, part), v)
        for q, v in enumerate((np.ones(len(y)), before, y, before**2, before * y)):
            np.add.at(fits[..., q], (j, c), v)
    n, sx, sy, sxx, sxy = np.moveaxis(fits, -1, 0)
    slope = (n * sxy - sx * sy) / (n * sxx - sx**2)
    start = (sy - slope * sx) / n

    errors = np.zeros_like(hist)
    for j, s, b, k, c, before, y in each_day():
        e, w = y - start[j, c] - slope[j, c] * before, own_usual[s, b, k]
        there = np.isfinite(w)
        for q, v in enumerate((e**2, w)):
            np.add.at(against[..., q], (j, c[there], np.digitize(before[there], SEEN)), v[there])
        np.add.at(errors, (j, c, np.digitize(before, SEEN), np.digitize(y - start[j, c] - slope[j, c] * before, GRID).clip(max=len(GRID) - 1)), 1)

    edges = ["under -0.2", *(f"{a:+.2f} to {b:+.2f}" for a, b in zip(SEEN[:-1], SEEN[1:])), "over +0.4"]
    rows = []
    print(f"\n{len(days)} days. 'Seen': mean departure of the last buses. All in logs (0.1 is about 10%)")
    for j, name in enumerate(LAGS.values()):
        for c, where in enumerate(STATES):
            limit, low = quantile(errors[j, c].sum(0), 0.95), quantile(errors[j, c].sum(0), 0.05)
            print(f"\n{name}, {where}. Straight-line forecast passes on {slope[j, c]:.2f} of what was seen")
            print(f"  {'seen':16s} {'buses':>10s} {'10%':>6s} {'half':>6s} {'90%':>6s} {'95%':>6s}   {'spread':>6s} {'luck':>6s} {'state':>6s}   beyond the fixed 95% limit, under the 5% one   width against the same sections' usual")
            for p, edge in enumerate(edges):
                m = hist[j, c, p].sum()
                if m < 3000:
                    continue
                q = [quantile(hist[j, c, p], v) for v in (0.1, 0.5, 0.9, 0.95)]
                var = moments[j, c, p, 3] / m - (moments[j, c, p, 2] / m) ** 2
                own = luck[j, c, p, 0] / luck[j, c, p, 1]
                e = errors[j, c, p]
                over, under = e[GRID > limit].sum() / m, e[GRID <= low].sum() / m
                ratio = (against[j, c, p, 0] / against[j, c, p, 1]) ** 0.5
                rows.append({"against_own": ratio, "when": name, "where": where, "seen": edge, "buses": m, "quantiles": q, "spread": var**0.5, "luck": own**0.5, "state": max(var - own, 0) ** 0.5, "over": over, "under": under})
                print(f"  {edge:16s} {m:10,.0f} " + " ".join(f"{v:+6.2f}" for v in q) + f"   {var**0.5:6.2f} {own**0.5:6.2f} {max(var - own, 0) ** 0.5:6.2f}   {over:6.1%} {under:6.1%}    x{ratio:.2f}")
    (DATA_DIR / "analysis" / "spread_ahead.json").write_text(json.dumps({"days": [str(d) for d in days], "rows": rows}, indent=1))


if __name__ == "__main__":
    main()

"""Which half hours of different days are alike: those at the same time of day, or those at the same congestion? Each section by itself, in seconds.

This is shown once, and it is why everything else compares days by congestion. Every half hour of a day gets its congestion from every
other one of its buses (by_congestion.periods, split), and only the remaining buses are measured, so that the luck of a bus cannot set the
congestion of its own half hour. The same buses are then grouped in two ways:
  the same time of day     one half hour of the day, over the days
  the same congestion      one level of congestion (stretches.STATES), over all half hours of all days
A half hour of a day counts when at least LEAST_LEFT buses remain to be measured, and a group when it has at least LEAST_DAYS days. Only
half hours in a group of both kinds are used. Per section:
  half hours differ        the standard deviation between the true mean times of the half hours of a group: the variance of their means, less
                           the variance between buses of one half hour over their number (what the luck of a few buses adds)
The same for the section's slowest half hour of the day alone, against the level of congestion that is most common in it.
Then every half hour is compared with the half hours of the OTHER days in its two groups, by how congested it was itself:
  off                      how far its true mean time typically is from their mean (root of the mean square, less the luck of its few buses)
  above                    the shift: how many seconds it is above their mean, on average (below 0: under it)
  spread                   how far single half hours scatter around that shift (root of off squared less above squared): off^2 = above^2 + spread^2
                           on each section, but medians over sections do not add up like that, so the parts are given separately

uv run python analysis/same_hour_or_level.py        (reads the stretches of stretches.py)
"""

import numpy as np
import polars as pl
import stretches
from by_congestion import periods
from departures import BIN_MIN, CAP, FIRST_MIN, LEFT_OUT, ordinary_days
from provenance import save
from stretches import LEAST_IN, PIECES, STATES, STATE_NAMES, signed_root

LEAST_LEFT, LEAST_DAYS, LEAST_CELLS, LEAST_AT_LEVEL = 2, 10, 100, 20  # half hours of a section over all days, in all and at one level
Q = (0.1, 0.25, 0.5, 0.75, 0.9)
WAYS = {"time of day": ["key", "bin"], "congestion": ["key", "state"]}


def differ(cells, by):
    """Per section: the variance between the true means of the half hours of a group, every half hour counting the same, whichever its group."""
    g = cells.group_by(by).agg(v=pl.col("m").var() - (pl.col("v") / pl.col("n")).mean(), free=pl.len() - 1, level=pl.col("m").mean())
    return g.group_by("key").agg(v=(pl.col("v") * pl.col("free")).sum() / pl.col("free").sum())


def against_others(cells):
    """Per section and level: how far a half hour is from the mean of the other days' half hours of each of its two groups."""
    out = []
    for name, by in WAYS.items():
        day = [*by, "day"]
        c = cells.with_columns(s=pl.col("m").sum().over(by) - pl.col("m").sum().over(day), k=pl.len().over(by) - pl.len().over(day))
        c = c.with_columns(d=pl.col("m") - pl.col("s") / pl.col("k"))
        g = c.group_by("key", "state").agg(pl.len(), v=(pl.col("d") ** 2 - pl.col("v") / pl.col("n")).mean(), above=pl.col("d").mean())
        out.append(g.filter(pl.col("len") >= LEAST_AT_LEVEL).with_columns(way=pl.lit(name)))
    return pl.concat(out)


def measure(days, buckets):
    r, _ = periods(1, days, buckets, split=True)
    cell = ["key", "bin", "day"]
    r = r.filter(pl.len().over(cell) >= LEAST_LEFT)
    for _ in range(2):  # a half hour must stay in a group of both kinds
        r = r.filter(*(pl.col("day").n_unique().over(by) >= LEAST_DAYS for by in WAYS.values()))
    cells = r.group_by(*cell, "state", "now").agg(m=pl.col("x").mean(), v=pl.col("x").var(), n=pl.len())
    cells = cells.filter(pl.len().over("key") >= LEAST_CELLS)
    r = r.join(cells.select(cell), on=cell, how="semi")
    usual = cells.group_by("key", "bin").agg(m=pl.col("m").mean(), common=pl.col("state").mode().max())
    slowest = usual.sort("m").group_by("key", maintain_order=True).last().select("key", "bin", "common")
    at = {"time of day": slowest.select("key", "bin"), "congestion": slowest.select("key", state="common")}
    out = []
    for name, by in WAYS.items():
        for part, c in {"all": cells, "slowest": cells.join(at[name], on=by, how="semi")}.items():
            out.append(differ(c, by).with_columns(way=pl.lit(name), part=pl.lit(part)))
    return pl.concat(out), cells, against_others(cells), r.group_by("key").agg(buses=pl.len(), jammed=(pl.col("state") == len(STATES)).sum())


def main():
    days = ordinary_days()
    stretches.ensure(days)
    found = [measure(days, b) for b in stretches.pieces(PIECES)]
    v, sizes = pl.concat([f[0] for f in found]), pl.concat([f[3] for f in found])
    out = {"levels": STATE_NAMES, "sections": v["key"].n_unique(), "buses": int(sizes["buses"].sum())}
    for part in ("all", "slowest"):
        here = v.filter(pl.col("part") == part).drop("part").filter(pl.len().over("key") == 2).drop_nulls()
        wide = here.pivot("way", index="key", values="v")
        row = out[part] = {"sections": wide.height}
        for name in WAYS:
            row[name] = np.quantile(signed_root(wide[name].to_numpy()), Q)
        row["closer"] = float((wide["congestion"] < wide["time of day"]).mean())  # sections where half hours of the same congestion are more alike
        print(part, row)
    off, out["by_level"] = pl.concat([f[2] for f in found]), {}
    for i, level in enumerate(STATE_NAMES):
        wide = off.filter(pl.col("state") == i).pivot("way", index="key", values=["v", "above"]).drop_nulls()
        row = out["by_level"][level] = {"sections": wide.height, "closer": float((wide["v_congestion"] < wide["v_time of day"]).mean())}
        for name in WAYS:
            v, above = wide[f"v_{name}"].to_numpy(), wide[f"above_{name}"].to_numpy()
            row[name] = {"off": np.quantile(signed_root(v), Q), "above": np.quantile(above, Q), "spread": np.quantile(signed_root(v - above**2), Q), "size": np.quantile(np.abs(above), Q)}
        spread = {name: signed_root(wide[f"v_{name}"].to_numpy() - wide[f"above_{name}"].to_numpy() ** 2) for name in WAYS}
        row["less_spread"] = float((spread["congestion"] < spread["time of day"]).mean())  # sections where half hours of the same congestion scatter less around their shift
        row["less_shift"] = float((wide["above_congestion"].abs() < wide["above_time of day"].abs()).mean())
        print(level, row)
    # One section drawn in full: the one with the most buses in half hours over 2.5, as in ridges.py.
    key = sizes.sort("jammed", "key")["key"][-1]
    one = pl.concat([f[1].filter(pl.col("key") == key) for f in found]).sort("day", "bin")
    out["example"] = {"stops": list(stretches.stretch_names(1, [key])[key]), "hour": (one["bin"] * BIN_MIN + FIRST_MIN + BIN_MIN / 2) / 60, "now": one["now"], "seconds": one["m"], "state": one["state"]}
    print(out["example"]["stops"], one.height, "half hours")
    save("same_hour_or_level", out, __file__, days, LEFT_OUT, cap=CAP, least_in_half_hour=LEAST_IN, least_left=LEAST_LEFT, least_days=LEAST_DAYS, least_half_hours=LEAST_CELLS, least_at_level=LEAST_AT_LEVEL, states=STATES)


if __name__ == "__main__":
    main()

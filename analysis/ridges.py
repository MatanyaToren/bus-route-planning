"""Ridge plots of one section: how the whole distribution of travel times, both ends included, moves with each thing we could know.

A share of variance over all buses can hide a feature that moves the slow end by a minute in a jam. So here we show the distributions
themselves, one section at a time (never sections together), for a few example sections:
  the busiest          the section with the most buses
  the most jammed      the section with the most buses in half hours over a congestion of 1.8
  a typical one        the section at the median number of buses, among those with at least 2,000
For each, the travel times are split by:
  the last buses       the level of congestion that the last buses before it showed (up to ROAD of any line, in the ROAD_MIN minutes before)
  the hour             the hour of the day
and, at one level of congestion of the half hour (the section's level with the most buses among the higher ones, see `level_for`), by:
  the line             its LINES largest lines
  its ride so far      how much slower than usual this same bus was on its last BEFORE sections (usual: the median of that section at that half hour)
  the gap              the time since the last bus of its own line, against the usual gap of that line there at that half hour
A group is drawn when it has at least LEAST buses. If no two lines have that many at the level held fixed, the line is shown at the
section's commonest level instead. Levels come from the other buses of the half hour, as in tails.py.

uv run python analysis/ridges.py        (reads data/analysis/runs, as written by in_seconds.py or which_bus.py)
"""

import numpy as np
import polars as pl
from by_congestion import LEAST_IN, NAMES, STATES
from departures import CAP, FIRST_MIN, LEFT_OUT, ordinary_days
from one_section import CACHE
from provenance import save
from one_section import PIECES
from tails import ROAD, ROAD_MIN, buses

from in_seconds import stops_of

LEAST, LINES, BEFORE, BARS = 60, 6, 5, 80  # BARS: about how many bars a histogram has (each a multiple of 5 seconds)
RIDE_CUTS, GAP_CUTS = [-0.15, -0.05, 0.05, 0.15], [0.5, 0.8, 1.25, 2.0]
RIDE_NAMES = ["over 15% quicker", "5–15% quicker", "as usual (±5%)", "5–15% slower", "over 15% slower"]
GAP_NAMES = ["under 0.5 of the usual gap", "0.5–0.8", "0.8–1.25", "1.25–2", "over 2 times the usual gap"]


def all_buses():
    """Every bus, lazily, with its travel time cut at CAP times the section's median, and its log."""
    r = pl.scan_parquet(CACHE / "1_*.parquet").select("key", "ride", "line", "seq", "minute", "bin", "day", "t")
    middle = pl.col("t").median().over("key")
    return r.with_columns(x=pl.col("t").cast(pl.Float64).clip(middle / CAP, middle * CAP)).with_columns(lx=pl.col("x").log()).drop("t")


def with_levels(r):
    cell = ["key", "bin", "day"]
    r = r.with_columns(n_cell=pl.len().over(cell), others=(pl.col("lx").sum().over(cell) - pl.col("lx")) / (pl.len().over(cell) - 1))
    free = r.filter(pl.col("n_cell") >= LEAST_IN).group_by(cell).agg(m=pl.col("lx").mean()).group_by("key").agg(free=pl.col("m").quantile(0.1))
    level = lambda e: (e - pl.col("free")).exp().cut(STATES).to_physical().cast(pl.Int32)
    r = r.join(free, on="key").with_columns(state=pl.when(pl.col("n_cell") > LEAST_IN).then(level(pl.col("others")))).sort("day", "minute", "ride")
    last = [pl.when((pl.col("minute") - pl.col("minute").shift(i).over("day")).is_between(1, ROAD_MIN)).then(pl.col("lx").shift(i).over("day")) for i in range(1, ROAD + 1)]
    since = (pl.col("minute") - pl.col("minute").shift(1).over("day", "line")).cast(pl.Float64)
    r = r.with_columns(road=level(pl.mean_horizontal(*last))).sort("day", "line", "minute").with_columns(since=since)
    return r.with_columns(gap=pl.col("since") / pl.col("since").median().over("line", "bin"))


def histogram(x, top, step):
    x = np.asarray(x, float)
    return {"buses": len(x), "counts": np.bincount((x // step).astype(int).clip(max=top // step), minlength=top // step + 1), "quantiles": np.quantile(x, (0.05, 0.5, 0.95, 0.99))}


def groups(g, column, names, top, step):
    out = []
    for value, name in enumerate(names):
        here = g.filter(pl.col(column) == value)["x"]
        if len(here) >= LEAST:
            out.append({"name": name, **histogram(here, top, step)})
    return out


def by_line(g, s, top, step):
    at = g.filter(pl.col("state") == s)
    lines = at["line"].value_counts().sort("count", descending=True).filter(pl.col("count") >= LEAST)["line"].to_list()[:LINES]
    labels = [f"line {i + 1} of the section" for i in range(len(lines))]
    return groups(at.with_columns(which=pl.col("line").replace_strict(pl.Series(lines, dtype=at["line"].dtype), pl.Series(range(len(lines)), dtype=pl.Int32), default=None)), "which", labels, top, step)


def level_for(g):
    """The level to hold fixed: the highest with at least 20 times LEAST buses, else the one with the most."""
    n = g.filter(pl.col("state").is_not_null())["state"].value_counts()
    rich = n.filter(pl.col("count") >= 20 * LEAST)
    return int(rich["state"].max() if len(rich) else n.sort("count")["state"][-1])  # type: ignore[arg-type]


def example(r, before, key, why):
    g = with_levels(r.filter(pl.col("key") == key).collect().join(before, on=["ride", "seq"], how="left"))
    top = float(np.quantile(g["x"].to_numpy(), 0.999))
    step = max(5, 5 * round(top / BARS / 5))
    top = int(top // step * step + step)
    out = {"key": key, "why": why, "stops": stops_of(key), "buses": len(g), "top": top, "step": step}
    out["the last buses"] = groups(g, "road", NAMES, top, step)
    hour = (pl.col("bin") * 30 + FIRST_MIN) // 60
    hours = sorted(g.select(hour.unique())["bin"].to_list())
    out["the hour"] = groups(g.with_columns(h=hour - hours[0]), "h", [f"{h:02d}–{h + 1:02d}" for h in hours], top, step)
    s = level_for(g)
    at = g.filter(pl.col("state") == s)
    out["level"] = NAMES[s]
    out["the line"], out["line_level"] = by_line(g, s, top, step), NAMES[s]
    if len(out["the line"]) < 2:  # too many lines with too few buses each at that level: the section's commonest level instead
        common = int(g.filter(pl.col("state").is_not_null())["state"].value_counts().sort("count")["state"][-1])  # type: ignore[arg-type]
        out["the line"], out["line_level"] = by_line(g, common, top, step), NAMES[common]
    out["its ride so far"] = groups(at.with_columns(c=pl.col("before").cut(RIDE_CUTS).to_physical().cast(pl.Int32)), "c", RIDE_NAMES, top, step)
    out["the gap"] = groups(at.with_columns(c=pl.col("gap").log().cut([np.log(v) for v in GAP_CUTS]).to_physical().cast(pl.Int32)), "c", GAP_NAMES, top, step)
    return out


def main():
    days = ordinary_days()
    r = all_buses()
    counts = pl.concat([buses(1, p).group_by("key").agg(pl.len(), jammed=(pl.col("state") >= 4).sum()) for p in range(PIECES)])
    busiest = int(counts.sort("len")["key"][-1])
    jammed = int(counts.sort("jammed")["key"][-1])
    many = counts.filter(pl.col("len") >= 2000).sort("len")
    typical = int(many["key"][len(many) // 2])
    keys = {busiest: "the busiest", jammed: "the most jammed", typical: "a typical"}
    rides = r.filter(pl.col("key").is_in(list(keys))).select("ride").unique().collect()
    usual = r.group_by("key", "bin").agg(m=pl.col("lx").median())  # how slow a bus was on each section: against that section's median at that half hour
    seqs = r.join(rides.lazy(), on="ride").join(usual, on=["key", "bin"]).select("ride", "seq", res=pl.col("lx") - pl.col("m")).collect().sort("ride", "seq")
    shifted = [pl.when(pl.col("seq") - pl.col("seq").shift(i).over("ride") <= BEFORE).then(pl.col("res").shift(i).over("ride")) for i in range(1, BEFORE + 1)]
    before = seqs.with_columns(n=pl.sum_horizontal(*(v.is_not_null() for v in shifted)), before=pl.mean_horizontal(*shifted)).select("ride", "seq", before=pl.when(pl.col("n") >= 2).then(pl.col("before")))
    out = {"examples": [example(r, before, k, why) for k, why in keys.items()]}
    for e in out["examples"]:
        print(f"{e['why']}: {e['stops'][0]} to {e['stops'][1]}, {e['buses']:,} buses, level held fixed {e['level']}; " + ", ".join(f"{f} {len(e[f])} groups" for f in ("the last buses", "the hour", "the line", "its ride so far", "the gap")), flush=True)
    save("ridges", out, __file__, days, LEFT_OUT, cap=CAP, least_buses=LEAST, lines=LINES, sections_before=BEFORE, bars=BARS, road_buses=ROAD, road_minutes=ROAD_MIN, ride_cuts=RIDE_CUTS, gap_cuts=GAP_CUTS)


if __name__ == "__main__":
    main()

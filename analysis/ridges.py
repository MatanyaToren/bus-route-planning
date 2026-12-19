"""Ridge plots of one section: how the whole distribution of travel times, both ends included, moves with each thing we could know.

A share of variance over all buses can hide a feature that moves the slow end by a minute in a jam. So here we show the distributions
themselves, one section at a time (never sections together), for a few example sections:
  the busiest          the section with the most buses
  the most jammed      the section with the most buses in half hours over a congestion of 1.8
  a typical one        the section at the median number of buses, among those with at least MANY (2,000)
For each, the travel times are split by:
  the last buses       the level of congestion that the last buses before it showed (up to ROAD of any line, in the ROAD_MIN minutes before)
  the hour             the hour of the day
and, at one level of congestion of the half hour (the section's level with the most buses among the higher ones, see `level_for`), by:
  the line             its LINES largest lines
  its ride so far      how much slower this same bus was than its line usually is, on the sections 2 to 6 before this one (stretches.features)
  the gap              the time since the last bus of its own line, against the usual gap of that line there at that time of day (stretches.features)
A group is drawn when it has at least LEAST buses. If no two lines have that many at the level held fixed, the line is shown at the
section's commonest level instead. Levels come from the other buses of the half hour, and the buses come from tails.buses.

uv run python analysis/ridges.py        (reads the stretches and bus features of stretches.py)
"""

import numpy as np
import polars as pl
import stretches
from departures import CAP, FIRST_MIN, LEFT_OUT, ordinary_days
from provenance import save
from stretches import BEFORE, GAP_PART_MIN, LEAST_IN, ROAD, ROAD_MIN, STATE_NAMES
from tails import PIECES, buses

LEAST, LINES, BARS, MANY = 60, 6, 80, 2000  # BARS: about how many bars a histogram has (each a multiple of 5 seconds); MANY: buses, for a typical section
RIDE_CUTS, GAP_CUTS = [-0.15, -0.05, 0.05, 0.15], [0.5, 0.8, 1.25, 2.0]
RIDE_NAMES = ["over 15% quicker", "5–15% quicker", "as usual (±5%)", "5–15% slower", "over 15% slower"]
GAP_NAMES = ["under 0.5 of the usual gap", "0.5–0.8", "0.8–1.25", "1.25–2", "over 2 times the usual gap"]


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


def example(days, buckets, key, why):
    g = buses(1, days, buckets, ("ride", "seq"), keys=[key])
    f = stretches.read_features(days).select("day", "ride", "seq", "behind", gap="line_ratio").join(g.lazy().select("day", "ride", "seq"), on=["day", "ride", "seq"], how="semi").collect()
    g = g.join(f, on=["day", "ride", "seq"], how="left")
    top = float(np.quantile(g["x"].to_numpy(), 0.999))
    step = max(5, 5 * round(top / BARS / 5))
    top = int(top // step * step + step)
    out = {"key": key, "why": why, "stops": list(stretches.stretch_names(1, [key])[key]), "buses": len(g), "top": top, "step": step}
    out["the last buses"] = groups(g, "road", STATE_NAMES, top, step)
    hour = (pl.col("bin") * 30 + FIRST_MIN) // 60
    hours = sorted(g.select(hour.unique())["bin"].to_list())
    out["the hour"] = groups(g.with_columns(h=hour - hours[0]), "h", [f"{h:02d}–{h + 1:02d}" for h in hours], top, step)
    s = level_for(g)
    at = g.filter(pl.col("state") == s)
    out["level"] = STATE_NAMES[s]
    out["the line"], out["line_level"] = by_line(g, s, top, step), STATE_NAMES[s]
    if len(out["the line"]) < 2:  # too many lines with too few buses each at that level: the section's commonest level instead
        common = int(g.filter(pl.col("state").is_not_null())["state"].value_counts().sort("count")["state"][-1])  # type: ignore[arg-type]
        out["the line"], out["line_level"] = by_line(g, common, top, step), STATE_NAMES[common]
    out["its ride so far"] = groups(at.with_columns(c=pl.col("behind").cut(RIDE_CUTS).to_physical().cast(pl.Int32)), "c", RIDE_NAMES, top, step)
    out["the gap"] = groups(at.with_columns(c=pl.col("gap").log().cut([np.log(v) for v in GAP_CUTS]).to_physical().cast(pl.Int32)), "c", GAP_NAMES, top, step)
    return out


def main():
    days = ordinary_days()
    stretches.ensure(days)
    stretches.features(days)
    every = stretches.pieces(PIECES)
    counts = pl.concat([buses(1, days, b).group_by("key").agg(pl.len(), jammed=(pl.col("state") >= 4).sum()).with_columns(piece=pl.lit(p)) for p, b in enumerate(every)])
    busiest = int(counts.sort("len")["key"][-1])
    jammed = int(counts.sort("jammed")["key"][-1])
    many = counts.filter(pl.col("len") >= MANY).sort("len")
    typical = int(many["key"][len(many) // 2])
    keys = {busiest: "the busiest", jammed: "the most jammed", typical: "a typical"}
    piece = dict(counts.select("key", "piece").iter_rows())
    out = {"examples": [example(days, every[piece[k]], k, why) for k, why in keys.items()]}
    for e in out["examples"]:
        print(f"{e['why']}: {e['stops'][0]} to {e['stops'][1]}, {e['buses']:,} buses, level held fixed {e['level']}; " + ", ".join(f"{f} {len(e[f])} groups" for f in ("the last buses", "the hour", "the line", "its ride so far", "the gap")), flush=True)
    save("ridges", out, __file__, days, LEFT_OUT, cap=CAP, least_buses=LEAST, lines=LINES, sections_before=BEFORE[1] - BEFORE[0], sections_before_from=BEFORE[0], gap_part_minutes=GAP_PART_MIN, bars=BARS, road_buses=ROAD, road_minutes=ROAD_MIN, ride_cuts=RIDE_CUTS, gap_cuts=GAP_CUTS, least_in_half_hour=LEAST_IN, typical_least_buses=MANY)


if __name__ == "__main__":
    main()

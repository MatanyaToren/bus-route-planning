"""Where the variance of the travel time comes from, for every section by itself, in seconds and in logs.

one_section.py works it out for the logarithm of the travel time and gives one average over all sections. Logs count a bus that is 10% slower the
same on a short and on a long section, but a passenger loses minutes. And an average over thousands of sections may describe none of them.
So here the same parts are worked out for the travel time itself, and section by section, each from its own buses only.
A section counts as known when the standard error of its part that differs from bus to bus is small enough; the others are only counted.

Is it fair to speak of percent? If buses differ in proportion to the travel time, then on one section the spread doubles when the road takes
twice as long. For every section by itself: the slope of the log spread of a bus on the log mean time, over its half hours. 1 is in proportion, 0 a constant number of seconds.

uv run python analysis/in_seconds.py
"""

import numpy as np
import polars as pl
from departures import CAP, LEFT_OUT, ordinary_days
from one_section import BLOCKS, LEAST_CELL, LEAST_DAYS, NEAR_MIN, PIECES, RUNS, USUAL, USUAL_NAMES, parts, piece, with_errors, write_runs
from provenance import save

from transit.sections import find_sections
from transit.store import read_patterns

KNOWN, RANGE, LEAST_PAIRS = 0.05, 1.4, 100  # largest standard error of a share; the road must take this many times longer at its slowest; pairs of buses in a half hour for the slope
CLEAR, JAMMED = 1.15, 1.5  # usual congestion of the clear and the jammed half hours of one section
EXAMPLES = (0.1, 0.5, 0.9)  # where the example sections stand among all slopes
NAMES = ("hour", "day", "within", "bus")


def by_key(slot):
    """The parts of every section by itself."""
    w = pl.col("n") / pl.col("n").sum()
    g = slot.group_by("key").agg(**{c: (pl.col(c) * w).sum() for c in ("g_all", "g_hour", "g_day", "g_near")}, n=pl.col("n").sum())
    return g.select("key", "n", total="g_all", hour=(pl.col("g_all") - pl.col("g_hour")) / pl.col("g_all"), day=(pl.col("g_hour") - pl.col("g_day")) / pl.col("g_all"), within=(pl.col("g_day") - pl.col("g_near")) / pl.col("g_all"), bus=pl.col("g_near") / pl.col("g_all"), bus_s=pl.col("g_near").sqrt())


def slopes(slot, mean):
    """For every section, how the spread of a bus grows with the time the road takes."""
    r = slot.join(mean, on=["key", "bin"]).with_columns(u=pl.col("mean_t").log(), v=pl.col("g_near").log() / 2, w=pl.col("pairs")).filter(pl.col("pairs") >= LEAST_PAIRS, pl.col("g_near") > 0)
    at = lambda c: (pl.col(c) * pl.col("w")).sum() / pl.col("w").sum()
    r = r.filter(pl.col("mean_t").max().over("key") / pl.col("mean_t").min().over("key") >= RANGE).with_columns(du=pl.col("u") - at("u").over("key"), dv=pl.col("v") - at("v").over("key"))
    return r.group_by("key").agg(slope=(pl.col("w") * pl.col("du") * pl.col("dv")).sum() / (pl.col("w") * pl.col("du") ** 2).sum())


def road_today(slot, jammed):
    """For every section by itself: the part of the road today in what is left when the hour is known, in its clear or its jammed half hours."""
    g = slot.filter(pl.col("usual") >= JAMMED if jammed else pl.col("usual") < CLEAR).group_by("key").agg(left=(pl.col("g_hour") * pl.col("n")).sum(), bus=(pl.col("g_near") * pl.col("n")).sum())
    name = "jam" if jammed else "clear"
    return g.select("key", (1 - pl.col("bus") / pl.col("left")).alias(name))


def with_error(full, rest, *columns):
    """Joins the standard error of each column, from leaving out a seventh of the days in turn."""
    each = pl.concat(rest).group_by("key").agg(*(((pl.col(c) - pl.col(c).mean()) ** 2).sum().mul((BLOCKS - 1) / BLOCKS).sqrt().alias(f"{c}_error") for c in columns), times=pl.len())
    return full.join(each.filter(pl.col("times") == BLOCKS).drop("times"), on="key").sort("key")


def stops_of(key):
    """The names of the two stops of one section."""
    patterns = read_patterns()
    s = find_sections(patterns).filter(pl.col("section_id").cast(pl.UInt64) == key).row(0, named=True)
    along = patterns.filter(pl.col("pattern_id") == s["pattern_id"], pl.col("stop_sequence") >= s["from_sequence"]).sort("stop_sequence")
    return along["stop_name"].head(2).to_list()


def main():
    days = ordinary_days()
    write_runs(days)
    out = {}
    for k in RUNS:
        slots = {"log": [[] for _ in range(BLOCKS + 1)], "seconds": [[] for _ in range(BLOCKS + 1)]}
        seconds, means, about = [], [[] for _ in range(BLOCKS + 1)], []
        for p in range(PIECES):
            r = piece(k, p)
            middle = pl.col("t").cast(pl.Float64).median().over("key")
            in_seconds = r.with_columns(x=pl.col("t").cast(pl.Float64).clip(middle / CAP, middle * CAP))
            about.append(r.group_by("key").agg(metres=pl.col("metres").median().cast(pl.Float64), median_s=pl.col("t").median().cast(pl.Float64)))
            seconds.append(r.sample(fraction=0.02, seed=0)["t"])
            for i in range(BLOCKS + 1):
                take = lambda v: v if i == 0 else v.filter(pl.col("day") % BLOCKS != i - 1)
                log = parts(take(r))
                cell = ["key", "bin", "day"]
                near = take(r).sort(*cell, "minute", "ride").with_columns(gap=pl.col("minute").diff().over(cell)).filter(pl.col("gap").is_between(1, NEAR_MIN)).group_by("key", "bin").agg(pairs=pl.len())
                means[i].append(take(in_seconds).group_by("key", "bin").agg(mean_t=pl.col("x").mean()).join(near, on=["key", "bin"]))
                slots["log"][i].append(log)
                slots["seconds"][i].append(parts(take(in_seconds)).drop("usual").join(log.select("key", "bin", "usual"), on=["key", "bin"]))
        out[str(k)] = {"median_s": float(pl.concat(seconds).median())}
        for unit, s in slots.items():
            s = [pl.concat(v) for v in s]
            each = [by_key(v) for v in s]
            each = with_error(each[0], each[1:], "bus").join(pl.concat(about), on="key")
            known = each.filter(pl.col("bus_error") <= KNOWN)
            row = out[str(k)][unit] = {"all": with_errors(s), "by_usual": {name: with_errors(s, lambda t: t.filter(pl.col("usual").is_between(a, b, closed="left"))) for name, a, b in zip(USUAL_NAMES, [0, *USUAL], [*USUAL, 99])}}
            print(f"{k} sections, {unit}: " + ", ".join(f"{n} {row['all'][f'{n}_share'][0]:.1%} ±{row['all'][f'{n}_share'][1]:.1%}" for n in ("hour", "day", "within", "bus")) + f"; spread of a bus {row['all']['bus'][0] ** 0.5:.3g}, of all {row['all']['total'][0] ** 0.5:.3g}")
            row["sections"], row["known"] = len(each), len(known)
            row["each"] = {c: known[c].to_numpy().round(3) for c in (*NAMES, "bus_error", "bus_s", "median_s", "metres")}
            row["all_sections"] = {c: np.quantile(each[c], (0.25, 0.5, 0.75)) for c in NAMES}
            row["quantiles"] = {c: np.quantile(known[c], (0.05, 0.25, 0.5, 0.75, 0.95)) for c in NAMES}
            print(f"  {len(known):,} of {len(each):,} sections known; each by itself, 5% 25% 50% 75% 95%: " + "; ".join(f"{c} " + " ".join(f"{q:.0%}" for q in row["quantiles"][c]) for c in NAMES), flush=True)
            both = [road_today(v, False).join(road_today(v, True), on="key") for v in s]
            both = with_error(both[0], both[1:], "clear", "jam")
            sure = both.filter(pl.col("clear_error") <= 2 * KNOWN, pl.col("jam_error") <= 2 * KNOWN)
            row["same_section"] = {"sections": len(both), **{c: sure[c].to_numpy().round(3) for c in ("clear", "jam", "clear_error", "jam_error")}}
            print(f"  the road today on the same {len(sure)} of {len(both)} sections: clear {sure['clear'].median():.0%}, jammed {sure['jam'].median():.0%}; larger when jammed on {(sure['jam'] > sure['clear']).mean():.0%}", flush=True)
            if unit == "seconds":
                grow = [slopes(v, pl.concat(m)) for v, m in zip(s, means)]
                grow = with_error(grow[0], grow[1:], "slope")
                sure = grow.filter(pl.col("slope_error") <= 0.2)
                row["slopes"] = {"sections": len(grow), "known": len(sure), "slope": sure["slope"].to_numpy().round(3), "error": sure["slope_error"].to_numpy().round(3), "quantiles": np.quantile(sure["slope"], (0.05, 0.25, 0.5, 0.75, 0.95))}
                points, row["examples"] = s[0].join(pl.concat(means[0]), on=["key", "bin"]).filter(pl.col("pairs") >= LEAST_PAIRS), []
                for q in EXAMPLES:
                    key, slope, error = sure.with_columns(off=(pl.col("slope") - sure["slope"].quantile(q)).abs()).filter(pl.col("off") < 0.05).sort("slope_error", "key").row(0)[:3]
                    mine = points.filter(pl.col("key") == key).sort("bin")
                    row["examples"].append({"stops": stops_of(key) if k == 1 else None, "slope": [slope, error], "mean_s": mine["mean_t"].to_numpy().round(1), "bus_s": mine["g_near"].sqrt().to_numpy().round(1), "pairs": mine["pairs"].to_numpy(), "bin": mine["bin"].to_numpy()})
                print(f"  the spread grows with the time: slope on {len(sure)} of {len(grow)} sections, 5% to 95%: {row['slopes']['quantiles'].round(2)}, typical error {sure['slope_error'].median():.2f}", flush=True)
            for name, v in row["by_usual"].items():
                rest = v["day"][0] + v["within"][0] + v["bus"][0]
                print(f"    usual congestion {name:10s} the road today {1 - v['bus'][0] / rest:.0%} of what is left; spread of a bus {v['bus'][0] ** 0.5:.3g}", flush=True)
    save("in_seconds", out, __file__, days, LEFT_OUT, cap=CAP, least_buses_in_cell=LEAST_CELL, least_days=LEAST_DAYS, near_minutes=NEAR_MIN, largest_error_of_a_share=KNOWN, slowest_over_quickest=RANGE, least_pairs_for_slope=LEAST_PAIRS, clear_below=CLEAR, jammed_from=JAMMED)


if __name__ == "__main__":
    main()

"""What the travel time of one bus on one section depends on: the hour, the road that day, the line, the bus itself, and our own timing error.

Everything is about pairs of different buses. Half the mean squared difference of their log travel times (g) falls as the two buses have
more in common, and each fall is the part of the variance that the common thing explains:
  g(same section)  -  g(same half hour, different days)      the usual pattern of the day
  g(same half hour, different days)  -  g(same day too)      how that day differs from the usual
  g(same half hour and day)  -  g(at most 5 minutes apart)   changes within the half hour
What is left belongs to the single bus, or is timing error. Cells of section and half hour weigh by their buses.

Timing error: a wrong time at a stop makes one section too long and the next too short by the same amount. So for the same bus, sections
that share a stop have a lower covariance than sections one apart, and the gap is the variance of the error at one stop.

The same is done for runs of 3 and 8 sections, since luck averages out over a longer way and conditions do not.

uv run python analysis/one_section.py
"""

import gc

import numpy as np
import polars as pl
from departures import BIN_MIN, CAP, CLIP, FIRST_MIN, LAST_MIN, LEFT_OUT, ordinary_days
from provenance import save

from transit.days import local_wall_clock
from transit.schemas import Passage, Ride, StopPairTime
from transit.sections import find_sections
from transit.store import read_day, read_patterns

RUNS = [1, 3, 8]
LEAST_CELL, LEAST_DAYS, NEAR_MIN = 4, 10, 5
CONGESTION = [1.1, 1.25, 1.5, 1.8, 2.5]
Q = (0.05, 0.25, 0.5, 0.75, 0.95)


def all_rides(days, sections):
    found = []
    at = local_wall_clock(pl.col("stop_time"))
    for k, d in enumerate(days):
        found.append(
            read_day(StopPairTime, d).filter(pl.col("travel_s") > 0)
            .join(read_day(Ride, d).filter(pl.col("mode") == "bus").select("ride_id", line=pl.col("line_key").hash().cast(pl.UInt64)), on="ride_id")
            .join(sections.select("pattern_id", "from_sequence", "section_id", "length_m"), on=["pattern_id", "from_sequence"])
            .join(read_day(Passage, d).select("ride_id", "stop_time", from_sequence="stop_sequence"), on=["ride_id", "from_sequence"])
            .select(
                pl.col("section_id").cast(pl.Int32), "ride_id", "line", seq=pl.col("from_sequence").cast(pl.Int16), day=pl.lit(k, pl.Int8), metres=pl.col("length_m").cast(pl.Float32),
                minute=(at.dt.hour().cast(pl.Int16) * 60 + at.dt.minute()), t=pl.col("travel_s").cast(pl.Float32),
            )
        )  # fmt: skip
    return pl.concat(found).sort("day", "ride_id", "seq")


def runs_of(rides, k):
    """Travel time over k sections in a row, named by those sections."""
    ahead = lambda c, i: pl.col(c).shift(-i).over("day", "ride_id")
    if k > 1:
        rides = rides.with_columns(total=pl.col("t").cum_sum().over("day", "ride_id"), length=pl.col("metres").cum_sum().over("day", "ride_id"))
        rides = rides.with_columns(key=pl.struct(pl.col("section_id"), *(ahead("section_id", i).alias(f"k{i}") for i in range(1, k))).hash(), last=ahead("seq", k - 1) - pl.col("seq"),
                                   t=ahead("total", k - 1) - pl.col("total") + pl.col("t"), metres=ahead("length", k - 1) - pl.col("length") + pl.col("metres")).filter(pl.col("last") == k - 1)  # fmt: skip
    else:
        rides = rides.with_columns(key=pl.col("section_id").cast(pl.UInt64))
    rides = rides.filter(pl.col("minute").is_between(FIRST_MIN, LAST_MIN, closed="left")).with_columns(bin=((pl.col("minute") - FIRST_MIN) // BIN_MIN).cast(pl.Int8), x=pl.col("t").log())
    rides = rides.with_columns(x=(pl.col("x") - pl.col("x").median().over("key")).clip(-CLIP, CLIP))
    # Cells seen often enough to have a usual, and enough buses on the day.
    rides = rides.with_columns(n=pl.len().over("key", "bin", "day")).filter(pl.col("n") >= LEAST_CELL)
    return rides.with_columns(days=pl.col("day").n_unique().over("key", "bin")).filter(pl.col("days") >= LEAST_DAYS).select("key", "bin", "day", "ride_id", "seq", "line", "minute", "x", "t", "metres", "n")


def half_squares(rides, *by):
    """Per group: the number of pairs of buses and the sum of half their squared differences."""
    x = pl.col("x").cast(pl.Float64)
    return rides.group_by(*by).agg(n=pl.len().cast(pl.Float64), s=x.sum(), q=(x**2).sum()).with_columns(pairs=pl.col("n") * (pl.col("n") - 1) / 2, half=(pl.col("n") * pl.col("q") - pl.col("s") ** 2) / 2)


def parts(rides):
    """The g's on the same cells, per section and half hour, and the usual congestion there."""
    cell = half_squares(rides, "key", "bin", "day")
    slot = half_squares(rides, "key", "bin").join(cell.group_by("key", "bin").agg(cell_pairs=pl.col("pairs").sum(), cell_half=pl.col("half").sum(), g_day=(pl.col("half") / pl.col("pairs") * pl.col("n")).sum() / pl.col("n").sum()), on=["key", "bin"])
    slot = slot.with_columns(g_hour=(pl.col("half") - pl.col("cell_half")) / (pl.col("pairs") - pl.col("cell_pairs")), level=pl.col("s") / pl.col("n"))
    key = half_squares(rides, "key").with_columns(g_all=pl.col("half") / pl.col("pairs")).select("key", "g_all")
    near = (
        rides.sort("key", "bin", "day", "minute").with_columns(gap=pl.col("minute").diff().over("key", "bin", "day"), d=pl.col("x").diff().over("key", "bin", "day") ** 2 / 2)
        .filter(pl.col("gap").is_between(1, NEAR_MIN)).group_by("key", "bin").agg(g_near=pl.col("d").mean(), near_pairs=pl.len())
    )  # fmt: skip
    slot = slot.join(key, on="key").join(near, on=["key", "bin"], how="left").filter(pl.col("near_pairs") >= 10)
    free = slot.group_by("key").agg(free=pl.col("level").quantile(0.1))
    return slot.join(free, on="key").with_columns(usual=(pl.col("level") - pl.col("free")).exp())


def shares(slot):
    w = slot["n"].to_numpy()
    g = {k: float((slot[k].to_numpy() * w).sum() / w.sum()) for k in ("g_all", "g_hour", "g_day", "g_near")}
    return {"buses": float(w.sum()), "total": g["g_all"], "hour": g["g_all"] - g["g_hour"], "day": g["g_hour"] - g["g_day"], "within": g["g_day"] - g["g_near"], "bus": g["g_near"]}


def lines(rides):
    """Pairs in one cell, of the same line and of different lines, in cells that have both. And whether a line's difference returns on other days."""
    some = rides.with_columns(own=pl.len().over("key", "bin", "day", "line")).filter((pl.col("own").max().over("key", "bin", "day") >= 2) & (pl.col("own").min().over("key", "bin", "day") < pl.col("n")))
    cell = half_squares(some, "key", "bin", "day")
    same = half_squares(some, "key", "bin", "day", "line").group_by("key", "bin", "day").agg(pairs_same=pl.col("pairs").sum(), half_same=pl.col("half").sum())
    t = cell.join(same, on=["key", "bin", "day"]).filter(pl.col("pairs_same") > 0, pl.col("pairs") > pl.col("pairs_same"))
    t = t.with_columns(g_same=pl.col("half_same") / pl.col("pairs_same"), g_other=(pl.col("half") - pl.col("half_same")) / (pl.col("pairs") - pl.col("pairs_same")))
    by_day = [t.filter(pl.col("day") != d) for d in [None, *range(int(t["day"].max()) + 1)]]
    mean = lambda v, c: float((v[c] * v["n"]).sum() / v["n"].sum())
    each = np.array([mean(v if i else t, "g_other") - mean(v if i else t, "g_same") for i, v in enumerate(by_day)])
    drop = each[1:]
    # Each line against all buses of the cell, on two halves of the days: what returns is the line's own.
    off = rides.with_columns(off=pl.col("x") - pl.col("x").mean().over("key", "bin", "day"), half=pl.col("day") % 2)
    per = off.group_by("key", "line", "half").agg(m=pl.col("off").mean(), k=pl.len()).filter(pl.col("k") >= 60).pivot("half", index=["key", "line"], values="m").drop_nulls()
    per = per.filter(pl.len().over("key") >= 2)
    a, b = (per[c].to_numpy() for c in ("0", "1"))
    both = (a + b) / 2
    return {"g_same": mean(t, "g_same"), "g_other": mean(t, "g_other"), "line": [float(each[0]), float(np.sqrt((len(drop) - 1) / len(drop) * ((drop - drop.mean()) ** 2).sum()))], "cells": len(t),
            "lasting": {"lines": len(per), "correlation": float(np.corrcoef(a, b)[0, 1]), "size": float(np.sqrt(max(np.mean(a * b), 0))), "quantiles": np.quantile(both, Q)}}  # fmt: skip


def timing_error(rides):
    """In seconds and in log: covariance of the same bus's differences from the others, for sections that touch and sections further apart."""
    r = rides.with_columns(dx=pl.col("x") - (pl.col("x").sum().over("key", "bin", "day") - pl.col("x")) / (pl.col("n") - 1), mean_t=pl.col("t").mean().over("key", "bin", "day"))
    r = r.with_columns(dt=(pl.col("t") - (pl.col("t").sum().over("key", "bin", "day") - pl.col("t")) / (pl.col("n") - 1)).clip(-300, 300)).select("day", "ride_id", "seq", "dx", "dt", "metres", "n", "mean_t").sort("day", "ride_id", "seq")
    out = {"seconds_var": float((r["dt"] ** 2 * (r["n"] - 1) / r["n"]).mean()), "mean_seconds": float(r["mean_t"].mean()), "lags": []}
    for lag in range(1, 9):
        j = r.with_columns(dx2=pl.col("dx").shift(-lag).over("day", "ride_id"), dt2=pl.col("dt").shift(-lag).over("day", "ride_id"), there=pl.col("seq").shift(-lag).over("day", "ride_id") - pl.col("seq") == lag).filter("there")
        out["lags"].append({"lag": lag, "cov_seconds": float((j["dt"] * j["dt2"]).mean()), "cov_log": float((j["dx"] * j["dx2"]).mean()), "corr_log": float((j["dx"] * j["dx2"]).mean() / np.sqrt((j["dx"] ** 2).mean() * (j["dx2"] ** 2).mean()))})
    out["error_var"] = out["lags"][1]["cov_seconds"] - out["lags"][0]["cov_seconds"]
    # By the length of the section: true luck shrinks with the section, the error does not.
    by = r.with_columns(part=pl.col("metres").cut([150, 250, 350, 500, 750, 1200]).to_physical()).group_by("part").agg(buses=pl.len(), metres=pl.col("metres").mean(), seconds=pl.col("mean_t").mean(), var=(pl.col("dt") ** 2 * (pl.col("n") - 1) / pl.col("n")).mean(), log_var=(pl.col("dx") ** 2 * (pl.col("n") - 1) / pl.col("n")).mean()).sort("part")
    out["by_length"] = by.to_dicts()
    # How well the bus's own last sections foretell this one, leaving out the one that shares a stop.
    j = r.with_columns(before=pl.mean_horizontal(*(pl.col("dx").shift(i).over("day", "ride_id") for i in range(2, 7))), there=pl.col("seq") - pl.col("seq").shift(6).over("day", "ride_id") == 6).filter("there").drop_nulls()
    out["before_corr"] = float(np.corrcoef(j["before"], j["dx"])[0, 1])
    return out


def shapes(rides, slot):
    """Quantiles relative to the free level of the section: by hour, and by the congestion that the other buses of the half hour show."""
    r = rides.join(slot.select("key", "bin", "free"), on=["key", "bin"]).with_columns(y=pl.col("x") - pl.col("free"), others=(pl.col("x").sum().over("key", "bin", "day") - pl.col("x")) / (pl.col("n") - 1) - pl.col("free"))
    quantiles = [pl.col("y").quantile(q).alias(f"q{int(q * 100)}") for q in Q]
    by_hour = r.group_by(hour=pl.col("bin") // 2 + FIRST_MIN // 60).agg(pl.len(), *quantiles).sort("hour")
    by_state = r.with_columns(state=pl.col("others").exp().cut([1.0, *CONGESTION]).to_physical()).group_by("state").agg(pl.len(), middle=pl.col("others").exp().median(), *quantiles).sort("state")
    grid = np.linspace(-1.2, 2.2, 171)
    hist = {str(s): np.histogram(v["y"], grid, density=True)[0] for (s,), v in r.with_columns(state=pl.col("others").exp().cut([1.0, *CONGESTION]).to_physical()).group_by("state")}
    return {"by_hour": by_hour.to_dicts(), "by_state": by_state.to_dicts(), "grid": grid, "density": hist}


def main():
    days = ordinary_days()
    rides = all_rides(days, find_sections(read_patterns()))
    result = {"passages": len(rides), "runs": {}}
    for k in RUNS:
        r = runs_of(rides, k)
        slot = parts(r)
        row = {"all": shares(slot), "stretches": slot["key"].n_unique(), "metres": float(r["metres"].median()), "minutes": float(r["t"].median() / 60)}
        row["by_usual"] = [shares(slot.filter(pl.col("usual").is_between(a, b, closed="left"))) for a, b in zip([0, *CONGESTION[:4]], [*CONGESTION[:4], 99])]
        # Within a level of usual congestion the pattern of the day is not a fair part: buses are compared at the same half hour there.
        a = row["all"]
        print(f"\n{k} sections in a row (middle: {row['metres']:.0f} m, {row['minutes']:.1f} min), {row['stretches']:,} stretches. Variance of log travel time {a['total']:.3f}")
        for name in ("hour", "day", "within", "bus"):
            print(f"  {name:8s} {a[name] / a['total']:6.1%}")
        for e, b in zip(["under 1.1", "1.1-1.25", "1.25-1.5", "1.5-1.8", "over 1.8"], row["by_usual"]):
            rest = b["day"] + b["within"] + b["bus"]
            print(f"    usual congestion {e:10s} at a given half hour: that day {b['day'] / rest:5.1%}, within {b['within'] / rest:5.1%}, the bus {b['bus'] / rest:5.1%}  (spread {rest**0.5:.3f})")
        if k == 1:
            result["lines"] = lines(r)
            result["timing"] = timing_error(r)
            result["shapes"] = shapes(r, slot)
            print("\nlines", result["lines"], "\n\ntiming", result["timing"])
            for name in ("by_hour", "by_state"):
                print(name, *result["shapes"][name], sep="\n  ")
        result["runs"][str(k)] = row
        del r, slot
        gc.collect()
    save("one_section", result, __file__, days, LEFT_OUT, cap=CAP, least_buses_in_cell=LEAST_CELL, least_days=LEAST_DAYS, near_minutes=NEAR_MIN)


if __name__ == "__main__":
    main()

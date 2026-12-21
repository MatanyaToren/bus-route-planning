"""When a road takes longer, by how many more seconds do its buses differ? By actual congestion, each stretch by itself.

in_seconds.py asks this over the half hours of the day, and each of those puts clear and jammed days together. Here the half hours of all
days are put together by how congested they were (the classes of stretches.py), whatever their hour. The level of a half hour is set by
every other one of its buses, and everything is measured on the rest (by_congestion.periods), so a half hour's slow buses can't set the
level they are judged at. For every stretch and level: the mean travel time, and how much buses at most NEAR_MIN minutes apart differ
(root of half their mean squared difference), in seconds. The slope of the second on the first, on log scales, over the levels of a
stretch: 1 is a fixed percentage, 0 a fixed number of seconds. For comparison, the same buses by the half hour of the day, on the same
stretches. Slopes and their errors as in in_seconds.py.

uv run python analysis/spread_by_congestion.py
"""

import numpy as np
import polars as pl
import stretches
from by_congestion import periods
from departures import CAP, LEFT_OUT, ordinary_days
from in_seconds import LEAST_PAIRS, RANGE, slopes, with_error
from one_section import BLOCKS, NEAR_MIN, RUNS
from provenance import save
from stretches import LEAST_IN, PIECES, STATES

SURE = 0.2  # largest standard error of a slope that is counted, as in in_seconds.py
Q = (0.05, 0.25, 0.5, 0.75, 0.95)
WAYS = {"congestion": "state", "time of day": "bin"}


def cells(r, by):
    """Per stretch and level (or half hour of the day): the mean travel time and how much two buses close in time differ."""
    same = ["key", by, "day"]
    close = r.sort(*same, "minute", "ride").with_columns(gap=pl.col("minute").diff().over(same), d=pl.col("x").diff().over(same) ** 2 / 2).filter(pl.col("gap").is_between(1, NEAR_MIN))
    near = close.group_by("key", bin=by).agg(g_near=pl.col("d").mean(), pairs=pl.len().cast(pl.Float64))
    return near, r.group_by("key", bin=by).agg(mean_t=pl.col("x").mean())


def main():
    days = ordinary_days()
    stretches.ensure(days)
    out: dict = {}
    for k in RUNS:
        found = {way: [[] for _ in range(BLOCKS + 1)] for way in WAYS}
        for b in stretches.pieces(PIECES):
            r = periods(k, days, b, True)[0].select("key", "day", "bin", "state", "minute", "ride", "x")
            for i in range(BLOCKS + 1):
                part = r if i == 0 else r.filter(pl.col("day") % BLOCKS != i - 1)
                for way, by in WAYS.items():
                    found[way][i].append(slopes(*cells(part, by)))
        each = {}
        for way, v in found.items():
            v = [pl.concat(x) for x in v]
            each[way] = with_error(v[0], v[1:], "slope").filter(pl.col("slope_error") <= SURE)
        both = each["congestion"].join(each["time of day"], on="key", suffix="_hour").sort("key")
        row = out[str(k)] = {way: {"stretches": len(v), "slope": v["slope"].to_numpy().round(3), "quantiles": np.quantile(v["slope"], Q)} for way, v in each.items()}
        row["same"] = {"stretches": len(both), "congestion": np.quantile(both["slope"], Q), "time of day": np.quantile(both["slope_hour"], Q)}
        print(f"{k} sections: " + "; ".join(f"by {way}, {v['stretches']:,} stretches, slope 5-95% {v['quantiles'].round(2)}" for way, v in row.items() if way in WAYS)
              + f"; on the same {len(both):,}: {row['same']['congestion'][2]:.2f} by congestion, {row['same']['time of day'][2]:.2f} by time of day", flush=True)  # fmt: skip
    save("spread_by_congestion", out, __file__, days, LEFT_OUT, cap=CAP, near_minutes=NEAR_MIN, least_pairs=LEAST_PAIRS, slowest_over_quickest=RANGE, largest_error_of_a_slope=SURE, least_in_half_hour=LEAST_IN, states=STATES)


if __name__ == "__main__":
    main()

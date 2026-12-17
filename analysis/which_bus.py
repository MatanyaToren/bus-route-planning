"""Two buses on the same road at the same time differ. How much of that could we have known: from the line, the bus ahead, or how the ride went so far?

Each bus is compared with the other buses of its section and half hour on that day, in log travel time. What the road does is out of it, then.
Then we guess this difference for days that were not used to learn from:
  from the line: how this line usually differs from the others on this section at this half hour of the day (on the other half of the days)
  from the gaps as well (bunching): how long before it the last bus of its own line came to the same stop, compared with what is usual for that line
  there at that time of day, and how long before it the last bus of any line came
  from the ride as well: how much slower than its line the same bus was on five sections before this one. The very last section is left out,
  since it shares a stop time with this one, and an error in that would be in both.
For bunching there is also a stricter comparison, only between buses of the same line on the same section, in the same half hour of the same day.
What no guess takes away is left to the single pass: lights, passengers, and our own errors in the stop times.

Done for one section, and for rides of 3 and 8. Only buses with at least six sections behind them count, in all the guesses.

uv run python analysis/which_bus.py
"""

import numpy as np
import polars as pl
from departures import CAP, LEFT_OUT, ordinary_days
from one_section import BLOCKS, CACHE, LEAST_CELL, write_runs
from provenance import save

from transit.days import local_wall_clock
from transit.schemas import Passage, Ride
from transit.sections import find_sections
from transit.store import read_day, read_patterns

RUNS, STEADY, BEFORE = [1, 3, 8], 20, (2, 7)  # STEADY: a line's usual counts fully only when it rests on many more buses than this

LINE_GAPS = [0.1, 0.2, 0.3, 0.4, 0.55, 0.7, 0.85, 1, 1.2, 1.5, 2, 3]  # time since the last bus of the same line, as a part of what is usual
USUAL_GAPS = [7, 12, 20, 35]  # minutes usual between two buses of the line
ANY_GAPS = [0.25, 0.5, 1, 2, 3, 5, 10, 20]  # minutes since the last bus of any line
CELLS = (len(LINE_GAPS) + 2, len(USUAL_GAPS) + 1, len(ANY_GAPS) + 2)  # in the first and the last, the last class is: not known
LONGEST, PART_MIN = 90, 120  # minutes: longer gaps count as this; what is usual is taken per two hours


def gaps_of(day):
    """For every bus at the start of every section: minutes since the last bus of its line, and of any line."""
    sections = find_sections(read_patterns()).select("pattern_id", "from_sequence", "section_id")
    r = read_day(Passage, day).filter(pl.col("status") == "timed").join(sections, left_on=["pattern_id", "stop_sequence"], right_on=["pattern_id", "from_sequence"])
    r = r.join(read_day(Ride, day).filter(pl.col("mode") == "bus").select("ride_id", "line_key"), on="ride_id").sort("section_id", "stop_time", "ride_id")
    minutes = lambda *over: pl.col("stop_time").diff().over(*over).dt.total_milliseconds() / 60000
    at = local_wall_clock(pl.col("stop_time"))
    return r.select("section_id", "line_key", part=(at.dt.hour().cast(pl.Int32) * 60 + at.dt.minute()) // PART_MIN, ride=pl.col("ride_id").hash(), seq=pl.col("stop_sequence").cast(pl.Int32), line_gap=minutes("section_id", "line_key").clip(0, LONGEST), any_gap=minutes("section_id"))


def usual_gaps(days):
    """The middle gap of each line at each section, per two hours, for the two halves of the days apart."""
    by = ["section_id", "line_key", "part"]
    return [pl.concat([gaps_of(day).drop_nulls("line_gap").select(*by, pl.col("line_gap").cast(pl.Float32)) for d, day in enumerate(days) if d % 2 == half]).group_by(by).agg(usual_gap=pl.col("line_gap").median(), seen=pl.len()).filter(pl.col("seen") >= 10).drop("seen") for half in (0, 1)]


def classes(gaps, usual):
    r = gaps.join(usual, on=["section_id", "line_key", "part"], how="left").with_columns(ratio=pl.col("line_gap") / pl.col("usual_gap").clip(1))

    def put(c, edges, unknown):
        v = r[c].cast(pl.Float64).fill_null(float("nan")).to_numpy()
        return pl.Series(np.where(np.isnan(v), unknown, np.digitize(v, edges)))

    return r.select("ride", "seq", by_line=put("ratio", LINE_GAPS, len(LINE_GAPS) + 1), by_usual=put("usual_gap", USUAL_GAPS, 0), by_any=put("any_gap", ANY_GAPS, len(ANY_GAPS) + 1))


def of_day(k, d):
    """One day: every bus less the mean of the others in its half hour."""
    x = pl.col("x")
    r = pl.read_parquet(CACHE / f"{k}_{d:03d}.parquet", columns=["key", "ride", "line", "seq", "bin", "t"]).with_columns(x=pl.col("t").cast(pl.Float64).log(), n=pl.len().over("key", "bin")).filter(pl.col("n") >= LEAST_CELL)
    return r.select("key", "bin", "ride", "line", "seq", "n", off=(x - (x.sum().over("key", "bin") - x) / (pl.col("n") - 1)).clip(-1.5, 1.5))


def usual_of_lines(k, days):
    """How each line usually differs on each stretch at each half hour of the day, for the two halves of the days apart.
    A line can be full at one hour and empty at another, so its offset is not averaged over the day."""
    by = ["key", "line", "bin"]
    sums = [pl.concat([of_day(k, d).group_by(by).agg(s=pl.col("off").sum(), c=pl.len()) for d in days if d % 2 == half]).group_by(by).agg(pl.col("s", "c").sum()) for half in (0, 1)]
    return [s.select(*by, usual=pl.col("s") / (pl.col("c") + STEADY)) for s in sums]


def within_line(r):
    """Sums for comparing buses only with others of the same line, section, half hour and day: by class of gap, everything less the mean of those."""
    r = r.filter(pl.col("by_line") <= len(LINE_GAPS)).with_columns(m=pl.len().over("key", "line", "bin")).filter(pl.col("m") >= 2)
    group = r.select(pl.struct("key", "line", "bin").rank("dense").cast(pl.Int64) - 1).to_series().to_numpy()
    kind, y, size, kinds = r["by_line"].to_numpy(), r["off"].to_numpy().astype(float), np.bincount(group), len(LINE_GAPS) + 1
    count = np.zeros((len(size), kinds))
    np.add.at(count, (group, kind), 1)
    mean = np.bincount(group, y) / size
    return np.column_stack([np.diag(count.sum(0)) - count.T @ (count / size[:, None]), np.bincount(kind, y - mean[group], kinds), count.sum(0)])


def main():
    days = ordinary_days()
    write_runs(days, RUNS)
    n_days = range(len(days))
    lines, usual_gap = {k: usual_of_lines(k, n_days) for k in RUNS}, usual_gaps(days)
    every = np.arange(len(days))
    # Per day: buses, variance of a bus, what the line takes away, and two sums for the ride. Per class of gaps: buses, what is left after the line, and the ride so far.
    sums, cells, strict = {k: np.zeros((len(days), 5)) for k in RUNS}, {k: np.zeros((len(days), *CELLS, 3)) for k in RUNS}, {k: np.zeros((len(days), len(LINE_GAPS) + 1, len(LINE_GAPS) + 3)) for k in RUNS}
    for d, day in enumerate(days):
        learnt, gaps = 1 - d % 2, classes(gaps_of(day), usual_gap[1 - d % 2])
        behind = of_day(1, d).join(lines[1][learnt], on=["key", "line", "bin"], how="left").select("ride", "seq", own=pl.col("off") - pl.col("usual").fill_null(0)).sort("ride", "seq")
        behind = behind.with_columns(behind=pl.mean_horizontal(*(pl.col("own").shift(i).over("ride") for i in range(*BEFORE))), whole=pl.col("seq") - pl.col("seq").shift(BEFORE[1] - 1).over("ride") == BEFORE[1] - 1).filter("whole").join(gaps, on=["ride", "seq"])
        for k in RUNS:
            r = of_day(k, d).join(lines[k][learnt], on=["key", "line", "bin"], how="left").with_columns(pl.col("usual").fill_null(0)).join(behind.drop("own", "whole"), on=["ride", "seq"]).drop_nulls()
            y, n, usual, b = (r[c].to_numpy().astype(float) for c in ("off", "n", "usual", "behind"))
            left = y - usual
            strict[k][d] = within_line(r)
            sums[k][d] = len(y), (y * y * (n - 1) / n).sum(), (y * y - left * left).sum(), (left * b).sum(), (b * b).sum()
            np.add.at(cells[k][d], tuple(r[c].to_numpy() for c in ("by_line", "by_usual", "by_any")), np.column_stack([np.ones(len(y)), left, b]))

    out = {"line_gaps": LINE_GAPS, "any_gaps": ANY_GAPS, "usual_gaps": USUAL_GAPS, "runs": {}}
    for k in RUNS:

        def result(which):
            s, c = sums[k][which], cells[k][which]
            half = which % 2
            mean = [c[half == h, ..., 1].sum(0) / (c[half == h, ..., 0].sum(0) + STEADY) for h in (0, 1)]  # what a class of gaps means, from the one half
            with_ride = [(s[half == h, 3].sum() - (mean[1 - h] * c[half == h, ..., 2].sum(0)).sum(), s[half == h, 4].sum()) for h in (0, 1)]
            by_gap = sum((2 * mean[1 - h] * c[half == h, ..., 1].sum(0) - mean[1 - h] ** 2 * c[half == h, ..., 0].sum(0)).sum() for h in (0, 1))
            slope = [xy / xx for xy, xx in with_ride]
            by_ride = sum(2 * slope[1 - h] * with_ride[h][0] - slope[1 - h] ** 2 * with_ride[h][1] for h in (0, 1))
            total, by_line = s[:, 1].sum(), s[:, 2].sum()
            return np.array([by_line / total, by_gap / total, by_ride / total, 1 - (by_line + by_gap + by_ride) / total, total / s[:, 0].sum(), np.mean(slope)])

        def curves(which):
            c = cells[k][which].sum(0)
            return [(v := c.sum(others))[:, 1] / np.maximum(v[:, 0], 1) for others in ((1, 2), (0, 1))]

        def same_line(which):
            s = strict[k][which].sum(0)
            found = np.linalg.lstsq(s[:, :-2], s[:, -2], rcond=None)[0]  # only differences between the classes can be known
            return found - found @ s[:, -1] / s[:, -1].sum()

        blocks = [every[every % BLOCKS != b] for b in range(BLOCKS)]
        spread = lambda v: np.sqrt((BLOCKS - 1) / BLOCKS * ((v - v.mean(0)) ** 2).sum(0))
        full, error = result(every), spread(np.array([result(w) for w in blocks]))
        row = out["runs"][str(k)] = {"buses": int(sums[k][:, 0].sum()), **{n: [float(v), float(e)] for n, v, e in zip(("line", "gap", "ride", "pass", "variance", "slope"), full, error)}}
        for a, name in enumerate(("by_line_gap", "by_any_gap")):
            row[name] = {"slower": curves(every)[a], "error": spread(np.array([curves(w)[a] for w in blocks])), "share": cells[k].sum((0, 2, 3) if a == 0 else (0, 1, 2))[:, 0] / cells[k][..., 0].sum()}
        number = strict[k][..., -1].sum(0)
        row["same_line"] = {"slower": same_line(every), "error": spread(np.array([same_line(w) for w in blocks])), "share": number / number.sum(), "buses": int(number.sum())}
        c = cells[k].sum((0, 3))
        row["by_usual_gap"] = c[..., 1] / np.maximum(c[..., 0], 1)  # for lines that come often and seldom apart
        print(f"{k} sections, {row['buses']:,} buses: line {full[0]:.1%}, gaps {full[1]:.1%} ±{error[1]:.1%}, ride {full[2]:.1%} ±{error[2]:.1%}, the rest {full[3]:.1%}; standard deviation {full[4] ** 0.5:.3f}; slope {full[5]:.2f}", flush=True)
        for name in ("by_line_gap", "by_any_gap", "same_line"):
            print("  ", name, np.round(row[name]["slower"], 3), "error", np.round(row[name]["error"], 4).max(), "share", np.round(row[name]["share"], 2))
    save("which_bus", out, __file__, days, LEFT_OUT, cap=CAP, least_others=LEAST_CELL, steady=STEADY, usual_gap_per_min=PART_MIN, sections_before=[BEFORE[0], BEFORE[1] - 1])


if __name__ == "__main__":
    main()

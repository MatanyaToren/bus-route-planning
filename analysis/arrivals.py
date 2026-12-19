"""Is a stop time too late when the bus is first seen standing at the stop?

Until 18 December 2026 such a bus got the time of that report, although it may have arrived up to a minute before and waited.
Now it is taken to have kept the speed it had before and then to have braked (transit/passage.py, _kept_speed).
"kept" is the same without the braking. Nobody reports often enough to see the
true arrival, so the two are compared by what a right time must do: on the same section, half hour and day, a bus first seen
standing at the stop at the end of a section should not take longer to drive it than one first seen elsewhere. Waiting at that
stop belongs to the next section, which counts from arrival to arrival.

Each section by itself: the average difference over its half hours, in seconds; for all buses seen standing, and apart for short and long
gaps between the two reports around the stop where they stood.

The new times can be wrong the other way: a bus that met a queue before the stop did not keep its speed, and is now put there too early,
the more so the longer the time between its reports. That would make buses of the same half hour look more different. So, for each section,
the spread between the buses of the same half hour and day with the old and with the new times, on the same buses: all of them, and by the
longer of the gaps between reports at the two ends.

uv run python analysis/arrivals.py
"""

from datetime import date

import numpy as np
import polars as pl
import stretches
from departures import BIN_MIN, CAP, FIRST_MIN, LAST_MIN, LEFT_OUT, ordinary_days
from provenance import save

from transit.config import BRAKING_M_S2
from transit.days import local_wall_clock
from transit.passage import passage_times
from transit.schemas import Position, Ride
from transit.store import read_day, read_patterns

DAYS = 7  # the last ordinary days
LEAST_CELLS = 20  # half hours with both kinds of bus, for a section to count
EDGES = np.arange(-60, 61, 4)
GAPS, GAP_NAMES = [75, 120], ["up to 75 s", "75 to 120 s", "over 120 s"]  # seconds between the reports around a stop time, the longer of the two ends
LEAST_SCATTER = 100  # buses of a section, of a gap class, to measure their spread


def one_day(day: date, d: int, sections: pl.DataFrame) -> pl.DataFrame:
    """Travel time on each section by both methods, and whether the bus was first seen standing at each end."""
    rides = read_day(Ride, day).filter(pl.col("mode") == "bus")
    positions = read_day(Position, day).join(rides.select("ride_id"), on="ride_id", how="semi")
    patterns = read_patterns().join(rides.select("pattern_id").unique(), on="pattern_id", how="semi")
    seen = positions.select("ride_id", stop_time="t", there=pl.lit(True))
    both = (
        passage_times(positions, rides, patterns, keep_speed=False).filter(pl.col("status") == "timed")
        .select("ride_id", "stop_sequence", "stop_time", gap="report_gap_s")
        .join(seen, on=["ride_id", "stop_time"], how="left").with_columns(pl.col("there").fill_null(False))
        .join(passage_times(positions, rides, patterns).select("ride_id", "stop_sequence", new="stop_time"), on=["ride_id", "stop_sequence"])
        .join(passage_times(positions, rides, patterns, braking=np.inf).select("ride_id", "stop_sequence", kept="stop_time"), on=["ride_id", "stop_sequence"])
        .unique(["ride_id", "stop_sequence"])
    )  # fmt: skip
    end = both.select("ride_id", from_sequence=pl.col("stop_sequence") - 1, end_old="stop_time", end_new="new", end_kept="kept", end_there="there", end_gap="gap")
    at = local_wall_clock(pl.col("stop_time"))
    r = (
        both.rename({"stop_sequence": "from_sequence"}).join(end, on=["ride_id", "from_sequence"])
        .join(rides.select("ride_id", "pattern_id"), on="ride_id").join(sections, on=["pattern_id", "from_sequence"])
        .select(
            "section_id", "there", "end_there", "end_gap", gap=pl.max_horizontal("gap", "end_gap"), day=pl.lit(d, pl.Int32), minute=at.dt.hour().cast(pl.Int32) * 60 + at.dt.minute(),
            old=(pl.col("end_old") - pl.col("stop_time")).dt.total_seconds(fractional=True), new=(pl.col("end_new") - pl.col("new")).dt.total_seconds(fractional=True), kept=(pl.col("end_kept") - pl.col("kept")).dt.total_seconds(fractional=True),
            earlier=(pl.col("end_old") - pl.col("end_new")).dt.total_seconds(fractional=True),
        )
        .filter(pl.col("minute").is_between(FIRST_MIN, LAST_MIN, closed="left"), pl.col("old") > 0, pl.col("new") > 0, pl.col("kept") > 0)
    )  # fmt: skip
    return r.with_columns(bin=(pl.col("minute") - FIRST_MIN) // BIN_MIN)


def standing_minus_moving(r: pl.DataFrame, flag: str, column: str) -> pl.DataFrame:
    """Per section: how much longer buses take when `flag` is set, against the others of the same half hour and day."""
    middle = pl.col(column).median().over("section_id")
    x = r.with_columns(x=pl.col(column).clip(middle / CAP, middle * CAP))
    cell = x.group_by("section_id", "day", "bin").agg(
        a=pl.col("x").filter(flag).mean(), b=pl.col("x").filter(~pl.col(flag)).mean(), na=pl.col(flag).sum(), nb=(~pl.col(flag)).sum()
    ).filter(pl.col("na") > 0, pl.col("nb") > 0).with_columns(d=pl.col("a") - pl.col("b"), w=pl.col("na") * pl.col("nb") / (pl.col("na") + pl.col("nb")))
    return cell.group_by("section_id").agg(
        diff=(pl.col("d") * pl.col("w")).sum() / pl.col("w").sum(), cells=pl.len(), error=pl.col("d").std() / pl.len().sqrt()
    ).filter(pl.col("cells") >= LEAST_CELLS)


def scatter(r: pl.DataFrame) -> dict:
    """Per section: the standard deviation in seconds of its buses around the others of their half hour and day, with the old and the new
    times on the same buses; over sections, the spread with each and the ratio."""
    cell = ["section_id", "day", "bin"]
    r = r.filter(pl.len().over(cell) >= stretches.LEAST_CELL).with_columns(n=pl.len().over(cell), gaps=pl.col("gap").cut(GAPS).to_physical().cast(pl.Int32))
    for c in ("old", "new"):
        middle = pl.col("old").median().over("section_id")  # the same cap for both
        r = r.with_columns(x=pl.col(c).clip(middle / CAP, middle * CAP)).with_columns(((pl.col("x") - pl.col("x").mean().over(cell)) ** 2 * pl.col("n") / (pl.col("n") - 1)).alias(f"v_{c}"))
    out = {}
    for name, part in (("all", r), *((g, r.filter(pl.col("gaps") == i)) for i, g in enumerate(GAP_NAMES))):
        v = part.group_by("section_id").agg(pl.col("v_old", "v_new").mean().sqrt(), buses=pl.len(), standing=(pl.col("there") | pl.col("end_there")).mean()).filter(pl.col("buses") >= LEAST_SCATTER)
        ratio = (v["v_new"] / v["v_old"]).to_numpy()
        q = lambda x: np.quantile(x, (0.1, 0.25, 0.5, 0.75, 0.9))
        out[name] = {"sections": len(v), "old_s": q(v["v_old"].to_numpy()), "new_s": q(v["v_new"].to_numpy()), "ratio": q(ratio), "share_larger": float((ratio > 1).mean()), "standing": float(v["standing"].median()), "share_of_buses": len(part) / len(r)}
        print(f"  spread between buses of a half hour, gaps {name}: {len(v):,} sections, median {np.median(v['v_old'].to_numpy()):.1f} s old, {np.median(v['v_new'].to_numpy()):.1f} s new; ratio {out[name]['ratio'].round(2)}; larger on {out[name]['share_larger']:.0%}", flush=True)
    return out


def main():
    days = ordinary_days()[-DAYS:]
    sections = stretches.sections().select("pattern_id", "from_sequence", "section_id")
    r = pl.concat([one_day(day, d, sections) for d, day in enumerate(days)])
    out = {"passages": len(r), "end_there": float(r["end_there"].mean()), "earlier": np.quantile(r.filter("end_there")["earlier"], (0.1, 0.25, 0.5, 0.75, 0.9))}
    print(f"{len(r):,} section times on {len(days)} days; first seen standing at the end stop: {out['end_there']:.0%}; made earlier by (10/25/50/75/90%): {out['earlier'].round(1)} s")
    for flag, name in (("end_there", "this section, seen standing at its end"), ("there", "the next section, seen standing at its start")):
        for column in ("old", "kept", "new"):
            v = standing_minus_moving(r, flag, column)
            q = np.quantile(v["diff"], (0.1, 0.25, 0.5, 0.75, 0.9))
            out[f"{flag}_{column}"] = {"sections": len(v), "quantiles": q, "typical_error": float(v["error"].median()), "histogram": np.histogram(v["diff"].clip(EDGES[0], EDGES[-1]), EDGES)[0]}
            print(f"  {name}, {column} times: {len(v):,} sections; seconds longer, 10/25/50/75/90% of sections: {q.round(1)}; typical error {v['error'].median():.1f}", flush=True)
    out["by_gap"] = {}
    for i, g in enumerate(GAP_NAMES):  # standing buses of one gap class, against all the moving ones of their half hour
        mine = r.filter(~pl.col("end_there") | (pl.col("end_gap").cut(GAPS).to_physical().cast(pl.Int32) == i))
        for column in ("old", "new"):
            v = standing_minus_moving(mine, "end_there", column)
            q = np.quantile(v["diff"], (0.1, 0.25, 0.5, 0.75, 0.9))
            out["by_gap"].setdefault(g, {})[column] = {"sections": len(v), "quantiles": q, "share_under_0": float((v["diff"] < 0).mean()), "typical_error": float(v["error"].median())}
            print(f"  seen standing at its end, reports {g} apart, {column} times: {len(v):,} sections; seconds longer {q.round(1)}", flush=True)
    out["edges"], out["scatter"] = EDGES, scatter(r)
    save("arrivals", out, __file__, days, LEFT_OUT, cap=CAP, least_cells=LEAST_CELLS, bin_minutes=BIN_MIN, gap_cuts_s=GAPS, least_scatter=LEAST_SCATTER, braking_m_s2=BRAKING_M_S2)


if __name__ == "__main__":
    main()

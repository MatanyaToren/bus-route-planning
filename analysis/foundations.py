"""The basic measurements, day by day: the data itself, how accurate stop times are, what lines share, and the first (pilot) questions.

uv run python analysis/foundations.py           about 25 s a day, two days at a time; saves the results for the journal
"""

import warnings
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from multiprocessing import get_context

import numpy as np
import polars as pl
import road_link
import same_bus_link
import spread
from common import stretches
from departures import CAP, FIRST_MIN, BIN_MIN, LEFT_OUT, load, ordinary_days, usual
from provenance import fingerprint, save

from transit.days import local_wall_clock
from transit.schemas import HiddenReport, Passage, Position, Ride, RideQuality, RoutePoint, Section, StopPairTime
from transit.sections import find_sections, section_roads
from transit.store import ROADS_PATH, available_days, read_day, read_patterns, read_table

GAP_EDGES = [0, 45, 75, 105, 150, 210, 300, 600]
EXAMPLE_DAY = date(2026, 12, 15)


def data_of(day):
    """Where reports go, how many stops get a time, and how far the estimated times are from hidden reports."""
    buses = read_day(Ride, day).filter(pl.col("mode") == "bus").select("ride_id")
    quality = read_day(RideQuality, day).filter(pl.col("mode") == "bus")
    sums = quality.select(pl.col("raw_rows", "repeated_rows", "unusable_rows", "off_route_reports", "used_reports", "stops_planned", "stops_timed").sum()).to_dicts()[0]
    by_hour = quality.group_by("start_hour").agg(rides=pl.len(), planned=pl.col("stops_planned").sum(), timed=pl.col("stops_timed").sum()).sort("start_hour")
    status = read_day(Passage, day).join(buses, on="ride_id", how="semi").group_by("status").len()
    hidden = read_day(HiddenReport, day).join(buses, on="ride_id", how="semi").with_columns(part=pl.col("report_gap_s").cut(GAP_EDGES[1:-1]).to_physical(), off=pl.col("error_s").abs())
    errors = hidden.group_by("part").agg(n=pl.len(), middle=pl.col("off").median(), nine=pl.col("off").quantile(0.9), bias=pl.col("error_s").median(), sd=pl.col("error_s").clip(-300, 300).std()).sort("part")
    return {"reports": sums, "by_hour": by_hour.to_dict(as_series=False), "status": dict(status.rows()), "hidden": errors.to_dicts(),
            "report_gap": quality["median_report_gap_s"].drop_nulls().quantile(0.5)}  # fmt: skip


def shared_by_lines(day, sections):
    """How many lines drive a section, and whether a line's median differs from that of all of them in the same hour."""
    at = local_wall_clock(pl.col("stop_time"))
    rides = (
        read_day(StopPairTime, day).filter(pl.col("travel_s") > 0)
        .join(read_day(Ride, day).filter(pl.col("mode") == "bus").select("ride_id", "line_key"), on="ride_id")
        .join(sections.select("pattern_id", "from_sequence", "section_id"), on=["pattern_id", "from_sequence"])
        .join(read_day(Passage, day).select("ride_id", "stop_time", from_sequence="stop_sequence"), on=["ride_id", "from_sequence"])
        .select("section_id", "line_key", hour=at.dt.hour(), x=pl.col("travel_s").log())
    )  # fmt: skip
    lines = rides.group_by("section_id").agg(lines=pl.col("line_key").n_unique(), buses=pl.len())
    counts = lines.group_by(pl.col("lines").clip(upper_bound=10)).agg(sections=pl.len(), buses=pl.col("buses").sum()).sort("lines")
    per = rides.with_columns(all=pl.col("x").median().over("section_id", "hour")).group_by("section_id", "hour", "line_key").agg(off=pl.col("x").median() - pl.col("all").first(), n=pl.len())
    per = per.filter(pl.col("n") >= 5, pl.len().over("section_id", "hour") >= 2)
    # The same with each line's buses replaced by as many drawn from all lines of the hour: what chance alone gives.
    dealt = rides.join(per.select("section_id", "hour").unique(), on=["section_id", "hour"], how="semi").with_columns(x=pl.col("x").shuffle(seed=1).over("section_id", "hour"))
    chance = dealt.with_columns(all=pl.col("x").median().over("section_id", "hour")).group_by("section_id", "hour", "line_key").agg(off=pl.col("x").median() - pl.col("all").first(), n=pl.len()).filter(pl.col("n") >= 5)
    q = (0.05, 0.25, 0.5, 0.75, 0.95)
    return {"lines": counts.to_dict(as_series=False), "line_off": [per["off"].quantile(v) for v in q], "line_off_chance": [chance["off"].quantile(v) for v in q], "line_hours": per.height}


def one_day(job):
    day, sections, ordinary = job
    warnings.filterwarnings("ignore")
    found = data_of(day) | {"raw": fingerprint(day)}
    if ordinary:
        found |= {"shared": shared_by_lines(day, sections), "spread": spread.measure(day), "road_link": road_link.measure(day), "same_bus": same_bus_link.measure(day)}
    print(day, flush=True)
    return found


def example():
    """One stretch on one afternoon, and one ride on its way along the road."""
    names = read_patterns().unique("stop_code", keep="first").select("stop_code", "stop_name")
    rides = stretches(EXAMPLE_DAY).with_columns(long=pl.len().over("key"))
    line = read_day(Ride, EXAMPLE_DAY).filter(pl.col("short_name") == "64").select("ride_id")
    of_line = rides.join(line, on="ride_id", how="semi").filter(pl.col("stop_sequence") == 19)
    street = names.filter(pl.col("stop_name").str.contains("אלוף שדה"))["stop_code"]  # other cities have a line 64 too
    key = of_line.filter(pl.col("first_stop").is_in(street.implode()))["key"].mode()[0]
    some = rides.filter(pl.col("key") == key).sort("t")
    clock = some.select(m=local_wall_clock(pl.col("stop_time")).dt.hour().cast(pl.Int64) * 60 + local_wall_clock(pl.col("stop_time")).dt.minute())["m"]
    stops = [names.filter(pl.col("stop_code") == some[c][0])["stop_name"][0] for c in ("first_stop", "last_stop")]
    # A ride through that stretch late in the afternoon.
    ride = of_line.filter(pl.col("key") == key, pl.col("h") == 16)["ride_id"][0]
    seen = read_day(Position, EXAMPLE_DAY).filter(pl.col("ride_id") == ride).sort("t")
    passed = read_day(Passage, EXAMPLE_DAY).filter(pl.col("ride_id") == ride, pl.col("stop_time").is_not_null()).join(read_patterns().select("pattern_id", "stop_sequence", "along_road_m"), on=["pattern_id", "stop_sequence"]).sort("stop_sequence")
    start = seen["t"][0]
    minutes = lambda c: ((c - start).dt.total_seconds() / 60).to_list()
    return {"minute": clock.to_list(), "seconds": some["seconds"].to_list(), "from": stops[0], "to": stops[1], "road_m": some["road_m"].median(),
            "ride": {"t": minutes(seen["t"]), "m": seen["along_road_m"].to_list(), "stop_t": minutes(passed["stop_time"]), "stop_m": passed["along_road_m"].to_list()}}  # fmt: skip


def congestion(days):
    """How much of the traffic meets each level of congestion through the day, and the usual congestion of every section at three times."""
    data = load(days)
    level, above = usual(data)
    total, count = data.total.sum(0), data.count.sum(0)
    free = np.nanmin(level - above, axis=1)[:, None, None]
    now = np.exp(np.where(count >= 3, total / np.maximum(count, 1), np.nan) - free)
    edges = [1.1, 1.25, 1.5, 1.8]
    share = lambda kind, w: [[float(w[..., t, :][kind[..., t, :] == c].sum() / w[..., t, :][kind[..., t, :] >= 0].sum()) for c in range(5)] for t in range(count.shape[1])]
    kind = np.where(np.isfinite(now), np.digitize(now, edges), -1)
    lines = section_roads(Section.validate(data.on_patterns), read_table(RoutePoint, ROADS_PATH)).join(data.sections.select("section_id", "s"), on="section_id").sort("s", "point")
    roads = {s: g.select("lon", "lat").to_numpy().round(4).tolist() for (s,), g in lines.group_by("s", maintain_order=True)}
    at = {"06:30": 1, "08:30": 5, "17:00": 22}
    assert FIRST_MIN == 360 and BIN_MIN == 30
    drawn = [{"road": roads[s], "usual": [None if not np.isfinite(above[s, t]) else round(float(np.exp(above[s, t])), 2) for t in at.values()]} for s in roads]
    return {"edges": edges, "now": share(kind, np.where(count >= 3, count, 0)), "map_times": list(at), "map": drawn, "sections": len(data.sections), "passages": float(count.sum())}


def main():
    ordinary = set(ordinary_days())
    days = sorted(available_days(RideQuality))
    sections = find_sections(read_patterns())
    with ProcessPoolExecutor(2, mp_context=get_context("spawn")) as pool:  # polars hangs in forked processes
        found = list(pool.map(one_day, [(d, sections, d in ordinary) for d in days]))
    result = {"days": {str(d): f for d, f in zip(days, found)}, "example": example(), "congestion": congestion(sorted(ordinary))}
    save("foundations", result, __file__, sorted(ordinary), LEFT_OUT, cap=CAP)


if __name__ == "__main__":
    main()

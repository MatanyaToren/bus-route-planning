"""Why do the buses of section C of the figure fits-ahead come in groups two minutes apart in slow traffic? Is it a traffic light?

The section is the `bad` one of tails_examples.py. Slow traffic: the last 30 minutes at SLOW times the free road or more; clear: under CLEAR.
  groups      the travel times in slow traffic, and the distance at which their histogram is most like itself (tails_examples.spacing)
  clock       for every cycle of CYCLES seconds: do the moments at which buses reach the first stop, and the last one, fall at the same point of a clock of that length, on the same day? For all pairs
              of buses of a day, the mean cosine of the angle between them on the clock: 0 if the moments have nothing to do with it, 1 if all fall on one point. Days are never compared with each other
  lights      the traffic lights of the map within traffic_signals.NEAR_M metres of the road, by their distance from the first stop
  standing    where buses stand: the seconds between two reports of a bus less than STILL_M metres apart, by the place on the section (PLACE metres), per bus
Buses report about once a minute, so a clock of 60 seconds could come from the reports. One of 120 could not, unless it is no stronger than that of 60.

bash analysis/run.sh light_groups
"""

import json

import numpy as np
import polars as pl
import stretches
import tails_ahead as T
import traffic_signals as S
from departures import LEFT_OUT, ordinary_days
from provenance import RESULTS, save
from tails_examples import spacing

from transit.route import to_metres
from transit.schemas import Position, RoutePoint, Section
from transit.sections import section_roads
from transit.store import ROADS_PATH, day_path

SLOW, CLEAR, CYCLES, STILL_M, PLACE = 1.8, 1.2, np.arange(50, 181), 15, 20


def on_the_clock(moment, day, cycle):
    """The mean cosine between two buses of one day on a clock of `cycle` seconds."""
    z = np.exp(2j * np.pi * moment / cycle)
    n = np.bincount(day)
    of_day = np.bincount(day, z.real) ** 2 + np.bincount(day, z.imag) ** 2
    return float((of_day - n).sum() / (n * (n - 1)).sum())


def lights_along(section):
    """How far along the section its lights are, in metres, and the section's length."""
    g = section_roads(Section.validate(section), RoutePoint.validate(pl.read_parquet(ROADS_PATH))).sort("point")
    line = to_metres(g["lat"].to_numpy(), g["lon"].to_numpy())
    step = np.diff(line, axis=0)
    size = np.hypot(*step.T)
    step, start, size = step[size > 0], line[:-1][size > 0], size[size > 0]
    lights, when = S.signals()
    part = np.clip(((lights[:, None] - start) * step).sum(2) / size**2, 0, 1)
    off = np.hypot(*np.moveaxis(lights[:, None] - (start + part[..., None] * step), 2, 0))
    near = off.min(1) <= S.NEAR_M
    piece = off[near].argmin(1)
    return np.sort(np.r_[0, np.cumsum(size)][piece] + part[near, piece] * size[piece]), size.sum(), when


def main():
    days = ordinary_days()
    stretches.ensure(days)
    one = json.loads((RESULTS / "tails_examples.json").read_text())["result"]["examples"]["bad"]
    key = one["key"]
    every = stretches.sections().filter(pl.col("section_id") == key)
    bucket = [every["from_code"][0] % stretches.BUCKETS]
    r = T.buses_of(days, bucket)[0].filter(pl.col("key") == key).with_columns(last=(pl.col("b30") - pl.col("free")).exp())
    out = {"name": one["name"], "free": one["free"], "groups": {}, "cycles": CYCLES, "clock": {}, "standing": {}}
    where = stretches.read(1, days, bucket, ["ride", "pattern_id"]).filter(pl.col("key") == key).select("ride", "day", "pattern_id").collect().join(every.unique("pattern_id").select("pattern_id", "from_m", "length_m"), on="pattern_id")
    for name, some in (("slow", r.filter(pl.col("last") >= SLOW)), ("clear", r.filter(pl.col("last") < CLEAR))):
        start, t, day = some["start_s"].to_numpy(), some["t"].to_numpy().astype(float), some["day"].to_numpy()
        out["groups"][name] = {"buses": len(t), "days": len(np.unique(day)), "times": np.round(np.sort(t), 1), **spacing(t)}
        out["clock"][name] = {k: [on_the_clock(m, day, c) for c in CYCLES] for k, m in (("start", start), ("end", start + t))}
        stood, n = np.zeros(int(every["length_m"][0] // PLACE) + 1), 0
        for (d,), g in some.join(where, on=["ride", "day"]).group_by("day"):
            p = pl.read_parquet(day_path(Position, days[d]), columns=["ride_id", "t", "along_road_m"]).with_columns(ride=pl.col("ride_id").hash(), at=pl.col("t").dt.epoch("ms") / 1000).drop("t")
            p = p.join(g.select("ride", "start_s", "t", "from_m", "length_m"), on="ride").sort("ride", "at").with_columns(place=pl.col("along_road_m") - pl.col("from_m"))
            p = p.with_columns(wait=(pl.col("at").shift(-1) - pl.col("at")).over("ride"), on=(pl.col("place").shift(-1) - pl.col("place")).over("ride")).filter(pl.col("place") >= 0, pl.col("place") < pl.col("length_m"), pl.col("on") < STILL_M, pl.col("wait") < 300)
            np.add.at(stood, (p["place"].to_numpy() // PLACE).astype(int), p["wait"].to_numpy())
            n += len(g)
        out["standing"][name] = stood / n
        c = out["clock"][name]
        print(f"{name}: {len(t)} buses, groups {spacing(t)}; clock at 60, 90, 118, 120, 122 s: " + "; ".join(f"{k} {[round(v[int(x - CYCLES[0])], 3) for x in (60, 90, 118, 120, 122)]}, strongest {CYCLES[int(np.argmax(v))]}" for k, v in c.items()))
        print("  seconds of standing per bus, by", PLACE, "m:", np.round(out["standing"][name]).astype(int), f"in all {stood.sum() / n:.0f}")
    out["lights"], out["length"], out["map"] = lights_along(every.unique("section_id"))
    print("lights at", np.round(out["lights"]), "of", round(out["length"]), "m")
    save("light_groups", out, __file__, days, LEFT_OUT, slow=SLOW, clear=CLEAR, still_m=STILL_M, place=PLACE, near_m=S.NEAR_M)


if __name__ == "__main__":
    main()

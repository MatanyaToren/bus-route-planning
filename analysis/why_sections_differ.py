"""Why do some sections have a long slow end and others not?

Each section is measured by itself, over all ordinary days, in seconds:
  clear    how far the 95th percentile of its buses lies above their median, in half hours with a congestion under CLEAR
  jam      the same in half hours over JAM
  jammed   the share of its half hours that are over JAM
The congestion of a bus's half hour comes from the other buses in it (stretches.prepare). A measure counts with at least LEAST buses on
LEAST_DAYS days (half hours for `jammed`).

Then the sections are compared by what they are like: the length of the road, the lights it passes and its sharp turns (traffic_signals.py),
the speed on a free road, how many lines drive it and how many buses a day, and how far it is from the centre of Tel Aviv.
  alone      the rank correlation of each measure with each property, and the same among sections of about the same length (the ranks are
             compared after taking away what the length says, by the median in LENGTHS groups of equal size)
  together   how well all properties guess a section's measure (a linear fit on logs), on sections of parts of the area it was not fitted on
             (squares of SQUARE_M); and how much of the differences between sections is real, from the two halves of the days: the most a guess could give
             The speed on a free road already holds the waits at the lights, so the fit is also done without it.
  close by   sections with a light against sections without one in the same square and about as long, because lights stand on busier roads
  spread     the same comparison for the differences between the buses of one half hour (standard deviation in seconds, variance of the log), and for the median travel time, in clear and in jammed half hours
  next light sections without a light, by whether the next section (the one most lines drive after it) has one: a jam can be the queue from there
  lights     the slow end by the number of lights, at each of a few lengths

uv run python analysis/why_sections_differ.py        (reads the stretches of stretches.py; traffic_signals.py must have run)
"""

import numpy as np
import polars as pl
import stretches
import traffic_signals
from departures import CAP, LEFT_OUT, ordinary_days
from provenance import save
from scipy.stats import spearmanr

from transit.config import AREA
from transit.route import to_metres
from transit.schemas import RoutePoint
from transit.store import ROADS_PATH, read_table

CLEAR, JAM, LEAST, LEAST_DAYS, LEAST_CELLS = 1.25, 1.8, 200, 10, 200
LENGTHS, SQUARE_M, FOLDS, LEAST_GROUP, ALIKE = 10, 2000, 10, 20, 1.2
CENTRE = (32.0740, 34.7920)  # the Azrieli junction
EDGES = [0, 250, 350, 500, 800, 5000]  # metres
Q = (0.1, 0.25, 0.5, 0.75, 0.9)
MEASURES = ["clear", "jam", "jammed"]
PROPERTIES = ["length", "lights", "turns", "speed", "lines", "buses", "centre"]


def measures(r, n_days):
    """Per section: the measures over all days and over each half of them, its free road, lines and buses a day."""
    b = r.filter(pl.col("state").is_not_null()).select("key", "day", "half", "x", "now", "bin").collect()
    out = r.group_by("key").agg(free_s=pl.col("free").first().exp(), lines=pl.col("line").n_unique(), buses=pl.len() / n_days).collect()

    def end(some, name, least, least_days):
        s = some.group_by("key").agg(pl.len(), days=pl.col("day").n_unique(), v=pl.col("x").quantile(0.95) - pl.col("x").median())
        return s.filter(pl.col("len") >= least, pl.col("days") >= least_days).select("key", pl.col("v").alias(name))

    for name, where in (("clear", pl.col("now") < CLEAR), ("jam", pl.col("now") > JAM)):
        out = out.join(end(b.filter(where), name, LEAST, LEAST_DAYS), on="key", how="left")
        for h in (0, 1):
            out = out.join(end(b.filter(where, pl.col("half") == h), f"{name}_{h}", LEAST // 2, LEAST_DAYS // 2), on="key", how="left")
    # how much the buses of one half hour differ from each other (standard deviation in s, and variance of the log), so that shallow and deep jams are not mixed
    inside = r.filter(pl.col("cell_now").is_not_null()).select("key", "bin", "day", "x", "cell_now", "n_cell", d=pl.col("x") - pl.col("x").mean().over("key", "bin", "day"), dl=pl.col("lx") - pl.col("lx").mean().over("key", "bin", "day")).collect()
    for name, where in (("clear", pl.col("cell_now") < CLEAR), ("jam", pl.col("cell_now") > JAM)):
        s = inside.filter(where).group_by("key").agg(pl.len(), days=pl.col("day").n_unique(), v=(pl.col("d").pow(2).sum() / (1 - 1 / pl.col("n_cell")).sum()).sqrt(), log=pl.col("dl").pow(2).sum() / (1 - 1 / pl.col("n_cell")).sum(), time=pl.col("x").median())
        out = out.join(s.filter(pl.col("len") >= LEAST, pl.col("days") >= LEAST_DAYS).select("key", pl.col("v").alias(f"spread_{name}"), pl.col("log").alias(f"log_{name}"), pl.col("time").alias(f"time_{name}")), on="key", how="left")
    cells = r.filter(pl.col("cell_now").is_not_null()).group_by("key", "bin", "day", "half").agg(jam=pl.col("cell_now").first() > JAM).collect()
    share = lambda some, name, least: some.group_by("key").agg(pl.len(), v=pl.col("jam").mean()).filter(pl.col("len") >= least).select("key", pl.col("v").alias(name))
    out = out.join(share(cells, "jammed", LEAST_CELLS), on="key", how="left")
    for h in (0, 1):
        out = out.join(share(cells.filter(pl.col("half") == h), f"jammed_{h}", LEAST_CELLS // 2), on="key", how="left")
    return out


def with_properties(m):
    """The measured sections with both stops inside the study area (the lights were only asked for there), with what they are like."""
    place = stretches.patterns().select("pattern_id", from_sequence="stop_sequence", inside=pl.col("stop_lat").is_between(AREA["lat_min"], AREA["lat_max"]) & pl.col("stop_lon").is_between(AREA["lon_min"], AREA["lon_max"]))
    found = stretches.sections().join(place, on=["pattern_id", "from_sequence"]).join(place.with_columns(pl.col("from_sequence") - 1), on=["pattern_id", "from_sequence"], suffix="_next")
    found = found.filter(pl.col("inside") & pl.col("inside_next")).drop("inside", "inside_next").with_columns(key=pl.col("section_id").cast(pl.UInt64)).join(m.select("key"), on="key", how="semi")
    of = traffic_signals.on_sections(found.drop("key"), read_table(RoutePoint, ROADS_PATH)).with_columns(key=pl.col("section_id").cast(pl.UInt64)).drop("section_id")
    follows = found.join(found.select("pattern_id", pl.col("from_sequence") - 1, after="key"), on=["pattern_id", "from_sequence"]).group_by("key", "after").len()
    follows = follows.sort("key", "len", "after", descending=[False, True, False]).unique("key", keep="first", maintain_order=True)  # the section most patterns drive next
    of = of.join(follows.select("key", "after"), on="key", how="left").join(of.select(after="key", next_lights="lights"), on="after", how="left").drop("after")
    first = found.sort("section_id", "pattern_id").unique("section_id", keep="first", maintain_order=True)
    first = first.join(stretches.patterns().select("pattern_id", "stop_lat", "stop_lon", from_sequence="stop_sequence"), on=["pattern_id", "from_sequence"])
    at = to_metres(first["stop_lat"].to_numpy(), first["stop_lon"].to_numpy())
    middle = to_metres(np.array([CENTRE[0]]), np.array([CENTRE[1]]))[0]
    first = first.select("key", length="length_m", east=pl.Series(at[:, 0]), north=pl.Series(at[:, 1]), centre=pl.Series(np.hypot(*(at - middle).T)))
    return m.join(first, on="key").join(of, on="key").with_columns(speed=3.6 * pl.col("length") / pl.col("free_s")).sort("key")


def ranks_without_length(t, c):
    """The ranks of a column among the sections of about the same length."""
    return t.select(pl.col(c).rank().over(pl.col("length").qcut(LENGTHS)) / pl.len().over(pl.col("length").qcut(LENGTHS))).to_series().to_numpy()


def together(t, name, properties):
    """The share of the differences between sections (of the log of the measure; of the measure itself for `jammed`) that a fit on other squares gives, and its typical miss."""
    logs = np.column_stack([np.log1p(t[p].to_numpy().astype(float)) for p in properties]) if properties else np.zeros((len(t), 0))
    x = np.column_stack([np.ones(len(t)), logs])
    v = t[name].to_numpy()
    y = v if name == "jammed" else np.log(np.maximum(v, 1))
    square = t.select(s=(pl.col("east") // SQUARE_M).cast(pl.Int64) * 1000 + (pl.col("north") // SQUARE_M).cast(pl.Int64))["s"].to_numpy()
    names, square = np.unique(square, return_inverse=True)
    fold = np.random.default_rng(0).permutation(len(names))[square] % FOLDS
    guess, plain = np.empty(len(t)), np.empty(len(t))
    for f in range(FOLDS):
        learn = fold != f
        guess[~learn] = x[~learn] @ np.linalg.lstsq(x[learn], y[learn], rcond=None)[0]
        plain[~learn] = y[learn].mean()
    back = (lambda z: z) if name == "jammed" else np.exp
    return {"share": 1 - ((y - guess) ** 2).sum() / ((y - plain) ** 2).sum(), "miss": np.median(np.abs(back(guess) - v)), "miss_plain": np.median(np.abs(back(plain) - v))}


def close_by(t, name, lights="lights"):
    """Sections with a light (`lights`: on them, or on the next one) against those without one that start in the same square and are about as long (within ALIKE): for each
    section with a light, its measure less the mean of its partners', and how often it is more."""
    s = t.filter(pl.col(name).is_not_null(), pl.col(lights).is_not_null()).select("key", "length", lights=pl.col(lights), v=pl.col(name), square=(pl.col("east") // SQUARE_M).cast(pl.Int64) * 1000 + (pl.col("north") // SQUARE_M).cast(pl.Int64))
    p = s.filter(pl.col("lights") > 0).join(s.filter(pl.col("lights") == 0), on="square", suffix="_0").filter((pl.col("length") / pl.col("length_0")).log().abs() < np.log(ALIKE))
    d = p.group_by("key").agg(d=pl.col("v").first() - pl.col("v_0").mean())["d"]
    without = p.group_by("key").agg(v=pl.col("v").first(), v_0=pl.col("v_0").mean())
    return {"sections": len(d), "more": np.quantile(d, Q), "often": (d > 0).mean(), "with": np.quantile(without["v"], Q), "without": np.quantile(without["v_0"], Q)}


def main():
    days = ordinary_days()
    stretches.ensure(days)
    m = pl.concat([measures(stretches.prepare(stretches.read(1, days, b, ["ride", "line", "bin", "t"]), len(days)), len(days)) for b in stretches.pieces()])
    t = with_properties(m)
    out: dict = {"map_of": traffic_signals.signals()[1], "sections": len(t), "outside": len(m) - len(t), "properties": {p: np.quantile(t[p], Q) for p in PROPERTIES}, "measures": {}}
    print(f"{len(t):,} sections, {len(m) - len(t)} left out (a stop outside the study area); " + "; ".join(f"{p} {np.round(v, 1).tolist()}" for p, v in out["properties"].items()))
    for name in MEASURES:
        s = t.filter(pl.col(name).is_not_null())
        two = s.filter(pl.col(f"{name}_0").is_not_null(), pl.col(f"{name}_1").is_not_null())
        row: dict = {"sections": len(s), "values": np.quantile(s[name], Q), "halves": spearmanr(two[f"{name}_0"], two[f"{name}_1"])[0], "in_both_halves": len(two)}
        y = [f(two[f"{name}_{h}"].to_numpy()) for h in (0, 1) for f in ((lambda v: v) if name == "jammed" else (lambda v: np.log(np.maximum(v, 1))),)]
        c = np.corrcoef(*y)[0, 1]
        row["most"] = 2 * c / (1 + c)  # the share of the differences that is real and not chance, for a measure over all days (Spearman-Brown, from the two halves)
        left = ranks_without_length(s, name)
        row["alone"] = {p: {"rank": spearmanr(s[p], s[name])[0], "same_length": None if p == "length" else spearmanr(ranks_without_length(s, p), left)[0]} for p in PROPERTIES}
        row["together"] = {"all": together(s, name, PROPERTIES), "length": together(s, name, ["length"]), "length and lights": together(s, name, ["length", "lights"]), "without speed": together(s, name, [p for p in PROPERTIES if p != "speed"]),
                           "without speed or lights": together(s, name, [p for p in PROPERTIES if p not in ("speed", "lights")])}  # fmt: skip
        row["close_by"] = close_by(s, name)
        g = s.with_columns(at=pl.col("length").cut(EDGES[1:-1]).to_physical(), n=pl.col("lights").clip(0, 3)).group_by("at", "n").agg(pl.len(), q=pl.concat_list(*(pl.col(name).quantile(q) for q in Q)))
        row["by_lights"] = [{"length": a, "lights": n, "sections": c, "q": q} for a, n, c, q in g.filter(pl.col("len") >= LEAST_GROUP).sort("at", "n").rows()]
        out["measures"][name] = row
        print(f"\n{name}: {len(s):,} sections, {np.round(row['values'], 3).tolist()}; between halves of the days: rank {row['halves']:.2f}, share that is real {row['most']:.2f} ({len(two):,})")
        print("   " + "; ".join(f"{p} {v['rank']:+.2f}" + ("" if v["same_length"] is None else f" ({v['same_length']:+.2f} at the same length)") for p, v in row["alone"].items()))
        print("   " + "; ".join(f"{k}: share {v['share']:.2f}, miss {v['miss']:.3g} against {v['miss_plain']:.3g}" for k, v in row["together"].items()))
        print(f"   a light against none, close by and as long: {row['close_by']['sections']} sections, {np.round(row['close_by']['more'], 3).tolist()}, more on {row['close_by']['often']:.0%}")
        for g in row["by_lights"]:
            print(f"   {EDGES[g['length']]}-{EDGES[g['length'] + 1]} m, {g['lights']} lights: {g['sections']:4d} sections, {np.round(g['q'], 3).tolist()}")
    none = t.filter(pl.col("lights") == 0)
    out["spread"] = {name: close_by(t, name) for name in ("spread_clear", "spread_jam", "log_clear", "log_jam", "time_clear", "time_jam")}
    out["next_light"] = {name: close_by(none, name, "next_lights") for name in (*MEASURES, "spread_clear", "spread_jam", "log_clear", "log_jam")}
    for what in ("spread", "next_light"):
        for name, v in out[what].items():
            print(f"{what} {name}: {v['sections']} sections; with a light {np.round(v['with'], 3).tolist()}, without {np.round(v['without'], 3).tolist()}, difference {np.round(v['more'], 3).tolist()}, more on {v['often']:.0%}")
    out["edges"] = EDGES
    save("why_sections_differ", out, __file__, days, LEFT_OUT, cap=CAP, clear=CLEAR, jam=JAM, least_buses=LEAST, least_days=LEAST_DAYS, least_half_hours=LEAST_CELLS, near_m=traffic_signals.NEAR_M,
         same_junction_m=traffic_signals.SAME_JUNCTION_M, length_groups=LENGTHS, square_m=SQUARE_M, least_group=LEAST_GROUP, alike=ALIKE, map_of=out["map_of"])  # fmt: skip


if __name__ == "__main__":
    main()

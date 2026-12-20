"""The road has a given congestion now. How long do the buses take later the same day? Each section by itself, in seconds too.

Every half hour of every day on a section gets its congestion from all its buses (stretches.prepare's cell_state, at least LEAST_IN
buses). The half hours of all days with the same congestion are put together, whatever the time of day (same_hour_or_level.py shows
why), and we look at the buses that reach the same section AHEAD half hours later. They are other buses, so nothing is counted twice.
Per section and level now (at least LEAST buses later, from LEAST_CELLS half hours on LEAST_DAYS days):
  the buses later     the 5th, 50th, 95th and 99th percentile of their times, over the section's free road and in seconds
  the road later      how often the half hour is then over 1.8 (at least LEAST_IN buses in it); "any" is the same without knowing the level now.
                      "hour" is the fair baseline: how often the same section is over 1.8 at that same later half hour of the day on the
                      other days (at least LEAST_OTHER of them), averaged over the jams; "beyond" = over18 - hour is what today's jam adds
  parts of the day    how often it is over 1.8 after a level now that was seen in the morning, around noon and in the afternoon, apart
  a fixed margin      the best guess is the median of the later buses at that level now; the margin above and below it is one number of
                      seconds per section, the same at every level, so that 5% of all its buses are later and 5% earlier. Against it,
                      the limits of that level itself. Both learnt on one half of the days and judged on the other: the share of buses
                      later, and earlier, than the limits (5% is right)
Then the quantiles of each number over the sections.

uv run python analysis/later.py        (reads the stretches of stretches.py)
"""

import numpy as np
import polars as pl
import stretches
from departures import CAP, LEFT_OUT, ordinary_days
from next_section import PARTS, Q, part_of_day, quantiles
from provenance import save
from stretches import LEAST_IN, PIECES, STATES, STATE_NAMES

LEAST, LEAST_CELLS, LEAST_DAYS, LEAST_LEARN, LEAST_OTHER = 200, 20, 10, 100, 10
AHEAD = (1, 2, 4, 8)  # half hours
JAM = 1.8


def measure(days, buckets):
    r = stretches.prepare(stretches.read(1, days, buckets, ["bin", "t"]), len(days)).select("key", "bin", "day", "half", "x", "free", "cell_now", "cell_state").collect()
    cells = r.group_by("key", "bin", "day").agg(pl.col("cell_now", "cell_state").first()).drop_nulls()
    any_jam = cells.group_by("key").agg(any=(pl.col("cell_now") > JAM).mean(), any_cells=pl.len())
    # how often each half hour of the day is over 1.8 on a section, over all days; the day itself is taken out below
    at_hour = cells.group_by("key", "bin").agg(n_days=pl.len(), n_jam=(pl.col("cell_now") > JAM).sum())
    buses, road, parts, margins = [], [], [], []
    for ahead in AHEAD:
        now = cells.select("key", "day", "bin", was="cell_state", level="cell_now", target=pl.col("bin") + ahead)
        # every bus later
        b = r.join(now.drop("bin", "level"), left_on=["key", "day", "bin"], right_on=["key", "day", "target"])
        q = lambda p: pl.col("x").quantile(p, "linear")
        g = b.group_by("key", "was").agg(pl.len(), days=pl.col("day").n_unique(), cells=pl.struct("day", "bin").n_unique(), free=pl.col("free").first().exp(), s05=q(0.05), s50=q(0.5), s95=q(0.95), s99=q(0.99))
        g = g.filter(pl.col("len") >= LEAST, pl.col("cells") >= LEAST_CELLS, pl.col("days") >= LEAST_DAYS)
        g = g.with_columns(*(((pl.col(c) / pl.col("free")).alias("r" + c[1:])) for c in ("s05", "s50", "s95", "s99")), up=pl.col("s95") - pl.col("s50"), down=pl.col("s50") - pl.col("s05"))
        buses.append(g.with_columns(ahead=pl.lit(ahead)))
        # the road later
        c = now.join(cells.select("key", "day", "bin", then="cell_now"), left_on=["key", "day", "target"], right_on=["key", "day", "bin"]).with_columns(part=part_of_day(pl.col("bin")), jam=pl.col("then") > JAM)
        c = c.join(at_hour, left_on=["key", "target"], right_on=["key", "bin"]).with_columns(hour=(pl.col("n_jam") - pl.col("jam")) / (pl.col("n_days") - 1))
        c = c.filter(pl.col("n_days") - 1 >= LEAST_OTHER)
        g = c.group_by("key", "was").agg(cells=pl.len(), days=pl.col("day").n_unique(), over18=pl.col("jam").mean(), hour=pl.col("hour").mean(), p50=pl.col("then").median())
        g = g.with_columns(beyond=pl.col("over18") - pl.col("hour"))
        road.append(g.filter(pl.col("cells") >= LEAST_CELLS, pl.col("days") >= LEAST_DAYS).join(any_jam, on="key").with_columns(ahead=pl.lit(ahead)))
        g = c.drop_nulls("part").group_by("key", "was", "part").agg(cells=pl.len(), days=pl.col("day").n_unique(), over18=pl.col("jam").mean(), hour=pl.col("hour").mean(), level=pl.col("level").median())
        g = g.with_columns(beyond=pl.col("over18") - pl.col("hour"))
        parts.append(g.filter(pl.col("cells") >= LEAST_CELLS, pl.col("days") >= LEAST_DAYS).with_columns(ahead=pl.lit(ahead)))
        if ahead != 1:
            continue
        at = b.group_by("key", "was", "half").agg(guess=q(0.5), high=q(0.95), low=q(0.05), n=pl.len()).filter(pl.col("n") >= LEAST_LEARN)
        off = b.join(at, on=["key", "was", "half"]).with_columns(off=pl.col("x") - pl.col("guess"))
        one = off.group_by("key", "half").agg(up=pl.col("off").quantile(0.95, "linear"), down=pl.col("off").quantile(0.05, "linear"))
        learnt = at.join(one, on=["key", "half"]).with_columns(half=1 - pl.col("half"))
        j = b.join(learnt.drop("n"), on=["key", "was", "half"])
        g = j.group_by("key", "was").agg(pl.len(), days=pl.col("day").n_unique(), fixed_late=(pl.col("x") > pl.col("guess") + pl.col("up")).mean(), fixed_early=(pl.col("x") < pl.col("guess") + pl.col("down")).mean(),
                                         own_late=(pl.col("x") > pl.col("high")).mean(), own_early=(pl.col("x") < pl.col("low")).mean())  # fmt: skip
        margins.append(g.filter(pl.col("len") >= LEAST, pl.col("days") >= LEAST_DAYS))
    return tuple(pl.concat(v) for v in (buses, road, parts, margins))


def per_level(v, columns, least=20):
    return {STATE_NAMES[i]: {"sections": h.height} | quantiles(h, columns) for i in range(len(STATE_NAMES)) if (h := v.filter(pl.col("was") == i)).height >= least}


def main():
    days = ordinary_days()
    stretches.ensure(days)
    found = [measure(days, b) for b in stretches.pieces(PIECES)]
    buses, road, parts, margins = (pl.concat(v) for v in zip(*found))
    out = {"levels": STATE_NAMES, "ahead_min": [30 * a for a in AHEAD], "sections": buses["key"].n_unique(), "buses": {}, "road": {}, "parts": {}, "same": {}}
    for a in AHEAD:
        name = str(30 * a)
        here = lambda v: v.filter(pl.col("ahead") == a)
        out["buses"][name] = per_level(here(buses), ["s05", "s50", "s95", "s99", "r05", "r50", "r95", "r99", "up", "down"])
        out["road"][name] = per_level(here(road), ["over18", "hour", "beyond", "p50", "any"])
        for level, w in out["buses"][name].items():
            print(f"{name:>4s} min after {level:10s} {w['sections']:5d} sections: 5/50/95/99% {w['r05'][2]:.2f} {w['r50'][2]:.2f} {w['r95'][2]:.2f} {w['r99'][2]:.2f} of the free road; 95% is {w['up'][2]:.0f} s over the median ({w['up'][1]:.0f} to {w['up'][3]:.0f}), 5% {w['down'][2]:.0f} s under;"
                  + (f" road over 1.8 {x['over18'][2]:.0%} ({x['over18'][1]:.0%} to {x['over18'][3]:.0%}), any time {x['any'][2]:.0%}" if (x := out["road"][name].get(level)) else ""))  # fmt: skip
        # the same sections and level in two parts of the day
        out["parts"][name] = {}
        for i, p in list(enumerate(PARTS))[1:]:
            both = here(parts).filter(pl.col("part") == 0).join(here(parts).filter(pl.col("part") == i), on=["key", "was"], suffix="_late").with_columns(more=pl.col("over18_late") - pl.col("over18"), more_beyond=pl.col("beyond_late") - pl.col("beyond"))
            out["parts"][name][p] = per_level(both, ["over18", "over18_late", "more", "hour", "hour_late", "beyond", "beyond_late", "more_beyond", "level", "level_late"])
            for level in STATE_NAMES[3:]:
                if w := out["parts"][name][p].get(level):
                    print(f"        {p} against morning, {level}, {w['sections']} sections: {w['over18'][2]:.0%} in the morning, {w['over18_late'][2]:.0%}; difference {np.round(w['more'], 2)};"
                          f" by the hour alone {w['hour'][2]:.0%} and {w['hour_late'][2]:.0%}; beyond it {w['beyond'][2]:.0%} and {w['beyond_late'][2]:.0%}, difference {np.round(w['more_beyond'], 2)}; level now {w['level'][2]:.2f} and {w['level_late'][2]:.2f}")
    # the sections seen at a heavy jam at every one of the times, so that the decay is not one of different sections
    for i in (4, 5):
        v = road.filter(pl.col("was") == i)
        v = v.filter(pl.len().over("key") == len(AHEAD))
        out["same"][STATE_NAMES[i]] = {"sections": v["key"].n_unique(), "any": np.quantile(v.unique("key")["any"], Q), "over18": [np.quantile(v.filter(pl.col("ahead") == a)["over18"], Q) for a in AHEAD],
                                     **{k: [np.quantile(v.filter(pl.col("ahead") == a)[k], Q) for a in AHEAD] for k in ("hour", "beyond")}, "beyond_positive": [float((v.filter(pl.col("ahead") == a)["beyond"] > 0).mean()) for a in AHEAD]}
        print("same sections", STATE_NAMES[i], out["same"][STATE_NAMES[i]]["sections"], np.round(out["same"][STATE_NAMES[i]]["over18"], 2).tolist(), "hour", np.round(out["same"][STATE_NAMES[i]]["hour"], 2).tolist(), "beyond", np.round(out["same"][STATE_NAMES[i]]["beyond"], 2).tolist(), out["same"][STATE_NAMES[i]]["beyond_positive"], "any", np.round(out["same"][STATE_NAMES[i]]["any"], 2))
    out["margin"] = per_level(margins, ["fixed_late", "fixed_early", "own_late", "own_early"])
    for level, w in out["margin"].items():
        print(f"{level:10s} {w['sections']:5d} sections; fixed margin: later {w['fixed_late'][2]:.1%}, earlier {w['fixed_early'][2]:.1%}; the level's own limits: {w['own_late'][2]:.1%}, {w['own_early'][2]:.1%}")
    # One section drawn in full: the one with the most buses half an hour after a congestion over 2.5
    key = buses.filter(pl.col("ahead") == 1, pl.col("was") == len(STATES)).sort("len", "key")["key"][-1]
    piece = next(b for b in stretches.pieces(PIECES) if key in set(stretches.read(1, days, b, []).select("key").unique().collect()["key"]))
    r = stretches.prepare(stretches.read(1, days, piece, ["bin", "t"]).filter(pl.col("key") == key), len(days)).select("bin", "day", "x", "cell_state").collect()
    now = r.drop_nulls().group_by("day", "bin").agg(was=pl.col("cell_state").first()).with_columns(bin=pl.col("bin") + 1)
    r = r.drop("cell_state").join(now, on=["day", "bin"])
    top = float(r.filter(pl.col("was") == len(STATES))["x"].quantile(0.995))
    edges = np.linspace(0, top, 61)
    out["example"] = {"stops": list(stretches.stretch_names(1, [key])[key]), "edges": edges, "rows": [
        {"level": STATE_NAMES[i], "buses": len(x), "counts": np.histogram(x, edges)[0], "quantiles": np.quantile(x, (0.05, 0.5, 0.95, 0.99))} for i in range(len(STATE_NAMES)) if len(x := r.filter(pl.col("was") == i)["x"].to_numpy()) >= LEAST]}  # fmt: skip
    print(out["example"]["stops"], [(v["level"], v["buses"], np.round(v["quantiles"])) for v in out["example"]["rows"]])
    save("later", out, __file__, days, LEFT_OUT, cap=CAP, least_in_half_hour=LEAST_IN, least_buses=LEAST, least_half_hours=LEAST_CELLS, least_days=LEAST_DAYS, least_learning=LEAST_LEARN, least_other_days=LEAST_OTHER, states=STATES, jam=JAM)


if __name__ == "__main__":
    main()

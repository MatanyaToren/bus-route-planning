"""The tails: how much later, or earlier, than usual a bus can be, in seconds, and whether we can say in advance where the limits are.

A passenger loses little to a bus 20 seconds slower than usual, and a lot to one 5 minutes slower, or to one that came early and left
without them. So here we look at the ends of the distribution, not at its variance. Each section by itself (and each stretch of 3 or 8
sections in a row), in seconds.

Every bus gets the level of congestion of its half hour on its day from the other buses of that half hour (not the bus itself), against
the section's free road, in the classes of stretches.py (stretches.prepare). Then:

  the tails     for each section and level: how far the 95th and 99th percentiles of the travel time lie above the median, how far the
                5th and 1st lie below it, and the share of buses more than 2 and 5 minutes over the median.
  the limits    a forecast of the limits that 95% of the buses stay under and 95% stay over, learnt on every other day and judged on the
                days between (then the other way round). The forecast knows, step by step:
                  the section        the limits of all its buses
                  the half hour      the limits at that half hour of the day
                  the last buses     the limits when the last buses before it (up to ROAD in the ROAD_MIN minutes before, of any line)
                                     showed the same level of congestion; the half hour's if there were none
                  the level          the limits at the level the half hour turned out to have (not known in advance: a reference)
                  level and line     the limits of its line at that level (the level's if the line has too few buses there)
                  level and hour     the limits at that level and that half hour of the day (the level's if too few)
                On the judging days, per section and level: the share of buses later than the upper limit (it should be 5%), how many
                seconds late they are then, the share earlier than the lower limit, and how far the upper limit lies above the median
                of that level (the margin a passenger would plan with).
  what differs    at the same level: how far apart the medians and the 95% limits of the lines are, and those of the half hours of
                  the day, in seconds. Each is worked out on both halves of the days, and only what the two halves have in common counts
                  (the covariance of their differences from the level's own), so that chance does not.
A forecast cell needs LEAST_Q buses on the learning days, or the step before is used. All steps are judged on the same buses: those
whose half hour has a level, at a level the section has LEAST_Q learning buses for.

uv run python analysis/tails.py        (reads the stretches of stretches.py)
"""

import numpy as np
import polars as pl
import stretches
from departures import CAP, LEFT_OUT, ordinary_days
from provenance import save
from stretches import LEAST_IN, PIECES, ROAD, ROAD_MIN, STATES, STATE_NAMES, last_buses, state_of

LEAST, LEAST_DAYS, LEAST_Q, LEAST_JUDGED = 200, 10, 40, 100
QS = {"q01": 0.01, "q05": 0.05, "q50": 0.5, "q95": 0.95, "q99": 0.99}
OVER = (120, 300)
INFO = ["the section", "the half hour", "the last buses", "the level", "level and line", "level and hour"]
STEPS = "shrlnb"
Q = (0.1, 0.25, 0.5, 0.75, 0.9)


def buses(k, days, buckets, columns=(), keys=None):
    """The buses of some of the stretches (`buckets`, see stretches.pieces; only `keys` if given): every bus with the level of its half hour
    (from the others, stretches.prepare) and the level the last buses before it showed (stretches.last_buses). `columns`: more columns of
    stretches.read to keep."""
    r = stretches.read(k, days, buckets, ["ride", "line", "minute", "bin", "t", *columns])
    if keys is not None:  # everything in the preparation is per stretch, so the other stretches can be left out first
        r = r.filter(pl.col("key").is_in(keys))
    r = stretches.prepare(r, len(days)).sort("key", "day", "minute", "ride")
    road = state_of((last_buses("lx") - pl.col("free")).exp())
    return r.with_columns(road=road).select("key", "line", "bin", "day", "half", "x", "state", "road", *columns).collect()


def tails(r):
    """Per section and level, over all days: the quantiles in seconds, the share of buses far over the median, and how much of the slowest 1%
    comes from the one day that has most of them."""
    s = r.filter(pl.col("state").is_not_null()).with_columns(n=pl.len().over("key", "state"), days=pl.col("day").n_unique().over("key", "state"))
    s = s.filter(pl.col("n") >= LEAST, pl.col("days") >= LEAST_DAYS).with_columns(mid=pl.col("x").median().over("key", "state"))
    slow = s.filter(pl.col("x") > pl.col("x").quantile(0.99).over("key", "state")).group_by("key", "state", "day").len()
    slow = slow.group_by("key", "state").agg(one_day=pl.col("len").max() / pl.col("len").sum(), slow_days=pl.len(), slow_buses=pl.col("len").sum())
    return s.group_by("key", "state").agg(pl.len(), *(pl.col("x").quantile(q).alias(n) for n, q in QS.items()), *((pl.col("x") > pl.col("mid") + o).mean().alias(f"over_{o}") for o in OVER)).join(slow, on=["key", "state"], how="left")


def limits(r):
    """Per section and level: how the forecast limits of each step did on days they were not learnt from."""
    out = []
    for h in (0, 1):
        learn, judge = r.filter(pl.col("half") != h), r.filter((pl.col("half") == h) & pl.col("state").is_not_null())
        cut = lambda by, name: learn.filter(pl.all_horizontal(pl.col(c).is_not_null() for c in by)).group_by(by).agg(
            pl.len().alias(f"n_{name}"), pl.col("x").quantile(0.05).alias(f"lo_{name}"), pl.col("x").quantile(0.95).alias(f"hi_{name}"), pl.col("x").median().alias(f"mid_{name}"))
        j = judge.join(cut(["key"], "s"), on="key", how="left").join(cut(["key", "bin"], "h"), on=["key", "bin"], how="left")
        j = j.join(cut(["key", "road"], "r"), on=["key", "road"], how="left").join(cut(["key", "state"], "l"), on=["key", "state"], how="left")
        j = j.join(cut(["key", "state", "line"], "n"), on=["key", "state", "line"], how="left").join(cut(["key", "state", "bin"], "b"), on=["key", "state", "bin"], how="left")
        j = j.filter(pl.col("n_l") >= LEAST_Q)
        enough = lambda c, n, else_: pl.when(pl.col(f"n_{n}") >= LEAST_Q).then(pl.col(f"{c}_{n}")).otherwise(else_)
        j = j.with_columns(**{f"{c}_h": enough(c, "h", pl.col(f"{c}_s")) for c in ("lo", "hi")}).with_columns(**{f"{c}_r": enough(c, "r", pl.col(f"{c}_h")) for c in ("lo", "hi")})
        j = j.with_columns(**{f"{c}_{n}": enough(c, n, pl.col(f"{c}_l")) for c in ("lo", "hi") for n in "nb"})
        out.append(j.select("key", "state", "half", "x", "mid_l", *(f"{c}_{n}" for c in ("lo", "hi") for n in STEPS)))
    j = pl.concat(out)
    j = j.filter(pl.len().over("key", "state", "half").min().over("key", "state") >= LEAST_JUDGED, pl.col("half").n_unique().over("key", "state") == 2)
    measures = []
    for n in STEPS:
        late = pl.col("x") > pl.col(f"hi_{n}")
        measures += [late.mean().alias(f"late_{n}"), ((pl.col("x") - pl.col(f"hi_{n}")).clip(0).sum() / late.sum()).alias(f"how_late_{n}"),
                     (pl.col("x") < pl.col(f"lo_{n}")).mean().alias(f"early_{n}"), (pl.col(f"hi_{n}") - pl.col("mid_l")).mean().alias(f"margin_{n}")]  # fmt: skip
    return j.group_by("key", "state").agg(pl.len(), *measures)


def what_differs(r, by):
    """Per section and level: how far apart the true medians and 95% limits of `by` (line or half hour) are, in seconds (signed root of a covariance)."""
    s = r.filter(pl.col("state").is_not_null())
    q = lambda *g: s.group_by(*g).agg(pl.len(), mid=pl.col("x").median(), hi=pl.col("x").quantile(0.95))
    m = q("key", "state", by, "half").filter(pl.col("len") >= LEAST_Q).join(q("key", "state", "half").drop("len"), on=["key", "state", "half"], suffix="_all")
    m = m.with_columns(d_mid=pl.col("mid") - pl.col("mid_all"), d_hi=pl.col("hi") - pl.col("hi_all")).select("key", "state", by, "half", "d_mid", "d_hi")
    a, b = (m.filter(pl.col("half") == h).drop("half") for h in (0, 1))
    m = a.join(b, on=["key", "state", by], suffix="_b")
    signed = lambda c: (pl.col(c) * pl.col(f"{c}_b")).mean()
    return m.group_by("key", "state").agg(pl.len().alias("groups"), mid=signed("d_mid"), hi=signed("d_hi")).filter(pl.col("groups") >= 3).with_columns(
        (pl.col(c).sign() * pl.col(c).abs().sqrt()).alias(c) for c in ("mid", "hi"))


def by_level(v, columns):
    """Per level, each measure over the sections: their 10/25/50/75/90% quantiles."""
    out = {}
    for s, name in enumerate(STATE_NAMES):
        here = v.filter(pl.col("state") == s)
        if len(here) >= 20:
            out[name] = {"sections": len(here), **{c: np.quantile(x, Q) for c, f in columns.items() if len(x := here.select(f).drop_nulls().drop_nans().to_series().to_numpy())}}
    return out


def main():
    days = ordinary_days()
    stretches.ensure(days)
    out: dict = {"levels": STATE_NAMES, "info": INFO}
    for k in (1, 3, 8):
        found = []
        for b in stretches.pieces(PIECES):
            r = buses(k, days, b)
            found.append((tails(r), limits(r), what_differs(r, "line"), what_differs(r, "bin")))
        t, f, dl, dh = (pl.concat([x[i] for x in found]) for i in range(4))
        sides = {"late_95": pl.col("q95") - pl.col("q50"), "late_99": pl.col("q99") - pl.col("q50"), "early_95": pl.col("q50") - pl.col("q05"), "early_99": pl.col("q50") - pl.col("q01"),
                 "median": pl.col("q50"), **{f"over_{o}": pl.col(f"over_{o}") for o in OVER}, **{c: pl.col(c) for c in ("one_day", "slow_days", "slow_buses")}}  # fmt: skip
        row = {"sections": t["key"].n_unique(), "tails": by_level(t, sides)}
        ends = t.filter(pl.col("state").is_in([0, len(STATE_NAMES) - 1])).filter(pl.len().over("key") == 2)  # the same sections on a clear road and in a heavy jam
        row["same_sections"] = by_level(ends, sides)
        row["limits"] = {name: {"sections": v["sections"], **{i: {m: v[f"{m}_{n}"] for m in ("late", "how_late", "early", "margin")} for i, n in zip(INFO, STEPS)}}
                         for name, v in by_level(f, {f"{m}_{n}": pl.col(f"{m}_{n}") for m in ("late", "how_late", "early", "margin") for n in STEPS}).items()}  # fmt: skip
        row["differs"] = {"line": by_level(dl, {"median": pl.col("mid"), "limit_95": pl.col("hi")}), "half hour": by_level(dh, {"median": pl.col("mid"), "limit_95": pl.col("hi")})}
        out[str(k)] = row
        for name, v in row["tails"].items():
            print(f"{k} section{'s' if k > 1 else ''}, level {name:9s}: {v['sections']:5,} sections; median {v['median'][2]:5.0f} s; 95% late +{v['late_95'][2]:4.0f} s, 99% late +{v['late_99'][2]:4.0f} s; "
                  f"5% early -{v['early_95'][2]:3.0f} s, 1% early -{v['early_99'][2]:3.0f} s; over +2 min {v['over_120'][2]:.1%}, over +5 min {v['over_300'][2]:.1%}", flush=True)  # fmt: skip
        for name, v in row["limits"].items():
            print(f"   limits at level {name:9s} ({v['sections']:,} sections): " + "; ".join(f"{i}: {v[i]['late'][2]:.0%} late by {v[i]['how_late'][2]:.0f} s, {v[i]['early'][2]:.0%} early, margin {v[i]['margin'][2]:.0f} s" for i in INFO), flush=True)
        for what, d in row["differs"].items():
            for name, v in d.items():
                print(f"   at level {name:9s}, {what}s differ ({v['sections']:,} sections): median by {v['median'][2]:.1f} s (middle half {v['median'][1]:.1f} to {v['median'][3]:.1f}), 95% limit by {v['limit_95'][2]:.1f} s (middle half {v['limit_95'][1]:.1f} to {v['limit_95'][3]:.1f}, top tenth over {v['limit_95'][4]:.1f})", flush=True)
    save("tails", out, __file__, days, LEFT_OUT, cap=CAP, least_buses=LEAST, least_days=LEAST_DAYS, least_for_a_limit=LEAST_Q, least_judged_per_half=LEAST_JUDGED, road_buses=ROAD, road_minutes=ROAD_MIN, over_s=OVER, levels=STATES, least_in_half_hour=LEAST_IN)


if __name__ == "__main__":
    main()

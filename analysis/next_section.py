"""When a section has a given congestion, how is the section next to it at that moment? Each pair of sections by itself, in seconds too.

Half hours of all days are put together by how congested the first section was in them, not by the time of day (same_hour_or_level.py
shows why). The buses are split in two by the ride: one group tells the congestion of the first section, the other group measures the
second one, so that no bus is on both sides (then the groups change places). The congestion of a section in a half hour is the typical
(geometric mean) travel time of the group's buses, at least LEAST_SIDE of them, over the section's free road (stretches.prepare).
Pairs: two sections of one line, the second one STEPS further along; and, for what the whole city does together, two sections FAR metres
apart which no line drives both (departures.without_a_common_line).
Per pair and level of the first section (at least LEAST half hours on LEAST_DAYS days):
  the second section    its congestion (5th, 25th, 50th, 75th, 95th percentile over the half hours), and how often it is over 1.8 and 2.5
  which one first       of the jams that start on one of the two and reach the other (none of them over JAM in one half hour, one in the
                        next, both in the one after): which one had it first. The same for jams that end: which one cleared first. Whole
                        sequences only, so that a section which hovers around JAM is not counted again and again. (How often a section is
                        jammed half an hour after the other would not do: it is higher for whichever of the two is jammed more often.)
                        At least LEAST_JAMS such jams per pair
  parts of the day      its median congestion at that level in the morning, around noon and in the late afternoon, apart
  a forecast            of the second section's mean time in the half hour, by the median of the half hours of the other half of the days
                        that were alike in what is known (WAYS); how many seconds it is off, on average. A way uses the step before it
                        where fewer than LEAST_LEARN half hours were alike
Then the summary over the pairs: the quantiles of each of these numbers.

uv run python analysis/next_section.py        (reads the stretches of stretches.py)
"""

import numpy as np
import polars as pl
import stretches
from scipy.stats import binom
from departures import BIN_MIN, CAP, FIRST_MIN, LEFT_OUT, Days, along_a_line, ordinary_days, without_a_common_line
from provenance import save
from stretches import PIECES, STATES, STATE_NAMES, state_of

LEAST_SIDE, LEAST, LEAST_DAYS, LEAST_LEARN = 3, 20, 10, 10
STEPS, FAR, FAR_PAIRS, CHUNK = (1, 2, 3, 5, 8), (8000, 16000), 5000, 1000
PARTS = {"morning": (7, 10), "noon": (10, 14), "afternoon": (14, 19)}
Q = (0.1, 0.25, 0.5, 0.75, 0.9)
JAM, LEAST_JAMS = 1.8, 10  # a jam, for which section has it first; jams a pair must have seen start (or end) on one section before the other
PAIR = ["a", "b"]
# what is known -> how half hours must be alike, and the way to use where too few were
WAYS = {"nothing": ([], None), "time of day": (["bin"], "nothing"), "first section": (["first"], "nothing"), "first section and part of day": (["first", "part"], "first section"),
        "time of day and first section": (["bin", "first"], "time of day"), "itself": (["own"], "nothing"), "itself and first section": (["own", "first"], "itself"), "itself and time of day": (["own", "bin"], "itself")}  # fmt: skip


def half_hours(days, least=None, take=None):
    """Every half hour of every day on every section, per group of buses: its congestion, its mean travel time and its buses (at least
    `least` of them, LEAST_SIDE by default). With `take`, only that many buses of each group, drawn at random, set the two numbers."""
    least = least or LEAST_SIDE
    out = []
    for b in stretches.pieces(PIECES):
        r = stretches.prepare(stretches.read(1, days, b, ["ride", "bin", "t"]), len(days)).with_columns(side=(pl.col("ride") % 2).cast(pl.Int8))
        group = ["key", "bin", "day", "half", "side"]
        if take:
            r = r.filter(pl.len().over(group) >= least).filter(pl.col("ride").hash(1).rank("ordinal").over(group) <= take)
        c = r.group_by(group).agg(now=(pl.col("lx").mean() - pl.col("free").first()).exp(), seconds=pl.col("x").mean(), n=pl.len())
        if take:
            c = c.with_columns(n=pl.lit(least))  # it had that many
        out.append(c.filter(pl.col("n") >= least).with_columns(pl.col("now", "seconds").cast(pl.Float32), pl.col("bin", "day", "half").cast(pl.Int8), pl.col("n").cast(pl.Int16)).collect())
    return pl.concat(out)


def section_list(cells):
    """The sections with measured half hours, one row each with its place `s`, as departures.Days has them."""
    known = stretches.sections().unique("section_id", keep="first", maintain_order=True).join(cells.select(section_id=pl.col("key").cast(pl.Int64)).unique(), on="section_id")
    return known.sort("section_id").select("section_id", "length_m", "from_code", "to_code").with_row_index("s")


def pairs_of(days, cells):
    """Pairs of sections, by how many sections further along the second one is (0: far apart, without a common line)."""
    s = section_list(cells)
    d, ids = Days(days, s, None, None, stretches.patterns(), stretches.sections()), s["section_id"].to_numpy().astype(np.uint64)
    out = {n: along_a_line(d, n) for n in STEPS}
    a, b = without_a_common_line(d, *FAR, FAR_PAIRS)
    out[0] = (a, b, np.full(len(a), np.nan))
    return {n: pl.DataFrame({"a": ids[a], "b": ids[b], "metres": m}).unique(PAIR, keep="first", maintain_order=True) for n, (a, b, m) in out.items()}


def part_of_day(bin):
    """The place in PARTS of a half hour of the day; null outside them."""
    hour = bin.cast(pl.Int32) * BIN_MIN + FIRST_MIN
    return pl.coalesce(*(pl.when((hour >= 60 * lo) & (hour < 60 * hi)).then(pl.lit(i, pl.Int8)) for i, (lo, hi) in enumerate(PARTS.values())))


def together(cells, pairs):
    """The half hours in which both sections of a pair had enough buses, the first seen by one group of buses and the second by the other."""
    first = cells.select("bin", "day", "half", "side", a="key", now_a="now")
    second = cells.select("bin", "day", "side", b="key", now_b="now", seconds="seconds")
    r = pairs.select(PAIR).join(first, on="a").join(second.with_columns(side=1 - pl.col("side")), on=["b", "bin", "day", "side"])
    r = r.join(second.select("b", "bin", "day", "side", own="now_b"), on=["b", "bin", "day", "side"], how="left")  # the second section, seen by the first one's group
    return r.with_columns(first=state_of(pl.col("now_a")), own=state_of(pl.col("own")), part=part_of_day(pl.col("bin")))


def at_levels(r):
    q = lambda p: pl.col("now_b").quantile(p, "linear")
    g = r.group_by(*PAIR, "first").agg(half_hours=pl.len() / 2, days=pl.col("day").n_unique(), p05=q(0.05), p25=q(0.25), p50=q(0.5), p75=q(0.75), p95=q(0.95), seconds=pl.col("seconds").median(),
                                       seconds95=pl.col("seconds").quantile(0.95, "linear"), over18=(pl.col("now_b") > 1.8).mean(), over25=(pl.col("now_b") > 2.5).mean())  # fmt: skip
    return g.filter(pl.col("half_hours") >= LEAST, pl.col("days") >= LEAST_DAYS)


def by_part(r):
    g = r.drop_nulls("part").group_by(*PAIR, "first", "part").agg(half_hours=pl.len() / 2, days=pl.col("day").n_unique(), p50=pl.col("now_b").median(), seconds=pl.col("seconds").median())
    return g.filter(pl.col("half_hours") >= LEAST, pl.col("days") >= LEAST_DAYS)


def forecasts(r):
    """How far off each way's forecast is, per pair and level of the first section; every way judged on the same half hours."""
    r = r.filter(pl.col("own").is_not_null(), pl.col("part").is_not_null())
    for name, (alike, instead) in WAYS.items():
        by = [*PAIR, *alike]
        m = r.group_by(*by, "half").agg(guess=pl.col("seconds").median(), n=pl.len() / 2).filter(pl.col("n") >= LEAST_LEARN)
        r = r.join(m.select(*by, half=(1 - pl.col("half")).cast(pl.Int8), **{name: "guess"}), on=[*by, "half"], how="left")
        if instead:
            r = r.with_columns(pl.coalesce(name, instead).alias(name))
    r = r.drop_nulls("nothing")
    g = r.group_by(*PAIR, "first").agg(half_hours=pl.len() / 2, days=pl.col("day").n_unique(), **{w: (pl.col(w) - pl.col("seconds")).abs().mean() for w in WAYS})
    return g.filter(pl.col("half_hours") >= LEAST, pl.col("days") >= LEAST_DAYS)


def spreading(r):
    """Per pair: the jams which start on one of the two sections and reach the other (three half hours in a row: none over JAM, one, both),
    by which of them was the one; and those which end (both, one, none), by which of them cleared first."""
    over = [*PAIR, "day", "side"]
    r = r.sort(*over, "bin").with_columns(a=pl.col("now_a") > JAM, b=pl.col("now_b") > JAM, pair_a="a", pair_b="b")
    at = lambda c, i: pl.col(c).shift(-i).over("pair_a", "pair_b", "day", "side")
    r = r.with_columns(whole=at("bin", 2) - pl.col("bin") == 2, jams=pl.col("a").cast(pl.Int8) + pl.col("b").cast(pl.Int8), behind=at("a", 1))
    r = r.with_columns(jams1=at("jams", 1), jams2=at("jams", 2)).filter("whole", pl.col("jams1") == 1)
    starts, ends = (pl.col("jams") == 0) & (pl.col("jams2") == 2), (pl.col("jams") == 2) & (pl.col("jams2") == 0)
    found = {"behind_first": starts & pl.col("behind"), "ahead_first": starts & ~pl.col("behind"), "ahead_clears": ends & pl.col("behind"), "behind_clears": ends & ~pl.col("behind")}
    return r.group_by(a="pair_a", b="pair_b").agg(**{name: what.sum() / 2 for name, what in found.items()})  # the two groups of buses see the same jam: half from each


def which_first(v):
    out = {}
    for name, ahead, behind in (("starts", "ahead_first", "behind_first"), ("ends", "ahead_clears", "behind_clears")):
        w = v.with_columns(n=pl.col(ahead) + pl.col(behind)).filter(pl.col("n") >= LEAST_JAMS).with_columns(share=pl.col(ahead) / pl.col("n"))
        n, k = w["n"].to_numpy(), w[ahead].to_numpy()
        low, high = binom.cdf(np.floor(k), np.floor(n), 0.5), binom.sf(np.ceil(k) - 1, np.ceil(n), 0.5)
        out[name] = {"pairs": w.height, "jams": float(n.sum()), "ahead": np.quantile(w["share"].to_numpy(), Q), "surely_ahead": float((high < 0.025).mean()), "surely_behind": float((low < 0.025).mean()),
                     "share": np.histogram(w["share"].to_numpy(), np.linspace(0, 1, 21))[0]}  # fmt: skip
        print(f"  a jam {name}: {w.height} pairs, the one ahead first in {np.round(out[name]['ahead'], 2)}; surely ahead {out[name]['surely_ahead']:.0%}, surely behind {out[name]['surely_behind']:.0%}")
    return out


def quantiles(v, columns):
    return {c: np.quantile(v[c].to_numpy(), Q) for c in columns}


def per_level(v, columns, least=20):
    return {STATE_NAMES[i]: {"pairs": h.height} | quantiles(h, columns) for i in range(len(STATE_NAMES)) if (h := v.filter(pl.col("first") == i)).height >= least}


def main():
    days = ordinary_days()
    stretches.ensure(days)
    cells = half_hours(days)
    print(f"{cells.height:,} half hours and groups of buses on {cells['key'].n_unique():,} sections")
    out = {"levels": STATE_NAMES, "parts": list(PARTS), "ways": list(WAYS), "steps": {}}
    for steps, pairs in pairs_of(days, cells).items():
        found = []
        for i in range(0, pairs.height, CHUNK):
            r = together(cells, pairs[i : i + CHUNK])
            found.append((at_levels(r), by_part(r), forecasts(r), spreading(r)) if steps == 1 else (at_levels(r),))
        v = pl.concat([f[0] for f in found])
        row = out["steps"][str(steps)] = {"pairs": v.select(PAIR).n_unique(), "metres": pairs["metres"].median(), "levels": per_level(v, v.columns[5:])}
        print(f"\n{steps} further along: {row['pairs']:,} pairs, {row['metres']:.0f} m")
        for level, w in row["levels"].items():
            print(f"  first {level:10s} {w['pairs']:5d} pairs; second: median {w['p50'][2]:.2f} ({w['p50'][1]:.2f} to {w['p50'][3]:.2f}), 95% {w['p95'][2]:.2f}, over 1.8 {w['over18'][2]:.0%} ({w['over18'][1]:.0%} to {w['over18'][3]:.0%}), over 2.5 {w['over25'][2]:.0%}")
        # The same pairs at both ends: those seen both under 1.1 or 1.1-1.25 and over 2.5
        ends = v.filter(pl.col("first") == 1).join(v.filter(pl.col("first") == 5), on=PAIR, suffix="_jam")
        row["same_pairs"] = {"pairs": ends.height, "more": float((ends["p50_jam"] > ends["p50"]).mean())} | quantiles(ends, ["p50", "p50_jam", "over18", "over18_jam", "seconds", "seconds_jam", "seconds95_jam"])
        print("  same pairs:", {k: x if np.isscalar(x) else np.round(x, 2).tolist() for k, x in row["same_pairs"].items()})
        if steps != 1:
            continue
        out["which_first"] = which_first(pl.concat([f[3] for f in found]))
        parts, off = pl.concat([f[1] for f in found]), pl.concat([f[2] for f in found])
        out["by_part"] = {name: per_level(parts.filter(pl.col("part") == i), ["p50", "seconds"]) for i, name in enumerate(PARTS)}
        for name, w in out["by_part"].items():
            print("  ", name, {k: (x["pairs"], round(float(x["p50"][2]), 2)) for k, x in w.items()})
        out["less_morning"] = {}  # on the pairs seen at that level in both parts of the day
        for i, name in list(enumerate(PARTS))[1:]:
            both = parts.filter(pl.col("part") == 0).join(parts.filter(pl.col("part") == i), on=[*PAIR, "first"], suffix="_late")
            both = both.with_columns(ratio=pl.col("p50_late") / pl.col("p50"), later=pl.col("seconds_late") - pl.col("seconds"))
            out["less_morning"][name] = per_level(both, ["p50", "p50_late", "ratio", "later"])
            for level, w in out["less_morning"][name].items():
                print(f"   {name} / morning, first {level}, {w['pairs']} pairs:", np.round(w["ratio"], 2), "seconds", np.round(w["later"], 1))
        out["forecast"] = per_level(off, list(WAYS))
        for i, level in enumerate(STATE_NAMES):
            o = off.filter(pl.col("first") == i)
            better = lambda x, y: float((o[x] < o[y]).mean())
            out["forecast"][level]["better"] = {"first section than time of day": better("first section", "time of day"), "with part of day": better("first section and part of day", "first section"),
                                                "first section on top of time of day": better("time of day and first section", "time of day"), "itself than first section": better("itself", "first section"),
                                                "itself than time of day": better("itself", "time of day"), "time of day on top of itself": better("itself and time of day", "itself"), "with first section": better("itself and first section", "itself")}  # fmt: skip
            w = out["forecast"][level]
            print(f"  {level:10s} off by (s):", {k: round(float(w[k][2]), 1) for k in WAYS}, {k: round(x, 2) for k, x in w["better"].items()})
        # Two pairs drawn in full: of the quarter of the pairs where a jam (over 2.5) reaches the next section most often, and of the quarter
        # where it does least often, the pair with the most half hours in which the first section is over 2.5
        jam = v.filter(pl.col("first") == len(STATES)).sort("half_hours", *PAIR)
        low, high = np.quantile(jam["over18"], (0.25, 0.75))
        for kind, those in (("reaches", pl.col("over18") >= high), ("stays", pl.col("over18") <= low)):
            a, b, share = jam.filter(those).select(*PAIR, "over18").row(-1)
            one = together(cells, pl.DataFrame({"a": [a], "b": [b]}, schema={"a": pl.UInt64, "b": pl.UInt64})).sort("day", "bin", "side")
            names = stretches.stretch_names(1, [a, b])
            out["example_" + kind] = {"first": list(names[a]), "second": list(names[b]), "over18": share, "now_first": one["now_a"], "now_second": one["now_b"]}
            print("example", kind, names[a], names[b], one.height, f"{share:.0%}")
    save("next_section", out, __file__, days, LEFT_OUT, cap=CAP, least_buses=LEAST_SIDE, least_half_hours=LEAST, least_days=LEAST_DAYS, least_learning=LEAST_LEARN, jam=JAM, least_jams=LEAST_JAMS, far_m=FAR, states=STATES)


if __name__ == "__main__":
    main()

"""Two buses on the same stretch at the same time differ. What explains it, on each stretch by itself, and at each level of congestion apart?

This replaces which_bus.py, which added up all stretches and all levels of congestion together.

Each stretch (one section, or 8 sections in a row) is measured alone. Its buses are put in three levels by the congestion of their half
hour on that day: the mean log time of all buses of the half hour, against the stretch's free road (cell_state of stretches.prepare;
one level for the whole half hour, since everything here is measured inside half hours). The three
levels are unions of the classes of stretches.py: under 1.25 (classes 0 and 1), 1.25 to 1.8 (2 and 3), over 1.8 (4 and 5). Each level
is then measured alone, and so is the whole stretch:
  the road       how much of the variance of a bus's log time is between half hours on the day (the hour and that day's traffic),
                 and how much is left between buses of the same half hour
  what is left   each bus less the mean of the other buses of its half hour. A forecast of this is learnt on half of the days and judged
                 on the other half, adding one thing at a time, each learnt on the same stretch and level only:
                   its line       how the line usually differs at that half hour of the day
                   the gaps       how long before it the last bus of its own line came (as a part of that line's usual gap there), and how
                                  long before it the last bus of any line came, in a few classes
                   its ride       how much slower than its line the same bus was on the sections 2 to 6 before this one (in proportion)
                 The gaps and the ride come from stretches.features. Each removes a part of the variance of what is left. The rest is not explained by these.
Everything also in seconds: the stretch's median time, the spread between buses of a half hour, and the 90th percentile of how far a bus
is from the others of its half hour, before and after the forecast.

For a few example stretches the result is kept in full; for all stretches with enough buses, how the parts are spread over stretches,
and what goes with a large or small part (number of lines, usual congestion, buses per half hour, length).

uv run python analysis/bus_differences.py        (reads the stretches and bus features of stretches.py)
"""

import numpy as np
import polars as pl
import stretches
from departures import CAP, LEFT_OUT, ordinary_days
from provenance import save
from stretches import BEFORE, LEAST_CELL, LEAST_IN, PIECES, STATES, STEADY, held_out

from transit.config import DATA_DIR
from transit.sections import find_sections
from transit.store import read_patterns

RUNS = [1, 8]
LEVELS, LEVEL_NAMES = [STATES[1], STATES[3]], ["under 1.25", "1.25–1.8", "over 1.8"]  # unions of the classes of stretches.py
LEAST = 300  # buses of a stretch at a level, in each half of the days, to measure it
LINE_CUTS, ANY_CUTS = [0.4, 0.7, 1.3, 2.0], [0.5, 2.0, 5.0]  # fewer classes than which_bus.py: each stretch learns them alone
Q = (0.1, 0.25, 0.5, 0.75, 0.9)
PARTS = ("line", "gap", "ride", "rest")


def classes(c, edges):
    """Classes of a gap, cut at `edges`; the last class: not known."""
    return pl.when(pl.col(c).is_null()).then(len(edges) + 1).otherwise(pl.col(c).cut(edges, left_closed=True).to_physical().cast(pl.Int64))


def buses(k, days, buckets):
    """All buses of some of the stretches over all days, each with its level, what it differs from the others of its half hour, and its features."""
    r = stretches.prepare(stretches.read(k, days, buckets, ["ride", "line", "seq", "bin", "t"]), len(days)).filter(pl.col("off").is_not_null())
    # one level per half hour, from all its buses: everything here is measured inside half hours (see stretches.py on cell_state)
    r = r.with_columns(level=(pl.col("cell_state") >= 2).cast(pl.Int32) + (pl.col("cell_state") >= 4).cast(pl.Int32), now=pl.col("cell_now")).collect()  # classes 0-1, 2-3, 4-5: LEVELS
    f = stretches.read_features(days).filter(pl.col("behind").is_not_null()).join(r.lazy().select("day", "ride", "seq"), on=["day", "ride", "seq"], how="semi")
    f = f.select("day", "ride", "seq", "behind", by_line=classes("line_ratio", LINE_CUTS), by_any=classes("any_gap", ANY_CUTS)).collect()
    return r.join(f, on=["day", "ride", "seq"])  # only buses with their whole ride so far: the same buses in every part


def learnt(r, by, value):
    """A mean of `value` per `by`, learnt on each half of the days and given to the buses of the other half, drawn towards 0 when it rests on
    few buses (0 where the other half has none)."""
    return held_out(r.lazy(), by, value, "m", steady=STEADY).with_columns(pl.col("m").fill_null(0.0)).drop("n_m").collect()


def parts(r, group):
    """Per stretch and `group`: the road's part, what each forecast takes away from what is left, and the same in seconds."""
    g = ["key", *group]
    r = learnt(r, [*g, "line", "bin"], "off").rename({"m": "p_line"}).with_columns(left1=pl.col("off") - pl.col("p_line"))
    r = learnt(r, [*g, "by_line", "by_any"], "left1").rename({"m": "p_gap"}).with_columns(left2=pl.col("left1") - pl.col("p_gap"))
    slope = r.group_by(*g, "half").agg(sl=(pl.col("left2") * pl.col("behind")).sum() / (pl.col("behind") ** 2).sum()).with_columns(half=1 - pl.col("half"))
    r = r.join(slope, on=[*g, "half"], how="left").with_columns(left3=pl.col("left2") - pl.col("sl").fill_null(0) * pl.col("behind"))
    sq = lambda c: (pl.col(c) ** 2).sum()
    within = (pl.col("off") ** 2 * (pl.col("n_cell") - 1) / pl.col("n_cell")).sum()
    out = r.group_by(g).agg(
        buses=pl.len(), fewest=pl.min_horizontal((pl.col("half") == 0).sum(), (pl.col("half") == 1).sum()),
        median_s=pl.col("x").median(), all_var=pl.col("lx").var(), within=within / pl.len(),
        line=(sq("off") - sq("left1")) / within, gap=(sq("left1") - sq("left2")) / within, ride=(sq("left2") - sq("left3")) / within,
        q90_before=pl.col("off").abs().quantile(0.9), q90_after=pl.col("left3").abs().quantile(0.9),
        now=pl.col("now").median(), per_half_hour=pl.col("n_cell").mean(),
    )  # fmt: skip
    # The same on each half of the days alone: how far the halves differ shows how much of a stretch's number is chance.
    halves = r.group_by(*g, "half").agg(
        line=(sq("off") - sq("left1")) / within, gap=(sq("left1") - sq("left2")) / within, ride=(sq("left2") - sq("left3")) / within,
        road=1 - (within / pl.len()) / pl.col("lx").var(),
    ).pivot("half", index=g, values=["road", "line", "gap", "ride"])  # fmt: skip
    out = out.join(halves, on=g, how="left")
    share = r.group_by(*g, "line").len().with_columns(share=pl.col("len") / pl.col("len").sum().over(g))
    out = out.join(share.group_by(g).agg(main_lines=(pl.col("share") >= 0.05).sum()), on=g)
    out = out.filter(pl.col("fewest") >= LEAST).with_columns(
        road=1 - pl.col("within") / pl.col("all_var"), rest=1 - pl.col("line") - pl.col("gap") - pl.col("ride"),
        within_s=pl.col("within").sqrt() * pl.col("median_s"),
        q90_before_s=(pl.col("q90_before").exp() - 1) * pl.col("median_s"), q90_after_s=(pl.col("q90_after").exp() - 1) * pl.col("median_s"),
    )  # fmt: skip
    return out


def chosen(whole):
    """Example stretches: the busiest, the one with the most buses over 1.8, a typical one (median buses among those measured at all three
    levels), and the one with the most main lines."""
    picks = [whole.sort("buses")["key"][-1]]
    jam = whole.filter(pl.col("jam_buses") > 0).sort("jam_buses")
    if len(jam):
        picks.append(jam["key"][-1])
    three = whole.filter(pl.col("levels") == len(LEVEL_NAMES)).sort("buses")
    if len(three):
        picks.append(three["key"][len(three) // 2])
    picks.append(whole.sort("main_lines", "buses")["key"][-1])
    return list(dict.fromkeys(picks))


def spread_of(t, col):
    """How a part is spread over stretches: as measured, and how much of that spread is real. A stretch's number on each half of the
    days carries its own chance; the covariance of the two halves over stretches leaves only what the stretches really differ by."""
    v = t[col].drop_nulls().to_numpy()
    if len(v) < 2:
        return None
    a, b = (t[f"{col}_{h}"].to_numpy() for h in (0, 1))
    ok = np.isfinite(a) & np.isfinite(b)
    real = np.cov(a[ok], b[ok])[0, 1] if ok.sum() > 2 else float("nan")
    return {"q": np.quantile(v, Q).tolist(), "mean": float(v.mean()), "histogram": np.histogram(np.clip(v, -0.2, 0.999), np.linspace(-0.2, 1, 49))[0].tolist(),
            "seen_sd": float(v.std()), "real_sd": float(np.sqrt(max(real, 0))), "chance_sd": float(np.sqrt(np.mean((a[ok] - b[ok]) ** 2) / 4)), "stretches": len(v)}  # fmt: skip


def main():
    days = ordinary_days()
    stretches.ensure(days)
    stretches.features(days)
    out = {"levels": LEVEL_NAMES, "runs": {}}
    for k in RUNS:
        whole, by_level = [], []
        for p, buckets in enumerate(stretches.pieces(PIECES)):
            r = buses(k, days, buckets)
            whole.append(parts(r, []))
            by_level.append(parts(r.filter(pl.col("level").is_not_null()), ["level"]))  # half hours of LEAST_CELL to LEAST_IN buses have no level
            print(f"{k} sections, piece {p + 1} of {PIECES}: {whole[-1].height:,} stretches", flush=True)
        whole, by_level = pl.concat(whole, how="diagonal"), pl.concat(by_level, how="diagonal")
        counts = by_level.group_by("key").agg(levels=pl.len(), jam_buses=pl.col("buses").filter(pl.col("level") == 2).sum())
        whole = whole.join(counts, on="key", how="left").with_columns(pl.col("levels", "jam_buses").fill_null(0))
        picks = chosen(whole)
        names = stretches.stretch_names(k, picks)
        columns = ["buses", "median_s", "road", "within_s", *PARTS, "q90_before_s", "q90_after_s", "now", "per_half_hour", "main_lines"]
        row = out["runs"][str(k)] = {"stretches": whole.height, "selected": [], "all": {}, "by_level": {}, "why": {}}
        for key in picks:
            w = whole.filter(pl.col("key") == key).select(columns).row(0, named=True)
            levels = {LEVEL_NAMES[lv]: by_level.filter(pl.col("key") == key, pl.col("level") == lv).select(columns).row(0, named=True)
                      for lv in range(len(LEVEL_NAMES)) if by_level.filter(pl.col("key") == key, pl.col("level") == lv).height}  # fmt: skip
            row["selected"].append({"key": int(key), "from": names[key][0], "to": names[key][1], "whole": w, "by_level": levels})
            print(f"  {names[key][0]} – {names[key][1]}: road {w['road']:.0%}; " + "; ".join(
                f"{lv}: {v['buses']:,} buses, line {v['line']:.1%}, gaps {v['gap']:.1%}, ride {v['ride']:.1%}, spread {v['within_s']:.0f} s" for lv, v in levels.items()), flush=True)  # fmt: skip
        for col in ("road", "line", "gap", "ride"):
            row["all"][col] = spread_of(whole, col)
            row["by_level"][col] = {LEVEL_NAMES[lv]: spread_of(by_level.filter(pl.col("level") == lv), col) for lv in range(len(LEVEL_NAMES))}
            for name, v in [("whole", row["all"][col]), *row["by_level"][col].items()]:
                if v:
                    print(f"  {col}, {name}: {v['stretches']} stretches, median {v['q'][2]:.1%}, seen spread {v['seen_sd']:.1%}, real {v['real_sd']:.1%}, chance {v['chance_sd']:.1%}", flush=True)
        for col in ("within_s", "q90_before_s", "q90_after_s", "median_s"):
            row["by_level"][col] = {LEVEL_NAMES[lv]: np.quantile(by_level.filter(pl.col("level") == lv)[col].to_numpy(), Q).tolist() for lv in range(len(LEVEL_NAMES)) if by_level.filter(pl.col("level") == lv).height}
        row["by_level"]["stretches"] = {LEVEL_NAMES[lv]: by_level.filter(pl.col("level") == lv).height for lv in range(len(LEVEL_NAMES))}
        # What goes with a large part: rank correlation over stretches, per level.
        for col in ("road", "line", "gap", "ride"):
            row["why"][col] = {}
            for lv in [None, *range(len(LEVEL_NAMES))]:
                t = whole if lv is None else by_level.filter(pl.col("level") == lv)
                if t.height >= 30:
                    row["why"][col]["whole" if lv is None else LEVEL_NAMES[lv]] = {f: float(t.select(pl.corr(col, f, method="spearman")).item()) for f in ("main_lines", "now", "per_half_hour", "median_s", "buses")}
        whole.write_parquet(DATA_DIR / "analysis" / f"bus_differences_{k}_whole.parquet")
        by_level.write_parquet(DATA_DIR / "analysis" / f"bus_differences_{k}_levels.parquet")
    save("bus_differences", out, __file__, days, LEFT_OUT, cap=CAP, least_others=LEAST_CELL, least_in_half_hour=LEAST_IN, steady=STEADY, least_buses=LEAST, levels=LEVELS,
         line_gap_cuts=LINE_CUTS, any_gap_cuts_min=ANY_CUTS, sections_before=[BEFORE[0], BEFORE[1] - 1], runs=RUNS)  # fmt: skip


if __name__ == "__main__":
    main()

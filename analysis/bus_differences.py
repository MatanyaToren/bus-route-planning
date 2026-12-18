"""Two buses on the same stretch at the same time differ. What explains it, on each stretch by itself, and at each level of congestion apart?

This replaces which_bus.py, which added up all stretches and all levels of congestion together.

Each stretch (one section, or 8 sections in a row) is measured alone. Its buses are put in three levels by the congestion of their half
hour on that day: the mean log time of the other buses of the half hour, against the stretch's free road (its 10th percentile of half-hour
means). Each level is then measured alone, and so is the whole stretch:
  the road       how much of the variance of a bus's log time is between half hours on the day (the hour and that day's traffic),
                 and how much is left between buses of the same half hour
  what is left   each bus less the mean of the other buses of its half hour. A forecast of this is learnt on half of the days and judged
                 on the other half, adding one thing at a time, each learnt on the same stretch and level only:
                   its line       how the line usually differs at that half hour of the day
                   the gaps       how long before it the last bus of its own line came (as a part of that line's usual gap there), and how
                                  long before it the last bus of any line came, in a few classes
                   its ride       how much slower than its line the same bus was on the sections 2 to 6 before this one (in proportion)
                 Each removes a part of the variance of what is left. The rest is not explained by these.
Everything also in seconds: the stretch's median time, the spread between buses of a half hour, and the 90th percentile of how far a bus
is from the others of its half hour, before and after the forecast.

For a few example stretches the result is kept in full; for all stretches with enough buses, how the parts are spread over stretches,
and what goes with a large or small part (number of lines, usual congestion, buses per half hour, length).

uv run python analysis/bus_differences.py        (reads data/analysis/runs, as written by one_section.py)
"""

import numpy as np
import polars as pl
from departures import CAP, LEFT_OUT, ordinary_days
from one_section import CACHE, LEAST_CELL, PIECES
from provenance import save
from which_bus import BEFORE, gaps_of, usual_gaps

from transit.config import DATA_DIR
from transit.sections import find_sections
from transit.store import read_patterns

RUNS = [1, 8]
LEVELS, LEVEL_NAMES = [1.25, 1.8], ["under 1.25", "1.25–1.8", "over 1.8"]
STEADY = 20  # a learnt mean counts fully only when it rests on many more buses than this
LEAST = 300  # buses of a stretch at a level, in each half of the days, to measure it
LINE_CUTS, ANY_CUTS = [0.4, 0.7, 1.3, 2.0], [0.5, 2.0, 5.0]  # fewer classes than which_bus.py: each stretch learns them alone
FEATURES = DATA_DIR / "analysis" / "bus_features"
Q = (0.1, 0.25, 0.5, 0.75, 0.9)
PARTS = ("line", "gap", "ride", "rest")


def gap_classes(day, usual):
    """Classes of the time since the last bus of its own line (as a part of that line's usual gap there) and of any line; the last class: not known."""
    r = gaps_of(day).join(usual, on=["section_id", "line_key", "part"], how="left").with_columns(ratio=pl.col("line_gap") / pl.col("usual_gap").clip(1))

    def put(c, edges):
        v = r[c].cast(pl.Float64).fill_null(float("nan")).to_numpy()
        return pl.Series(np.where(np.isnan(v), len(edges) + 1, np.digitize(v, edges)))

    return r.select("ride", "seq", by_line=put("ratio", LINE_CUTS), by_any=put("any_gap", ANY_CUTS))


def write_features(days):
    """Per day and bus at the start of each section: the classes of its gaps, and how much slower than its line it was on the sections before."""
    FEATURES.mkdir(parents=True, exist_ok=True)
    usual_gap = usual_gaps(days)
    lines = [one_line_usual(range(len(days)), half) for half in (0, 1)]
    for d, day in enumerate(days):
        c = gap_classes(day, usual_gap[1 - d % 2])
        own = (
            single(d).join(lines[1 - d % 2], on=["key", "line", "bin"], how="left")
            .select("ride", "seq", own=pl.col("off") - pl.col("usual").fill_null(0)).sort("ride", "seq")
            .with_columns(behind=pl.mean_horizontal(*(pl.col("own").shift(i).over("ride") for i in range(*BEFORE))),
                          whole=pl.col("seq") - pl.col("seq").shift(BEFORE[1] - 1).over("ride") == BEFORE[1] - 1)
            .filter("whole").select("ride", "seq", "behind")
        )  # fmt: skip
        own.join(c, on=["ride", "seq"]).with_columns(day=pl.lit(d, pl.Int32)).write_parquet(FEATURES / f"{d:03d}.parquet")


def single(d):
    """One day of single sections: every bus less the mean of the other buses of its half hour, in logs."""
    r = pl.read_parquet(CACHE / f"1_{d:03d}.parquet", columns=["key", "ride", "line", "seq", "bin", "t"])
    r = r.with_columns(x=pl.col("t").cast(pl.Float64).log(), n=pl.len().over("key", "bin")).filter(pl.col("n") >= LEAST_CELL)
    return r.select("key", "ride", "line", "seq", "bin", off=(pl.col("x") - (pl.col("x").sum().over("key", "bin") - pl.col("x")) / (pl.col("n") - 1)).clip(-1.5, 1.5))


def one_line_usual(days, half):
    """How each line usually differs on each section at each half hour of the day, from one half of the days (only to tell its ride so far)."""
    by = ["key", "line", "bin"]
    s = pl.concat([single(d).group_by(by).agg(s=pl.col("off").sum(), c=pl.len()) for d in days if d % 2 == half]).group_by(by).agg(pl.col("s", "c").sum())
    return s.select(*by, usual=pl.col("s") / (pl.col("c") + STEADY))


def buses(k, p):
    """All buses of an eighth of the stretches over all days, each with its level, what it differs from the others of its half hour, and its features."""
    r = pl.scan_parquet(CACHE / f"{k}_*.parquet").filter(pl.col("key").hash(3) % PIECES == p).select("key", "ride", "line", "seq", "bin", "day", "t").collect()
    middle = pl.col("t").median().over("key")
    cell = ["key", "bin", "day"]
    r = r.with_columns(t=pl.col("t").cast(pl.Float64).clip(middle / CAP, middle * CAP)).with_columns(x=pl.col("t").log(), n=pl.len().over(cell)).filter(pl.col("n") >= LEAST_CELL)
    r = r.with_columns(others=(pl.col("x").sum().over(cell) - pl.col("x")) / (pl.col("n") - 1))
    means = r.group_by(cell).agg(m=pl.col("x").mean(), n=pl.len()).filter(pl.col("n") >= 5)
    free = means.group_by("key").agg(free=pl.col("m").quantile(0.1), periods=pl.len()).filter(pl.col("periods") >= 40)
    r = r.join(free, on="key").with_columns(now=(pl.col("others") - pl.col("free")).exp(), off=(pl.col("x") - pl.col("others")).clip(-1.5, 1.5), half=pl.col("day") % 2)
    r = r.with_columns(level=pl.col("now").cut(LEVELS).to_physical().cast(pl.Int32))
    f = pl.scan_parquet(FEATURES / "*.parquet").join(r.lazy().select("day", "ride").unique(), on=["day", "ride"], how="semi").collect()
    return r.join(f, on=["day", "ride", "seq"])  # only buses with their whole ride so far: the same buses in every part


def learnt(r, by, value, fill=0.0):
    """A mean of `value` per `by`, learnt on each half of the days and given to the buses of the other half, drawn towards 0 when it rests on few buses."""
    m = r.group_by(*by, "half").agg(s=pl.col(value).sum(), c=pl.len()).with_columns(half=1 - pl.col("half"), m=pl.col("s") / (pl.col("c") + STEADY))
    return r.join(m.select(*by, "half", "m"), on=[*by, "half"], how="left").with_columns(pl.col("m").fill_null(fill))


def parts(r, group):
    """Per stretch and `group`: the road's part, what each forecast takes away from what is left, and the same in seconds."""
    g = ["key", *group]
    r = learnt(r, [*g, "line", "bin"], "off").rename({"m": "p_line"}).with_columns(left1=pl.col("off") - pl.col("p_line"))
    r = learnt(r, [*g, "by_line", "by_any"], "left1").rename({"m": "p_gap"}).with_columns(left2=pl.col("left1") - pl.col("p_gap"))
    slope = r.group_by(*g, "half").agg(sl=(pl.col("left2") * pl.col("behind")).sum() / (pl.col("behind") ** 2).sum()).with_columns(half=1 - pl.col("half"))
    r = r.join(slope, on=[*g, "half"], how="left").with_columns(left3=pl.col("left2") - pl.col("sl").fill_null(0) * pl.col("behind"))
    sq = lambda c: (pl.col(c) ** 2).sum()
    within = (pl.col("off") ** 2 * (pl.col("n") - 1) / pl.col("n")).sum()
    out = r.group_by(g).agg(
        buses=pl.len(), fewest=pl.min_horizontal((pl.col("half") == 0).sum(), (pl.col("half") == 1).sum()),
        median_s=pl.col("t").median(), all_var=pl.col("x").var(), within=within / pl.len(),
        line=(sq("off") - sq("left1")) / within, gap=(sq("left1") - sq("left2")) / within, ride=(sq("left2") - sq("left3")) / within,
        q90_before=pl.col("off").abs().quantile(0.9), q90_after=pl.col("left3").abs().quantile(0.9),
        now=pl.col("now").median(), per_half_hour=pl.col("n").mean(),
    )  # fmt: skip
    # The same on each half of the days alone: how far the halves differ shows how much of a stretch's number is chance.
    halves = r.group_by(*g, "half").agg(
        line=(sq("off") - sq("left1")) / within, gap=(sq("left1") - sq("left2")) / within, ride=(sq("left2") - sq("left3")) / within,
        road=1 - (within / pl.len()) / pl.col("x").var(),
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


def stretch_names(k, keys, days):
    """The first and last stop of each stretch, by name."""
    sections = find_sections(read_patterns())
    names = dict(read_patterns().group_by("stop_code").agg(pl.col("stop_name").first()).iter_rows())
    one = pl.read_parquet(CACHE / f"1_{len(days) - 1:03d}.parquet", columns=["key", "ride", "seq"])
    runs = pl.read_parquet(CACHE / f"{k}_{len(days) - 1:03d}.parquet", columns=["key", "ride", "seq"]).filter(pl.col("key").is_in(keys)).unique("key")
    first = runs.join(one.rename({"key": "first"}), on=["ride", "seq"]).join(one.rename({"key": "last"}).with_columns(seq=pl.col("seq") - (k - 1)), on=["ride", "seq"])
    ends = sections.unique("section_id").select("section_id", "from_code", "to_code")
    out = {}
    for key, a, b in first.select("key", "first", "last").rows():
        f = ends.filter(pl.col("section_id") == a)["from_code"][0]
        t = ends.filter(pl.col("section_id") == b)["to_code"][0]
        out[key] = (names.get(f, str(f)), names.get(t, str(t)))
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
    cached = len(list(CACHE.glob("1_*.parquet")))
    if cached != len(days):  # the cache numbers days by their place in the list: new days must go through one_section.py first
        raise SystemExit(f"{len(days)} ordinary days but {cached} cached: run one_section.py first")
    write_features(days)
    out = {"levels": LEVEL_NAMES, "runs": {}}
    for k in RUNS:
        whole, by_level = [], []
        for p in range(PIECES):
            r = buses(k, p)
            whole.append(parts(r, []))
            by_level.append(parts(r, ["level"]))
            print(f"{k} sections, piece {p + 1} of {PIECES}: {whole[-1].height:,} stretches", flush=True)
        whole, by_level = pl.concat(whole, how="diagonal"), pl.concat(by_level, how="diagonal")
        counts = by_level.group_by("key").agg(levels=pl.len(), jam_buses=pl.col("buses").filter(pl.col("level") == 2).sum())
        whole = whole.join(counts, on="key", how="left").with_columns(pl.col("levels", "jam_buses").fill_null(0))
        picks = chosen(whole)
        names = stretch_names(k, picks, days)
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
    save("bus_differences", out, __file__, days, LEFT_OUT, cap=CAP, least_others=LEAST_CELL, steady=STEADY, least_buses=LEAST, levels=LEVELS,
         line_gap_cuts=LINE_CUTS, any_gap_cuts_min=ANY_CUTS, sections_before=[BEFORE[0], BEFORE[1] - 1], runs=RUNS)  # fmt: skip


if __name__ == "__main__":
    main()

"""Two buses on the same stretch at the same time differ. What explains it, on each stretch by itself, and at each level of congestion apart?

Each stretch (one section, or 8 sections in a row) is measured alone. Its buses are put in three levels by the congestion of their half
hour on that day: the mean log time of all buses of the half hour, against the stretch's free road (cell_state of stretches.prepare;
one level for the whole half hour, since everything here is measured inside half hours). The three
levels are unions of the classes of stretches.py: under 1.25 (classes 0 and 1), 1.25 to 1.8 (2 and 3), over 1.8 (4 and 5). Each level
is then measured alone, and so is the whole stretch:
  the road       how much of the variance of a bus's log time is between half hours on the day (the hour and that day's traffic),
                 and how much is left between buses of the same half hour. Only for the whole stretch: a level is cut by the half hours'
                 own means, which squeezes them together, so inside a level this share would say nothing (it even comes out below 0)
  what is left   each bus less the mean of the other buses of its half hour. A forecast of this is learnt on half of the days and judged
                 on the other half, adding one thing at a time, each learnt on the same stretch and level only:
                   its line       how the line usually differs at that half hour of the day
                   the gaps       how long before it the last bus of its own line came (as a part of that line's usual gap there), and how
                                  long before it the last bus of any line came, in a few classes
                   its ride       how much slower than its line the same bus was on the sections 2 to 6 before this one (in proportion)
                 The gaps and the ride come from stretches.features. Each removes a part of the variance of what is left. The rest is not explained by these.
  bunching       how much faster or slower a bus is soon after the last bus of its own line (0.1 to 0.4 of the usual gap) and long after
                 it (1.5 to 3 times), against the other buses of the SAME line in the same half hour of the same day, so that it cannot
                 be a difference between lines or hours; and how much slower a bus is 15 to 30 seconds behind a bus of any line,
                 against all the others of its half hour
Everything also in seconds: the stretch's median time, the spread between buses of a half hour, and the 90th percentile of how far a bus
is from the others of its half hour, before and after the forecast.

The stretches that reach a level are not the same at every level, so a difference between levels could be one between roads. So each
stretch is also compared with itself: the same measures on a stretch at a higher level less those at the lowest (`same_stretches`).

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

RUNS = [1, 8]
LEVELS, LEVEL_NAMES = [STATES[1], STATES[3]], ["under 1.25", "1.25–1.8", "over 1.8"]  # unions of the classes of stretches.py
LEAST = 300  # buses of a stretch at a level, in each half of the days, to measure it
LINE_CUTS, ANY_CUTS = [0.4, 0.7, 1.3, 2.0], [0.5, 2.0, 5.0]  # few classes: each stretch learns them alone
NEAR, FAR, CLOSE = (0.1, 0.4), (1.5, 3.0), (0.25, 0.5)  # bunching: parts of the line's usual gap; minutes behind a bus of any line
LEAST_BUNCHED = 30  # buses in such a class, in each half of the days, to measure its effect on a stretch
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
    f = f.select("day", "ride", "seq", "behind", "line_ratio", "any_gap", by_line=classes("line_ratio", LINE_CUTS), by_any=classes("any_gap", ANY_CUTS)).collect()
    return r.join(f, on=["day", "ride", "seq"])  # only buses with their whole ride so far: the same buses in every part


def learnt(r, by, value):
    """A mean of `value` per `by`, learnt on each half of the days and given to the buses of the other half, drawn towards 0 when it rests on
    few buses (0 where the other half has none)."""
    return held_out(r.lazy(), by, value, "m", steady=STEADY).with_columns(pl.col("m").fill_null(0.0)).drop("n_m").collect()


def forecast(r, g):
    """What is left of every bus's difference after its line (left1), then the gaps (left2), then its ride (left3), each learnt per `g` on
    the other half of the days."""
    r = learnt(r, [*g, "line", "bin"], "off").rename({"m": "p_line"}).with_columns(left1=pl.col("off") - pl.col("p_line"))
    r = learnt(r, [*g, "by_line", "by_any"], "left1").rename({"m": "p_gap"}).with_columns(left2=pl.col("left1") - pl.col("p_gap"))
    slope = r.group_by(*g, "half").agg(sl=(pl.col("left2") * pl.col("behind")).sum() / (pl.col("behind") ** 2).sum()).with_columns(half=1 - pl.col("half"))
    return r.join(slope, on=[*g, "half"], how="left").with_columns(left3=pl.col("left2") - pl.col("sl").fill_null(0) * pl.col("behind"))


def parts(r, group):
    """Per stretch and `group`: the road's part, what each forecast takes away from what is left, and the same in seconds."""
    g = ["key", *group]
    everything = r
    r = forecast(r, g)
    sq = lambda c: (pl.col(c) ** 2).sum()
    within = (pl.col("off") ** 2 * (pl.col("n_cell") - 1) / pl.col("n_cell")).sum()
    shares = {"line": (sq("off") - sq("left1")) / within, "gap": (sq("left1") - sq("left2")) / within, "ride": (sq("left2") - sq("left3")) / within}
    out = r.group_by(g).agg(
        buses=pl.len(), fewest=pl.min_horizontal((pl.col("half") == 0).sum(), (pl.col("half") == 1).sum()),
        median_s=pl.col("x").median(), all_var=pl.col("lx").var(), within=within / pl.len(),
        **shares,
        q90_before=pl.col("off").abs().quantile(0.9), q90_after=pl.col("left3").abs().quantile(0.9),
        now=pl.col("now").median(), per_half_hour=pl.col("n_cell").mean(),
    )  # fmt: skip
    # How much of a stretch's number is chance: the same from two sets of days that share nothing. A forecast learns on one part of a set
    # and is judged on the other, so the sets are days 0, 1, 4, 5, ... and 2, 3, 6, 7, ... (the halves themselves would not do: each is
    # judged with what was learnt on the other, so both carry the same chance).
    for b in (0, 1):
        own = everything.filter(pl.col("day") % 4 // 2 == b)
        road = own.group_by(g).agg(road=1 - (within / pl.len()) / pl.col("lx").var())
        own = forecast(own, g).group_by(g).agg(**shares).join(road, on=g)
        out = out.join(own.rename({c: f"{c}_{b}" for c in (*shares, "road")}), on=g, how="left")
    share = r.group_by(*g, "line").len().with_columns(share=pl.col("len") / pl.col("len").sum().over(g))
    out = out.join(share.group_by(g).agg(main_lines=(pl.col("share") >= 0.05).sum()), on=g)
    out = out.filter(pl.col("fewest") >= LEAST)
    enough = r.join(out.select(g), on=g, how="semi")
    own_line = enough.filter(pl.col("line_ratio").is_not_null())
    out = out.join(slower(own_line, g, ["line", "bin", "day"], near=("line_ratio", NEAR), far=("line_ratio", FAR)), on=g, how="left")
    out = out.join(slower(enough, g, ["bin", "day"], close=("any_gap", CLOSE)), on=g, how="left")
    out = out.with_columns(**{f"{c}_s": pl.col(c) * pl.col("median_s") for c in ("near", "far", "close")}).with_columns(
        road=1 - pl.col("within") / pl.col("all_var"), rest=1 - pl.col("line") - pl.col("gap") - pl.col("ride"),
        within_s=pl.col("within").sqrt() * pl.col("median_s"),
        q90_before_s=(pl.col("q90_before").exp() - 1) * pl.col("median_s"), q90_after_s=(pl.col("q90_after").exp() - 1) * pl.col("median_s"),
    )  # fmt: skip
    return out


def slower(r, g, cell, **kinds):
    """Per stretch: how much slower (in logs) the buses of each kind are than the others of the same `cell`, all kinds fitted together by
    least squares inside the cells; from all days and from each half of them (`_0`, `_1`). Null with fewer than LEAST_BUNCHED buses of a
    kind in some half."""
    names = list(kinds)
    cell = [*g, *cell]
    r = r.with_columns(**{n: pl.col(c).is_between(*cut, closed="left").cast(pl.Float64) for n, (c, cut) in kinds.items()})
    r = r.filter(pl.len().over(cell) >= 2).with_columns(**{f"d_{c}": pl.col(c) - pl.col(c).mean().over(cell) for c in ("off", *names)})
    sums = [(pl.col(f"d_{a}") * pl.col(f"d_{b}")).sum().alias(f"{a}:{b}") for a in names for b in (*names, "off")]
    t = r.group_by(*g, "half").agg(*sums, *(pl.col(n).sum().alias(f"n_{n}") for n in names))
    out = []
    for (*key,), of in t.sort(*g, "half").group_by(g, maintain_order=True):
        if of.height < 2 or min(of[f"n_{n}"].min() for n in names) < LEAST_BUNCHED:
            continue
        matrix = np.array([[of[f"{a}:{b}"].to_numpy() for b in names] for a in names])
        target = np.array([of[f"{a}:off"].to_numpy() for a in names])
        fits = {"": (matrix.sum(2), target.sum(1)), "_0": (matrix[..., 0], target[:, 0]), "_1": (matrix[..., 1], target[:, 1])}
        if any(np.linalg.cond(m) > 1e6 for m, _ in fits.values()):
            continue
        found = {h: np.linalg.solve(m, v) for h, (m, v) in fits.items()}
        out.append(dict(zip(g, key)) | {f"{n}{h}": float(v[i]) for h, v in found.items() for i, n in enumerate(names)})
    return pl.DataFrame(out, schema={c: r.schema[c] for c in g} | {f"{n}{h}": pl.Float64 for h in ("", "_0", "_1") for n in names})


def chosen(whole):
    """Example stretches: the busiest, the one with the most buses over 1.8, a typical one (median buses among those measured at all three
    levels), and the one with the most main lines; with why each was chosen."""
    picks = {whole.sort("buses")["key"][-1]: "The busiest"}
    jam = whole.filter(pl.col("jam_buses") > 0).sort("jam_buses")
    if len(jam):
        picks.setdefault(jam["key"][-1], "Most buses in jams")
    three = whole.filter(pl.col("levels") == len(LEVEL_NAMES)).sort("buses")
    if len(three):
        picks.setdefault(three["key"][len(three) // 2], "A typical one")
    picks.setdefault(whole.sort("main_lines", "buses")["key"][-1], "Most lines")
    return picks


def spread_of(t, col, low=-0.2, high=1.0):
    """How a part is spread over stretches: as measured, and how much of that spread is real. A stretch's number on each of two
    separate sets of days carries its own chance; the covariance of the two over stretches leaves only what the stretches really differ by."""
    v = t[col].drop_nulls().to_numpy()
    if len(v) < 2:
        return None
    a, b = (t[f"{col}_{h}"].to_numpy() for h in (0, 1))
    ok = np.isfinite(a) & np.isfinite(b)
    real = np.cov(a[ok], b[ok])[0, 1] if ok.sum() > 2 else float("nan")
    return {"q": np.quantile(v, Q).tolist(), "mean": float(v.mean()), "histogram": np.histogram(np.clip(v, low, high - 1e-3), np.linspace(low, high, 49))[0].tolist(), "edges": [low, high],
            "seen_sd": float(v.std()), "real_sd": float(np.sqrt(max(real, 0))), "chance_sd": float(np.sqrt(np.mean((a[ok] - b[ok]) ** 2) / 4)), "stretches": len(v)}  # fmt: skip


def same_stretches(by_level, col, level):
    """One measure on the stretches that have it both at the lowest level and at `level`: its median at each, and the differences."""
    at = lambda lv: by_level.filter(pl.col("level") == lv).select("key", v=col).drop_nulls()
    t = at(0).join(at(level), on="key", suffix="_up")
    if not len(t):
        return None
    d = (t["v_up"] - t["v"]).to_numpy()
    return {"stretches": len(t), "low": t["v"].median(), "up": t["v_up"].median(), "difference": np.quantile(d, Q).tolist(), "share_lower": float((d < 0).mean())}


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
        names = stretches.stretch_names(k, list(picks))
        columns = ["buses", "median_s", "road", "within_s", *PARTS, "q90_before_s", "q90_after_s", "now", "per_half_hour", "main_lines", "near", "far", "close", "near_s", "far_s", "close_s"]
        row = out["runs"][str(k)] = {"stretches": whole.height, "selected": [], "all": {}, "by_level": {}, "why": {}}
        for key in picks:
            w = whole.filter(pl.col("key") == key).select(columns).row(0, named=True)
            levels = {LEVEL_NAMES[lv]: by_level.filter(pl.col("key") == key, pl.col("level") == lv).select(c for c in columns if c != "road").row(0, named=True)
                      for lv in range(len(LEVEL_NAMES)) if by_level.filter(pl.col("key") == key, pl.col("level") == lv).height}  # fmt: skip
            row["selected"].append({"key": int(key), "chosen": picks[key], "from": names[key][0], "to": names[key][1], "whole": w, "by_level": levels})
            print(f"  {names[key][0]} – {names[key][1]}: road {w['road']:.0%}; " + "; ".join(
                f"{lv}: {v['buses']:,} buses, line {v['line']:.1%}, gaps {v['gap']:.1%}, ride {v['ride']:.1%}, spread {v['within_s']:.0f} s" for lv, v in levels.items()), flush=True)  # fmt: skip
        for col in ("road", "line", "gap", "ride", "near", "far", "close"):
            edges = (-0.3, 0.3) if col in ("near", "far", "close") else (-0.2, 1.0)
            row["all"][col] = spread_of(whole, col, *edges)
            if col != "road":
                row["by_level"][col] = {LEVEL_NAMES[lv]: spread_of(by_level.filter(pl.col("level") == lv), col, *edges) for lv in range(len(LEVEL_NAMES))}
            for name, v in [("whole", row["all"][col]), *row["by_level"].get(col, {}).items()]:
                if v:
                    print(f"  {col}, {name}: {v['stretches']} stretches, median {v['q'][2]:.1%}, seen spread {v['seen_sd']:.1%}, real {v['real_sd']:.1%}, chance {v['chance_sd']:.1%}", flush=True)
        for col in ("within_s", "q90_before_s", "q90_after_s", "median_s", "near_s", "far_s", "close_s", "rest"):
            at = {lv: by_level.filter(pl.col("level") == lv)[col].drop_nulls() for lv in range(len(LEVEL_NAMES))}
            row["by_level"][col] = {LEVEL_NAMES[lv]: np.quantile(v.to_numpy(), Q).tolist() for lv, v in at.items() if len(v)}
            row["all"][col] = np.quantile(v.to_numpy(), Q).tolist() if len(v := whole[col].drop_nulls()) else None
        row["by_level"]["stretches"] = {LEVEL_NAMES[lv]: by_level.filter(pl.col("level") == lv).height for lv in range(len(LEVEL_NAMES))}
        row["same_stretches"] = {col: {LEVEL_NAMES[lv]: same_stretches(by_level, col, lv) for lv in (1, 2)} for col in ("line", "gap", "ride", "near", "far", "close", "within_s", "rest")}
        for col, v in row["same_stretches"].items():
            print(f"  {col}, the same stretches: " + "; ".join(f"{lv}: {x['stretches']} stretches, {x['low']:.3f} -> {x['up']:.3f}, lower on {x['share_lower']:.0%}" for lv, x in v.items() if x), flush=True)
        # What goes with a large part: rank correlation over stretches, per level.
        for col in ("road", "line", "gap", "ride", "near", "far"):
            row["why"][col] = {}
            for lv in [None, *(range(len(LEVEL_NAMES)) if col != "road" else ())]:
                t = whole if lv is None else by_level.filter(pl.col("level") == lv)
                if t.height >= 30:
                    row["why"][col]["whole" if lv is None else LEVEL_NAMES[lv]] = {f: float(t.drop_nulls(col).select(pl.corr(col, f, method="spearman")).item() or float("nan")) for f in ("main_lines", "now", "per_half_hour", "median_s", "buses")}
        whole.write_parquet(DATA_DIR / "analysis" / f"bus_differences_{k}_whole.parquet")
        by_level.write_parquet(DATA_DIR / "analysis" / f"bus_differences_{k}_levels.parquet")
    save("bus_differences", out, __file__, days, LEFT_OUT, cap=CAP, least_others=LEAST_CELL, least_in_half_hour=LEAST_IN, steady=STEADY, least_buses=LEAST, levels=LEVELS,
         line_gap_cuts=LINE_CUTS, any_gap_cuts_min=ANY_CUTS, sections_before=[BEFORE[0], BEFORE[1] - 1], near=NEAR, far=FAR, close_min=CLOSE, least_bunched=LEAST_BUNCHED, runs=RUNS)  # fmt: skip


if __name__ == "__main__":
    main()

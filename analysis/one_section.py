"""What the travel time of one bus on one section depends on: the hour, the road that day, the line, the bus itself, and our own timing error.

Everything is about pairs of different buses. Half the mean squared difference of their log travel times (g) falls as the two buses have
more in common, and each fall is the part of the variance that the common thing explains:
  g(same section)  -  g(same half hour, different days)      the usual pattern of the day
  g(same half hour, different days)  -  g(same day too)      how that day differs from the usual
  g(same half hour and day)  -  g(at most 5 minutes apart)   changes within the half hour
What is left belongs to the single bus, or is timing error. Cells of section and half hour weigh by their buses.

Timing error: stop times are read off between two reports, about a minute apart. If that added noise of its own, buses with longer gaps
between reports would scatter more, and sections that share a stop would vary against each other. If it blurs, spreading a delay over the
sections around it, buses with longer gaps would scatter less, and sections that share a stop would vary together more.

The same is done for runs of 3 and 8 sections, since luck averages out over a longer way and conditions do not.

The passages are kept in one file a day, and taken by day or by an eighth of the stretches, so that they are never all in memory.

uv run python analysis/one_section.py
"""

import shutil

import numpy as np
import polars as pl
from departures import BIN_MIN, CAP, CLIP, FIRST_MIN, LAST_MIN, LEFT_OUT, ordinary_days
from provenance import save

from transit.config import DATA_DIR
from transit.days import local_wall_clock
from transit.schemas import Passage, Ride, StopPairTime
from transit.sections import find_sections
from transit.store import read_day, read_patterns

CACHE = DATA_DIR / "analysis" / "runs"
RUNS, PIECES, BLOCKS = [1, 3, 8], 8, 7
LEAST_CELL, LEAST_DAYS, NEAR_MIN = 4, 10, 5
USUAL = [1.1, 1.25, 1.5, 1.8]  # usual congestion
USUAL_NAMES = ["under 1.1", "1.1–1.25", "1.25–1.5", "1.5–1.8", "over 1.8"]
NOW = [1.0, 1.1, 1.25, 1.5, 1.8, 2.5]  # congestion that the other buses of the half hour show
NOW_NAMES = ["under 1", "1–1.1", "1.1–1.25", "1.25–1.5", "1.5–1.8", "1.8–2.5", "over 2.5"]
PERIODS, PERIOD_STARTS = ["06–07", "07–10", "10–14", "14–19", "19–23"], [7, 10, 14, 19]
GAPS = [25, 40, 55, 70, 100, 150]  # seconds between the reports around a stop, the longer of the two ends
GAP_NAMES = ["under 25", "25–40", "40–55", "55–70", "70–100", "100–150", "over 150"]
MANY = 8  # other buses, where the state must be well known
Q = (0.05, 0.25, 0.5, 0.75, 0.95)
GRID = np.linspace(-2, 3.2, 1041)


def write_runs(days, which=RUNS):
    """Travel time over k sections in a row, named by those sections: one file per k and day."""
    shutil.rmtree(CACHE, ignore_errors=True)
    CACHE.mkdir(parents=True)
    sections = find_sections(read_patterns()).select("pattern_id", "from_sequence", "section_id", "length_m")
    at = local_wall_clock(pl.col("stop_time"))
    for day, d in enumerate(days):
        rides = (
            read_day(StopPairTime, d).filter(pl.col("travel_s") > 0)
            .join(read_day(Ride, d).filter(pl.col("mode") == "bus").select("ride_id", "line_key"), on="ride_id")
            .join(sections, on=["pattern_id", "from_sequence"])
            .join(passed := read_day(Passage, d).select("ride_id", "stop_time", from_sequence="stop_sequence", gap0="report_gap_s"), on=["ride_id", "from_sequence"])
            .join(passed.select("ride_id", from_sequence=pl.col("from_sequence") - 1, gap1="gap0"), on=["ride_id", "from_sequence"])
            .select(
                "gap0", "gap1",
                "section_id", ride=pl.col("ride_id").hash(), line=pl.col("line_key").hash(), seq=pl.col("from_sequence").cast(pl.Int32), metres=pl.col("length_m").cast(pl.Float64),
                minute=at.dt.hour().cast(pl.Int32) * 60 + at.dt.minute(), t=pl.col("travel_s").cast(pl.Float64),
            ).sort("ride", "seq")
        )  # fmt: skip
        for k in which:
            ahead = lambda c, i: pl.col(c).shift(-i).over("ride")
            r = rides.with_columns(total=pl.col("t").cum_sum().over("ride"), length=pl.col("metres").cum_sum().over("ride"))
            key = pl.col("section_id").cast(pl.UInt64) if k == 1 else pl.struct(pl.col("section_id"), *(ahead("section_id", i).alias(f"k{i}") for i in range(1, k))).hash()
            r = r.with_columns(key=key, last=ahead("seq", k - 1) - pl.col("seq"), t=ahead("total", k - 1) - pl.col("total") + pl.col("t"), metres=ahead("length", k - 1) - pl.col("length") + pl.col("metres"), gap1=ahead("gap1", k - 1))
            r = r.filter(pl.col("last") == k - 1, pl.col("minute").is_between(FIRST_MIN, LAST_MIN, closed="left"))
            r.select("key", "ride", "line", "seq", "minute", pl.col("t", "metres", "gap0", "gap1").cast(pl.Float32), bin=((pl.col("minute") - FIRST_MIN) // BIN_MIN).cast(pl.Int32), day=pl.lit(day, pl.Int32)).write_parquet(CACHE / f"{k}_{day:03d}.parquet")


def piece(k, p):
    """An eighth of the stretches, on all days: cells seen often enough to have a usual, and enough buses on the day."""
    rides = pl.scan_parquet(CACHE / f"{k}_*.parquet").filter(pl.col("key").hash(3) % PIECES == p).collect()
    rides = rides.with_columns(x=pl.col("t").cast(pl.Float64).log()).with_columns(x=(pl.col("x") - pl.col("x").median().over("key")).clip(-CLIP, CLIP))
    rides = rides.with_columns(n=pl.len().over("key", "bin", "day")).filter(pl.col("n") >= LEAST_CELL)
    return rides.filter(pl.col("day").n_unique().over("key", "bin") >= LEAST_DAYS)


def half_squares(rides, *by):
    """Per group: the number of pairs of buses and the sum of half their squared differences."""
    x = pl.col("x")
    return rides.group_by(*by).agg(n=pl.len().cast(pl.Float64), s=x.sum(), q=(x**2).sum()).with_columns(pairs=pl.col("n") * (pl.col("n") - 1) / 2, half=(pl.col("n") * pl.col("q") - pl.col("s") ** 2) / 2)


def parts(rides):
    """The g's on the same cells, per section and half hour, and the usual congestion there."""
    cell = half_squares(rides, "key", "bin", "day")
    slot = half_squares(rides, "key", "bin").join(cell.group_by("key", "bin").agg(cell_pairs=pl.col("pairs").sum(), cell_half=pl.col("half").sum(), g_day=(pl.col("half") / pl.col("pairs") * pl.col("n")).sum() / pl.col("n").sum()), on=["key", "bin"])
    slot = slot.with_columns(g_hour=(pl.col("half") - pl.col("cell_half")) / (pl.col("pairs") - pl.col("cell_pairs")), level=pl.col("s") / pl.col("n"))
    key = half_squares(rides, "key").with_columns(g_all=pl.col("half") / pl.col("pairs")).select("key", "g_all")
    near = close_pairs(rides).group_by("key", "bin").agg(g_near=pl.col("d").mean(), near_pairs=pl.len())
    slot = slot.join(key, on="key").join(near, on=["key", "bin"], how="left").filter(pl.col("near_pairs") >= 10)
    free = slot.group_by("key").agg(free=pl.col("level").quantile(0.1))
    return slot.join(free, on="key").with_columns(usual=(pl.col("level") - pl.col("free")).exp()).select("key", "bin", "n", "g_all", "g_hour", "g_day", "g_near", "free", "usual")


def close_pairs(rides):
    """Buses that follow each other by at most five minutes: half the squared difference, and whether they are of one line."""
    over = ["key", "bin", "day"]
    return rides.sort(*over, "minute", "ride").with_columns(gap=pl.col("minute").diff().over(over), d=pl.col("x").diff().over(over) ** 2 / 2, same=pl.col("line") == pl.col("line").shift(1).over(over)).filter(pl.col("gap").is_between(1, NEAR_MIN))


def shares(slot):
    w = slot["n"].to_numpy()
    g = {k: float((slot[k].to_numpy() * w).sum() / w.sum()) for k in ("g_all", "g_hour", "g_day", "g_near")}
    return {"total": g["g_all"], "hour": g["g_all"] - g["g_hour"], "day": g["g_hour"] - g["g_day"], "within": g["g_day"] - g["g_near"], "bus": g["g_near"]}


def with_errors(slots, of=lambda t: t):
    """Every part as [value, standard error], the error from leaving out a seventh of the days in turn."""
    full, *rest = (shares(of(t)) for t in slots)
    out = {}
    for k, v in full.items():
        each = np.array([r[k] for r in rest])
        out[k] = [v, float(np.sqrt((len(each) - 1) / len(each) * ((each - each.mean()) ** 2).sum()))]
    for k in ("hour", "day", "within", "bus"):
        each = np.array([r[k] / r["total"] for r in rest])
        out[f"{k}_share"] = [full[k] / full["total"], float(np.sqrt((len(each) - 1) / len(each) * ((each - each.mean()) ** 2).sum()))]
    return {**out, "buses": float(slots[0].pipe(of)["n"].sum())}


def line_parts(rides):
    """Close pairs of one line and of two lines, on the same sections and half hours. And each line's own offset, on two halves of the days."""
    near = close_pairs(rides).group_by("key", "bin", "day").agg(a=pl.col("d").filter("same").sum(), na=pl.col("same").sum(), b=pl.col("d").filter(~pl.col("same")).sum(), nb=(~pl.col("same")).sum())
    slot = near.group_by("key", "bin").agg(pl.col("na", "nb").sum().name.suffix("_all")).filter(pl.col("na_all") >= 5, pl.col("nb_all") >= 5)
    near = near.join(slot, on=["key", "bin"]).with_columns(w=pl.col("na_all") * pl.col("nb_all") / (pl.col("na_all") + pl.col("nb_all")))
    by_day = near.group_by("day").agg(same=(pl.col("a") / pl.col("na_all") * pl.col("w")).sum(), other=(pl.col("b") / pl.col("nb_all") * pl.col("w")).sum())
    weight = slot.select((pl.col("na_all") * pl.col("nb_all") / (pl.col("na_all") + pl.col("nb_all"))).sum()).item()
    off = rides.with_columns(off=pl.col("x") - pl.col("x").mean().over("key", "bin", "day"), half=pl.col("day") % 2)
    per = off.group_by("key", "line", "half").agg(m=pl.col("off").mean(), k=pl.len(), v=pl.col("off").var()).filter(pl.col("k") >= 60).pivot("half", index=["key", "line"], values=["m", "k", "v"]).drop_nulls().select("key", "line", *(f"{c}_{h}" for c in "mkv" for h in (0, 1)))
    return by_day, weight, per.filter(pl.len().over("key") >= 2)


def line_result(found, n_days):
    days = pl.concat([f[0] for f in found]).group_by("day").agg(pl.all().sum()).sort("day")
    w = sum(f[1] for f in found)
    same, other = days["same"].to_numpy() / w, days["other"].to_numpy() / w
    drop = np.array([((other.sum() - other[i]) - (same.sum() - same[i])) * n_days / (n_days - 1) for i in range(len(same))])
    per = pl.concat([f[2] for f in found])
    a, b = per["m_0"].to_numpy(), per["m_1"].to_numpy()
    chance = float(np.sqrt(np.mean((per["v_0"] / per["k_0"] + per["v_1"] / per["k_1"]).to_numpy() / 4)))
    return {"g_same": float(same.sum()), "g_other": float(other.sum()), "line": [float(other.sum() - same.sum()), float(np.sqrt((len(drop) - 1) / len(drop) * ((drop - drop.mean()) ** 2).sum()))],
            "lasting": {"lines": len(per), "sections": per["key"].n_unique(), "correlation": float(np.corrcoef(a, b)[0, 1]), "size": float(np.sqrt(max(np.mean(a * b), 0))), "chance": chance, "quantiles": np.quantile((a + b) / 2, Q), "offsets": np.round((a + b) / 2, 3),
                        "halves": np.round(np.column_stack([a, b])[:: max(1, len(a) // 3000)], 3)}}  # fmt: skip


def less_the_others(k, d):
    """One day's passages, each less the mean of the other buses in its half hour. The variance of that includes the others' mean; `own` takes it out."""
    r = pl.read_parquet(CACHE / f"{k}_{d:03d}.parquet").with_columns(x=pl.col("t").cast(pl.Float64).log(), t=pl.col("t").cast(pl.Float64), n=pl.len().over("key", "bin")).filter(pl.col("n") >= LEAST_CELL)
    less = lambda c, most: (pl.col(c) - (pl.col(c).sum().over("key", "bin") - pl.col(c)) / (pl.col("n") - 1)).clip(-most, most)
    return r.with_columns(dx=less("x", 1.5), dt=less("t", 300 * k), mean_t=pl.col("t").mean().over("key", "bin"), own=(pl.col("n") - 1) / pl.col("n"), gap=pl.max_horizontal("gap0", "gap1").cut(GAPS).to_physical().cast(pl.Int32))


def timing(n_days):
    """Spread of a bus around the others by the time between the reports at its two ends, and how its luck on two sections goes together."""
    by_length, by_gap, lags, shared, before = [], {k: np.zeros((n_days, len(GAPS) + 1, 4)) for k in RUNS}, np.zeros((n_days, 8, 5)), np.zeros((n_days, len(GAPS) + 1, 2, 2)), np.zeros(6)
    for k in RUNS:
        for d in range(n_days):
            r = less_the_others(k, d)
            for g, *v in r.group_by("gap").agg(pl.len(), (pl.col("dt") ** 2 * pl.col("own")).sum(), (pl.col("dx") ** 2 * pl.col("own")).sum(), pl.max_horizontal("gap0", "gap1").cast(pl.Float64).sum()).rows():
                by_gap[k][d, g] = v
            if k > 1:
                continue
            by_length.append(r.group_by(part=pl.col("metres").cut([150, 250, 350, 500, 750, 1200]).to_physical()).agg(buses=pl.len(), metres=pl.col("metres").cast(pl.Float64).sum(), seconds=pl.col("mean_t").sum(), var=(pl.col("dt") ** 2 * pl.col("own")).sum(), log_var=(pl.col("dx") ** 2 * pl.col("own")).sum()))
            r = r.sort("ride", "seq").with_columns(at=pl.col("gap1").cut(GAPS).to_physical().cast(pl.Int32))
            for lag in range(1, 9):
                j = r.with_columns(dx2=pl.col("dx").shift(-lag).over("ride"), dt2=pl.col("dt").shift(-lag).over("ride"), there=pl.col("seq").shift(-lag).over("ride") - pl.col("seq") == lag).filter("there")
                lags[d, lag - 1] = len(j), (j["dt"] * j["dt2"]).sum(), (j["dx"] * j["dx2"]).sum(), (j["dx"] ** 2).sum(), (j["dx2"] ** 2).sum()
                if lag <= 2:
                    for g, *v in j.group_by("at").agg(pl.len(), (pl.col("dt") * pl.col("dt2")).sum()).rows():
                        shared[d, g, lag - 1] = v
            # How well the bus's own last sections foretell this one, leaving out the one that shares a stop.
            j = r.with_columns(before=pl.mean_horizontal(*(pl.col("dx").shift(i).over("ride") for i in range(2, 7))), there=pl.col("seq") - pl.col("seq").shift(6).over("ride") == 6).filter("there").drop_nulls()
            u, v = j["before"].to_numpy(), j["dx"].to_numpy()
            before += len(u), u.sum(), v.sum(), (u * u).sum(), (v * v).sum(), (u * v).sum()

    def ratio(sums, top):
        """Mean per class of gap, with the error from leaving out one day at a time."""
        s = sums.sum(0)
        each = np.array([(s[:, top] - v[:, top]) / (s[:, 0] - v[:, 0]) for v in sums])
        return np.column_stack([s[:, top] / s[:, 0], np.sqrt((n_days - 1) / n_days * ((each - each.mean(0)) ** 2).sum(0))])

    by = pl.concat(by_length).group_by("part").agg(pl.all().sum()).sort("part").with_columns(pl.col("metres", "seconds", "var", "log_var") / pl.col("buses"))
    n, su, sv, suu, svv, suv = before
    return {"gaps": {str(k): {"share": v.sum(0)[:, 0] / v.sum(0)[:, 0].sum(), "gap": v.sum(0)[:, 3] / v.sum(0)[:, 0], "seconds_var": ratio(v, 1), "log_var": ratio(v, 2)} for k, v in by_gap.items()},
            "shared_stop": {"next": ratio(shared[:, :, 0], 1), "one_apart": ratio(shared[:, :, 1], 1)}, "by_length": by.to_dicts(), "var": float((by["var"] * by["buses"]).sum() / by["buses"].sum()),
            "lags": [{"lag": i + 1, "cov_seconds": r[1] / r[0], "cov_log": r[2] / r[0], "corr_log": r[2] / np.sqrt(r[3] * r[4])} for i, r in enumerate(lags.sum(0))],
            "before_corr": float((suv / n - su * sv / n**2) / np.sqrt((suu / n - (su / n) ** 2) * (svv / n - (sv / n) ** 2)))}  # fmt: skip


class Shapes:
    """How log travel time, relative to the section's free level, is spread: by hour, by congestion now, and by both."""

    def __init__(self):
        self.hour, self.state, self.both = np.zeros((17, len(GRID))), np.zeros((len(NOW) + 1, len(GRID))), np.zeros((len(NOW) + 1, len(PERIODS), len(GRID)))
        self.level = np.zeros((len(NOW) + 1, 2))

    def add(self, rides, slot):
        r = rides.join(slot.select("key", "bin", "free"), on=["key", "bin"])
        x, n, total, free = (r[c].to_numpy() for c in ("x", "n", "total", "free"))
        others = (total - x) / (n - 1) - free
        at, hour, state = np.searchsorted(GRID, x - free).clip(max=len(GRID) - 1), r["minute"].to_numpy() // 60 - 6, np.digitize(np.exp(others), NOW)
        np.add.at(self.hour, (hour, at), 1), np.add.at(self.state, (state, at), 1), np.add.at(self.both, (state[n > MANY], np.digitize(hour + 6, PERIOD_STARTS)[n > MANY], at[n > MANY]), 1)
        np.add.at(self.level, (state, 0), 1), np.add.at(self.level, (state, 1), np.exp(others))

    def result(self):
        def row(h):
            c = np.cumsum(h)
            return {"buses": int(c[-1]), "quantiles": [float(GRID[np.searchsorted(c, q * c[-1])]) for q in Q]} if c[-1] >= 3000 else None

        density = {name: np.round(h.reshape(-1)[1:].reshape(-1, 8).sum(1) / h.sum() / (8 * (GRID[1] - GRID[0])), 4) for name, h in zip(NOW_NAMES, self.state)}
        return {"by_hour": [{"hour": i + 6, **(row(h) or {})} for i, h in enumerate(self.hour)], "by_state": [{"state": n, "middle": v[1] / v[0], **(row(h) or {})} for n, h, v in zip(NOW_NAMES, self.state, self.level)],
                "by_both": {n: {p: row(h) for p, h in zip(PERIODS, hs)} for n, hs in zip(NOW_NAMES, self.both)}, "grid": GRID[4::8][: len(GRID) // 8], "density": density}  # fmt: skip


def example(sections, days):
    """One section with several lines and both clear and congested hours, for the pictures: its passages, with hour, line and the state shown by the others."""
    files = pl.scan_parquet(CACHE / "1_*.parquet")
    per = files.group_by("key").agg(n=pl.len(), lines=pl.col("line").n_unique(), middle=pl.col("t").median(), low=pl.col("t").quantile(0.1), high=pl.col("t").quantile(0.9), metres=pl.col("metres").first()).collect()
    pick = per.filter(pl.col("n") > 200 * len(days), pl.col("lines").is_between(3, 12), pl.col("metres").is_between(350, 700)).with_columns(wide=pl.col("high") / pl.col("low")).sort("wide", descending=True).head(40).sort("n", descending=True).row(0, named=True)
    r = files.filter(pl.col("key") == pick["key"]).collect().with_columns(n=pl.len().over("bin", "day"))
    names = pl.concat([read_day(Ride, d).select("line_key", line_name="short_name").unique() for d in days[-3:]]).unique("line_key").with_columns(line=pl.col("line_key").hash())
    r = r.join(names, on="line", how="left").with_columns(others=(pl.col("t").log().sum().over("bin", "day") - pl.col("t").log()) / (pl.col("n") - 1)).filter(pl.col("n") >= LEAST_CELL).sort("day", "minute", "ride")
    where = find_sections(read_patterns()).filter(pl.col("section_id") == pick["key"]).row(0, named=True)
    stops = read_patterns().unique("stop_code").filter(pl.col("stop_code").is_in([where["from_code"], where["to_code"]])).select("stop_code", "stop_name").rows()
    return {"stops": [dict(stops)[where[c]] for c in ("from_code", "to_code")], "metres": pick["metres"], "minute": r["minute"], "t": r["t"], "line": r["line_name"].fill_null("?"), "others": np.exp(r["others"].to_numpy()), "day": r["day"]}


def main():
    days = ordinary_days()
    print(f"{len(days)} days", flush=True)
    write_runs(days)
    result, found, shapes = {"runs": {}}, [], Shapes()
    block = lambda b: pl.col("day") % BLOCKS != b
    for k in RUNS:
        slots, metres, seconds, buses = [[] for _ in range(BLOCKS + 1)], [], [], 0
        for p in range(PIECES):
            r = piece(k, p)
            for i in range(BLOCKS + 1):
                slots[i].append(parts(r if i == 0 else r.filter(block(i - 1))))
            metres.append(r.sample(fraction=0.02, seed=0)["metres"]), seconds.append(r.sample(fraction=0.02, seed=0)["t"])
            buses += len(r)
            if k == 1:
                found.append(line_parts(r))
                shapes.add(r.with_columns(total=pl.col("x").sum().over("key", "bin", "day")), slots[0][-1])
        slots = [pl.concat(s) for s in slots]
        row = {"all": with_errors(slots), "stretches": slots[0]["key"].n_unique(), "passages": buses, "metres": float(pl.concat(metres).median()), "minutes": float(pl.concat(seconds).median() / 60)}
        row["by_usual"] = {name: with_errors(slots, lambda t: t.filter(pl.col("usual").is_between(a, b, closed="left"))) for name, a, b in zip(USUAL_NAMES, [0, *USUAL], [*USUAL, 99])}
        a = row["all"]
        print(f"\n{k} sections in a row (middle: {row['metres']:.0f} m, {row['minutes']:.1f} min), {row['stretches']:,} stretches, {buses:,} passages. Variance of log travel time {a['total'][0]:.3f}")
        for name in ("hour", "day", "within", "bus"):
            v = a[f"{name}_share"]
            print(f"  {name:8s} {v[0]:6.1%} ±{v[1]:.1%}")
        for name, b in row["by_usual"].items():
            rest = b["day"][0] + b["within"][0] + b["bus"][0]
            print(f"    usual congestion {name:10s} at a given half hour: that day {b['day'][0] / rest:5.1%}, within {b['within'][0] / rest:5.1%}, the bus {b['bus'][0] / rest:5.1%}  (spread {rest**0.5:.3f})", flush=True)
        result["runs"][str(k)] = row
    result["lines"], result["timing"], result["shapes"] = line_result(found, len(days)), timing(len(days)), shapes.result()
    print("\nlines", {k: v for k, v in result["lines"].items() if k != "lasting"}, {k: v for k, v in result["lines"]["lasting"].items() if k not in ("offsets", "halves")}, "\n\ntiming")
    print(*result["timing"].items(), sep="\n")
    for name in ("by_hour", "by_state"):
        print(name, *result["shapes"][name], sep="\n  ")
    for n, row in result["shapes"]["by_both"].items():
        print(f"  now {n:9s}", "  ".join(f"{p} " + ("–" if v is None else " ".join(f"{q:+.2f}" for q in v["quantiles"])) for p, v in row.items()))
    result["example"] = example(None, days)
    print("example", result["example"]["stops"], result["example"]["metres"], len(result["example"]["t"]), set(result["example"]["line"]))
    save("one_section", result, __file__, days, LEFT_OUT, cap=CAP, least_buses_in_cell=LEAST_CELL, least_days=LEAST_DAYS, near_minutes=NEAR_MIN, least_others_for_hour_against_state=MANY)


if __name__ == "__main__":
    main()

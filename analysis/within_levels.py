"""At a given congestion of two neighbouring sections, does a bus that is slow on one tell us anything about a bus on the other?

This is the first part of the starting guess in the form it was put: P(dt_j | dt_i) given the congestion C_i and C_j of both sections.
Each bus gets the road's congestion around it (stretches.around: the other buses of its section within AROUND_MIN minutes before or
after it, at least AROUND_LEAST of them), in three classes: clear (under 1.25), slow (1.25 to 1.8) and jammed (over 1.8). Its deviation is
its travel time less the mean travel time of its section in its class, in seconds and in logs. A class is wide (jammed has no upper end),
so two sections that are deeper in the same class would look tied for that reason alone. So also: its travel time less the road around
it (the geometric mean of the other buses of its section in the window, stretches.around), in seconds.

A bus A on the first section is paired with a different bus B on the next section of a line: the last bus that started the next section
at most WINDOW minutes before A started its own. B started the next section before A got there, so it is never A itself. Per pair of
sections and pair of classes (C_A, C_B), over all days: the correlation of the two deviations, and the slope (how many seconds B is off
per second A is off). At least LEAST bus pairs. Then the summary over pairs of sections. The same for pairs of sections 8 to 16 km apart
that no line drives both (next_section.pairs_of), where the road cannot tie them, as a control.
Checks: whether a pair's correlation comes back on the other half of the days, whether it changes with the classes on the same pairs of
sections, and whether it changes between the parts of the day at the same classes, on the same pairs. For the last, also pair by pair:
afternoon less morning, divided by its chance error (sqrt(1/n + 1/n)); its spread over pairs is set against the same between the two
halves of the days within one part of the day, which holds chance and the differences between days but not the part of the day.

uv run python analysis/within_levels.py        (reads the stretches of stretches.py)
"""

import numpy as np
import polars as pl
import stretches
from departures import LEFT_OUT, ordinary_days
from next_section import PARTS, Q, pairs_of, part_of_day
from provenance import save
from stretches import AROUND_LEAST, AROUND_MIN, PIECES

CLASSES, NAMES = [1.25, 1.8], ["clear", "slow", "jammed"]
WINDOW, LEAST = 5, 50  # minutes between the two buses at most; bus pairs per pair of sections and classes
SUMS = ["n", "x", "y", "xx", "yy", "xy"]


def buses(days):
    """Every bus with a road congestion around it: its section, time, class, and its deviation from its section's mean in that class."""
    out = []
    for b in stretches.pieces(PIECES):
        r = stretches.prepare(stretches.read(1, days, b, ["ride", "start_s", "bin", "t"]), len(days)).collect()
        r = stretches.around(r).filter(pl.col("road_now").is_not_null())
        r = r.with_columns(c=pl.col("road_now").cut(CLASSES).to_physical().cast(pl.Int8), part=part_of_day(pl.col("bin")))
        out.append(r.select("key", "ride", "day", "half", "start_s", "c", "part", s=(pl.col("x") - pl.col("x").mean().over("key", "c")).cast(pl.Float32), l=(pl.col("lx") - pl.col("lx").mean().over("key", "c")).cast(pl.Float32),
                          ls=(pl.col("x") - (pl.col("road_now").log() + pl.col("free")).exp()).cast(pl.Float32)))
    return pl.concat(out)


def bus_pairs(every, pairs):
    """Each bus on the first section with the last bus that started the second one at most WINDOW minutes before it. Buses that start in the
    same second are put in the order of their ride numbers, so that every run picks the same one."""
    first = every.join(pairs.select("a", "b"), left_on="key", right_on="a").sort("start_s", "ride", "key", "b")
    second = every.sort("start_s", "ride", "key").select(b="key", day="day", start_s="start_s", cb="c", sb="s", lb="l", lsb="ls")
    j = first.join_asof(second, on="start_s", by=["b", "day"], strategy="backward", tolerance=60.0 * WINDOW)
    return j.filter(pl.col("cb").is_not_null()).select(a="key", b="b", ca="c", cb="cb", half="half", part="part", s="s", sb="sb", l="l", lb="lb", ls="ls", lsb="lsb")


def sums(j, by, x, y):
    return j.group_by(by).agg(n=pl.len(), x=pl.col(x).sum(), y=pl.col(y).sum(), xx=(pl.col(x) ** 2).sum(), yy=(pl.col(y) ** 2).sum(), xy=(pl.col(x) * pl.col(y)).sum())


def correlation(t):
    """Correlation and slope from the sums of each row."""
    n = t["n"]
    vx, vy, cxy = t["xx"] / n - (t["x"] / n) ** 2, t["yy"] / n - (t["y"] / n) ** 2, t["xy"] / n - t["x"] * t["y"] / n**2
    return (cxy / np.sqrt(vx * vy)).to_numpy(), (cxy / vx).to_numpy()


def summary(j, kind):
    """Per pair of classes: the correlation of the two deviations on the typical pair of sections, in seconds and in logs, and the slope."""
    out = {}
    for unit, x, y in (("seconds", "s", "sb"), ("logs", "l", "lb"), ("seconds from the road around", "ls", "lsb")):
        t = sums(j, ["a", "b", "ca", "cb"], x, y).filter(pl.col("n") >= LEAST)
        r, slope = correlation(t)
        t = t.with_columns(r=pl.Series(r), slope=pl.Series(slope))
        out[unit] = {f"{NAMES[ca]}–{NAMES[cb]}": {"pairs": g.height, "bus_pairs": int(g["n"].sum()), "r": np.quantile(g["r"], Q), "slope": np.quantile(g["slope"], Q), "r_positive": float((g["r"] > 0).mean())}
                     for (ca, cb), g in t.group_by("ca", "cb", maintain_order=True) for _ in [0] if g.height >= 10}  # fmt: skip
        out[unit] = dict(sorted(out[unit].items(), key=lambda kv: (NAMES.index(kv[0].split("–")[0]), NAMES.index(kv[0].split("–")[1]))))
        if unit == "seconds":
            out["table"] = t
    for unit in ("seconds", "seconds from the road around"):
        print(kind, unit, {k: (v["pairs"], np.round(v["r"][2], 3), np.round(v["slope"][2], 3)) for k, v in out[unit].items()})
    return out


def checks(j, table):
    """On the same pairs of sections: does the correlation come back on the other half of the days, change with the classes, change with
    the part of the day?"""
    out = {}
    halves = sums(j, ["a", "b", "ca", "cb", "half"], "s", "sb").filter(pl.col("n") >= LEAST // 2)
    r, _ = correlation(halves)
    h = halves.with_columns(r=pl.Series(r)).pivot("half", index=["a", "b", "ca", "cb"], values="r").drop_nulls()
    out["halves"] = {"cases": h.height, "agree": float(np.corrcoef(h["0"], h["1"])[0, 1])}
    same = table.filter(pl.col("ca") == pl.col("cb")).pivot("ca", index=["a", "b"], values="r").drop_nulls()
    out["by_class"] = {"pairs": same.height, **{NAMES[int(c)]: np.quantile(same[c], Q) for c in same.columns if c not in ("a", "b")}}
    parts = sums(j.filter(pl.col("part").is_not_null(), pl.col("ca") == pl.col("cb")), ["a", "b", "ca", "part"], "s", "sb").filter(pl.col("n") >= LEAST)
    r, _ = correlation(parts)
    p = parts.with_columns(r=pl.Series(r))
    out["by_part"] = {}
    for c in range(len(NAMES)):
        w = p.filter(pl.col("ca") == c).pivot("part", index=["a", "b"], values="r").drop_nulls()
        if w.height >= 10:
            out["by_part"][NAMES[c]] = {"pairs": w.height, **{name: np.quantile(w[str(i)], Q) for i, name in enumerate(PARTS)}}
    # pair by pair: afternoon less morning, in units of its chance error; and, as what chance and other days give, the same between the
    # two halves of the days within one part of the day
    z = lambda r0, r1, n0, n1: (r0 - r1) / np.sqrt(1 / n0 + 1 / n1)
    p = p.with_columns(n=pl.col("n").cast(pl.Float64))
    halves = sums(j.filter(pl.col("part").is_not_null(), pl.col("ca") == pl.col("cb")), ["a", "b", "ca", "part", "half"], "s", "sb").filter(pl.col("n") >= LEAST)
    rh, _ = correlation(halves)
    halves = halves.with_columns(r=pl.Series(rh), n=pl.col("n").cast(pl.Float64))
    out["part_against_chance"] = {}
    for c in range(len(NAMES)):
        m, a = (p.filter(pl.col("ca") == c, pl.col("part") == list(PARTS).index(name)).select("a", "b", "r", "n") for name in ("morning", "afternoon"))
        w = m.join(a, on=["a", "b"], suffix="_a")
        h = halves.filter(pl.col("ca") == c, pl.col("part").is_in([list(PARTS).index("morning"), list(PARTS).index("afternoon")]))
        h = h.filter(pl.col("half") == 0).join(h.filter(pl.col("half") == 1), on=["a", "b", "part"], suffix="_1")
        if w.height < 10 or h.height < 10:
            continue
        zp, zh = z(w["r_a"], w["r"], w["n_a"], w["n"]).to_numpy(), z(h["r_1"], h["r"], h["n_1"], h["n"]).to_numpy()
        out["part_against_chance"][NAMES[c]] = {"pairs": w.height, "afternoon_less_morning": np.quantile((w["r_a"] - w["r"]).to_numpy(), Q), "sd_z": float(np.std(zp)), "beyond_2": float((np.abs(zp) > 2).mean()),
                                                "halves": h.height, "sd_z_halves": float(np.std(zh)), "beyond_2_halves": float((np.abs(zh) > 2).mean())}  # fmt: skip
    print("checks", out["halves"], {k: v["pairs"] for k, v in out["by_part"].items()})
    print("afternoon against morning, pair by pair", {k: {x: np.round(y, 3) for x, y in v.items()} for k, v in out["part_against_chance"].items()})
    return out


def main():
    days = ordinary_days()
    stretches.ensure(days)
    every = buses(days)
    print(f"{every.height:,} buses with a road congestion around them")
    pairs = pairs_of(days, every.select("key").unique())
    result = {"buses": every.height}
    for kind, n in (("next", 1), ("far", 0)):
        j = bus_pairs(every, pairs[n])
        s = summary(j, kind)
        table = s.pop("table")
        result[kind] = s | {"tested": pairs[n].height, "bus_pairs": j.height}
        if kind == "next":
            result["checks"] = checks(j, table)
            # One pair in full: the one with the most bus pairs both jammed.
            top = table.filter(pl.col("ca") == 2, pl.col("cb") == 2).sort("n", "a", descending=True).row(0, named=True)
            e = j.filter(pl.col("a") == top["a"], pl.col("b") == top["b"])
            names = stretches.stretch_names(1, [top["a"], top["b"]])
            result["example"] = {"stops": [*names[top["a"]], names[top["b"]][1]], "classes": {}}
            for c in (0, 2):
                g = e.filter(pl.col("ca") == c, pl.col("cb") == c)
                g = g.sample(min(g.height, 3000), seed=0)
                result["example"]["classes"][NAMES[c]] = {"s": g["s"].to_numpy(), "sb": g["sb"].to_numpy(), "r": float(np.corrcoef(g["s"], g["sb"])[0, 1]) if g.height > 2 else None, "n": e.filter(pl.col("ca") == c, pl.col("cb") == c).height}
            print("example", result["example"]["stops"], {k: (v["n"], v["r"]) for k, v in result["example"]["classes"].items()})
    save("within_levels", result, __file__, days, LEFT_OUT, classes=CLASSES, window_minutes=WINDOW, least_bus_pairs=LEAST, around_minutes=AROUND_MIN, around_least=AROUND_LEAST)


if __name__ == "__main__":
    main()

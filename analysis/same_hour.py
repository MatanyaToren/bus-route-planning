"""If all we know is the section and the time of day, how different can the road be from one day to the next? Each section by itself, in seconds.

Every half hour of every day on a section has a mean travel time and a level of congestion, from all its buses (stretches.prepare,
cell_now; at least LEAST_IN buses). For each section and half hour of the day with at least LEAST_DAYS such days:
  days differ       the standard deviation over the days of the half hour's true mean time: the variance of the means, less what the luck
                    of a few buses adds (the variance between buses of one half hour over their number)
  jammed            the share of the days on which it is over JAM
Then, over the sections: both by the time of day (the median section, the middle half); and for every half hour of the day that is
jammed on at least one day, on what share of the days it is.
  the weekday       how much two days at the same time of day differ, when they are the same day of the week and when they are not: the
                    root of half the mean squared difference of their means, less the luck of a few buses, over all half hours of the day
                    (sections with at least LEAST_PAIRS pairs of days of each kind)
  a jam we see      for each section: of the half hours over 2.5, how often the same time of the OTHER days is over JAM as well
  where jams are    for each section, of its half hours over JAM (and apart, over 2.5): the share at times of day that are over JAM on
                    fewer than RARE of the OTHER days, and on more than OFTEN of them (sections with at least LEAST_JAMS such half hours).
                    This counts jams as a passenger meets them; "jammed at least once" above counts times of day

uv run python analysis/same_hour.py        (reads the stretches of stretches.py)
"""

import numpy as np
import polars as pl
import stretches
from departures import BIN_MIN, CAP, FIRST_MIN, LEFT_OUT, ordinary_days
from next_section import Q
from provenance import save
from stretches import LEAST_IN, PIECES, STATES, signed_root

LEAST_DAYS, LEAST_JAMS, LEAST_PAIRS, JAM = 20, 20, 1000, 1.8
SHARES = np.linspace(0, 1, 11)
RARE, OFTEN = 0.2, 0.5


def measure(days, buckets):
    r = stretches.prepare(stretches.read(1, days, buckets, ["bin", "t"]), len(days)).drop_nulls("cell_now")
    cells = r.group_by("key", "bin", "day").agg(m=pl.col("x").mean(), v=pl.col("x").var(), n=pl.len(), now=pl.col("cell_now").first()).collect()
    cells = cells.filter(pl.len().over("key", "bin") >= LEAST_DAYS).with_columns(jam=pl.col("now") > JAM)
    others = (pl.col("jam").sum().over("key", "bin") - pl.col("jam")) / (pl.len().over("key", "bin") - 1)
    jams = cells.with_columns(others=others).filter(pl.col("now") > STATES[-1]).group_by("key").agg(jams=pl.len(), others=pl.col("others").mean()).filter(pl.col("jams") >= LEAST_JAMS)
    where = [cells.with_columns(others=others).filter(pl.col("now") > level).group_by("key").agg(jams=pl.len(), rare=(pl.col("others") < RARE).mean(), often=(pl.col("others") > OFTEN).mean()).filter(pl.col("jams") >= LEAST_JAMS).with_columns(level=pl.lit(level))
             for level in (JAM, STATES[-1])]  # fmt: skip
    return pl.concat(where), cells.group_by("key", "bin").agg(days=pl.len(), v=pl.col("m").var() - (pl.col("v") / pl.col("n")).mean(), jammed=pl.col("jam").mean(), now=pl.col("now").median(), mean=pl.col("m").mean(), most_days=pl.col("m").quantile(0.9) - pl.col("m").quantile(0.1)), jams, cells, weekday(cells, days)


def weekday(cells, days):
    """Per section: half the mean squared difference between two days at the same time of day, of the same weekday and of different ones."""
    of = pl.DataFrame({"day": range(len(days)), "weekday": [d.weekday() for d in days]}, schema={"day": cells.schema["day"], "weekday": pl.Int32})
    c = cells.join(of, on="day")
    pairs = lambda by: c.group_by(by).agg(pairs=pl.len() * (pl.len() - 1) / 2, sq=pl.len() * (pl.col("m") ** 2).sum() - pl.col("m").sum() ** 2).group_by("key").agg(pl.col("pairs", "sq").sum())
    both = pairs(["key", "bin"]).join(pairs(["key", "bin", "weekday"]), on="key", suffix="_same").join(c.group_by("key").agg(luck=(pl.col("v") / pl.col("n")).mean()), on="key")
    both = both.with_columns(pairs_other=pl.col("pairs") - pl.col("pairs_same"), sq_other=pl.col("sq") - pl.col("sq_same")).filter(pl.min_horizontal("pairs_same", "pairs_other") >= LEAST_PAIRS)
    return both.select("key", same=pl.col("sq_same") / pl.col("pairs_same") / 2 - pl.col("luck"), other=pl.col("sq_other") / pl.col("pairs_other") / 2 - pl.col("luck"))


def main():
    days = ordinary_days()
    stretches.ensure(days)
    found = [measure(days, b) for b in stretches.pieces(PIECES)]
    where = pl.concat([f[0] for f in found])
    found = [f[1:] for f in found]
    v, jams = pl.concat([f[0] for f in found]), pl.concat([f[1] for f in found])
    v = v.with_columns(differ=pl.Series(signed_root(v["v"].to_numpy())))
    out = {"sections": v["key"].n_unique(), "hours": []}
    for (b,), g in sorted(v.partition_by("bin", as_dict=True).items()):
        if g.height >= 100:
            out["hours"].append({"hour": (b * BIN_MIN + FIRST_MIN + BIN_MIN / 2) / 60, "sections": g.height, "differ": np.quantile(g["differ"], Q), "jammed": np.quantile(g["jammed"], Q), "some_jam": float((g["jammed"] >= 0.1).mean())})
            w = out["hours"][-1]
            print(f"{w['hour']:5.2f} {w['sections']:5d} sections: days differ by {np.round(w['differ'], 1)} s; jammed on {np.round(w['jammed'], 2)} of the days; on a tenth of the days or more: {w['some_jam']:.0%}")
    w = pl.concat([f[3] for f in found])
    apart = signed_root(w["other"].to_numpy()) - signed_root(w["same"].to_numpy())
    out["weekday"] = {"sections": w.height, "same": np.quantile(signed_root(w["same"].to_numpy()), Q), "other": np.quantile(signed_root(w["other"].to_numpy()), Q), "apart": np.quantile(apart, Q), "explains": 1 - float(w["same"].sum() / w["other"].sum())}
    print("weekday", {k: np.round(x, 2) for k, x in out["weekday"].items()})
    # the worst half hour of the day of every section
    worst = v.sort("mean").group_by("key", maintain_order=True).last()
    out["worst"] = {"differ": np.quantile(worst["differ"], Q), "jammed": np.quantile(worst["jammed"], Q), "mean": np.quantile(worst["mean"], Q)}
    print("worst half hour of each section", {k: np.round(x, 2) for k, x in out["worst"].items()})
    some = v.filter(pl.col("jammed") > 0)
    out["ever"] = {"half_hours": some.height, "of": v.height, "counts": np.histogram(some["jammed"], SHARES)[0], "edges": SHARES, "rarely": float((some["jammed"] < 0.2).mean()), "mostly": float((some["jammed"] > 0.8).mean())}
    # where the jammed half hours of single days are: at times of the day that are jammed on few, or on most, of the days
    weight = (v["jammed"] * v["days"]).to_numpy()
    out["jams_by_share"] = np.histogram(v["jammed"], SHARES, weights=weight)[0] / weight.sum()
    out["where"] = {}
    heavy = where.filter(pl.col("level") == STATES[-1])["key"]
    for name, level, keys in (("over 1.8", JAM, None), ("over 2.5", STATES[-1], None), ("over 1.8 where over 2.5", JAM, heavy)):  # the last: the sections of over 2.5
        w = where.filter(pl.col("level") == level)
        w = w if keys is None else w.filter(pl.col("key").is_in(keys))
        out["where"][name] = {"sections": w.height, "rare": np.quantile(w["rare"], Q), "often": np.quantile(w["often"], Q), "more_often": float((w["often"] > w["rare"]).mean())}
        print("where are the jams,", name, {k: np.round(x, 2) for k, x in out["where"][name].items()})
    out["jam_seen"] = {"sections": jams.height, "others": np.quantile(jams["others"], Q)}
    print(out["ever"], "\nshare of all jammed half hours, by how often that time is jammed:", np.round(out["jams_by_share"], 2), "\na heavy jam: same time of the other days over 1.8", out["jam_seen"])
    # One section drawn in full: the one whose days are furthest apart at its worst half hour of the day (from the 10th to the 90th
    # percentile of the days, so that one odd day does not choose it), among those with nearly every day seen
    key = worst.filter(pl.col("days") >= len(days) - 4).sort("most_days", "key")["key"][-1]
    one = pl.concat([f[2].filter(pl.col("key") == key) for f in found]).sort("day", "bin")
    out["example"] = {"stops": list(stretches.stretch_names(1, [key])[key]), "hour": (one["bin"] * BIN_MIN + FIRST_MIN + BIN_MIN / 2) / 60, "day": one["day"], "seconds": one["m"], "now": one["now"], "jammed": v.filter(pl.col("key") == key).sort("bin")["jammed"], "most_days": float(worst.filter(pl.col("key") == key)["most_days"][0])}
    print(out["example"]["stops"], np.round(out["example"]["jammed"].to_list(), 2), out["example"]["most_days"])
    save("same_hour", out, __file__, days, LEFT_OUT, rare=RARE, often=OFTEN, cap=CAP, least_in_half_hour=LEAST_IN, least_days=LEAST_DAYS, least_jams=LEAST_JAMS, least_pairs=LEAST_PAIRS, jam=JAM, states=STATES)


if __name__ == "__main__":
    main()

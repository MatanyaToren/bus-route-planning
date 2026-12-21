"""Do the late buses come together on a few bad days, and are the bad days the same all over the network?

A bus is late when it takes longer than 95% of the buses of its section take at that half hour of the day, learnt on the other half of the
ordinary days (stretches.read; cells of LEAST_Q buses). This compares a bus with the clock on purpose: the question is which days were
worse than the hour promises. No model is involved. Each section by itself:

  together    the share of a section's late buses, and of the seconds they are over the limit, that fall on its worst tenth of the days.
              The worst days always hold more than a tenth, also by chance, so the same is counted after two shufflings:
                buses        which buses are late is shuffled among all buses of the section at that half hour, over all days: no clumps
                half hours   whole half hours are shuffled between the days: late buses of one half hour stay together, days mean nothing
  days        per day, the share of the sections on which it was a bad day: at least BAD of the section's buses late (5% expected). And the
              same with the buses shuffled.
  hours       per day and hour, the share of the sections on which at least half of the buses were late.
  map         where the sections with a bad day lie, on the ordinary day that has most of them.
  stand out   the days whose share of sections is more than SPREADS robust standard deviations over the median day's.
  tails       per section, the 95th and 99th percentile over the median in seconds, with all days, without the days that stand out, and
              without as many days drawn at random.
The days left out as not ordinary are judged too, against the ordinary days, but count in nothing else.

uv run python analysis/disrupted_days.py        (reads the stretches of stretches.py)
"""

import numpy as np
import polars as pl
import stretches
from departures import CAP, LEFT_OUT, ordinary_days
from provenance import save

LEAST_Q, LEAST_DAY, LEAST_DAYS, LEAST_HOUR, BAD, SPREADS = 40, 20, 40, 4, 0.15, 3
Q = (0.1, 0.25, 0.5, 0.75, 0.9)
HOURS = range(6, 23)


def judged(days, n, buckets):
    """Every bus with whether it was late and by how much; `n`: the first n of `days` are the ordinary ones, the limits come from them only."""
    r = stretches.with_others(stretches.read(1, days, buckets, ["ride", "bin", "minute", "t"])).select("key", "day", "half", "bin", "ride", "minute", "x").collect()
    out = []
    for h in (0, 1):
        hi = r.filter(pl.col("day") < n, pl.col("half") != h).group_by("key", "bin").agg(learnt=pl.len(), hi=pl.col("x").quantile(0.95)).filter(pl.col("learnt") >= LEAST_Q)
        out.append(r.filter(pl.col("half") == h).join(hi.drop("learnt"), on=["key", "bin"]))
    r = pl.concat(out).sort("key", "bin", "day", "ride", "minute")  # a fixed order, so that the shuffles repeat
    return r.with_columns(late=pl.col("x") > pl.col("hi"), over=(pl.col("x") - pl.col("hi")).clip(0))


def shuffled(r, rng, what):
    """`what` (columns) shuffled among the rows of the same section and half hour of the day. `r` is sorted by them."""
    order = r.select("key", "bin").with_columns(u=pl.Series(rng.random(len(r))), i=pl.int_range(pl.len())).sort("key", "bin", "u")["i"]
    return r.with_columns(r.select(what)[order])


def per_day(r):
    """Buses, late ones and seconds over the limit per section and day, where a section has enough of both."""
    d = r.group_by("key", "day").agg(n=pl.col("n").sum(), late=pl.col("late").sum(), over=pl.col("over").sum()).filter(pl.col("n") >= LEAST_DAY)
    return d.filter(pl.len().over("key") >= LEAST_DAYS)


def together(d):
    """Per section, the share of its late buses and late seconds on its worst tenth of the days, and the share of its days without a late bus."""
    worst = lambda c: pl.col(c).sort(descending=True).head((pl.len() * 0.1).round().cast(pl.Int64)).sum() / pl.col(c).sum()
    return d.group_by("key").agg(buses=worst("late"), seconds=worst("over"), none=(pl.col("late") == 0).mean(), late=pl.col("late").sum() / pl.col("n").sum()).filter(pl.col("late") > 0)


def bad_days(d, n_days):
    """Per day: how many sections were seen, and how many had a bad day."""
    return d.group_by("day").agg(seen=pl.len(), bad=(pl.col("late") >= BAD * pl.col("n")).sum())


def tails(r, without):
    """Per section, the percentiles over the median without some of the days."""
    s = r.filter(~pl.col("day").is_in(list(without)))
    return s.group_by("key").agg(q95=pl.col("x").quantile(0.95) - pl.col("x").median(), q99=pl.col("x").quantile(0.99) - pl.col("x").median())


def main():
    days = ordinary_days()
    n, extra = len(days), sorted(LEFT_OUT)
    every = days + extra
    stretches.ensure(every)
    rng = np.random.default_rng(0)
    clumps, counts, hours, shares = {"days": [], "half hours": [], "buses": []}, {"days": [], "buses": []}, [], []
    for b in stretches.pieces():
        r = judged(every, n, b)
        usual = r.filter(pl.col("day") < n)
        cells = lambda x: x.group_by("key", "bin", "day", maintain_order=True).agg(n=pl.len(), late=pl.col("late").sum(), over=pl.col("over").sum())
        c = cells(r)
        real, by_bus = per_day(c.filter(pl.col("day") < n)), per_day(cells(shuffled(usual, rng, ["late", "over"])))
        by_cell = per_day(shuffled(c.filter(pl.col("day") < n), rng, ["n", "late", "over"]))
        for name, d in (("days", real), ("half hours", by_cell), ("buses", by_bus)):
            clumps[name].append(together(d))
        keep = c.join(real.select("key").unique(), on="key", how="semi")
        everyday = keep.group_by("key", "day").agg(n=pl.col("n").sum(), late=pl.col("late").sum()).filter(pl.col("n") >= LEAST_DAY)
        shares.append(everyday.select("key", "day", share=pl.col("late") / pl.col("n")))
        counts["days"].append(bad_days(everyday, n)), counts["buses"].append(bad_days(by_bus, n))
        h = keep.group_by("key", "day", hour=pl.col("bin") // 2 + stretches.FIRST_MIN // 60).agg(n=pl.col("n").sum(), late=pl.col("late").sum()).filter(pl.col("n") >= LEAST_HOUR)
        hours.append(h.group_by("day", "hour").agg(seen=pl.len(), most=(pl.col("late") * 2 >= pl.col("n")).sum()))
    add = lambda x, by: pl.concat(x).group_by(by).sum().sort(by)
    real, chance = (add(counts[k], "day").with_columns(share=pl.col("bad") / pl.col("seen")) for k in ("days", "buses"))
    usual = real.filter(pl.col("day") < n)["share"].to_numpy()
    middle = np.median(usual)
    limit = middle + SPREADS * 1.4826 * np.median(np.abs(usual - middle))
    out = {"sections": sum(map(len, clumps["days"])), "together": {}, "limit": limit, "middle": middle, "chance": np.quantile(chance["share"], Q), "days": []}
    for name, x in clumps.items():
        x = pl.concat(x)
        out["together"][name] = {c: np.quantile(x[c], Q) for c in ("buses", "seconds", "none", "late")}
        print(f"{name:10s} on the worst tenth of the days: late buses {np.round(out['together'][name]['buses'], 3)}, late seconds {np.round(out['together'][name]['seconds'], 3)}, days without a late bus {np.round(out['together'][name]['none'], 3)}")
    clock = add(hours, ["day", "hour"]).with_columns(share=pl.col("most") / pl.col("seen"))
    for i, seen, _, share in real.iter_rows():
        at = dict(clock.filter(pl.col("day") == i).select("hour", "share").iter_rows())
        out["days"].append({"date": str(every[i]), "ordinary": i < n, "left_out": LEFT_OUT.get(every[i]), "sections": seen, "bad": share, "stands_out": bool(share > limit), "hours": [at.get(h) for h in HOURS]})
    out["hours"] = list(HOURS)
    out["stand_out"] = [d["date"] for d in out["days"] if d["ordinary"] and d["stands_out"]]
    for d in sorted(out["days"], key=lambda d: -d["bad"]):
        print(f"{d['date']} {every[[str(e) for e in every].index(d['date'])]:%a} {d['bad']:6.1%} of {d['sections']:,}{' STANDS OUT' if d['stands_out'] else ''}{'' if d['ordinary'] else ' (left out)'}  " + " ".join("  ." if h is None else f"{100 * h:3.0f}" for h in d["hours"]))
    top = max((d for d in out["days"] if d["ordinary"]), key=lambda d: d["bad"])["date"]
    where = pl.concat(shares).filter(pl.col("day") == [str(e) for e in every].index(top)).join(stretches.keys(1).unique("key", keep="first", maintain_order=True), on="key")
    where = where.join(stretches.patterns().select("pattern_id", seq="stop_sequence", lat="stop_lat", lon="stop_lon"), on=["pattern_id", "seq"]).sort("key")
    out["map"] = {"date": top, "sections": where.select("lat", "lon", "share").rows()}
    print(f"median day {middle:.1%}, limit {limit:.1%}, by chance {np.round(out['chance'], 4)}")

    stand = [i for i in range(n) if str(days[i]) in out["stand_out"]]
    drawn = sorted(rng.choice([i for i in range(n) if i not in stand], len(stand), replace=False).tolist())
    found = {"all days": [], "without them": [], "without others": []}
    for b in stretches.pieces():
        r = stretches.with_others(stretches.read(1, days, b, ["t", "bin"])).select("key", "day", "x").collect()
        r = r.join(pl.concat(clumps["days"]).select("key"), on="key", how="semi")
        for name, w in zip(found, ([], stand, drawn)):
            found[name].append(tails(r, w))
    base = pl.concat(found["all days"]).sort("key")
    out["tails"] = {"all days": {c: np.quantile(base[c], Q) for c in ("q95", "q99")}}
    for name in ("without them", "without others"):
        j = base.join(pl.concat(found[name]), on="key", suffix="_w").with_columns(d95=pl.col("q95_w") - pl.col("q95"), d99=pl.col("q99_w") - pl.col("q99"))
        out["tails"][name] = {c: np.quantile(j[c], Q) for c in ("q95_w", "q99_w", "d95", "d99")}
    out["drawn"] = [str(days[i]) for i in drawn]
    for name, v in out["tails"].items():
        print(name, {k: np.round(x, 1).tolist() for k, x in v.items()})
    save("disrupted_days", out, __file__, days, LEFT_OUT, cap=CAP, least_for_a_limit=LEAST_Q, least_a_day=LEAST_DAY, least_days=LEAST_DAYS, least_an_hour=LEAST_HOUR, bad_day=BAD, spreads=SPREADS)


if __name__ == "__main__":
    main()

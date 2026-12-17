"""How do buses behave at a known level of congestion? Each section by itself, in seconds.

Every half hour of every day on a section gets one level of congestion: the median log travel time of its buses (at least LEAST_IN
buses), against a free road (the section's 10th percentile of these medians), put in classes. Then everything is measured on all the
half hours of the section that have the same level, whatever their hour and day:
  spread         the standard deviation of the travel time of the buses in them
  within         the spread of buses within one half hour (the root of the mean variance in a half hour)
  between        how much the half hours of the level still differ: the standard deviation of their means, less what chance alone
                 gives the mean of a few buses (the variance within a half hour over its number of buses); "seen between" keeps it
  close buses    how much two buses at most 5 minutes apart differ (root of half their mean squared difference)
  the hour       whether the hour of the day still matters at the same level: the variance of the true hour means, from the
                 covariance of their means on two halves of the days (odd and even), so that chance does not count; the same for the line
  how long       how many half hours in a row a section stays at a level
A half hour's own slow buses raise its median, and so its level. To see whether that matters, the same is done with every half hour
classed by every other one of its buses, and measured on the rest only ("split").

uv run python analysis/by_congestion.py        (reads data/analysis/runs, as written by one_section.py or families.py)
"""

import numpy as np
import polars as pl
from departures import BIN_MIN, CAP, FIRST_MIN, LEFT_OUT, ordinary_days
from one_section import CACHE, NEAR_MIN, PIECES
from provenance import save

STATES = [1.1, 1.25, 1.5, 1.8, 2.5]
NAMES = ["under 1.1", "1.1–1.25", "1.25–1.5", "1.5–1.8", "1.8–2.5", "over 2.5"]
LEAST_IN, LEAST, LEAST_GROUP = 5, 200, 5  # buses in a half hour; buses of a section at a level; buses of an hour or a line in each half of the days
Q = (0.1, 0.25, 0.5, 0.75, 0.9)
MEASURES = ("median", "p05", "p95", "spread", "within", "seen_between", "between", "close", "hour", "line")


def periods(k, p, split):
    """The buses of an eighth of the sections, each with the level of its half hour."""
    r = pl.scan_parquet(CACHE / f"{k}_*.parquet").filter(pl.col("key").hash(3) % PIECES == p).select("key", "ride", "line", "minute", "bin", "day", "t").collect()
    middle = pl.col("t").median().over("key")
    r = r.with_columns(x=pl.col("t").cast(pl.Float64).clip(middle / CAP, middle * CAP)).with_columns(lx=pl.col("x").log())
    cell = ["key", "bin", "day"]
    r = r.sort(*cell, "minute", "ride").with_columns(odd=pl.int_range(pl.len()).over(cell) % 2 == 1)
    by = r.filter(~pl.col("odd")) if split else r
    level = by.group_by(cell).agg(m=pl.col("lx").median(), n=pl.len()).filter(pl.col("n") >= ((LEAST_IN + 1) // 2 if split else LEAST_IN))
    free = level.group_by("key").agg(free=pl.col("m").quantile(0.1), periods=pl.len()).filter(pl.col("periods") >= 40)
    level = level.join(free, on="key").with_columns(now=(pl.col("m") - pl.col("free")).exp()).with_columns(state=pl.col("now").cut(STATES).to_physical().cast(pl.Int32))
    r = r.join(level.select(*cell, "state", "now"), on=cell)
    return (r.filter("odd") if split else r).with_columns(hour=(pl.col("bin") * BIN_MIN + FIRST_MIN) // 60, half=pl.col("day") % 2), level


def true_variance(r, by):
    """Per section and level: the variance of the true means of `by`, as the covariance of its means on the two halves of the days."""
    m = r.group_by("key", "state", by, "half").agg(pl.len(), dev=pl.col("x").mean()).filter(pl.col("len") >= LEAST_GROUP)
    m = m.pivot("half", index=["key", "state", by], values="dev").drop_nulls()
    if not {"0", "1"} <= set(m.columns):
        return pl.DataFrame(schema={"key": pl.UInt64, "state": pl.Int32, by: pl.Float64})
    m = m.with_columns(pl.col("0") - pl.col("0").mean().over("key", "state"), pl.col("1") - pl.col("1").mean().over("key", "state"))
    return m.group_by("key", "state").agg((pl.col("0") * pl.col("1")).mean().alias(by), pl.len().alias("groups")).filter(pl.col("groups") >= 3).drop("groups")


def measure(k, p, split):
    r, level = periods(k, p, split)
    cell = ["key", "bin", "day"]
    same = ["key", "state", "day"]
    close = r.sort(*same, "minute").with_columns(gap=pl.col("minute").diff().over(same), d=pl.col("x").diff().over(same) ** 2 / 2).filter(pl.col("gap").is_between(1, NEAR_MIN))
    inside = r.group_by(*cell, "state").agg(v=pl.col("x").var(), m=pl.col("x").mean(), n=pl.len())
    base = r.group_by("key", "state").agg(
        pl.len(), days=pl.col("day").n_unique(), median=pl.col("x").median(), p05=pl.col("x").quantile(0.05), p95=pl.col("x").quantile(0.95), spread=pl.col("x").std()
    ).filter(pl.col("len") >= LEAST, pl.col("days") >= 10)
    base = base.join(inside.group_by("key", "state").agg(within=((pl.col("v") * pl.col("n")).sum() / pl.col("n").sum()).sqrt(), seen_between=pl.col("m").std(), between=pl.col("m").var() - (pl.col("v") / pl.col("n")).mean(), periods=pl.len()), on=["key", "state"])
    base = base.join(close.group_by("key", "state").agg(close=pl.col("d").mean().sqrt()), on=["key", "state"], how="left")
    base = base.join(true_variance(r, "hour"), on=["key", "state"], how="left").join(true_variance(r, "line"), on=["key", "state"], how="left")
    # How long a level lasts: half hours in a row at the same level, on the same day.
    runs = level.sort(*cell).with_columns(new=((pl.col("state") != pl.col("state").shift(1)) | (pl.col("bin") - pl.col("bin").shift(1) != 1)).over("key", "day").fill_null(True))
    runs = runs.with_columns(run=pl.col("new").cum_sum().over("key", "day")).group_by("key", "day", "run").agg(pl.col("state").first(), length=pl.len())
    hours = level.with_columns(hour=(pl.col("bin") * BIN_MIN + FIRST_MIN) // 60).group_by("hour", "state").agg(pl.len())
    return base, runs.select("state", "length"), hours


def size(v):
    return np.sign(v) * np.sqrt(np.abs(v))


def summary(v):
    """Per level, the measures over the sections: their 10/25/50/75/90% quantiles."""
    out = {}
    for s, name in enumerate(NAMES):
        here = v.filter(pl.col("state") == s)
        if len(here) >= 20:
            out[name] = {"sections": len(here), "buses": int(here["len"].sum())} | {c: np.quantile(size(x) if c in ("hour", "line", "between") else x, Q) for c in MEASURES if len(x := here[c].drop_nulls().to_numpy())}
    return out


def main():
    days = ordinary_days()
    out: dict = {"states": NAMES}
    for k in (1, 3):
        for split in (False, True):
            found = [measure(k, p, split) for p in range(PIECES)]
            v = pl.concat([f[0] for f in found])
            row: dict = {"sections": v["key"].n_unique(), "by_state": summary(v)}
            out[f"{k}{'_split' if split else ''}"] = row
            for name, q in row["by_state"].items():
                print(f"{k} section{'s' if k > 1 else ''}{', split' if split else ''}, level {name:9s}: {q['sections']:5,} sections; median {q['median'][2]:5.0f} s, spread {q['spread'][2]:5.1f}, within a half hour {q['within'][2]:5.1f}, between half hours {q['between'][2]:5.1f}, close buses {q['close'][2]:5.1f}, the hour {q.get('hour', [0] * 5)[2]:4.1f}, the line {q.get('line', [0] * 5)[2]:4.1f}", flush=True)
            # The same sections at each of the four levels under 1.8, so that the levels hold the same sections.
            same = v.filter(pl.col("state") <= 3).filter(pl.col("state").n_unique().over("key") == 4)
            row["same_set"] = {"sections": same["key"].n_unique(), **summary(same)}
            print(f"  the same {row['same_set']['sections']} sections at the four levels under 1.8: " + "; ".join(f"{n} median {row['same_set'][n]['median'][2]:.0f} s close {row['same_set'][n]['close'][2]:.1f} between {row['same_set'][n]['between'][2]:.1f} hour {row['same_set'][n]['hour'][2]:.1f} line {row['same_set'][n]['line'][2]:.1f}" for n in NAMES[:4] if n in row["same_set"]), flush=True)
            if split:
                continue
            runs = pl.concat([f[1] for f in found])
            row["lasting"] = {NAMES[s]: np.bincount(g["length"].clip(upper_bound=12).to_numpy(), minlength=13)[1:] for (s,), g in runs.group_by("state", maintain_order=True)}
            hours = pl.concat([f[2] for f in found]).group_by("hour", "state").agg(pl.col("len").sum()).sort("hour", "state")
            row["by_hour"] = {int(h): np.bincount(g["state"].to_numpy(), g["len"].to_numpy(), minlength=len(NAMES)) for (h,), g in hours.group_by("hour", maintain_order=True)}
            row["each"] = v.select("state", *MEASURES).to_dict(as_series=False)
    save("by_congestion", out, __file__, days, LEFT_OUT, cap=CAP, least_in_half_hour=LEAST_IN, least_buses=LEAST, least_in_group=LEAST_GROUP, near_minutes=NEAR_MIN, states=STATES)


if __name__ == "__main__":
    main()

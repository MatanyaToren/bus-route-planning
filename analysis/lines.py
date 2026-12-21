"""Are some lines slower than others on the same section, at the same time of day?

A line can be full in one direction in the morning and empty in the afternoon, so it may be slow on a section at one hour and quick
at another. Averaged over the day, that disappears. So a line is compared with the other buses of the same half hour and day, and
its offset is kept for each section and half hour of the day. To see what is real and not chance, this is done twice, on two
halves of the days (alternate days), and the two are compared: the same line, section and half hour, on different days.

The covariance of the two halves estimates the variance of the true offsets, since chance in one half has nothing to do with
chance in the other. It is worked out for each section by itself, from that section's lines and half hours only:
  at the half hour   the line's offset in that half hour
  over the day       the line's offset averaged over all its half hours
  the hour's part    what the half hour adds to the line's average
In seconds and in logs, both cut at CAP times the section's median, and compared with the other buses as in stretches.with_others (the
offset in logs also cut at +-1.5). Reads the travel times of the shared cache of stretches.py.

uv run python analysis/lines.py
"""

import numpy as np
import polars as pl
import stretches
from departures import CAP, LEFT_OUT, ordinary_days
from one_section import PIECES
from provenance import save
from stretches import LEAST_CELL, signed_root

from transit.schemas import Ride
from transit.store import read_day

LEAST_BUSES = 5  # of a line in a half hour of the day, in each half of the days
LEAST_PLACES = 10  # lines and half hours of a section, for the section to count
Q = (0.1, 0.25, 0.5, 0.75, 0.9)


def offsets(buckets, days):
    """Each bus less the mean of the other buses of its section, half hour and day: in logs and in seconds."""
    r = stretches.with_others(stretches.read(1, days, buckets, ["line", "bin", "t"])).filter(pl.col("n_cell") >= LEAST_CELL).collect()
    others = (pl.col("x").sum().over("key", "bin", "day") - pl.col("x")) / (pl.col("n_cell") - 1)
    spread = r.group_by("key", "bin", "day").agg(pl.len(), v_log=pl.col("lx").var(), v_s=pl.col("x").var()).group_by("key").agg(**{c: (pl.col(c) * pl.col("len")).sum() / pl.col("len").sum() for c in ("v_log", "v_s")})
    r = r.filter(pl.col("line").n_unique().over("key", "bin", "day") >= 2)  # alone in its half hour, a line would be compared with itself: always zero
    return r.select("key", "line", "bin", "half", log=pl.col("off"), s=pl.col("x") - others), spread


def by_section(r, spread):
    """For each section: the variance of the true offsets at the half hour, over the day, and the hour's part; and the halves themselves."""
    per = r.group_by("key", "line", "bin", "half").agg(pl.len(), pl.col("log", "s").mean())
    two = per.filter(pl.col("len") >= LEAST_BUSES).pivot("half", index=["key", "line", "bin"], values=["len", "log", "s"]).drop_nulls()
    if not all(f"{c}_{h}" in two.columns for c in ("len", "log", "s") for h in (0, 1)):
        return None, two
    two = two.select("key", "line", "bin", *(f"{c}_{h}" for c in ("len", "log", "s") for h in (0, 1)))
    if two.height == 0:
        return None, two
    w = pl.col("len_0") + pl.col("len_1")
    day = lambda c: (pl.col(c) * w).sum().over("key", "line") / w.sum().over("key", "line")
    two = two.with_columns(**{f"d{c}_{h}": pl.col(f"{c}_{h}") - day(f"{c}_{h}") for c in ("log", "s") for h in (0, 1)})
    lines = two.group_by("key", "line").agg(**{f"{c}_{h}": (pl.col(f"{c}_{h}") * w).sum() / w.sum() for c in ("log", "s") for h in (0, 1)})
    cov = lambda a, b: (pl.col(a) * pl.col(b)).mean()
    at = two.group_by("key").agg(places=pl.len(), lines=pl.col("line").n_unique(), **{f"hour_{c}": cov(f"{c}_0", f"{c}_1") for c in ("log", "s")}, **{f"part_{c}": cov(f"d{c}_0", f"d{c}_1") for c in ("log", "s")},
                                 **{f"error_{c}": (pl.col(f"{c}_0") * pl.col(f"{c}_1")).std() / pl.len().sqrt() for c in ("log", "s")}, corr_s=pl.corr("s_0", "s_1"))
    over = lines.group_by("key").agg(**{f"day_{c}": cov(f"{c}_0", f"{c}_1") for c in ("log", "s")})
    return at.join(over, on="key").join(spread, on="key").filter(pl.col("places") >= LEAST_PLACES), two


def example(two, days):
    """The line and section where the half hour matters most clearly, for a picture: its offsets by half hour, in both halves."""
    per = two.group_by("key", "line").agg(n=pl.len(), c=(pl.col("ds_0") * pl.col("ds_1")).mean(), e=(pl.col("ds_0") * pl.col("ds_1")).std() / pl.len().sqrt()).filter(pl.col("n") >= 16)
    key, line = per.sort(pl.col("c") / pl.col("e"), descending=True).row(0)[:2]
    mine = two.filter(pl.col("key") == key, pl.col("line") == line).sort("bin")
    names = pl.concat([read_day(Ride, d).select("line_key", "short_name").unique() for d in days[-3:]]).unique("line_key").with_columns(line=pl.col("line_key").hash())
    return {"line": names.filter(pl.col("line") == line)["short_name"].to_list()[:1], "stops": list(stretches.stretch_names(1, [key])[key]),
            "bin": mine["bin"].to_numpy(), "a": mine["s_0"].to_numpy().round(1), "b": mine["s_1"].to_numpy().round(1), "n_a": mine["len_0"].to_numpy(), "n_b": mine["len_1"].to_numpy()}  # fmt: skip


def main():
    days = ordinary_days()
    stretches.ensure(days)
    found, pairs = [], []
    for buckets in stretches.pieces(PIECES):
        r, spread = offsets(buckets, days)
        sections, two = by_section(r, spread)
        if sections is not None:
            found.append(sections)
            pairs.append(two)
    v, two = pl.concat(found).sort("key"), pl.concat(pairs)
    out: dict = {"sections": len(v), "places": int(v["places"].sum()), "lines": int(v["lines"].sum())}
    for c, unit in (("s", "seconds"), ("log", "log")):
        row = out[unit] = {name: signed_root(v[f"{name}_{c}"].to_numpy()) for name in ("hour", "day", "part")}
        row["error"] = np.sqrt(v[f"error_{c}"].to_numpy())
        row["bus"] = np.sqrt(v[f"v_{c}"].to_numpy())
        row["share"] = v[f"hour_{c}"].to_numpy() / v[f"v_{c}"].to_numpy()
        row["quantiles"] = {k: np.quantile(row[k], Q) for k in ("hour", "day", "part", "bus", "share")}
        print(f"{unit}, {len(v):,} sections, each by itself, 10/25/50/75/90%: " + "; ".join(f"{k} " + " ".join(f"{q:.3g}" for q in row["quantiles"][k]) for k in ("hour", "day", "part", "bus", "share")), flush=True)
        for k in ("hour", "day", "part", "error", "bus", "share"):
            row[k] = row[k].round(4)
    out["correlation"] = np.quantile(v["corr_s"].drop_nans().drop_nulls(), Q)
    sample = two.sort("key", "line", "bin").sample(min(len(two), 4000), seed=0)
    out["halves"] = np.column_stack([sample["s_0"], sample["s_1"]]).round(1)
    out["example"] = example(two, days)
    print(f"correlation of the halves in a section, 10-90%: {out['correlation'].round(2)}; example: line {out['example']['line']}, {out['example']['stops']}")
    save("lines", out, __file__, days, LEFT_OUT, least_buses=LEAST_BUSES, least_places=LEAST_PLACES, least_cell=LEAST_CELL, cap=CAP)


if __name__ == "__main__":
    main()

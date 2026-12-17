"""Do the travel times on a section really come in two groups, or do our stop times make it look that way?

A stop time is read off between two reports about a minute apart, and a bus that reports while standing at the stop counts as arriving
at that very moment. So here we also do without stop times. All we take is that the bus came to each stop at some moment between two reports,
each moment as likely as another, since the reports come by a clock. From these intervals alone we fit one lognormal and two,
on every other day, and judge them on the days between.

Buses of one section in half hours with the same level of congestion are taken together, on a random sample of the busy sections.
Every half hour of every day gets its level from how slow the other buses in it were against the section's free road (in the classes of
families.py), so a clear half hour and a jammed one are never mixed, whatever their hour. (Taking one hour of the day at a time instead
leaves too few buses of a single line; families.py shows that both ways find the two groups about as often.)
The same is done with single lines, against as many buses of all lines, to see if the groups are the lines.
If the groups were a road that is clear at one moment and jammed at another within the hour, buses shortly after each other would be in the same group.
So for single lines with two groups we also count how often a bus is slow when the line's last bus was, and when it was not.

As a check, made-up buses with the same reports and a travel time from one lognormal go through the same test.

uv run python analysis/two_groups.py
"""

import warnings
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import numpy as np
import polars as pl
from departures import CAP, FIRST_MIN, LAST_MIN, LEFT_OUT, ordinary_days
from provenance import save
from scipy import optimize, special

from transit.config import DATA_DIR
from transit.days import local_wall_clock
from transit.schemas import Passage, Position, Ride
from transit.sections import find_sections
from transit.store import read_day, read_patterns

ENDS = DATA_DIR / "analysis" / "ends"
BUSY, SAMPLE, OTHERS, LEAST, MOST, LONGEST, BACKGROUND = 200, 200, 5, 250, 1500, 150, 0.003
STATES, NAMES = [1.1, 1.25, 1.5, 1.8, 2.5], ["under 1.1", "1.1–1.25", "1.25–1.5", "1.5–1.8", "1.8–2.5", "over 2.5"]
SURE = 2  # standard errors
SOON, APART = 600, 1.4  # seconds between two buses of a line; the groups must be this many times apart to tell which one a bus is in
STARTS = {1: [[0, -1.2]], 2: [[-0.1, -1.6, -0.9, -1, 1], [0, -1.6, -3, -0.5, 1.5], [-0.18, -1.5, -1.4, -2.3, 0], [-0.05, -1.5, -2.2, -2.3, 0.4]]}  # as in families.py
STEP = 5.0
TIMES = np.arange(STEP / 2, 600, STEP)


def sections_to_use(examples):
    """A random sample of the sections with enough buses a day, and the two of the pictures."""
    known = find_sections(read_patterns()).select("pattern_id", "from_sequence", "section_id", "length_m")
    d = ordinary_days(lambda _: None)[0]
    buses = read_day(Passage, d).filter(pl.col("status") == "timed").join(known, left_on=["pattern_id", "stop_sequence"], right_on=["pattern_id", "from_sequence"]).group_by("section_id").agg(n=pl.len(), metres=pl.col("length_m").median())
    busy = buses.filter(pl.col("n") >= BUSY).sort("section_id")
    chosen = busy.sample(min(SAMPLE, len(busy)), seed=3)["section_id"].to_list()
    return known, chosen, len(busy), [buses.sort((pl.col("metres") - m).abs(), "section_id")["section_id"][0] for m in examples]


def write_ends(days, known, sections):
    """For every bus on these sections: the reports just before and just after it came to each end, in seconds from the first of them."""
    ENDS.mkdir(parents=True, exist_ok=True)
    known = known.filter(pl.col("section_id").is_in(sections))
    at = local_wall_clock(pl.col("a"))
    for i, d in enumerate(days):
        timed = read_day(Passage, d).filter(pl.col("status") == "timed").select("ride_id", "pattern_id", "stop_sequence", "stop_time")
        r = timed.join(known, left_on=["pattern_id", "stop_sequence"], right_on=["pattern_id", "from_sequence"]).rename({"stop_time": "a"})
        r = r.join(read_day(Ride, d).filter(pl.col("mode") == "bus").select("ride_id", "line_key"), on="ride_id").join(timed.select("ride_id", pl.col("stop_sequence") - 1, b="stop_time"), on=["ride_id", "stop_sequence"])
        reports = read_day(Position, d).select("ride_id", "t").join(r.select("ride_id").unique(), on="ride_id", how="semi").sort("t")
        unit = reports.schema["t"].time_unit
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # both sides are sorted by time
            for c in ("a", "b"):
                r = r.with_columns(pl.col(c).dt.cast_time_unit(unit)).sort(c)
                r = r.join_asof(reports.select("ride_id", pl.col("t").alias(f"{c}0")), left_on=c, right_on=f"{c}0", by="ride_id", strategy="backward", allow_exact_matches=False)
                r = r.join_asof(reports.select("ride_id", pl.col("t").alias(f"{c}1")), left_on=c, right_on=f"{c}1", by="ride_id", strategy="forward")
        since = {c: ((pl.col(c) - pl.col("a0")).dt.total_microseconds() / 1e6).cast(pl.Float32) for c in ("a", "a1", "b0", "b", "b1")}
        r = r.with_columns(came_s=pl.col("a").dt.epoch("s"))
        r = r.with_columns(line=pl.col("line_key").hash(), day=pl.lit(i, pl.Int32), bin=((at.dt.hour().cast(pl.Int32) * 60 + at.dt.minute() - FIRST_MIN) // 30), **since)
        r.filter(pl.col("bin").is_between(0, (LAST_MIN - FIRST_MIN) // 30 - 1)).select("section_id", "length_m", "line", "day", "bin", "a", "a1", "b0", "b", "b1", moment=pl.col("came_s")).write_parquet(ENDS / f"{i:03d}.parquet")


def cells():
    """The buses, each with the level of congestion that the other buses of its half hour show, that day."""
    r = pl.read_parquet(ENDS / "*.parquet").drop_nulls().with_columns(t=(pl.col("b") - pl.col("a")).cast(pl.Float64)).filter(pl.col("t") > 0).with_columns(x=pl.col("t").log())
    r = r.with_columns(n=pl.len().over("section_id", "bin", "day"), total=pl.col("x").sum().over("section_id", "bin", "day")).filter(pl.col("n") > OTHERS)
    free = r.group_by("section_id", "bin").agg(m=pl.col("x").mean(), c=pl.len()).filter(pl.col("c") >= 100).group_by("section_id").agg(free=pl.col("m").quantile(0.1))
    r = r.join(free, on="section_id").with_columns(now=((pl.col("total") - pl.col("x")) / (pl.col("n") - 1) - pl.col("free")).exp())
    r = r.with_columns(state=pl.lit(np.digitize(r["now"].to_numpy(), STATES)).cast(pl.Int32), half=pl.col("day") % 2, hour=(pl.col("bin") * 30 + FIRST_MIN) // 60)
    return r.filter(pl.col("a1") > 0, pl.col("b1") > pl.col("b0"), pl.col("a1") <= LONGEST, pl.col("b1") - pl.col("b0") <= LONGEST)


def parts(p):
    """Share, middle (log) and spread of each lognormal. Neither may be narrower than 5%, as in families.py."""
    if len(p) == 2:
        return [(1.0, p[0], np.exp(p[1]))]
    share = special.expit(p[4])
    return [(share, p[0], 0.05 + np.exp(p[1])), (1 - share, p[0] + np.exp(p[2]), 0.05 + np.exp(p[3]))]


def of_times(p, v, unit):
    """Likelihood of the stop times taken at their word (per second)."""
    t = np.maximum(v[:, 2] - v[:, 4], 1) / unit
    return sum(w * np.exp(-(((np.log(t) - m) / s) ** 2) / 2) / (np.sqrt(2 * np.pi) * s * t * unit) for w, m, s in parts(p))


def of_intervals(p, v, unit):
    """Likelihood of coming to the second stop between its two reports, when the first was reached at any moment between its own two."""
    a1, b0, _, b1, _ = v.T / unit

    def up_to(x):  # the integral of the lognormal's distribution function from 0 to x
        y = np.log(np.maximum(x, 1e-9))
        return np.where(x > 0, sum(w * (x * special.ndtr((y - m) / s) - np.exp(m + s * s / 2) * special.ndtr((y - m) / s - s)) for w, m, s in parts(p)), 0)

    return np.maximum(up_to(b1) - up_to(b1 - a1) - up_to(b0) + up_to(b0 - a1), 0) / a1


def fit(kind, groups, train, test):
    """The parameters fitted on the one half of the days, and the log score of each bus of the other."""
    unit = float(np.median(train[:, 2] - train[:, 4]))
    wide = lambda v: (v[:, 3] - v[:, 1]) / (CAP * unit) if kind is of_intervals else 1 / (CAP * unit)
    score = lambda p, v: np.log((1 - BACKGROUND) * np.nan_to_num(kind(p, v, unit)) + BACKGROUND * wide(v))
    best = min((optimize.minimize(lambda p: -score(p, train).sum(), s, method="Nelder-Mead", options={"maxiter": 200 * len(s), "xatol": 2e-3, "fatol": 2e-2}) for s in STARTS[groups]), key=lambda r: r.fun)
    return [(w, unit * float(np.exp(m)), float(s)) for w, m, s in parts(best.x)], score(best.x, test)


def compare(kind, train, test):
    """How much better two lognormals are than one, per bus, and the same in standard errors."""
    with np.errstate(all="ignore"):
        (one, a), (two, b) = (fit(kind, g, train, test) for g in (1, 2))
    gain = b - a
    return {"gain": float(gain.mean()), "errors": float(gain.mean() / max(gain.std() / np.sqrt(len(gain)), 1e-9)), "one": one, "two": two}


def made_up(v, one, rng):
    """Buses with the same reports around the first stop, but a travel time from one lognormal, and reports after that with gaps like the real ones."""
    _, middle, spread = one[0]
    out, a1 = v.copy(), v[:, 0]
    came = rng.uniform(0, a1) + middle * np.exp(spread * rng.standard_normal(len(v)))
    # A gap that holds a given moment is a long one more often than not, as 1 to its length. Taking that back gives the gaps of the clock.
    gaps = rng.choice(a1, (len(v), 60), p=(1 / a1) / (1 / a1).sum())
    reports = np.column_stack([np.zeros(len(v)), a1, a1[:, None] + gaps.cumsum(1)])
    after = (reports < came[:, None]).sum(1).clip(1, reports.shape[1] - 1)
    each = np.arange(len(v))
    out[:, 1], out[:, 3] = reports[each, after - 1], reports[each, after]
    return out


def judge(task):
    info, halves, line_halves = task
    out = {**info, "times": compare(of_times, *halves), "intervals": compare(of_intervals, *halves)}
    rng = np.random.default_rng(info["section"] * 10 + info["state"])
    out["made_up"] = compare(of_intervals, *(made_up(v, out["intervals"]["one"], rng) for v in halves))
    if line_halves:
        out["line"] = compare(of_intervals, *line_halves)
        out["as_many"] = compare(of_intervals, *(rng.permutation(v)[: len(w)] for v, w in zip(halves, line_halves)))
    return out


def same_luck(r, found):
    """On lines with two groups well apart: the share of slow buses, after a slow bus of the same line and after a quick one, at most SOON before."""
    rows = []
    for c in found:
        if "line" not in c or c["line"]["errors"] < SURE or c["line"]["two"][1][1] / c["line"]["two"][0][1] < APART or not 0.1 < c["line"]["two"][1][0] < 0.9:
            continue
        # The limit between the groups: where a bus is as likely to be of the one as of the other.
        t = np.arange(c["line"]["two"][0][1], c["line"]["two"][1][1])
        one, two = (w * np.exp(-((np.log(t / m) / s) ** 2) / 2) / s for w, m, s in c["line"]["two"])
        if not (two > one).any() or two[0] > one[0]:
            continue
        limit = t[np.argmax(two > one)]
        g = r.filter(pl.col("section_id") == c["section"], pl.col("line") == c["line_id"]).sort("day", "moment")
        g = g.with_columns(slow=pl.col("t") > limit).with_columns(last=pl.col("slow").shift(1).over("day"), since=pl.col("moment").diff().over("day"), last_state=pl.col("state").shift(1).over("day"))
        g = g.filter(pl.col("state") == c["state"], pl.col("last_state") == c["state"], pl.col("since") <= SOON)
        rows.append([c["section"], c["state"], *(g.filter(pl.col("last") == v)["slow"].sum() for v in (True, False)), *(g.filter(pl.col("last") == v).height for v in (True, False))])
    v = np.array(rows, float).reshape(-1, 6)
    if len(v) < 2:
        return {"cells": len(v), "after_slow": None, "after_quick": None, "rows": rows}
    slow, quick = v[:, 4], v[:, 5]
    # Sections differ in how many of their buses are slow, so the two shares are compared within each, and weighed by how well it can tell.
    w = np.divide(slow * quick, slow + quick, out=np.zeros(len(v)), where=slow + quick > 0)
    shares = [np.divide(v[:, 2 + i], v[:, 4 + i], out=np.zeros(len(v)), where=v[:, 4 + i] > 0) for i in (0, 1)]
    total = [w @ x / w.sum() for x in shares]
    each = [np.delete(w, i) @ np.delete(shares[0] - shares[1], i) / np.delete(w, i).sum() for i in range(len(v))]
    return {"error": float(np.sqrt((len(v) - 1) / len(v) * ((each - np.mean(each)) ** 2).sum())), "cells": len(v), "sections": len(set(v[:, 0])), "buses": int(v[:, 4:].sum()), "after_slow": float(total[0]), "after_quick": float(total[1]), "rows": rows}


def by_hour(r, section, line):
    """One line on one section: its travel times at each hour of the day."""
    g = r.filter(pl.col("section_id") == section, pl.col("line") == line)
    return [{"hour": f"{h:02d}–{h + 1:02d}", "now": float(v["now"].median()), "times": np.bincount((v["t"].to_numpy() // STEP).astype(int).clip(max=len(TIMES) - 1), minlength=len(TIMES)), "intervals": free_shape(v.select("a1", "b0", "b", "b1", "a").to_numpy().astype(float)), "buses": len(v)}
            for h in range(24) if len(v := g.filter(pl.col("hour") == h)) >= 100]  # fmt: skip


def free_shape(v, rounds=400):
    """The travel times that the intervals show, in steps of 5 seconds, with no family of distributions: fitted by the EM algorithm, smoothed a little."""
    a1, b0, b1 = v[:, [0]], v[:, [1]], v[:, [3]]
    chance = np.clip(np.minimum(b1 - TIMES, a1) - np.maximum(b0 - TIMES, 0), 0, None) / a1
    f = np.full(len(TIMES), 1 / len(TIMES))
    for _ in range(rounds):
        p = chance * f
        f = (p / np.maximum(p.sum(1, keepdims=True), 1e-12)).mean(0)
        f = np.convolve(np.pad(f, 1, mode="edge"), [0.1, 0.8, 0.1], "valid")
        f /= f.sum()
    return f / STEP


def tasks(r, sections):
    rng = np.random.default_rng(0)
    columns = ["a1", "b0", "b", "b1", "a"]
    for (section, state), g in r.filter(pl.col("section_id").is_in(sections)).sort("section_id", "state", "day", "bin", "line", "a1", "b").group_by("section_id", "state", maintain_order=True):
        halves = lambda g: [rng.permutation(g.filter(pl.col("half") == h).select(columns).to_numpy().astype(float))[:MOST] for h in (0, 1)]
        whole = halves(g)
        if min(map(len, whole)) < LEAST:
            continue
        line = g["line"].value_counts(sort=True).sort("count", "line", descending=True)["line"][0]
        one_line = halves(g.filter(pl.col("line") == line))
        several = g["line"].n_unique() > 1 and min(map(len, one_line)) >= LEAST
        yield {"line_id": line, "section": int(section), "state": int(state), "metres": float(g["length_m"].median())}, whole, one_line if several else None


def summary(found):
    out = {}
    of = lambda kind, rows: [c[kind] for c in rows if kind in c]
    with_line = [c for c in found if "line" in c]
    for kind, rows in (("times", found), ("intervals", found), ("made_up", found), ("line", with_line), ("as_many", with_line)):
        e, g = (np.array([c[k] for c in of(kind, rows)]) for k in ("errors", "gain"))
        out[kind] = {"cells": len(e), "better": float((e > SURE).mean()), "worse": float((e < -SURE).mean()), "gain": float(g.mean())}
    for s, name in enumerate(NAMES):
        here = [c for c in found if c["state"] == s]
        if len(here) >= 20:
            out.setdefault("by_state", {})[name] = {"cells": len(here), **{kind: float(np.mean([c[kind]["errors"] > SURE for c in here])) for kind in ("times", "intervals", "made_up")}}
    # Where the intervals show two groups: how far apart, and how many buses are in the smaller one.
    sure = [c["intervals"]["two"] for c in found if c["intervals"]["errors"] > SURE]
    out["seconds_apart"] = np.quantile([b[1] - a[1] for a, b in sure], (0.25, 0.5, 0.75))
    out["smaller_share"] = np.quantile([min(a[0], b[0]) for a, b in sure], (0.25, 0.5, 0.75))
    out["apart_and_share"] = [[b[1] - a[1], b[1] / a[1], b[0]] for a, b in sure]
    # The spread by each way of fitting one lognormal.
    out["spread"] = {k: float(np.median([c[k]["one"][0][2] for c in found])) for k in ("times", "intervals")}
    return out


def busiest_hour(r, section):
    return r.filter(pl.col("section_id") == section)["hour"].value_counts().sort("count", "hour", descending=True)["hour"][0]


def picture(r, section, hour, line=None):
    g = r.filter(pl.col("section_id") == section, pl.col("hour") == hour, pl.lit(True) if line is None else pl.col("line") == line)
    v = g.sample(min(len(g), 6000), seed=1).select("a1", "b0", "b", "b1", "a").to_numpy().astype(float)
    at_stop = g.select((pl.col("b") >= pl.col("b1") - 0.01).alias("there"), "t")
    count = lambda t: np.bincount((t.to_numpy() // STEP).astype(int).clip(max=len(TIMES) - 1), minlength=len(TIMES))
    return {"buses": len(g), "step": STEP, "times": count(g["t"]), "at_stop": count(at_stop.filter("there")["t"]), "elsewhere": count(at_stop.filter(~pl.col("there"))["t"]), "intervals": free_shape(v)}


def widest_line(r, section, hour):
    """Of the largest lines of a section at one hour, the one whose travel times vary most."""
    g = r.filter(pl.col("section_id") == section, pl.col("hour") == hour)
    top = g["line"].value_counts().sort("count", "line", descending=True).head(12)["line"]
    return g.filter(pl.col("line").is_in(top.implode())).group_by("line").agg(pl.col("x").std()).sort("x", "line")["line"][-1]


def main():
    days = ordinary_days()
    known, chosen, busy, (typical, busiest) = sections_to_use([467.043, 735.998])
    write_ends(days, known, [*chosen, typical, busiest])
    r = cells()
    work = list(tasks(r, chosen))
    print(f"{len(chosen)} of {busy} busy sections, {len(work)} cells", flush=True)
    with ProcessPoolExecutor(8, mp_context=get_context("spawn")) as pool:
        found = list(pool.map(judge, work, chunksize=2))
    out = {"sections": len({c["section"] for c in found}), "busy": busy, **summary(found), "cells": [[c["section"], c["state"], *(c[k]["errors"] for k in ("times", "intervals", "made_up")), c["times"]["gain"], c["intervals"]["gain"]] for c in found]}
    out["same_luck"] = same_luck(r, found)
    hours = {k: busiest_hour(r, v) for k, v in (("typical", typical), ("busiest", busiest))}
    line = widest_line(r, busiest, hours["busiest"])
    out["by_hour"] = by_hour(r, busiest, line)
    out["at_stop"] = float(r.filter(pl.col("section_id").is_in(chosen)).select((pl.col("b") >= pl.col("b1") - 0.01).mean()).item())
    out["examples"] = {"typical": picture(r, typical, hours["typical"]), "busiest": picture(r, busiest, hours["busiest"]), "busiest, one line": picture(r, busiest, hours["busiest"], line)}
    out["example_hours"] = hours
    for k in ("times", "intervals", "made_up", "line", "as_many", "by_state", "spread", "seconds_apart", "smaller_share", "at_stop"):
        print(k, out[k])
    print("same_luck", {k: v for k, v in out["same_luck"].items() if k != "rows"})
    save("two_groups", out, __file__, days, LEFT_OUT, cap=CAP, sections_sampled=SAMPLE, least_buses_a_day=BUSY, least_others=OTHERS, least_buses_per_half=LEAST, most_buses_per_half=MOST, longest_gap_s=LONGEST, sure_from_errors=SURE, soon_s=SOON, groups_apart=APART, background=BACKGROUND)


if __name__ == "__main__":
    main()

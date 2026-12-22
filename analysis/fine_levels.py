"""Do the two peaks of figure 2.14 come from half hours that hold more than one level of congestion?

In families.py (2.4) a bus's level of congestion is that of the other buses of its half hour. A road can jam and clear within half an hour, so one level can hold
buses that met a clear road and buses that met a jam, and two lognormals would then fit better than one because of the mix. Here the level of a bus is also taken
from the other buses of the same section and day that started within WINDOWS minutes before or after it (at least NEAR of them, the bus itself left out), cut at
the same levels (stretches.STATES). Only buses that have all the ways of taking the level are used, so that every way has the same buses.
Sections: the two examples of figure 2.14 and MOST more, at random, of those with at least 8 * LEAST buses (as families.py). For each way of taking the level,
section and level with at least LEAST buses on each half of the days, one lognormal and two lognormals are fitted on every other day and judged on the days
between (families.judge), and we count:
  gain       the mean log score per bus that two lognormals gain over one on the judging days
  clearly    the share of the cases whose gain is over families.CLEARLY (two groups plain to see in a histogram)
  better     the share whose gain is over two standard errors
by level and over all, and, for the cases that every way has (same section and level), the gain with the nearby buses minus the gain with the half hour.
The two example sections are kept with their histograms, every way.

LIMIT=16G bash analysis/run.sh fine_levels
"""

from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import families as F
import numpy as np
import polars as pl
import stretches
from departures import CAP, LEFT_OUT, ordinary_days
from provenance import load_result, save
from stretches import STATE_NAMES, STATES

WINDOWS = (15, 5)  # minutes either side of the bus
NEAR, MOST, WORKERS = 2, 200, 6
SHOWN = ("lognormal", "two lognormals", "normal")
Q = (0.1, 0.25, 0.5, 0.75, 0.9)
WAYS = ["half hour", *[f"within {w} min" for w in WINDOWS]]


def judge(task):
    F.FAMILIES = {k: F.FAMILIES[k] for k in SHOWN}  # only what is compared here
    way, train, test, info = task
    c = F.judge((train, test, info))
    two, one = c["families"]["two lognormals"]["score"], c["families"]["lognormal"]["score"]
    return way, {**{k: c[k] for k in ("stretch", "state", "train", "test", "two_errors", "seconds")}, "gain": two - one,
                 "parameters": {n: c["families"][n]["parameters"] for n in SHOWN}}


def buses(days, examples):
    """The buses of the chosen sections with their travel time, half, and level every way."""
    files = stretches.read(1, days, None, ["bin", "t", "metres", "minute", "start_s"])
    often = files.group_by("key").agg(n=pl.len()).filter(pl.col("n") >= 8 * F.LEAST).collect().sort("key")
    others = often.filter(~(pl.col("key") % 2**53).is_in(list(examples)))["key"]
    taken = pl.concat([often.filter((pl.col("key") % 2**53).is_in(list(examples)))["key"], others.sample(min(len(others), MOST), seed=3)])
    r = stretches.prepare(files.filter(pl.col("key").is_in(taken.implode())), len(days)).filter(pl.col("now").is_not_null())
    r = r.select("key", "day", "half", "start_s", "t", "lx", "free", "state").collect().sort("key", "day", "start_s")
    group = r.select(pl.struct("key", "day").rle_id()).to_series().to_numpy().astype(float)
    clock = group * 1e6 + (r["start_s"].to_numpy() - r["start_s"].min())  # one line of time, the groups far apart
    lx, cs = r["lx"].to_numpy(), np.concatenate([[0.0], np.cumsum(r["lx"].to_numpy())])
    out = {"key": r["key"].to_numpy(), "half": r["half"].to_numpy(), "t": r["t"].to_numpy().astype(float), "half hour": r["state"].to_numpy()}
    ok = np.ones(len(lx), bool)
    for w, way in zip(WINDOWS, WAYS[1:]):
        a, b = np.searchsorted(clock, clock - 60 * w), np.searchsorted(clock, clock + 60 * w, side="right")
        n = b - a - 1
        near = np.exp((cs[b] - cs[a] - lx) / np.maximum(n, 1) - r["free"].to_numpy())
        out[way] = np.digitize(near, STATES, right=True)  # as stretches.state_of: (a, b]
        ok &= n >= NEAR
    return {k: v[ok] for k, v in out.items()}, int(ok.sum()), len(ok)


def tasks(b):
    for way in WAYS:
        for key in np.unique(b["key"]):
            here = b["key"] == key
            for level in np.unique(b[way][here]):
                cell = here & (b[way] == level)
                train, test = b["t"][cell & (b["half"] == 0)], b["t"][cell & (b["half"] == 1)]
                if len(train) >= F.LEAST and len(test) >= F.LEAST:
                    yield way, train, test, {"stretch": int(key % 2**53), "hour": int(level), "state": int(level), "metres": 0.0, "now": 0.0}


def main():
    days = ordinary_days()
    stretches.ensure(days)
    ex = load_result("families")["result"]["1"]["examples"]
    examples = {name: v[0]["stretch"] for name, v in ex.items()}
    b, kept, all_buses = buses(days, set(examples.values()))
    work = list(tasks(b))
    with ProcessPoolExecutor(WORKERS, mp_context=get_context("spawn")) as pool:
        cells = list(pool.map(judge, work, chunksize=4))
    over = lambda v: np.quantile(np.array(v, float), Q).tolist() if len(v) else None
    out = {"ways": WAYS, "sections": int(len(np.unique(b["key"]))), "buses": kept, "buses_all": all_buses, "levels": STATE_NAMES, "by_way": {}, "matched": {}}
    for way in WAYS:
        c = [v for w, v in cells if w == way]
        row = {"cases": len(c), "gain": over([v["gain"] for v in c]), "clearly": float(np.mean([v["gain"] > F.CLEARLY for v in c])),
               "better": float(np.mean([v["two_errors"] > 2 for v in c])), "by_level": {}}
        for level, name in enumerate(STATE_NAMES):
            here = [v for v in c if v["state"] == level]
            if len(here) >= 10:
                row["by_level"][name] = {"cases": len(here), "gain": over([v["gain"] for v in here]), "clearly": float(np.mean([v["gain"] > F.CLEARLY for v in here]))}
        out["by_way"][way] = row
    found = {(w, v["stretch"], v["state"]): v for w, v in cells}
    both = [(s, l) for (w, s, l) in found if w == WAYS[0] and all((x, s, l) in found for x in WAYS[1:])]
    out["matched_cases"] = len(both)
    for way in WAYS[1:]:
        d = [found[way, s, l]["gain"] - found[WAYS[0], s, l]["gain"] for s, l in both]
        out["matched"][way] = {"change": over(d), "lower": float(np.mean(np.array(d) < 0)), "clearly_then": float(np.mean([found[WAYS[0], s, l]["gain"] > F.CLEARLY for s, l in both])),
                               "clearly_now": float(np.mean([found[way, s, l]["gain"] > F.CLEARLY for s, l in both]))}
    out["examples"] = {}
    for name, s in examples.items():
        here = b["key"] % 2**53 == s
        out["examples"][name] = {way: {STATE_NAMES[level]: {"times": np.bincount(b["t"][here & (b[way] == level)].astype(int).clip(max=900), minlength=901).tolist(),
                                                             **({"gain": found[way, s, level]["gain"], "parameters": found[way, s, level]["parameters"], "seconds": found[way, s, level]["seconds"]} if (way, s, level) in found else {})}
                                       for level in np.unique(b[way][here])} for way in WAYS}
    print(f"{out['sections']} sections, {kept:,} of {all_buses:,} buses have all the ways (at least {NEAR} other buses within {min(WINDOWS)} min)")
    for way, row in out["by_way"].items():
        print(f"{way:16s} {row['cases']} cases: gain of two lognormals per bus {np.round(row['gain'], 3)}; clearly two groups in {row['clearly']:.0%}, better by 2 errors in {row['better']:.0%}")
        print("    by level, clearly two groups: " + ", ".join(f"{n} {v['clearly']:.0%} ({v['cases']})" for n, v in row["by_level"].items()))
    for way, v in out["matched"].items():
        print(f"same {out['matched_cases']} cases, {way} minus half hour: gain {np.round(v['change'], 3)}, lower in {v['lower']:.0%}; clearly two groups {v['clearly_then']:.0%} -> {v['clearly_now']:.0%}")
    for name, e in out["examples"].items():
        print(f"{name}: " + "; ".join(f"{way}: " + ", ".join(f"{lv} {d.get('gain', float('nan')):.3f}" for lv, d in e[way].items()) for way in WAYS))
    save("fine_levels", out, __file__, days, LEFT_OUT, windows=WINDOWS, near=NEAR, most=MOST, least_buses_per_half=F.LEAST, cap=CAP, two_groups_from=F.CLEARLY)


if __name__ == "__main__":
    main()

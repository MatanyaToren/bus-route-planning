"""What the formula of the last half hour (jam_ahead.py, journal 7.5 and 7.6) has learnt, and what it says on one day.

The formula, fitted by least squares for each section, lead and half of the days on the other half:
  log(time of the bus) = a + b log(mean time of the last 30 minutes) + c log(usual then) + d log(usual of the bus's half hour)
`weights`: a, b, c, d on every section and lead, and the two sums that say how to read them: b + c (0 if only how far the last half hour was from its usual
counts, not its level) and b + c + d (1 if the formula keeps a section's scale, so that a section twice as long gets a prediction twice as long).
A section counts as one that jams if it has at least T.LEAST_CLASS buses seen at a congestion over 2.5 at that lead (the jam group of jam_ahead).
`day`: the three sections of the stretch of figure 2.11 (Aluf Sade Street, after the stop אלוף שדה/כורזין) on DAY: each bus's time, and what was known
DAY_LEADS minutes before it started the section: the formula's value, and the range from the 200 past buses with the nearest value (as jam_ahead does).
`days`: whether DAY was unusual there: on every day, the median time of the buses that started each of those sections between 15:30 and 17:30.
`carry`: how much of a deviation lasts. For each section, lead and half, the buses are put in classes by how much slower than its usual the last 30 minutes
were (seen ÷ usual then, CARRY_EDGES), and in each class we take the mean log of how much slower than its usual the bus was. The formula assumes that the second
is b times the first, the same b for small and large deviations.

uv run python analysis/formula_day.py
"""

from concurrent.futures import ProcessPoolExecutor
from datetime import date
from multiprocessing import get_context

import jam_ahead as J
import numpy as np
import polars as pl
import stretches
import tails_ahead as T
from departures import LEFT_OUT, ordinary_days
from foundations import read_patterns
from provenance import save

LEADS = (0, 10, 30, 60, 90, 120, 180)
DAY, DAY_LEADS = date(2026, 12, 15), (10, 60, 120)
FIRST, LAST = "אלוף שדה/כורזין", "מסוף אלוף שדה"  # the stretch of figure 2.11: three sections from FIRST to LAST
PEAK = range(19, 23)  # the half hours from 15:30 to 17:30 (bin = half hours since 6:00)
CARRY_EDGES = np.log([0.8, 0.9, 1.1, 1.25, 1.5, 2.0, 3.0])  # classes of seen ÷ usual then; below 0.8 and above 3 are classes too
Q, WORKERS = (0.1, 0.25, 0.5, 0.75, 0.9), 6
COLUMNS = ("x", "lx", "half", "bin", "day", "start_s", *(f"{c}{m}" for c in ("a", "m") for m in LEADS))


def stretch():
    """The three sections from FIRST to LAST, in order, and the groups of the cache they are in."""
    p = read_patterns()
    a = p.filter(pl.col("stop_name") == FIRST).select("pattern_id", first="stop_sequence")
    b = p.filter(pl.col("stop_name") == LAST).select("pattern_id", last="stop_sequence")
    pattern = a.join(b, on="pattern_id").filter(pl.col("last") - pl.col("first") == 3).sort("pattern_id").row(0, named=True)
    s = stretches.sections().filter(pl.col("pattern_id") == pattern["pattern_id"], pl.col("from_sequence").is_between(pattern["first"], pattern["first"] + 2)).sort("from_sequence")
    return s["section_id"].to_list(), sorted({c % stretches.BUCKETS for c in s["from_code"]})


def as_dict(t):
    return {c: t[c].to_numpy() for c in COLUMNS}


def weights_of(g, free):
    """a, b, c, d for each lead and half; and whether the section jams at that lead."""
    usual, out = J.usual_of(g), []
    for m in LEADS:
        jams = int(((np.exp(g[f"a{m}"]) / free >= 2.5) & (g[f"m{m}"] >= T.LEAST_BEFORE)).sum()) >= T.LEAST_CLASS
        for h in (0, 1):
            c = J.known(g, m, usual[h])
            _, w = J.fit(np.column_stack([c["seen"], c["then"], c["usual"]]), g["lx"], g["half"] != h)
            out.append((m, h, jams, *w))
    return out


def carry_of(g):
    """For each lead: per class of how much slower than usual the last 30 minutes were, the number of buses, the sum of that log ratio and the sum of how much
    slower than its usual the bus was (log), over both halves; and the fitted b of each half."""
    usual, out = J.usual_of(g), {}
    for m in LEADS:
        n, seen, bus, bs = np.zeros(len(CARRY_EDGES) + 1), np.zeros(len(CARRY_EDGES) + 1), np.zeros(len(CARRY_EDGES) + 1), []
        for h in (0, 1):
            c, judge = J.known(g, m, usual[h]), g["half"] == h
            dev, own = (c["seen"] - c["then"])[judge], (g["lx"] - c["usual"])[judge]
            k = np.searchsorted(CARRY_EDGES, dev)
            n += np.bincount(k, minlength=len(n))
            seen += np.bincount(k, dev, minlength=len(n))
            bus += np.bincount(k, own, minlength=len(n))
            bs.append(J.fit(np.column_stack([c["seen"], c["then"], c["usual"]]), g["lx"], g["half"] != h)[1][1])
        out[m] = (n, seen, bus, bs)
    return out


def piece(args):
    pl.Config.set_engine_affinity("in-memory")
    days, b = args
    r = J.buses(days, b, LEADS)
    weights, carry = [], {}
    for (key,), t in r.group_by("key", maintain_order=True):
        g, free = as_dict(t), float(np.exp(t["free"][0]))
        w = weights_of(g, free)
        weights += [(key, *v) for v in w]
        carry[key] = (carry_of(g), {m: jams for m, _, jams, *_ in w})
    return weights, carry


def day(days, keys, buckets):
    """For each section of the stretch and lead of DAY_LEADS, every bus of DAY: when it started (minute of the day), its time, the formula's value, the
    range of the nearest past buses, the usual of its half hour and the last 30 minutes, all in seconds; and the weights."""
    d = days.index(DAY)
    r = J.buses(days, buckets, LEADS).filter(pl.col("key").is_in(keys))
    out = {}
    for key in keys:
        t = r.filter(pl.col("key") == key)
        g = as_dict(t)
        usual, h = J.usual_of(g), d % 2
        learn, judge = g["half"] != h, g["day"] == d
        minute = ((g["start_s"][judge] + 2 * 3600) % 86400) / 60  # Israel winter time, UTC+2
        found = {"minute": minute.tolist(), "seconds": g["x"][judge].tolist()}
        for m in DAY_LEADS:
            c = J.known(g, m, usual[h])
            index, w = J.fit(np.column_stack([c["seen"], c["then"], c["usual"]]), g["lx"], learn)
            q = T.estimates(index[learn], g["x"][learn], index[judge], T.K)
            found[str(m)] = {"weights": w.tolist(), "formula": np.exp(index[judge]).tolist(), "range": q.tolist(), "usual": np.exp(c["usual"][judge]).tolist(), "seen": np.exp(c["seen"][judge]).tolist()}
        out[str(key)] = found
    return out


def days_of(days, keys, buckets):
    """For each section of the stretch, every day's median time (s) of the buses that started it between 15:30 and 17:30, and how many there were."""
    r = stretches.read(1, days, buckets, ["t", "bin"]).filter(pl.col("key").is_in(keys), pl.col("bin").is_in(list(PEAK))).collect()
    out = {}
    for key in keys:
        t = r.filter(pl.col("key") == key).group_by("day").agg(median=pl.col("t").median(), n=pl.len()).sort("day")
        out[str(key)] = {"date": [str(days[d]) for d in t["day"]], "median": t["median"].to_list(), "n": t["n"].to_list()}
    return out


def carrying(carry, keys):
    """Per lead: in each class, the mean of how much slower than usual the last 30 minutes were and the buses were (both as ratios), as the median over the
    sections with at least 100 buses in that class, among all sections and among those that jam; and the same for each section of the stretch."""
    out = {"all": {}, "jams": {}, "stretch": {}}
    for m in LEADS:
        rows = [(v[0][m], v[1][m]) for v in carry.values()]
        for group in ("all", "jams"):
            use = [c for c, jams in rows if group == "all" or jams]
            n = np.array([c[0] for c in use])
            ok = n >= 100
            seen = np.where(ok, np.array([c[1] for c in use]) / np.maximum(n, 1), np.nan)
            bus = np.where(ok, np.array([c[2] for c in use]) / np.maximum(n, 1), np.nan)
            b = np.array([np.mean(c[3]) for c in use])
            out[group][str(m)] = {"sections": ok.sum(0).tolist(), "seen": np.exp(np.nanmedian(seen, 0)).tolist(), "bus": np.exp(np.nanmedian(bus, 0)).tolist(), "b": np.median(b)}
        for key in keys:
            n, seen, bus, b = carry[key][0][m]
            out["stretch"].setdefault(str(key), {})[str(m)] = {"n": n.tolist(), "seen": np.exp(seen / np.maximum(n, 1)).tolist(), "bus": np.exp(bus / np.maximum(n, 1)).tolist(), "b": float(np.mean(b))}
    return out


def summary(rows):
    w = pl.DataFrame(rows, schema=["key", "lead", "half", "jams", "a", "b", "c", "d"], orient="row").with_columns(bc=pl.col("b") + pl.col("c"), bcd=pl.col("b") + pl.col("c") + pl.col("d"))
    w = w.group_by("key", "lead").agg(pl.col("jams").first(), *(pl.col(c).mean() for c in ("a", "b", "c", "d", "bc", "bcd")))  # the two halves of each section, averaged
    out = {}
    for group, part in (("all", w), ("jams", w.filter("jams"))):
        out[group] = {}
        for m in LEADS:
            lead = part.filter(pl.col("lead") == m)
            out[group][str(m)] = {"sections": lead.height, **{c: np.quantile(lead[c].to_numpy(), Q).tolist() for c in ("a", "b", "c", "d", "bc", "bcd")}}
    return out


def main():
    days = ordinary_days()
    stretches.ensure(days)
    keys, buckets = stretch()
    with ProcessPoolExecutor(WORKERS, mp_context=get_context("spawn")) as pool:
        parts = list(pool.map(piece, [(days, b) for b in stretches.pieces(16)]))
    rows, carry = [r for p in parts for r in p[0]], {k: v for p in parts for k, v in p[1].items()}
    out = {"leads": LEADS, "weights": summary(rows), "day": day(days, keys, buckets), "keys": keys, "date": str(DAY), "day_leads": DAY_LEADS,
           "days": days_of(days, keys, buckets), "carry": carrying(carry, keys), "carry_edges": np.exp(CARRY_EDGES).tolist()}
    for group, by_lead in out["weights"].items():
        print(f"\n{group}: median over sections (quartiles)")
        for m, v in by_lead.items():
            print(f"  lead {m:>3}: {v['sections']:4d} sections  " + "  ".join(f"{c} {v[c][2]:+.2f} ({v[c][1]:+.2f} to {v[c][3]:+.2f})" for c in ("a", "b", "c", "d", "bc", "bcd")))
    for key, found in out["day"].items():
        print(f"\nsection {key}: {len(found['seconds'])} buses on {DAY};", "; ".join(f"lead {m}: a, b, c, d = {np.round(found[str(m)]['weights'], 2)}" for m in DAY_LEADS))
    for key, v in out["days"].items():
        med = np.array(v["median"]) / 60
        here = v["date"].index(str(DAY)) if str(DAY) in v["date"] else None
        print(f"\nsection {key}, median minutes 15:30-17:30 per day: {np.round(np.sort(med), 1)}; {DAY}: {med[here]:.1f}, higher than {np.mean(med < med[here]):.0%} of the days" if here is not None else "")
    for group in ("jams", "all"):
        for m in (10, 60, 120):
            v = out["carry"][group][str(m)]
            print(f"\ncarry, {group}, lead {m} (b {v['b']:.2f}): seen {np.round(v['seen'], 2)} -> bus {np.round(v['bus'], 2)}; sections {v['sections']}")
    for key, by in out["carry"]["stretch"].items():
        for m in (10, 60, 120):
            v = by[str(m)]
            print(f"carry, section {key}, lead {m} (b {v['b']:.2f}): seen {np.round(v['seen'], 2)} -> bus {np.round(v['bus'], 2)}; buses {v['n']}")
    save("formula_day", out, __file__, days, LEFT_OUT, leads=LEADS, day=str(DAY), day_leads=DAY_LEADS, k=T.K)


if __name__ == "__main__":
    main()

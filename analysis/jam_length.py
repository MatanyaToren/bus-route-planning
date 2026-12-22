"""How long does a jam last, and is a jam that has already lasted long likely to go on? Each section by itself.

On each section and day, the buses are put in blocks of BLOCK minutes by the local minute they started the section; a block's congestion is its buses' mean log
time over the section's free road (stretches.prepare), with at least LEAST_BLOCK buses. A stretch of blocks over STAY (the level that 3.4 counts as still
jammed) holds a jam if it passes START: the jam starts at the first block over START and lasts to the end of the stretch, so a jam that builds up slowly counts
from where it passes START. A block without enough buses is stepped over if the gap is at most
GAP minutes; a longer gap, or the last block of the day, cuts the jam, and we know only that it lasted at least that long (censored). A jam seen in n blocks
lasted n * BLOCK minutes in this count; it ended somewhere in its last block.
Per section with at least LEAST_JAMS jams:
  lasting     the share of jams still going after each of TIMES minutes (Kaplan-Meier, which counts a censored jam for as long as it was seen), and the median
  more        (and rise, the same against the section's own chance at the start of a jam) for a jam that has lasted d minutes, the chance that it lasts MORE more minutes: S(d + more) / S(d), where at least LEAST_AT_RISK of the
              section's jams lasted more than d minutes (else unknown for that section)
  weibull     the shape k of a Weibull distribution fitted to the lengths (with censoring): k = 1 if the chance of ending doesn't depend on how long the jam has
              lasted (exponential lengths, which a two-regime Markov filter assumes), under 1 if a long jam is less likely to end, over 1 if more likely
  parts       the same lasting, apart for jams that started in the morning (6-10) and in the afternoon (14-19), on sections with LEAST_PART jams in each
  remaining   if there is a jam now, how long until it ends: every block inside a jam is one moment "now", and the time left is counted from it to the end of
              its jam in the same way (a jam seen in n blocks has n * BLOCK minutes left at its first block and BLOCK at its last; censored if the jam was cut).
              Also apart by the congestion of the block now (LEVELS), on sections with at least LEAST_JAMS moments at that level, and the difference, section
              by section, between the heaviest and the lightest level in the share with more than 30 and 60 minutes left
  exponential the time left if each block of a jam has the same chance p of being its last: (1 - p) ** (t / BLOCK) left after t minutes, with p = the
              ends seen / the blocks counted (the most likely p, with censoring); its mean, BLOCK / p, and how far it is from the measured share, in points
Then the quantiles of each over the sections, and the whole of it for the sections of EXAMPLES (the three sections of 7.6's failing day). As a check that
short jams are not one or two slow buses, `check` repeats it with blocks of at least CHECK_BLOCK buses, and `check_same` gives the first count on the
sections of the check, so that the two are compared on the same sections.

uv run python analysis/jam_length.py
"""

from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import numpy as np
import polars as pl
import stretches
from departures import LEFT_OUT, ordinary_days
from provenance import save
from scipy.optimize import minimize

BLOCK, LEAST_BLOCK, START, STAY, GAP = 10, 2, 2.5, 1.8, 20
LEAST_JAMS, LEAST_PART, LEAST_AT_RISK, CHECK_BLOCK = 20, 10, 10, 4
EXAMPLES = (4300, 4299, 4338)
TIMES = np.arange(0, 301, BLOCK)
LASTED, MORE = (0, 10, 20, 30, 60, 90, 120), (30, 60)
PARTS = {"morning": (6, 10), "afternoon": (14, 19)}
LEVELS = {"1.8–2.5": (STAY, START), "2.5–3.5": (START, 3.5), "over 3.5": (3.5, np.inf)}
Q, WORKERS = (0.1, 0.25, 0.5, 0.75, 0.9), 4


def jams(r, least_block=LEAST_BLOCK):
    """Every jam in `r` (buses with key, day, minute, lx and free): section, day, the hour it started, how many minutes it lasted, whether it was seen
    to end, and the blocks inside it (block number, from its start on) with their congestion."""
    b = r.group_by("key", "day", block=pl.col("minute") // BLOCK).agg(c=(pl.col("lx") - pl.col("free")).mean(), n=pl.len()).filter(pl.col("n") >= least_block)
    b = b.sort("key", "day", "block").collect()
    by = ["key", "day"]
    b = b.with_columns(gap_before=pl.col("block") - pl.col("block").shift(1).over(by), above=pl.col("c") > np.log(STAY))
    b = b.with_columns(gap_after=pl.col("gap_before").shift(-1).over(by), above_after=pl.col("above").shift(-1).over(by))
    joined = lambda gap: gap.is_not_null() & ((gap - 1) * BLOCK <= GAP)
    b = b.with_columns(run=(pl.col("above") & ~(joined(pl.col("gap_before")) & pl.col("above").shift(1).over(by).fill_null(False))).cum_sum().over(by))
    runs = b.filter("above").with_columns(jam=pl.col("c") > np.log(START))
    runs = runs.group_by(*by, "run").agg(
        start=pl.col("block").filter("jam").first(), last=pl.col("block").last(), blocks=pl.col("block"), levels=pl.col("c"),
        ended=(joined(pl.col("gap_after").last()) & ~pl.col("above_after").last().fill_null(True)),
    ).drop_nulls("start")  # fmt: skip
    return runs.select(*by, hour=pl.col("start") * BLOCK / 60, minutes=(pl.col("last") - pl.col("start") + 1) * BLOCK, ended="ended", start="start", last="last",
                       blocks="blocks", levels="levels")


def moments(t):
    """Every block inside a jam of `t` (jams): the minutes left to the end of its jam, whether that end was seen, its congestion and its hour."""
    b = t.select("start", "last", "ended", "blocks", "levels").explode("blocks", "levels").filter(pl.col("blocks") >= pl.col("start"))
    return {"left": ((b["last"] - b["blocks"] + 1) * BLOCK).to_numpy(), "ended": b["ended"].to_numpy(), "c": np.exp(b["levels"].to_numpy()),
            "hour": (b["blocks"] * BLOCK / 60).to_numpy()}


def lasting(minutes, ended, times=TIMES):
    """Kaplan-Meier: the share of jams still going after each of `times` minutes."""
    out, s = np.empty(len(times)), 1.0
    steps = np.unique(minutes[ended])
    for t in steps:
        at_risk = (minutes >= t).sum()
        s *= 1 - ((minutes == t) & ended).sum() / at_risk
        out[times >= t] = s
    out[times < (steps[0] if len(steps) else np.inf)] = 1.0
    return out


def weibull(minutes, ended):
    """The shape and scale of the Weibull distribution under which the lengths are most likely. A length is known only to the block: a jam seen for m minutes
    ended somewhere in the last block, between m - BLOCK and m, or, if it was not seen to end, lasted more than m."""
    x = minutes.astype(float)

    def minus_log_likely(p):
        k, lam = np.exp(p)
        s = lambda t: np.exp(-((t / lam) ** k))
        return -np.sum(np.where(ended, np.log(np.maximum(s(x - BLOCK) - s(x), 1e-300)), -((x / lam) ** k)))

    start = np.array([0.0, np.log(np.median(x))])
    p = minimize(minus_log_likely, start, method="Nelder-Mead", options={"initial_simplex": [start, start + [0.5, 0], start + [0, 0.5]]}).x
    return np.exp(p)


def section(t):
    m, e, hour = t["minutes"].to_numpy(), t["ended"].to_numpy(), t["hour"].to_numpy()
    s = lasting(m, e)
    going = [int((m > d).sum()) for d in LASTED]
    more = {str(k): [s[TIMES == d + k][0] / s[TIMES == d][0] if n >= LEAST_AT_RISK and d + k <= TIMES[-1] else np.nan for d, n in zip(LASTED, going)] for k in MORE}
    parts = {}
    for name, (a, z) in PARTS.items():
        here = (hour >= a) & (hour < z)
        parts[name] = lasting(m[here], e[here]) if here.sum() >= LEAST_PART else None
    now = moments(t)
    left = lasting(now["left"], now["ended"])
    p = now["ended"].sum() / (now["left"] / BLOCK).sum()
    levels = {}
    for name, (a, z) in LEVELS.items():
        here = (now["c"] > a) & (now["c"] <= z)
        levels[name] = lasting(now["left"][here], now["ended"][here]) if here.sum() >= LEAST_JAMS else None
    left_parts = {}
    for name, (a, z) in PARTS.items():
        here = (now["hour"] >= a) & (now["hour"] < z)
        left_parts[name] = lasting(now["left"][here], now["ended"][here]) if here.sum() >= LEAST_JAMS else None
    return {"moments": len(now["left"]), "remaining": left, "remaining_median": float(TIMES[np.argmax(left <= 0.5)]) if (left <= 0.5).any() else np.nan,
            "remaining_levels": levels, "remaining_parts": left_parts, "exp_mean": float(BLOCK / p) if p > 0 else np.nan,
            "exp_off": (left - (1 - p) ** (TIMES / BLOCK)).tolist(),
            "jams": len(m), "ended": float(e.mean()), "lasting": s, "median": float(TIMES[np.argmax(s <= 0.5)]) if (s <= 0.5).any() else np.nan, "more": more, "going": going,
            "weibull": weibull(m, e), "parts": parts}


def piece(args):
    pl.Config.set_engine_affinity("in-memory")
    days, buckets = args
    r = stretches.prepare(stretches.read(1, days, buckets, ["bin", "t", "minute"]), len(days)).select("key", "day", "minute", "lx", "free").collect().lazy()
    found = []
    for least in (LEAST_BLOCK, CHECK_BLOCK):
        j = jams(r, least)
        found.append(([(key, section(t)) for (key,), t in j.group_by("key") if t.height >= LEAST_JAMS], j.height))
    return found


def levels_summary(found):
    """Time left by the congestion now, over the sections with enough moments at each level; and, section by section, the share with more than 30 and 60
    minutes left at the heaviest level minus the lightest."""
    names = list(LEVELS)
    over = lambda v: np.nanquantile(np.array(v, float), Q, axis=0).tolist()
    out = {"remaining_levels": {n: over([m["remaining_levels"][n] for m in found if m["remaining_levels"][n] is not None]) for n in names},
           "remaining_levels_sections": {n: sum(m["remaining_levels"][n] is not None for m in found) for n in names}}
    both = [m for m in found if m["remaining_levels"][names[0]] is not None and m["remaining_levels"][names[-1]] is not None]
    out["remaining_heavy_sections"] = len(both)
    out["remaining_heavy"] = {str(t): over([m["remaining_levels"][names[-1]][t // BLOCK] - m["remaining_levels"][names[0]][t // BLOCK] for m in both]) for t in MORE}
    out["remaining_heavy_positive"] = {str(t): float(np.mean([m["remaining_levels"][names[-1]][t // BLOCK] > m["remaining_levels"][names[0]][t // BLOCK] for m in both])) for t in MORE}
    parted = [m for m in found if all(m["remaining_parts"][n] is not None for n in PARTS)]
    out["remaining_parts_sections"] = len(parted)
    out["remaining_parts"] = {n: over([m["remaining_parts"][n] for m in parted]) for n in PARTS}
    return out


def summary(parts, keys=None):
    """The quantiles over the sections of what `section` measured, from the pieces' lists of (section, measures) and numbers of jams; only the sections in
    `keys`, if given."""
    found = [m for p in parts for key, m in p[0] if keys is None or key in keys]
    both = [m for m in found if all(m["parts"][n] is not None for n in PARTS)]
    over = lambda v: np.nanquantile(np.array(v, float), Q, axis=0).tolist()
    more = {str(k): np.array([m["more"][str(k)] for m in found], float) for k in MORE}
    rise = {k: v - v[:, :1] for k, v in more.items()}  # each section against its own chance at the start of the jam
    return {"sections": len(found), "all_jams": sum(m["jams"] for m in found), "jams": over([m["jams"] for m in found]), "ended": over([m["ended"] for m in found]),
            "lasting": over([m["lasting"] for m in found]), "median": over([m["median"] for m in found]),
            "more": {k: over(v) for k, v in more.items()}, "more_sections": {k: (~np.isnan(v)).sum(axis=0).tolist() for k, v in more.items()},
            "rise": {k: over(v) for k, v in rise.items()}, "rise_positive": {k: (np.nansum(v > 0, axis=0) / np.maximum((~np.isnan(v)).sum(axis=0), 1)).tolist() for k, v in rise.items()},
            "k": over([m["weibull"][0] for m in found]), "k_under_1": float(np.mean([m["weibull"][0] < 1 for m in found])),
            "scale": over([m["weibull"][1] for m in found]),
            "remaining": over([m["remaining"] for m in found]), "remaining_median": over([m["remaining_median"] for m in found]),
            "moments": over([m["moments"] for m in found]), **levels_summary(found),
            "exp_mean": over([m["exp_mean"] for m in found]), "exp_off": over([m["exp_off"] for m in found]),
            "exp_off_abs": over([np.abs(m["exp_off"]) for m in found]), "parts_sections": len(both), "parts": {n: over([m["parts"][n] for m in both]) for n in PARTS}}


def plain(m):
    """One section's measures, as saved."""
    listed = lambda d: {n: None if v is None else v.tolist() for n, v in d.items()}
    return {**m, "remaining": m["remaining"].tolist(), "remaining_levels": listed(m["remaining_levels"]), "remaining_parts": listed(m["remaining_parts"]),
            "lasting": m["lasting"].tolist(), "weibull": m["weibull"].tolist(), "parts": {n: None if v is None else v.tolist() for n, v in m["parts"].items()}}


def main():
    days = ordinary_days()
    stretches.ensure(days)
    with ProcessPoolExecutor(WORKERS, mp_context=get_context("spawn")) as pool:
        parts = list(pool.map(piece, [(days, b) for b in stretches.pieces(16)]))
    checked = {key for p in parts for key, _ in p[1][0]}
    out = {"times": TIMES.tolist(), "lasted": LASTED, "more_minutes": MORE, **summary([p[0] for p in parts]), "check": summary([p[1] for p in parts]),
           "check_same": summary([p[0] for p in parts], checked),
           "examples": {str(key): plain(m) for p in parts for key, m in p[0][0] if key in EXAMPLES}, "examples_order": EXAMPLES}
    for name, o in (("blocks of 2 buses or more", out), (f"check, blocks of {CHECK_BLOCK} buses or more", out["check"]), ("blocks of 2 buses or more, on the check's sections", out["check_same"])):
        print(f"{name}: {o['sections']:,} sections with at least {LEAST_JAMS} jams, {o['all_jams']:,} jams in all; jams per section {np.round(o['jams'], 0)}; seen to end {np.round(o['ended'], 2)}")
        print(f"  median length (min) over sections {np.round(o['median'], 0)}")
        print(f"  share still going at {TIMES[[1, 3, 6, 9, 12, 18]].tolist()} min: {np.round(np.array(o['lasting'])[2, [1, 3, 6, 9, 12, 18]], 2)}")
        for k in MORE:
            q = np.round(np.array(o["more"][str(k)]), 2)
            print(f"  chance of {k} more minutes after lasting {list(LASTED)}: median {q[2]} (quartiles {q[1]} to {q[3]}), sections {o['more_sections'][str(k)]}")
            r = np.round(np.array(o["rise"][str(k)]), 2)
            print(f"    the same section against its start: median {r[2]} (quartiles {r[1]} to {r[3]}), higher on {np.round(o['rise_positive'][str(k)], 2)}")
        print(f"  Weibull shape k {np.round(o['k'], 2)}, under 1 on {o['k_under_1']:.0%} of the sections; scale (min) {np.round(o['scale'], 0)}")
        for n in PARTS:
            print(f"  {n} ({o['parts_sections']} sections): still going at 30, 60, 120 min {np.round(np.array(o['parts'][n])[2, [3, 6, 12]], 2)}")
        q = np.array(o["remaining"])
        print(f"  if jammed now ({np.round(o['moments'], 0)} moments a section): median time left {np.round(o['remaining_median'], 0)} min; more than 10, 30, 60, 120 min left: median {np.round(q[2, [1, 3, 6, 12]], 2)}, quartiles {np.round(q[1, [1, 3, 6, 12]], 2)} to {np.round(q[3, [1, 3, 6, 12]], 2)}")
        e, a = np.array(o["exp_off"]), np.array(o["exp_off_abs"])
        print(f"    exponential: mean time left {np.round(o['exp_mean'], 0)} min; measured minus exponential at 10, 30, 60, 120 min: median {np.round(e[2, [1, 3, 6, 12]], 2)}, quartiles {np.round(e[1, [1, 3, 6, 12]], 2)} to {np.round(e[3, [1, 3, 6, 12]], 2)}; size of the gap, 90% of sections under {np.round(a[4, [1, 3, 6, 12]], 2)}")
        for n in LEVELS:
            q = np.array(o["remaining_levels"][n])
            print(f"    now {n} ({o['remaining_levels_sections'][n]} sections): more than 10, 30, 60, 120 min left {np.round(q[2, [1, 3, 6, 12]], 2)}")
        print(f"    heaviest minus lightest, same section ({o['remaining_heavy_sections']}): more than 30 min {np.round(o['remaining_heavy']['30'], 2)}, higher on {o['remaining_heavy_positive']['30']:.0%}; more than 60 min {np.round(o['remaining_heavy']['60'], 2)}, higher on {o['remaining_heavy_positive']['60']:.0%}")
        for n in PARTS:
            print(f"    now in the {n} ({o['remaining_parts_sections']} sections): more than 30, 60, 120 min left {np.round(np.array(o['remaining_parts'][n])[2, [3, 6, 12]], 2)}")
    for key, m in out["examples"].items():
        print(f"section {key}: if jammed now, more than 30/60/120 min left {np.round(np.array(m['remaining'])[[3, 6, 12]], 2)}, by level {({n: None if v is None else np.round(np.array(v)[[3, 6]], 2).tolist() for n, v in m['remaining_levels'].items()})}")
        print(f"section {key}: {m['jams']} jams, median {m['median']} min, still going at 30/60/120 {np.round(np.array(m['lasting'])[[3, 6, 12]], 2)}, 30 more after {list(LASTED)}: {np.round(m['more']['30'], 2)}, k {m['weibull'][0]:.2f}")
    save("jam_length", out, __file__, days, LEFT_OUT, block=BLOCK, least_block=LEAST_BLOCK, start=START, stay=STAY, gap=GAP, least_jams=LEAST_JAMS, least_part=LEAST_PART,
         least_at_risk=LEAST_AT_RISK, check_block=CHECK_BLOCK)


if __name__ == "__main__":
    main()

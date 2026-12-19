"""Does the luck of a single bus depend on how congested the road is at that moment?

Luck is measured by two buses that follow each other on a section 2 to 10 minutes apart: half of their squared difference. How congested
the road is now comes from the other buses of that half hour, never from the two. Sections differ in how erratic they are, and the
erratic ones could be the congested ones, so each section is also compared with its own average over all its states ("own": 1 means the
same spread as that section usually has).

Travel times come from departures.load (the stretch cache), each relative to the section's median and cut at CAP times it. "Times slower
than a free road" uses the free road of departures.usual, the one all analyses share: the 10th percentile of the section's usual levels
over the half hours of the day. The congestion now is this script's own: the mean of the others of the half hour, leaving out both buses
of the pair (at least OTHERS of them), in its own classes NOW.

uv run python analysis/luck.py
"""

import numpy as np
import polars as pl
from departures import CAP, CLIP, LEFT_OUT, VARIANT, load, ordinary_days, rides_of, usual
from provenance import save
from stretches import jackknife


GAPS = (2, 10)  # minutes between the two buses
OTHERS = 4  # buses that tell the state
NOW = np.array([0.9, 1.1, 1.25, 1.5, 1.8, 2.2, 3.0])
TODAY = np.array([-0.2, -0.1, 0.1, 0.2, 0.4])
GRID = np.linspace(-2.5, 2.5, 1001)


def names(edges, sign=""):
    f = lambda v: f"{v:{sign}.2f}"
    return [f"under {f(edges[0])}", *(f"{f(a)} to {f(b)}" for a, b in zip(edges[:-1], edges[1:])), f"over {f(edges[-1])}"]


def main():
    days = ordinary_days()
    data = load(days)
    n_s, n_d = len(data.sections), len(days)
    level, above = usual(data)
    free = np.nanmin(level - above, axis=1)
    index = data.sections.select(pl.col("section_id").cast(pl.Int32), "s", c="median")
    found = []
    for k, d in enumerate(days):
        r = rides_of(d).with_columns(pl.col("section_id").cast(pl.Int32)).join(index, on="section_id").select("s", "bin", "minute", x=(pl.col("x") - pl.col("c")).clip(-CLIP, CLIP))
        r = r.sort("s", "minute").with_columns(sum=pl.col("x").sum().over("s", "bin"), n=pl.len().over("s", "bin"), x2=pl.col("x").shift(-1).over("s", "bin"), gap=(pl.col("minute").shift(-1) - pl.col("minute")).over("s", "bin"))
        r = r.filter(pl.col("gap").is_between(*GAPS), pl.col("n") >= OTHERS + 2).with_columns(others=(pl.col("sum") - pl.col("x") - pl.col("x2")) / (pl.col("n") - 2), day=pl.lit(k))
        found.append(r.select("s", "bin", "day", "x", "x2", "others", "n"))
    t = pl.concat(found)
    s, b, x, x2, others, day = (t[c].to_numpy() for c in ("s", "bin", "x", "x2", "others", "day"))
    now, is_usual = np.exp(others - free[s]), np.exp(above[s, b])
    today = others - level[s, b]
    log_var, plain_var = (x - x2) ** 2 / 2, (np.exp(x - free[s]) - np.exp(x2 - free[s])) ** 2 / 2
    good = np.isfinite(now) & np.isfinite(is_usual)
    s, x, x2, others, day, now, is_usual, today, log_var, plain_var = (v[good] for v in (s, x, x2, others, day, now, is_usual, today, log_var, plain_var))
    own = np.bincount(s, log_var, n_s) / np.maximum(np.bincount(s, minlength=n_s), 1)
    expected = own[s]
    print(f"\n{n_d} days, {len(s):,} pairs of buses")

    def line(ok):
        by_day = [np.bincount(day[ok], v[ok], n_d) for v in (np.ones(len(s)), log_var, plain_var, expected)]
        drop = [np.concatenate([[v.sum()], v.sum() - v]) for v in by_day]
        ratio = np.sqrt(drop[1] / drop[3])
        error = jackknife(ratio[1:])
        off = np.concatenate([x[ok] - others[ok], x2[ok] - others[ok]])  # includes the uncertainty of the others' mean
        q = np.quantile(off, (0.05, 0.5, 0.95))
        return {"pairs": int(ok.sum()), "log": float(np.sqrt(drop[1][0] / drop[0][0])), "times_free": float(np.sqrt(drop[2][0] / drop[0][0])), "own": float(ratio[0]), "own_error": float(error), "low": float(q[0] - q[1]), "high": float(q[2] - q[1])}

    result = {"pairs": len(s)}

    def table(title, key, groups):
        print(f"\n{title}\n  {'':34s} {'pairs':>10s}  {'log':>5s}  {'× free time':>11s}  {'against own':>12s}   5% and 95% around the middle")
        result[key] = {}
        for name, ok in groups:
            if ok.sum() < 3000:
                continue
            r = result[key][name] = line(ok)
            print(f"  {name:34s} {r['pairs']:10,d}  {r['log']:5.2f}  {r['times_free']:11.2f}  {r['own']:5.2f} ±{r['own_error']:.2f}   {r['low']:+.2f} {r['high']:+.2f}", flush=True)

    part, dev = np.digitize(now, NOW), np.digitize(today, TODAY)
    table("By congestion now (times slower than a free road)", "now", [(n, part == i) for i, n in enumerate(names(NOW))])
    kind = np.digitize(is_usual, [1.25, 1.5])
    for c, where in enumerate(("usually clear", "in between", "usually congested")):
        table(f"{where}: by departure from the usual now", where, [(n, (kind == c) & (dev == i)) for i, n in enumerate(names(TODAY, "+"))])
    table("Congestion now 1.5 to 2.2, by what is usual there", "same_now", [(w, (kind == c) & (now >= 1.5) & (now < 2.2)) for c, w in enumerate(("usually clear", "in between", "usually congested"))])

    # The section's own change from clear to congested, for sections seen often enough in both.
    clear, jam = now < 1.25, now >= 1.8
    nc, nj = (np.bincount(s[v], minlength=n_s) for v in (clear, jam))
    both = (nc >= 200) & (nj >= 200)
    change = np.sqrt((np.bincount(s[jam], log_var[jam], n_s)[both] / nj[both]) / (np.bincount(s[clear], log_var[clear], n_s)[both] / nc[both]))
    print(f"\n{both.sum()} sections seen both clear (under 1.25) and jammed (over 1.8). Luck when jammed over luck when clear, 10/25/50/75/90% of the sections: " + " ".join(f"{v:.2f}" for v in np.quantile(change, (0.1, 0.25, 0.5, 0.75, 0.9))))
    result["change"] = change.tolist()
    save(f"luck{VARIANT}", result, __file__, days, LEFT_OUT, cap=CAP, minutes_apart=GAPS, least_others=OTHERS)


if __name__ == "__main__":
    main()

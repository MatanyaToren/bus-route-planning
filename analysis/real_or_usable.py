"""Lines and half hours at the same level of congestion: do they really differ, and can a forecast use it?

2.5 found that, at a known level, the line and the half hour of the day hardly improve a forecast on days it did not see. 2.9 found that
they do differ, more in a jam. Both can be true: a difference can be real and still be too small to estimate from the buses we have.
Here both are measured on the same sections, levels and buses, in seconds, for one section:

  true spread     how much the true averages of the groups (lines, or half hours of the day) differ: the covariance of their deviations
                  from the level's average on the two halves of the days (odd and even), so that chance does not count
  noise           how far off a group's average is from its own buses alone, by chance: the root of the mean of (variance within the
                  group / its number of buses), on one half of the days
  spread of buses how much single buses differ at that level (standard deviation)
  gain            on the other half of the days, how much the mean squared error falls when each bus gets its group's average instead of
                  the level's average, as a share of the variance and in seconds (the root of the fall)
If the groups' averages are learnt with noise, the gain should be about the true spread squared less the noise squared.
Each bus gets the level of its half hour from its other buses (stretches.prepare), through tails.buses. A group counts with at least LEAST buses on each half of
the days; a section and level with at least GROUPS such groups.

uv run python analysis/real_or_usable.py        (reads the stretches of stretches.py)
"""

import numpy as np
import polars as pl
import stretches
from departures import CAP, LEFT_OUT, ordinary_days
from provenance import save
from stretches import LEAST_IN, STATE_NAMES, signed_root
from tails import PIECES, buses

LEAST, GROUPS = 20, 3
Q = (0.1, 0.25, 0.5, 0.75, 0.9)


def measure(r, by):
    """Per section and level: true spread, noise, spread of buses and held-out gain of the groups `by`."""
    s = r.filter(pl.col("state").is_not_null())
    g = s.group_by("key", "state", by, "half").agg(n=pl.len(), m=pl.col("x").mean(), v=pl.col("x").var())
    lv = s.group_by("key", "state", "half").agg(m_all=pl.col("x").mean(), v_all=pl.col("x").var(), n_all=pl.len())
    g = g.join(lv, on=["key", "state", "half"]).with_columns(d=pl.col("m") - pl.col("m_all"))
    ok = g.filter(pl.col("n") >= LEAST).group_by("key", "state", by).agg(pl.len().alias("halves")).filter(pl.col("halves") == 2).drop("halves")
    g = g.join(ok, on=["key", "state", by])
    a, b = (g.filter(pl.col("half") == h).drop("half") for h in (0, 1))
    both = a.join(b, on=["key", "state", by], suffix="_b")
    out = both.group_by("key", "state").agg(
        groups=pl.len(), true=(pl.col("d") * pl.col("d_b")).mean(), noise=((pl.col("v") / pl.col("n") + pl.col("v_b") / pl.col("n_b")) / 2).mean(),
        buses=((pl.col("v_all") + pl.col("v_all_b")) / 2).first(),
    ).filter(pl.col("groups") >= GROUPS)
    # Held out: each bus of half h gets its group's average from the other half, or the level's; the squared errors are compared.
    gains = []
    for h in (0, 1):
        learn = g.filter(pl.col("half") != h).select("key", "state", by, m_learn="m", m_all_learn="m_all")
        judge = s.filter(pl.col("half") == h).join(learn, on=["key", "state", by])
        gains.append(judge.group_by("key", "state").agg(n=pl.len(), level=((pl.col("x") - pl.col("m_all_learn")) ** 2).sum(), group=((pl.col("x") - pl.col("m_learn")) ** 2).sum()))
    held = pl.concat(gains).group_by("key", "state").agg(pl.col("n", "level", "group").sum())
    held = held.with_columns(gain=(pl.col("level") - pl.col("group")) / pl.col("n"), share=1 - pl.col("group") / pl.col("level"))
    return out.join(held.select("key", "state", "gain", "share"), on=["key", "state"])


def main():
    days = ordinary_days()
    stretches.ensure(days)
    out: dict = {"levels": STATE_NAMES}
    for by, name in (("line", "lines"), ("bin", "half hours")):
        v = pl.concat([measure(buses(1, days, b), by) for b in stretches.pieces(PIECES)])
        rows = {}
        for s, level in enumerate(STATE_NAMES):
            here = v.filter(pl.col("state") == s)
            if len(here) < 20:
                continue
            true, noise, spread, gain, share = (here[c].to_numpy() for c in ("true", "noise", "buses", "gain", "share"))
            rows[level] = {"sections": len(here), "true_s": np.quantile(signed_root(true), Q), "noise_s": np.quantile(np.sqrt(noise), Q), "buses_s": np.quantile(np.sqrt(spread), Q),
                           "gain_s": np.quantile(signed_root(gain), Q), "share": np.quantile(share, Q), "expected_s": np.quantile(signed_root(true - noise), Q),
                           "true_share": np.quantile(true / spread, Q), "helps": float(np.mean(gain > 0)), "true_over_noise": float(np.mean(true > noise))}  # fmt: skip
            q = rows[level]
            print(f"{name:10s} at {level:9s} ({q['sections']:4d} sections): true spread {q['true_s'][2]:5.1f} s, noise of a group's average {q['noise_s'][2]:5.1f} s, buses differ by {q['buses_s'][2]:5.1f} s; "
                  f"held-out gain {q['gain_s'][2]:+6.1f} s ({q['share'][2]:+.1%}), expected {q['expected_s'][2]:+6.1f} s; true spread over the noise on {q['true_over_noise']:.0%} of the sections, helps on {q['helps']:.0%}", flush=True)  # fmt: skip
        out[name] = rows
    save("real_or_usable", out, __file__, days, LEFT_OUT, cap=CAP, least_buses_per_half=LEAST, least_groups=GROUPS, least_in_half_hour=LEAST_IN)


if __name__ == "__main__":
    main()

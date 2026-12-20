"""How much of what chapter 4 says about jams shared by neighbours is set by how few buses tell a section's congestion?

next_section.py reads the congestion of a section in a half hour from one of two groups of buses, at least LEAST_SIDE of them. One bus
scatters a lot around the road, and roads at 1.5 are many times more common than roads over 2.5, so some half hours counted as "the first
section over 2.5" are not heavy jams at all, and then the next one is seldom jammed. Here the same measurement is made with more buses in
each group (LEASTS), each against the fewest on the same pairs of sections (those that can be measured with the more buses). Since
those pairs seldom have as few buses, the cleanest test draws only LEASTS[0] buses at random from each group of the same half hours
that have LEASTS[1] ("taken"): only the number of buses that set the congestion changes. And it
is made in both directions: the section further along the line, as in chapter 4, and the section before.
Per pair, direction and number of buses: how often the other section is over 1.8 when the first is over 2.5, and when it is at 1.1 to 1.25
(next_section.at_levels: at least LEAST half hours on LEAST_DAYS days). Then also, with the fewest buses, against how many buses the pair
typically has per half hour.

uv run python analysis/neighbour_noise.py        (reads the stretches of stretches.py)
"""

import numpy as np
import polars as pl
import stretches
from departures import CAP, LEFT_OUT, ordinary_days
from next_section import LEAST, LEAST_DAYS, PAIR, Q, at_levels, half_hours, pairs_of, together
from provenance import save
from stretches import STATE_NAMES

LEASTS = (3, 6, 10)  # buses in each group at least
HEAVY, CLEAR = STATE_NAMES.index("over 2.5"), STATE_NAMES.index("1.1–1.25")


def main():
    days = ordinary_days()
    stretches.ensure(days)
    found = {}
    for least in LEASTS:
        cells = half_hours(days, least)
        if least == LEASTS[0]:
            pairs = pairs_of(days, cells)[1]
            buses = cells.group_by("key").agg(buses=pl.col("n").median())
        for direction, p in (("next", pairs), ("before", pairs.select(a="b", b="a"))):
            g = at_levels(together(cells, p)).filter(pl.col("first").is_in([HEAVY, CLEAR]))
            found[least, direction] = g.pivot("first", index=PAIR, values="over18").rename({str(HEAVY): "heavy", str(CLEAR): "clear"})
        print(least, {d: found[least, d].drop_nulls().height for d in ("next", "before")})
    # the same half hours as with the most-but-one buses, but each group's congestion set by only the fewest buses, drawn at random
    cells = half_hours(days, LEASTS[1], take=LEASTS[0])
    for direction, p in (("next", pairs), ("before", pairs.select(a="b", b="a"))):
        g = at_levels(together(cells, p)).filter(pl.col("first").is_in([HEAVY, CLEAR]))
        found["taken", direction] = g.pivot("first", index=PAIR, values="over18").rename({str(HEAVY): "heavy", str(CLEAR): "clear"})
    out = {"leasts": LEASTS, "directions": {}}
    for direction in ("next", "before"):
        w = out["directions"][direction] = {"by_least": {}}
        for least in LEASTS[1:]:
            same = found[least, direction].drop_nulls().select(PAIR)  # the pairs that can be measured with this many buses
            if least == LEASTS[1]:
                same = same.join(found["taken", direction].drop_nulls(), on=PAIR).select(PAIR)
            for k in (LEASTS[0], least) + (("taken",) if least == LEASTS[1] else ()):
                v = same.join(found[k, direction], on=PAIR)
                w["by_least"][f"{least}/{k}"] = {"pairs": same.height, "heavy": np.quantile(v["heavy"], Q), "clear": np.quantile(v["clear"], Q)}
                print(direction, f"pairs measurable with {least}, measured with {k}:", same.height, "pairs: over 1.8 after over 2.5", np.round(w["by_least"][f"{least}/{k}"]["heavy"], 2), "after 1.1-1.25", np.round(w["by_least"][f"{least}/{k}"]["clear"], 3))
        # with the fewest buses, on all pairs: by how many buses a half hour typically has on the less busy of the two sections
        v = found[LEASTS[0], direction].drop_nulls("heavy").join(buses.rename({"key": "a"}), on="a").join(buses.rename({"key": "b", "buses": "buses_b"}), on="b")
        v = v.with_columns(fewer=pl.min_horizontal("buses", "buses_b"))
        v = v.with_columns(third=pl.col("fewer").qcut(3, labels=["0", "1", "2"], allow_duplicates=True))
        w["by_buses"] = [{"buses": [float(u["fewer"].min()), float(u["fewer"].max())], "pairs": u.height, "heavy": np.quantile(u["heavy"], Q)} for _, u in sorted(v.partition_by("third", as_dict=True).items())]
        w["all_pairs"] = v.height
        print(direction, "by buses per group", [(x["buses"], x["pairs"], np.round(x["heavy"][2], 2)) for x in w["by_buses"]])
    # both directions on the same pairs, with the fewest buses
    both = found[LEASTS[0], "next"].drop_nulls("heavy").join(found[LEASTS[0], "before"].drop_nulls("heavy").select(a="b", b="a", before="heavy"), on=PAIR)
    out["both_ways"] = {"pairs": both.height, "next": np.quantile(both["heavy"], Q), "before": np.quantile(both["before"], Q), "before_more": float((both["before"] > both["heavy"]).mean())}
    print("both ways", {k: np.round(x, 2) for k, x in out["both_ways"].items()})
    save("neighbour_noise", out, __file__, days, LEFT_OUT, cap=CAP, leasts=list(LEASTS), least_half_hours=LEAST, least_days=LEAST_DAYS)


if __name__ == "__main__":
    main()

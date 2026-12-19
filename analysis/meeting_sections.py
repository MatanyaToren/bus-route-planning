"""When a section is jammed, is a section close to it jammed too, also when no line drives both? Each pair by itself.

The pairs are those of roads_that_meet.py: two sections near each other, sorted by how their roads meet (KINDS), with middles APART
metres from each other, so that distance does not decide. Measured as in next_section.py: the half hours of all days in which the
first section has the same congestion are put together, and we look at the other section in the same half hours, seen by other buses.
For sections on the same line also by the share of buses that drive both. Where one follows the other, the first is the one behind;
for the other kinds the order says nothing, so each pair is measured both ways.

uv run python analysis/meeting_sections.py        (reads the stretches of stretches.py)
"""

import numpy as np
import polars as pl
import stretches
from departures import CAP, LEFT_OUT, Days, ordinary_days
from next_section import CHUNK, LEAST, LEAST_DAYS, LEAST_SIDE, PAIR, at_levels, half_hours, per_level, section_list, together
from provenance import save
from roads_that_meet import KINDS, buses_in_common, meetings
from stretches import STATES, STATE_NAMES

APART, MOST = (200, 400), 8000
COMMON = ((0, 0.25), (0.25, 0.5), (0.5, 0.75), (0.75, 0.95), (0.95, 1.01))
COLUMNS = ["p50", "over18", "over25"]


def main():
    days = ordinary_days()
    stretches.ensure(days)
    cells = half_hours(days)
    s = section_list(cells)
    data, ids = Days(days, s, None, None, stretches.patterns(), stretches.sections()), s["section_id"].to_numpy().astype(np.uint64)
    met = meetings(data).filter(pl.col("apart_m").is_between(*APART))
    out = {"levels": STATE_NAMES, "kinds": {}, "in_common": []}
    for k, name in enumerate(KINDS):
        t = met.filter(pl.col("kind") == k)
        t = t.sample(min(t.height, MOST), seed=0)
        pairs = pl.DataFrame({"a": ids[t["a"]], "b": ids[t["b"]]})
        if k > 1:  # the order says nothing: both ways
            pairs = pl.concat([pairs, pairs.select(a="b", b="a")])
        pairs = pairs.unique(PAIR, keep="first", maintain_order=True)
        v = pl.concat([at_levels(together(cells, pairs[i : i + CHUNK])) for i in range(0, pairs.height, CHUNK)])
        row = out["kinds"][name] = {"pairs": v.select(PAIR).n_unique(), "levels": per_level(v, COLUMNS)}
        print(f"{name:16s} {row['pairs']:5d} pairs; other over 1.8 when the first is: " + "; ".join(f"{level} {w['over18'][2]:.0%} ({w['over18'][1]:.0%} to {w['over18'][3]:.0%}, {w['pairs']})" for level, w in row["levels"].items()))
        if k:
            continue
        share = pl.DataFrame({"a": ids[t["a"]], "b": ids[t["b"]], "share": buses_in_common(data, t["a"].to_numpy(), t["b"].to_numpy())}).unique(PAIR, keep="first")
        v = v.join(share, on=PAIR)
        for low, high in COMMON:
            here = v.filter(pl.col("share") >= low, pl.col("share") < high)
            row = {"low": low, "high": high, "pairs": here.select(PAIR).n_unique(), "levels": per_level(here, COLUMNS)}
            out["in_common"].append(row)
            print(f"    {low:.0%} to {min(high, 1):.0%} of the buses drive both, {row['pairs']} pairs: " + "; ".join(f"{level} {w['over18'][2]:.0%} ({w['over18'][1]:.0%} to {w['over18'][3]:.0%}, {w['pairs']})" for level, w in row["levels"].items()))
    save("meeting_sections", out, __file__, days, LEFT_OUT, cap=CAP, least_buses=LEAST_SIDE, least_half_hours=LEAST, least_days=LEAST_DAYS, apart_m=APART, most_pairs=MOST, states=STATES)


if __name__ == "__main__":
    main()

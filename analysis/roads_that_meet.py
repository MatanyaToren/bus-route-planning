"""Is a section linked to the sections its road meets, when no line drives both?

Every two sections near each other are sorted by how their roads meet:
  the same line      one follows the other on some line
  follows            one starts where the other ends, but no line drives both
  ends together      both lead to the same place, by different roads
  starts together    both leave the same place, by different roads
  crosses            the roads touch or cross somewhere else
  other side         the same street in the two directions
  partly one road    they share over a tenth of the shorter one: linked by definition, so kept apart
  near               the roads do not touch
Only the first may share a line. "Same place" is within 50 m.

uv run python analysis/roads_that_meet.py
"""

import sys

import numpy as np
import polars as pl
from bends import Cells, examples, measure, prepare, say, summary, with_stops
from departures import CAP, LEFT_OUT, along_a_line, load, ordinary_days
from neighbours import Half, both_halves, corr, text
from provenance import save
from scipy.spatial import cKDTree

from transit.config import DATA_DIR
from transit.route import to_metres
from transit.schemas import Ride, RoutePoint, Section
from transit.sections import section_roads
from transit.store import ROADS_PATH, read_day, read_table

STEP_M, ON_ROAD_M, SAME_PLACE_M = 10, 15, 50
MOST = 8000  # pairs of one kind, to fit in memory
KINDS = ["the same line", "follows", "ends together", "starts together", "crosses", "other side", "partly one road", "near"]


def roads_of(data):
    """Points every 10 m along each section, with the direction of driving."""
    lines = section_roads(Section.validate(data.on_patterns), read_table(RoutePoint, ROADS_PATH)).join(data.sections.select("section_id", "s"), on="section_id").sort("s", "point")
    points, ahead, owner = [], [], []
    for (s,), g in lines.group_by("s", maintain_order=True):
        corners = to_metres(g["lat"].to_numpy(), g["lon"].to_numpy())
        along = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(corners, axis=0).T))])
        at = np.arange(0, along[-1] + STEP_M / 2, STEP_M)
        p = np.column_stack([np.interp(at, along, corners[:, k]) for k in (0, 1)])
        d = np.gradient(p, axis=0) if len(p) > 1 else np.zeros_like(p)
        points.append(p), ahead.append(d / np.maximum(np.hypot(*d.T), 1e-9)[:, None]), owner.append(np.full(len(p), s))
    return np.vstack(points), np.vstack(ahead), np.concatenate(owner).astype(int)


def meetings(data, within_m=700):
    """Every pair whose middles are within this distance, with how the roads meet. a is the earlier one for 'follows' and 'the same line'."""
    points, ahead, owner = roads_of(data)
    n = len(data.sections)
    size = np.bincount(owner, minlength=n)
    first = np.searchsorted(owner, np.arange(n))
    start, end, middle = points[first], points[first + size - 1], points[first + size // 2]
    near = cKDTree(middle).query_pairs(within_m, output_type="ndarray")
    a, b = np.concatenate([near, near[:, ::-1]]).T  # both orders, so that each may be the one that follows
    # How much of a's road lies on b's, in the same direction and in the opposite one, and whether they touch at all.
    tree = cKDTree(points)
    key = lambda i, j: i.astype(np.int64) * n + j
    shared, against, touch = (set() for _ in range(3))
    close = tree.query_pairs(ON_ROAD_M, output_type="ndarray")
    i, j = np.concatenate([close, close[:, ::-1]]).T
    other = owner[i] != owner[j]
    i, j = i[other], j[other]
    cos = (ahead[i] * ahead[j]).sum(1)
    count = lambda ok: np.unique(np.column_stack([i[ok], owner[j[ok]]]), axis=0)
    amount = {}
    for name, ok in (("shared", cos > 0.7), ("against", cos < -0.7), ("touch", np.ones(len(i), bool))):
        u = count(ok)
        keys, m = np.unique(key(owner[u[:, 0]], u[:, 1]), return_counts=True)
        at = np.searchsorted(keys, key(a, b)).clip(max=len(keys) - 1)
        amount[name] = np.where(keys[at] == key(a, b), m[at], 0)
    back = lambda v: np.concatenate([v[len(near) :], v[: len(near)]])  # the same for b on a
    share = {k: np.maximum(v / size[a], back(v) / size[b]) for k, v in amount.items()}
    gap = lambda p, q: np.hypot(*(p - q).T)
    drives = {}
    for s, p in data.on_patterns.join(data.sections.select("section_id", "s"), on="section_id").select("s", "pattern_id").rows():
        drives.setdefault(s, set()).add(p)
    together = np.array([bool(drives[x] & drives[y]) for x, y in zip(a.tolist(), b.tolist())])
    la, lb, _ = along_a_line(data, 1)
    next_one = np.isin(key(a, b), key(la, lb))
    follows = gap(end[a], start[b]) <= SAME_PLACE_M
    kind = np.select(
        [next_one, together, share["shared"] > 0.1, share["against"] > 0.3, follows, gap(end[a], end[b]) <= SAME_PLACE_M, gap(start[a], start[b]) <= SAME_PLACE_M, share["touch"] > 0],
        [0, -1, 6, 5, 1, 2, 3, 4], 7,
    )  # fmt: skip
    # Where the order says nothing, keep one of the two.
    one_order = (kind <= 1) | ((a < b) & ~(back(kind) == 1) & ~(back(kind) == 0))
    ok = (kind >= 0) & one_order
    return pl.DataFrame({"a": a[ok], "b": b[ok], "kind": kind[ok], "apart_m": gap(middle[a], middle[b])[ok], "shared": share["shared"][ok]})


def buses_in_common(data, a, b):
    """The share of the buses on either section (whichever has fewer) that drive both."""
    rides = pl.concat([read_day(Ride, d).filter(pl.col("mode") == "bus").group_by("pattern_id").agg(rides=pl.len()) for d in data.days]).group_by("pattern_id").agg(pl.col("rides").sum())
    on = data.on_patterns.join(data.sections.select("section_id", "s"), on="section_id").select("pattern_id", "s").unique().join(rides, on="pattern_id")
    of = dict(on.group_by("s").agg(pl.col("rides").sum()).rows())
    pairs = pl.DataFrame({"a": a, "b": b}, schema={"a": on.schema["s"], "b": on.schema["s"]}).with_row_index("k")
    both = pairs.join(on, left_on="a", right_on="s").join(on.select("pattern_id", b="s"), on=["pattern_id", "b"]).group_by("k").agg(pl.col("rides").sum())
    shared = np.zeros(len(a))
    shared[both["k"].to_numpy()] = both["rides"].to_numpy()
    return shared / np.array([max(1, min(of.get(x, 1), of.get(y, 1))) for x, y in zip(a.tolist(), b.tolist())])


def drawings(data, met):
    """One real pair of every kind, for an illustration: the roads of both sections, in metres."""
    points, _, owner = roads_of(data)
    length = data.sections["length_m"].to_numpy()
    out = {}
    for k, name in enumerate(KINDS):
        t = met.filter(pl.col("kind") == k, pl.col("apart_m").is_between(200, 400))
        fine = (np.minimum(length[t["a"]], length[t["b"]]) > 250) & (np.maximum(length[t["a"]], length[t["b"]]) < 600) & ((t["shared"].to_numpy() > 0.4) | (k != 6))
        r = t.filter(pl.Series(fine)).sort("a", "b").sample(1, seed=3).to_dicts()[0]
        out[name] = [np.round(points[owner == r[s]]) for s in "ab"]
    return out


def main():
    days = ordinary_days()
    data = load(days)
    met = meetings(data)
    print(f"\n{len(days)} days. Pairs with middles within 700 m, by how the roads meet")
    parts = list(range(0, len(days), 2)), list(range(1, len(days), 2))
    halves = [Half(data, parts[0], parts[1]), Half(data, parts[1], parts[0])]
    result = {"kinds": {}, "drawings": drawings(data, met)}
    print(f"{'':16s} {'pairs':>7s} {'apart':>6s}  {'all':>11s}  {'200–400 m':>11s}  {'clear':>11s}  {'congested':>11s}")
    for k, name in enumerate(KINDS):
        t = met.filter(pl.col("kind") == k)
        n, t = len(t), t.sample(min(len(t), MOST), seed=0)
        a, b, apart = (t[c].to_numpy() for c in ("a", "b", "apart_m"))
        p = [h.pairs(a, b) for h in halves]
        close = ((apart >= 200) & (apart < 400))[:, None]
        state = lambda q, c: np.isin(q["sa"], c) & np.isin(q["sb"], c)
        row = {"pairs": n, "apart_m": float(np.median(apart)), "all": both_halves([corr(q) for q in p]), "fixed": both_halves([corr(q, close) for q in p]),
               "clear": both_halves([corr(q, state(q, (0, 1))) for q in p]), "congested": both_halves([corr(q, state(q, (3, 4))) for q in p]),
               "fixed_clear": both_halves([corr(q, close & state(q, (0, 1))) for q in p]), "fixed_congested": both_halves([corr(q, close & state(q, (3, 4))) for q in p]),
               "by_state": [both_halves([corr(q, close & state(q, (c,))) for q in p]) for c in range(5)]}  # fmt: skip
        result["kinds"][name] = row
        print(f"{name:16s} {n:7,d} {row['apart_m']:4.0f} m  {text(row['all']):>11s}  {text(row['fixed']):>11s}  {text(row['fixed_clear']):>11s}  {text(row['fixed_congested']):>11s}   by congestion: " + "  ".join(text(v) for v in row["by_state"]), flush=True)
    t = met.filter(pl.col("kind") == 0).sample(min(MOST, met.filter(pl.col("kind") == 0).height), seed=0)
    a, b, apart = (t[c].to_numpy() for c in ("a", "b", "apart_m"))
    common = buses_in_common(data, a, b)
    p, result["in_common"] = [h.pairs(a, b) for h in halves], []
    print("\nThe same line, 200-400 m apart, by the share of buses that drive both: all, clear, congested")
    for low, high in ((0, 0.25), (0.25, 0.5), (0.5, 0.75), (0.75, 0.95), (0.95, 1.01)):
        here = ((common >= low) & (common < high) & (apart >= 200) & (apart < 400))[:, None]
        state = lambda q, c: np.isin(q["sa"], c) & np.isin(q["sb"], c)
        row = [both_halves([corr(q, here * m(q)) for q in p]) for m in (lambda q: 1, lambda q: state(q, (0, 1)), lambda q: state(q, (3, 4)))]
        result["in_common"].append({"low": low, "high": high, "pairs": int(here.sum()), "link": row})
        print(f"  {low:.0%}-{min(high, 1):.0%}  {here.sum():5,d} pairs  " + "  ".join(text(v) for v in row), flush=True)
    del halves, p
    section_of = data.sections.select("section_id", "s")
    data, rides = prepare(days)
    assert data.sections.select("section_id", "s").equals(section_of), "new routes arrived during the run: run it again"
    result["bends"] = {}
    shape = (len(data.sections), data.total.shape[2], len(days))
    for k in (0, 1, 2, 3, 4, 7):
        t = met.filter(pl.col("kind") == k)
        t = t.sample(min(len(t), MOST), seed=0)
        a, b = t["a"].to_numpy(), t["b"].to_numpy()
        for order, one, two in (("the section ahead", a, b), ("the section behind", b, a)) if k <= 1 else (("", a, b),):
            found = measure(Cells(rides, shape, one, two), np.random.default_rng(0))
            found = with_stops(found, data)
            found.write_parquet(DATA_DIR / "analysis" / f"meet_{k}_{'later' if one is a else 'earlier'}.parquet")
            r = result["bends"][f"{KINDS[k]}{', ' + order if order else ''}"] = summary(found)
            say(f"{KINDS[k]} {order}", r)
            if k == 1 and one is b:
                result["examples"] = examples(found, "queue", data, rides)
    save("roads_that_meet", result, __file__, days, LEFT_OUT, cap=CAP, same_place_m=SAME_PLACE_M, on_road_m=ON_ROAD_M, most_pairs=MOST)


if __name__ == "__main__":
    sys.exit(main())

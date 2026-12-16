"""Do departures from the usual move together on close sections, and does that depend on the hour or on congestion?

Everything is measured between different buses (see departures.py). Usual congestion comes from one half of the days and departures
from the other half, then the halves swap, so that one bad day cannot raise both. City-wide departures are taken off unless said.

uv run python analysis/neighbours.py            prints the tables, and saves them for neighbours_figures.py
"""

import json
import sys

import numpy as np
from departures import (
    BIN_MIN, FIRST_MIN, along_a_line, centre, correlation_from, covariance, jackknife, load, opposite, ordinary_days, pooled, usual,
    weekday_share, weight, without_a_common_line, without_city,
)  # fmt: skip

from transit.config import DATA_DIR

OUT = DATA_DIR / "analysis" / "neighbours.json"
EDGES = [1.1, 1.25, 1.5, 1.8]
STATES = ["under 1.1", "1.1–1.25", "1.25–1.5", "1.5–1.8", "over 1.8"]
PERIODS, PERIOD_STARTS = ["06–07", "07–10", "10–14", "14–19", "19–23"], [7, 10, 14, 19]
RINGS = [(0, 300), (300, 600), (600, 1000), (1000, 2000), (2000, 4000), (4000, 8000), (8000, 16000)]
CLOSE_M = (250, 450)  # between the middles of two neighbouring sections
FEW = 300  # cells needed for a figure to be given

result = {}


def note(key, value):
    result[key] = value
    return value


def text(v, digits=2):
    return "–" if v is None else f"{v[0]:.{digits}f} ±{v[1]:.{digits}f}"


def both_halves(estimates):
    """The mean of the estimates from the two halves of the days, with its standard error."""
    ok = [jackknife(e) for e in estimates if e is not None]
    ok = [(m, se) for m, se in ok if np.isfinite(m) and np.isfinite(se)]
    return [float(np.mean([m for m, _ in ok])), float(np.sqrt(sum(se**2 for _, se in ok)) / len(ok))] if len(ok) == len(estimates) else None


def root(v):
    """From a variance to a spread."""
    return None if v is None or v[0] <= 0 else [float(np.sqrt(v[0])), float(v[1] / 2 / np.sqrt(v[0]))]


class Half:
    """Departures on some days, next to the usual congestion on the others."""

    def __init__(self, data, test, other):
        level, _ = usual(data.only(test))
        self.raw = centre(data.only(test), level)
        self.local, self.city = without_city(self.raw)
        self.above_free = usual(data.only(other))[1]
        self.state = np.where(np.isfinite(self.above_free), np.digitize(self.above_free, np.log(EDGES)), -1)
        self.all = np.arange(len(data.sections))
        self.var = {k: covariance(d, self.all, self.all) for k, d in (("raw", self.raw), ("local", self.local))}
        self.w = weight(self.local, self.all, self.all)

    def pairs(self, a, b, which="local", lag=0):
        data = getattr(self, which)
        w = weight(data, a, b, lag)
        steps = w.shape[1]
        return {"cov": covariance(data, a, b, lag), "va": self.var[which][a][:, :steps], "vb": self.var[which][b][:, lag:], "w": w,
                "sa": self.state[a][:, :steps], "sb": self.state[b][:, lag:]}  # fmt: skip


def corr(p, mask=True):
    w = p["w"] * mask
    return correlation_from(p["cov"], p["va"], p["vb"], w) if (w > 0).sum() >= FEW else None


CUTS = np.array([-0.2, -0.1, 0, 0.1, 0.2, 0.4])


def on_the_day(halves, a, b, states):
    """Mean departure of a section and of its neighbour, by how far the section is from its usual today.

    Three separate sets of buses: two groups say how far it is, a third measures the section itself, a fourth the neighbour. The usual
    level of each set comes from the same groups on the other days, so no bus is compared with a level it helped to make.
    """
    rows = []
    for data, state in halves:
        sums = np.zeros((len(data.days), len(CUTS) + 1, 4))
        for one, two in ((a, b), (b, a)):
            in_state = (np.isin(state[one], states) & np.isin(state[two], states))[..., None]
            for own, other, judges in ((0, 1, (2, 3)), (1, 0, (2, 3)), (2, 3, (0, 1)), (3, 2, (0, 1))):
                judged, n_judged = _from_other_days(data.total[list(judges)].sum(0)[one], data.count[list(judges)].sum(0)[one])
                itself, n_itself = _from_other_days(data.total[own][one], data.count[own][one])
                beside, n_beside = _from_other_days(data.total[other][two], data.count[other][two])
                ok = in_state & (n_judged >= 3) & (n_itself > 0) & (n_beside > 0)
                at = np.nonzero(ok)[2], np.digitize(judged[ok], CUTS)
                for q, v in enumerate((np.ones(ok.sum()), itself[ok], beside[ok], judged[ok])):
                    np.add.at(sums[..., q], at, v)
        rows.append(sums)
    sums = np.concatenate(rows)
    left_out = np.stack([sums.sum(0), *(sums.sum(0) - s for s in sums)])
    n = left_out[..., :1]
    means = left_out[..., 1:] / np.where(n > 0, n, np.nan)
    flat = [float(v) for v in jackknife((left_out[..., 0] * means[..., 2] * means[..., 1]).sum(1) / (left_out[..., 0] * means[..., 2] * means[..., 0]).sum(1))]
    bins = [None if n[0, c, 0] < 2000 else {"cells": float(n[0, c, 0]), "own": [float(v) for v in jackknife(means[:, c, 0])], "other": [float(v) for v in jackknife(means[:, c, 1])],
             "share": [float(v) for v in jackknife(means[:, c, 1] / means[:, c, 0])]} for c in range(len(CUTS) + 1)]  # fmt: skip
    return {"bins": bins, "share": flat}


def _from_other_days(total, count):
    """Day means less the mean of the other days, and the buses behind each day's mean (zero where there is no other day)."""
    rest = count.sum(2, keepdims=True) - count
    level = (total.sum(2, keepdims=True) - total) / np.maximum(rest, 1)
    return total / np.maximum(count, 1) - level, np.where(rest > 0, count, 0)


def print_on_the_day(name, line):
    top = line["bins"][-1]
    cells = "  ".join("–" if v is None else f"{v['own'][0]:+.2f}→{v['other'][0]:+.2f}" for v in line["bins"])
    print(f"  {name:34s} {cells}   {text(top and top['share'])}   {text(line['share'])}", flush=True)


def made_up(half, a, b, truth, seed):
    """Pairs of sections with the real numbers of buses and usual congestion, and departures drawn with a fixed correlation."""
    rng = np.random.default_rng(seed)
    data = half.local
    size = np.array([v[0] for v in result["size_by_state"]] + [0.1])[half.state]  # the last is for unknown, which is not used
    count = np.concatenate([data.count[:, a], data.count[:, b]], axis=1)
    shape = (len(a), *data.count.shape[2:])
    shared, own_a, own_b = (rng.standard_normal(shape) for _ in range(3))
    day = np.concatenate([(np.sqrt(truth) * shared + np.sqrt(1 - truth) * v) * size[s][..., None] for s, v in ((a, own_a), (b, own_b))])
    total = count * day[None] + np.sqrt(count) * 0.2 * rng.standard_normal(count.shape)  # single buses: 0.2, as in the pilot
    return data.like(total.astype(np.float32), count), np.concatenate([half.state[a], half.state[b]])


def main():
    days = ordinary_days()
    note("days", [f"{d}" for d in days])
    data = load(days)
    buses = data.count.sum(0)
    print(f"\n{len(days)} days, {len(data.sections):,} sections, {buses.sum():,.0f} bus passages\n")
    note("sections", len(data.sections)), note("passages", float(buses.sum()))
    hours = (FIRST_MIN + BIN_MIN * np.arange(buses.shape[1])) // 60
    period = np.digitize(hours, PERIOD_STARTS)
    first, second = list(range(0, len(days), 2)), list(range(1, len(days), 2))
    halves = [Half(data, first, second), Half(data, second, first)]

    # --- size ---
    size = lambda mask, which="local": root(both_halves([pooled(h.var[which], h.w * mask(h)) if ((h.w * mask(h)) > 0).sum() >= FEW else None for h in halves]))
    print("Size of departures (log, about a share). By hour: all, local")
    each_hour = list(range(6, 23))
    note("size_by_hour", {t: size(lambda h, t=t: hours == t, "raw") for t in each_hour})
    note("local_size_by_hour", {t: size(lambda h, t=t: hours == t) for t in each_hour})
    for t in each_hour:
        print(f"  {t:02d}  {text(result['size_by_hour'][t], 3)}   {text(result['local_size_by_hour'][t], 3)}")
    note("size_by_state", [size(lambda h, c=c: h.state == c) for c in range(5)])
    print("  by usual congestion:", *(f"{STATES[c]}: {text(v, 3)}" for c, v in enumerate(result["size_by_state"])), sep="  ")
    note("size_by_period_state", [[size(lambda h, p=p, c=c: (period == p) & (h.state == c)) for c in range(5)] for p in range(5)])
    print("  period by usual congestion")
    for p in range(5):
        print(f"   {PERIODS[p]}  " + "  ".join(f"{text(v, 3):>13}" for v in result["size_by_period_state"][p]))

    level, _ = usual(data)
    whole = centre(data, level)
    _, city = without_city(whole)
    note("city", [[float(v) for v in row] for row in city.T])
    share = jackknife(weekday_share(whole, weight(whole, np.arange(len(data.sections)), np.arange(len(data.sections)))))
    print(f"  share of it that returns on the same day of the week: {text(note('weekday_share', [float(v) for v in share]))}")

    # --- scarcity ---
    print("\nScarcity: the same busy cells with rides thrown away at random. Plain spread, size, link between neighbours")
    busy = set(zip(*(v.tolist() for v in (lambda i: (data.sections["section_id"].to_numpy()[i[0]], i[1]))(np.where(buses.mean(2) >= 8)))))
    note("scarcity", [])
    for keep in (1.0, 0.5, 0.25):
        some = load(days, keep)
        index = {v: i for i, v in enumerate(some.sections["section_id"].to_list())}
        mask = np.zeros(some.count.shape[1:3])
        for v, t in busy:
            if v in index:
                mask[index[v], t] = 1
        some, _ = without_city(centre(some, usual(some)[0]))
        n, everything = some.count.sum(0), np.arange(len(some.sections))
        mean = np.where(n > 0, some.total.sum(0) / np.maximum(n, 1), np.nan)
        var = covariance(some, everything, everything)
        a, b, _ = along_a_line(some, 1)
        link = jackknife(correlation_from(covariance(some, a, b), var[a], var[b], mask[a] * mask[b]))
        plain_w = mask[a] * mask[b] > 0
        centred = mean - np.nanmean(mean, axis=2, keepdims=True)
        plain = np.nanmean((centred[a] * centred[b])[plain_w]) / np.sqrt(np.nanmean((centred[a] ** 2)[plain_w]) * np.nanmean((centred[b] ** 2)[plain_w]))
        row = {"keep": keep, "buses": float(n.mean(2)[mask > 0].mean()), "plain_size": float(np.sqrt(np.nanmean(np.nanvar(mean, axis=2, ddof=1)[mask > 0]))),
               "size": root([float(v) for v in jackknife(pooled(var, mask))]), "plain_link": float(plain), "link": [float(v) for v in link]}  # fmt: skip
        result["scarcity"].append(row)
        print(f"  keep {keep:4.0%}, {row['buses']:4.1f} buses: size plain {row['plain_size']:.3f}, ours {text(row['size'], 3)}; link plain {row['plain_link']:.2f}, ours {text(row['link'])}", flush=True)

    # --- reach ---
    print("\nReach: correlation of departures. With the city-wide part, and local only")
    reach = lambda a, b: {k: both_halves([corr(h.pairs(a, b, k)) for h in halves]) for k in ("raw", "local")}
    note("along", [])
    for k in (1, 2, 3, 4, 5, 6, 8, 12, 16):
        a, b, road = along_a_line(data, k)
        row = {"steps": k, "road_m": float(np.median(road))} | reach(a, b)
        row |= {name: both_halves([corr(p := h.pairs(a, b), np.isin(p["sa"], c) & np.isin(p["sb"], c)) for h in halves]) for name, c in (("clear", (0, 1)), ("congested", (3, 4)))}
        result["along"].append(row)
        print(f"  {k:2d} along the line, {row['road_m']:5.0f} m: {text(row['raw'])}  {text(row['local'])}   usually clear {text(row['clear'])}  usually congested {text(row['congested'])}", flush=True)
    note("rings", [])
    for low, high in RINGS:
        a, b = without_a_common_line(data, low, high, 12_000)
        row = {"low": low, "high": high, "pairs": len(a)} | reach(a, b)
        result["rings"].append(row)
        print(f"  no common line, {low}–{high} m: {text(row['raw'])}  {text(row['local'])}", flush=True)
    note("opposite", reach(*opposite(data)))
    print(f"  the other side of the street: {text(result['opposite']['raw'])}  {text(result['opposite']['local'])}")

    # --- how long ---
    print("\nHow long: correlation of a section's departure with its own, later the same day. All, usually clear, usually congested")
    note("lasting", [])
    for lag in (1, 2, 3, 4, 6, 8, 12, 16, 20):
        p = [h.pairs(h.all, h.all, "local", lag) for h in halves]
        row = {"minutes": lag * BIN_MIN, "all": both_halves([corr(q) for q in p])}
        row |= {name: both_halves([corr(q, np.isin(q["sa"], c) & np.isin(q["sb"], c)) for q in p]) for name, c in (("clear", (0, 1)), ("congested", (3, 4)))}
        result["lasting"].append(row)
        print(f"  {row['minutes']:4d} min: {text(row['all'])}   {text(row['clear'])}   {text(row['congested'])}", flush=True)

    # --- which way ---
    print("\nWhich way: neighbours half an hour or an hour apart. First the one ahead, then the one behind")
    note("direction", [])
    for k in (1, 2, 3):
        a, b, _ = along_a_line(data, k)
        for lag in (1, 2):
            ahead, behind = (both_halves([corr(h.pairs(*q, "local", lag)) for h in halves]) for q in ((b, a), (a, b)))
            result["direction"].append({"steps": k, "minutes": lag * BIN_MIN, "ahead_first": ahead, "behind_first": behind})
            print(f"  {k} apart, {lag * BIN_MIN} min: ahead first {text(ahead)}   behind first {text(behind)}", flush=True)

    # --- hour or congestion ---
    a, b, road = along_a_line(data, 1)
    close = ((road >= CLOSE_M[0]) & (road < CLOSE_M[1]))[:, None]
    near = [h.pairs(a, b) for h in halves]
    far_a, far_b = without_a_common_line(data, 8000, 16000, 12_000)
    far = [h.pairs(far_a, far_b) for h in halves]
    both = lambda q, c: (q["sa"] == c) & (q["sb"] == c)
    print("\nNeighbours, by usual congestion of both: all distances, 250–450 m, over 8 km apart")
    note("link_by_state", [both_halves([corr(q, both(q, c)) for q in near]) for c in range(5)])
    note("close_link_by_state", [both_halves([corr(q, both(q, c) & close) for q in near]) for c in range(5)])
    note("far_by_state", [both_halves([corr(q, both(q, c)) for q in far]) for c in range(5)])
    for c in range(5):
        print(f"  {STATES[c]:10s} {text(result['link_by_state'][c])}   {text(result['close_link_by_state'][c])}   {text(result['far_by_state'][c])}")
    note("link_by_two_states", [[both_halves([corr(q, (q["sa"] == c) & (q["sb"] == e) & close) for q in near]) for e in range(5)] for c in range(5)])
    print("  250–450 m, congestion of the first (rows) and of the next (columns)")
    for c in range(5):
        print(f"   {STATES[c]:10s} " + "  ".join(f"{text(v):>11}" for v in result["link_by_two_states"][c]))
    note("link_by_period_state", [[both_halves([corr(q, both(q, c) & close & (period == p)) for q in near]) for c in range(5)] for p in range(5)])
    print("  250–450 m, period (rows) and congestion of both (columns)")
    for p in range(5):
        print(f"   {PERIODS[p]}  " + "  ".join(f"{text(v):>11}" for v in result["link_by_period_state"][p]))

    print("\nThe same pairs of neighbours at their clear (under 1.25) and congested (over 1.5) hours; and the same hours, 07–10 and 14–19, over pairs")
    within = []
    for q in near:
        lo, hi = ((np.isin(q["sa"], c) & np.isin(q["sb"], c) & (q["w"] > 0)) for c in ((0, 1), (3, 4)))
        has_both = (lo.any(1) & hi.any(1))[:, None]
        within.append((q, lo & has_both, hi & has_both, int(has_both.sum())))
    same_pairs = {name: both_halves([corr(w[0], w[k]) for w in within]) for name, k in (("clear", 1), ("congested", 2))}
    rush = {name: both_halves([corr(q, np.isin(q["sa"], c) & np.isin(q["sb"], c) & np.isin(period, (1, 3))) for q in near]) for name, c in (("clear", (0, 1)), ("congested", (3, 4)))}
    note("same_pairs", same_pairs | {"pairs": [w[3] for w in within]}), note("same_hours", rush)
    print(f"  same pairs ({within[0][3]:,} and {within[1][3]:,}): clear {text(same_pairs['clear'])}  congested {text(same_pairs['congested'])}")
    print(f"  same hours: clear {text(rush['clear'])}  congested {text(rush['congested'])}", flush=True)

    print("\nNeighbours by hour: measured, and what the mix of congestion at that hour predicts if the hour itself does not matter")
    measured, predicted = {}, {}
    for t in each_hour:
        measured[t] = both_halves([corr(q, hours == t) for q in near])
        guess = []
        for q in near:
            ok = (q["w"] > 0) & (q["sa"] >= 0) & (q["sb"] >= 0) & np.isfinite(q["cov"][..., 0] + q["va"][..., 0] + q["vb"][..., 0])
            kind = np.where(ok, q["sa"] * 5 + q["sb"], -1)
            mix = np.array([(q["w"] * (kind == c) * (hours == t)).sum() for c in range(25)])
            mean = {k: np.array([pooled(q[k], q["w"] * (kind == c) * (hours != t))[0] if mix[c] > 0 else 0 for c in range(25)]) for k in ("cov", "va", "vb")}
            guess.append((mix @ mean["cov"]) / np.sqrt((mix @ mean["va"]) * (mix @ mean["vb"])))
        predicted[t] = float(np.mean(guess))
        print(f"  {t:02d}  {text(measured[t])}   {predicted[t]:.2f}", flush=True)
    note("link_by_hour", measured), note("link_by_hour_predicted", predicted)

    print("\nOn the day: how much slower than usual a section is, and its neighbours with it. Last: the second over the first, on the largest and on all")
    note("on_the_day", {})
    far_set = without_a_common_line(data, 8000, 16000, len(a) * 2)
    for place, pa, pb in (("neighbours", a, b), ("over 8 km apart", *far_set)):
        for name, states in (("usually clear", (0, 1)), ("in between", (2,)), ("usually congested", (3, 4))):
            line = on_the_day([(h.local, h.state) for h in halves], pa, pb, states)
            result["on_the_day"][f"{place}, {name}"] = line
            print_on_the_day(f"{place}, {name}", line)

    # --- the machinery ---
    print("\nCheck on made-up departures with the real numbers of buses, sizes that grow with congestion as measured, and a link that does not")
    note("check", [])
    for truth in (0.0, 0.35):
        made = [made_up(h, a, b, truth, seed) for seed, h in enumerate(halves)]
        pa, pb = np.arange(len(a)), np.arange(len(a)) + len(a)
        links = []
        for c in range(5):
            each = []
            for fake, state in made:
                var = covariance(fake, np.arange(2 * len(a)), np.arange(2 * len(a)))
                w = weight(fake, pa, pb) * (state[pa] == c) * (state[pb] == c)
                each.append(correlation_from(covariance(fake, pa, pb), var[pa], var[pb], w))
            links.append(both_halves(each))
        print(f"  true link {truth}: " + "  ".join(f"{STATES[c]} {text(v)}" for c, v in enumerate(links)), flush=True)
        lines = {}
        for name, states in (("usually clear", (0, 1)), ("in between", (2,)), ("usually congested", (3, 4))):
            lines[name] = on_the_day(made, pa, pb, states)
            print_on_the_day(f"made up, {name}", lines[name])
        result["check"].append({"truth": truth, "by_state": links, "on_the_day": lines})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    sys.exit(main())

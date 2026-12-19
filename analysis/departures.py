"""Departures from the usual: how much of a section's travel time belongs to the day, measured so that few buses cannot fake it.

Notation: x is the log travel time of one bus over one section (stop to next stop), within half an hour of one day. It is the usual
level of that section and half hour, plus the day's departure D, plus what is particular to the single bus.

The covariance of D between two sections (or of one section with itself) is

    mean of x_i x_j over two different rides on the same day  -  the same mean over two different days.

Single-bus noise is independent between two rides, so it adds nothing on average, however few buses there are. Few buses only make
the answer less certain, which the intervals show. They come from leaving out one day at a time.
"""

import os
from dataclasses import dataclass
from datetime import date

import warnings

import numpy as np
import polars as pl

from transit.days import local_wall_clock
from transit.route import to_metres
from transit.schemas import Passage, Ride, RideQuality, StopPairTime
from transit.store import available_days, read_day

BIN_MIN, FIRST_MIN, LAST_MIN = 30, 6 * 60, 23 * 60
GROUPS = 4  # rides are split at random. Products are only taken between groups, so never within one ride.
CAP = float(os.environ.get("CAP", 15))  # a time over this many times the section's median, or under its inverse, counts as that
CLIP = np.log(CAP)
VARIANT = "" if CAP == 15 else f"_cap{CAP:g}"  # added to the names of results made with another cap
LEAST_PER_DAY = 2.0  # buses per half hour, on average, for a section and half hour to be used
LEAST_BINS = 10  # half hours of the day with that many buses, for a free road (stretches.py uses the same)


warnings.filterwarnings("ignore", message="Mean of empty slice|All-NaN slice")


@dataclass
class Days:
    days: list
    sections: pl.DataFrame
    """One row per index: section_id, length_m, from_code, to_code, east, north."""
    total: np.ndarray
    """Sum of x per [group, section, half hour, day], x being relative to the section's median."""
    count: np.ndarray
    patterns: pl.DataFrame
    on_patterns: pl.DataFrame
    """Every section of every pattern. Kept from the start, because a running download adds patterns and renumbers the sections."""

    def like(self, total, count=None, days=None):
        return Days(days or self.days, self.sections, total, self.count if count is None else count, self.patterns, self.on_patterns)

    def only(self, which):
        """The same sections on some of the days."""
        return self.like(self.total[..., which], self.count[..., which], [self.days[k] for k in which])


LEFT_OUT = {}  # filled by ordinary_days: day and reason
NOT_ORDINARY = [(date(2026, 12, 4), date(2026, 12, 12), "Hanukkah")]


def processed_days():
    """The days with tables; with SPAN=2026-10-11:2026-12-16 in the environment only those from the first to the last of it, to repeat a
    run on the days it had before new ones were added."""
    first, last = (date.fromisoformat(d) for d in os.environ.get("SPAN", "2000-01-01:2100-01-01").split(":"))
    return [d for d in available_days(RideQuality) if first <= d <= last]


def ordinary_days(say=print):
    """Processed weekdays, less holidays and days on which many fewer stops than usual could be timed for some part of the day."""
    days, parts = [], []
    for d in processed_days():
        why = next((name for a, b, name in NOT_ORDINARY if a <= d <= b), None)
        if why:
            LEFT_OUT[d] = why
            say(f"left out {d:%a %d %b}: {why}")
            continue
        q = read_day(RideQuality, d).filter(pl.col("mode") == "bus", pl.col("start_hour").is_between(6, 22))
        by = q.group_by(part=pl.col("start_hour") // 3).agg(rides=pl.len(), timed=pl.col("stops_timed").sum() / pl.col("stops_planned").sum())
        days.append(d)
        parts.append(by.sort("part").select("rides", "timed").to_numpy())
    of_usual = np.array(parts) / np.median(parts, axis=0)
    good = []
    for d, share in zip(days, of_usual.min(axis=1)):
        if share.min() < 0.85:
            LEFT_OUT[d] = f"rides down to {share[0]:.0%} and timed stops down to {share[1]:.0%} of the usual in some three hours"
            say(f"left out {d:%a %d %b}: {LEFT_OUT[d]}")
        else:
            good.append(d)
    return good


def rides_of(day, sections=None):
    """Every bus over every section on one day, from the stretch cache (built if missing): section, ride, minute, half hour, log time.
    `sections` is not used any more (kept so that callers need not change): the cache attaches the current section numbers itself."""
    import stretches  # here, not above: stretches imports this module's constants

    stretches.ensure([day], say=lambda *_: None)
    r = stretches.read(1, [day], columns=["ride", "minute", "bin", "t"]).collect()
    return r.select(section_id=pl.col("key").cast(pl.Int64), ride_id="ride", minute=pl.col("minute").cast(pl.Int64), bin=pl.col("bin").cast(pl.Int64), x=pl.col("t").cast(pl.Float64).log())


def section_medians(days, on_patterns, keep_share=1.0, seed=0):
    """The middle log travel time of every section over all days, and how many buses it had."""
    thin = lambda r: r if keep_share == 1 else r.filter(pl.col("ride_id").hash(seed + 11) % 10_000 < 10_000 * keep_share)
    rides = pl.concat([thin(rides_of(d, on_patterns)).select(pl.col("section_id").cast(pl.Int32), pl.col("x").cast(pl.Float32)) for d in days])
    return rides.group_by("section_id").agg(median=pl.col("x").median().cast(pl.Float64), len=pl.len()).with_columns(pl.col("section_id").cast(pl.Int64))


def load(days, keep_share=1.0, seed=0):
    """`keep_share` below 1 throws rides away at random, to test that scarcity changes nothing but the certainty.

    Goes through the days one at a time, because all rides at once need more memory than there is."""
    import stretches

    patterns, found = stretches.patterns(), stretches.sections()  # the same numbering as the cache's keys
    medians = section_medians(days, found) if keep_share == 1 else section_medians(days, found, keep_share, seed)
    place = patterns.select("pattern_id", from_sequence="stop_sequence", lat="stop_lat", lon="stop_lon")
    sections = (
        found.unique("section_id", keep="first", maintain_order=True).join(place, on=["pattern_id", "from_sequence"])
        .join(medians, on="section_id").filter(pl.col("len") >= 100 * keep_share * len(days) / 4).sort("section_id")
    )  # fmt: skip
    metres = to_metres(sections["lat"].to_numpy(), sections["lon"].to_numpy())
    sections = sections.select("section_id", "length_m", "from_code", "to_code", "median", east=metres[:, 0], north=metres[:, 1]).with_row_index("s")
    shape = (GROUPS, sections.height, (LAST_MIN - FIRST_MIN) // BIN_MIN, len(days))
    total, count = np.zeros(shape, np.float32), np.zeros(shape, np.float32)
    for k, d in enumerate(days):
        rides = rides_of(d, found).filter(pl.col("ride_id").hash(seed + 11) % 10_000 < 10_000 * keep_share).join(sections.select("section_id", "s", "median"), on="section_id")
        cells = rides.with_columns(x=(pl.col("x") - pl.col("median")).clip(-CLIP, CLIP), group=pl.col("ride_id").hash(seed + 5) % GROUPS).group_by("group", "s", "bin").agg(pl.col("x").sum(), n=pl.len())
        at = (*(cells[c].to_numpy() for c in ("group", "s", "bin")), k)
        total[at], count[at] = cells["x"].to_numpy(), cells["n"].to_numpy()
    return Days(days, sections, total, count, patterns, found)


def usual(data):
    """Usual level per section and half hour, each day counting the same, and how far it is above the section's free level."""
    total, count = data.total.sum(0), data.count.sum(0)
    level = np.nanmean(np.where(count > 0, total / np.maximum(count, 1), np.nan), axis=2)
    enough = count.mean(2) >= LEAST_PER_DAY
    free = np.nanquantile(np.where(enough, level, np.nan), 0.1, axis=1, keepdims=True)
    free = np.where(enough.sum(1, keepdims=True) >= LEAST_BINS, free, np.nan)  # too few half hours of the day: no free road
    return np.where(enough, level, np.nan), np.where(enough, level - free, np.nan)


def centre(data, level):
    """The same sums, with the usual level taken off. Only for numerical comfort: the estimate does not need it."""
    return data.like(data.total - np.nan_to_num(level)[None, :, :, None].astype(np.float32) * data.count)


def without_city(data):
    """Takes off each half hour's average departure over all sections, so that only local departures stay."""
    total, count = data.total.sum(0), data.count.sum(0)
    ok = count > 0
    mean = np.where(ok, total / np.maximum(count, 1), 0).sum(0) / np.maximum(ok.sum(0), 1)
    return data.like(data.total - mean[None, None].astype(np.float32) * data.count), mean


def covariance(data, a, b, lag=0, chunk=4000):
    """Per pair of sections and half hour of the first: covariance of D with each day left out in turn.

    Returns [pair, half hour, 1 + days]: the first is from all days, the others each lack one. NaN where there is nothing to compare.
    """
    out = []
    steps = data.total.shape[2] - lag
    for i in range(0, len(a), chunk):
        pa, pb = a[i : i + chunk], b[i : i + chunk]
        xa, na = data.total[:, pa, :steps].astype(np.float64), data.count[:, pa, :steps].astype(np.float64)
        xb, nb = data.total[:, pb, lag:].astype(np.float64), data.count[:, pb, lag:].astype(np.float64)
        sxa, sna, sxb, snb = xa.sum(0), na.sum(0), xb.sum(0), nb.sum(0)
        same, pairs = sxa * sxb - (xa * xb).sum(0), sna * snb - (na * nb).sum(0)
        result = []
        for k in [None, *range(sxa.shape[2])]:
            drop = (lambda v: v.sum(2)) if k is None else (lambda v: v.sum(2) - v[:, :, k])
            s, n = drop(same), drop(pairs)
            # Two different days: all combinations, less those on one day.
            cs, cn = drop(sxa) * drop(sxb) - drop(sxa * sxb), drop(sna) * drop(snb) - drop(sna * snb)
            result.append(np.where((n > 0) & (cn > 0), s / np.maximum(n, 1) - cs / np.maximum(cn, 1), np.nan))
        out.append(np.stack(result, axis=2))
    return np.concatenate(out)


def weekday_share(data, w):
    """How much of the variance of D comes back on every day with the same name: [estimate, then one value per left-out day]."""
    names = np.array([d.weekday() for d in data.days])
    out = []
    x, n = data.total.sum(0).astype(np.float64), data.count.sum(0).astype(np.float64)
    same_s, same_n = x * x - (data.total.astype(np.float64) ** 2).sum(0), n * n - (data.count.astype(np.float64) ** 2).sum(0)
    for k in [None, *range(len(names))]:
        use = np.array([j != k for j in range(len(names))])
        by = [np.flatnonzero(use & (names == v)) for v in np.unique(names)]
        week_s = sum(x[..., g].sum(2) ** 2 - (x[..., g] ** 2).sum(2) for g in by)
        week_n = sum(n[..., g].sum(2) ** 2 - (n[..., g] ** 2).sum(2) for g in by)
        other_s = x[..., use].sum(2) ** 2 - sum(x[..., g].sum(2) ** 2 for g in by)
        other_n = n[..., use].sum(2) ** 2 - sum(n[..., g].sum(2) ** 2 for g in by)
        means = [a / np.where(b > 0, b, np.nan) for a, b in ((same_s[..., use].sum(2), same_n[..., use].sum(2)), (week_s, week_n), (other_s, other_n))]
        day, week, other = (pooled(m[..., None], np.where(np.isfinite(sum(means)), w, 0))[0] for m in means)
        out.append((week - other) / (day - other))
    return np.array(out)


def weight(data, a, b, lag=0):
    """More for pairs with more buses, up to eight a day. It does not depend on the travel times."""
    n = np.minimum(data.count.sum(0).mean(2), 8)
    steps = n.shape[1] - lag
    na, nb = n[a, :steps], n[b, lag:]
    return np.where((na >= LEAST_PER_DAY) & (nb >= LEAST_PER_DAY), 2 * na * nb / np.maximum(na + nb, 1e-9), 0)


def correlation(data, a, b, w, lag=0):
    """Correlation of D between paired sections, pooled: the mean covariance over the root of the two mean variances, on the same cells."""
    steps = w.shape[1]
    var = covariance(data, np.arange(len(data.sections)), np.arange(len(data.sections)))
    return correlation_from(covariance(data, a, b, lag), var[a][:, :steps], var[b][:, lag:], w)


def correlation_from(cov, var_a, var_b, w):
    w = np.where(np.isfinite(cov[..., 0]) & np.isfinite(var_a[..., 0]) & np.isfinite(var_b[..., 0]), w, 0)
    return pooled(cov, w) / np.sqrt(pooled(var_a, w) * pooled(var_b, w))


def along_a_line(data, steps):
    """Pairs of sections `steps` apart on some line, the second one further along. Returns the indices and the road between their middles."""
    index = data.sections.select("section_id", "s")
    rows = (
        data.on_patterns.join(index, on="section_id", how="left").sort("pattern_id", "from_sequence")
        .with_columns(middle=pl.col("from_m") + pl.col("length_m") / 2)
        .with_columns(
            s2=pl.col("s").shift(-steps).over("pattern_id"), middle2=pl.col("middle").shift(-steps).over("pattern_id"),
            unbroken=pl.col("from_sequence").shift(-steps).over("pattern_id") - pl.col("from_sequence") == steps,
        )
        .filter(pl.col("s").is_not_null(), pl.col("s2").is_not_null(), "unbroken", pl.col("s") != pl.col("s2"))
        .group_by("s", "s2", maintain_order=True).agg(road_m=(pl.col("middle2") - pl.col("middle")).min())
    )  # fmt: skip
    return rows["s"].to_numpy().astype(int), rows["s2"].to_numpy().astype(int), rows["road_m"].to_numpy()


def _ends(data):
    patterns = data.patterns.unique("stop_code", keep="first", maintain_order=True)
    metres = to_metres(patterns["stop_lat"].to_numpy(), patterns["stop_lon"].to_numpy())
    where = {int(c): m for c, m in zip(patterns["stop_code"], metres)}
    return (np.array([where[int(c)] for c in data.sections[k]]) for k in ("from_code", "to_code"))


def opposite(data, within_m=100):
    """The two directions of one street: each starts near where the other ends."""
    start, end = _ends(data)
    pairs = [(i, j) for i in range(len(start)) for j in np.flatnonzero((np.abs(start - end[i]).max(1) < within_m) & (np.abs(end - start[i]).max(1) < within_m)) if i < j]
    return tuple(np.array(pairs).T)


def without_a_common_line(data, low_m, high_m, n, seed=0):
    """Random pairs of sections whose middles are this far apart in a straight line, and which no line drives both."""
    start, end = _ends(data)
    middle = (start + end) / 2
    lines = data.on_patterns.join(data.sections.select("section_id", "s"), on="section_id")
    drives = {}
    for s, p in lines.select("s", "pattern_id").rows():
        drives.setdefault(s, set()).add(p)
    rng, pairs = np.random.default_rng(seed), []
    for i in rng.permutation(np.tile(np.arange(len(middle)), max(1, 2 * n // len(middle)))):
        d = np.hypot(*(middle - middle[i]).T)
        near = np.flatnonzero((d >= low_m) & (d < high_m))
        if len(near):
            j = rng.choice(near)
            if j != i and not drives[i] & drives[j]:
                pairs.append((i, j))
        if len(pairs) >= n:
            break
    return tuple(np.array(pairs).T)


def pooled(values, w):
    """Weighted mean over the first two axes, per left-out day."""
    ok = np.isfinite(values) & (w[..., None] > 0)
    return np.where(ok, values, 0).reshape(-1, values.shape[-1]).T @ w.reshape(-1) / (ok * w[..., None]).reshape(-1, values.shape[-1]).sum(0)


def jackknife(per_drop):
    """Estimate and standard error from leaving out one day at a time: `per_drop` holds the estimate from all days, then one per day left out."""
    import stretches  # here, not above: stretches imports this module's constants

    return per_drop[0], float(stretches.jackknife(per_drop[1:]))

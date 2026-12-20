"""Travel times of every bus over stretches of 1, 3 and 8 sections in a row, and the preparation that every analysis of them shares.

The cache. One file per run length, date and group of stretches: data/analysis/stretches/k={k}/bucket={b:02d}/{date}.parquet.
A stretch belongs to the group of the stop where it starts (stop code modulo BUCKETS), so all buses of a stretch, over all days,
are in the files of one group, and an analysis of some of the stretches reads only their groups. A date is built once, and built
again only when its input tables are newer than it, or when the code that builds it changes (`ensure`). The files keep the pattern
and stop sequence, not the section number: section numbers are a running count over all patterns and change when new days bring
new patterns, so they are attached when the files are read (`read`), from one numbering per run (`sections`).

The preparation (`prepare`), the same everywhere:
  x, lx        the travel time, cut at CAP times the stretch's median (or its inverse), and its log
  n_cell       buses of the stretch in the same half hour of the same day
  others       the mean log time of the OTHER buses of that half hour; off = lx - others, cut at +-1.5 (half hours of >= LEAST_CELL)
  level        the usual log time of the stretch at each half hour of the day: the mean over days of that half hour's mean, each day
               counting the same; only half hours of the day with at least LEAST_PER_DAY buses a day on average
  free         the stretch's free road: the 10th percentile of these usual levels over the half hours of the day (stretches with at
               least LEAST_BINS such half hours). Not the 10th percentile of single half hours on single days: those rest on as few
               as 5 buses, and the 10th percentile of noisy means falls below the true free time by an amount that depends on how
               many buses a stretch has
  now, state   the congestion of the bus's half hour, exp(others - free), from the others only, so that a bus's own slowness never
               sets its level; in classes cut at STATES (half hours of >= LEAST_IN buses). For anything about one bus given the
               congestion (its distribution, a forecast of it).
  cell_now, cell_state   the congestion of the half hour itself, from the mean of all its buses: one level for the whole half hour.
               For anything measured inside a half hour (the spread between its buses, pairs of buses, a bus against the others of its
               half hour). The per-bus level would split a half hour near a class boundary, the slow buses one class lower (their
               others are faster) and the fast ones one class higher, and that biases every within-half-hour measure by level.
  road_now, road_state, road_n   (`around`, after `prepare`) the road's congestion around a bus: the mean log time of the other buses of the
               stretch that started within AROUND_MIN minutes before or after it, over the free road; only where at least AROUND_LEAST
               other buses are in that window. The bus itself is left out, so that its own luck never sets its level. A window centred on the bus does
               not cut a jam at a half-hour boundary. For describing buses on a road at a known congestion. Not for forecasts: it uses
               buses after the bus (a forecast uses `last_buses`).
Usual congestion (`usual`): exp(level - free), per stretch and half hour of the day.
Halves of the days: the place of a day in the list of days, odd or even (`held_out` learns on one and gives the other).
"""

import fcntl
import functools
import hashlib
import inspect
import json
import os
from pathlib import Path

import polars as pl
from departures import BIN_MIN, CAP, FIRST_MIN, LAST_MIN, LEAST_BINS, LEAST_PER_DAY
from pandera.typing.polars import DataFrame

from transit.config import DATA_DIR
from transit.days import local_wall_clock
from transit.schemas import Passage, Pattern, Ride, Section, StopPairTime
from transit.sections import find_sections
from transit.store import day_path, read_day, read_patterns

ROOT = DATA_DIR / "analysis" / "stretches"
RUNS, BUCKETS = (1, 3, 8), 32
LEAST_CELL, LEAST_IN = 4, 5  # buses of a half hour on a day: to compare a bus with the others / to tell the half hour's congestion
STATES = [1.1, 1.25, 1.5, 1.8, 2.5]
STATE_NAMES = ["under 1.1", "1.1–1.25", "1.25–1.5", "1.5–1.8", "1.8–2.5", "over 2.5"]
USUAL = [1.1, 1.25, 1.5, 1.8]
USUAL_NAMES = ["under 1.1", "1.1–1.25", "1.25–1.5", "1.5–1.8", "over 1.8"]
INPUTS = (StopPairTime, Ride, Passage)
PIECES = 8  # analyses that cannot hold all stretches at once take them in this many pieces (`pieces`)


@functools.cache
def patterns() -> DataFrame[Pattern]:
    """The stop patterns, read once per run: new days can add patterns while a run goes on, and every part of one run must number the
    sections the same way."""
    return read_patterns()


@functools.cache
def sections() -> DataFrame[Section]:
    """The sections of every pattern (`find_sections`), numbered once per run (see `patterns`)."""
    return find_sections(patterns())


def _sections_of_day(day) -> pl.DataFrame:
    """Every bus over every section on one day: travel time, length, the report gaps at both ends, the minute of the day it started."""
    known = sections().select("pattern_id", "from_sequence", "from_code", "length_m")
    at = local_wall_clock(pl.col("stop_time"))
    passed = read_day(Passage, day).select("ride_id", "stop_time", from_sequence="stop_sequence", gap0="report_gap_s")
    return (
        read_day(StopPairTime, day).filter(pl.col("travel_s") > 0)
        .join(read_day(Ride, day).filter(pl.col("mode") == "bus").select("ride_id", "line_key"), on="ride_id")
        .join(known, on=["pattern_id", "from_sequence"])
        .join(passed, on=["ride_id", "from_sequence"])
        .join(passed.select("ride_id", from_sequence=pl.col("from_sequence") - 1, gap1="gap0"), on=["ride_id", "from_sequence"])
        .select(
            "pattern_id", "from_code", "gap0", "gap1", date=pl.lit(str(day)), ride=pl.col("ride_id").hash(), line=pl.col("line_key").hash(), seq=pl.col("from_sequence").cast(pl.Int32),
            metres=pl.col("length_m").cast(pl.Float64), minute=at.dt.hour().cast(pl.Int32) * 60 + at.dt.minute(), t=pl.col("travel_s").cast(pl.Float64),
            start_s=pl.col("stop_time").dt.epoch("ms") / 1000,
        ).sort("ride", "seq")
    )  # fmt: skip


def _build_day(day) -> None:
    rides = _sections_of_day(day)
    ahead = lambda c, i: pl.col(c).shift(-i).over("ride")
    for k in RUNS:
        r = rides.with_columns(total=pl.col("t").cum_sum().over("ride"), length=pl.col("metres").cum_sum().over("ride"))
        r = r.with_columns(last=ahead("seq", k - 1) - pl.col("seq"), t=ahead("total", k - 1) - pl.col("total") + pl.col("t"),
                           metres=ahead("length", k - 1) - pl.col("length") + pl.col("metres"), gap1=ahead("gap1", k - 1))  # fmt: skip
        r = r.filter(pl.col("last") == k - 1)  # all hours are kept; `read` gives FIRST_MIN to LAST_MIN unless asked for all
        day_hours = pl.col("minute").is_between(FIRST_MIN, LAST_MIN, closed="left")
        r = r.select("date", "pattern_id", "seq", "from_code", "ride", "line", "minute", "start_s", pl.col("t", "metres", "gap0", "gap1").cast(pl.Float32),
                     bin=pl.when(day_hours).then((pl.col("minute") - FIRST_MIN) // BIN_MIN).cast(pl.Int32), bucket=(pl.col("from_code") % BUCKETS).cast(pl.Int32))  # fmt: skip
        for (b,), part in r.partition_by("bucket", as_dict=True).items():
            path = ROOT / f"k={k}" / f"bucket={b:02d}" / f"{day}.parquet"
            path.parent.mkdir(parents=True, exist_ok=True)
            partial = path.with_suffix(f".{os.getpid()}.partial")
            part.drop("bucket").sort("from_code", "pattern_id", "seq", "minute").write_parquet(partial)
            partial.rename(path)


_BUILT_BY = (_sections_of_day, _build_day, find_sections, local_wall_clock)  # the code whose change builds every date again
VERSION = hashlib.sha256(("".join(map(inspect.getsource, _BUILT_BY)) + pl.__version__ + str((RUNS, BUCKETS, FIRST_MIN, LAST_MIN, BIN_MIN))).encode()).hexdigest()[:12]


def _stamp(day) -> dict:
    return {"version": VERSION, "inputs": {s.__name__: day_path(s, day).stat().st_mtime for s in INPUTS}}


def ensure(days, say=print) -> None:
    """Builds the dates that are missing, older than their input tables, or built by other code."""
    (ROOT / "done").mkdir(parents=True, exist_ok=True)
    for day in days:
        done = ROOT / "done" / f"{day}.json"
        with open(ROOT / "done" / f"{day}.lock", "w") as lock:  # two runs at once: the second waits, then finds the date built
            fcntl.flock(lock, fcntl.LOCK_EX)
            if done.exists() and json.loads(done.read_text()) == _stamp(day):
                continue
            say(f"stretches: building {day}")
            done.unlink(missing_ok=True)  # a build that stops half way leaves the date unbuilt, not half built
            for old in ROOT.glob(f"k=*/bucket=*/{day}*"):
                old.unlink()
            _build_day(day)
            done.write_text(json.dumps(_stamp(day)))


def keys(k) -> pl.DataFrame:
    """The stretch of k sections that starts at each stop of each pattern, by the current section numbers."""
    s = sections().select("pattern_id", "section_id", seq=pl.col("from_sequence").cast(pl.Int32)).sort("pattern_id", "seq")
    if k == 1:
        return s.select("pattern_id", "seq", key=pl.col("section_id").cast(pl.UInt64))
    ahead = lambda c, i: pl.col(c).shift(-i).over("pattern_id")
    s = s.with_columns(last=ahead("seq", k - 1) - pl.col("seq"), key=pl.struct("section_id", *(ahead("section_id", i).alias(f"k{i}") for i in range(1, k))).hash())
    return s.filter(pl.col("last") == k - 1).select("pattern_id", "seq", "key")


keys_of = keys  # for use inside functions whose argument is called `keys`


def pieces(n: int = PIECES) -> list[list[int]]:
    """The groups of stretches split in n pieces, for analyses that take a piece at a time."""
    return [[b for b in range(BUCKETS) if b % n == p] for p in range(n)]


def read(k, days, buckets=None, columns=None, all_hours=False) -> pl.LazyFrame:
    """Every bus over stretches of k sections on these days (in these groups), with `key` (the stretch), `day` (its place in `days`) and
    `half` (odd or even place). Only buses that reached the first stop between FIRST_MIN and LAST_MIN (local time), unless `all_hours`
    (then `bin` is null outside those hours). `minute` is the local minute of the day, `start_s` the moment in seconds (epoch).
    `ensure(days)` must have built them."""
    groups = range(BUCKETS) if buckets is None else buckets
    files = [p for b in groups for d in days if (p := ROOT / f"k={k}" / f"bucket={b:02d}" / f"{d}.parquet").exists()]
    missing = [d for d in days if not (ROOT / "done" / f"{d}.json").exists()]
    if missing:
        raise RuntimeError(f"stretches not built for {missing[:3]}…: call stretches.ensure(days)")
    r = pl.scan_parquet(files).join(places(days), on="date").drop("date").join(keys(k).lazy(), on=["pattern_id", "seq"]).with_columns(half=pl.col("day") % 2)
    if not all_hours:
        r = r.filter(pl.col("bin").is_not_null())
    return r if columns is None else r.select(*dict.fromkeys(["key", "day", "half", *columns]))


def places(days) -> pl.LazyFrame:
    """Each date of `days` (as text) with its place in the list, `day`."""
    return pl.LazyFrame({"date": [str(d) for d in days], "day": list(range(len(days)))}, schema={"date": pl.String, "day": pl.Int32})


def levels(r: pl.LazyFrame, n_days: int) -> pl.LazyFrame:
    """Per stretch and half hour of the day: its usual level (see the module's text), its free road, and its usual congestion and class.
    `r` needs key, bin, day, lx."""
    cells = r.group_by("key", "bin", "day").agg(m=pl.col("lx").mean(), n=pl.len())
    level = cells.group_by("key", "bin").agg(level=pl.col("m").mean(), per_day=pl.col("n").sum() / n_days).filter(pl.col("per_day") >= LEAST_PER_DAY)
    free = level.group_by("key").agg(free=pl.col("level").quantile(0.1, "linear"), bins=pl.len()).filter(pl.col("bins") >= LEAST_BINS).drop("bins")
    level = level.join(free, on="key").with_columns(usual=(pl.col("level") - pl.col("free")).exp())
    return level.select("key", "bin", "level", "free", "usual", usual_class=pl.col("usual").cut(USUAL).to_physical().cast(pl.Int32))


def prepare(r: pl.LazyFrame, n_days: int) -> pl.LazyFrame:
    """The shared preparation (see the module's text): x, lx, n_cell, others, off, free, now, state, cell_now, cell_state, and the usual level and congestion
    of the half hour of the day (level, usual, usual_class; null where the half hour of the day has too few buses). Stretches without a
    free road (fewer than LEAST_BINS well-served half hours of the day) are dropped, so that every measure of an analysis rests on the
    same stretches; `others` and `off` are null in half hours of fewer than LEAST_CELL buses, `now` and `state` in those of fewer than
    LEAST_IN. `n_days`: how many days `r` covers (a day without buses counts as none, for the buses a day)."""
    r = with_others(r)
    lv = levels(r, n_days)
    r = r.join(lv.select("key", "free").unique("key"), on="key").join(lv.drop("free"), on=["key", "bin"], how="left")
    enough = pl.col("n_cell") >= LEAST_IN
    now = pl.when(enough).then((pl.col("others") - pl.col("free")).exp())
    cell_now = pl.when(enough).then((pl.col("lx").mean().over("key", "bin", "day") - pl.col("free")).exp())
    return r.with_columns(now=now, cell_now=cell_now).with_columns(state=state_of(pl.col("now")), cell_state=state_of(pl.col("cell_now")))


AROUND_MIN, AROUND_LEAST = 15, 6  # the window around a bus, each way, and the buses it must hold


def around(r: pl.DataFrame, minutes: float = AROUND_MIN, least: int = AROUND_LEAST) -> pl.DataFrame:
    """Adds road_now, road_state and road_n (see the module's text). `r` needs key, day, start_s, lx and free."""
    import numpy as np

    r = r.sort("key", "day", "start_s")
    group = r.select(g=pl.struct("key", "day").rank("dense"))["g"].to_numpy().astype(np.float64)
    t = group * 1e7 + (r["start_s"].to_numpy() - r["start_s"].min())  # days apart by far more than the window, so windows never cross groups
    assert np.all(np.diff(t) >= 0) and (r["start_s"].max() - r["start_s"].min()) < 1e7
    lo, hi = np.searchsorted(t, t - 60 * minutes, "left"), np.searchsorted(t, t + 60 * minutes, "right")
    total = np.concatenate([[0.0], np.cumsum(r["lx"].to_numpy())])
    n = hi - lo
    n = n - 1  # the bus itself is left out: then its own luck cannot set its level at all
    mean = (total[hi] - total[lo] - r["lx"].to_numpy()) / np.maximum(n, 1)
    now = pl.when(pl.col("road_n") >= least).then((pl.col("road_lx") - pl.col("free")).exp())
    return r.with_columns(road_n=pl.Series(n, dtype=pl.Int32), road_lx=pl.Series(mean)).with_columns(road_now=now).with_columns(road_state=state_of(pl.col("road_now"))).drop("road_lx")


def with_others(r: pl.LazyFrame, medians: pl.LazyFrame | None = None) -> pl.LazyFrame:
    """x, lx, n_cell, others and off (see the module's text), without the free road. The cap is at CAP times the median of the buses in
    `r`, or of `medians` (key, middle) when given (to cap a single day as all days are capped)."""
    cell = ["key", "bin", "day"]
    if medians is not None:
        r = r.join(medians, on="key", how="left")
    middle = pl.col("middle") if medians is not None else pl.col("t").median().over("key")
    r = r.with_columns(x=pl.col("t").cast(pl.Float64).clip(middle / CAP, middle * CAP)).with_columns(lx=pl.col("x").log(), n_cell=pl.len().over(cell))
    others = (pl.col("lx").sum().over(cell) - pl.col("lx")) / (pl.col("n_cell") - 1)
    r = r.with_columns(others=pl.when(pl.col("n_cell") >= LEAST_CELL).then(others)).with_columns(off=(pl.col("lx") - pl.col("others")).clip(-1.5, 1.5))
    return r.drop("middle") if medians is not None else r


def middles(k, days) -> pl.DataFrame:
    """The median travel time of every stretch of k sections over all `days` (key, middle): to cap one day as all days are capped
    (`with_others(..., medians)`)."""
    return pl.concat([read(k, days, b, ["t"]).group_by("key").agg(middle=pl.col("t").median()).collect() for b in pieces()])


def state_of(now: pl.Expr) -> pl.Expr:
    """The class of a congestion (1 = free road), cut at STATES: 0 for under 1.1 ... 5 for over 2.5."""
    return now.cut(STATES).to_physical().cast(pl.Int32)


def held_out(r: pl.LazyFrame, by: list[str], value: str, name: str, steady: float = 0.0, least: int = 1) -> pl.LazyFrame:
    """Adds `name`: the mean of `value` per `by`, learnt on the other half of the days, drawn towards 0 by `steady` buses (sum / (count +
    steady)); null where the other half has fewer than `least` buses. Adds `n_{name}`, the buses it was learnt from."""
    m = r.group_by(*by, "half").agg(s=pl.col(value).sum(), c=pl.len())
    m = m.select(*by, half=1 - pl.col("half"), **{name: pl.when(pl.col("c") >= least).then(pl.col("s") / (pl.col("c") + steady)), f"n_{name}": pl.col("c")})
    return r.join(m, on=[*by, "half"], how="left")


def gaps(day) -> pl.DataFrame:
    """For every bus at the start of every section on one day: minutes since the last bus of its line, and of any line, at that stop of
    that section (exact stop times), and the two-hour part of the day for usual gaps."""
    known = sections().select("pattern_id", "from_sequence", "section_id")
    r = read_day(Passage, day).filter(pl.col("status") == "timed").join(known, left_on=["pattern_id", "stop_sequence"], right_on=["pattern_id", "from_sequence"])
    r = r.join(read_day(Ride, day).filter(pl.col("mode") == "bus").select("ride_id", "line_key"), on="ride_id").sort("section_id", "stop_time", "ride_id")
    minutes = lambda *over: pl.col("stop_time").diff().over(*over).dt.total_milliseconds() / 60000
    at = local_wall_clock(pl.col("stop_time"))
    return r.select("section_id", "line_key", part=(at.dt.hour().cast(pl.Int32) * 60 + at.dt.minute()) // GAP_PART_MIN, ride=pl.col("ride_id").hash(),
                    seq=pl.col("stop_sequence").cast(pl.Int32), line_gap=minutes("section_id", "line_key").clip(0, LONGEST_GAP_MIN), any_gap=minutes("section_id"))  # fmt: skip


LONGEST_GAP_MIN, GAP_PART_MIN = 90, 120  # longer gaps count as this; the usual gap of a line is taken per two hours of the day


def usual_gaps(days) -> list[pl.DataFrame]:
    """The middle gap of each line at each section per two hours of the day, from each half of the days apart: [from even, from odd]."""
    by = ["section_id", "line_key", "part"]
    one_half = lambda h: pl.concat([gaps(day).drop_nulls("line_gap").select(*by, pl.col("line_gap").cast(pl.Float32)) for day in days[h::2]])
    return [one_half(h).group_by(by).agg(usual_gap=pl.col("line_gap").median(), seen=pl.len()).filter(pl.col("seen") >= 10).drop("seen") for h in (0, 1)]


BEFORE = (2, 7)  # the ride so far: sections 2 to 6 before this one; the one just before shares a stop time with this one, so an error in
# that stop time would be in both and look like a ride that stays slow
STEADY = 20  # a line's usual offset counts fully only when it rests on many more buses than this


def _features_dir(days):
    code = Path(__file__).read_bytes()  # any change to this module, or to a day's tables, builds the features again
    stamps = [_stamp(day) | {"Passage": day_path(Passage, day).stat().st_mtime} for day in days]
    return ROOT / "features" / hashlib.sha256(code + json.dumps([VERSION, list(map(str, days)), stamps]).encode()).hexdigest()[:12]


def features(days, say=print) -> None:
    """Per date and bus at the start of each section, for these days (built once per list of days): how much slower than its line the
    same bus was on the sections BEFORE (`behind`, in logs, its line's usual offset learnt on the other half of the days), the minutes
    since the last bus of its own line and of any line at that stop (exact stop times), and the first as a part of that line's usual gap
    there (`line_ratio`, the usual from the other half). Read with `read_features`."""
    out = _features_dir(days)
    if (out / "done").exists():
        return
    out.mkdir(parents=True, exist_ok=True)
    say("stretches: features of the buses")
    by = ["key", "line", "bin"]
    sums = []
    for b in pieces():  # the line's usual offset on each section, per half of the days
        r = with_others(read(1, days, b, ["t", "bin", "line", "ride", "seq"]))
        sums.append(r.filter(pl.col("off").is_not_null()).group_by(*by, "half").agg(s=pl.col("off").sum(), c=pl.len()).collect())
    middle = middles(1, days).lazy()  # each section's median over all days, to cap each day the same way
    usual_line = pl.concat(sums).select(*by, half=1 - pl.col("half"), line_usual=pl.col("s") / (pl.col("c") + STEADY))
    usual_gap = usual_gaps(days)
    for d, day in enumerate(days):
        r = with_others(read(1, [day], None, ["t", "bin", "line", "ride", "seq"]), middle).with_columns(half=pl.lit(d % 2, pl.Int32))
        own = r.join(usual_line.lazy(), on=[*by, "half"], how="left").select("ride", "seq", own=pl.col("off") - pl.col("line_usual").fill_null(0)).collect().sort("ride", "seq")
        earlier = [pl.col("own").shift(i).over("ride") for i in range(*BEFORE)]
        own = own.with_columns(behind=pl.mean_horizontal(*earlier), known=pl.sum_horizontal(*(e.is_not_null() for e in earlier)),
                               whole=pl.col("seq") - pl.col("seq").shift(BEFORE[1] - 1).over("ride") == BEFORE[1] - 1)  # fmt: skip
        own = own.with_columns(whole=pl.col("whole") & (pl.col("known") == BEFORE[1] - BEFORE[0]))  # all of those sections, each with its others
        g = gaps(day).join(usual_gap[1 - d % 2], on=["section_id", "line_key", "part"], how="left")
        g = g.select("ride", "seq", "line_gap", "any_gap", line_ratio=pl.col("line_gap") / pl.col("usual_gap").clip(1))
        f = g.join(own.select("ride", "seq", behind=pl.when("whole").then(pl.col("behind"))), on=["ride", "seq"], how="full", coalesce=True)
        f.with_columns(date=pl.lit(str(day))).write_parquet(out / f"{day}.parquet")
    (out / "done").write_text("")
    import shutil

    for old in sorted((ROOT / "features").iterdir(), key=lambda p: p.stat().st_mtime)[:-3]:  # keep the three latest lists of days
        shutil.rmtree(old)


def read_features(days) -> pl.LazyFrame:
    """The features of `features(days)`, with `day` (place in `days`), to join on day, ride, seq (seq: the stop where a stretch starts)."""
    out = _features_dir(days)
    if not (out / "done").exists():
        raise RuntimeError("features not built for these days: call stretches.features(days)")
    return pl.scan_parquet(out / "*.parquet").join(places(days), on="date").drop("date")


ROAD, ROAD_MIN = 3, 30  # the last buses: up to this many, at most this many minutes before


def last_buses(value: str) -> pl.Expr:
    """The mean of `value` over the last ROAD buses on the same stretch and day that started 1 to ROAD_MIN minutes before this one (null if
    none). The frame must be sorted by key, day, minute."""
    last = [pl.when((pl.col("minute") - pl.col("minute").shift(i).over("key", "day")).is_between(1, ROAD_MIN)).then(pl.col(value).shift(i).over("key", "day")) for i in range(1, ROAD + 1)]
    return pl.mean_horizontal(*last)


def jackknife(estimates, axis=0):
    """The standard error from leave-one-block-out estimates."""
    import numpy as np

    v = np.asarray(estimates, float)
    n = v.shape[axis]
    return np.sqrt((n - 1) / n * ((v - v.mean(axis, keepdims=True)) ** 2).sum(axis))


def signed_root(v):
    """A variance as a typical size: its square root, keeping the sign of a negative estimate."""
    import numpy as np

    return np.sign(v) * np.sqrt(np.abs(v))


def stretch_names(k, keys) -> dict:
    """The first and last stop of each stretch of k sections, by name."""
    names = stop_names()
    ends = sections().select("pattern_id", seq=pl.col("from_sequence").cast(pl.Int32), first="from_code", last="to_code")
    where = keys_of(k).filter(pl.col("key").is_in(list(keys))).unique("key")
    first = where.join(ends.select("pattern_id", "seq", "first"), on=["pattern_id", "seq"])
    both = first.join(ends.select("pattern_id", "last", seq=pl.col("seq") - (k - 1)), on=["pattern_id", "seq"])
    return {key: (names.get(a, str(a)), names.get(b, str(b))) for key, a, b in both.select("key", "first", "last").rows()}


def stop_names() -> dict[int, str]:
    """Stop code to its name."""
    return dict(patterns().group_by("stop_code").agg(pl.col("stop_name").first()).iter_rows())

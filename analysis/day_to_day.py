"""How much does the travel time of a section, at the same hour, differ between days?

Few buses drive a section in one hour of one day, so part of any difference is chance. Each day's buses are split in two halves at
random. Chance differs between the halves; a real difference between days shows in both, so their covariance measures it alone.

uv run python analysis/day_to_day.py --days 2026-12-01 2026-12-02 ...
"""

import numpy as np
import polars as pl

from transit.days import days_from_command_line, local_wall_clock
from transit.schemas import Passage, Ride, StopPairTime
from transit.sections import find_sections
from transit.store import read_day, read_patterns

LEAST = 3  # buses in each half


def buses(day, sections):
    at = local_wall_clock(pl.col("stop_time"))
    return (
        read_day(StopPairTime, day).filter(pl.col("travel_s") > 0)
        .join(read_day(Ride, day).filter(pl.col("mode") == "bus").select("ride_id"), on="ride_id", how="semi")
        .join(sections.select("pattern_id", "from_sequence", "section_id"), on=["pattern_id", "from_sequence"])
        .join(read_day(Passage, day).select("ride_id", "stop_time", from_sequence="stop_sequence"), on=["ride_id", "from_sequence"])
        .select("section_id", hour=at.dt.hour().cast(pl.Int64), day=pl.lit(day), half=(pl.col("ride_id").hash(1) % 2).cast(pl.Int8), x=pl.col("travel_s").log())
    )  # fmt: skip


def main():
    days = days_from_command_line(__doc__)
    sections = find_sections(read_patterns())
    rides = pl.concat([buses(d, sections) for d in days])
    halves = (
        rides.group_by("section_id", "hour", "day", "half").agg(m=pl.col("x").mean(), n=pl.len()).filter(pl.col("n") >= LEAST)
        .pivot("half", index=["section_id", "hour", "day"], values=["m", "n"]).drop_nulls()
        .with_columns(days=pl.len().over("section_id", "hour")).filter(pl.col("days") >= 0.7 * len(days))
    )  # fmt: skip
    cell = ["section_id", "hour"]
    away = halves.with_columns(a=pl.col("m_0") - pl.col("m_0").mean().over(cell), b=pl.col("m_1") - pl.col("m_1").mean().over(cell))
    away = away.with_columns(free=1 - 1 / pl.col("days"))  # the mean of few days is drawn towards each of them
    away = away.with_columns(city=((pl.col("a") + pl.col("b")) / 2).mean().over("hour", "day"))
    print(f"{len(days)} days, {away.select(cell).unique().height:,} section-hours\n")
    print("Typical difference of one day from the average day, same section and hour (log, about a share)")
    print("hour  measured  real  of which whole city  buses per half  sections")
    for h in [*range(6, 24)]:
        g = away.filter(pl.col("hour") == h)
        if g.height < 500:
            continue
        a, b, f, c = (g[k].to_numpy() for k in ("a", "b", "free", "city"))
        sd = lambda v: np.sqrt(max(v, 0))
        print(f"{h:02d}    {sd(np.mean(((a + b) / 2) ** 2 / f)):.3f}     {sd(np.mean(a * b / f)):.3f}  {sd(np.mean(c**2 / f)):.3f}                {(g['n_0'].mean() + g['n_1'].mean()) / 2:.1f}             {g['section_id'].n_unique()}")
    table = away.group_by("day", "hour").agg(pl.col("city").first()).pivot("hour", index="day", values="city", sort_columns=True).sort("day")
    print("\nThe whole city, against the average day, %")
    print("            " + " ".join(f"{h:>4}" for h in range(6, 23)))
    for row in table.iter_rows(named=True):
        print(f"{row['day']:%a %d %b}  " + " ".join(f"{100 * (np.exp(row[str(h)]) - 1):+4.0f}" if row.get(str(h)) is not None else "   ." for h in range(6, 23)))


main()

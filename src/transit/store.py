"""Typed reading and writing of the Parquet tables. Both directions validate the schema."""

from collections.abc import Iterable
from datetime import date
from pathlib import Path

import pandera.polars as pa
import polars as pl
from pandera.typing.polars import DataFrame

from transit import schemas as s
from transit.config import DERIVED_DIR, RAW_DIR

_PLACES: dict[type[pa.DataFrameModel], tuple[Path, str]] = {
    s.Location: (RAW_DIR, "locations"),
    s.Ride: (RAW_DIR, "rides"),
    s.RideStop: (RAW_DIR, "ride_stops"),
    s.PlannedRide: (RAW_DIR, "planned_rides"),
    s.Position: (DERIVED_DIR, "positions"),
    s.CleaningAction: (DERIVED_DIR, "cleaning"),
    s.Passage: (DERIVED_DIR, "passages"),
    s.DistanceOffset: (DERIVED_DIR, "offsets"),
    s.PassageCheck: (DERIVED_DIR, "passage_check"),
    s.RideQuality: (DERIVED_DIR, "ride_quality"),
    s.PlannedCoverage: (DERIVED_DIR, "planned_coverage"),
    s.StopPairTime: (DERIVED_DIR, "pair_times"),
}
RAW_TABLES = [s.Location, s.Ride, s.RideStop, s.PlannedRide]


def day_path(schema: type[pa.DataFrameModel], day: date) -> Path:
    folder, name = _PLACES[schema]
    return folder / day.isoformat() / f"{name}.parquet"


def has_raw(day: date) -> bool:
    return all(day_path(t, day).exists() for t in RAW_TABLES)


def available_days(schema: type[pa.DataFrameModel]) -> list[date]:
    folder, name = _PLACES[schema]
    return sorted(date.fromisoformat(p.parent.name) for p in folder.glob(f"*/{name}.parquet"))


def read_table[S: pa.DataFrameModel](schema: type[S], path: Path) -> DataFrame[S]:
    return schema.validate(pl.read_parquet(path))


def write_table[S: pa.DataFrameModel](schema: type[S], path: Path, df: DataFrame[S]) -> None:
    schema.validate(df)
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(".partial")
    df.write_parquet(partial)
    partial.rename(path)  # an interrupted write never looks like a finished table


def read_day[S: pa.DataFrameModel](schema: type[S], day: date) -> DataFrame[S]:
    return read_table(schema, day_path(schema, day))


def read_days[S: pa.DataFrameModel](schema: type[S], days: Iterable[date]) -> DataFrame[S]:
    return schema.validate(pl.concat([pl.read_parquet(day_path(schema, d)) for d in days]))


def read_rows[S: pa.DataFrameModel](schema: type[S], days: Iterable[date], condition: pl.Expr) -> DataFrame[S]:
    """Only the rows that match, without loading the whole tables."""
    found = [pl.scan_parquet(day_path(schema, d)).filter(condition) for d in days]
    return schema.validate(pl.concat(found).collect()) if found else schema.empty()


def write_day[S: pa.DataFrameModel](schema: type[S], day: date, df: DataFrame[S]) -> None:
    write_table(schema, day_path(schema, day), df)

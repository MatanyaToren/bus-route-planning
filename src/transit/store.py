"""Typed reading and writing of the derived Parquet tables. Both directions validate the schema."""

from collections.abc import Iterable
from datetime import date
from pathlib import Path

import pandera.polars as pa
import polars as pl
from pandera.typing.polars import DataFrame

from transit import schemas as s
from transit.config import DERIVED_DIR

PATTERNS_PATH = DERIVED_DIR / "patterns.parquet"
ROADS_PATH = DERIVED_DIR / "roads.parquet"
BY_PLACE_DIR = DERIVED_DIR / "passages" / "by_place"

# One file per day in each folder.
_FOLDERS: dict[type[pa.DataFrameModel], str] = {
    s.Location: "locations",
    s.Ride: "rides",
    s.PlannedRide: "planned_rides",
    s.Position: "positions",
    s.CleaningAction: "cleaning",
    s.Passage: "passages/by_line",
    s.HiddenReport: "hidden_reports",
    s.StopHiddenReport: "hidden_at_stops",
    s.RideQuality: "ride_quality",
    s.PlannedCoverage: "planned_coverage",
    s.StopPairTime: "pair_times",
}


def day_path(schema: type[pa.DataFrameModel], day: date) -> Path:
    return DERIVED_DIR / _FOLDERS[schema] / f"{day.isoformat()}.parquet"


def available_days(schema: type[pa.DataFrameModel]) -> list[date]:
    return sorted(date.fromisoformat(p.stem) for p in (DERIVED_DIR / _FOLDERS[schema]).glob("*.parquet"))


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


def read_patterns() -> DataFrame[s.Pattern]:
    return read_table(s.Pattern, PATTERNS_PATH) if PATTERNS_PATH.exists() else s.Pattern.empty()


@pa.check_types
def add_patterns(new: DataFrame[s.Pattern]) -> None:
    both = pl.concat([read_patterns(), new]).unique(["pattern_id", "stop_sequence"], keep="first")
    write_table(s.Pattern, PATTERNS_PATH, s.Pattern.validate(both.sort("pattern_id", "stop_sequence")))


def read_road(pattern_id: int) -> DataFrame[s.RoutePoint]:
    found = pl.scan_parquet(ROADS_PATH).filter(pl.col("pattern_id") == pattern_id)
    return s.RoutePoint.validate(found.collect().sort("point"))


@pa.check_types
def add_roads(new: DataFrame[s.RoutePoint]) -> None:
    old = read_table(s.RoutePoint, ROADS_PATH) if ROADS_PATH.exists() else s.RoutePoint.empty()
    unseen = new.filter(~pl.col("pattern_id").is_in(old["pattern_id"].unique().implode()))
    write_table(s.RoutePoint, ROADS_PATH, s.RoutePoint.validate(pl.concat([old, unseen]).sort("pattern_id", "point")))

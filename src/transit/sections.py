"""The road between consecutive stops, shared by every line that drives it, and how fast buses drive it through the day."""

import numpy as np
import pandera.polars as pa
import polars as pl
from pandera.typing.polars import DataFrame

from transit.days import local_wall_clock
from transit.quality import SAME_ROAD_M
from transit.route import Floats, to_lat_lon, to_metres
from transit.schemas import Passage, Pattern, Ride, RoutePoint, Section, SectionPoint, SectionTime, StopPairTime

SHORTEST_M = 50.0  # over less, the time is mostly noise
BIN_MIN = 10
CORNER_M = 3.0  # corners closer than this to a straight line are dropped from the map
SIDE_M = 5.0  # drawn this far to the right, so that the two directions of a street do not cover each other


@pa.check_types
def find_sections(patterns: DataFrame[Pattern]) -> DataFrame[Section]:
    """The first stop of a pattern is left out: its time is a departure, not an arrival."""
    after = lambda c: pl.col(c).shift(-1).over("pattern_id")
    pairs = (
        patterns.sort("pattern_id", "stop_sequence")
        .select(
            "pattern_id", from_sequence="stop_sequence", from_code="stop_code", to_code=after("stop_code"), from_m="along_road_m",
            length_m=after("along_road_m") - pl.col("along_road_m"), first=pl.col("stop_sequence") == pl.col("stop_sequence").min().over("pattern_id"),
        )
        .filter(~pl.col("first"), pl.col("length_m") >= SHORTEST_M)
        .sort("from_code", "to_code", "length_m", "pattern_id", "from_sequence")
    )  # fmt: skip
    other = (pl.struct("from_code", "to_code") != pl.struct("from_code", "to_code").shift()) | (pl.col("length_m").diff() > SAME_ROAD_M)
    return Section.validate(pairs.with_columns(section_id=other.fill_null(True).cum_sum().cast(pl.Int64)).select(Section.empty().columns))


def _main_corners(line: Floats) -> Floats:
    """Douglas-Peucker: the corners needed to stay within CORNER_M of the line."""
    keep = np.zeros(len(line), dtype=bool)
    keep[[0, -1]] = True
    todo = [(0, len(line) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        chord, away = line[b] - line[a], line[a + 1 : b] - line[a]
        length = float(np.hypot(*chord))
        off = np.abs(chord[0] * away[:, 1] - chord[1] * away[:, 0]) / length if length > 1 else np.hypot(away[:, 0], away[:, 1])
        far = int(off.argmax())
        if off[far] > CORNER_M:
            keep[a + 1 + far] = True
            todo += [(a, a + 1 + far), (a + 1 + far, b)]
    return line[keep]


def _to_the_right(line: Floats) -> Floats:
    ahead = np.gradient(line, axis=0)
    return line + SIDE_M * np.column_stack([ahead[:, 1], -ahead[:, 0]]) / np.maximum(np.hypot(ahead[:, 0], ahead[:, 1]), 1e-9)[:, None]


@pa.check_types
def section_roads(sections: DataFrame[Section], roads: DataFrame[RoutePoint]) -> DataFrame[SectionPoint]:
    """Each section as a line on the map, cut out of the road of one pattern that drives it."""
    examples = sections.sort("section_id", "pattern_id").unique("section_id", keep="first", maintain_order=True)
    corners_of = {
        int(p): to_metres(g["lat"].to_numpy(), g["lon"].to_numpy())  # pyright: ignore[reportArgumentType]
        for (p,), g in roads.join(examples.select("pattern_id").unique(), on="pattern_id", how="semi").sort("pattern_id", "point").group_by("pattern_id")
    }
    found: list[tuple[int, Floats]] = []
    for (p,), some in examples.group_by("pattern_id", maintain_order=True):
        corners = corners_of[int(p)]  # pyright: ignore[reportArgumentType]
        along = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(corners, axis=0).T))])
        for section, begin, length in some.select("section_id", "from_m", "length_m").rows():
            ends = np.array([begin, begin + length])
            edge = np.column_stack([np.interp(ends, along, corners[:, 0]), np.interp(ends, along, corners[:, 1])])
            inside = corners[(along > begin) & (along < begin + length)]
            found.append((section, _to_the_right(_main_corners(np.vstack([edge[:1], inside, edge[1:]])))))
    lat, lon = to_lat_lon(np.vstack([line for _, line in found]))
    sizes = np.array([len(line) for _, line in found])
    return SectionPoint.validate(
        pl.DataFrame(
            {
                "section_id": np.repeat([s for s, _ in found], sizes),
                "point": np.concatenate([np.arange(n) for n in sizes]),
                "lat": lat.round(6),
                "lon": lon.round(6),
            }
        )
    )


@pa.check_types
def section_times(
    pairs: DataFrame[StopPairTime], passages: DataFrame[Passage], rides: DataFrame[Ride], sections: DataFrame[Section]
) -> DataFrame[SectionTime]:
    """Buses only: light rail has its own track."""
    at = local_wall_clock(pl.col("stop_time"))
    minute = (at.dt.hour().cast(pl.Int64) * 60 + at.dt.minute() - 240) % 1440 + 240
    return SectionTime.validate(
        pairs.filter(pl.col("travel_s") > 0)
        .join(rides.filter(pl.col("mode") == "bus").select("ride_id"), on="ride_id", how="semi")
        .join(sections.select("pattern_id", "from_sequence", "section_id"), on=["pattern_id", "from_sequence"])
        .join(passages.select("ride_id", "stop_time", from_sequence="stop_sequence"), on=["ride_id", "from_sequence"])
        .group_by("section_id", minute=(minute // BIN_MIN * BIN_MIN).cast(pl.Int64))
        .agg(rides=pl.len().cast(pl.Int64), road_m=pl.col("road_length_m").sum(), travel_s=pl.col("travel_s").sum())
    )

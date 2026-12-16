"""Places GPS reports on the road their line follows."""

import numpy as np
from numpy.typing import NDArray

from transit.config import KM_PER_DEGREE_LAT, KM_PER_DEGREE_LON

type Floats = NDArray[np.float64]

PIECE_M = 25.0


def to_metres(lat: Floats, lon: Floats) -> Floats:
    """Flat east-north coordinates. Within Israel the error is far below that of GPS."""
    return np.column_stack([lon * KM_PER_DEGREE_LON * 1000, lat * KM_PER_DEGREE_LAT * 1000])


def to_lat_lon(points: Floats) -> tuple[Floats, Floats]:
    return points[:, 1] / (KM_PER_DEGREE_LAT * 1000), points[:, 0] / (KM_PER_DEGREE_LON * 1000)


class Path:
    """A road as a chain of short straight pieces. Order is enforced between pieces, not inside one."""

    def __init__(self, corners: Floats) -> None:
        step = np.diff(corners, axis=0)
        length = np.hypot(step[:, 0], step[:, 1])
        cuts = np.ceil(length / PIECE_M).astype(np.int64)  # 0 for a repeated corner, which disappears
        which = np.repeat(np.arange(len(cuts)), cuts)
        nth = np.arange(len(which)) - np.repeat(np.cumsum(cuts) - cuts, cuts)
        self.step = step[which] / cuts[which][:, None]
        self.start = corners[which] + nth[:, None] * self.step
        self.length = length[which] / cuts[which]
        self.start_m = np.concatenate([[0.0], np.cumsum(self.length)[:-1]])


def place_on_road(points: Floats, road: Path) -> tuple[Floats, Floats]:
    """Distance along the road, and distance from it, for points in the order they were visited.

    A vehicle only moves forward along its route. Among all forward-only placements, this takes the one
    with the least total squared distance from the road. So a route that uses a street twice is placed on
    the right pass, and a single wild report does not drag the others along.
    """
    if len(points) == 0 or len(road.length) == 0:
        return np.zeros(len(points)), np.zeros(len(points))
    away = points[:, None, :] - road.start[None]
    part = np.clip((away * road.step).sum(axis=2) / road.length**2, 0, 1)
    off = np.linalg.norm(away - part[..., None] * road.step, axis=2)

    n, pieces = off.shape
    total = off[0] ** 2
    came_from = np.zeros((n, pieces), dtype=np.int32)
    for i in range(1, n):
        best = np.minimum.accumulate(total)
        improves = np.concatenate([[True], total[1:] < best[:-1]])
        came_from[i] = np.maximum.accumulate(np.where(improves, np.arange(pieces), 0))
        total = best + off[i] ** 2
    chosen = np.empty(n, dtype=np.int64)
    chosen[-1] = int(np.argmin(total))
    for i in range(n - 1, 0, -1):
        chosen[i - 1] = came_from[i][chosen[i]]
    row = np.arange(n)
    along = road.start_m[chosen] + part[row, chosen] * road.length[chosen]
    return np.maximum.accumulate(along), off[row, chosen]

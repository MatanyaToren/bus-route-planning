"""Where the traffic lights are, from OpenStreetMap (© OpenStreetMap contributors, ODbL), and which of them a section passes.

The positions are downloaded once and kept (data/raw/osm/traffic_signals.json). The public server is often full and asks to be tried again
after waits that double, which `fetch` does.

uv run python analysis/traffic_signals.py        (downloads them if they are missing)
"""

import json
import subprocess
import time

import numpy as np
import polars as pl

from transit.config import AREA, DATA_DIR
from transit.route import to_metres
from transit.schemas import RoutePoint, Section
from transit.sections import section_roads

SIGNALS = DATA_DIR / "raw" / "osm" / "traffic_signals.json"
NEAR_M, SAME_JUNCTION_M = 25, 60  # a light belongs to a section within NEAR_M of its road; lights closer than this along it are one junction


def fetch(tries=8):
    if SIGNALS.exists():
        return
    SIGNALS.parent.mkdir(parents=True, exist_ok=True)
    box = f"({AREA['lat_min']},{AREA['lon_min']},{AREA['lat_max']},{AREA['lon_max']})"
    query = f"[out:json][timeout:60];(node[highway=traffic_signals]{box};node[highway=crossing][crossing=traffic_signals]{box};);out body;"
    for attempt in range(tries):
        got = subprocess.run(["curl", "-sS", "--max-time", "90", "-A", "transit-research/0.1", "--data-urlencode", f"data={query}", "https://overpass-api.de/api/interpreter"], capture_output=True, text=True).stdout
        try:
            found = json.loads(got)
        except json.JSONDecodeError:
            wait = 30 * 2**attempt
            print(f"no answer ({got[:40]!r}), waiting {wait} s", flush=True)
            time.sleep(wait)
            continue
        if found.get("remark") or not found["elements"]:
            raise RuntimeError(f"the answer is not whole: {found.get('remark')}")
        SIGNALS.write_text(json.dumps(found))
        return
    raise RuntimeError("the map server gave no answer")


def signals():
    """The lights in metres (east, north), and the date of the map."""
    d = json.loads(SIGNALS.read_text())
    e = d["elements"]
    return to_metres(np.array([x["lat"] for x in e]), np.array([x["lon"] for x in e])), d["osm3s"]["timestamp_osm_base"]


def on_sections(sections: pl.DataFrame, roads: pl.DataFrame) -> pl.DataFrame:
    """Per section: `lights`, the junctions and crossings with a light that it passes, and `turns`, its corners of over 45 degrees."""
    lights, _ = signals()
    out = []
    for (key,), g in section_roads(Section.validate(sections), RoutePoint.validate(roads)).sort("section_id", "point").group_by("section_id", maintain_order=True):
        line = to_metres(g["lat"].to_numpy(), g["lon"].to_numpy())
        step = np.diff(line, axis=0)
        size = np.hypot(*step.T)
        step, start, size = step[size > 0], line[:-1][size > 0], size[size > 0]
        part = np.clip(((lights[:, None] - start) * step).sum(2) / size**2, 0, 1)  # the nearest place on every piece of the road, 0 to 1
        off = np.hypot(*np.moveaxis(lights[:, None] - (start + part[..., None] * step), 2, 0))
        near = off.min(1) <= NEAR_M
        piece = off[near].argmin(1)
        along = np.sort((np.concatenate([[0], np.cumsum(size)])[:-1])[piece] + part[near, piece] * size[piece])
        turn = np.degrees(np.abs((np.diff(np.arctan2(step[:, 1], step[:, 0])) + np.pi) % (2 * np.pi) - np.pi))
        out.append((key, 0 if not len(along) else 1 + int((np.diff(along) > SAME_JUNCTION_M).sum()), int((turn > 45).sum())))
    return pl.DataFrame(out, schema={"section_id": pl.Int64, "lights": pl.Int32, "turns": pl.Int32}, orient="row")


if __name__ == "__main__":
    fetch()
    at, when = signals()
    print(f"{len(at):,} lights, map of {when}")

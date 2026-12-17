"""Constants taken from the study design."""

from datetime import timedelta
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
"""Original downloads only. Never edited or deleted; everything else can be rebuilt from them."""
SNAPSHOT_DIR = RAW_DIR / "snapshots"
GTFS_DIR = RAW_DIR / "gtfs"
HISTORY_DIR = RAW_DIR / "history"
DERIVED_DIR = DATA_DIR / "derived"
CALENDAR_PATH = DATA_DIR / "reference" / "calendar.csv"

GTFS_URL = "https://openbus-stride-public.s3.eu-west-1.amazonaws.com/gtfs_archive/{day:%Y/%m/%d}/israel-public-transportation.zip"

SNAPSHOT_HOST = "open-bus-siri-requester.hasadna.org.il"
SNAPSHOT_PAUSE_S = 0.1  # small static files, fetched one at a time

HISTORY_HOST = "open-bus-stride-api.hasadna.org.il"
HISTORY_AT_ONCE, HISTORY_PAUSE_S = 2, 0.5  # each request is a database query on a volunteer-run service

LOCAL_TZ = "Asia/Jerusalem"
SERVICE_DAY_START_HOUR = 4

# Buses are studied inside this box (Gush Dan); rail operators everywhere.
AREA = {"lat_min": 31.93, "lat_max": 32.20, "lon_min": 34.72, "lon_max": 34.97}
RAIL_MODES = {2: "train", 22: "light_rail"}
MODES = ["bus", "light_rail", "train"]

ON_ROUTE_M = 50.0
"""A report further than this from its line's road is not on the route. 97% of bus reports are nearer, 88% within 10 m;
beyond it lies a long flat tail of detours and wrong positions."""
AT_STOP_M = 25.0
BRAKING_M_S2 = 1.2  # how fast a bus slows down before a stop: the usual design value for buses (about 4 ft/s²)
"""A report this near a stop, measured along the road, is at the stop: standing vehicles cluster within about this distance."""
MAX_CLOCK_AHEAD_S = 60.0
"""A report cannot be newer than the snapshot it arrived in; beyond this the vehicle's clock is wrong."""
SAME_ROAD_M = 50.0
"""Two lines with the same stops drive the same road if their road lengths differ by less than this. 99% of shared stop pairs do."""
LONG_GAP_S = 600.0
MAX_SILENCE_S = 1800.0
"""Reports separated by a longer silence are not the same trip along the route. On an ordinary day (15 December 2026)
silences get rarer by half or more with every 5 minutes up to about here, then level off into a tail that lasts for hours:
stored positions sent late, and vehicles that keep an old ride's number."""
SLOW_FACTOR = 1.5

DAY = timedelta(days=1)

DAY_PARTS = ["04-06", "06-09", "09-15", "15-19", "19-24", "00-04"]
"""Rough local time of day. Used to find data quickly, never to decide which times are compared."""
CELL_KM = 2.0
KM_PER_DEGREE_LAT = 111.2
KM_PER_DEGREE_LON = 94.3  # at the latitude of Tel Aviv

OPERATOR_NAMES = {
    2: "Israel Railways",
    3: "Egged",
    4: "Electra Afikim (4)",
    5: "Dan",
    14: "Nateev Express",
    15: "Metropoline",
    16: "Superbus",
    18: "Kavim",
    22: "Tevel (Red Line)",
    23: "Galim",
    25: "Electra Afikim (25)",
    31: "Dan BaDarom",
    32: "Dan Beer Sheva",
    34: "Tnufa",
    35: "Beit Shemesh Express",
    37: "Extra",
    39: "Dan (39)",
    135: "Egged Jerusalem corridor",
}


def isolated(name: str | None) -> str:
    """A Hebrew name that keeps its place among English words and numbers."""
    return f"\u2068{name or ''}\u2069"


def operator_name(operator_ref: int) -> str:
    return OPERATOR_NAMES.get(operator_ref, f"Operator {operator_ref}")

"""Constants taken from the study design."""

from datetime import timedelta
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
"""Original downloads only. Never edited or deleted; everything else can be rebuilt from them."""
SNAPSHOT_DIR = RAW_DIR / "snapshots"
STRIDE_DIR = RAW_DIR / "stride"
DERIVED_DIR = DATA_DIR / "derived"
CALENDAR_PATH = DATA_DIR / "reference" / "calendar.csv"

STRIDE_URL = "https://open-bus-stride-api.hasadna.org.il"
STRIDE_MAX_ROWS = 15_000
STRIDE_MIN_INTERVAL_S = 2.0

SNAPSHOT_HOST = "open-bus-siri-requester.hasadna.org.il"
SNAPSHOT_PAUSE_S = 0.1  # small static files, fetched one at a time

LOCAL_TZ = "Asia/Jerusalem"
SERVICE_DAY_START_HOUR = 4

# Buses are studied inside this box (Gush Dan); rail operators everywhere.
AREA = {"lat_min": 31.93, "lat_max": 32.20, "lon_min": 34.72, "lon_max": 34.97}
RAIL_MODES = {2: "train", 22: "light_rail"}
MODES = ["bus", "light_rail", "train"]

MAX_BACKWARD_NOISE_M = 50.0
"""A fall in distance up to this much is GPS noise; more starts a new run."""
MAX_CLOCK_AHEAD_S = 60.0
"""A report cannot be newer than the snapshot it arrived in; beyond this the vehicle's clock is wrong."""
LONG_GAP_S = 600.0
MAX_GPS_TO_STOP_M = 60.0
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


def operator_name(operator_ref: int) -> str:
    return OPERATOR_NAMES.get(operator_ref, f"Operator {operator_ref}")

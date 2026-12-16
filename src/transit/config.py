"""Constants taken from the study design."""

from datetime import timedelta
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
DERIVED_DIR = DATA_DIR / "derived"
CACHE_DIR = DATA_DIR / "cache"
CALENDAR_PATH = DATA_DIR / "reference" / "calendar.csv"

STRIDE_URL = "https://open-bus-stride-api.hasadna.org.il"
STRIDE_MAX_ROWS = 15_000
STRIDE_MIN_INTERVAL_S = 2.0

LOCAL_TZ = "Asia/Jerusalem"
SERVICE_DAY_START_HOUR = 4

# Buses are studied inside this box (Gush Dan); rail operators everywhere.
AREA = {"lat_min": 31.93, "lat_max": 32.20, "lon_min": 34.72, "lon_max": 34.97}
RAIL_MODES = {2: "train", 22: "light_rail"}
MODES = ["bus", "light_rail", "train"]

MAX_BACKWARD_NOISE_M = 50.0
"""A fall in distance up to this much is GPS noise; more starts a new run."""
LONG_GAP_S = 600.0
MAX_GPS_TO_STOP_M = 60.0
SLOW_FACTOR = 1.5

DAY = timedelta(days=1)

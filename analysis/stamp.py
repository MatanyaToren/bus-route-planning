"""What a run of an analysis script depends on, so that run.sh can skip a run whose result would come out the same.

A stamp holds: the hash of the script, the scripts it imports and the data pipeline (as provenance.py records with each result);
the ordinary days, and all days that have tables (one chapter reports on every day); the settings read from the environment; and
when the tables it reads last changed (the derived tables of those days, the patterns and roads, the stretch cache, and for the
journal the saved results). run.sh writes it after a run ends well, and skips the next run if
the stamp has not changed. FORCE=1 runs it anyway.

uv run python analysis/stamp.py <script> <log>          prints the stamp
uv run python analysis/stamp.py <script> <log> --same   exits 0 if it equals the saved one (data/logs/<log>.stamp)
uv run python analysis/stamp.py <script> <log> --save
"""

import hashlib
import json
import os
import sys

from departures import ordinary_days
from provenance import RESULTS, code_of
from stretches import ROOT as STRETCHES

from transit.config import DATA_DIR
from transit.schemas import HiddenReport, Passage, Position, Ride, RideQuality, StopHiddenReport, StopPairTime
from transit.store import PATTERNS_PATH, ROADS_PATH, available_days, day_path

SETTINGS = ("CAP", "SPLIT", "SAME")  # environment variables that scripts read
TABLES = (HiddenReport, Passage, Position, Ride, RideQuality, StopHiddenReport, StopPairTime)


def latest(paths) -> float:
    return max((p.stat().st_mtime for p in paths if p.exists()), default=0.0)


def stamp(script: str) -> dict:
    days = ordinary_days(say=lambda *_: None)
    code = hashlib.sha256(b"".join(p.read_bytes() for p in code_of(f"{script}.py"))).hexdigest()[:12]
    every = sorted(available_days(RideQuality))
    data = {"tables": latest(day_path(s, d) for s in TABLES for d in every), "shared": latest([PATTERNS_PATH, ROADS_PATH]), "stretches": latest((STRETCHES / "done").glob("*.json"))}
    if script == "journal":
        data["results"] = latest(RESULTS.glob("*.json"))
    return {"code": code, "days": [str(d) for d in days], "every_day": [str(d) for d in every], "settings": {k: os.environ.get(k) for k in SETTINGS}, "data": data}


def main():
    script, log = sys.argv[1], sys.argv[2]
    path = DATA_DIR / "logs" / f"{log}.stamp"
    now = stamp(script)
    if "--same" in sys.argv:
        sys.exit(0 if path.exists() and json.loads(path.read_text()) == now else 1)
    if "--save" in sys.argv:
        path.write_text(json.dumps(now))
    print(json.dumps(now))


if __name__ == "__main__":
    main()

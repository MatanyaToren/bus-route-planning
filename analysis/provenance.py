"""Saves the results of a measurement together with what they were made from, so that every figure and number can be traced and repeated."""

import hashlib
import json
import subprocess
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np

from transit.config import DATA_DIR, PROJECT_DIR
from transit.days import service_day_bounds

RESULTS = PROJECT_DIR / "docs" / "journal" / "results"


def _git(*words):
    return subprocess.run(["git", *words], cwd=PROJECT_DIR, capture_output=True, text=True).stdout.strip()


def _plain(v):
    if isinstance(v, dict):
        return {str(k): _plain(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_plain(x) for x in v]
    if isinstance(v, np.ndarray):
        return _plain(v.tolist())
    if isinstance(v, (float, np.floating)):
        return float(f"{v:.6g}") if np.isfinite(v) else None
    return v.item() if isinstance(v, np.generic) else str(v) if isinstance(v, date) else v


def save(name, result, script, days, left_out=None, **settings):
    """`left_out` maps a day to the reason. `settings` are the choices that would change the result."""
    made = {
        "script": f"analysis/{Path(script).name}", "at": f"{datetime.now():%Y-%m-%d %H:%M}", "commit": _git("rev-parse", "--short", "HEAD"),
        "code": hashlib.sha256(b"".join(p.read_bytes() for p in sorted((PROJECT_DIR / "analysis").glob("*.py")) if p.name != "journal.py")).hexdigest()[:12],
        "days": [str(d) for d in days], "left_out": {str(d): why for d, why in (left_out or {}).items()}, "settings": settings,
    }  # fmt: skip
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / f"{name}.json").write_text(json.dumps({"made": _plain(made), "result": _plain(result)}, indent=1, ensure_ascii=False))


def load_result(name):
    return json.loads((RESULTS / f"{name}.json").read_text())


def fingerprint(day):
    """The raw files of one day: how many, how large, and one hash over all of them. The same files give the same hash."""
    raw = DATA_DIR / "raw"
    found = [raw / "gtfs" / f"{day}.zip", *sorted((raw / "history" / f"{day}").glob("*.br"))]
    if len(found) == 1:  # snapshot files are named by minute, in UTC
        start, end = service_day_bounds(day)
        found += [p for k in range(int((end - start).total_seconds() // 60)) if (p := raw / "snapshots" / f"{start + timedelta(minutes=k):%Y/%m/%d/%H/%M}.br").exists()]
    total = hashlib.sha256()
    for p in found:
        total.update(str(p.relative_to(raw)).encode() + hashlib.sha256(p.read_bytes()).digest())
    source = "history service" if found[-1].parent.parent.name == "history" else "snapshot files"
    return {"source": source, "files": len(found), "bytes": sum(p.stat().st_size for p in found), "sha256": total.hexdigest()[:16]}


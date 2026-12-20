"""How far off is a section's travel time because of our stop times, next to how much buses on it differ?

1.2 tests one stop time at a time. A section's time has two, and their errors may add up or cancel. Here both are tested on the same bus:
a ride with a report that caught it rolling past the stop at the start of a section (within AT_STOP_M) and another rolling past the stop
at its end (transit/stop_reports.py keeps these in StopHiddenReport). Each is hidden by itself, its stop time estimated from the reports on
either side at constant speed, as everywhere, and compared with the real moment (TRUTH_S). The section's error is the end's error less the
start's. Buses found standing are left out, since there the real arrival is not known.
Two buses on one section share whatever shift its stops have (1.2), and that cancels when we compare buses. So what counts is how much the
error differs between buses of the same section: per section, the standard deviation of the error around the section's own mean, from
sections with at least LEAST such buses. Each section by itself, then the quantiles over sections.
Hiding a report doubles the gap between the reports around the stop. The usual gap around a stop is about a minute, so the test is made
at gaps of BAND seconds, twice that, and its errors are larger than in ordinary use: an upper limit. (At gaps of about a minute, which
needs buses that report every half minute, there are too few such rides.)
Also: the correlation of the two errors of one bus, and the error at each end alone.

uv run python analysis/section_error.py
"""

from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import numpy as np
import polars as pl
from departures import LEFT_OUT, ordinary_days
from provenance import save
from transit.config import AT_STOP_M
from transit.schemas import StopHiddenReport
from transit.stop_reports import KNOWN, STANDING, TRUTH_S
from transit.store import read_day

BAND = (105, 135)  # seconds between the two reports left after hiding one: twice the usual gap around a stop
LEAST, CAP_S = 30, 300  # buses per section; errors beyond this many seconds are left out as failures of the estimate
Q = (0.1, 0.25, 0.5, 0.75, 0.9)


def one_day(day) -> pl.DataFrame:
    """Every rolling bus with a hidden report at both ends of a section: the stops and the two errors (estimate less truth)."""
    h = read_day(StopHiddenReport, day).filter(KNOWN).filter(~STANDING)
    gap = pl.col("b_s") - pl.col("a_s")
    e = h.select("ride_id", "stop_sequence", "stop_code", gap=gap, e=pl.col("a_s") + pl.col("a_m") / (pl.col("a_m") + pl.col("b_m")) * gap - TRUTH_S)
    e = e.filter(pl.col("gap").is_between(*BAND), pl.col("e").abs() < CAP_S)
    j = e.join(e.with_columns(stop_sequence=pl.col("stop_sequence") - 1), on=["ride_id", "stop_sequence"], suffix="_end")
    return j.select(start="stop_code", end="stop_code_end", e_start="e", e_end="e_end").with_columns(day=pl.lit(str(day)))


def main():
    days = ordinary_days()
    with ProcessPoolExecutor(4, mp_context=get_context("spawn")) as pool:
        r = pl.concat(pool.map(one_day, days))
    r = r.with_columns(error=pl.col("e_end") - pl.col("e_start"))
    per = r.group_by("start", "end").agg(n=pl.len(), sd=pl.col("error").std(), shift=pl.col("error").mean(), sd_start=pl.col("e_start").std(), sd_end=pl.col("e_end").std()).filter(pl.col("n") >= LEAST)
    out = {"buses": r.height, "sections": per.height, "buses_used": int(per["n"].sum()), "correlation": float(np.corrcoef(r["e_start"], r["e_end"])[0, 1]),
           "sd": np.quantile(per["sd"], Q), "shift": np.quantile(per["shift"], Q), "sd_one_end": np.quantile(pl.concat([per["sd_start"], per["sd_end"]]), Q), "sd_all": float(r["error"].std())}  # fmt: skip
    print({k: np.round(v, 2) if isinstance(v, (float, np.ndarray)) else v for k, v in out.items()})
    save("section_error", out, __file__, days, LEFT_OUT, band_s=list(BAND), least_buses=LEAST, cap_s=CAP_S, at_stop_m=AT_STOP_M)


if __name__ == "__main__":
    main()

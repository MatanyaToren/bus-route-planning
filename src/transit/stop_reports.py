"""Reports that found a bus at a stop, kept with their neighbours, to measure how far a stop time read off between two reports can be wrong.

A report counts if it lies at a stop (put there by `at_stops`, within AT_STOP_M) with the report before it short of the stop and the
report after it past the stop. Hiding it leaves the stop between two reports, as for any other stop time; what it saw tells the truth:
if the bus was moving, when it was at the stop itself; if it was standing, that it had arrived by then.

    uv run python -m transit.stop_reports --days 2026-12-10 2026-12-11     builds the table for days already processed
"""

import numpy as np
import pandera.polars as pa
import polars as pl
from pandera.typing.polars import DataFrame

from transit.days import days_from_command_line
from transit.passage import at_stops, slices
from transit.schemas import Pattern, Position, Ride, StopHiddenReport
from transit.store import read_day, read_patterns, write_day

KMH = 3.6  # reported speed ÷ metres per second (measured: 3.6 on 15 December)
KNOWN = pl.col("v_r").is_not_null()  # the hidden report's speed is known (it tells whether the bus was moving)
STANDING = pl.col("v_r") == 0
TRUTH_S = pl.when(pl.col("v_r") > 0).then(pl.col("r_m") / pl.col("v_r")).otherwise(0.0)
"""Seconds after the hidden report: when the bus was at the stop if moving, the report itself if standing (it had arrived by then)."""


@pa.check_types
def hidden_at_stops(positions: DataFrame[Position], rides: DataFrame[Ride], patterns: DataFrame[Pattern]) -> DataFrame[StopHiddenReport]:
    buses = rides.filter(pl.col("mode") == "bus", pl.col("pattern_id").is_not_null())
    pos = positions.join(buses.select("ride_id"), on="ride_id", how="semi").sort("ride_id", "t")
    stops = patterns.join(buses.select("ride_id", "pattern_id"), on="pattern_id").sort("ride_id", "stop_sequence")
    stops = stops.filter(pl.col("stop_sequence") > pl.col("stop_sequence").min().over("ride_id"))  # a ride's first stop is a departure
    t = pos["t"].dt.epoch("us").to_numpy() / 1e6
    raw = pos["along_road_m"].to_numpy()
    v = pos["velocity"].fill_null(np.nan).to_numpy() / KMH
    of = dict(slices(pos["ride_id"].to_numpy()))
    at, code, sequence = stops["along_road_m"].to_numpy(), stops["stop_code"].to_numpy(), stops["stop_sequence"].to_numpy()
    out = []
    for ride, here in slices(stops["ride_id"].to_numpy()):
        rows = of.get(ride)
        if rows is None or rows.stop - rows.start < 3:
            continue
        s = at[here]
        d, tr, vr, rr = at_stops(raw[rows], s), t[rows], v[rows], raw[rows]
        k = np.arange(1, len(d) - 1)
        k = k[np.isin(d[k], s) & (d[k - 1] < d[k]) & (d[k + 1] > d[k])]
        if not len(k):
            continue
        which = np.searchsorted(s, d[k])  # the stop the report was put at
        z = np.where(k >= 2, k - 2, 0)
        has_z = k >= 2
        out.append(pl.DataFrame({
            "ride_id": np.full(len(k), ride), "stop_code": code[here][which], "stop_sequence": sequence[here][which], "t": pos["t"][rows][k],
            "a_s": tr[k - 1] - tr[k], "b_s": tr[k + 1] - tr[k], "z_s": np.where(has_z, tr[z] - tr[k], np.nan),
            "a_m": d[k] - d[k - 1], "b_m": d[k + 1] - d[k], "z_m": np.where(has_z, d[k] - d[z], np.nan), "r_m": d[k] - rr[k],
            "v_a": vr[k - 1], "v_r": vr[k], "v_b": vr[k + 1], "v_z": np.where(has_z, vr[z], np.nan),
        }, strict=False).with_columns(pl.col("z_s", "z_m", "v_a", "v_r", "v_b", "v_z").fill_nan(None)))  # fmt: skip
    if not out:
        return StopHiddenReport.empty()
    found = pl.concat(out).with_columns(pl.col("ride_id", "stop_code", "stop_sequence").cast(pl.Int64))
    return StopHiddenReport.validate(found.filter(pl.col("a_s") < 0, pl.col("b_s") > 0).select(StopHiddenReport.empty().columns))


def main() -> None:
    patterns = read_patterns()
    for day in days_from_command_line("Build the table of reports hidden at stops"):
        found = hidden_at_stops(read_day(Position, day), read_day(Ride, day), patterns)
        write_day(StopHiddenReport, day, found)
        print(f"{day}: {found.height:,} reports at stops", flush=True)


if __name__ == "__main__":
    main()

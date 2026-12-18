"""How far off can a stop time be, also when no report catches the bus standing at the stop?

A stop time is worked out from the last report before the stop (time tA, dA metres before it, reported speed vA) and the first
at or past it (tB, dB metres past it, vB). If the bus never went faster than vA before the stop and than vB after it, it arrived
no earlier than tA + dA/vA and no later than tB - dB/vB (tB itself when that report is at the stop). The width of that window is
the time the reported speeds leave unexplained: waiting at the stop, at a light, or in a queue. Straight-line interpolation,
which we use for moving buses, puts the arrival somewhere inside it.

Two measurements:
  window    for every timed arrival: the window's width, how often it is undefined (vA = 0) or impossible (its start after its
            end: the bus did go faster), and where the interpolated time lies in it. A wider window that holds whatever the
            reported speeds are uses the fastest speed this bus reported anywhere on the ride.
  test      reports that happen to lie at a stop (within AT_STOP_M) are hidden, and the arrival is estimated from the reports on
            either side: by interpolation, by keeping the reported speed vA, and by keeping the speed between the two reports
            before (what we do now for buses first seen standing). If the hidden report finds the bus standing, it had arrived
            by then; if it finds it moving, it arrived about then. Hiding a report doubles the gap, so this is a harder case
            than the usual one.

Each stop counts once where stops are compared: the median over its buses. Speeds are reported in km/h.

uv run python analysis/stop_bounds.py
"""

from datetime import date

import numpy as np
import polars as pl
from departures import LEFT_OUT, ordinary_days
from provenance import save

from transit.config import AT_STOP_M
from transit.passage import _at_stops, _slices
from transit.schemas import Position, Ride
from transit.store import read_day, read_patterns

DAYS = 7  # the last ordinary days
KMH = 3.6  # reported speed ÷ metres per second (measured: 3.6 on 15 December)
LEAST_BUSES = 30  # arrivals at a stop, for the stop to count
Q = (0.1, 0.25, 0.5, 0.75, 0.9)
WIDTH_EDGES = np.arange(0, 181, 5)
LATE_EDGES = np.arange(-60, 121, 5)


def one_day(day: date) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Every timed arrival at a stop (not the first of the ride) with its window, and every hidden report at a stop."""
    rides = read_day(Ride, day).filter(pl.col("mode") == "bus", pl.col("pattern_id").is_not_null())
    positions = read_day(Position, day).join(rides.select("ride_id"), on="ride_id", how="semi").sort("ride_id", "t")
    stops = read_patterns().join(rides.select("ride_id", "pattern_id"), on="pattern_id").sort("ride_id", "stop_sequence")
    stops = stops.filter(pl.col("stop_sequence") > pl.col("stop_sequence").min().over("ride_id"))
    t = positions["t"].dt.epoch("us").to_numpy() / 1e6
    raw = positions["along_road_m"].to_numpy()
    v = positions["velocity"].fill_null(np.nan).to_numpy() / KMH
    of = dict(_slices(positions["ride_id"].to_numpy()))
    at, code = stops["along_road_m"].to_numpy(), stops["stop_code"].to_numpy()
    windows, hidden = [], []
    for ride, here in _slices(stops["ride_id"].to_numpy()):
        rows = of.get(ride)
        if rows is None or rows.stop - rows.start < 3:
            continue
        s, d = at[here], _at_stops(raw[rows], at[here])
        tr, vr, rr = t[rows], v[rows], raw[rows]
        top = np.nanmax(vr) if np.any(vr > 0) else np.nan
        b = np.searchsorted(d, s, side="left")
        ok = (b > 0) & (b < len(d))
        b, a, s_ok, c = b[ok], b[ok] - 1, s[ok], code[here][ok]
        da, db, gap = s_ok - d[a], d[b] - s_ok, tr[b] - tr[a]
        interp = tr[a] + da / np.where(da + db > 0, da + db, np.nan) * gap
        with np.errstate(divide="ignore", invalid="ignore"):
            lo = np.where(vr[a] > 0, tr[a] + da / vr[a], np.nan)
            hi = np.where(db == 0, tr[b], np.where(vr[b] > 0, tr[b] - db / vr[b], np.nan))
        windows.append(pl.DataFrame({
            "stop": c, "gap": gap, "interp": interp - tr[a], "lo": lo - tr[a], "hi": hi - tr[a],
            "wide": gap - (da + db) / top, "standing_at_stop": (db == 0) & (vr[b] == 0),
        }))  # fmt: skip
        # hidden reports: consecutive A, R, B with R put at a stop, A before it and B past it
        k = np.arange(1, len(d) - 1)
        on = np.isin(d[k], s) & (d[k - 1] < d[k]) & (d[k + 1] > d[k])
        k = k[on & (k >= 2)]
        if len(k):
            st, ta, tb = d[k], tr[k - 1], tr[k + 1]
            da, step = st - d[k - 1], d[k + 1] - d[k - 1]
            before = (d[k - 1] - d[k - 2]) / np.where(tr[k - 1] > tr[k - 2], tr[k - 1] - tr[k - 2], np.nan)
            with np.errstate(divide="ignore", invalid="ignore"):
                truth = np.where(vr[k] > 0, tr[k] + (st - rr[k]) / vr[k], tr[k])  # moving: when it was at the stop itself
                hidden.append(pl.DataFrame({
                    "standing": vr[k] == 0, "gap": tb - ta,
                    "interp": ta + da / step * (tb - ta) - truth,
                    "kept_reported": np.where(vr[k - 1] > 0, ta + da / vr[k - 1], np.nan) - truth,
                    "kept_before": np.where(before > 0, ta + da / before, np.nan) - truth,
                }))  # fmt: skip
    return pl.concat(windows), pl.concat(hidden)


def quantiles(x: pl.Series) -> list[float]:
    return np.quantile(x.drop_nans().drop_nulls().to_numpy(), Q).tolist()


def main():
    days = ordinary_days()[-DAYS:]
    parts = [one_day(d) for d in days]
    w = pl.concat([p[0] for p in parts]).filter(pl.col("gap") > 0)
    h = pl.concat([p[1] for p in parts])
    moving = w.filter(~pl.col("standing_at_stop"))
    defined = moving.filter(pl.col("lo").is_not_nan() & pl.col("hi").is_not_nan())
    fine = defined.filter(pl.col("lo") <= pl.col("hi")).with_columns(width=pl.col("hi") - pl.col("lo"), late=pl.col("interp") - pl.col("lo"))
    per_stop = fine.group_by("stop").agg(width=pl.col("width").median(), late=pl.col("late").median(), wide=pl.col("wide").median(), n=pl.len()).filter(pl.col("n") >= LEAST_BUSES)
    out = {
        "arrivals": len(w), "standing_share": float(np.mean(w["standing_at_stop"].to_numpy())), "moving": len(moving),
        "undefined_share": 1 - len(defined) / len(moving), "impossible_share": 1 - len(fine) / max(len(defined), 1),
        "gap": quantiles(moving["gap"]), "width": quantiles(fine["width"]), "wide": quantiles(moving["wide"]),
        "late": quantiles(fine["late"]), "inside_share": float(np.mean(((fine["interp"] >= fine["lo"]) & (fine["interp"] <= fine["hi"])).to_numpy())),
        "stops": len(per_stop), "stop_width": quantiles(per_stop["width"]), "stop_late": quantiles(per_stop["late"]), "stop_wide": quantiles(per_stop["wide"]),
        "width_histogram": np.histogram(fine["width"].clip(0, WIDTH_EDGES[-1]), WIDTH_EDGES)[0], "stop_width_histogram": np.histogram(per_stop["width"].clip(0, WIDTH_EDGES[-1]), WIDTH_EDGES)[0],
        "width_edges": WIDTH_EDGES, "late_edges": LATE_EDGES, "test": {},
    }  # fmt: skip
    print(f"{len(w):,} arrivals on {len(days)} days; first report at the stop finds it standing: {out['standing_share']:.0%}")
    print(f"moving: window undefined (vA = 0) {out['undefined_share']:.0%}, impossible {out['impossible_share']:.0%}; width 10-90%: {np.round(out['width'], 1)} s; "
          f"interpolation later than the earliest arrival by {np.round(out['late'], 1)} s; inside the window {out['inside_share']:.0%}")  # fmt: skip
    print(f"per stop ({len(per_stop):,} stops): width {np.round(out['stop_width'], 1)} s, interpolation later by {np.round(out['stop_late'], 1)} s")
    for kind, part in (("standing", h.filter("standing")), ("moving", h.filter(~pl.col("standing")))):
        row = {"reports": len(part), "gap": quantiles(part["gap"])}
        for e in ("interp", "kept_reported", "kept_before"):
            x = part[e].drop_nans().drop_nulls()
            row[e] = {"n": len(x), "error": quantiles(x), "late_share": float(np.mean(x.to_numpy() > 0)), "abs_median": float(np.median(np.abs(x.to_numpy()))),
                      "histogram": np.histogram(x.clip(LATE_EDGES[0], LATE_EDGES[-1]), LATE_EDGES)[0]}  # fmt: skip
            print(f"  hidden at the stop, {kind} ({len(part):,}): {e}: error 10-90% {np.round(row[e]['error'], 1)} s, after the true time {row[e]['late_share']:.0%}", flush=True)
        out["test"][kind] = row
    save("stop_bounds", out, __file__, days, LEFT_OUT, kmh_per_m_s=KMH, least_buses=LEAST_BUSES, at_stop_m=AT_STOP_M)


if __name__ == "__main__":
    main()

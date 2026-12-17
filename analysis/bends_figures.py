"""Two-dimensional histograms of the travel times of neighbouring sections, different buses in the same half hour, with the fitted curve.

uv run python analysis/bends_figures.py docs/findings/figures
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import polars as pl
from departures import load, ordinary_days, rides_of, usual
from neighbours_figures import INK, MUTED

from transit.config import DATA_DIR

SHOWN = 6


def names(data):
    stops = data.patterns.unique("stop_code", keep="first").select("stop_code", "stop_name")
    return dict(stops.rows())


def with_section_ids(t, data):
    for side in "ab":
        key = pl.col("section_id", "from_code", "to_code", "length_m").name.suffix(f"_{side}")
        t = t.join(data.sections.select(key), on=[f"from_code_{side}", f"to_code_{side}", f"length_m_{side}"], how="inner").rename({f"section_id_{side}": f"section_{side}"})
    return t


def chosen(data, place, how, minimum=0.6):
    """Clear bends, one per place: pairs that share a section with one already taken are passed over."""
    t = pl.read_parquet(DATA_DIR / "analysis" / f"{place}.parquet").with_columns(z=pl.col("bend") / pl.col("bend_error"))
    t = with_section_ids(t, data)
    if how == "steeper":
        t = t.filter(pl.col("one_sign"), pl.col("bend") > minimum, pl.col("slope_slow") > 0.3).sort("z", descending=True)
    elif how == "flatter":
        t = t.filter(pl.col("one_sign"), pl.col("bend") < -minimum).sort("z")
    else:
        t = t.filter(pl.col("z").abs() < 0.5, pl.col("slope") > 0.5, pl.col("bend_error") < 0.15).sort("spread", descending=True)
    taken, rows = set(), []
    for r in t.to_dicts():
        if not {r["section_a"], r["section_b"]} & taken:
            taken |= {r["section_a"], r["section_b"]}
            rows.append(r)
        if len(rows) == SHOWN:
            break
    return rows


def measured(x, y, edges=(0.2, 0.4, 0.6, 0.75, 0.85, 0.91, 0.95, 0.98)):
    """Mean travel times on both sections in half hours sorted by how slow the first one is. A third of the buses
    sorts, another third is averaged on the first section, and the last third on the second."""
    group = pl.col("ride_id").hash(3) % 3
    cell = lambda t, k, name: t.filter(group == k).group_by("day", "bin").agg(pl.col("v").clip(upper_bound=20).mean().alias(name), pl.len().alias(f"n_{name}"))
    cells = cell(x, 0, "sorts").join(cell(x, 1, "own"), on=["day", "bin"]).join(cell(y, 2, "other"), on=["day", "bin"])
    cells = cells.sort("sorts").with_columns(part=pl.Series(np.digitize(np.arange(len(cells)) / len(cells), edges))).group_by("part").agg(pl.col("own", "other").mean()).sort("part")
    return cells["own"].to_numpy(), cells["other"].to_numpy()


def draw(rows, rides, data, title, file):
    info = names(data)
    fig, axes = plt.subplots(2, 3, figsize=(13, 9))
    for ax, r in zip(axes.flat, rows):
        x, y = (rides.filter(pl.col("section_id") == r[f"section_{k}"]).drop("section_id") for k in "ab")
        both = x.join(y, on=["day", "bin"], suffix="2").filter(pl.col("ride_id") != pl.col("ride_id2"))
        u, v = both["v"].to_numpy(), both["v2"].to_numpy()
        tops = [np.quantile(k, 0.985) for k in (u, v)]
        share = 1 / both.group_by("day", "bin").len().join(both.select("day", "bin"), on=["day", "bin"], maintain_order="right")["len"].to_numpy()
        ax.hist2d(u, v, bins=45, range=[[min(0.5, np.quantile(u, 0.01)), tops[0]], [min(0.5, np.quantile(v, 0.01)), tops[1]]], weights=share, cmap="Blues", norm=plt.matplotlib.colors.PowerNorm(0.5))
        ax.plot(*measured(x, y), "o", color=INK, mec="white", ms=6)
        at = np.linspace(r["low"], max(r["high"], r["low"] + 0.1), 30)
        z = at - r["centre_a"]
        ax.plot(at, r["centre_b"] + r["c0"] + r["c1"] * z + r["c2"] * z**2, color="#e34948", lw=2.5)
        where = {"b": "before", "a": "ahead"}
        stops = [r["from_code_b"], r["to_code_b"], r["from_code_a"], r["to_code_a"]]
        ax.set_title("\n".join(info[c] for k, c in enumerate(stops) if k == 0 or info[c] != info[stops[k - 1]]), fontsize=9, color=MUTED)
        ax.set_xlabel(f"section {where['a']}: time, × free road ({r['length_m_a']:.0f} m)", fontsize=9), ax.set_ylabel(f"section {where['b']}: time, × free road ({r['length_m_b']:.0f} m)", fontsize=9)
        ax.text(0.97, 0.03, f"slope {r['slope_clear']:.2f} → {r['slope_slow']:.2f}", transform=ax.transAxes, ha="right", fontsize=9, color=INK)
        ax.grid(False)
    fig.suptitle(title, x=0.01, ha="left", fontsize=13)
    fig.tight_layout(), fig.savefig(file, dpi=110), plt.close(fig)


def main(folder):
    days = ordinary_days()
    data = load(days)
    level, above = usual(data)
    free = data.sections.select("section_id", free=pl.Series(np.nanmin(level - above, axis=1)))
    sets = [("bends_plain_behind", "steeper", "Slower ahead, then more than proportionally slower behind", "bends_steeper"), ("bends_plain_behind", "flatter", "The other section stops following", "bends_flatter"),
            ("bends_plain_behind", "straight", "No bend", "bends_none"),
            ("meet_1_earlier", "steeper", "The same between sections that no line drives one after the other", "bends_no_common_line")]  # fmt: skip
    picked = [chosen(data, place, how) for place, how, *_ in sets]
    wanted = {r[k] for rows in picked for r in rows for k in ("section_a", "section_b")}
    rides = pl.concat([rides_of(d, data.on_patterns).filter(pl.col("section_id").is_in(list(wanted))).with_columns(day=pl.lit(k)) for k, d in enumerate(days)])
    rides = rides.with_columns(x=(pl.col("x") - pl.col("x").median().over("section_id"))).join(free, on="section_id").with_columns(v=(pl.col("x") - pl.col("free")).exp())
    for (_, _, title, file), rows in zip(sets, picked):
        draw(rows, rides, data, title, folder / f"{file}.png")


if __name__ == "__main__":
    main(Path(sys.argv[1]))

"""Figures for docs/findings from the last run of neighbours.py.

uv run python analysis/neighbours_figures.py docs/findings/figures
"""

import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from neighbours import OUT, PERIODS, STATES

INK, MUTED, GRID = "#1f2328", "#6b7280", "#e5e7eb"
BLUES = ["#86b6ef", "#3987e5", "#0d366b"]  # clear, in between, congested
PERIOD_COLORS = ["#1baf7a", "#eda100", "#4a3aa7"]
plt.rcParams.update({"font.size": 10, "axes.edgecolor": MUTED, "axes.labelcolor": INK, "text.color": INK, "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "axes.axisbelow": True, "axes.titlelocation": "left", "axes.titlesize": 11, "figure.dpi": 130})  # fmt: skip


def line(ax, x, values, **style):
    keep = [(a, v) for a, v in zip(x, values) if v is not None]
    ax.errorbar([a for a, _ in keep], [v[0] for _, v in keep], yerr=[2 * v[1] for _, v in keep], marker="o", ms=5, lw=2, elinewidth=1.2, **style)


def main(folder):
    r = json.loads(OUT.read_text())
    folder.mkdir(parents=True, exist_ok=True)
    save = lambda fig, name: (fig.tight_layout(), fig.savefig(folder / f"{name}.png"), plt.close(fig))

    fig, (left, right) = plt.subplots(1, 2, figsize=(9, 3.6))
    x = [v["buses"] for v in r["scarcity"]]
    left.plot(x, [v["plain_size"] for v in r["scarcity"]], "o--", color=MUTED, label="plain averages")
    line(left, x, [v["size"] for v in r["scarcity"]], color=BLUES[1], label="our measure")
    right.plot(x, [v["plain_link"] for v in r["scarcity"]], "o--", color=MUTED, label="plain averages")
    line(right, x, [v["link"] for v in r["scarcity"]], color=BLUES[1], label="our measure")
    left.set(title="Size of a day's departure", ylim=(0, None), xlabel="buses per half hour kept"), right.set(title="Correlation of neighbours", ylim=(0, 0.5), xlabel="buses per half hour kept")
    left.legend(frameon=False)
    save(fig, "scarcity")

    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, key, title in ((axes[0], "size_by_period_state", "Size of a day's departure"), (axes[1], "link_by_period_state", "Correlation of neighbours, 250–450 m apart")):
        for p, color, shift in zip((1, 2, 3), PERIOD_COLORS, (-0.07, 0, 0.07)):
            line(ax, np.arange(5) + shift, r[key][p], color=color, label=PERIODS[p])
        ax.set(title=title, ylim=(0, None) if ax is axes[0] else (-0.05, 0.85), xlabel="usual travel time, relative to a free road")
        ax.set_xticks(range(5), STATES)
    line(axes[1], range(5), r["far_by_state"], color=MUTED, ls=":", label="over 8 km apart")
    axes[1].legend(frameon=False)
    save(fig, "by_congestion_and_period")

    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    hours = [int(h) for h in r["link_by_hour"]]
    line(ax, hours, r["link_by_hour"].values(), color=BLUES[1], label="measured")
    ax.plot(hours, r["link_by_hour_predicted"].values(), "--", color=INK, lw=1.5, label="expected from congestion alone")
    ax.set(title="Correlation of neighbours through the day", ylim=(-0.06, 0.5), xlabel="hour")
    ax.set_xticks(hours[::2], [f"{h:02d}:00" for h in hours[::2]]), ax.legend(frameon=False, loc="lower right")
    save(fig, "by_hour")

    fig, ax = plt.subplots(figsize=(6.5, 5))
    for name, color in zip(("usually clear", "in between", "usually congested"), BLUES):
        bins = [v for v in r["on_the_day"][f"neighbours, {name}"]["bins"] if v]
        ax.errorbar([v["own"][0] for v in bins], [v["other"][0] for v in bins], yerr=[2 * v["other"][1] for v in bins], marker="o", ms=5, lw=2, color=color, label=name)
    bins = [v for v in r["on_the_day"]["over 8 km apart, usually congested"]["bins"] if v]
    ax.plot([v["own"][0] for v in bins], [v["other"][0] for v in bins], "o:", color=MUTED, label="congested, over 8 km apart")
    ax.set(title="How much of a departure the neighbour shares", xlabel="departure of a section from its usual (log)", ylabel="departure of its neighbour"), ax.legend(frameon=False)
    save(fig, "on_the_day")

    fig, (left, right) = plt.subplots(1, 2, figsize=(10, 3.8))
    along = [v for v in r["along"] if v["steps"] <= 8]
    for name, color in (("clear", BLUES[0]), ("congested", BLUES[2])):
        line(left, [v["road_m"] / 1000 for v in along], [v[name] for v in along], color=color, label=f"usually {name}")
        line(right, [v["minutes"] / 60 for v in r["lasting"]], [v[name] for v in r["lasting"]], color=color, label=f"usually {name}")
    left.set(title="Reach along a line", ylim=(0, 0.6), xlabel="road between the sections, km"), right.set(title="How long a section's departure lasts", ylim=(0, 0.65), xlabel="hours later")
    left.legend(frameon=False)
    save(fig, "reach_and_duration")


if __name__ == "__main__":
    main(Path(sys.argv[1]))

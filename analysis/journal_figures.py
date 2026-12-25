"""Every figure and illustration of the journal, drawn from saved results only. FIGURES names each, with the results it uses."""

from datetime import date, timedelta

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyArrowPatch, Rectangle
from matplotlib.ticker import FixedLocator, NullLocator

INK, MUTED, GRID, PAPER = "#1f2328", "#6b7280", "#e5e7eb", "#ffffff"
BLUES = ["#b9d4f5", "#86b6ef", "#3987e5", "#1f5fb0", "#0d366b"]  # usual congestion, from clear to congested
CLEAR, MIDDLE, JAM = "#86b6ef", "#3987e5", "#0d366b"
GREEN, ORANGE, PURPLE, RED, GREY = "#1baf7a", "#eda100", "#4a3aa7", "#e34948", "#b6bcc6"
PERIOD_COLORS = [GREY, GREEN, ORANGE, PURPLE, RED]
USUAL = ["under 1.1", "1.1–1.25", "1.25–1.5", "1.5–1.8", "over 1.8"]
NOW, USUAL_NAME = "congestion (1 = free road)", "usual congestion (1 = free road)"  # on the day, and what is normal for that half hour
DEPTH = LinearSegmentedColormap.from_list("blue", [PAPER, *BLUES[1:]])
CONGESTION = LinearSegmentedColormap.from_list("congestion", ["#cfe3fa", "#86b6ef", "#3987e5", "#1f5fb0", "#0d366b"])
FIGURES = {}
WITH_SETTINGS = set()

plt.rcParams.update({
    "font.size": 10, "axes.titlesize": 10.5, "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.labelsize": 9.5, "axes.labelcolor": INK, "text.color": INK, "axes.edgecolor": MUTED,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.7, "axes.axisbelow": True,
    "legend.frameon": False, "legend.fontsize": 8.5, "xtick.labelsize": 9, "ytick.labelsize": 9, "lines.linewidth": 2, "figure.facecolor": PAPER, "font.family": "DejaVu Sans", "figure.constrained_layout.use": True,
})  # fmt: skip


def figure(name, *results, settings=False):
    """Registers a figure drawn from the named results. With settings, each result comes with the settings it was made with, under "settings"."""

    def keep(draw):
        FIGURES[name] = (draw, results)
        if settings:
            WITH_SETTINGS.add(name)
        return draw

    return keep


def arguments(name, results):
    """What the figure's drawing gets: each of its results, and their settings if it asked for them."""
    _, names = FIGURES[name]
    if name in WITH_SETTINGS:
        return [{**results[n]["result"], "settings": results[n]["made"]["settings"]} for n in names]
    return [results[n]["result"] for n in names]


def named(ax, title, x, y):
    """What a panel shows, and what its axes are, with their units."""
    ax.set_title(title), ax.set_xlabel(x), ax.set_ylabel(y)


def lacking(fig):
    """Panels with axes that lack a title or the name of an axis."""
    out = []
    for i, ax in enumerate(fig.axes):
        if ax.axison and ax.get_label() != "<colorbar>":
            has = {"title": ax.get_title(loc="left") or ax.get_title(), "x": ax.get_xlabel() or fig.get_supxlabel(), "y": ax.get_ylabel() or fig.get_supylabel()}
            out += [f"panel {i + 1} has no {k}" for k, v in has.items() if not v]
    return out


def finish(fig, path, made):
    """Stamps the data on the picture itself, so that it stays with it when the picture is copied. Refuses a panel without names."""
    if wrong := lacking(fig):
        raise ValueError(f"{path.stem}: {'; '.join(wrong)}")
    by_days = {}
    for _, m in made:
        by_days.setdefault(f"{len(m['days'])} days, {m['days'][0]} to {m['days'][-1]}", {})[f"{m['script'].split('/')[-1]} {m['code']}"] = None
    stamp = "   |   ".join(f"{days}: {', '.join(code)}" for days, code in by_days.items()) or "illustration, no data"
    low = 0.24 / fig.get_figheight()  # the same room for the stamp, in inches, on every figure
    if shared := fig.get_supxlabel():  # the layout would put it on the stamp
        fig.supxlabel("")
        fig.text(0.5, low, shared, ha="center", va="bottom", fontsize=9.5)
        low *= 2
    fig.get_layout_engine().set(rect=(0, low, 1, 1 - low))
    fig.text(0.995, 0.004, stamp, ha="right", va="bottom", fontsize=8, color=MUTED)
    fig.savefig(path, dpi=140)
    plt.close(fig)


def panels(n=1, w=None, h=3.1, rows=1, **kw):
    fig, ax = plt.subplots(rows, n, figsize=(w or min(4.1 * n + 0.6, 10.5), h * rows), **kw)
    return fig, ax


def dots(ax, x, pairs, color, label=None, **kw):
    """Values with standard errors; gaps where there is none."""
    ok = [(a, v) for a, v in zip(x, pairs) if v is not None]
    if ok:
        ax.errorbar([a for a, _ in ok], [v[0] for _, v in ok], [v[1] for _, v in ok], color=color, label=label, marker="o", ms=5, lw=kw.pop("lw", 1.8), elinewidth=1.2, capsize=0, mec=PAPER, mew=0.8, **kw)


def bare(ax):
    ax.axis("off")
    ax.set_aspect("equal")


def stop(ax, x, y, text=None, dy=-0.16, size=8):
    ax.plot(x, y, "o", ms=10, mfc=PAPER, mec=INK, mew=1.6, zorder=5)
    if text:
        ax.text(x, y + dy, text, ha="center", va="top", fontsize=size, color=INK)


def arrow(ax, a, b, color=INK, lw=1.4, style="-|>", **kw):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle=style, mutation_scale=11, color=color, lw=lw, shrinkA=0, shrinkB=0, zorder=4, **kw))


# --- 1. the data ---------------------------------------------------------------------------------------------------------------


@figure("ride", "foundations")
def ride(f):
    r = f["example"]["ride"]
    fig, (ax, zoom) = panels(2, w=10, h=3.6)
    for a, small in ((ax, False), (zoom, True)):
        a.plot(r["t"], np.array(r["m"]) / 1000, "-", color=GREY, lw=1, zorder=1)
        a.plot(r["t"], np.array(r["m"]) / 1000, "o", ms=4 if not small else 7, color=MIDDLE, label="reported position", mec=PAPER, mew=0.6)
        a.plot(r["stop_t"], np.array(r["stop_m"]) / 1000, "D", ms=4 if not small else 7, mfc=PAPER, mec=RED, mew=1.4, label="estimated stop time")
    k = len(r["stop_t"]) // 2
    t0, t1 = r["stop_t"][k] - 0.4, r["stop_t"][min(k + 4, len(r["stop_t"]) - 1)] + 0.4
    zoom.set_xlim(t0, t1), zoom.set_ylim(r["stop_m"][k] / 1000 - 0.15, r["stop_m"][min(k + 4, len(r["stop_m"]) - 1)] / 1000 + 0.15)
    for t, m in zip(r["stop_t"], r["stop_m"]):
        if t0 < t < t1:
            zoom.axhline(m / 1000, color=GRID, lw=1, zorder=0)
    ax.axvspan(t0, t1, color=BLUES[0], alpha=0.5, lw=0, zorder=0)
    panel(ax, "a", "One ride", "time since the ride's first report (min)", "distance along the route (km)")
    panel(zoom, "b", "Five stops of it, enlarged", "time since the ride's first report (min)", "distance along the route (km)")
    ax.legend(loc="upper left")
    return fig


@figure("days", "foundations")
def days(f):
    from matplotlib.patches import Patch

    d = {date.fromisoformat(k): v for k, v in f["days"].items()}
    left = set(f["days"]) - set(k for k, v in f["days"].items() if "spread" in v)
    fig, (a, b) = plt.subplots(2, 1, figsize=(10, 5.6), sharex=True)
    at = np.arange(len(d))
    color = [GREY if str(k) in left else MIDDLE for k in d]
    a.bar(at, [sum(v["by_hour"]["rides"]) / 1000 for v in d.values()], color=color, width=0.75)
    b.bar(at, [100 * sum(v["by_hour"]["timed"]) / sum(v["by_hour"]["planned"]) for v in d.values()], color=color, width=0.75)
    panel(a, "a", "Bus rides", "", "bus rides (thousands)"), panel(b, "b", "Stops that got a time", "", "% of the planned stops")
    fig.supxlabel("day")
    b.set_xticks(at, [f"{k:%a %-d %b}" for k in d], rotation=90, fontsize=8)
    for x in (a, b):
        x.grid(axis="x", visible=False)
    fig.legend(handles=[Patch(color=MIDDLE, label="used"), Patch(color=GREY, label="left out")], loc="outside upper right", ncols=2)
    return fig


@figure("timed-by-hour", "foundations")
def timed_by_hour(f):
    fig, (a, b) = panels(2, w=9, h=3.3)
    use = [v for v in f["days"].values() if "spread" in v]
    hours = range(5, 24)
    get = lambda v, h, c: dict(zip(v["by_hour"]["start_hour"], v["by_hour"][c])).get(h, np.nan)
    timed = np.array([[100 * get(v, h, "timed") / get(v, h, "planned") for h in hours] for v in use])
    rides = np.array([[get(v, h, "rides") / 1000 for h in hours] for v in use])
    for ax, t, (letter, title, y) in ((a, rides, ("a", "Bus rides", "bus rides (thousands)")), (b, timed, ("b", "Stops that got a time", "% of the planned stops"))):
        low, mid, high = np.nanquantile(t, (0.1, 0.5, 0.9), axis=0)
        ax.fill_between(hours, low, high, color=BLUES[0], lw=0, label="10% to 90% of the days"), ax.plot(hours, mid, color=MIDDLE, label="median day")
        panel(ax, letter, title, "hour the ride starts", y), ax.set_ylim(0), ax.set_xticks(range(6, 24, 3))
    b.legend(loc="lower right")
    return fig


@figure("hidden", "foundations")
def hidden(f):
    use = [v["hidden"] for v in f["days"].values() if "spread" in v]
    names = ["under 45", "45–75", "75–105", "105–150", "150–210", "210–300", "over 300"]
    get = lambda c: np.array([[dict((r["part"], r[c]) for r in v).get(p, np.nan) for p in range(7)] for v in use])
    fig, (a, b) = panels(2, w=9.5, h=3.4)
    n = np.nansum(get("n"), 0)
    a.bar(range(7), 100 * n / n.sum(), color=MIDDLE, width=0.7)
    panel(a, "a", "Time between the two reports", "time between the two reports (s)", "% of the hidden reports")
    for c, color, name in (("middle", MIDDLE, "median"), ("nine", JAM, "90th percentile")):
        v = np.nanmedian(get(c), 0)
        b.plot(range(7), v, "o-", color=color, mec=PAPER, label=name)
        for i in (1, 3):
            b.annotate(f"{v[i]:.0f}", (i, v[i]), textcoords="offset points", xytext=(0, 7 if c == "nine" else -13), ha="center", fontsize=8)
    panel(b, "b", "Error of the estimated time", "time between the two reports (s)", "error (s)")
    b.set_yscale("log"), b.set_yticks([5, 10, 20, 50, 100, 200], ["5", "10", "20", "50", "100", "200"]), b.minorticks_off(), b.legend(loc="upper left")
    for x in (a, b):
        x.set_xticks(range(7), names, rotation=30, ha="right")
    return fig


# --- 2. one section -------------------------------------------------------------------------------------------------------------


@figure("section-drawing")
def section_drawing():
    fig, ax = plt.subplots(figsize=(9, 2.6))
    bare(ax)
    x = [0, 2, 4, 6]
    for y, c, name, pts in ((0.07, MIDDLE, "line 1", [(-1, 0.9), (-0.4, 0.07), (6.4, 0.07), (7.2, 0.07)]), (-0.07, ORANGE, "line 2", [(-1, -0.9), (-0.4, -0.07), (4.5, -0.07), (5.2, -0.9), (6.2, -0.9)])):
        p = np.array(pts)
        ax.plot(p[:, 0], p[:, 1], color=c, lw=4, solid_capstyle="round", zorder=2)
        ax.text(p[0, 0] - 0.1, p[0, 1], name, ha="right", va="center", color=INK)
    for i, v in enumerate(x):
        stop(ax, v, 0, f"stop {'ABCD'[i]}", dy=-0.28)
    for a, b, t in ((0, 2, "section A–B\nboth lines"), (2, 4, "section B–C\nboth lines"), (4, 6, "section C–D\nline 1 only")):
        arrow(ax, (a + 0.1, 0.55), (b - 0.1, 0.55), color=MUTED, lw=1, style="<|-|>")
        ax.text((a + b) / 2, 0.68, t, ha="center", va="bottom", fontsize=8)
    ax.set_xlim(-1.9, 7.5), ax.set_ylim(-1.1, 1.3), ax.set_title("Lines and sections", loc="left", fontsize=10)
    return fig


@figure("shared", "foundations")
def shared(f):
    use = [v["shared"]["lines"] for v in f["days"].values() if "shared" in v]
    n = np.arange(1, 11)
    get = lambda c: np.array([[dict(zip(v["lines"], v[c])).get(k, 0) / sum(v[c]) * 100 for k in n] for v in use]).mean(0)
    fig, ax = panels(1, w=6.4, h=3.1)
    ax.bar(n - 0.2, get("sections"), width=0.36, color=CLEAR, label="sections"), ax.bar(n + 0.2, get("buses"), width=0.36, color=JAM, label="buses")
    ax.set_xticks(n, [*map(str, n[:-1]), "10+"]), ax.legend(), ax.grid(axis="x", visible=False)
    ax.set_title("Lines on a section", loc="left", fontsize=10), ax.set_xlabel("number of lines that drive the section in a day"), ax.set_ylabel("% of all sections or buses")
    return fig


@figure("example-section", "one_section")
def example_section(o):
    e = o["example"]
    t, minute, others = np.array(e["t"]), np.array(e["minute"]), np.array(e["others"])
    line = np.array(e["line"])
    edges = np.linspace(0, np.quantile(t, 0.985), 46)
    fig, ax = plt.subplots(1, 3, figsize=(10.5, 4.4), sharey=False)

    def ridges(a, groups, colors):
        for i, ((name, ok), c) in enumerate(zip(groups, colors)):
            h = np.histogram(t[ok], edges, density=True)[0]
            base, h = len(groups) - 1 - i, h / top * 1.5
            a.fill_between((edges[1:] + edges[:-1]) / 2, base, base + h, color=c, alpha=0.85, lw=0, zorder=5 + i), a.plot((edges[1:] + edges[:-1]) / 2, base + h, color=PAPER, lw=0.9, zorder=5 + i)
            a.plot([np.median(t[ok])] * 2, [base, base + 0.25], color=INK, lw=1.5, zorder=20)
            a.text(edges[-1], base + 0.12, f"{ok.sum():,}", ha="right", fontsize=8, color=MUTED, zorder=30)
        a.set_yticks(range(len(groups)), [g[0] for g in groups][::-1], fontsize=8), a.grid(axis="y", visible=False), a.set_xlim(0, edges[-1])

    top = np.histogram(t, edges, density=True)[0].max()
    hours = [(f"{h}:00–{h + 2}:00", (minute // 60 >= h) & (minute // 60 < h + 2)) for h in range(6, 22, 2)]
    ridges(ax[0], hours, [MIDDLE] * 8), panel(ax[0], "a", "By hour of the day", "travel time (s)", "hour of the day")
    cuts = np.quantile(others, np.linspace(0, 1, 7))
    ridges(ax[1], [(f"{a:.0f}–{b:.0f}", (others >= a) & (others < b)) for a, b in zip(cuts[:-1], cuts[1:])], [BLUES[min(i, 4)] for i in (0, 1, 2, 2, 3, 4)])
    panel(ax[1], "b", "By the other buses' time", "travel time (s)", "other buses' travel time,\nsame half hour and day (s)")
    names, n = np.unique(line, return_counts=True)
    ridges(ax[2], [(v, line == v) for v in names[np.argsort(-n)][:6]], [PURPLE] * 6), panel(ax[2], "c", "By line", "travel time (s)", "line")
    return fig


def _bands(ax, x, rows, color):
    """The median bus (line) and the middle half and 90% of the buses (bands), from quantiles of log travel time ÷ free-road time."""
    ok = [(v, r["quantiles"]) for v, r in zip(x, rows) if r.get("quantiles")]
    x, q = np.array([v for v, _ in ok], float), np.exp(np.array([r for _, r in ok]))
    ax.fill_between(x, q[:, 0], q[:, 4], color=BLUES[0], lw=0, label="90% of the buses"), ax.fill_between(x, q[:, 1], q[:, 3], color=BLUES[1], lw=0, label="middle half of the buses"), ax.plot(x, q[:, 2], color=color, label="median")
    ax.axhline(1, color=INK, lw=0.8, ls=":")


@figure("hour-and-state", "one_section")
def hour_and_state(o):
    fig, (a, b) = panels(2, w=10, h=3.7, sharey=True)
    s = o["shapes"]
    _bands(a, [r["hour"] + 0.5 for r in s["by_hour"]], s["by_hour"], JAM)
    _bands(b, [r["middle"] for r in s["by_state"]], s["by_state"], JAM)
    x = [r["middle"] for r in s["by_state"]]
    b.plot(x, x, color=RED, lw=1, ls="--", label="as slow as the other buses")
    panel(a, "a", "By hour of the day", "hour of the day", "travel time ÷ free-road time")
    panel(b, "b", "By congestion", "congestion (other buses' time ÷ free-road time)", "travel time ÷ free-road time")
    a.set_xticks(range(6, 24, 3)), a.set_yscale("log"), a.set_yticks([0.5, 1, 2, 4], ["0.5", "1", "2", "4"]), a.minorticks_off()
    fig.legend(*b.get_legend_handles_labels(), loc="outside upper center", ncols=4)
    return fig


@figure("hour-or-state", "one_section")
def hour_or_state(o):
    s = o["shapes"]["by_both"]
    states, periods = list(s), list(next(iter(s.values())))
    fig, (a, b) = panels(2, w=10, h=3.8)
    clock = lambda p: "–".join(f"{int(h)}:00" for h in p.split("–"))
    for j, (p, c) in enumerate(zip(periods, PERIOD_COLORS)):
        rows = [(i, s[n][p]["quantiles"]) for i, n in enumerate(states) if s[n][p]]
        if rows:
            x, q = np.array([r[0] for r in rows]), np.array([r[1] for r in rows])
            a.plot(x + (j - 2) * 0.09, np.exp(q[:, 2]), "o", color=c, mec=PAPER, label=clock(p)), a.vlines(x + (j - 2) * 0.09, np.exp(q[:, 0]), np.exp(q[:, 4]), color=c, lw=1.6)
            b.plot(x, np.exp(q[:, 4] - q[:, 0]), "o-", color=c, mec=PAPER, label=clock(p))
    panel(a, "a", "Median and 90% range", "", "travel time ÷ free-road time"), a.set_yscale("log"), a.set_yticks([0.5, 1, 2, 4], ["0.5", "1", "2", "4"]), a.minorticks_off()
    panel(b, "b", "Width of the 90% range", "", "95th ÷ 5th percentile of travel time"), b.set_ylim(1)
    fig.supxlabel("congestion (other buses' time ÷ free-road time)")
    fig.legend(*a.get_legend_handles_labels(), loc="outside upper center", ncols=5, title="time of day", title_fontsize=8.5)
    for x in (a, b):
        x.set_xticks(range(len(states)), states, rotation=25, ha="right")
    return fig


@figure("lines", "lines")
def lines(m):
    fig, (a, b) = plt.subplots(1, 2, figsize=(10.5, 4.6))
    h = np.array(m["halves"])
    lim = 60
    a.scatter(h[:, 0], h[:, 1], s=4, color=MIDDLE, alpha=0.35, lw=0)
    a.plot([-lim, lim], [-lim, lim], color=RED, lw=1, ls="--"), a.set_xlim(-lim, lim), a.set_ylim(-lim, lim), a.set_aspect("equal")
    a.text(26, 31, "same in both halves", rotation=45, rotation_mode="anchor", color=RED, fontsize=8.5)
    panel(a, "a", "Two halves of the days", "seconds slower than the other buses,\ndays 1, 3, 5, …", "seconds slower than the other buses,\ndays 2, 4, 6, …")
    v = m["seconds"]
    edges = np.arange(-4, 40.1, 2)
    for k, color, name in (("hour", JAM, "at one half hour"), ("day", GREY, "averaged over the day"), ("part", ORANGE, "added by the half hour")):
        x = np.array(v[k])
        b.hist(x.clip(edges[0], edges[-1] - 1e-6), edges, weights=np.full(len(x), 100 / len(x)), histtype="step", lw=2, color=color, label=name)
    b.axvline(0, color=INK, lw=0.8), b.legend(loc="upper right")
    panel(b, "b", "Size of the differences, per section", "typical difference between lines (s)", "% of the sections")
    return fig


@figure("line-example", "lines")
def line_example(m):
    e = m["example"]
    fig, ax = panels(1, w=8.5, h=3.3)
    x = (np.array(e["bin"]) * 30 + 6 * 60 + 15) / 60
    for k, color, name in (("a", MIDDLE, "days 1, 3, 5, …"), ("b", ORANGE, "days 2, 4, 6, …")):
        ax.plot(x, e[k], "o-", color=color, mec=PAPER, label=name)
    ax.axhline(0, color=INK, lw=0.8), ax.legend(loc="upper right"), ax.set_xticks(range(6, 24, 2))
    ax.set_title("One line on one section", loc="left", fontsize=10), ax.set_xlabel("hour of the day"), ax.set_ylabel("seconds slower than the other buses")
    return fig


@figure("arrivals", "arrivals")
def arrivals(m):
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.9), sharey=True)
    edges = np.array(m["edges"])
    for ax, flag, letter, title in zip(axes, ("end_there", "there"), "ab", ("The section that ends at the stop", "The section that starts at the stop")):
        for column, color, name in (("old", GREY, "old stop times"), ("new", JAM, "new stop times")):
            v = m[f"{flag}_{column}"]
            h = np.array(v["histogram"], float)
            ax.stairs(100 * h / h.sum(), edges, color=color, lw=2, label=name)
            ax.axvline(v["quantiles"][2], color=color, lw=1, ls=":")
        ax.axvline(0, color=INK, lw=0.8)
        panel(ax, letter, title, "extra time of buses seen standing at the stop (s)", "% of the sections")
    axes[0].legend(loc="upper left")
    return fig


@figure("arrivals-cost", "arrivals")
def arrivals_cost(m):
    fig, (a, b) = plt.subplots(1, 2, figsize=(10.5, 3.6))
    names = list(m["by_gap"])
    for i, g in enumerate(names):
        for side, (column, color, name) in zip((-0.15, 0.15), (("old", GREY, "old stop times"), ("new", JAM, "new stop times"))):
            _spread_bar(a, i + side, np.array(m["by_gap"][g][column]["quantiles"]), color, name if i == 0 else None)
        _spread_bar(b, i, np.array(m["scatter"][g]["ratio"]), JAM)
    a.axvline(0, color=INK, lw=0.8), b.axvline(1, color=INK, lw=0.8), a.legend(loc="upper right")
    for ax in (a, b):
        ax.set_yticks(range(len(names)), names), ax.set_ylim(len(names) - 0.5, -0.5), ax.grid(axis="y", visible=False)
    panel(a, "a", "Buses seen standing at the stop", "extra time on the section before it (s)", "time between reports")
    panel(b, "b", "Spread between buses", "with the new stop times ÷ with the old ones", " ")
    return fig


@figure("each-section", "in_seconds")
def each_section(m):
    fig, (a, b) = plt.subplots(1, 2, figsize=(10.5, 4.2), gridspec_kw={"width_ratios": [1, 1.25]})
    edges = np.arange(0, 101, 5)
    for unit, color, name in (("log", GREY, "log of travel time"), ("seconds", JAM, "travel time in seconds")):
        v = 100 * np.array(m["1"][unit]["each"]["bus"])
        a.hist(v, edges, weights=np.full(len(v), 100 / len(v)), histtype="step", lw=2, color=color, label=name)
        a.axvline(np.median(v), color=color, lw=1, ls=":")
    a.set_ylim(0, a.get_ylim()[1] * 1.22), a.legend(loc="upper left", fontsize=8.5)
    panel(a, "a", "Part that differs from bus to bus", "% of the section's variance between buses close in time", "% of the sections")
    kinds = (("hour", "half hour\nof the day"), ("day", "day to day"), ("within", "road changes within\nthe half hour"), ("bus", "bus to bus"))
    for j, (k, color) in enumerate((("1", CLEAR), ("3", MIDDLE), ("8", JAM))):
        for i, (c, _) in enumerate(kinds):
            q, y = 100 * np.array(m[k]["seconds"]["quantiles"][c]), i + (j - 1) * 0.25
            b.plot(q[[0, 4]], [y, y], color=color, lw=1.2), b.plot(q[[1, 3]], [y, y], color=color, lw=6, solid_capstyle="butt", label=("1 section" if k == "1" else f"{k} sections in a row") if i == 0 else None)
            b.plot(q[2], y, "o", ms=5, color=PAPER, mec=INK, mew=1, zorder=5)
    b.set_yticks(range(4), [n for _, n in kinds]), b.invert_yaxis(), b.grid(axis="y", visible=False), b.axvline(0, color=INK, lw=0.8)
    panel(b, "b", "All four parts, in seconds", "% of the variance of the travel time in seconds", "part of the variance"), b.legend(loc="upper right", fontsize=8.5)
    return fig


@figure("fair-percent", "in_seconds")
def fair_percent(m):
    from matplotlib.lines import Line2D

    fig, (a, b) = plt.subplots(1, 2, figsize=(10.5, 4.3))
    for e, color in zip(m["1"]["seconds"]["examples"], (GREEN, MIDDLE, PURPLE)):
        x, y, w = (np.array(e[c], float) for c in ("mean_s", "bus_s", "pairs"))
        u, v = np.log(x), np.log(y)
        u0, v0 = np.average(u, weights=w), np.average(v, weights=w)
        a.plot(x, y, "o", ms=4.5, color=color, mec=PAPER, mew=0.6, label=f"slope {e['slope'][0]:.2f}")
        ends = np.array([x.min(), x.max()])
        a.plot(ends, np.exp(v0 + e["slope"][0] * (np.log(ends) - u0)), color=color, lw=1.6)
        a.plot(ends, np.exp(v0 + np.log(ends) - u0), color=color, lw=1, ls=":")
    a.set_xscale("log"), a.set_yscale("log")
    for axis, ticks in ((a.xaxis, (30, 40, 50, 70, 100, 140, 200, 400)), (a.yaxis, (5, 7, 10, 15, 20, 30, 50, 100))):
        axis.set_major_locator(FixedLocator(ticks)), axis.set_major_formatter("{x:.0f}"), axis.set_minor_locator(NullLocator())
    lines = [Line2D([], [], color=MUTED, lw=1.6, label="fitted line"), Line2D([], [], color=MUTED, lw=1, ls=":", label="fixed percentage")]
    a.legend(handles=[*a.get_legend_handles_labels()[0], *lines], fontsize=8.5, loc="upper left")
    panel(a, "a", "Three sections", "mean travel time in the half hour (s, log scale)", "spread between buses close in time (s, log scale)")
    edges = np.arange(-0.5, 2.01, 0.1)
    for k, color in (("1", CLEAR), ("3", MIDDLE), ("8", JAM)):
        v = np.array(m[k]["seconds"]["slopes"]["slope"])
        b.hist(np.clip(v, edges[0], edges[-1] - 1e-6), edges, weights=np.full(len(v), 100 / len(v)), histtype="step", lw=2, color=color, label="1 section" if k == "1" else f"{k} sections in a row")
    top = b.get_ylim()[1] * 1.2
    b.set_ylim(0, top), b.legend(loc="upper right", fontsize=8.5)
    for x, text in ((0, "fixed\nseconds"), (1, "fixed\npercentage")):
        b.axvline(x, color=INK, lw=0.9, ls="--"), b.text(x - 0.03, top * 0.98, text, ha="right", va="top", fontsize=8, color=MUTED)
    panel(b, "b", "Every section", "slope", "% of the sections")
    return fig


CONG = "congestion of the half hour (other buses' time ÷ free-road time)"
LEVEL_COLORS = lambda n: [CONGESTION(i / (n - 1)) for i in range(n)]


def _per_level(ax, rows, names, key, color, label, ls="-", band=True, scale=1.0):
    """A measure per level of congestion: the median section (line with dots) and the middle half of the sections (band)."""
    here = [i for i, n in enumerate(names) if n in rows and key in rows[n]]
    q = scale * np.array([rows[names[i]][key] for i in here])
    if band:
        ax.fill_between(here, q[:, 1], q[:, 3], color=color, alpha=0.13, lw=0)
    ax.plot(here, q[:, 2], ls=ls, marker="o", ms=4.5, color=color, mec=PAPER, label=label)


def panel(ax, letter, title, x, y):
    """A panel's short name, lettered for the caption, and the names of its axes. The caption under the figure explains it."""
    ax.set_title(f"({letter}) {title}", loc="left", fontsize=10), ax.set_xlabel(x), ax.set_ylabel(y)


@figure("levels", "by_congestion")
def levels(m):
    r, names = m["1"], m["states"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(10.5, 4.4), gridspec_kw={"width_ratios": [1, 1.1]})
    hours = sorted(r["by_hour"], key=int)
    n = np.array([r["by_hour"][h] for h in hours], float)
    share = 100 * n / n.sum(1, keepdims=True)
    a.stackplot([int(h) + 0.5 for h in hours], share.T, colors=LEVEL_COLORS(len(names)), labels=names, edgecolor=PAPER, lw=0.5)
    a.set_xlim(6, 23), a.set_ylim(0, 100), a.set_xticks(range(6, 24, 3), [f"{h}:00" for h in range(6, 24, 3)]), a.grid(False)
    a.legend(*[x[::-1] for x in a.get_legend_handles_labels()], loc="center left", bbox_to_anchor=(1.0, 0.5), fontsize=8, title="congestion", title_fontsize=8)
    panel(a, "a", "Congestion through the day", "hour of the day", "% of the hour's buses")
    same = m["1_split"]["same_set"]
    here = [s for s in names if s in same]
    for k, color, name in (("close", JAM, "between buses close in time"), ("between", ORANGE, "between half hours"), ("hour", PURPLE, "between hours of the day"), ("line", GREEN, "between lines")):
        q = np.array([same[s][k] for s in here])
        b.fill_between(range(len(here)), q[:, 1], q[:, 3], color=color, alpha=0.13, lw=0), b.plot(range(len(here)), q[:, 2], "o-", color=color, ms=4.5, mec=PAPER, label=name)
    b.set_ylim(0, 80), b.legend(loc="upper left", fontsize=8)
    panel(b, "b", "Differences at the same congestion", CONG.replace(" (", "\n("), "how much they differ (s)")
    b.set_xticks(range(len(here)), here, rotation=30, ha="right")
    return fig


@figure("same-hour-or-level", "same_hour_or_level")
def same_hour_or_level(m):
    """One section's half hours by time of day and by congestion; over all sections, how far the other days' half hours are, split in a shift and a spread."""
    fig, ((a, b), (c, d)) = plt.subplots(2, 2, figsize=(10.5, 7.6))
    e, names = m["example"], m["levels"]
    y, top = np.array(e["seconds"]) / 60, 1.02 * max(e["seconds"]) / 60
    for ax, x in ((a, np.array(e["hour"])), (b, np.array(e["now"]))):
        ax.plot(x, y, "o", ms=2.4, color=MIDDLE, alpha=0.45, mew=0), ax.set_ylim(0, top)
    a.set_xticks(range(6, 24, 3), [f"{h}:00" for h in range(6, 24, 3)])
    b.set_xscale("log"), b.xaxis.set_major_locator(FixedLocator([1, 1.5, 2, 3, 5, 8])), b.xaxis.set_minor_locator(NullLocator()), b.set_xticklabels(["1", "1.5", "2", "3", "5", "8"])
    panel(a, "a", "One section, by time of day", "time of day", "mean travel time in the half hour (min)")
    panel(b, "b", "The same, by congestion", "congestion of the half hour\n(other buses' time ÷ free-road time)", "mean travel time in the half hour (min)")
    for ax, key in ((c, "above"), (d, "spread")):
        for way, color in (("time of day", ORANGE), ("congestion", JAM)):
            q = np.array([m["by_level"][n][way][key] for n in names])
            ax.fill_between(range(len(names)), q[:, 1], q[:, 3], color=color, alpha=0.15, lw=0), ax.plot(range(len(names)), q[:, 2], "o-", color=color, ms=5, mec=PAPER, label=f"same {way}")
        ax.set_xticks(range(len(names)), names, rotation=30, ha="right"), ax.axhline(0, color=INK, lw=0.8), ax.legend(loc="upper left")
    panel(c, "c", "All sections: shift", "congestion of the half hour", "this half hour minus the others, on average (s)")
    panel(d, "d", "All sections: spread around the shift", "congestion of the half hour", "spread (s)")
    return fig


@figure("predict", "predict")
def predict(m):
    fig, (a, b) = plt.subplots(1, 2, figsize=(10.5, 4.8), gridspec_kw={"width_ratios": [1.35, 1]})
    steps = m["steps"][1:]
    said = {"the hour": "half hour of the day", "the line": "line", "line and hour": "line and half hour", "+ the road now": "… + previous buses", "+ the ride so far": "… + its own last sections", "+ road and ride": "… + both", "+ road, ride and gap": "… + both + wait since\nits line's previous bus"}
    for i, st in enumerate(steps):
        q = 100 * np.array(m["share"][st])
        a.plot(q[[0, 4]], [i, i], color=MIDDLE, lw=1.2), a.plot(q[[1, 3]], [i, i], color=MIDDLE, lw=7, solid_capstyle="butt", alpha=0.5), a.plot(q[2], i, "o", ms=6, color=MIDDLE, mec=PAPER, zorder=5)
        a.text(49, i, f"{m['seconds'][st][2]:.1f} s", va="center", ha="right", fontsize=8.5, color=INK)
    a.text(49, -0.8, "error left", va="bottom", ha="right", fontsize=8.5, color=MUTED)
    a.set_yticks(range(len(steps)), [said[st] for st in steps], fontsize=9), a.grid(axis="y", visible=False), a.set_xlim(0, 50), a.set_ylim(len(steps) - 0.5, -1.3), a.set_xticks(range(0, 41, 10))
    panel(a, "a", "Forecasts of one bus", "% of variance removed on unseen days", "forecast from")
    lv, names = m["levels"], list(m["levels"])
    for st, color, name in (("level and line", GREEN, "+ line"), ("level and hour", PURPLE, "+ half hour of the day"), ("+ ride, road and gap", ORANGE, "+ everything in (a)")):
        q = 100 * np.array([lv[n]["share"][st] for n in names])
        b.fill_between(range(len(names)), q[:, 1], q[:, 3], color=color, alpha=0.13, lw=0), b.plot(range(len(names)), q[:, 2], "o-", color=color, ms=4.5, mec=PAPER, label=name)
    b.axhline(0, color=INK, lw=0.8), b.legend(loc="upper right", fontsize=8.5)
    panel(b, "b", "Within one level of congestion", CONG.replace(" (", "\n("), "% of remaining variance removed")
    b.set_xticks(range(len(names)), names, rotation=30, ha="right")
    return fig


@figure("percent-by-congestion", "spread_by_congestion")
def percent_by_congestion(m):
    fig, ax = panels(1, w=7.4, h=3.2)
    for i, (way, color) in enumerate((("congestion", JAM), ("time of day", GREY))):
        for j, k in enumerate(("1", "3", "8")):
            v = m[k][way]
            if v["stretches"] < 20:
                continue
            q, y = v["quantiles"], j + (i - 0.5) * 0.3
            ax.hlines(y, q[0], q[4], color=color, lw=1.2), ax.hlines(y, q[1], q[3], color=color, lw=7, alpha=0.35), ax.plot(q[2], y, "o", color=color, mec=PAPER, ms=8, label=f"by {way}" if j == 0 else None)
    ax.axvline(1, color=INK, lw=0.9, ls=":"), ax.set_yticks(range(3), ("1 section", "3 sections\nin a row", "8 sections\nin a row")), ax.set_ylim(2.5, -0.5), ax.grid(axis="y", visible=False), ax.set_xlim(-0.1, 1.8), ax.legend(loc="lower right", fontsize=8.5)
    ax.set_title("How the spread between buses grows with the time", loc="left", fontsize=10), ax.set_xlabel("slope (0: fixed seconds, 1: fixed percentage)"), ax.set_ylabel("length of the stretch")
    return fig


@figure("families-split", "families", "families_hour_250", "families_state_250")
def families_split(m, hour, state):
    fig, ax = panels(1, w=8, h=3.6)
    for v, color, ls, name in ((hour, JAM, "-", "by hour of the day"), (state, ORANGE, "-", "by congestion, any hour"), (m, GREY, ":", "by congestion, all buses")):
        rows = v["1"]["by_state"]
        ax.plot(range(len(rows)), [100 * r["two_better"] for r in rows.values()], ls=ls, marker="o", ms=5, color=color, mec=PAPER, label=name)
    names = list(m["1"]["by_state"])
    ax.set_xticks(range(len(names)), names), ax.set_ylim(0, 95), ax.legend(loc="upper left", ncols=3, fontsize=8.5)
    ax.set_title("When is one lognormal not enough?", loc="left", fontsize=10), ax.set_xlabel("congestion (time ÷ free-road time)"), ax.set_ylabel("% of cases where two\nlognormals are clearly better")
    return fig


def ridge(ax, rows, top, step, letter, title, ylabel, ordered=True):
    """One ridge per class of buses: the histogram of its travel times (each scaled to its own peak), with the median and the 5%, 95% and 99% points."""
    t = (np.arange(top // step + 1) + 0.5) * step
    for i, r in enumerate(rows):
        n = np.convolve(np.array(r["counts"], float), [0.25, 0.5, 0.25], mode="same")
        d = n / n.max() * 1.4
        color = CONGESTION(0.2 + 0.7 * i / max(len(rows) - 1, 1)) if ordered else BLUES[2]
        ax.fill_between(t, i, i + d, color=color, alpha=0.8, lw=0, zorder=len(rows) - i), ax.plot(t, i + d, color=INK, lw=0.5, alpha=0.6, zorder=len(rows) - i)
        q5, q50, q95, q99 = r["quantiles"]
        ax.plot([q50, q50], [i, i + 0.55], color=INK, lw=2.2, zorder=50)
        for q in (q5, q95):
            ax.plot([q, q], [i, i + 0.35], color=INK, lw=1.2, zorder=50)
        ax.plot([q99, q99], [i, i + 0.35], color=RED, lw=1.6, zorder=50)
    short = {"under 0.5 of the usual gap": "under 0.5", "over 2 times the usual gap": "over 2"}
    ax.set_yticks(np.arange(len(rows)) + 0.15, [f"{short.get(r['name'], r['name'].replace(' of the section', ''))}  ({r['buses']:,})" for r in rows], fontsize=7.5)
    ax.set_xlim(0, top), ax.set_ylim(-0.2, len(rows) + 1.1), ax.grid(axis="y", visible=False)
    panel(ax, letter, title, "travel time (s)", ylabel)
    ax.title.set_fontsize(9.5)


def ridges_of(e, s):
    from matplotlib.lines import Line2D

    fig = plt.figure(figsize=(11.5, 10))
    grid = fig.add_gridspec(2, 3, height_ratios=[1.3, 1])
    ridge(fig.add_subplot(grid[0, 0]), e["the last buses"], e["top"], e["step"], "a", "Previous buses", "previous buses' time ÷ free-road time")
    ridge(fig.add_subplot(grid[0, 1:]), e["the hour"], e["top"], e["step"], "b", "Hour of the day", "hour of the day")
    for j, (f, title, ylabel, ordered) in enumerate((("the line", "Line", "line", False), ("its ride so far", "Its own last sections", f"its time on the last {s['sections_before']} sections,\ncompared with usual", True), ("the gap", "Since its line's last bus", "time since its line's last bus\n÷ the usual gap", True))):
        ax = fig.add_subplot(grid[1, j])
        level = e["line_level"] if f == "the line" else e["level"]
        if e[f]:
            ridge(ax, e[f], e["top"], e["step"], "cde"[j], f"{title}\n(congestion {level} only)", ylabel, ordered=ordered)
        else:
            ax.axis("off")
    marks = [Line2D([], [], color=INK, lw=2.2, label="median"), Line2D([], [], color=INK, lw=1.2, label="5th and 95th percentiles"), Line2D([], [], color=RED, lw=1.6, label="99th percentile")]
    fig.legend(handles=marks, loc="outside lower left", ncols=3, fontsize=8.5)
    return fig


for _i, _name in enumerate(("ridges-busiest", "ridges-jammed", "ridges-typical")):
    figure(_name, "ridges", settings=True)(lambda m, i=_i: ridges_of(m["examples"][i], m["settings"]))


@figure("tails", "tails")
def tails(m):
    names = m["levels"]
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 4.5), sharey=False)
    for ax, k, letter in zip(axes, ("1", "3", "8"), "abc"):
        rows = m[k]["tails"]
        for key, color, label, sign in (("late_99", RED, "99th percentile", 1), ("late_95", JAM, "95th percentile", 1), ("early_95", GREEN, "5th percentile", -1), ("early_99", ORANGE, "1st percentile", -1)):
            _per_level(ax, rows, names, key, color, label, scale=sign)
        ax.axhline(0, color=INK, lw=1)
        panel(ax, letter, f"{k} section{'s' if k != '1' else ''}", "", "seconds from the median")
        ax.set_xticks(range(len(names)), names, rotation=30, ha="right")
    fig.supxlabel(CONG)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside upper center", ncols=4, fontsize=8.5)
    return fig


@figure("what-differs", "tails")
def what_differs(m):
    names = m["levels"]
    fig, axes = plt.subplots(2, 2, figsize=(10.5, 7), sharex=True)
    for i, k in enumerate(("1", "3")):
        for j, (key, title) in enumerate((("median", "medians"), ("limit_95", "95th percentiles"))):
            ax = axes[i, j]
            for what, color in (("line", GREEN), ("half hour", PURPLE)):
                rows = m[k]["differs"][what]
                _per_level(ax, rows, names, key, color, f"{what}s, typical section")
                here = [n for n in names if n in rows]
                ax.plot([names.index(n) for n in here], [rows[n][key][4] for n in here], ls=":", color=color, lw=1.6, label=f"{what}s, sections where they differ most")
            ax.axhline(0, color=INK, lw=0.8)
            panel(ax, "abcd"[2 * i + j], f"{k} section{'s' if k != '1' else ''}: {title}", "", "how much they differ (s)")
            if i:
                ax.set_xticks(range(len(names)), names, rotation=30, ha="right")
    fig.supxlabel(CONG)
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="outside upper center", ncols=4, fontsize=8.5)
    return fig


@figure("real-or-usable", "real_or_usable")
def real_or_usable(m):
    names = m["levels"]
    fig, axes = plt.subplots(2, 2, figsize=(10.5, 7), sharex=True, gridspec_kw={"height_ratios": [1.3, 1]})
    for j, what in enumerate(("lines", "half hours")):
        rows = m[what]
        here = [i for i, n in enumerate(names) if n in rows]
        q = lambda key: np.array([rows[names[i]][key][2] for i in here])
        top, bottom = axes[0, j], axes[1, j]
        top.plot(here, q("buses_s"), "o-", color=GREY, ms=4.5, mec=PAPER, label="between single buses")
        top.plot(here, q("true_s"), "o-", color=GREEN, ms=4.5, mec=PAPER, label=f"between {what}")
        top.plot(here, q("noise_s"), "o--", color=RED, ms=4.5, mec=PAPER, label=f"noise in one {what[:-1]}'s average")
        top.set_yscale("log"), top.yaxis.set_major_locator(FixedLocator([2, 5, 10, 20, 50, 100])), top.yaxis.set_major_formatter("{x:.0f}"), top.yaxis.set_minor_locator(NullLocator())
        panel(top, "ab"[j], f"{what.capitalize()}: real differences and noise", "", "how much they differ (s)")
        top.legend(loc="upper left", fontsize=8)
        g = q("gain_s")
        bottom.bar(here, g, color=[GREEN if v > 0 else RED for v in g], width=0.55)
        bottom.axhline(0, color=INK, lw=0.8)
        panel(bottom, "cd"[j], f"{what.capitalize()}: does it help a forecast?", "", "gain on unseen days (s)")
        bottom.set_xticks(range(len(names)), names, rotation=30, ha="right")
    fig.supxlabel(CONG)
    return fig


@figure("timing", "one_section")
def timing(o):
    t = o["timing"]
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.6))
    x = np.array(t["gaps"]["1"]["gap"])
    for k, c, name in (("1", JAM, "1 section"), ("3", MIDDLE, "3 sections in a row"), ("8", CLEAR, "8 sections in a row")):
        v = t["gaps"][k]
        # The standard deviation of the log travel time, as the percentage it means: one standard deviation slower than the others.
        sd = [(np.sqrt(a), e / 2 / np.sqrt(a)) for a, e in v["log_var"]]
        dots(axes[0], v["gap"], [[100 * np.expm1(s), 100 * np.exp(s) * e] for s, e in sd], c, name)
    panel(axes[0], "a", "How much buses differ", "time between reports around the stops (s)", "spread around the other buses (%)"), axes[0].set_ylim(0), axes[0].legend(fontsize=8.5)
    root = lambda rows: [[np.sign(v) * np.sqrt(abs(v)), e / 2 / max(np.sqrt(abs(v)), np.sqrt(e))] for v, e in rows]
    dots(axes[1], x, root(t["shared_stop"]["next"]), RED, "next section"), dots(axes[1], x, root(t["shared_stop"]["one_apart"]), GREY, "section after next")
    axes[1].axhline(0, color=INK, lw=0.8), axes[1].legend(loc="lower left", fontsize=8.5)
    panel(axes[1], "b", "Delays on two sections", "time between reports around the shared stop (s)", "√ covariance of the delays (s)")
    lag = [r["lag"] for r in t["lags"]]
    axes[2].bar(lag, [r["corr_log"] for r in t["lags"]], color=[RED, *[MIDDLE] * 7], width=0.6), axes[2].grid(axis="x", visible=False), axes[2].set_xticks(lag)
    panel(axes[2], "c", "Further down the road", "sections further on", "correlation of the delays")
    return fig


SHOWN = {"normal": ORANGE, "gamma": GREEN, "lognormal": MIDDLE, "lognormal from a least time": PURPLE, "two lognormals": RED}


@figure("families", "families")
def families(m):
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.8), sharey=True)
    plain = {"no family (smoothed)": "smoothed histogram", "lognormal": "one lognormal"}
    for ax, k, letter, title in ((axes[0], "1", "a", "One section"), (axes[1], "3", "b", "Three sections in a row")):
        rows = m[k]["by_state"]
        if k == "1":
            order = sorted(next(iter(rows.values()))["families"], key=lambda n: -np.mean([r["families"][n]["off"][2] for r in rows.values()]))
        for i, (state, r) in enumerate(rows.items()):
            ax.plot([100 * r["families"][n]["off"][2] for n in order], np.arange(len(order)) + (i - 2.5) * 0.11, "o", ms=5, color=CONGESTION(i / max(len(rows) - 1, 1)), mec=PAPER, mew=0.5, label=state)
        ax.set_yticks(range(len(order)), [plain.get(n, n) for n in order]), ax.set_xlim(0, None)
        panel(ax, letter, title, "largest error in the share of buses (percentage points)", "distribution" if k == "1" else " ")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside upper center", ncols=6, title="congestion (travel time ÷ free-road time)", title_fontsize=8.5)
    return fig


@figure("family-limits", "families")
def family_limits(m):
    fig, axes = plt.subplots(2, 2, figsize=(10.5, 6.6), sharey="row", sharex=True)
    rows = m["1"]["by_state"]
    x = np.arange(len(rows))
    said = {"lognormal": "one lognormal", "two lognormals": "two lognormals", "normal": "normal"}
    for r_, (line, share, early, late, top) in enumerate(((axes[0], 5, 5, 3, 16), (axes[1], 1, 6, 4, 6))):
        for c_, (ax, i, title, y) in enumerate(((line[0], early, f"Fastest {share}%", "% of buses beyond the limit"), (line[1], late, f"Slowest {share}%", ""))):
            for j, n in enumerate(("lognormal", "two lognormals", "normal")):
                of = lambda v: 100 * (1 - v if i >= 5 else v)
                mean = np.array([of(r["families"][n]["over"][i]) for r in rows.values()])
                q = np.sort([[of(r["families"][n]["over_by_cell"][e][i]) for e in (0, 4)] for r in rows.values()], axis=1)
                ax.vlines(x + (j - 1) * 0.2, q[:, 0], np.minimum(q[:, 1], top), color=SHOWN[n], lw=2, alpha=0.5), ax.plot(x + (j - 1) * 0.2, mean, "o", color=SHOWN[n], mec=PAPER, label=said[n])
            ax.axhline(share, color=INK, lw=1, ls="--", label="where it should be")
            panel(ax, "abcd"[2 * r_ + c_], title, "", y if c_ == 0 else " "), ax.set_ylim(0, top), ax.set_xticks(x, list(rows), rotation=30, ha="right"), ax.tick_params(labelbottom=True)
    fig.supxlabel("congestion (travel time ÷ free-road time)")
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="outside upper center", ncols=4, fontsize=8.5)
    return fig


@figure("family-example", "families")
def family_example(m):
    from families import FAMILIES as F  # the densities themselves, so that the curve is the one that was judged
    from families import density_from

    fig, axes = plt.subplots(2, 3, figsize=(10.5, 5.8))
    said = {"lognormal": "one lognormal", "two lognormals": "two lognormals", "normal": "normal"}
    for j, (line, (kind, title)) in enumerate(zip(axes, (("typical", "Typical section"), ("busiest", "Busiest section")))):
        for i, (ax, r) in enumerate(zip(line, example_levels(m["1"]["examples"][kind]))):
            n, width = np.array(r["times"], float), 4
            h = 100 * n[: 900 // width * width].reshape(-1, width).sum(1) / n.sum() / width
            t = np.arange(len(h)) * width + width / 2
            ax.bar(t, h, width=width, color=BLUES[0], lw=0, label="buses")
            fine = np.arange(1, 900) / r["seconds"]
            for name in ("lognormal", "two lognormals", "normal"):
                assert name in F
                ax.plot(fine * r["seconds"], 100 * density_from(name, r["parameters"][name], fine, r["least"]) / r["seconds"], color=SHOWN[name], lw=1.5, label=said[name])
            ax.set_xlim(0, np.searchsorted(np.cumsum(n), 0.99 * n.sum()) * 1.15), ax.set_ylim(0, None), ax.grid(axis="y", visible=False)
            panel(ax, "abcdef"[3 * j + i], f"{title}, {r['state']}", "", "")
    fig.supxlabel("travel time (s)"), fig.supylabel("% of the buses per second", fontsize=9.5)
    fig.legend(*axes.flat[0].get_legend_handles_labels(), loc="outside upper center", ncols=4, fontsize=8.5)
    return fig


def example_levels(rows):
    """The levels of congestion of an example section that the picture shows: the clearest, one in between and the most congested."""
    return rows[0], rows[len(rows) // 2], rows[-1]


@figure("fine-levels", "fine_levels")
def fine_levels(m):
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.2))
    shown = (("typical", "1.25–1.5", "Typical section"), ("busiest", "1.5–1.8", "Busiest section"))
    for ax, (kind, level, title), letter in zip(axes, shown, "ab"):
        for way, color in (("half hour", BLUES[1]), ("within 5 min", RED)):
            n, width = np.array(m["examples"][kind][way][level]["times"], float), 4
            h = 100 * n[: 900 // width * width].reshape(-1, width).sum(1) / n.sum() / width
            ax.step(np.arange(len(h)) * width, h, where="post", color=color, lw=1.5, label=f"level from the {way}" if way == "half hour" else "level from the buses within 5 min")
        ax.set_xlim(0, np.searchsorted(np.cumsum(n), 0.99 * n.sum()) * 1.15), ax.set_ylim(0, None), ax.legend(loc="upper right", fontsize=8.5)
        panel(ax, letter, f"{title}, {level}", "travel time (s)", "% of the buses per second")
    c = axes[2]
    for way, color in zip(m["ways"], (BLUES[1], GREY, RED)):
        v = m["by_way"][way]["by_level"]
        names = [n for n in m["levels"] if n in v]
        c.plot(range(len(names)), [100 * v[n]["clearly"] for n in names], "o-", color=color, ms=5, mec=PAPER, label=f"level from the {way}" if way == "half hour" else f"level from the buses {way}")
    c.set_xticks(range(len(names)), names, rotation=30, ha="right"), c.set_ylim(0, 20), c.legend(loc="upper left", fontsize=8.5)
    panel(c, "c", "All sections", "level of congestion", "cases with two groups plain to see (%)")
    return fig


@figure("two-groups", "two_groups")
def two_groups(m):
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.8))
    for ax, letter, kind, title in ((axes[0], "a", "typical", "Typical section, all lines"), (axes[1], "b", "busiest, one line", "Busiest section, one line")):
        e = m["examples"][kind]
        n, t = np.array(e["times"], float), (np.arange(len(e["times"])) + 0.5) * e["step"]
        ax.bar(t, 100 * n / n.sum() / e["step"], width=e["step"], color=BLUES[0], lw=0, label="from our stop times"), ax.plot(t, 100 * np.array(e["intervals"]), color=RED, lw=2, label="without stop times")
        panel(ax, letter, title, "travel time (s)", "% of the buses per second"), ax.set_xlim(0, 250)
    axes[0].legend(fontsize=8.5)
    return fig


@figure("two-groups-count", "two_groups")
def two_groups_count(m):
    fig, (a, b) = panels(2, w=10.5, h=3.8)
    rows = m["by_state"]
    x = np.arange(len(rows))
    for i, (kind, color, name) in enumerate((("times", BLUES[1], "from our stop times"), ("intervals", RED, "without stop times"), ("made_up", GREY, "simulated, one lognormal"))):
        a.bar(x + (i - 1) * 0.27, [100 * r[kind] for r in rows.values()], width=0.25, color=color, label=name)
    a.set_xticks(x, list(rows), rotation=30, ha="right"), a.legend(fontsize=8.5)
    panel(a, "a", "Two lognormals clearly better", "congestion of the half hour (other buses' time ÷ free-road time)", "% of the cases")
    apart, _, share = np.array(m["apart_and_share"]).T
    b.plot(apart, 100 * share, "o", ms=4, color=RED, alpha=0.5, lw=0, mec="none"), b.set_ylim(0, 100), b.set_xlim(0, np.quantile(apart, 0.98))
    panel(b, "b", "The two parts of the fit", "slow part's median − quick part's median (s)", "% of the buses in the slow part")
    return fig


@figure("two-groups-hours", "two_groups")
def two_groups_hours(m):
    rows = groups_hours(m["by_hour"])
    fig, axes = plt.subplots(1, len(rows), figsize=(10.5, 3.5), sharex=True, sharey=True)
    for i, (ax, r) in enumerate(zip(np.atleast_1d(axes), rows)):
        n, t = np.array(r["times"], float), (np.arange(len(r["times"])) + 0.5) * 5
        ax.bar(t, 100 * n / n.sum() / 5, width=5, color=BLUES[0], lw=0, label="from our stop times"), ax.plot(t, 100 * np.array(r["intervals"]), color=RED, lw=2, label="without stop times")
        a, b = (int(h) for h in r["hour"].split("–"))
        panel(ax, "abcdefgh"[i], f"{a}:00–{b}:00", "", "% of the buses per second" if i == 0 else " "), ax.set_xlim(20, 250)
    fig.supxlabel("travel time (s)")
    fig.legend(*np.atleast_1d(axes)[0].get_legend_handles_labels(), loc="outside upper center", ncols=2, fontsize=8.5)
    return fig


def groups_hours(every):
    """The hours of the day that the picture of one line shows: up to five, spread evenly over the hours it has."""
    return [every[i] for i in np.unique(np.linspace(0, len(every) - 1, min(len(every), 5)).round().astype(int))]


@figure("lights", "lights")
def lights(m):
    fig, (a, b) = panels(2, w=10.5, h=3.8)
    x = (np.arange(len(m["all"]["correlation"])) + 0.5) * m["step"]
    for k, color, name in (("all", JAM, "all pairs"), ("out_of_step", ORANGE, "pairs reporting out of step")):
        a.errorbar(x, m[k]["correlation"], 2 * np.array(m[k]["error"]), fmt="o-", color=color, mec=PAPER, label=name)
    for k, color in zip(m["by_period"], (GREEN, ORANGE, PURPLE, RED)):
        start, end = k.split("–")
        b.plot(x, m["by_period"][k]["correlation"], "o-", ms=4, color=color, mec=PAPER, label=f"{start}:00–{end}:00")
    for ax, letter, title in ((a, "a", "All day"), (b, "b", "By time of day")):
        ax.axhline(0, color=INK, lw=0.8), ax.set_xticks(range(0, 301, 30)), ax.legend(fontsize=8.5)
        panel(ax, letter, title, "time between the two buses (s)", "correlation of their delays")
    return fig


@figure("lights-sections", "lights")
def lights_sections(m):
    fig, (a, b) = panels(2, w=10.5, h=3.6)
    v = np.array(m["by_section"], float)
    edges = np.arange(-0.4, 0.81, 0.05)
    sure = v[:, 3] > 2 * v[:, 4]
    a.hist([v[sure, 3], v[~sure, 3]], edges, stacked=True, color=[JAM, GREY], label=["clearly above 0", "not clear"]), a.axvline(0, color=INK, lw=0.9), a.legend(fontsize=8.5)
    panel(a, "a", "Strength of the pattern", "correlation one cycle apart − half a cycle off", "number of sections")
    n = np.array(m["cycles"])
    b.bar(np.arange(len(n)) * m["step"], n, width=0.85 * m["step"], align="edge", color=JAM), b.set_xlim(60, 160)
    panel(b, "b", "Length of the cycle", "cycle length (s)", "number of sections")
    return fig


LEAST_STRETCHES = 30  # fewer stretches than this at a level of congestion: not drawn as a distribution
PART_NAMES = {"line": "its line", "gap": "the gaps ahead", "ride": "its ride so far"}


def _spread_bar(ax, y, q, color, label=None):
    """How a number is spread over stretches: 80% of them (thin), the middle half (thick) and the median (dot)."""
    ax.plot(q[[0, 4]], [y, y], color=color, lw=1.2), ax.plot(q[[1, 3]], [y, y], color=color, lw=6, solid_capstyle="butt", alpha=0.55), ax.plot(q[2], y, "o", ms=5.5, color=color, mec=PAPER, zorder=5, label=label)


def _by_level(ax, run, names, levels, scale=100, change=None):
    """Rows of measures, each with a bar per level of congestion; only levels with enough stretches."""
    change = change or (lambda v: v)
    for i, key in enumerate(names):
        for lv, (level, color) in enumerate(zip(levels, (CLEAR, MIDDLE, JAM))):
            v = run["by_level"][key].get(level)
            if v and v["stretches"] >= LEAST_STRETCHES:
                _spread_bar(ax, i + 0.25 * (lv - 1), scale * change(np.array(v["q"])), color, level if i == 0 else None)
    ax.axvline(0, color=INK, lw=0.8), ax.set_yticks(range(len(names)), list(names.values())), ax.set_ylim(len(names) - 0.5, -0.5), ax.grid(axis="y", visible=False)


def _run_name(k):
    return "One section" if k == "1" else f"{k} sections in a row"


@figure("road-share", "bus_differences")
def road_share(m):
    fig, (a, b) = plt.subplots(1, 2, figsize=(10.5, 3.6))
    for k, color in zip(m["runs"], (MIDDLE, ORANGE)):
        r = m["runs"][k]["all"]["road"]
        e = 100 * np.linspace(*r["edges"], len(r["histogram"]) + 1)
        n = np.array(r["histogram"], float)
        a.stairs(100 * n / n.sum(), e, color=color, fill=True, alpha=0.35), a.stairs(100 * n / n.sum(), e, color=color, lw=1.6, label=_run_name(k).lower())
    a.set_xlim(0, 100), a.legend()
    panel(a, "a", "How much the road explains", "% of the variance of a bus's time", "% of stretches")
    for i, (k, r) in enumerate(m["runs"].items()):
        for lv, (level, color) in enumerate(zip(m["levels"], (CLEAR, MIDDLE, JAM))):
            if r["by_level"]["stretches"][level] >= LEAST_STRETCHES:
                _spread_bar(b, i + 0.25 * (lv - 1), np.array(r["by_level"]["within_s"][level]), color, level if i == 0 else None)
    b.set_yticks(range(len(m["runs"])), ["one section" if k == "1" else f"{k} sections" for k in m["runs"]]), b.set_ylim(len(m["runs"]) - 0.5, -0.5), b.set_xlim(0), b.grid(axis="y", visible=False)
    b.legend(title="congestion of the half hour", title_fontsize=8.5, loc="upper right")
    panel(b, "b", "Spread between buses of one half hour", "standard deviation (s)", " ")
    return fig


@figure("which-bus", "bus_differences")
def which_bus(m):
    fig, ax = plt.subplots(1, 2, figsize=(10.5, 3.7), sharey=True, sharex=True)
    for a, letter, (k, r) in zip(ax, "ab", m["runs"].items()):
        _by_level(a, r, PART_NAMES, m["levels"])
        panel(a, letter, _run_name(k), "% of the variance between buses of a half hour", "guessed from" if letter == "a" else " ")
    ax[0].legend(title="congestion of the half hour", title_fontsize=8.5, loc="lower right")
    return fig


@figure("which-bus-examples", "bus_differences")
def which_bus_examples(m):
    rows = m["runs"]["1"]["selected"]
    fig, axes = plt.subplots(1, len(rows), figsize=(10.5, 3.7), sharey=True)
    for a, letter, r in zip(axes, "abcd", rows):
        x = np.arange(len(m["levels"]))
        for (part, name), color in zip(PART_NAMES.items(), (GREEN, PURPLE, ORANGE)):
            a.plot(x, [100 * r["by_level"][lv][part] if lv in r["by_level"] else np.nan for lv in m["levels"]], "o-", color=color, mec=PAPER, label=name)
        a.axhline(0, color=INK, lw=0.8), a.set_xticks(x, m["levels"], fontsize=8.5), a.set_xlim(-0.4, len(x) - 0.6)
        panel(a, letter, r["chosen"], "congestion", "% of the variance guessed" if letter == "a" else " ")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside upper center", ncols=3)
    return fig


@figure("bunching", "bus_differences")
def bunching(m):
    names = {"near": "soon after its\nline's last bus", "far": "long after its\nline's last bus", "close": "right behind\nany bus"}
    fig, ax = plt.subplots(1, 2, figsize=(10.5, 3.9), sharey=True, sharex=True)
    for a, letter, (k, r) in zip(ax, "ab", m["runs"].items()):
        _by_level(a, r, names, m["levels"], change=np.expm1)
        panel(a, letter, _run_name(k), "% slower than the others (below 0: faster)", "a bus that comes" if letter == "a" else " ")
    fig.legend(*ax[0].get_legend_handles_labels(), title="congestion of the half hour", title_fontsize=8.5, loc="outside upper center", ncols=3)
    return fig


@figure("family-parameters", "families")
def family_parameters(m):
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.9))
    items = (("log_spread", "Spread", "standard deviation (% of the median)"), ("log_skew", "Skewness", "skewness (above 0: longer slow side)"), ("log_kurtosis", "Heavy ends", "excess kurtosis (normal: 0)"))
    for k, color, name in (("1", MIDDLE, "one section"), ("3", PURPLE, "three sections in a row")):
        rows = m[k]["by_state"]
        x = np.arange(len(rows))
        for j, (ax, (c, title, y)) in enumerate(zip(axes, items)):
            q = np.array([r[c] for r in rows.values()])
            ax.fill_between(x, q[:, 0], q[:, 2], color=color, alpha=0.15, lw=0), ax.plot(x, q[:, 1], "o-", color=color, mec=PAPER, label=name), panel(ax, "abc"[j], title, "", y)
    for ax in axes:
        ax.set_xticks(range(len(m["1"]["by_state"])), m["1"]["by_state"], rotation=30, ha="right")
    axes[1].axhline(0, color=INK, lw=0.8), axes[2].axhline(0, color=INK, lw=0.8), axes[0].set_ylim(0)
    # The spread is the standard deviation of the log travel time; its ticks name the same values as a percentage: one standard deviation above the median.
    ticks = np.log1p(np.arange(0, 0.81, 0.1))
    axes[0].yaxis.set_major_locator(FixedLocator(ticks)), axes[0].yaxis.set_major_formatter(lambda v, _: f"{np.expm1(v) * 100:.0f}%"), axes[0].yaxis.set_minor_locator(NullLocator())
    fig.supxlabel("congestion (travel time ÷ free-road time)")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside upper center", ncols=2, fontsize=8.5)
    return fig


@figure("one-day", "foundations")
def one_day(f):
    e = f["example"]
    fig, ax = panels(1, w=8.5, h=3.2)
    ax.scatter(np.array(e["minute"]) / 60, np.array(e["seconds"]) / 60, s=14, color=MIDDLE, lw=0, alpha=0.8)
    ax.set_ylim(0), ax.set_xlim(0, 24), ax.set_xticks(range(0, 25, 3))
    ax.set_title("One stretch of road on one day", loc="left", fontsize=10), ax.set_xlabel("hour of the day"), ax.set_ylabel("travel time (min)")
    return fig


@figure("by-gap", "foundations")
def by_gap(f):
    use = np.array([v["spread"]["by_gap"] for v in f["days"].values() if "spread" in v], float)
    fig, ax = panels(1, w=6.4, h=3.2)
    x = np.sqrt(np.array([0.1, 5, 10, 20, 30, 45, 60, 90, 120]) * np.array([5, 10, 20, 30, 45, 60, 90, 120, 180]))
    x[0] = 2.5
    percent = lambda v: 100 * (np.exp(v) - 1)  # a difference of logs, as the percentage it stands for
    for i, r in enumerate(use):
        ax.plot(x, percent(r), color=GREY, lw=0.6, alpha=0.7, label="one day" if i == 0 else None)
    ax.plot(x, percent(np.nanmedian(use, 0)), "o-", color=JAM, mec=PAPER, label="median day"), ax.set_ylim(0), ax.legend(loc="lower right")
    ax.set_title("Two buses on the same stretch", loc="left", fontsize=10), ax.set_xlabel("time between the two buses (min)"), ax.set_ylabel("typical difference in travel time (%)")
    return fig


@figure("congestion", "foundations")
def congestion(f):
    c = f["congestion"]
    fig, ax = panels(1, w=8.5, h=3.3)
    t = 6 + 0.5 * np.arange(len(c["now"])) + 0.25
    ax.stackplot(t, 100 * np.array(c["now"]).T, colors=BLUES, labels=["under 1.1", "1.1–1.25", "1.25–1.5", "1.5–1.8", "over 1.8"], edgecolor=PAPER, lw=0.6)
    ax.set_ylim(0, 100), ax.set_xlim(t[0], t[-1]), ax.grid(visible=False), ax.set_xticks(range(7, 23, 2))
    ax.set_title("Congestion through the day", loc="left", fontsize=10), ax.set_xlabel("hour of the day"), ax.set_ylabel("% of the buses")
    ax.legend(loc="center left", bbox_to_anchor=(1, 0.5), reverse=True, title="congestion")
    return fig


@figure("map", "foundations")
def congestion_map(f):
    c = f["congestion"]
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 5.2))
    for k, ax in enumerate(axes):
        some = sorted((r for r in c["map"] if r["usual"][k]), key=lambda r: r["usual"][k])
        shade = LineCollection([np.array(r["road"]) for r in some], array=np.array([r["usual"][k] for r in some]), cmap=CONGESTION, lw=1.1)
        shade.set_clim(1, 2)
        ax.add_collection(shade), ax.set_aspect(1 / np.cos(np.radians(32.08))), ax.set_xlim(34.735, 34.90), ax.set_ylim(31.98, 32.19), ax.axis("off")
        ax.set_title(f"({'abc'[k]}) {c['map_times'][k].lstrip('0')}", loc="left", fontsize=10)
    fig.colorbar(shade, ax=axes, shrink=0.6, label="usual congestion (usual travel time ÷ free-road time)", location="bottom", aspect=50, extend="max")
    return fig


@figure("why-sections-differ", "why_sections_differ")
def why_sections_differ(m):
    fig, axes = plt.subplots(1, 3, figsize=(11.8, 4.0), width_ratios=(1, 1, 1))
    e = m["edges"]
    names = [f"under {e[1]}", *(f"{a}–{b}" for a, b in zip(e[1:-2], e[2:-1])), f"over {e[-2]}"]
    for ax, name, letter, title in zip(axes, ("clear", "jam"), "ab", ("On a clear road", "In a jam")):
        for n, color, label in ((0, GREY, "no lights"), (1, CLEAR, "one"), (2, MIDDLE, "two"), (3, JAM, "three or more")):
            some = [g for g in m["measures"][name]["by_lights"] if g["lights"] == n]
            x = np.array([g["length"] + (n - 1.5) * 0.18 for g in some])
            q = np.array([g["q"] for g in some])
            ax.vlines(x, q[:, 1], q[:, 3], color=color, lw=5, alpha=0.45), ax.plot(x, q[:, 2], "o", color=color, mec=PAPER, ms=7, label=label)
        ax.set_xticks(range(len(names)), names, rotation=20), ax.set_ylim(0, None), ax.grid(axis="x", visible=False)
        panel(ax, letter, title, "length of the section (m)", "95th percentile over the median (s)")
    axes[0].legend(title="traffic lights on the section", title_fontsize=8, fontsize=8, ncols=2, loc="upper left"), axes[0].set_ylim(0, 160)
    c = axes[2]
    for i, name in enumerate(("clear", "jam", "jammed")):
        v = m["measures"][name]
        for j, (share, color, label) in enumerate(((v["together"]["length and lights"]["share"], CLEAR, "length and lights"), (v["together"]["without speed"]["share"], MIDDLE, "all but the speed"), (v["together"]["all"]["share"], JAM, "and the free-road speed"), (v["most"], GREY, "real differences"))):
            c.bar(i + (j - 1.5) * 0.2, 100 * share, 0.18, color=color, label=label if i == 0 else None)
    c.set_xticks(range(3), ("slow end,\nclear road", "slow end,\njam", "how often\njammed")), c.set_ylim(0, 150), c.set_yticks(range(0, 101, 20)), c.grid(axis="x", visible=False), c.legend(fontsize=8, loc="upper left", ncols=2)
    panel(c, "c", "How much can we tell in advance?", "what differs between sections", "% of the differences explained")
    return fig


@figure("lights-spread", "why_sections_differ")
def lights_spread(m):
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.6))
    for ax, key, letter, title, y in zip(axes, ("spread", "log", "time"), "abc", ("Spread in seconds", "Spread in logs", "Travel time"), ("standard deviation between buses (s)", "variance of the log travel time", "median travel time (s)")):
        for i, level in enumerate(("clear", "jam")):
            v = m["spread"][f"{key}_{level}"]
            for j, (which, color, label) in enumerate((("without", GREY, "no light"), ("with", MIDDLE, "with a light"))):
                x, q = i + (j - 0.5) * 0.28, v[which]
                ax.vlines(x, q[1], q[3], color=color, lw=8, alpha=0.4), ax.vlines(x, q[0], q[4], color=color, lw=1.3), ax.plot(x, q[2], "o", color=color, mec=PAPER, ms=8, label=label if i == 0 else None)
        ax.set_xticks((0, 1), ("clear", "jam")), ax.set_xlim(-0.5, 1.5), ax.set_ylim(0, None), ax.grid(axis="x", visible=False)
        panel(ax, letter, title, "the half hour", y)
    axes[0].legend(loc="upper left", fontsize=8.5)
    return fig


# --- 3. days differ ---------------------------------------------------------------------------------------------------------------

@figure("same-hour", "same_hour", settings=True)
def same_hour(m):
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(11.5, 3.9))
    e = m["example"]
    a.plot(e["hour"], np.array(e["seconds"]) / 60, "o", ms=2.4, color=MIDDLE, alpha=0.5, mew=0), a.set_ylim(0, None)
    hours = [h["hour"] for h in m["hours"]]
    q = np.array([h["differ"] for h in m["hours"]])
    b.fill_between(hours, np.maximum(q[:, 1], 0), q[:, 3], color=MIDDLE, alpha=0.2, lw=0, label="middle half of the sections"), b.plot(hours, q[:, 2], "-", color=JAM, label="typical section"), b.plot(hours, q[:, 4], "--", color=ORANGE, lw=1.4, label="a tenth of the sections\nare above this")
    b.set_ylim(0, 80), b.legend(loc="upper left", fontsize=8)
    for ax in (a, b):
        ax.set_xticks(range(6, 24, 3), [f"{h}:00" for h in range(6, 24, 3)])
    n = np.array(m["ever"]["counts"])
    c.bar(100 * np.array(m["ever"]["edges"])[:-1], 100 * n / n.sum(), width=9.2, align="edge", color=MIDDLE), c.set_xlim(0, 100)
    panel(a, "a", "One section on all days", "time of day", "mean travel time in the half hour (min)")
    panel(b, "b", "How much days differ", "time of day", "typical difference between days (s)")
    panel(c, "c", "On how many days is it jammed?", "% of days with a jam at that time", "% of the section's times of day\nthat are ever jammed")
    return fig


@figure("where-jams", "same_hour")
def where_jams(r):
    fig, ax = panels(1, w=9.0, h=3.5)
    w = r["where"]
    groups = (("over 1.8", CLEAR, "over 1.8, all sections"), ("over 1.8 where over 2.5", MIDDLE, "over 1.8, sections with heavy jams"), ("over 2.5", JAM, "over 2.5, the same sections"))
    for i, (name, color, label) in enumerate(groups):
        for j, k in enumerate(("rare", "often")):
            q = 100 * np.array(w[name][k])
            x = j + (i - 1) * 0.25
            ax.vlines(x, q[1], q[3], color=color, lw=7, alpha=0.35), ax.vlines(x, q[0], q[4], color=color, lw=1.2, alpha=0.6)
            ax.plot(x, q[2], "o", color=color, mec=PAPER, ms=8, label=label if j == 0 else None, clip_on=False)
    ax.set_xticks((0, 1), ("jammed on fewer than\n1 in 5 other days", "jammed on more than\nhalf of the other days")), ax.set_xlim(-0.6, 1.6), ax.set_ylim(0, 100), ax.grid(axis="x", visible=False)
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1), fontsize=8, title="half hours", title_fontsize=8, alignment="left")
    ax.set_title("Where jams fall", loc="left", fontsize=10), ax.set_xlabel("the same time of day is"), ax.set_ylabel("% of a section's jammed half hours")
    return fig


@figure("within-parts", "within_levels")
def within_parts(m):
    fig, (a, b) = panels(2, w=10.5, h=3.5)
    names = ["clear", "slow", "jammed"]
    for i, (part, color) in enumerate((("morning", GREEN), ("noon", GREY), ("afternoon", ORANGE))):
        q = np.array([m["checks"]["by_part"][n][part] for n in names])
        x = np.arange(3) + (i - 1) * 0.22
        a.vlines(x, q[:, 1], q[:, 3], color=color, lw=6, alpha=0.35), a.plot(x, q[:, 2], "o", color=color, mec=PAPER, ms=7, label=part)
    a.axhline(0, color=INK, lw=0.8), a.set_xticks(range(3), [f"both {n}" for n in names]), a.grid(axis="x", visible=False), a.legend(loc="upper left", fontsize=8.5)
    v = m["checks"]["part_against_chance"]
    for i, (key, color, label) in enumerate((("sd_z", ORANGE, "afternoon against morning"), ("sd_z_halves", GREY, "two halves of the days,\nsame part of the day"))):
        x = np.arange(3) + (i - 0.5) * 0.3
        b.bar(x, [v[n][key] for n in names], width=0.28, color=color, label=label)
    b.axhline(1, color=INK, lw=0.8, ls=":"), b.set_xticks(range(3), [f"both {n}" for n in names]), b.grid(axis="x", visible=False), b.legend(loc="upper left", fontsize=8.5)
    panel(a, "a", "The typical pair, by part of the day", "congestion of the two sections", "correlation of the two buses")
    panel(b, "b", "Pair by pair, against chance", "congestion of the two sections", "spread of the differences\n(in chance errors)")
    return fig


@figure("neighbour-noise", "neighbour_noise")
def neighbour_noise(m):
    fig, (a, b, c) = panels(3, w=13.5, h=3.6)
    d = m["directions"]["next"]["by_least"]
    rows = (("6/6", BLUES[3], "6 or more buses"), ("6/taken", ORANGE, "3 of them, drawn at random"))
    for i, (key, color, label) in enumerate(rows):
        for j, level in enumerate(("clear", "heavy")):
            q = 100 * np.array(d[key][level])
            x = j + (i - 0.5) * 0.25
            a.vlines(x, q[1], q[3], color=color, lw=7, alpha=0.35), a.plot(x, q[2], "o", color=color, mec=PAPER, ms=8, label=label if j == 0 else None)
    a.set_xticks((0, 1), ("first at 1.1–1.25", "first over 2.5")), a.set_xlim(-0.6, 1.6), a.set_ylim(0, 100), a.grid(axis="x", visible=False), a.legend(loc="upper left", fontsize=8, title="congestion set by", title_fontsize=8, alignment="left")
    v = m["directions"]["next"]["by_buses"]
    for i, w in enumerate(v):
        q = 100 * np.array(w["heavy"])
        b.vlines(i, q[1], q[3], color=JAM, lw=7, alpha=0.35), b.plot(i, q[2], "o", color=JAM, mec=PAPER, ms=8)
    b.set_xticks(range(len(v)), [f"{w['buses'][0]:g}" if w["buses"][0] == w["buses"][1] else f"{w['buses'][0]:g}–{w['buses'][1]:g}" for w in v]), b.set_ylim(0, 100), b.grid(axis="x", visible=False)
    w = m["both_ways"]
    for i, (key, color, label) in enumerate((("next", JAM, "the next section"), ("before", MIDDLE, "the section before"))):
        q = 100 * np.array(w[key])
        c.vlines(i, q[1], q[3], color=color, lw=7, alpha=0.35), c.plot(i, q[2], "o", color=color, mec=PAPER, ms=8)
    c.set_xticks((0, 1), ("the next section,\nfirst over 2.5", "the section before,\nnext over 2.5")), c.set_xlim(-0.6, 1.6), c.set_ylim(0, 100), c.grid(axis="x", visible=False)
    panel(a, "a", "Fewer buses, same half hours", "the first section", "% of half hours with\nthe next one over 1.8")
    panel(b, "b", "Busier pairs share more", "buses per half hour and group", "% of half hours with\nthe next one over 1.8")
    panel(c, "c", "Both directions, same pairs", "which section is measured", "% of half hours over 1.8")
    return fig


@figure("timing-share", "by_congestion", "section_error")
def timing_share(c, e):
    fig, ax = panels(1, w=7.4, h=3.6)
    v = c["1_split"]["by_state"]
    names = [n for n in c["states"] if n in v]
    q = np.array([v[n]["close"] for n in names])
    x = np.arange(len(names))
    ax.fill_between([-0.4, len(names) - 0.6], e["sd"][1], e["sd"][3], color=ORANGE, alpha=0.2, lw=0)
    ax.axhline(e["sd"][2], color=ORANGE, lw=2, ls="--", label="our timing, at most")
    ax.vlines(x, q[:, 1], q[:, 3], color=JAM, lw=7, alpha=0.35), ax.plot(x, q[:, 2], "o", color=JAM, mec=PAPER, ms=8, label="two buses close in time")
    ax.set_xticks(x, names), ax.set_xlim(-0.5, len(names) - 0.5), ax.set_ylim(0, None), ax.grid(axis="x", visible=False), ax.legend(loc="upper left", fontsize=8.5)
    ax.set_title("Our timing against how much buses differ", loc="left", fontsize=10), ax.set_xlabel("congestion of the half hour"), ax.set_ylabel("standard deviation (s)")
    return fig


@figure("tails-around", "tails_around")
def tails_around(m):
    fig, (a, b) = panels(2, w=11.5, h=3.8)
    v = m["same_sections"]
    names = [n for n in m["classes"] if n in v]
    x = np.arange(len(names))
    for suffix, ls, label in (("", "-", "its half hour"), ("_around", "--", "the road around the bus")):
        for key, color, sign in (("late_99", JAM, 1), ("late_95", MIDDLE, 1), ("early_95", MIDDLE, -1), ("early_99", JAM, -1)):
            q = sign * np.array([v[n][key + suffix][2] for n in names])
            a.plot(x, q, ls, color=color, marker="o", ms=4, mfc=PAPER if suffix else color, lw=1.6)
        q = np.array([v[n]["lean" + suffix] for n in names])
        if not suffix:
            b.fill_between(x, q[:, 1], q[:, 3], color=JAM, alpha=0.15, lw=0)
        b.plot(x, q[:, 2], ls, color=JAM, marker="o", ms=5, mfc=PAPER if suffix else JAM, label=label)
    from matplotlib.lines import Line2D

    handles = [Line2D([], [], color=JAM, label="99th and 1st percentile"), Line2D([], [], color=MIDDLE, label="95th and 5th percentile"),
               Line2D([], [], color=MUTED, marker="o", ms=4, label="by the half hour"), Line2D([], [], color=MUTED, ls="--", marker="o", ms=4, mfc=PAPER, label="by the road around the bus")]  # fmt: skip
    a.axhline(0, color=INK, lw=0.8), a.legend(handles=handles, loc="upper left", fontsize=8), b.axhline(0, color=INK, lw=0.8), b.legend(loc="upper right", fontsize=8, title="congestion from", title_fontsize=8)
    for ax in (a, b):
        ax.set_xticks(x, names, fontsize=8, rotation=30), ax.grid(axis="x", visible=False)
    panel(a, "a", "The slow and the fast end", "congestion", "seconds from the median")
    panel(b, "b", "Which side is longer", "congestion", "lean (above 0: the slow side)")
    return fig


@figure("family-seconds", "families")
def family_seconds(m):
    fig, axes = panels(4, w=13.5, h=3.4, sharey=False)
    v = m["1"]["by_state"]
    names = list(v)
    x = np.arange(len(names))
    rows = (("lognormal", ORANGE, "o-", "one lognormal"), ("two lognormals", JAM, "o-", "two lognormals"), (None, GREY, "o--", "the fitting days' own"))
    for i, (ax, title, q) in enumerate(zip(axes, ("fastest 1%", "fastest 5%", "slowest 5%", "slowest 1%"), (0, 1, 3, 4))):
        for fam, color, style, label in rows:
            y = [v[n]["raw_off"][1][q] if fam is None else v[n]["families"][fam]["seconds_off"][1][q] for n in names]
            ax.plot(x, y, style, color=color, ms=4, mfc=PAPER if fam is None else color, label=label)
        ax.set_xticks(x, names, fontsize=7.5, rotation=35), ax.set_ylim(0, None), ax.grid(axis="x", visible=False)
        panel(ax, "abcd"[i], f"Where the {title} begin", "congestion", "seconds off" if i == 0 else " ")
    axes[0].legend(loc="upper left", fontsize=8)
    return fig


@figure("how-long", "later")
def how_long(m):
    from matplotlib.lines import Line2D

    fig, (a, b, c) = panels(3, w=13.5, h=3.8)
    x = np.array(m["ahead_min"]) / 60
    for level, color in (("over 2.5", JAM), ("1.8–2.5", MIDDLE)):
        v = m["same"][level]
        q, h, d = (100 * np.array(v[k]) for k in ("over18", "hour", "beyond"))
        a.fill_between(x, q[:, 1], q[:, 3], color=color, alpha=0.15, lw=0), a.plot(x, q[:, 2], "o-", color=color, ms=5, mec=PAPER, label=f"congestion now {level}")
        a.plot(x, h[:, 2], "o--", color=color, ms=4, mfc=PAPER)
        c.fill_between(x, d[:, 1], d[:, 3], color=color, alpha=0.15, lw=0), c.plot(x, d[:, 2], "o-", color=color, ms=5, mec=PAPER, label=f"congestion now {level}")
    for key, color, label in (("", GREEN, "jam in the morning"), ("_late", ORANGE, "jam in the afternoon")):
        q, h = (100 * np.array([m["parts"][str(t)]["afternoon"]["over 2.5"][k + key] for t in m["ahead_min"]]) for k in ("over18", "hour"))
        b.fill_between(x, q[:, 1], q[:, 3], color=color, alpha=0.15, lw=0), b.plot(x, q[:, 2], "o-", color=color, ms=5, mec=PAPER, label=label)
        b.plot(x, h[:, 2], "o--", color=color, ms=4, mfc=PAPER)
    style = [Line2D([], [], color=MUTED, marker="o", ms=5, label="today"), Line2D([], [], color=MUTED, ls="--", marker="o", ms=4, mfc=PAPER, label="other days, same time")]
    for ax in (a, b):
        ax.legend(handles=ax.get_legend_handles_labels()[0] + style, loc="upper right", fontsize=8, handlelength=3)
    c.legend(loc="upper right", fontsize=8, handlelength=3)
    for ax in (a, b, c):
        ax.set_xlim(0, 4.2)
    a.set_ylim(0, 100), b.set_ylim(0, 100), c.axhline(0, color=INK, lw=0.8)
    panel(a, "a", "Still jammed, and at that time anyway", "hours later", "% of half hours over 1.8")
    panel(b, "b", "After over 2.5, morning and afternoon", "hours later", "% of half hours over 1.8")
    panel(c, "c", "What today's jam adds", "hours later", "today minus other days\n(points of %)")
    return fig


@figure("bad-days-together", "disrupted_days")
def bad_days_together(m):
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.3), sharey=True)
    rows = (("days", JAM, "as it was"), ("half hours", MIDDLE, "half hours shuffled\nbetween the days"), ("buses", CLEAR, "late buses shuffled"))
    for ax, key, letter, title in zip(axes, ("buses", "seconds"), "ab", ("Late buses", "Seconds over the limit")):
        for y, (name, color, _) in enumerate(rows):
            q = 100 * np.array(m["together"][name][key])
            ax.hlines(y, q[1], q[3], color=color, lw=8, alpha=0.35), ax.hlines(y, q[0], q[4], color=color, lw=1.3, alpha=0.7), ax.plot(q[2], y, "o", color=color, mec=PAPER, ms=9)
        ax.axvline(10, color=INK, lw=1, ls=":"), ax.set_xlim(0, 60), ax.set_ylim(2.5, -0.5), ax.set_yticks(range(3), [r[2] for r in rows]), ax.grid(axis="y", visible=False)
        panel(ax, letter, title, "% on the section's worst tenth of the days", "the days")
    axes[1].set_ylabel("the same as in (a)")
    return fig


@figure("bad-days", "disrupted_days")
def bad_days(m):
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.5, 4.4), width_ratios=(2.3, 1))
    when = lambda d: date.fromisoformat(d["date"])
    used, dropped = [d for d in m["days"] if d["ordinary"]], [d for d in m["days"] if not d["ordinary"]]
    a.vlines([when(d) for d in used], 0, [100 * d["bad"] for d in used], color=MIDDLE, lw=1.2, alpha=0.5)
    for some, color, face, label in (([d for d in used if not d["stands_out"]], MIDDLE, MIDDLE, "days we use"), ([d for d in used if d["stands_out"]], JAM, JAM, "stands out"), (dropped, MUTED, PAPER, "days we left out")):
        a.plot([when(d) for d in some], [100 * d["bad"] for d in some], "o", color=color, mfc=face, ms=6, label=label)
    a.axhline(100 * m["limit"], color=INK, lw=1, ls="--", label="limit for standing out"), a.axhline(100 * m["chance"][2], color=ORANGE, lw=1.2, ls=":", label="by chance")
    for day, text, dx in (("2026-10-07", "protest on\nthe Ayalon", 0), ("2026-10-27", "election", 5), ("2026-12-02", "storm", -4), ("2026-12-06", "flood", 3)):
        d = next(d for d in m["days"] if d["date"] == day)
        a.annotate(text, (when(d), 100 * d["bad"]), (when(d) + timedelta(days=dx), 7.2), ha="center", fontsize=8.5, color=INK, arrowprops={"arrowstyle": "-", "color": MUTED, "lw": 0.8})
    a.set_ylim(0, 11), a.xaxis.set_major_locator(mdates.DayLocator((1, 15))), a.xaxis.set_major_formatter(mdates.DateFormatter("%-d %b")), a.legend(loc="upper left", fontsize=8, ncols=2)
    panel(a, "a", "How bad each day was", "day (2026)", "% of the sections with a bad day")
    s = np.array(m["map"]["sections"], float)
    bad = s[:, 2] >= 0.15
    b.plot(s[~bad, 1], s[~bad, 0], "o", ms=1.6, color=MUTED, alpha=0.3, mew=0, label="other sections"), b.plot(s[bad, 1], s[bad, 0], "o", ms=2.8, color=JAM, alpha=0.8, mew=0, label="bad day")
    b.set_aspect(1 / np.cos(np.radians(32.08))), b.set_ylim(31.92, 32.25), b.legend(loc="upper left", fontsize=8, markerscale=2.5)
    panel(b, "b", f"{date.fromisoformat(m['map']['date']):%-d %B}", "longitude", "latitude")
    return fig


# --- 4. links ---------------------------------------------------------------------------------------------------------------------


@figure("road-link", "foundations")
def road_link(f):
    from matplotlib.lines import Line2D

    use = [v for v in f["days"].values() if "road_link" in v]
    fig, ax = panels(1, w=7.4, h=3.5)
    for k, c, off, name in (("touching, downstream", JAM, -0.12, "the next stretch"), ("touching, upstream", MIDDLE, 0.0, "the stretch before"), ("over 8 km apart", GREY, 0.12, "a stretch over 8 km away")):
        v = np.array([u["road_link"][k][0] for u in use], float)
        for r in v:
            ax.plot(np.arange(4) + off, r, "o", ms=2.5, color=c, alpha=0.5, mew=0)
        ax.plot(np.arange(4) + off, np.nanmedian(v, 0), "o-", color=c, mec=PAPER, ms=7, label=name)
    marks = [Line2D([], [], ls="", marker="o", ms=3, color=MUTED, label="one day"), Line2D([], [], ls="", marker="o", ms=7, color=MUTED, mec=PAPER, label="median day")]
    ax.axhline(0, color=INK, lw=0.8), ax.set_xticks(range(4), ["under 1.1", "1.1–1.3", "1.3–1.6", "over 1.6"]), ax.legend(handles=ax.get_legend_handles_labels()[0] + marks, loc="upper right")
    ax.set_title("A delay on one stretch, seen on another", loc="left", fontsize=10)
    ax.set_xlabel("congestion of the first stretch (its time ÷ its evening time)"), ax.set_ylabel("share of the delay seen\non the other stretch (1 = all)")
    return fig


@figure("same-bus", "foundations")
def same_bus(f):
    from matplotlib.lines import Line2D

    v = np.array([u["same_bus"]["estimate"] for u in f["days"].values() if "same_bus" in u], float)
    fig, ax = panels(1, w=7.4, h=3.3)
    for i in range(9):
        ax.plot(np.full(len(v), i) + np.linspace(-0.15, 0.15, len(v)), v[:, i], "o", ms=3, color=BLUES[1], mew=0), ax.plot([i - 0.28, i + 0.28], [np.nanmedian(v[:, i])] * 2, color=JAM, lw=2.5)
    s = ["clear", "usual", "slow"]
    marks = [Line2D([], [], ls="", marker="o", ms=3, color=BLUES[1], label="one day"), Line2D([], [], color=JAM, lw=2.5, label="median day")]
    ax.axhline(0, color=INK, lw=0.8), ax.set_xticks(range(9), [f"{a}→\n{b}" for a in s for b in s], fontsize=8), ax.grid(axis="x", visible=False), ax.legend(handles=marks, loc="upper right")
    ax.set_title("Does a slow bus stay slow?", loc="left", fontsize=10), ax.set_xlabel("road on the first stretch → road on the second stretch"), ax.set_ylabel("correlation of one bus's\ntimes on the two stretches")
    return fig


FIRST, SECOND = "congestion of one section", "congestion of the next section"


def by_first(ax, levels, names, key, color, label, scale=1):
    """A number of the second section over the pairs, by the congestion of the first: the median pair and the middle half of the pairs."""
    q = scale * np.array([levels[n][key] for n in names])
    ax.fill_between(range(len(names)), q[:, 1], q[:, 3], color=color, alpha=0.15, lw=0), ax.plot(range(len(names)), q[:, 2], "o-", color=color, ms=5, mec=PAPER, label=label)
    ax.set_xticks(range(len(names)), names, rotation=30, ha="right")


@figure("next-section", "next_section")
def next_section(m):
    fig, ((a, a2), (b, c)) = plt.subplots(2, 2, figsize=(10, 7.4))
    names, ticks = m["levels"], [1, 1.5, 2, 3, 5, 8]
    for ax, letter, kind, title in ((a, "a", "reaches", "A pair where jams reach the next section"), (a2, "b", "stays", "A pair where they don't")):
        e = m["example_" + kind]
        ax.plot(e["now_first"], e["now_second"], "o", ms=2.4, color=MIDDLE, alpha=0.4, mew=0)
        ax.set_xscale("log"), ax.set_yscale("log"), ax.set_xlim(0.6, 12), ax.set_ylim(0.6, 12)
        for axis, labels in ((ax.xaxis, ax.set_xticklabels), (ax.yaxis, ax.set_yticklabels)):
            axis.set_major_locator(FixedLocator(ticks)), axis.set_minor_locator(NullLocator()), labels([f"{t:g}" for t in ticks])
        panel(ax, letter, title, FIRST, SECOND)
    for steps, color, label in (("1", JAM, "the next section"), ("0", GREY, "a section over 8 km away")):
        by_first(b, m["steps"][steps]["levels"], names, "p50", color, label), by_first(c, m["steps"][steps]["levels"], names, "over18", color, label, 100)
    b.set_ylim(1, None), b.legend(loc="upper left"), c.set_ylim(0, 100), c.legend(loc="upper left")
    panel(b, "c", "All pairs: typical congestion", FIRST, "congestion of the other section")
    panel(c, "d", "All pairs: how often jammed", FIRST, "% of half hours with the other over 1.8")
    return fig


@figure("how-far", "next_section")
def how_far(m):
    fig, ax = panels(1, w=7.5, h=3.6)
    steps = [k for k in m["steps"] if k != "0"]
    x = [m["steps"][k]["metres"] / 1000 for k in steps]
    for level, color in (("over 2.5", JAM), ("1.5–1.8", MIDDLE), ("1.1–1.25", CLEAR)):
        q = 100 * np.array([m["steps"][k]["levels"][level]["over18"] for k in steps])
        far = 100 * np.array(m["steps"]["0"]["levels"][level]["over18"])
        ax.fill_between(x, q[:, 1], q[:, 3], color=color, alpha=0.13, lw=0), ax.plot(x, q[:, 2], "o-", color=color, ms=5, mec=PAPER, label=level)
        ax.plot(4, far[2], "o", color=color, ms=5, mec=PAPER)
    ax.set_xticks([0, 1, 2, 3, 4], ["0", "1", "2", "3", "over 8,\nno common line"]), ax.set_xlim(0, 4.3), ax.set_ylim(0, None), ax.legend(title="congestion of the first section", title_fontsize=8.5)
    ax.set_title("How far a jam reaches", loc="left", fontsize=10), ax.set_xlabel("distance along the road between the middles of the two sections (km)"), ax.set_ylabel("% of half hours with\nthe other over 1.8")
    return fig


@figure("hour-or-neighbour", "next_section", "hour_or_before")
def hour_or_neighbour(m, h):
    fig, (a, b) = plt.subplots(1, 2, figsize=(10.5, 4), gridspec_kw={"width_ratios": [1, 1.1]})
    names = m["levels"]
    for part, color, label in (("noon", GREEN, "10:00–14:00"), ("afternoon", ORANGE, "14:00–19:00")):
        by_first(a, m["less_morning"][part], names, "ratio", color, label)
    a.axhline(1, color=INK, lw=0.8), a.legend(loc="upper left", title="compared with 7:00–10:00", title_fontsize=8.5), a.set_ylim(0.8, 1.4)
    panel(a, "a", "Same congestion, other part of the day", FIRST, "congestion of the next section,\nrelative to the morning")
    parts = ["all", "clear", "slow", "jammed"]
    get = lambda p: h["all"] if p == "all" else h["by_before"][p]
    ways = (("neighbour before", MIDDLE, "the neighbour's half hour before"), ("usual", ORANGE, "the usual time"), ("half hour before", JAM, "its own half hour before"), ("itself and neighbour", RED, "both half hours before"))
    for k, (w, color, label) in enumerate(ways):
        q = 100 * np.array([get(p)["share"][w] for p in parts])
        x = np.arange(len(parts)) + (k - 1.5) * 0.18
        b.vlines(x, q[:, 1], q[:, 3], color=color, lw=4, alpha=0.35), b.plot(x, q[:, 2], "o", color=color, mec=PAPER, ms=6, label=label)
    b.axhline(0, color=INK, lw=0.8), b.set_xticks(range(len(parts)), ["all buses", "after clear", "after slow", "after jammed"]), b.set_ylim(-15, 90), b.grid(axis="x", visible=False)
    b.legend(loc="upper left", ncols=2, fontsize=8, title="forecast from", title_fontsize=8)
    panel(b, "b", "Forecasts of a section, in advance", "its own half hour before", "% of the error above the floor")
    return fig


@figure("limits-in-advance", "hour_or_before")
def limits_in_advance(m):
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.8))
    parts = ["all", "clear", "slow", "jammed"]
    get = lambda p: m["all"] if p == "all" else m["by_before"][p]
    ways = (("usual", ORANGE, "the usual time"), ("half hour before", JAM, "the half hour before"), ("both", RED, "both"))
    for ax, key, letter, title, y, scale in zip(axes, ("pass", "height", "late"), "abc", ("Buses later than the limit", "How high the limit is", "How late those buses are"), ("% of the buses", "limit above the forecast's median (s)", "seconds past the limit"), (100, 1, 1)):
        for k, (w, color, label) in enumerate(ways):
            q = scale * np.array([get(p)["limits"][w][key] for p in parts])
            x = np.arange(len(parts)) + (k - 1) * 0.22
            ax.vlines(x, q[:, 1], q[:, 3], color=color, lw=5, alpha=0.35), ax.plot(x, q[:, 2], "o", color=color, mec=PAPER, ms=6, label=label)
        ax.set_xticks(range(len(parts)), ["all", "after\nclear", "after\nslow", "after\njammed"]), ax.set_ylim(0, None), ax.grid(axis="x", visible=False)
        panel(ax, letter, title, "the half hour before the bus", y)
    axes[0].axhline(5, color=INK, lw=1, ls="--"), axes[0].legend(loc="upper left", fontsize=8, title="limit from", title_fontsize=8)
    return fig


@figure("which-first", "next_section")
def which_first(m):
    fig, axes = panels(2, w=10, h=3.3)
    edges = np.linspace(0, 100, 21)
    for ax, letter, what, title, label in ((axes[0], "a", "starts", "Where jams start", "% of jams that start on the section ahead"), (axes[1], "b", "ends", "Where jams clear first", "% of jams that clear first on the section ahead")):
        ax.bar(edges[:-1], m["which_first"][what]["share"], width=4.6, align="edge", color=MIDDLE), ax.axvline(50, color=INK, lw=0.8, ls=":"), ax.set_xlim(0, 100)
        panel(ax, letter, title, label, "pairs of sections")
    return fig


# --- 5. queues --------------------------------------------------------------------------------------------------------------------


@figure("within-levels", "within_levels")
def within_levels(m):
    fig = plt.figure(figsize=(11, 7.4), layout="constrained")
    top, bottom = fig.subfigures(2, 1, height_ratios=[1, 1.05])
    a, b = top.subplots(1, 2)
    e = m["example"]
    for ax, cls, letter, title in ((a, "clear", "a", "One pair, both clear"), (b, "jammed", "b", "The same pair, both jammed")):
        v = e["classes"][cls]
        ax.plot(v["s"], v["sb"], "o", ms=2.2, color=MIDDLE if cls == "clear" else JAM, alpha=0.35, mew=0)
        ax.axhline(0, color=INK, lw=0.6), ax.axvline(0, color=INK, lw=0.6), ax.set_xlim(*np.quantile(v["s"], (0.005, 0.995))), ax.set_ylim(*np.quantile(v["sb"], (0.005, 0.995)))
        panel(ax, letter, title, "bus on the first section: seconds off", "bus on the next section: seconds off" if cls == "clear" else " ")
    axes = bottom.subplots(1, 3)
    for ax, (kind, unit), letter, title in zip(axes, (("next", "seconds"), ("next", "seconds from the road around"), ("far", "seconds from the road around")), "cde", ("Neighbours, off their class", "Neighbours, off the road around", "Far apart, off the road around")):
        v = m[kind][unit]
        grid = np.full((3, 3), np.nan)
        for k, row in v.items():
            i, j = (["clear", "slow", "jammed"].index(w) for w in k.split("–"))
            grid[i, j] = row["r"][2]
        ax.imshow(grid, cmap=DEPTH, vmin=0, vmax=0.25, origin="lower")
        for i in range(3):
            for j in range(3):
                ax.text(j, i, f"{grid[i, j]:.2f}", ha="center", va="center", fontsize=9, color=PAPER if grid[i, j] > 0.15 else INK)
        ax.set_xticks(range(3), ["clear", "slow", "jammed"]), ax.set_yticks(range(3), ["clear", "slow", "jammed"]), ax.grid(visible=False)
        panel(ax, letter, title, "next section" if kind == "next" else "second section", "first section")
    return fig


@figure("hour-or-before", "hour_or_before")
def hour_or_before(m):
    fig, (a, b) = plt.subplots(1, 2, figsize=(10.5, 4.1))
    parts = ["all", "clear", "slow", "jammed"]
    get = lambda p: m["all"] if p == "all" else m["by_before"][p]
    ways = (("usual", ORANGE, "the usual time"), ("half hour before", JAM, "the half hour before"), ("both", RED, "both"))
    for k, (w, color, label) in enumerate(ways):
        q = 100 * np.array([get(p)["share"][w] for p in parts])
        x = np.arange(len(parts)) + (k - 1) * 0.22
        a.vlines(x, q[:, 1], q[:, 3], color=color, lw=5, alpha=0.35), a.plot(x, q[:, 2], "o", color=color, mec=PAPER, ms=7, label=label)
    a.axhline(0, color=INK, lw=0.8), a.set_xticks(range(len(parts)), ["all buses", "after clear", "after slow", "after jammed"]), a.legend(loc="upper center", ncols=3, fontsize=8.5, title="forecast from", title_fontsize=8.5), a.set_ylim(-15, 90), a.grid(axis="x", visible=False)
    panel(a, "a", "How much of the avoidable error it removes", "the half hour before the bus", "% of the error above the floor")
    rows = [("nothing", GREY, "nothing"), *ways, ("floor", INK, "floor")]
    for k, (w, color, label) in enumerate(rows):
        v = [get(p)["error_s"][w][2] for p in parts]
        b.plot(range(len(parts)), v, "o-" if w != "floor" else "s--", color=color, mec=PAPER, ms=6, label=label)
    b.set_xticks(range(len(parts)), ["all buses", "after clear", "after slow", "after jammed"]), b.set_ylim(0, None), b.legend(loc="upper left", fontsize=8.5)
    panel(b, "b", "Typical error", "the half hour before the bus", "root-mean-square error (s)")
    return fig


@figure("queue-drawing")
def queue_drawing():
    fig, (a, b) = plt.subplots(1, 2, figsize=(10, 3.2), gridspec_kw={"width_ratios": [1.7, 1]})
    bare(a), a.set_xlim(-0.5, 6.6), a.set_ylim(-0.9, 2.3)
    a.set_title("(a) A queue that grows", loc="left", fontsize=10)
    for y, n, t in ((1.5, 6, "short queue"), (0, 15, "long queue")):
        a.plot([0, 6], [y, y], color=GRID, lw=16, solid_capstyle="butt", zorder=1)
        for k in range(n):
            a.add_patch(Rectangle((5.72 - 0.26 * k, y - 0.09), 0.18, 0.18, color=RED if k else JAM, zorder=3))
        for x in (0, 3, 6):
            stop(a, x, y)
        a.text(0, y + 0.36, t, fontsize=8.5)
    a.text(1.5, -0.45, "section behind", ha="center", fontsize=8, color=MUTED), a.text(4.5, -0.45, "section ahead", ha="center", fontsize=8, color=MUTED), arrow(a, (6.15, -0.45), (6.55, -0.45), MUTED), a.text(6.1, -0.45, "driving", ha="right", va="center", fontsize=8, color=MUTED)
    x = np.linspace(1, 3, 100)
    b.plot(x, 1 + 0.75 * np.maximum(0, x - 1.9) ** 1.25, color=RED, label="with a queue"), b.plot(x, 1 + 0.25 * (x - 1), color=MIDDLE, ls="--", label="without a queue")
    b.legend(loc="upper left"), b.set_ylim(0.9, 2)
    panel(b, "b", "What it does to travel times", "section ahead: time ÷ free-road time", "section behind: time ÷ free-road time")
    return fig


@figure("bends-count", "bends")
def bends_count(r):
    fig, ax = panels(1, w=8, h=2.9)
    rows = [("plain_behind", "behind"), ("plain_ahead", "ahead"), ("plain_far", "over 8 km away")]
    y = np.arange(len(rows))
    ax.barh(y - 0.18, [r[k]["queues"] for k, _ in rows], height=0.34, color=JAM, label="found in the data"), ax.barh(y + 0.18, [r[k]["queues_by_luck"] for k, _ in rows], height=0.34, color=GREY, label="by chance (simulated)")
    ax.set_yticks(y, [f"{n}\n({r[k]['pairs']:,} pairs)" for k, n in rows], fontsize=8.5), ax.invert_yaxis(), ax.legend(loc="lower right"), ax.grid(axis="y", visible=False)
    ax.set_title("Pairs of sections that look like a queue", loc="left", fontsize=10), ax.set_xlabel("number of pairs that look like a queue"), ax.set_ylabel("where the second section is")
    return fig


@figure("queues-same-hour", "bends")
def queues_same_hour(r):
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(11, 3.9), gridspec_kw={"width_ratios": [1.7, 1, 1]})
    e = r["same_hour_example"]
    for level, v in zip(e["ahead_levels"], e["ahead"]):
        a.plot(v["hour"], v["congestion"], "o-", ms=4, lw=1.4, color=(CLEAR, MIDDLE, JAM)[level], mec=PAPER, mew=0.5, label=("under 1.25", "1.25–1.8", "over 1.8")[level])
    a.axhline(1, color=INK, lw=0.8), a.set_xticks(range(6, 24, 3), [f"{h}:00" for h in range(6, 24, 3)]), a.set_ylim(0.8, None), a.legend(title="congestion of the section ahead", title_fontsize=8.5, loc="upper center", ncols=3, fontsize=8), a.set_ylim(0.8, 2.1)
    panel(a, "a", "One place, through the day", "time of day", "congestion of the section behind")
    kinds = (("queues", JAM, "places with a bend", -0.12), ("straight", GREY, "other pairs", 0.12))

    def spans(ax, values):
        for kind, color, label, shift in kinds:
            q = np.array(values(r["same_hour"][kind]))
            x = np.arange(len(q)) + shift
            ax.vlines(x, q[:, 1], q[:, 3], color=color, lw=5, alpha=0.35), ax.plot(x, q[:, 2], "o", color=color, mec=PAPER, ms=7, label=label)
        ax.axhline(0, color=INK, lw=0.8), ax.set_xlim(-0.5, 1.5), ax.grid(axis="x", visible=False)

    spans(b, lambda v: [v["slow"]["seconds"], v["jammed"]["seconds"]]), b.set_xticks((0, 1), ("slow instead\nof clear", "jammed instead\nof slow")), b.legend(loc="upper left", fontsize=8)
    panel(b, "b", "At the same time of day", "the section ahead", "section behind takes longer by (s)")
    spans(c, lambda v: [[100 * (q - 1) for q in v["jammed"][k]] for k in ("any_hour", "same_hour")]), c.set_xticks((0, 1), ("any\ntime of day", "same\ntime of day"))
    panel(c, "c", "Jammed instead of slow", "half hours compared", "section behind takes longer by (%)")
    return fig


def _short(name, most=17):
    """The street before the crossing, cut where it is still too long."""
    name = name.split("/")[0].strip() if len(name) > most else name
    return name if len(name) <= most else name[: most - 1] + "…"  # matplotlib lays Hebrew out right to left by itself


def _examples(rows):
    """Six pairs of sections: the buses as a shaded histogram, the fitted curve, and averages of half hours. The caption gives the slopes."""
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch

    fig, axes = plt.subplots(2, 3, figsize=(10.5, 6.8))
    for ax in axes.flat[len(rows) :]:
        ax.axis("off")
    for ax, e, letter in zip(axes.flat, rows, "abcdef"):
        h = np.array(e["histogram"]).T
        ax.imshow(np.sqrt(h), origin="lower", extent=(*e["x"], *e["y"]), aspect="auto", cmap=DEPTH, interpolation="nearest")
        ax.plot(*e["curve"], color=RED, lw=2), ax.plot(*e["points"], "o", ms=5, color=INK, mec=PAPER, mew=0.8)
        room = lambda lo, hi, p: max(hi, max(p) + 0.04 * (hi - lo))  # so that every average shows whole
        ax.set_xlim(e["x"][0], room(*e["x"], e["points"][0])), ax.set_ylim(e["y"][0], room(*e["y"], e["points"][1])), ax.grid(visible=False)
        ax.set_title(f"({letter}) " + " – ".join(_short(e["stops"][k], 14) for k in (0, 1, 3)), loc="left", fontsize=8.5)
    marks = [Patch(color=BLUES[2], label="pairs of buses (darker: more)"), Line2D([], [], color=RED, lw=2, label="fitted curve"), Line2D([], [], color=INK, marker="o", ms=5, mec=PAPER, ls="", label="averages of half hours")]
    fig.legend(handles=marks, loc="outside upper center", ncols=3, fontsize=8.5)
    fig.supxlabel("section ahead: time ÷ free-road time", fontsize=9), fig.supylabel("section behind: time ÷ free-road time", fontsize=9)
    return fig


@figure("queue-examples", "bends")
def queue_examples(r):
    return _examples(r["examples"]["queue"])


@figure("straight-examples", "bends")
def straight_examples(r):
    return _examples(r["examples"]["straight"])


@figure("flatter-examples", "bends")
def flatter_examples(r):
    return _examples(r["examples"]["flatter"])


# --- 6. roads that meet -----------------------------------------------------------------------------------------------------------

KIND_NAMES = {"the same line": "on the same line", "follows": "follows, no common line", "ends together": "end at the same place", "starts together": "start at the same place", "crosses": "cross", "other side": "opposite sides of a street", "partly one road": "partly the same road", "near": "near, do not touch"}
MEET_ROWS = {"the same line, the section ahead": "on the same line, ahead", "the same line, the section behind": "on the same line, behind", "follows, the section ahead": "follows, no common line, ahead", "follows, the section behind": "follows, no common line, behind", "ends together": "end at the same place", "starts together": "start at the same place", "crosses": "cross", "near": "near, do not touch"}


@figure("kinds-drawing", "roads_that_meet")
def kinds_drawing(m):
    from matplotlib.lines import Line2D

    fig, axes = plt.subplots(2, 4, figsize=(10, 5.3))
    for ax, letter, (k, (p, q)) in zip(axes.flat, "abcdefgh", m["drawings"].items()):
        for road, c, w in ((p, MIDDLE, 3.4), (q, ORANGE, 2)):
            road = np.array(road)
            ax.plot(road[:, 0], road[:, 1], color=c, lw=w, solid_capstyle="round"), ax.plot(*road[0], "o", ms=7, mfc=PAPER, mec=c, mew=1.8, zorder=5)
            away = np.hypot(*(road - road[-1]).T)
            back = road[np.flatnonzero(away >= min(60, away.max() / 2))[-1]]  # the direction of the last 60 m, not of the last step of the grid
            ax.annotate("", road[-1] + (road[-1] - back) / np.hypot(*(road[-1] - back)) * 25, road[-1], arrowprops={"arrowstyle": "-|>", "color": c, "lw": 0, "mutation_scale": 18, "shrinkA": 0, "shrinkB": 0})
        both = np.vstack([p, q])
        mid, half = (both.max(0) + both.min(0)) / 2, max(np.ptp(both, axis=0)) / 2 + 60
        ax.set_xlim(mid[0] - half, mid[0] + half), ax.set_ylim(mid[1] - half, mid[1] + half), ax.set_aspect("equal"), ax.axis("off"), ax.set_title(f"({letter}) {KIND_NAMES[k]}", loc="left", fontsize=10)
        ax.plot([mid[0] - half * 0.9, mid[0] - half * 0.9 + 100], [mid[1] - half * 0.95] * 2, color=INK, lw=1.5), ax.text(mid[0] - half * 0.9 + 115, mid[1] - half * 0.95, "100 m", fontsize=8, va="center")
    marks = [Line2D([], [], color=MIDDLE, lw=3.4, label="one section"), Line2D([], [], color=ORANGE, lw=2, label="the other section"), Line2D([], [], color=INK, marker="o", ms=7, mfc=PAPER, mew=1.5, ls="", label="start"), Line2D([], [], color=INK, marker=">", ms=7, ls="", label="end")]
    fig.legend(handles=marks, loc="outside upper center", ncols=4, fontsize=8.5)
    return fig


@figure("meet", "meeting_sections")
def meet(m):
    fig, (a, b) = plt.subplots(1, 2, figsize=(10.5, 4), gridspec_kw={"width_ratios": [1.4, 1]})
    kinds = list(KIND_NAMES)
    for level, color, off in (("1.1–1.25", CLEAR, -0.14), ("over 2.5", JAM, 0.14)):
        for y, k in enumerate(kinds):
            if v := m["kinds"][k]["levels"].get(level):
                q = 100 * np.array(v["over18"])
                a.plot(q[[1, 3]], [y + off] * 2, color=color, lw=6, alpha=0.35, solid_capstyle="butt"), a.plot(q[2], y + off, "o", ms=7, color=color, mec=PAPER, label=level if y == 0 else None)
    a.set_yticks(range(len(kinds)), [KIND_NAMES[k] for k in kinds]), a.invert_yaxis(), a.set_xlim(0, 100), a.grid(axis="y", visible=False), a.legend(title="congestion of the first", title_fontsize=8.5, loc="center right", bbox_to_anchor=(1, 0.62))
    panel(a, "a", "Sections 200–400 m apart", "% of half hours with the other over 1.8", "how their roads meet")
    rows = m["in_common"]
    names = [f"{100 * r['low']:.0f}–{100 * min(r['high'], 1):.0f}" for r in rows]
    for level, color in (("over 2.5", JAM), ("1.8–2.5", MIDDLE), ("1.1–1.25", CLEAR)):
        here = [i for i, r in enumerate(rows) if level in r["levels"]]
        q = 100 * np.array([rows[i]["levels"][level]["over18"] for i in here])
        b.fill_between(here, q[:, 1], q[:, 3], color=color, alpha=0.13, lw=0), b.plot(here, q[:, 2], "o-", color=color, ms=5, mec=PAPER, label=level)
    b.set_xticks(range(len(rows)), names), b.set_ylim(0, 100), b.legend(title="congestion of the first", title_fontsize=8.5, loc="upper left")
    panel(b, "b", "Sections in a row on the same line", "share of buses that drive both sections (%)", "% of half hours with the other over 1.8")
    return fig


@figure("meet-queues", "roads_that_meet")
def meet_queues(m):
    fig, ax = panels(1, w=8.6, h=5.2)
    rows = list(m["bends"].items())
    share = lambda r, k: 1000 * r[k] / r["pairs"]
    y = np.arange(len(rows))
    ax.barh(y - 0.18, [share(r, "queues") for _, r in rows], height=0.34, color=JAM, label="found in the data"), ax.barh(y + 0.18, [share(r, "queues_by_luck") for _, r in rows], height=0.34, color=GREY, label="by chance (simulated)")
    ax.set_yticks(y, [f"{MEET_ROWS.get(k, k)}\n({r['pairs']:,} pairs)" for k, r in rows], fontsize=8.5), ax.invert_yaxis(), ax.legend(loc="lower right"), ax.grid(axis="y", visible=False)
    ax.set_title("Pairs of sections that look like a queue", loc="left", fontsize=10), ax.set_xlabel("pairs that look like a queue, per thousand pairs"), ax.set_ylabel("how the roads meet, and where the second section is")
    return fig


@figure("meet-examples", "roads_that_meet")
def meet_examples(m):
    return _examples(m["examples"])


# --- 7. how uncertain the next bus is -------------------------------------------------------------------------------------------

@figure("after-now", "later")
def after_now(m):
    from matplotlib.lines import Line2D

    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.6), gridspec_kw={"width_ratios": [1.15, 1]})
    e, names = m["example"], m["levels"]
    step = e["edges"][1]
    ridge(a, [{**r, "name": r["level"]} for r in e["rows"]], (len(e["edges"]) - 1.5) * step, step, "a", "One section, half an hour later", "congestion now  (buses half an hour later)")
    a.legend(handles=[Line2D([], [], color=INK, lw=2.2, label="median"), Line2D([], [], color=INK, lw=1.2, label="5% and 95%"), Line2D([], [], color=RED, lw=1.6, label="99%")], loc="upper right", fontsize=8)
    for key, color, label in (("r99", RED, "99% are quicker"), ("r95", ORANGE, "95% are quicker"), ("r50", JAM, "median"), ("r05", GREY, "5% are quicker")):
        by_first(b, m["buses"]["30"], names, key, color, label)
    b.set_ylim(0, None), b.legend(loc="upper left")
    panel(b, "b", "All sections, half an hour later", "congestion now", "time of the buses half an hour later\n÷ free-road time")
    return fig


@figure("margin", "later")
def margin(m):
    fig, axes = panels(2, w=10, h=3.7, sharey=True)
    for ax, letter, what, title in ((axes[0], "a", "late", "Later than the limit"), (axes[1], "b", "early", "Earlier than the limit")):
        by_first(ax, m["margin"], m["levels"], "fixed_" + what, ORANGE, "the same margin always", 100), by_first(ax, m["margin"], m["levels"], "own_" + what, JAM, "limits learnt at that congestion", 100)
        ax.axhline(5, color=RED, lw=1.2, ls="--", label="should be 5%"), ax.set_ylim(0, 35), ax.legend(loc="upper left")
        panel(ax, letter, title, "congestion now", "% of the buses half an hour later")
    return fig


@figure("tails-ahead", "tails_ahead")
def tails_ahead(m):
    fig, axes = plt.subplots(1, 4, figsize=(12.5, 4.1))
    names = list(m["by_before"])
    ways = (("clock, nearest", GREY, "o-", "only the time of day"), ("both, lognormal", ORANGE, "o-", "one lognormal"), ("both, two lognormals", RED, "o-", "two lognormals"), ("both, nearest", MIDDLE, "o-", "the past buses themselves"), ("chance, nearest", INK, ":", "chance alone"))
    for ax, j, letter, title in zip(axes, (0, 1, 3, 4), "abcd", ("Fastest 1%", "Fastest 5%", "Slowest 5%", "Slowest 1%")):
        for way, color, mark, label in ways:
            ax.plot(range(len(names)), [m["by_before"][n]["ways"][way]["off"][j][2] for n in names], mark, color=color, ms=5, mec=PAPER, label=label)
        ax.set_xticks(range(len(names)), names, rotation=35, ha="right"), ax.set_ylim(0, None)
        panel(ax, letter, title, "", "typical error (s)")
    fig.supxlabel("congestion in the 30 minutes before (1 = free road)", fontsize=9.5)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside upper center", ncols=5, fontsize=8.5)
    return fig


FITS = (("lognormal", ORANGE, "one lognormal"), ("two lognormals", RED, "two lognormals"))


def _example_panels(m, draw, sharey, xlabel, ylabel):
    """A row a section and a column a level of congestion; draw(ax, section, level). Below in free-road times, above in seconds."""
    fig, axes = plt.subplots(3, 4, figsize=(12.5, 9), sharey=sharey)
    for i, (line, e) in enumerate(zip(axes, m["examples"].values())):
        for j, (ax, (level, v)) in enumerate(zip(line, e["levels"].items())):
            draw(ax, e, v)
            ax.set_xlim(0.4, np.quantile(v["times"], 0.995) / e["free"] * 1.12)
            top = ax.secondary_xaxis("top", functions=(lambda x, f=e["free"]: x * f, lambda x, f=e["free"]: x / f))
            top.tick_params(labelsize=7.5, colors=MUTED, length=2, pad=1), top.xaxis.set_major_locator(plt.MaxNLocator(5, integer=True)), top.spines["top"].set_visible(False)
            panel(ax, "abcdefghijkl"[4 * i + j], f"Section {'ABC'[i]}, {level}", "", "")
    fig.supxlabel(xlabel, fontsize=9.5), fig.supylabel(ylabel, fontsize=9.5)
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="outside upper center", ncols=4, fontsize=8.5)
    return fig


@figure("fits-ahead", "tails_examples")
def fits_ahead(m):
    width = 0.1

    def draw(ax, e, v):
        x, grid = np.array(v["times"]) / e["free"], np.array(v["grid"]) / e["free"]
        n, edges = np.histogram(x, np.arange(0, x[-1] + width, width))
        ax.bar(edges[:-1], 100 * n / len(x), width=width, align="edge", color=BLUES[0], edgecolor=PAPER, lw=0.3, label="actual travel times")
        for how, color, name in FITS:
            ax.plot((grid[1:] + grid[:-1]) / 2, 100 * width * np.diff(v[how]) / np.diff(grid), color=color, lw=1.6, label=f"{name}, from the last 30 min")
        ax.set_ylim(0, None), ax.grid(axis="y", visible=False)

    return _example_panels(m, draw, False, "travel time ÷ free-road time (above each panel: seconds)", "% of the buses per 0.1 of the free-road time")


@figure("fits-ahead-ends", "tails_examples")
def fits_ahead_ends(m):
    def draw(ax, e, v):
        x, grid = np.array(v["times"]) / e["free"], np.array(v["grid"]) / e["free"]
        under = np.arange(1, len(x) + 1) / (len(x) + 1)
        ax.plot(x, 100 * np.minimum(under, 1 - under), ".", ms=4, color=MIDDLE, label="actual travel times")
        for how, color, name in FITS:
            u = np.array(v[how])
            ax.plot(grid, 100 * np.minimum(u, 1 - u), color=color, lw=1.5, label=f"{name}, from the last 30 min")
        ax.set_yscale("log"), ax.set_ylim(0.2, 60), ax.set_yticks([0.5, 1, 5, 20, 50], ["0.5", "1", "5", "20", "50"]), ax.minorticks_off()

    return _example_panels(m, draw, True, "travel time ÷ free-road time (above each panel: seconds)", "% of the buses still faster (left of the peak) or still slower (right of it)")


@figure("light-groups", "light_groups")
def light_groups(m):
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(14, 4.3))
    x = np.array(m["groups"]["slow"]["times"])
    n, edges, _ = a.hist(x, np.arange(0, np.quantile(x, 0.995) + 10, 10), color=BLUES[0], edgecolor=PAPER, lw=0.3)
    apart = m["groups"]["slow"]["seconds"]
    middle = (edges[1:] + edges[:-1]) / 2
    first = max(np.arange(0, apart, 5), key=lambda f: sum(np.interp(np.arange(f, middle[-1], apart), middle, n)))  # where lines this far apart meet the most buses
    for i, at in enumerate(np.arange(first, edges[-1], apart)):
        a.axvline(at, color=RED, lw=1, ls="--", label=f"every {apart} s" if i == 0 else None)
    a.set_xlim(0, edges[-1]), a.legend(fontsize=8.5)
    panel(a, "a", "Travel times in slow traffic", "travel time (s)", "buses per 10 s")
    for k, color, name in (("start", MIDDLE, "at the first stop"), ("end", RED, "at the last stop")):
        b.plot(m["cycles"], m["clock"]["slow"][k], color=color, lw=1.6, label=name)
    b.axhline(0, color=INK, lw=0.7), b.set_xticks(range(60, 181, 20)), b.legend(fontsize=8.5)
    panel(b, "b", "Do buses follow a clock?", "length of the clock (s)", "how alike the buses of a day\nare on it (0: not, 1: exactly)")
    place = np.array(m["standing"]["slow"])
    at = 20 * np.arange(len(place))
    c.bar(at, place, width=20, align="edge", color=JAM, edgecolor=PAPER, lw=0.4, label="slow traffic")
    c.step(np.r_[at, at[-1] + 20], np.r_[m["standing"]["clear"], m["standing"]["clear"][-1]], where="post", color=INK, lw=1.4, label="clear road")
    c.plot(m["lights"], np.full(len(m["lights"]), -0.03 * place.max()), "^", color=GREEN, ms=6, label="traffic light", clip_on=False)
    c.set_xlim(0, m["length"]), c.legend(fontsize=8.5)
    panel(c, "c", "Where the buses stand", "metres from the first stop", "seconds of standing per bus")
    return fig


@figure("fits-ahead-all", "tails_examples")
def fits_ahead_all(m):
    fig, axes = plt.subplots(1, 4, figsize=(12.5, 3.9), sharex=True, sharey=True)
    p = 100 * np.array(m["shares"])
    cases = (("under 1", "early", "Clear, fastest"), ("under 1", "late", "Clear, slowest"), ("over 2.5", "early", "Jam, fastest"), ("over 2.5", "late", "Jam, slowest"))
    for ax, letter, (level, end, title) in zip(axes, "abcd", cases):
        ax.plot([0.4, 60], [0.4, 60], color=INK, lw=0.9, ls="--", label="exactly right")
        for how, color, name in FITS:
            q = 100 * np.array(m["ends"][level][how][end])
            ax.fill_between(p, np.maximum(q[:, 1], 0.01), q[:, 3], color=color, alpha=0.15, lw=0), ax.plot(p, np.maximum(q[:, 2], 0.01), "o-", color=color, ms=4, mec=PAPER, label=name)
        ax.set_xscale("log"), ax.set_yscale("log"), ax.set_xlim(0.45, 55), ax.set_ylim(0.1, 60)
        ticks = [0.5, 1, 5, 20, 50]
        ax.set_xticks(ticks, [f"{t:g}" for t in ticks]), ax.set_yticks([0.1, *ticks], [f"{t:g}" for t in (0.1, *ticks)]), ax.minorticks_off()
        panel(ax, letter, title, "", "% of the buses really beyond it" if letter == "a" else " ")
    fig.supxlabel("% of the buses that should be beyond the limit", fontsize=9.5)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside upper center", ncols=3, fontsize=8.5)
    return fig


@figure("slowest-ahead", "tails_ahead")
def slowest_ahead(m):
    fig, (a, b) = plt.subplots(1, 2, figsize=(10, 4.1))
    names = list(m["by_before"])
    x = np.arange(len(names))
    off = lambda way: np.array([m["by_before"][n]["ways"][way]["off"][4] for n in names])
    limit = np.array([m["by_before"][n]["actual"][4][2] for n in names])
    two = off("both, two lognormals")
    a.fill_between(x, two[:, 1], two[:, 3], color=RED, alpha=0.15, lw=0, label="two lognormals, middle half of the sections")
    for way, color, label in (("both, lognormal", ORANGE, "one lognormal"), ("both, two lognormals", RED, "two lognormals"), ("both, nearest", MIDDLE, "the past buses themselves")):
        a.plot(x, off(way)[:, 2], "o-", color=color, ms=5, mec=PAPER, label=label), b.plot(x, 100 * off(way)[:, 2] / limit, "o-", color=color, ms=5, mec=PAPER)
    for ax, letter, title, y in ((a, "a", "In seconds", "error at the slowest 1% (s)"), (b, "b", "As a part of the travel time", "error at the slowest 1%\n(% of the travel time there)")):
        ax.set_xticks(x, names, rotation=35, ha="right"), ax.set_ylim(0, None)
        panel(ax, letter, title, "", y)
    fig.supxlabel("congestion in the 30 minutes before (1 = free road)", fontsize=9.5)
    fig.legend(*a.get_legend_handles_labels(), loc="outside upper center", ncols=4, fontsize=8.5)
    return fig


@figure("what-helps-ahead", "tails_ahead")
def what_helps_ahead(m):
    fig, axes = plt.subplots(1, 3, figsize=(11.5, 4.1), sharey=True)
    names = list(m["by_before"])
    ways = (("last 15", CLEAR, "o-", "last 15 min"), ("last 30", MIDDLE, "o-", "last 30 min"), ("last 60", GREEN, "o-", "last 60 min"), ("last 120", ORANGE, "o-", "last 120 min"), ("both", RED, "o-", "30, 120 min and the time of day"), ("both+neighbours", PURPLE, "o--", "the same and the neighbours"), ("known", INK, ":", "the bus's own half hour"))
    for ax, j, letter, title in zip(axes, (1, 3, 4), "abc", ("Fastest 5%", "Slowest 5%", "Slowest 1%")):
        for way, color, mark, label in ways:
            ax.plot(range(len(names)), [100 * (m["by_before"][n]["ways"][f"{way}, nearest"]["loss_of_clock"][j][2] - 1) for n in names], mark, color=color, ms=4.5, mec=PAPER, lw=1.6, label=label)
        ax.axhline(0, color=GREY, lw=1.4), ax.set_xticks(range(len(names)), names, rotation=35, ha="right")
        panel(ax, letter, title, "", "score against the time of day alone (%)")
    fig.supxlabel("congestion in the 30 minutes before (1 = free road)", fontsize=9.5)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside upper center", ncols=4, fontsize=8.5)
    return fig


@figure("lead-time", "lead_time")
def lead_time(m):
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(12.5, 4.3))
    leads = np.array(m["leads"])
    groups = (("unusual", "over 1.6", RED, "over 1.6 times the usual"), ("seen", "over 2.5", JAM, "heavy jam (over 2.5)"), ("unusual", "under 0.8", GREEN, "under 0.8 of the usual"), ("all", "all", GREY, "all buses"))
    for kind, name, color, label in groups:
        gain = 100 * (1 - np.array(m[kind][name]["loss_seen"])[:, 3])
        a.fill_between(leads, gain[:, 1], gain[:, 3], color=color, alpha=0.13, lw=0), a.plot(leads, gain[:, 2], "o-", color=color, ms=4.5, mec=PAPER, label=label)
    a.axhline(0, color=INK, lw=0.8), a.legend(loc="upper right", title="what the buses showed", title_fontsize=8.5)
    panel(a, "a", "Gain over the time of day", "", "better score at the slowest 5% (%)")
    jam = m["seen"]["over 2.5"]
    given, actual, beyond = np.array(jam["given"])[..., 2], np.array(jam["actual"])[..., 2], 100 * np.array(jam["beyond"])[..., 3, 2]
    x = np.arange(len(leads))
    for off, q, color, label in ((-0.25, given[:, 0], GREY, "time of day alone"), (0, given[:, 2], MIDDLE, "with the buses seen"), (0.25, actual, INK, "the buses that came")):
        b.vlines(x + off, q[:, 1], q[:, 3], color=color, lw=4.5, label=label), b.plot(x + off, q[:, 2], "o", color=PAPER, mec=color, ms=5, mew=1.4)
    b.set_xticks(x, leads), b.set_ylim(0, None), b.grid(axis="x", visible=False), b.legend(loc="upper right")
    panel(b, "b", "The range after a heavy jam", "", "travel time (s): fastest 5% to slowest 5%")
    for way, color, label in ((0, GREY, "time of day alone"), (2, MIDDLE, "with the buses seen")):
        c.plot(leads, beyond[:, way], "o-", color=color, ms=4.5, mec=PAPER, label=label)
    c.axhline(5, color=INK, lw=0.9, ls="--", label="right"), c.set_ylim(0, None), c.legend(loc="upper right")
    panel(c, "c", "Late buses after a heavy jam", "", "% of the buses later than the 5% limit")
    for ax in (a, c):
        ax.set_xticks([0, 30, 60, 90, 120, 180])
    fig.supxlabel("how long before the bus starts the section the road was seen (minutes)", fontsize=9.5)
    return fig


@figure("heavy-ends", "tail_shape", "more_families")
def heavy_ends(m, f):
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.5, 5.4), gridspec_kw={"width_ratios": [1, 1.15]})
    rows = m["0.05"]
    x = np.arange(len(rows))
    for key, color, label in (("log", MIDDLE, "the buses"), ("normal", ORANGE, "as many from a lognormal")):
        q = np.array([v[key] for v in rows.values()])
        a.fill_between(x, q[:, 1], q[:, 3], color=color, alpha=0.15, lw=0), a.plot(x, q[:, 2], "o-", color=color, ms=5, mec=PAPER, label=label)
    a.axhline(0, color=INK, lw=1, ls="--", label="power law (Pareto)")
    a.text(0.02, 0.97, "heavier: log-Pareto, log Student", transform=a.transAxes, va="top", fontsize=8.5, color=MUTED), a.text(0.02, 0.03, "lighter", transform=a.transAxes, fontsize=8.5, color=MUTED)
    a.set_ylim(-0.42, 0.28), a.set_xticks(x, list(rows), rotation=30, ha="right")
    a.legend(loc="upper center", bbox_to_anchor=(0.5, -0.25), ncols=2, fontsize=8.5)
    panel(a, "a", "How heavy the slow end is", "congestion (time ÷ free-road time)", "shape of the slowest 5%")
    jam = f["by_state"]["over 2.5"]
    plain = {"no family (smoothed)": "smoothed histogram", "lognormal": "one lognormal"}
    order = sorted((n for n in jam["families"] if n not in ("normal", "Weibull", "inverse Gaussian", "lognormal from a least time")), key=lambda n: -jam["families"][n]["seconds_off"][1][4])
    y = np.arange(len(order))
    for j, color, label in ((3, MIDDLE, "slowest 5%"), (4, JAM, "slowest 1%")):
        b.plot([jam["families"][n]["seconds_off"][1][j] for n in order], y, "o", ms=6.5, color=color, mec=PAPER, label=label), b.axvline(jam["raw_off"][1][j], color=color, lw=1, ls=":", label=f"{label}, the other days themselves")
    b.set_yticks(y, [plain.get(n, n) for n in order], fontsize=8.5), b.set_xlim(0, None)
    b.legend(loc="upper center", bbox_to_anchor=(0.4, -0.13), ncols=2, fontsize=8.5)
    panel(b, "b", "In a heavy jam (over 2.5)", "typical error of where they begin (s)", "distribution")
    return fig


@figure("jam-ahead", "jam_ahead")
def jam_ahead(m):
    fig, axes = plt.subplots(1, 3, figsize=(12.5, 4.3))
    groups = (("jam", "After a heavy jam"), ("unusual", "After unusual congestion"), ("slow", "After a congestion of 1.8–2.5"))
    ways = (("known", INK, ":", "if its own half hour were known"), ("both, nearest", RED, "o-", "with the fresher news"), ("seen, nearest", MIDDLE, "o-", "average of the last 30 minutes"))
    leads = m["leads"]
    for ax, letter, (g, title) in zip(axes, "abc", groups):
        for way, color, mark, label in ways:
            gain = 100 * (1 - np.array(m["groups"][g]["ways"][way]["loss_of_clock"])[:, 3])
            if way == "both, nearest":
                ax.fill_between(leads, gain[:, 1], gain[:, 3], color=color, alpha=0.12, lw=0)
            ax.plot(leads, gain[:, 2], mark, color=color, ms=5, mec=PAPER, label=label)
        ax.axhline(0, color=GREY, lw=1), ax.set_xticks(leads)
        panel(ax, letter, title, "", "gain over the time of day\nat the slowest 5% (%)" if letter == "a" else " ")
    fig.supxlabel("how long before the bus starts the section the road was seen (minutes)", fontsize=9.5)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside upper center", ncols=3, fontsize=8.5)
    return fig


@figure("formula-day", "formula_day")
def formula_day(m):
    leads, keys = m["day_leads"], m["keys"]
    fig, axes = plt.subplots(len(keys), len(leads), figsize=(12.5, 2.7 * len(keys)), sharex=True)
    for row, key in enumerate(keys):
        found = m["day"][str(key)]
        order = np.argsort(found["minute"])
        hour, seconds = np.array(found["minute"])[order] / 60, np.array(found["seconds"])[order]
        for col, lead in enumerate(leads):
            ax, f = axes[row, col], found[str(lead)]
            q = np.array(f["range"])[order] / 60
            ax.fill_between(hour, q[:, 1], q[:, 3], color=MIDDLE, alpha=0.18, lw=0, step="mid", label="predicted fastest 5% to slowest 5%")
            ax.step(hour, q[:, 2], where="mid", color=MIDDLE, lw=1.4, label="predicted median")
            ax.step(hour, np.array(f["usual"])[order] / 60, where="mid", color=GREY, lw=1.1, ls="--", label="usual for the time of day")
            ax.scatter(hour, seconds / 60, s=9, color=INK, lw=0, zorder=5, label="the buses")
            ax.set_ylim(0, None), ax.set_xlim(6, 24), ax.set_xticks(range(6, 25, 3))
            panel(ax, "abcdefghi"[row * len(leads) + col], f"Section {row + 1}, {lead} min ahead", "", "travel time (min)" if col == 0 else " ")
    fig.supxlabel("hour of the day", fontsize=9.5)
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="outside upper center", ncols=4, fontsize=8.5)
    return fig


@figure("formula-weights", "formula_day")
def formula_weights(m):
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.5, 4.3))
    leads = np.array(m["leads"])
    for group, color, label in (("jams", JAM, "sections that jam"), ("all", GREY, "all sections")):
        q = np.array([m["weights"][group][str(x)]["b"] for x in leads])
        a.fill_between(leads, q[:, 1], q[:, 3], color=color, alpha=0.15, lw=0), a.plot(leads, q[:, 2], "o-", color=color, ms=5, mec=PAPER, label=label)
    a.set_ylim(0, None), a.set_xticks(leads), a.legend(loc="upper right")
    panel(a, "a", "Weight on today", "how long before the bus the road was seen (min)", "weight b on the last 30 minutes")
    for lead, color in ((10, RED), (60, MIDDLE), (120, GREY)):
        v = m["carry"]["jams"][str(lead)]
        seen, bus = np.array(v["seen"]), np.array(v["bus"])
        b.plot(seen, bus, "o-", color=color, ms=5, mec=PAPER, label=f"{lead} min ahead: the buses")
        line = np.geomspace(seen.min(), seen.max(), 50)
        b.plot(line, line ** v["b"], ":", color=color, lw=1.4, label=f"{lead} min ahead: the formula")
    b.set_xscale("log"), b.set_yscale("log"), b.axhline(1, color=INK, lw=0.6), b.axvline(1, color=INK, lw=0.6)
    for ax in (b.xaxis, b.yaxis):
        ax.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:g}")), ax.set_minor_formatter(plt.NullFormatter())
    b.set_xticks([0.7, 1, 1.5, 2, 3, 4]), b.set_yticks([0.9, 1, 1.25, 1.5, 2])
    b.legend(loc="upper left", fontsize=8)
    panel(b, "b", "How much of a deviation lasts", "the last 30 minutes ÷ their usual", "the bus ÷ its usual")
    return fig


@figure("formula-days", "formula_day")
def formula_days(m):
    fig, ax = panels(1, w=8.5, h=2.6)
    for row, key in enumerate(m["keys"]):
        v = m["days"][str(key)]
        med = np.array(v["median"]) / 60
        here = np.array(v["date"]) == m["date"]
        jitter = (np.arange(len(med)) % 5 - 2) * 0.06
        ax.scatter(med[~here], (row + jitter)[~here], s=16, color=MIDDLE, lw=0, alpha=0.8, label="one day" if row == 0 else None)
        ax.scatter(med[here], [row] * here.sum(), s=60, color=RED, ec=INK, lw=0.8, zorder=5, label=m["date"] if row == 0 else None)
    ax.set_yticks(range(len(m["keys"])), [f"section {i + 1}" for i in range(len(m["keys"]))]), ax.invert_yaxis(), ax.set_xlim(0, None)
    ax.legend(loc="upper right", fontsize=8.5)
    ax.set_title("The afternoon on every day", loc="left", fontsize=10), ax.set_xlabel("median travel time, 15:30–17:30 (min)"), ax.set_ylabel(" ")
    return fig


@figure("jam-length", "jam_length")
def jam_length(m):
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(14, 4.2))
    t, lasted = np.array(m["times"]), np.array(m["lasted"])
    shown = t <= 180
    rules = ((m["check_same"], JAM, "blocks of 2 buses or more"), (m["check"], RED, "blocks of 4 buses or more"))
    for o, color, label in rules:
        q = np.array(o["lasting"])
        a.fill_between(t[shown], q[1, shown], q[3, shown], color=color, alpha=0.15, lw=0), a.plot(t[shown], q[2, shown], "-", color=color, lw=1.8, label=label)
        r = np.array(o["rise"]["30"])
        b.fill_between(lasted, 100 * r[1], 100 * r[3], color=color, alpha=0.15, lw=0), b.plot(lasted, 100 * r[2], "o-", color=color, ms=5, mec=PAPER, label=label)
    a.set_ylim(0, 1), a.set_xlim(0, 180), a.set_xticks(range(0, 181, 30)), a.legend(loc="upper right", fontsize=8.5)
    panel(a, "a", "How long jams last", "minutes since the jam started", "share of jams still going")
    b.axhline(0, color=INK, lw=0.7), b.set_xticks(lasted), b.legend(loc="upper left", fontsize=8.5)
    panel(b, "b", "Does a long jam go on longer?", "minutes the jam has lasted", "chance of 30 more minutes,\nagainst the start of the jam (points)")
    for i, (key, color) in enumerate(zip(m["examples_order"], (GREY, MIDDLE, JAM))):
        v = m["examples"].get(str(key))
        if v is not None:
            c.plot(t[shown], np.array(v["lasting"])[shown], "-", color=color, lw=1.8, label=f"section {i + 1} ({v['jams']} jams)")
    c.set_ylim(0, 1), c.set_xlim(0, 180), c.set_xticks(range(0, 181, 30)), c.legend(loc="upper right", fontsize=8.5)
    panel(c, "c", "Three sections of one street", "minutes since the jam started", "share of jams still going")
    return fig


@figure("jam-left", "jam_length")
def jam_left(m):
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(14, 4.2))
    t = np.array(m["times"])
    shown = t <= 180
    for o, color, label in ((m["check_same"], JAM, "blocks of 2 buses or more"), (m["check"], RED, "blocks of 4 buses or more")):
        q = np.array(o["remaining"])
        a.fill_between(t[shown], q[1, shown], q[3, shown], color=color, alpha=0.15, lw=0), a.plot(t[shown], q[2, shown], "-", color=color, lw=1.8, label=label)
        e = 100 * np.array(o["exp_off"])
        b.fill_between(t[shown], e[1, shown], e[3, shown], color=color, alpha=0.15, lw=0), b.plot(t[shown], e[2, shown], "-", color=color, lw=1.8, label=label)
    a.set_ylim(0, 1), a.set_xlim(0, 180), a.set_xticks(range(0, 181, 30)), a.legend(loc="upper right", fontsize=8.5)
    panel(a, "a", "Time left in a jam", "minutes from now", "share of moments with more time left")
    b.axhline(0, color=INK, lw=0.7), b.set_xlim(0, 180), b.set_xticks(range(0, 181, 30)), b.legend(loc="upper right", fontsize=8.5)
    panel(b, "b", "Against an exponential", "minutes from now", "measured share minus the exponential's\n(points of percent)")
    o = m["check"]
    for (name, q), color in zip(o["remaining_levels"].items(), (GREY, MIDDLE, JAM)):
        q = np.array(q)
        c.plot(t[shown], q[2, shown], "-", color=color, lw=1.8, label=f"congestion now {name} ({o['remaining_levels_sections'][name]} sections)")
    c.set_ylim(0, 1), c.set_xlim(0, 180), c.set_xticks(range(0, 181, 30)), c.legend(loc="upper right", fontsize=8.5)
    panel(c, "c", "By the congestion now", "minutes from now", "share of moments with more time left")
    return fig


@figure("still-on-drawing")
def still_on_drawing():
    fig, ax = plt.subplots(figsize=(9, 2.3))
    bare(ax), ax.set_xlim(-0.3, 10.4), ax.set_ylim(-0.4, 1.3)
    ax.set_title("What we know of a section at one moment", loc="left", fontsize=10)
    ax.plot([0, 8], [0, 0], color=INK, lw=2.2), stop(ax, 0, 0, "first stop"), stop(ax, 8, 0, "next stop")
    for x, y, text, color in ((8.9, 0, "came out 2 min ago:\nwe know its time", MIDDLE), (5.2, 0, "entered 6 min ago, still on it:\nit takes more than 6 min", RED)):
        ax.add_patch(Rectangle((x - 0.4, y - 0.12), 0.8, 0.24, fc=color, ec=INK, lw=1, zorder=6)), ax.text(x, y + 0.45, text, ha="center", va="bottom", fontsize=9, color=INK)
    ax.add_patch(Rectangle((-0.1, 0.3), 0.8, 0.24, fc=PAPER, ec=INK, lw=1, zorder=6)), ax.text(0.3, 0.75, "our bus\ncomes later", ha="center", va="bottom", fontsize=9, color=INK)
    return fig


@figure("luck", "luck")
def luck(r):
    fig, (a, c) = plt.subplots(1, 2, figsize=(10, 4.1))
    names = list(r["now"])
    x = np.arange(len(names))
    a.plot(x, [100 * r["now"][k]["times_free"] for k in names], "o-", color=ORANGE, mec=PAPER, label="as % of the free-road time"), a.plot(x, [100 * r["now"][k]["log"] for k in names], "o-", color=JAM, mec=PAPER, label="as % of their own time")
    a.set_ylim(0), a.set_xticks(x, names, rotation=45, ha="right", fontsize=8), a.legend(loc="upper left")
    panel(a, "a", "By congestion", "congestion of the half hour\n(other buses' time ÷ free-road time)", "how much two buses differ (%)")
    c.hist(np.clip(r["change"], 0.4, 2), np.linspace(0.4, 2, 41), color=CLEAR), c.axvline(1, color=INK, lw=0.9, label="no change"), c.axvline(np.median(r["change"]), color=RED, lw=1.6, label="median"), c.legend(loc="upper right")
    panel(c, "b", "Each section, jam against clear", "how much two buses differ:\nin a jam ÷ on a clear road", "number of sections")
    return fig


# --- 8 and 9 ----------------------------------------------------------------------------------------------------------------------


@figure("cap", "neighbours", "neighbours_cap4", "bends", "bends_cap4", settings=True)
def cap(n, n4, b, b4):
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.9), gridspec_kw={"width_ratios": [1, 1, 0.9]})
    for v, c, when in ((n, JAM, "now"), (n4, ORANGE, "before")):
        name = f"cut at {v['settings']['cap']:g} times the median ({when})"
        dots(axes[0], range(5), v["size_by_state"], c, name), dots(axes[1], range(5), v["close_link_by_state"], c, name)
    for ax, letter, title, y in zip(axes, "ab", ("How much days differ", "Correlation of neighbours"), ("how much days typically differ (%)", "correlation of their differences\nfrom a usual day")):
        ax.set_xticks(range(5), USUAL, rotation=30, ha="right"), ax.set_ylim(0)
        panel(ax, letter, title, "usual congestion\n(usual time ÷ free-road time)", y)
    percents = np.arange(0, 35, 5)
    axes[0].set_yticks(np.log1p(percents / 100), [f"{p}%" for p in percents])
    keys = [("plain_behind", "behind"), ("plain_ahead", "ahead"), ("plain_far", "over 8 km\naway")]
    for i, (v, c) in enumerate(((b, JAM), (b4, ORANGE))):
        axes[2].bar(np.arange(3) + (i - 0.5) * 0.36, [v[k]["queues"] for k, _ in keys], width=0.34, color=c)
    axes[2].set_xticks(range(3), [t for _, t in keys]), axes[2].grid(axis="x", visible=False)
    panel(axes[2], "c", "Pairs that look like a queue", "where the second section is", "number of pairs")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside upper center", ncols=2, fontsize=8.5)
    return fig


@figure("estimate-drawing")
def estimate_drawing():
    fig, ax = plt.subplots(figsize=(10, 3.4))
    bare(ax), ax.set_xlim(-0.1, 12.7), ax.set_ylim(-0.4, 4.1), ax.set_title("From the buses seen to the travel time of the next one", loc="left", fontsize=10)

    def box(x, y, w, h, text, c=PAPER, ink=INK):
        ax.add_patch(Rectangle((x, y), w, h, fc=c, ec=INK, lw=1.1, zorder=3)), ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=8.5, zorder=4, color=ink)

    box(0, 2.6, 2.5, 1.1, "buses that passed,\nbuses still on the way\n{t}"), box(3.6, 2.6, 2.5, 1.1, "congestion now:\nseveral possibilities,\neach with a probability", CLEAR), box(7.2, 2.6, 2.5, 1.1, "congestion when\nthe bus gets there", MIDDLE, PAPER), box(10.6, 2.6, 2, 1.1, "the bus's\ntravel time:\np(t | …)", JAM, PAPER)
    for a, b in ((2.5, 3.6), (6.1, 7.2), (9.7, 10.6)):
        arrow(ax, (a, 3.15), (b, 3.15))
    for x, t, to in ((1.8, "how much buses differ\nat that congestion", 3.05), (5.2, "how congestion changes\nover time, and spreads\nto neighbouring sections", 6.65), (9, "how much buses differ\nat that congestion", 10.15)):
        box(x, 0.2, 2.5, 1.2, t, "#f3f4f6"), arrow(ax, (x + 1.25, 1.4), (to, 3.05), MUTED, 1)
    ax.text(6.3, -0.25, "learned from past days, θ", ha="center", fontsize=8.5, color=MUTED)
    return fig


@figure("stop-bounds", "stop_bounds")
def stop_bounds(m):
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(10.5, 3.8), gridspec_kw={"width_ratios": [1, 1, 0.9]})
    edges, mid = np.array(m["late_edges"]), None
    mid = (edges[:-1] + edges[1:]) / 2
    for ax, letter, kind, title in ((a, "a", "standing", "Bus standing at the stop"), (b, "b", "moving", "Bus rolling past the stop")):
        t = m["test"][kind]
        for e, color, name in (("interp", MIDDLE, "constant speed (what we use)"), ("kept_reported", ORANGE, "kept its reported speed")):
            n = np.array(t[e]["histogram"], float)
            ax.plot(mid[1:-1], 100 * n[1:-1] / n.sum(), color=color, label=name)  # the end bins hold everything beyond them
        ax.axvline(0, color=INK, lw=1)
        if kind == "standing":
            ax.axvspan(0, edges[-2], color=RED, alpha=0.08, lw=0)
            ax.text(edges[-2] - 3, ax.get_ylim()[1] * 0.92, "impossible", ha="right", va="top", fontsize=8.5, color=RED)
        ax.set_xlim(edges[1], edges[-2])
        panel(ax, letter, title, "estimated arrival − time of the hidden report (s)", "% of hidden reports")
    w = np.array(m["width_edges"])
    n = np.array(m["stop_width_histogram"], float)
    c.bar(w[:-1], 100 * n / n.sum(), width=np.diff(w), align="edge", color=MIDDLE, edgecolor=PAPER)
    c.set_xlim(0, 80)
    panel(c, "c", "Window at each stop", "typical width of the window (s)", "% of stops")
    fig.legend(*a.get_legend_handles_labels(), loc="outside upper center", ncols=2, fontsize=8.5, title="the estimate assumes:", title_fontsize=8.5)
    return fig


FAMILY_COLORS = {"truncated normal": MIDDLE, "truncated Laplace": PURPLE, "beta": GREEN, "two truncated normals": ORANGE,
                 "lognormal": RED, "exponential": INK}  # fmt: skip
STOP_GAP = "2 min"  # most stops have enough cases only for gaps of about two minutes


def _stop_title(row):
    return _short(row["name"], 24) if row["name"] else str(row["stop"])


@figure("stop-error-data", "stop_error")
def stop_error_data(m):
    rows = [r for r in m["selected"] if STOP_GAP in r["bands"]]
    fig, ax = plt.subplots(2, len(rows), figsize=(10.5, 5.6), sharex=True, squeeze=False)
    for j, r in enumerate(rows):
        x = r["bands"][STOP_GAP]
        e = np.array(x["edges_s"])
        for i, (key, color) in enumerate((("rolling_s", MIDDLE), ("standing_latest_s", JAM))):
            n = np.array(x[key], float)
            a = ax[i, j]
            a.bar(e[1:-2], 100 * n[1:-1] / n.sum(), width=np.diff(e)[1:-1], align="edge", color=color, edgecolor=PAPER, lw=0.3)
            a.axvline(0, color=RED, lw=1.2, label="time from constant speed")
            a.set_xlim(-60, 45)
            a.set_ylim(0, 1.3 * a.get_ylim()[1] if j == 0 else None)  # room for the words in the first column
            title = _stop_title(r) if i == 0 else ("standing" if j == 0 else "")
            panel(a, "abcdefgh"[i * len(rows) + j], title, "seconds from constant speed" if i == 1 else " ", "% of cases" if j == 0 else " ")
    ax[0, 0].text(0.03, 0.95, "rolling past:\ntrue arrival", transform=ax[0, 0].transAxes, va="top", fontsize=8.5, color=INK)
    ax[1, 0].text(0.03, 0.95, "standing:\nlatest possible\narrival", transform=ax[1, 0].transAxes, va="top", fontsize=8.5, color=INK)
    for j in range(len(rows)):
        ax[1, j].set_title(f"({'abcdefgh'[len(rows) + j]})", loc="left", fontsize=10)
    fig.legend(*ax[0, 0].get_legend_handles_labels(), loc="outside lower center", fontsize=8.5)
    return fig


@figure("stop-error", "stop_error")
def stop_error(m):
    rows = [r for r in m["selected"] if STOP_GAP in r["bands"]]
    fig, ax = plt.subplots(2, 2, figsize=(10.5, 6.6), squeeze=False)
    for k, (a, r) in enumerate(zip(ax.flat, rows)):
        x = r["bands"][STOP_GAP]
        e = np.array(x["edges_s"])
        w = np.diff(e)[1:-1]
        a.bar(e[1:-2], 100 * np.array(x["turnbull"])[1:-1] / w, width=w, align="edge", color=GRID, edgecolor=PAPER, label="estimated from the data")
        for f, color in FAMILY_COLORS.items():
            a.plot((e[1:-2] + e[2:-1]) / 2, 100 * np.array(x["predicted"][f])[1:-1] / w, color=color, lw=1.5,
                   ls=":" if f == "exponential" else "-", label=f)  # fmt: skip
        a.axvline(0, color=INK, lw=0.8)
        a.set_xlim(-75, 45)
        panel(a, "abcd"[k], _stop_title(r), "true arrival − time from constant speed (s)" if k >= 2 else " ", "% of cases per second" if k % 2 == 0 else " ")
    for a in ax.flat[len(rows) :]:
        a.set_visible(False)
    fig.legend(*ax[0, 0].get_legend_handles_labels(), loc="outside lower center", ncols=4, fontsize=8.5)
    return fig


@figure("stop-error-stops", "stop_error")
def stop_error_stops(m):
    x = m["stops"][STOP_GAP]
    fams = list(FAMILY_COLORS)
    fig, ax = plt.subplots(2, 2, figsize=(10.5, 6.4), gridspec_kw={"width_ratios": [1.25, 1]})
    a, b, c, d = ax.flat
    y = np.arange(len(fams))
    for i, f in enumerate(fams):
        q = 1000 * np.array(x["vs_normal"][f])  # per thousand cases
        a.plot(q[[0, 4]], [i, i], color=FAMILY_COLORS[f], lw=1.5, label="10th to 90th percentile of stops" if i == 1 else None)
        a.plot(q[[1, 3]], [i, i], color=FAMILY_COLORS[f], lw=5, solid_capstyle="butt", label="middle half of stops" if i == 1 else None)
        a.plot(q[2], i, "o", color=PAPER, mec=FAMILY_COLORS[f], mew=1.5, label="median stop" if i == 1 else None)
    for r, mark in zip([r for r in m["selected"] if STOP_GAP in r["bands"]], "^sDv"):
        sc = r["bands"][STOP_GAP]["score"]
        a.scatter([1000 * (sc[f] - sc["truncated normal"]) for f in fams], y + 0.28, marker=mark, s=18, color=MUTED, label=_stop_title(r))
    a.axvline(0, color=INK, lw=0.8)
    a.set_yticks(y, fams), a.invert_yaxis(), a.grid(axis="y", visible=False)
    fig.legend(*a.get_legend_handles_labels(), loc="outside upper center", fontsize=8, ncols=4)
    panel(a, "a", "Each family against the normal", "log-likelihood gained per 1,000 cases", " ")
    b.barh(y, [100 * x["best_share"][f] for f in fams], color=[FAMILY_COLORS[f] for f in fams])
    b.set_yticks(y, fams), b.invert_yaxis(), b.grid(axis="y", visible=False)
    panel(b, "b", "Which family fits a stop best", "% of stops", " ")
    for ax_, key, edges, label, letter in ((c, "shift_s_histogram", np.arange(-20, 61, 2.5), "how much earlier than constant speed (s)", "c"),
                                           (d, "sd_s_histogram", np.arange(0, 61, 2.5), "spread of the arrival time (s)", "d")):  # fmt: skip
        n = np.array(x[key], float)
        ax_.bar(edges[:-1], 100 * n / n.sum(), width=2.5, align="edge", color=MIDDLE, edgecolor=PAPER)
        panel(ax_, letter, "How early at each stop" if letter == "c" else "Spread at each stop", label, "% of stops")
    return fig


EXTREME_WAYS = {"clock": "time of day only", "formula": "last-half-hour formula", "levels to 7, any": "congestion levels"}


def extreme_rows(m, rows):
    """Rows of (case, lead, the row's name): the buses of a day and what each way said for them, one way in each column."""
    names = list(EXTREME_WAYS)
    fig, axes = plt.subplots(len(rows), len(names), figsize=(12.5, 2.6 * len(rows) + 0.4), sharey="row", squeeze=False)
    for row, (case, lead, title) in enumerate(rows):
        hour, i = np.array(case["hour"]), m["leads"].index(lead)
        order = np.argsort(hour)
        hour, seconds = hour[order], np.array(case["seconds"])[order] / 60
        for col, way in enumerate(names):
            ax, q = axes[row, col], np.array(case["q"][m["ways"].index(way)][i])[order] / 60
            color = [GREY, MIDDLE, GREEN][col]
            ax.fill_between(hour, q[:, 0], q[:, 2], color=color, alpha=0.25, lw=0, step="mid", label="predicted fastest 5% to slowest 5%" if row == 0 else None)
            ax.step(hour, q[:, 1], where="mid", color=color, lw=1.6, label="predicted median" if row == 0 else None)
            ax.scatter(hour, seconds, s=9, color=INK, lw=0, zorder=5, label="the buses" if row == 0 else None)
            ax.set_xlim(6, 24), ax.set_xticks(range(6, 25, 3)), ax.set_ylim(0, 1.08 * max(seconds.max(), 1))
            panel(ax, chr(97 + row * len(names) + col), f"{title}: {EXTREME_WAYS[way]}", "", "travel time (min)" if col == 0 else " ")
            ax.title.set_fontsize(9)
    fig.supxlabel("hour of the day", fontsize=9.5)
    fig.legend(*axes[0, 1].get_legend_handles_labels(), loc="outside upper center", ncols=3, fontsize=8.5)
    return fig


@figure("extreme-ways", "extreme_jams")
def extreme_ways(m):
    fig, axes = plt.subplots(2, 2, figsize=(10.5, 7.6))
    (a, b), (c, d) = axes
    colors = {"clock": GREY, "formula": MIDDLE, "levels to 7, any": GREEN}
    for ax, group, what in ((a, "seen, over 5", "whole"), (b, "seen, over 5", "gain"), (c, "seen, over 5", "beyond"), (d, "ordinary", "gain")):
        g = m["groups"][group]
        leads = [int(x) for x in g]
        for way, color in colors.items():
            v = [g[str(x)]["ways"][way] for x in leads]
            if what == "whole":
                ax.plot(leads, [w["whole"][2] for w in v], "o-", color=color, ms=5, mec=PAPER, label=EXTREME_WAYS[way])
                continue
            q = 100 * np.array([w[what][3] for w in v])
            if what == "gain" and way != "clock":
                ax.fill_between(leads, q[:, 1], q[:, 3], color=color, alpha=0.13, lw=0)
            ax.plot(leads, q[:, 2], "o-", color=color, ms=5, mec=PAPER)
        ax.set_xticks(leads)
    a.set_ylim(0, None), c.set_ylim(0, None), c.axhline(5, color=INK, lw=0.9, ls="--"), c.text(18, 5.3, "should be 5%", ha="left", fontsize=8.5, color=INK)
    panel(a, "a", "Heavy jam: whole distribution", "minutes ahead", "error over all percentiles (s)"), panel(b, "b", "Heavy jam: slowest 5%", "minutes ahead", "error, % less than by\ntime of day only")
    panel(c, "c", "Heavy jam: later than predicted", "minutes ahead", "% of buses slower than the\npredicted slowest 5%"), panel(d, "d", "Ordinary traffic: slowest 5%", "minutes ahead", "error, % less than by\ntime of day only")
    fig.legend(*a.get_legend_handles_labels(), loc="outside upper center", ncols=3, fontsize=8.5)
    return fig


def short_day(case):
    d = date.fromisoformat(case["day"])
    return f"{d.day} {d:%b}"


for number in (2, 3):

    @figure(f"extreme-section-{number}", "extreme_days")
    def extreme_section(m, number=number):
        case = [c for c in m["cases"] if c["kind"] == "the day"][number - 2]
        return extreme_rows(m, [(case, lead, f"{lead} min ahead") for lead in (10, 30, 60)])


@figure("extreme-other-days", "extreme_days")
def extreme_other_days(m):
    return extreme_rows(m, [(c, 10, short_day(c)) for c in m["cases"] if c["kind"] == "other days"])


@figure("extreme-random", "extreme_days")
def extreme_random(m):
    return extreme_rows(m, [(c, 10, f"section {n}, {short_day(c)}") for n, c in zip("ABCDE", [c for c in m["cases"] if c["kind"] == "random"])])


@figure("jam-signs", "jam_neighbours")
def jam_signs(m):
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.5, 4.5))
    g = m["groups"]["seen, over 5"]
    leads = [int(x) for x in g]
    for way, color, mark, label in (("growing", RED, "o-", "is it growing"), ("lasted", ORANGE, "o-", "how long it has lasted"), ("ahead", JAM, "o-", "the next section"), ("behind", MIDDLE, "o-", "the section before"), ("elsewhere", GREY, "o--", "a section drawn at random")):
        a.plot(leads, [100 * g[str(x)]["ways"][way]["whole_added"][2] for x in leads], mark, color=color, ms=5, mec=PAPER, lw=1.6, label=label)
    a.axhline(0, color=INK, lw=0.7), a.set_xticks(leads), a.legend(fontsize=8.5)
    panel(a, "a", "What each sign adds", "minutes ahead", "error over all percentiles,\n% less than without the sign")
    for way, color, mark, label in (("clock", GREY, "o-", "time of day only"), ("formula", MIDDLE, "o-", "last-half-hour formula"), ("growing", RED, "o-", "learnt from jams, and is it growing"), ("known", INK, "o:", "if its own half hour were known")):
        b.plot(leads, [g[str(x)]["ways"][way]["whole"][2] for x in leads], mark, color=color, ms=5, mec=PAPER, lw=1.6, label=label)
    b.set_ylim(0, None), b.set_xticks(leads), b.legend(fontsize=8.5)
    panel(b, "b", "What is left to gain", "minutes ahead", "error over all percentiles (s)")
    return fig


@figure("same-buses", "same_buses")
def same_buses(m):
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13.5, 4.5))
    ways = (("clock", GREY, "o-", "time of day only"), ("formula", MIDDLE, "o-", "last-half-hour formula"), ("levels", GREEN, "o-", "congestion levels"), ("level known", INK, "o:", "if the level were known"))
    for ax, letter, name, title in ((a, "a", "jam seen 60 before", "Jam seen 60 min before"), (b, "b", "jam seen 30 before", "Jam seen 30 min before")):
        v = m["sets"][name]["leads"]
        leads = sorted((int(x) for x in v), reverse=True)
        for way, color, mark, label in ways:
            ax.plot(leads, [v[str(x)][way]["whole"][2] for x in leads], mark, color=color, ms=5, mec=PAPER, label=label)
        ax.set_xlim(63, -3), ax.set_xticks([60, 30, 10, 0]), ax.set_ylim(0, None)
        panel(ax, letter, title, "minutes before the bus starts", "error over all percentiles (s)" if letter == "a" else " ")
    fine = 100 * np.array(m["fine"])
    c.plot([0, 100], [0, 100], color=INK, lw=0.9, ls="--", label="should be")
    for way, color, _, _ in ways[:3]:
        c.plot(fine, [100 * u[2] for u in m["sets"]["jam seen 30 before"]["leads"]["10"][way]["under"]], color=color, lw=1.8)
    c.set_xlim(0, 100), c.set_ylim(0, 100), c.legend(fontsize=8.5, loc="upper left")
    panel(c, "c", "Do the percentiles hold?", "predicted percentile, 10 min before (%)", "% of buses quicker than it")
    fig.legend(*a.get_legend_handles_labels(), loc="outside upper center", ncols=4, fontsize=8.5)
    return fig


PREDICTED = {"clock": (GREY, "time of day only"), "formula": (MIDDLE, "last-half-hour formula"), "jam formula": (ORANGE, "formula learnt from jams"), "levels": (GREEN, "congestion levels")}


def _worst_sections(m, draw, y_label, lead=10):
    """The worst sections of worst_jams.py, a panel each, `lead` minutes before the bus starts."""
    fig, axes = plt.subplots(2, 3, figsize=(13, 7.4))
    for i, (e, ax) in enumerate(zip(m["examples"], axes.flat)):
        draw(ax, np.array(e["seconds"]), np.array(e["grid"]), e["under"][m["leads"].index(lead)])
        ax.set_xlim(0, e["grid"][-1])
        panel(ax, chr(97 + i), f"Worst section {i + 1}, free road {e['free']:.0f} s", "", " ")
    fig.supxlabel("travel time (s)", fontsize=9.5), fig.supylabel(y_label, fontsize=9.5)
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="outside upper center", ncols=5, fontsize=8.5)
    return fig


@figure("worst-distributions", "worst_jams")
def worst_distributions(m):
    def draw(ax, x, grid, under):
        ax.bar(grid[:-1], 100 * np.histogram(x, grid)[0] / len(x), width=np.diff(grid), align="edge", color=BLUES[0], edgecolor=PAPER, lw=0.3, label="actual travel times")
        for (color, name), u in zip(PREDICTED.values(), under):
            ax.plot((grid[1:] + grid[:-1]) / 2, 100 * np.diff(u), color=color, lw=1.7, label=name)
        ax.set_ylim(0, None), ax.grid(axis="y", visible=False)

    return _worst_sections(m, draw, "% of the buses in each bar")


@figure("worst-slow-end", "worst_jams")
def worst_slow_end(m):
    def draw(ax, x, grid, under):
        ax.plot(x, 100 * (1 - np.arange(1, len(x) + 1) / (len(x) + 1)), color=INK, lw=2.4, label="actual travel times")
        for (color, name), u in zip(PREDICTED.values(), under):
            ax.plot(grid, 100 * (1 - np.array(u)), color=color, lw=1.6, label=name)
        ax.axhline(5, color=INK, lw=0.7, ls=":")
        ax.set_yscale("log"), ax.set_ylim(1.5, 100), ax.set_yticks([2, 5, 20, 50, 100], ["2", "5", "20", "50", "100"]), ax.minorticks_off()

    return _worst_sections(m, draw, "% of the buses that take longer")


@figure("worst-within", "worst_jams")
def worst_within(m):
    leads = (30, 10, 0)
    fig, axes = plt.subplots(4, 3, figsize=(12, 10), sharex=True, sharey=True)
    v = m["groups"]["worst, over 5"]["leads"]
    for row, (way, (color, name)) in enumerate(PREDICTED.items()):
        for col, lead in enumerate(leads):
            ax, u = axes[row, col], 100 * np.array(v[str(lead)][way]["within"])
            at = 5 * np.arange(20) + 2.5
            ax.bar(at, u[:, 2], width=4.5, color=color, alpha=0.8, lw=0)
            ax.vlines(at, u[:, 1], u[:, 3], color=INK, lw=0.9, label="middle half of the sections")
            ax.axhline(5, color=INK, lw=0.9, ls="--", label="should be 5%")
            ax.set_xlim(0, 100)
            panel(ax, chr(97 + 3 * row + col), f"{name[0].upper() + name[1:]}, {f'{lead} min before' if lead else 'at the start'}", "", " ")
            ax.title.set_fontsize(9.5)
    fig.supxlabel("place in the predicted distribution, from its fastest to its slowest (%)", fontsize=9.5), fig.supylabel("% of the buses in each 5% of it", fontsize=9.5)
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="outside upper center", ncols=2, fontsize=8.5)
    return fig


@figure("worst-limits", "worst_jams")
def worst_limits(m):
    names = [(n, t) for n, t in (("all, 5–7", "Jam of 5–7 times"), ("all, over 7", "Jam of over 7 times"), ("worst, over 5", "The worst sections")) if n in m["groups"]]
    fig, axes = plt.subplots(2, len(names), figsize=(4.4 * len(names), 7.2), sharex=True, sharey="row", squeeze=False)
    for col, (name, title) in enumerate(names):
        v = m["groups"][name]["leads"]
        for way, (color, label) in PREDICTED.items():
            for ax, what, by in ((axes[0, col], "beyond", 100), (axes[1, col], "shift", 1)):
                q = by * np.array([v[str(x)][way][what][3] for x in (30, 10, 0)])
                ax.plot((30, 10, 0), q[:, 2], "o-", color=color, ms=5, mec=PAPER, label=label)
        axes[0, col].axhline(5, color=INK, lw=0.9, ls="--"), axes[1, col].axhline(0, color=INK, lw=0.9, ls="--")
        axes[1, col].set_xticks((30, 10, 0)), axes[1, col].set_xlim(32, -2)
        panel(axes[0, col], "abc"[col], title, " ", "% of buses slower than the\npredicted slowest 5%" if col == 0 else " ")
        panel(axes[1, col], "def"[col], title, "minutes before the bus starts", "seconds that limit is too early" if col == 0 else " ")
    axes[0, 0].set_ylim(0, 1.08 * 100 * max(v["leads"]["10"]["clock"]["beyond"][3][2] for v in (m["groups"][n] for n, _ in names)))
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="outside upper center", ncols=4, fontsize=8.5)
    return fig


MOVES = {"over 3.5: still over 3.5?": "over 3.5:\nstill over 3.5", "over 3.5: still over 1.8?": "over 3.5:\nstill over 1.8", "1.8 to 3.5: up to over 3.5?": "1.8 to 3.5:\nup to over 3.5",
         "1.8 to 3.5: down to under 1.8?": "1.8 to 3.5:\ndown to under 1.8", "under 1.8: up to over 2.5?": "under 1.8:\nup to over 2.5"}  # fmt: skip


@figure("level-moves", "level_moves")
def level_moves(m):
    fig, (a, b) = plt.subplots(1, 2, figsize=(14, 4.9))
    at = np.arange(len(MOVES))
    v = lambda q, lead, way, what: 100 * np.array(m["questions"][q][str(lead)]["ways"][way][what])
    for i, (lead, color) in enumerate(((10, BLUES[1]), (30, MIDDLE), (60, JAM))):
        x = at + 0.25 * (i - 1)
        a.bar(x, [v(q, lead, "level", "gain")[2] for q in MOVES], width=0.22, color=color, label=f"{lead} min later")
        a.plot(x, [v(q, lead, "all", "gain")[2] for q in MOVES], "D", ms=5, color=RED, mec=PAPER, label="with all the signs added" if i == 2 else None)
    a.set_ylim(0, None), a.set_xticks(at, MOVES.values(), fontsize=8.5), a.legend(fontsize=8.5, loc="upper left")
    panel(a, "a", "What the level and the hour tell", "congestion now, and what is asked", "error of the chance, % less than\nknowing only how often it happens")
    ways = (("trend", ORANGE, "trend of the last buses"), ("waiting", JAM, "longest-waiting bus"), ("beside", GREEN, "next and previous section"), ("nearby", MIDDLE, "sections within 1 km"), ("nearby far", GREY, "check: as many far away"))
    for i, (way, color, name) in enumerate(ways):
        q = np.array([v(q, 10, way, "added") for q in MOVES])
        x = at + 0.15 * (i - 2)
        b.vlines(x, q[:, 1], q[:, 3], color=color, lw=2), b.plot(x, q[:, 2], "o", color=color, ms=6, mec=PAPER, label=name)
    b.axhline(0, color=INK, lw=0.8), b.set_xticks(at, MOVES.values(), fontsize=8.5), b.legend(fontsize=8.5, ncols=2)
    panel(b, "b", "What each sign adds, 10 minutes later", "congestion now, and what is asked", "error of the chance, % less than\nwith the level and the hour")
    return fig


@figure("level-parts", "same_buses", "level_times")
def level_parts(m, t):
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(14, 4.5))
    v = m["lognormals"]
    x = np.arange(len(v))
    a.plot(x, [100 * o["beyond"][3][2] for o in v.values()], "o-", color=RED, ms=5, mec=PAPER, label="slower than its slowest 5%")
    a.plot(x, [100 * o["beyond"][1][2] for o in v.values()], "o-", color=MIDDLE, ms=5, mec=PAPER, label="faster than its fastest 5%")
    a.axhline(5, color=INK, lw=0.9, ls="--", label="should be 5%"), a.set_ylim(0, 12), a.set_xticks(x, list(v), rotation=45, ha="right", fontsize=8), a.legend(fontsize=8.5)
    panel(a, "a", "The lognormal of each level", "congestion level", "% of buses")
    colors = {"1.25–1.5": GREY, "1.8–2.5": MIDDLE, "2.5–3.5": JAM, "3.5–5": RED}
    for n, color in colors.items():
        o = t["leaving"][n]
        k = [i for i, q in enumerate(o["change"]) if q is not None]
        b.plot([t["stayed"][i] for i in k], [100 * (o["first"][2] + o["change"][i][2]) for i in k], "o-", color=color, ms=5, mec=PAPER, label=n)
    b.set_ylim(0, 100), b.set_xticks(t["stayed"], ["10", "20", "30", "40+"]), b.legend(fontsize=8.5, title="level", title_fontsize=8.5, loc="lower left")
    panel(b, "b", "Leaving a level", "minutes already at the level", "chance to leave it in the\nnext 10 minutes (%)")
    o = t["ahead"]["over 3.5"]
    for i, (what, color) in enumerate(zip(t["what"], (RED, MIDDLE))):
        c.plot(t["minutes"], [100 * o[str(n)]["seen"][i][2] for n in t["minutes"]], "o-", color=color, ms=5, mec=PAPER, label=f"{what}: seen")
        c.plot(t["minutes"], [100 * o[str(n)]["steps"][i][2] for n in t["minutes"]], "o:", color=color, ms=5, mec=PAPER, label=f"{what}: by exponential steps")
    c.set_ylim(0, 100), c.set_xticks(t["minutes"]), c.legend(fontsize=8, loc="lower left")
    panel(c, "c", "After a jam of over 3.5", "minutes later", "share of cases (%)")
    return fig

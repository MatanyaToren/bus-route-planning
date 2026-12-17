"""Every figure and illustration of the journal, drawn from saved results only. FIGURES names each, with the results it uses."""

from datetime import date

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyArrowPatch, Rectangle

INK, MUTED, GRID, PAPER = "#1f2328", "#6b7280", "#e5e7eb", "#ffffff"
BLUES = ["#b9d4f5", "#86b6ef", "#3987e5", "#1f5fb0", "#0d366b"]  # usual congestion, from clear to congested
CLEAR, MIDDLE, JAM = "#86b6ef", "#3987e5", "#0d366b"
GREEN, ORANGE, PURPLE, RED, GREY = "#1baf7a", "#eda100", "#4a3aa7", "#e34948", "#b6bcc6"
PERIOD_COLORS = [GREY, GREEN, ORANGE, PURPLE, RED]
USUAL = ["under 1.1", "1.1–1.25", "1.25–1.5", "1.5–1.8", "over 1.8"]
DEPTH = LinearSegmentedColormap.from_list("blue", [PAPER, *BLUES[1:]])
CONGESTION = LinearSegmentedColormap.from_list("congestion", ["#cfe3fa", "#86b6ef", "#3987e5", "#1f5fb0", "#0d366b"])
FIGURES = {}

plt.rcParams.update({
    "font.size": 10, "axes.titlesize": 10.5, "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.labelsize": 9.5, "axes.labelcolor": INK, "text.color": INK, "axes.edgecolor": MUTED,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.7, "axes.axisbelow": True,
    "legend.frameon": False, "legend.fontsize": 8.5, "xtick.labelsize": 9, "ytick.labelsize": 9, "lines.linewidth": 2, "figure.facecolor": PAPER, "font.family": "DejaVu Sans", "figure.constrained_layout.use": True,
})  # fmt: skip


def figure(name, *results):
    def keep(draw):
        FIGURES[name] = (draw, results)
        return draw

    return keep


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
    stamp = "   |   ".join(f"{m['script'].split('/')[-1]}: {len(m['days'])} days, {m['days'][0]} to {m['days'][-1]}, code {m['code']}" for _, m in made) or "illustration, no data"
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
        a.plot(r["t"], np.array(r["m"]) / 1000, "o", ms=4 if not small else 7, color=MIDDLE, label="reported place of the bus", mec=PAPER, mew=0.6)
        a.plot(r["stop_t"], np.array(r["stop_m"]) / 1000, "D", ms=4 if not small else 7, mfc=PAPER, mec=RED, mew=1.4, label="stop, at the time read off between reports")
    k = len(r["stop_t"]) // 2
    t0, t1 = r["stop_t"][k] - 0.4, r["stop_t"][min(k + 4, len(r["stop_t"]) - 1)] + 0.4
    zoom.set_xlim(t0, t1), zoom.set_ylim(r["stop_m"][k] / 1000 - 0.15, r["stop_m"][min(k + 4, len(r["stop_m"]) - 1)] / 1000 + 0.15)
    for t, m in zip(r["stop_t"], r["stop_m"]):
        if t0 < t < t1:
            zoom.axhline(m / 1000, color=GRID, lw=1, zorder=0)
    named(ax, "One ride of line 64, 15 December", "minutes since the first report", "km along the road"), named(zoom, "Five of its stops, closer", "minutes since the first report", "km along the road")
    ax.legend(loc="upper left")
    return fig


@figure("days", "foundations")
def days(f):
    d = {date.fromisoformat(k): v for k, v in f["days"].items()}
    left = set(f["days"]) - set(k for k, v in f["days"].items() if "spread" in v)
    fig, (a, b) = plt.subplots(2, 1, figsize=(10, 5.4), sharex=True)
    at = np.arange(len(d))
    color = [GREY if str(k) in left else MIDDLE for k in d]
    a.bar(at, [sum(v["by_hour"]["rides"]) / 1000 for v in d.values()], color=color, width=0.75)
    b.bar(at, [100 * sum(v["by_hour"]["timed"]) / sum(v["by_hour"]["planned"]) for v in d.values()], color=color, width=0.75)
    named(a, "Bus rides seen on each day (grey: left out)", "", "thousand rides"), named(b, "Stops that got a time on each day", "day", "% of planned stops"), a.set_xlabel(" ")
    b.set_xticks(at, [f"{k:%a %-d %b}" for k in d], rotation=90, fontsize=8)
    for x in (a, b):
        x.grid(axis="x", visible=False)
    return fig


@figure("timed-by-hour", "foundations")
def timed_by_hour(f):
    fig, (a, b) = panels(2, w=9, h=3.1)
    use = [v for v in f["days"].values() if "spread" in v]
    hours = range(5, 24)
    get = lambda v, h, c: dict(zip(v["by_hour"]["start_hour"], v["by_hour"][c])).get(h, np.nan)
    timed = np.array([[100 * get(v, h, "timed") / get(v, h, "planned") for h in hours] for v in use])
    rides = np.array([[get(v, h, "rides") / 1000 for h in hours] for v in use])
    for ax, t, title in ((a, rides, ("Rides by the hour they start", "hour of the day", "thousand rides")), (b, timed, ("Stops that got a time", "hour of the day", "% of planned stops"))):
        low, mid, high = np.nanquantile(t, (0.1, 0.5, 0.9), axis=0)
        ax.fill_between(hours, low, high, color=BLUES[0], lw=0, label="10% to 90% of the days"), ax.plot(hours, mid, color=MIDDLE, label="middle day")
        named(ax, *title), ax.set_ylim(0), ax.set_xticks(range(6, 24, 3))
    b.legend(loc="lower right")
    return fig


@figure("hidden", "foundations")
def hidden(f):
    use = [v["hidden"] for v in f["days"].values() if "spread" in v]
    names = ["under 45", "45–75", "75–105", "105–150", "150–210", "210–300", "over 300"]
    get = lambda c: np.array([[dict((r["part"], r[c]) for r in v).get(p, np.nan) for p in range(7)] for v in use])
    fig, (a, b) = panels(2, w=9.5, h=3.2)
    n = np.nansum(get("n"), 0)
    a.bar(range(7), 100 * n / n.sum(), color=MIDDLE, width=0.7), named(a, "How far apart the reports around a hidden one are", "seconds between the two reports", "% of the hidden reports")
    for c, color, name in (("middle", MIDDLE, "half are closer than"), ("nine", JAM, "nine in ten are closer than")):
        v = np.nanmedian(get(c), 0)
        b.plot(range(7), v, "o-", color=color, mec=PAPER, label=name)
        for i in (1, 3):
            b.annotate(f"{v[i]:.0f}", (i, v[i]), textcoords="offset points", xytext=(0, 7 if c == "nine" else -13), ha="center", fontsize=8)
    named(b, "Error of the estimated time", "seconds between the two reports", "error, seconds (log scale)"), b.set_yscale("log"), b.set_yticks([5, 10, 20, 50, 100, 200], ["5", "10", "20", "50", "100", "200"]), b.minorticks_off(), b.legend()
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
    ax.set_xlim(-1.9, 7.5), ax.set_ylim(-1.1, 1.3), ax.set_title("Two lines share two sections of road")
    return fig


@figure("shared", "foundations")
def shared(f):
    use = [v["shared"]["lines"] for v in f["days"].values() if "shared" in v]
    n = np.arange(1, 11)
    get = lambda c: np.array([[dict(zip(v["lines"], v[c])).get(k, 0) / sum(v[c]) * 100 for k in n] for v in use]).mean(0)
    fig, ax = panels(1, w=6.4, h=3)
    ax.bar(n - 0.2, get("sections"), width=0.36, color=CLEAR, label="of the sections"), ax.bar(n + 0.2, get("buses"), width=0.36, color=JAM, label="of the bus passages")
    ax.set_xticks(n, [*map(str, n[:-1]), "10+"]), named(ax, "How many lines share a section", "lines that drive the section on one day", "%"), ax.legend(), ax.grid(axis="x", visible=False)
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
    hours = [(f"{h:02d}–{h + 2:02d}", (minute // 60 >= h) & (minute // 60 < h + 2)) for h in range(6, 22, 2)]
    ridges(ax[0], hours, [MIDDLE] * 8), named(ax[0], "By hour", "seconds on the section", "hour of the day")
    cuts = np.quantile(others, np.linspace(0, 1, 7))
    ridges(ax[1], [(f"{a:.0f}–{b:.0f} s", (others >= a) & (others < b)) for a, b in zip(cuts[:-1], cuts[1:])], [BLUES[min(i, 4)] for i in (0, 1, 2, 2, 3, 4)]), named(ax[1], "By congestion", "seconds on the section", "average of the other buses in that half hour")
    names, n = np.unique(line, return_counts=True)
    ridges(ax[2], [(f"line {v}", line == v) for v in names[np.argsort(-n)][:6]], [PURPLE] * 6), named(ax[2], "By line, all hours", "seconds on the section", "line")
    return fig


@figure("hour-and-state", "one_section")
def hour_and_state(o):
    fig, (a, b) = panels(2, w=10, h=3.5, sharey=True)
    s = o["shapes"]

    def bands(ax, x, rows, color):
        ok = [(v, r["quantiles"]) for v, r in zip(x, rows) if r.get("quantiles")]
        x, q = np.array([v for v, _ in ok], float), np.exp(np.array([r for _, r in ok]))
        ax.fill_between(x, q[:, 0], q[:, 4], color=BLUES[0], lw=0, label="90% of the buses"), ax.fill_between(x, q[:, 1], q[:, 3], color=BLUES[1], lw=0, label="half of the buses"), ax.plot(x, q[:, 2], color=color, label="middle bus")
        ax.axhline(1, color=INK, lw=0.8, ls=":")

    bands(a, [r["hour"] + 0.5 for r in s["by_hour"]], s["by_hour"], JAM)
    bands(b, [r["middle"] for r in s["by_state"]], s["by_state"], JAM)
    x = [r["middle"] for r in s["by_state"]]
    b.plot(x, x, color=RED, lw=1, ls="--", label="equal to the other buses")
    named(a, "All sections, by hour", "hour of the day", "travel time ÷ time on a free road"), named(b, "All sections, by congestion", "congestion now (the other buses ÷ free road)", "travel time ÷ time on a free road")
    a.set_xticks(range(6, 24, 3)), a.set_yscale("log"), a.set_yticks([0.5, 1, 2, 4], ["0.5", "1", "2", "4"]), a.minorticks_off()
    b.legend(loc="upper left")
    return fig


@figure("hour-or-state", "one_section")
def hour_or_state(o):
    s = o["shapes"]["by_both"]
    states, periods = list(s), list(next(iter(s.values())))
    fig, (a, b) = panels(2, w=10, h=3.5)
    for j, (p, c) in enumerate(zip(periods, PERIOD_COLORS)):
        rows = [(i, s[n][p]["quantiles"]) for i, n in enumerate(states) if s[n][p]]
        if rows:
            x, q = np.array([r[0] for r in rows]), np.array([r[1] for r in rows])
            a.plot(x + (j - 2) * 0.09, np.exp(q[:, 2]), "o", color=c, mec=PAPER, label=p), a.vlines(x + (j - 2) * 0.09, np.exp(q[:, 0]), np.exp(q[:, 4]), color=c, lw=1.6)
            b.plot(x, q[:, 4] - q[:, 0], "o-", color=c, mec=PAPER, label=p)
    named(a, "Middle bus (dot) and 90% of the buses (line)", "congestion now (the other buses ÷ free road)", "travel time ÷ time on a free road"), a.set_yscale("log"), a.set_yticks([0.5, 1, 2, 4], ["0.5", "1", "2", "4"]), a.minorticks_off()
    named(b, "How wide the 90% range is", "congestion now (the other buses ÷ free road)", "width of the range (log)"), b.set_ylim(0), b.legend(title="hours", ncols=2)
    for x in (a, b):
        x.set_xticks(range(len(states)), states, rotation=25, ha="right")
    return fig


@figure("lines", "one_section")
def lines(o):
    v = o["lines"]["lasting"]
    fig, (a, b) = panels(2, w=9.5, h=3.4)
    h = np.array(v["halves"])
    lim = 0.35
    a.plot([-lim, lim], [-lim, lim], color=RED, lw=1, ls="--"), a.scatter(h[:, 0], h[:, 1], s=4, color=MIDDLE, alpha=0.35, lw=0), a.set_xlim(-lim, lim), a.set_ylim(-lim, lim), a.set_aspect("equal")
    named(a, "Does a line's offset return? (dot: a line on a section)", "offset on one half of the days (log)", "offset on the other half (log)")
    off = np.array(v["offsets"])
    edges = np.linspace(-0.4, 0.4, 81)
    b.hist(off.clip(-0.4, 0.4), edges, density=True, color=CLEAR, label="lines, over all days")
    x = np.linspace(-0.4, 0.4, 300)
    b.plot(x, np.exp(-((x / v["chance"]) ** 2) / 2) / (v["chance"] * np.sqrt(2 * np.pi)), color=INK, lw=1.4, label="what chance alone would give")
    named(b, "How large the offsets are", "offset of a line from all buses of the half hour (log)", "share of the lines (density)"), b.legend()
    return fig


@figure("parts", "one_section")
def parts(o):
    fig, (a, b) = plt.subplots(1, 2, figsize=(10.5, 4.2), gridspec_kw={"width_ratios": [1, 1.25]})
    kinds = (("hour", "usual pattern of the day", CLEAR), ("day", "how that day differs", MIDDLE), ("within", "changes within the half hour", JAM), ("bus", "the single bus", GREY))
    runs = [("1", "1 section"), ("3", "3 sections"), ("8", "8 sections")]
    left = np.zeros(3)
    for k, name, c in kinds:
        v = np.array([100 * max(o["runs"][r]["all"][f"{k}_share"][0], 0) for r, _ in runs])
        a.barh(range(3), v, left=left, color=c, label=name, height=0.62, edgecolor=PAPER, lw=1.5)
        for i in range(3):
            if v[i] > 6:
                a.text(left[i] + v[i] / 2, i, f"{v[i]:.0f}%", ha="center", va="center", fontsize=8, color=PAPER if c in (MIDDLE, JAM) else INK)
        left += v
    a.set_yticks(range(3), [f"{n}\n({o['runs'][r]['metres'] / 1000:.1f} km, {o['runs'][r]['minutes']:.0f} min)" for r, n in runs]), a.invert_yaxis(), named(a, "What explains the variance, all hours", "% of the variance of the log travel time", "length of the stretch"), a.grid(axis="y", visible=False)
    fig.legend(*a.get_legend_handles_labels(), loc="outside lower center", ncols=4)
    for j, (r, n) in enumerate(runs):
        rows = o["runs"][r]["by_usual"]
        x = np.arange(5) + (j - 1) * 0.27
        base = np.zeros(5)
        for k, _, c in kinds[1:]:
            v = np.array([max(q[k][0], 0) for q in rows.values()])
            b.bar(x, v, bottom=base, width=0.24, color=c, edgecolor=PAPER, lw=0.8)
            base += v
        for i in range(5):
            b.text(x[i], base[i], n[0], ha="center", va="bottom", fontsize=8, color=MUTED)
    b.set_xticks(range(5), USUAL), named(b, "What is left when place and half hour are known (1, 3, 8 sections)", "usual congestion at that place and half hour", "variance of the log travel time"), b.grid(axis="x", visible=False)
    return fig


@figure("timing", "one_section")
def timing(o):
    t = o["timing"]
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.3))
    x = np.array(t["gaps"]["1"]["gap"])
    for k, c, name in (("1", JAM, "1 section"), ("3", MIDDLE, "3 sections"), ("8", CLEAR, "8 sections")):
        v = t["gaps"][k]
        dots(axes[0], v["gap"], [[np.sqrt(a), e / 2 / np.sqrt(a)] for a, e in v["log_var"]], c, name)
    named(axes[0], "Spread between buses", "seconds between reports at the ends", "spread of luck (log)"), axes[0].set_ylim(0), axes[0].legend()
    dots(axes[1], x, t["shared_stop"]["next"], RED, "the next section"), dots(axes[1], x, t["shared_stop"]["one_apart"], GREY, "the one after it")
    axes[1].axhline(0, color=INK, lw=0.8), named(axes[1], "One bus, two sections", "seconds between reports at the stop", "covariance of luck (s²)"), axes[1].set_ylim(0, 260), axes[1].legend(title="luck here against luck on", loc="upper left")
    lag = [r["lag"] for r in t["lags"]]
    axes[2].bar(lag, [r["corr_log"] for r in t["lags"]], color=[RED, *[MIDDLE] * 7], width=0.6), named(axes[2], "The same, further along", "sections apart", "correlation of luck"), axes[2].grid(axis="x", visible=False)
    return fig


SHOWN = {"normal": ORANGE, "gamma": GREEN, "lognormal": MIDDLE, "lognormal from a least time": PURPLE, "two lognormals": RED}


@figure("families", "families")
def families(m):
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.8), sharey=True)
    for ax, k, title in ((axes[0], "1", "One section"), (axes[1], "3", "Three sections in a row")):
        rows = m[k]["by_state"]
        names = sorted(next(iter(rows.values()))["families"], key=lambda n: np.mean([r["families"][n]["gain"] for r in rows.values()]))
        if k == "1":
            order = names
        for i, (state, r) in enumerate(rows.items()):
            ax.plot([max(1000 * r["families"][n]["gain"], -100) for n in order], np.arange(len(order)) + (i - 2.5) * 0.11, "o", ms=5, color=CONGESTION(i / max(len(rows) - 1, 1)), mec=PAPER, mew=0.5, label=state)
        ax.axvline(0, color=INK, lw=0.9), ax.set_yticks(range(len(order)), order), named(ax, title, "score per bus above the lognormal's, × 1000 (right: better)", "family"), ax.set_xlim(-104, None)
    axes[1].set_ylabel(" ")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside lower center", ncols=6, title="congestion now")
    return fig


@figure("family-example", "families")
def family_example(m):
    from families import FAMILIES as F  # the densities themselves, so that the curve is the one that was judged
    from families import density_from

    fig, axes = plt.subplots(2, 3, figsize=(10.5, 5.6))
    for line, (kind, title) in zip(axes, (("typical", "Typical section"), ("busiest", "Busiest section"))):
        rows = m["1"]["examples"][kind]
        for ax, r in zip(line, (rows[0], rows[len(rows) // 2], rows[-1])):
            n, width = np.array(r["times"], float), 4
            h = n[: 900 // width * width].reshape(-1, width).sum(1) / n.sum() / width
            t = np.arange(len(h)) * width + width / 2
            ax.bar(t, h, width=width, color=BLUES[0], lw=0)
            fine = np.arange(1, 900) / r["seconds"]
            for name in ("lognormal", "two lognormals", "normal"):
                assert name in F
                ax.plot(fine * r["seconds"], density_from(name, r["parameters"][name], fine, r["least"]) / r["seconds"], color=SHOWN[name], lw=1.5, label=name)
            ax.set_xlim(0, np.searchsorted(np.cumsum(n), 0.99 * n.sum()) * 1.15), ax.set_title(f"{title}, now {r['state']}  ({r['n']:,} buses)", fontsize=9), ax.set_yticks([]), ax.grid(axis="y", visible=False)
    axes.flat[0].legend()
    fig.supxlabel("seconds on the section", fontsize=9.5), fig.supylabel("share of the buses (density)", fontsize=9.5)
    return fig


@figure("family-parameters", "families")
def family_parameters(m):
    fig, axes = plt.subplots(2, 2, figsize=(10, 6.2))
    axes = axes.flat
    items = (("log_spread", "Spread", "spread of the log travel time"), ("log_skew", "Which side is longer", "skew of the log (above 0: the slow side)"), ("log_kurtosis", "How heavy the ends are", "excess kurtosis of the log (normal: 0)"))
    for k, color, name in (("1", MIDDLE, "one section"), ("3", PURPLE, "three sections")):
        rows = m[k]["by_state"]
        x = np.arange(len(rows))
        for ax, (c, title, y) in zip(axes, items):
            q = np.array([r[c] for r in rows.values()])
            ax.fill_between(x, q[:, 0], q[:, 2], color=color, alpha=0.15, lw=0), ax.plot(x, q[:, 1], "o-", color=color, mec=PAPER, label=name), named(ax, title, "congestion now", y)
        axes[3].plot(x, [100 * r["families"]["lognormal"]["over"][3] for r in rows.values()], "o-", color=color, mec=PAPER), axes[3].plot(x, [100 * r["families"]["lognormal"]["over"][4] for r in rows.values()], "o--", color=color, mec=PAPER)
    for ax in axes:
        ax.set_xticks(range(len(m["1"]["by_state"])), m["1"]["by_state"], rotation=0)
    axes[3].axhline(5, color=INK, lw=0.9, ls=":"), axes[3].axhline(1, color=INK, lw=0.9, ls=":"), axes[3].set_ylim(0, 6), named(axes[3], "Buses beyond the lognormal's limits", "congestion now", "% of the buses")
    axes[3].text(0, 5.1, "promised by the 95% limit: 5%", fontsize=8, color=MUTED, va="bottom"), axes[3].text(0, 1.1, "promised by the 99% limit: 1%", fontsize=8, color=MUTED, va="bottom")
    axes[1].axhline(0, color=INK, lw=0.8), axes[2].axhline(0, color=INK, lw=0.8), axes[0].set_ylim(0), axes[0].legend(fontsize=8.5)
    return fig


@figure("one-day", "foundations")
def one_day(f):
    e = f["example"]
    fig, ax = panels(1, w=8.5, h=3.2)
    ax.scatter(np.array(e["minute"]) / 60, np.array(e["seconds"]) / 60, s=14, color=MIDDLE, lw=0, alpha=0.8)
    named(ax, f"Every bus over one stretch of Aluf Sade Street ({e['road_m'] / 1000:.1f} km), 15 December", "hour of the day", "minutes on the stretch"), ax.set_ylim(0), ax.set_xticks(range(6, 25, 3))
    return fig


@figure("by-gap", "foundations")
def by_gap(f):
    use = np.array([v["spread"]["by_gap"] for v in f["days"].values() if "spread" in v], float)
    fig, ax = panels(1, w=6.2, h=3)
    x = np.sqrt(np.array([0.1, 5, 10, 20, 30, 45, 60, 90, 120]) * np.array([5, 10, 20, 30, 45, 60, 90, 120, 180]))
    x[0] = 2.5
    for r in use:
        ax.plot(x, r, color=GREY, lw=0.6, alpha=0.7)
    ax.plot(x, np.nanmedian(use, 0), "o-", color=JAM, mec=PAPER), ax.set_ylim(0), named(ax, "How different two buses are (grey: single days)", "minutes between the two buses, same stretch and day", "typical difference (log)")
    return fig


@figure("congestion", "foundations")
def congestion(f):
    c = f["congestion"]
    fig, ax = panels(1, w=8.5, h=3.2)
    t = 6 + 0.5 * np.arange(len(c["now"])) + 0.25
    ax.stackplot(t, 100 * np.array(c["now"]).T, colors=BLUES, labels=["under 1.1", "1.1–1.25", "1.25–1.5", "1.5–1.8", "over 1.8"], edgecolor=PAPER, lw=0.6)
    ax.set_ylim(0, 100), ax.set_xlim(t[0], t[-1]), named(ax, "Congestion that buses meet through the day", "hour of the day", "% of the bus passages"), ax.grid(visible=False), ax.set_xticks(range(7, 23, 2))
    ax.legend(loc="center left", bbox_to_anchor=(1, 0.5), reverse=True, title="congestion now")
    return fig


@figure("map", "foundations")
def congestion_map(f):
    c = f["congestion"]
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 5.2))
    for k, ax in enumerate(axes):
        some = sorted((r for r in c["map"] if r["usual"][k]), key=lambda r: r["usual"][k])
        shade = LineCollection([np.array(r["road"]) for r in some], array=np.array([r["usual"][k] for r in some]), cmap=CONGESTION, lw=1.1)
        shade.set_clim(1, 2)
        ax.add_collection(shade), ax.set_aspect(1 / np.cos(np.radians(32.08))), ax.set_xlim(34.735, 34.90), ax.set_ylim(31.98, 32.19), ax.set_xticks([]), ax.set_yticks([]), ax.set_title(f"Usual congestion at {c['map_times'][k]}"), ax.axis("off")
    fig.colorbar(shade, ax=axes, shrink=0.6, label="usual travel time ÷ time on a free road (2 or more: darkest)", location="bottom", aspect=50)
    return fig


# --- 3. days differ ---------------------------------------------------------------------------------------------------------------


@figure("departure-drawing")
def departure_drawing():
    rng = np.random.default_rng(4)
    t = np.linspace(6, 22, 300)
    usual = 1 + 0.55 * np.exp(-((t - 8.2) ** 2) / 2) + 0.65 * np.exp(-((t - 16.8) ** 2) / 4)
    today = usual * (1 + 0.28 * np.exp(-((t - 16) ** 2) / 3) - 0.1 * np.exp(-((t - 8.5) ** 2) / 2))
    fig, ax = panels(1, w=8.5, h=3)
    buses = np.sort(rng.uniform(6.2, 21.8, 70))
    y = np.interp(buses, t, today) * np.exp(rng.normal(0, 0.1, 70))
    ax.plot(t, usual, color=MUTED, ls="--", label="the usual of this section at this hour"), ax.plot(t, today, color=MIDDLE, label="the road today"), ax.plot(buses, y, "o", ms=4.5, color=JAM, mec=PAPER, mew=0.6, label="single buses today")
    k = 187
    ax.annotate("", (t[k], usual[k]), (t[k], today[k]), arrowprops={"arrowstyle": "<->", "color": RED, "lw": 1.5}), ax.text(t[k] + 0.4, 1.2, "departure of the road", ha="center", color=RED, va="center", fontsize=8.5)
    i = int(np.argmax(np.where(buses > 18, y - np.interp(buses, t, today), 0)))
    ax.annotate("", (buses[i], np.interp(buses[i], t, today)), (buses[i], y[i]), arrowprops={"arrowstyle": "<->", "color": ORANGE, "lw": 1.5}), ax.text(buses[i], y[i] + 0.08, "luck of one bus", color=INK, va="bottom", ha="center", fontsize=8.5)
    named(ax, "Departure and luck on one section and one day", "hour of the day", "travel time on the section"), ax.set_yticks([]), ax.legend(loc="upper left", fontsize=8.5), ax.set_ylim(0.7, 2.6)
    return fig


@figure("pairs-drawing")
def pairs_drawing():
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.3))
    for ax, title, rows in ((axes[0], "Plain way: one average per day", False), (axes[1], "Our way: products of two different buses", True)):
        bare(ax), ax.set_title(title), ax.set_xlim(0, 6.2), ax.set_ylim(-0.35, 2.6)
        for d, y in (("Sunday", 1.7), ("Monday", 0.4)):
            ax.text(0, y, d, va="center", fontsize=8.5), ax.add_patch(Rectangle((1.1, y - 0.42), 4.9, 0.84, fc="#f3f4f6", ec="none"))
            xs = [1.6, 2.7, 3.8] if d == "Sunday" else [1.6, 2.7]
            for x in xs:
                ax.plot(x, y, "s", ms=13, color=MIDDLE if d == "Sunday" else ORANGE, mec=PAPER)
            if not rows:
                arrow(ax, (4.2 if d == "Sunday" else 3.1, y), (4.75, y), MUTED), ax.text(5.4, y, "average =\nday + some luck", ha="center", va="center", fontsize=8)
            elif d == "Sunday":
                for a, b in ((1.6, 2.7), (2.7, 3.8)):
                    ax.add_patch(FancyArrowPatch((a, y + 0.14), (b, y + 0.14), connectionstyle="arc3,rad=-0.5", arrowstyle="-", color=RED, lw=1.6, zorder=6))
                ax.text(4.2, y, "same day: share the day,\nnot the luck", va="center", fontsize=8.5, color=RED)
        if rows:
            ax.add_patch(FancyArrowPatch((1.6, 1.52), (2.7, 0.6), arrowstyle="-", color=INK, lw=1.6, zorder=6)), ax.text(3.2, 0.4, "different days: share\nneither", va="center", fontsize=8.5)
    return fig


@figure("departure-size", "neighbours")
def departure_size(n):
    fig, (a, b) = panels(2, w=10, h=3.2)
    hours = [int(h) for h in n["size_by_hour"]]
    dots(a, hours, n["size_by_hour"].values(), JAM, "all of it"), dots(a, hours, n["local_size_by_hour"].values(), CLEAR, "without the part common to the whole city")
    named(a, "How much days differ, by hour", "hour of the day", "size of a departure (log)"), a.set_ylim(0), a.legend(), a.set_xticks(range(6, 24, 3))
    for p, (row, c) in enumerate(zip(n["size_by_period_state"], PERIOD_COLORS)):
        dots(b, np.arange(5) + (p - 2) * 0.07, row, c, ["06–07", "07–10", "10–14", "14–19", "19–23"][p], lw=1.2)
    named(b, "By usual congestion, in different hours", "usual congestion", "size of a departure (log)"), b.set_ylim(0), b.set_xticks(range(5), USUAL), b.legend(title="hours", ncols=2)
    return fig


@figure("scarcity", "neighbours")
def scarcity(n):
    fig, (a, b) = panels(2, w=9, h=3)
    x = [r["buses"] for r in n["scarcity"]]
    for ax, plain, ours, title in ((a, "plain_size", "size", ("Size of departures", "size (log)")), (b, "plain_link", "link", ("Link of neighbours", "link (correlation)"))):
        ax.plot(x, [r[plain] for r in n["scarcity"]], "o--", color=ORANGE, mec=PAPER, label="plain, from averages of each day"), dots(ax, x, [r[ours] for r in n["scarcity"]], JAM, "from products of different buses")
        ax.set_xscale("log"), ax.set_xticks(x, [f"{v:.0f}" if v > 5 else f"{v:.1f}" for v in x]), ax.minorticks_off(), ax.invert_xaxis(), ax.set_ylim(0), named(ax, title[0], "buses per half hour that were kept", title[1])
    a.legend()
    return fig


@figure("lasting", "neighbours")
def lasting(n):
    fig, ax = panels(1, w=6.4, h=3)
    x = [r["minutes"] / 60 for r in n["lasting"]]
    for k, c, name in (("clear", CLEAR, "usually clear at both times"), ("congested", JAM, "usually congested at both times"), ("all", ORANGE, "all, also from one to the other")):
        dots(ax, x, [r[k] for r in n["lasting"]], c, name)
    ax.axhline(0, color=INK, lw=0.8), ax.set_ylim(-0.03), named(ax, "How long a departure lasts", "hours later, the same day", "correlation with the departure now"), ax.legend()
    return fig


# --- 4. links ---------------------------------------------------------------------------------------------------------------------


@figure("road-link", "foundations")
def road_link(f):
    use = [v for v in f["days"].values() if "road_link" in v]
    fig, ax = panels(1, w=7, h=3.2)
    for k, c, off in (("touching, downstream", JAM, -0.12), ("touching, upstream", MIDDLE, 0.0), ("over 8 km apart", GREY, 0.12)):
        v = np.array([u["road_link"][k][0] for u in use], float)
        for r in v:
            ax.plot(np.arange(4) + off, r, "o", ms=2.5, color=c, alpha=0.5, mew=0)
        ax.plot(np.arange(4) + off, np.nanmedian(v, 0), "o-", color=c, mec=PAPER, ms=7, label={"touching, downstream": "the next stretch", "touching, upstream": "the stretch before", "over 8 km apart": "a stretch over 8 km away"}[k])
    ax.axhline(0, color=INK, lw=0.8), ax.set_xticks(range(4), ["under 1.1", "1.1–1.3", "1.3–1.6", "over 1.6"]), named(ax, "How much of one stretch's slowness another shows (dots: days)", "congestion on the one stretch (÷ its evening level)", "share shown by the other (slope)"), ax.legend()
    return fig


@figure("same-bus", "foundations")
def same_bus(f):
    v = np.array([u["same_bus"]["estimate"] for u in f["days"].values() if "same_bus" in u], float)
    fig, ax = panels(1, w=7, h=3)
    for i in range(9):
        ax.plot(np.full(len(v), i) + np.linspace(-0.15, 0.15, len(v)), v[:, i], "o", ms=3, color=BLUES[1], mew=0), ax.plot([i - 0.28, i + 0.28], [np.nanmedian(v[:, i])] * 2, color=JAM, lw=2.5)
    s = ["clear", "usual", "slow"]
    ax.axhline(0, color=INK, lw=0.8), ax.set_xticks(range(9), [f"{a}→\n{b}" for a in s for b in s], fontsize=8), named(ax, "Does a slow bus stay slow? (dots: days, bar: middle day)", "state of the first → of the second stretch", "correlation of the bus's luck"), ax.grid(axis="x", visible=False)
    return fig


@figure("link-by-congestion", "neighbours")
def link_by_congestion(n):
    fig, (a, b) = panels(2, w=10, h=3.3, sharey=True)
    x = np.arange(5)
    dots(a, x, n["close_link_by_state"], JAM, "neighbours, 250–450 m"), dots(a, x, n["far_by_state"], GREY, "over 8 km apart")
    made = n["check"][1]["by_state"]
    dots(a, x, made, ORANGE, f"made-up data with a fixed link of {n['check'][1]['truth']}", ls=":")
    named(a, "Link of neighbours by congestion", "usual congestion of both sections", "link (correlation of departures)"), a.set_xticks(x, USUAL), a.axhline(0, color=INK, lw=0.8), a.legend(fontsize=8.5)
    for p, (row, c) in enumerate(zip(n["link_by_period_state"], PERIOD_COLORS)):
        dots(b, x + (p - 2) * 0.07, row, c, ["06–07", "07–10", "10–14", "14–19", "19–23"][p], lw=1.2)
    named(b, "The same, in different hours", "usual congestion of both sections", "link (correlation of departures)"), b.set_xticks(x, USUAL), b.legend(title="hours", ncols=3, fontsize=8.5)
    return fig


@figure("same-pairs", "neighbours")
def same_pairs(n):
    fig, (a, b) = plt.subplots(1, 2, figsize=(10, 3.2), gridspec_kw={"width_ratios": [1, 1.6]})
    for y, (k, name) in enumerate((("same_pairs", "the same pairs,\nin different hours"), ("same_hours", "the same hours,\ndifferent pairs"))):
        u, v = n[k]["clear"], n[k]["congested"]
        a.plot([u[0], v[0]], [y, y], color=GREY, lw=2, zorder=1)
        for q, c, t in ((u, CLEAR, "clear"), (v, JAM, "congested")):
            a.errorbar(q[0], y, xerr=q[1], color=c, marker="o", ms=9, mec=PAPER), a.text(q[0], y + 0.14, f"{q[0]:.2f}", ha="center", fontsize=8, va="bottom")
            if y == 0:
                a.text(q[0], y - 0.14, t, ha="center", fontsize=8, va="top", color=MUTED)
    a.set_yticks([0, 1], ["the pairs", "the hours"]), a.set_ylim(-0.6, 1.6), a.set_xlim(0, 0.65), named(a, "Link of neighbours, with one thing fixed", "link (correlation of departures)", "what is held fixed"), a.grid(axis="y", visible=False)
    h = [int(k) for k in n["link_by_hour"]]
    dots(b, h, n["link_by_hour"].values(), JAM, "measured"), b.plot(h, list(n["link_by_hour_predicted"].values()), "o--", color=ORANGE, mec=PAPER, label="foretold from congestion alone, the hour unused")
    b.set_ylim(0), named(b, "Link of neighbours by hour", "hour of the day", "link (correlation of departures)"), b.legend(), b.set_xticks(range(6, 24, 3))
    return fig


@figure("reach", "neighbours")
def reach(n):
    fig, (a, b) = panels(2, w=10, h=3.2, sharey=True)
    x = [r["road_m"] / 1000 for r in n["along"]]
    dots(a, x, [r["local"] for r in n["along"]], ORANGE, "all"), dots(a, x, [r["clear"] for r in n["along"]], CLEAR, "usually clear"), dots(a, x, [r["congested"] for r in n["along"]], JAM, "usually congested")
    named(a, "Two sections of one line", "km of road between their middles", "link (correlation of departures)"), a.axhline(0, color=INK, lw=0.8), a.legend()
    y = [np.sqrt(max(r["low"], 100) * r["high"]) / 1000 for r in n["rings"]]
    dots(b, y, [r["raw"] for r in n["rings"]], GREY, "with the part common to the whole city"), dots(b, y, [r["local"] for r in n["rings"]], JAM, "without it")
    named(b, "Two sections with no common line", "km between them, in a straight line", "link (correlation of departures)"), b.set_xscale("log"), b.set_xticks([0.2, 0.5, 1, 2, 5, 10], ["0.2", "0.5", "1", "2", "5", "10"]), b.minorticks_off(), b.axhline(0, color=INK, lw=0.8), b.legend()
    return fig


@figure("direction", "neighbours")
def direction(n):
    fig, ax = panels(1, w=6.6, h=3)
    rows = n["direction"]
    x = np.arange(len(rows))
    dots(ax, x - 0.08, [r["ahead_first"] for r in rows], MIDDLE, "the section ahead first, then the one behind", ls=""), dots(ax, x + 0.08, [r["behind_first"] for r in rows], ORANGE, "the section behind first, then the one ahead", ls="")
    ax.set_xticks(x, [f"{r['steps']} apart,\n{r['minutes']} min" for r in rows]), ax.axhline(0, color=INK, lw=0.8), named(ax, "Which of two sections is slow first?", "sections apart, and time between the two looks", "link (correlation of departures)"), ax.legend()
    return fig


@figure("on-the-day", "neighbours")
def on_the_day(n):
    fig, (a, b) = panels(2, w=10, h=3.4)
    kinds = (("usually clear", CLEAR), ("in between", MIDDLE), ("usually congested", JAM))
    for name, c in kinds:
        v = n["on_the_day"][f"neighbours, {name}"]["bins"]
        dots(a, [q["own"][0] for q in v if q], [q["other"] for q in v if q], c, name)
        f = n["on_the_day"][f"over 8 km apart, {name}"]["bins"]
        dots(b, [q["own"][0] for q in f if q], [q["other"] for q in f if q], c, name)
    for ax, t in ((a, "The neighbour of the section"), (b, "A section over 8 km away")):
        ax.axhline(0, color=INK, lw=0.8), ax.axvline(0, color=INK, lw=0.8), named(ax, t, "departure of a section (log)", "departure of the other section (log)"), ax.set_ylim(-0.14, 0.27)
    a.legend()
    return fig


# --- 5. queues --------------------------------------------------------------------------------------------------------------------


@figure("queue-drawing")
def queue_drawing():
    fig, (a, b) = plt.subplots(1, 2, figsize=(10, 3), gridspec_kw={"width_ratios": [1.7, 1]})
    bare(a), a.set_xlim(-0.5, 6.6), a.set_ylim(-0.9, 2.5), a.set_title("A queue that grows past one section")
    for y, n, t in ((1.6, 6, "Short queue: it fits in the section ahead. The section behind is free."), (0, 15, "Long queue: it reaches the section behind, and from here both slow down together.")):
        a.plot([0, 6], [y, y], color=GRID, lw=16, solid_capstyle="butt", zorder=1)
        for k in range(n):
            a.add_patch(Rectangle((5.72 - 0.26 * k, y - 0.09), 0.18, 0.18, color=RED if k else JAM, zorder=3))
        for x, s in ((0, ""), (3, ""), (6, "")):
            stop(a, x, y)
        a.text(0, y + 0.42, t, fontsize=8)
    a.text(1.5, -0.45, "section behind", ha="center", fontsize=8, color=MUTED), a.text(4.5, -0.45, "section ahead", ha="center", fontsize=8, color=MUTED), arrow(a, (6.15, -0.45), (6.55, -0.45), MUTED), a.text(6.1, -0.45, "driving", ha="right", va="center", fontsize=8, color=MUTED)
    x = np.linspace(1, 3, 100)
    b.plot(x, 1 + 0.75 * np.maximum(0, x - 1.9) ** 1.25, color=RED, label="with a queue that spills back"), b.plot(x, 1 + 0.25 * (x - 1), color=MIDDLE, ls="--", label="straight")
    named(b, "The trace it leaves", "section ahead ÷ free road", "section behind ÷ free road"), b.legend(fontsize=8.5), b.set_ylim(0.9, 2)
    return fig


@figure("bends-count", "bends")
def bends_count(r):
    fig, ax = panels(1, w=8.6, h=3.1)
    rows = [("plain_behind", "the section behind"), ("plain_ahead", "the section ahead"), ("plain_far", "a section over 8 km away"), ("departures_behind", "the section behind,\nusual of the hour taken off"), ("departures_ahead", "the section ahead,\nusual of the hour taken off")]
    y = np.arange(len(rows))
    ax.barh(y - 0.18, [r[k]["queues"] for k, _ in rows], height=0.34, color=JAM, label="found"), ax.barh(y + 0.18, [r[k]["queues_by_luck"] for k, _ in rows], height=0.34, color=GREY, label="in made-up straight data: luck alone")
    for i, (k, _) in enumerate(rows):
        ax.text(r[k]["queues"] + 1, i - 0.18, r[k]["queues"], va="center", fontsize=8), ax.text(r[k]["queues_by_luck"] + 1, i + 0.18, r[k]["queues_by_luck"], va="center", fontsize=8, color=MUTED)
    ax.set_yticks(y, [n for _, n in rows]), ax.invert_yaxis(), ax.legend(loc="lower right"), ax.grid(axis="y", visible=False), named(ax, "Pairs of sections that look like a queue", f"pairs (of {r['plain_behind']['pairs']:,} behind, {r['plain_ahead']['pairs']:,} ahead, {r['plain_far']['pairs']:,} far)", "where the second section is")
    return fig


def _short(name, most=17):
    """The street before the crossing, cut where it is still too long."""
    name = name.split("/")[0].strip() if len(name) > most else name
    return name if len(name) <= most else name[: most - 1] + "…"


def _examples(rows, title):
    fig, axes = plt.subplots(2, 3, figsize=(10.5, 6.4))
    for ax in axes.flat[len(rows) :]:
        ax.axis("off")
    for ax, e in zip(axes.flat, rows):
        h = np.array(e["histogram"]).T
        ax.imshow(np.sqrt(h), origin="lower", extent=(*e["x"], *e["y"]), aspect="auto", cmap=DEPTH, interpolation="nearest")
        ax.plot(*e["curve"], color=RED, lw=2), ax.plot(*e["points"], "o", ms=5, color=INK, mec=PAPER, mew=0.8)
        ax.set_xlim(*e["x"]), ax.set_ylim(*e["y"]), ax.grid(visible=False)
        ax.set_title(" – ".join(_short(e["stops"][k]) for k in (0, 1, 3)), fontsize=8.5, loc="center", fontweight="normal"), ax.text(0.97, 0.95, f"slope {e['slope_clear']:+.2f} → {e['slope_slow']:+.2f}", transform=ax.transAxes, ha="right", va="top", fontsize=8.5, bbox={"fc": PAPER, "ec": "none", "alpha": 0.85, "pad": 1.5})
    fig.supxlabel("time on the section ahead ÷ time on a free road", fontsize=8.5), fig.supylabel("time on the section behind ÷ time on a free road", fontsize=8.5), fig.suptitle(f"{title}.  Shade: buses.  Red: fit.  Black: averages of half hours", fontsize=10, fontweight="bold")
    return fig


@figure("queue-examples", "bends")
def queue_examples(r):
    return _examples(r["examples"]["queue"], "Pairs that look like a queue")


@figure("straight-examples", "bends")
def straight_examples(r):
    return _examples(r["examples"]["straight"], "Pairs with a link that is straight")


@figure("flatter-examples", "bends")
def flatter_examples(r):
    return _examples(r["examples"]["flatter"], "Pairs whose slope at least halves")


# --- 6. roads that meet -----------------------------------------------------------------------------------------------------------

KIND_NAMES = {"the same line": "the same line", "follows": "follows, no common line", "ends together": "end together", "starts together": "start together", "crosses": "cross", "other side": "other side of the street", "partly one road": "partly the same road", "near": "near, do not touch"}


@figure("kinds-drawing", "roads_that_meet")
def kinds_drawing(m):
    fig, axes = plt.subplots(2, 4, figsize=(10, 5))
    for ax, (k, (p, q)) in zip(axes.flat, m["drawings"].items()):
        for road, c, w in ((p, MIDDLE, 3.4), (q, ORANGE, 2)):
            road = np.array(road)
            ax.plot(road[:, 0], road[:, 1], color=c, lw=w, solid_capstyle="round"), ax.plot(*road[0], "o", ms=7, mfc=PAPER, mec=c, mew=1.8, zorder=5)
            away = np.hypot(*(road - road[-1]).T)
            back = road[np.flatnonzero(away >= min(60, away.max() / 2))[-1]]  # the direction of the last 60 m, not of the last step of the grid
            ax.annotate("", road[-1] + (road[-1] - back) / np.hypot(*(road[-1] - back)) * 25, road[-1], arrowprops={"arrowstyle": "-|>", "color": c, "lw": 0, "mutation_scale": 18, "shrinkA": 0, "shrinkB": 0})
        both = np.vstack([p, q])
        mid, half = (both.max(0) + both.min(0)) / 2, max(np.ptp(both, axis=0)) / 2 + 60
        ax.set_xlim(mid[0] - half, mid[0] + half), ax.set_ylim(mid[1] - half, mid[1] + half), ax.set_aspect("equal"), ax.axis("off"), ax.set_title(KIND_NAMES[k], loc="center", y=1.0, fontsize=10)
        ax.plot([mid[0] - half * 0.9, mid[0] - half * 0.9 + 100], [mid[1] - half * 0.95] * 2, color=INK, lw=1.5), ax.text(mid[0] - half * 0.9 + 115, mid[1] - half * 0.95, "100 m", fontsize=8, va="center")
    return fig


@figure("meet", "roads_that_meet")
def meet(m):
    fig, (a, b) = plt.subplots(1, 2, figsize=(10.5, 3.6), gridspec_kw={"width_ratios": [1.5, 1]})
    kinds = list(KIND_NAMES)
    for y, k in enumerate(kinds):
        r = m["kinds"][k]
        for key, c, s in (("fixed_clear", CLEAR, 6), ("fixed", ORANGE, 8), ("fixed_congested", JAM, 6)):
            if r[key]:
                a.errorbar(r[key][0], y, xerr=r[key][1], color=c, marker="o", ms=s, mec=PAPER, ls="", label={"fixed_clear": "usually clear", "fixed": "all", "fixed_congested": "usually congested"}[key] if y == 0 else None)
    a.axvline(0, color=INK, lw=0.8), a.set_yticks(range(len(kinds)), [KIND_NAMES[k] for k in kinds]), a.invert_yaxis(), named(a, "Link of two sections 200–400 m apart", "link (correlation of departures)", "how their roads meet"), a.legend(loc="upper left", bbox_to_anchor=(0.66, 0.7))
    rows = m["in_common"]
    x = np.arange(len(rows))
    for i, c, name in ((1, CLEAR, "usually clear"), (0, ORANGE, "all"), (2, JAM, "usually congested")):
        dots(b, x + (i - 1) * 0.06, [r["link"][i] for r in rows], c, name)
    b.set_xticks(x, [f"{100 * r['low']:.0f}–{100 * min(r['high'], 1):.0f}" for r in rows]), b.set_ylim(0), named(b, "Neighbours on a line", "share of the buses that drive both (%)", "link (correlation of departures)")
    return fig


@figure("meet-queues", "roads_that_meet")
def meet_queues(m):
    fig, ax = panels(1, w=8.2, h=4.4)
    rows = list(m["bends"].items())
    share = lambda r, k: 1000 * r[k] / r["pairs"]
    y = np.arange(len(rows))
    ax.barh(y - 0.18, [share(r, "queues") for _, r in rows], height=0.34, color=JAM, label="found"), ax.barh(y + 0.18, [share(r, "queues_by_luck") for _, r in rows], height=0.34, color=GREY, label="by luck alone")
    for i, (_, r) in enumerate(rows):
        ax.text(share(r, "queues") + 0.3, i - 0.18, f"{r['queues']} of {r['pairs']:,}", va="center", fontsize=8.5), ax.text(share(r, "queues_by_luck") + 0.3, i + 0.18, r["queues_by_luck"], va="center", fontsize=8.5, color=MUTED)
    ax.set_yticks(y, [KIND_NAMES.get(k, k) for k, _ in rows]), ax.invert_yaxis(), named(ax, "Pairs of sections that look like a queue", "queues per thousand pairs (written: number of pairs)", "how the roads meet"), ax.legend(loc="lower right"), ax.grid(axis="y", visible=False)
    return fig


@figure("meet-examples", "roads_that_meet")
def meet_examples(m):
    return _examples(m["examples"], "No common line, looks like a queue")


# --- 7. how uncertain the next bus is -------------------------------------------------------------------------------------------

WHERE = [("usually clear (under 1.25)", CLEAR), ("in between", MIDDLE), ("usually congested (over 1.5)", JAM)]


@figure("ahead", "spread_ahead")
def ahead(s):
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.5), sharey=True)
    for ax, (where, c) in zip(axes, WHERE):
        rows = [r for r in s["rows"] if r["when"] == "the next half hour" and r["where"] == where]
        x = np.arange(len(rows))
        q = np.array([r["quantiles"] for r in rows])
        ax.fill_between(x, q[:, 0], q[:, 2], color=c, alpha=0.3, lw=0, label="10% to 90%"), ax.plot(x, q[:, 1], "o-", color=c, mec=PAPER, label="middle"), ax.plot(x, q[:, 3], "--", color=RED, lw=1.4, label="95%")
        ax.set_xticks(x, [r["seen"].replace(" to ", "…") for r in rows], rotation=45, ha="right", fontsize=8), ax.axhline(0, color=INK, lw=0.8), named(ax, where[0].upper() + where[1:], "departure the last buses showed (log)", "the next buses, against the usual (log)")
    axes[0].legend()
    return fig


@figure("ahead-limit", "spread_ahead")
def ahead_limit(s):
    fig, (a, b) = panels(2, w=10, h=3.4)
    for where, c in WHERE:
        rows = [r for r in s["rows"] if r["when"] == "the next half hour" and r["where"] == where]
        x = np.arange(len(rows))
        a.plot(x, [100 * r["over"] for r in rows], "o-", color=c, mec=PAPER, label=where), b.plot(x, [r["against_own"] for r in rows], "o-", color=c, mec=PAPER)
    a.axhline(5, color=RED, lw=1.2, ls="--"), a.text(3.5, 5.3, "promised: 5%", color=RED, fontsize=8.5, va="bottom", ha="center"), b.axhline(1, color=RED, lw=1.2, ls="--")
    a.set_ylim(0), named(a, "Buses beyond a 95% limit of fixed width", "departure the last buses showed (log)", "% of the next buses"), named(b, "True width of the range", "departure the last buses showed (log)", "width ÷ the usual width"), a.legend(title="the road is")
    for ax in (a, b):
        ax.set_xticks(x, [r["seen"].replace(" to ", "…") for r in rows], rotation=45, ha="right", fontsize=8)
    return fig


@figure("luck", "luck")
def luck(r):
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.5))
    a, b, c = axes
    names = list(r["now"])
    x = np.arange(len(names))
    a.plot(x, [r["now"][k]["times_free"] for k in names], "o-", color=ORANGE, mec=PAPER, label="÷ time on the free road"), a.plot(x, [r["now"][k]["log"] for k in names], "o-", color=JAM, mec=PAPER, label="share of its travel time (log)")
    a.set_ylim(0), a.set_xticks(x, names, rotation=45, ha="right", fontsize=8), named(a, "Luck of one bus", "congestion now", "spread between buses"), a.legend()
    for (w, color), k in zip(WHERE, ("usually clear", "in between", "usually congested")):
        rows = r[k]
        dots(b, range(len(rows)), [[v["own"], v["own_error"]] for v in rows.values()], color, k)
    b.axhline(1, color=INK, lw=0.8, ls=":"), b.set_xticks(range(len(rows)), rows, rotation=45, ha="right", fontsize=8), named(b, "Against the section's own luck", "departure now (log)", "spread ÷ usual spread"), b.legend(title="the road is")
    c.hist(np.clip(r["change"], 0.4, 2), np.linspace(0.4, 2, 41), color=CLEAR), c.axvline(1, color=INK, lw=0.9), c.axvline(np.median(r["change"]), color=RED, lw=1.6, label=f"middle: {np.median(r['change']):.2f}"), c.legend(), named(c, "Each section against itself", "luck when jammed ÷ when clear", "number of sections")
    return fig


# --- 8 and 9 ----------------------------------------------------------------------------------------------------------------------


@figure("cap", "neighbours", "neighbours_cap4", "bends", "bends_cap4")
def cap(n, n4, b, b4):
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.2), gridspec_kw={"width_ratios": [1, 1, 0.9]})
    for v, c, name in ((n, JAM, "15 times (now)"), (n4, ORANGE, "4 times (before)")):
        dots(axes[0], range(5), v["size_by_state"], c, name), dots(axes[1], range(5), v["close_link_by_state"], c, name)
    for ax, t in zip(axes, (("Size of departures", "size (log)"), ("Link of neighbours", "link (correlation)"))):
        ax.set_xticks(range(5), USUAL, rotation=30, ha="right"), ax.set_ylim(0), named(ax, t[0], "usual congestion", t[1])
    axes[0].legend(title="times over this many times\nthe middle are cut to it", fontsize=8.5, title_fontsize=8.5)
    keys = [("plain_behind", "behind"), ("plain_ahead", "ahead"), ("plain_far", "far")]
    for i, (v, c) in enumerate(((b, JAM), (b4, ORANGE))):
        axes[2].bar(np.arange(3) + (i - 0.5) * 0.36, [v[k]["queues"] for k, _ in keys], width=0.34, color=c)
    axes[2].set_xticks(range(3), [t for _, t in keys]), named(axes[2], "Pairs that look like a queue", "where the second section is", "pairs"), axes[2].grid(axis="x", visible=False)
    return fig


@figure("estimate-drawing")
def estimate_drawing():
    fig, ax = plt.subplots(figsize=(10, 3.3))
    bare(ax), ax.set_xlim(-0.1, 12.7), ax.set_ylim(-0.4, 4.1), ax.set_title("From the buses seen to the distribution of the next one")

    def box(x, y, w, h, text, c=PAPER, ink=INK):
        ax.add_patch(Rectangle((x, y), w, h, fc=c, ec=INK, lw=1.1, zorder=3)), ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=8.5, zorder=4, color=ink)

    box(0, 2.6, 2.5, 1.1, "buses that passed,\nbuses still on the way\n{t}"), box(3.6, 2.6, 2.5, 1.1, "the road now:\nmany possible states,\neach with a weight", CLEAR), box(7.2, 2.6, 2.5, 1.1, "the road when\nthe bus gets there", MIDDLE, PAPER), box(10.6, 2.6, 2, 1.1, "the bus:\np(t | …)", JAM, PAPER)
    for a, b in ((2.5, 3.6), (6.1, 7.2), (9.7, 10.6)):
        arrow(ax, (a, 3.15), (b, 3.15))
    for x, t, to in ((1.8, "how buses scatter\naround a state", 3.05), (5.2, "how states change:\nover time, and from\nneighbours", 6.65), (9, "how buses scatter\naround a state", 10.15)):
        box(x, 0.2, 2.5, 1.2, t, "#f3f4f6"), arrow(ax, (x + 1.25, 1.4), (to, 3.05), MUTED, 1)
    ax.text(6.3, -0.25, "learned from past days, θ", ha="center", fontsize=8.5, color=MUTED)
    return fig

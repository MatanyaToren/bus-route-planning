"""The conclusions of the journal, each with the condition that makes it true, and the numbers that are worked out from several results.

CONCLUSIONS: name -> (what it says, the condition in words, the condition itself). Conditions read the saved results only.
When days are added and everything runs again, a conclusion whose condition fails is shown as not holding.
"""

from datetime import date

import numpy as np

NAME = {"clear": "under 1.1", "heavy": "1.8–2.5", "jam": "over 2.5"}
STATES = ["under 1.1", "1.1–1.25", "1.25–1.5", "1.5–1.8", "over 1.8"]
DAYTIME = ["07–10", "10–14", "14–19"]


def R(results, name):
    return results[name]["result"]


def used_days(r):
    return [v for v in R(r, "foundations")["days"].values() if "spread" in v]


def over_days(r, get):
    return np.nanmedian(np.array([get(v) for v in used_days(r)], float), 0)


def several_lines(r, kind):
    """The share of sections, or of bus passages, with two lines or more."""
    return float(np.mean([1 - dict(zip(v["shared"]["lines"]["lines"], v["shared"]["lines"][kind])).get(1, 0) / sum(v["shared"]["lines"][kind]) for v in used_days(r)]))


def _stops(r):
    """Every stop fitted by itself, at gaps of about two minutes (almost no stop has enough cases at one minute)."""
    return R(r, "stop_error")["stops"]["2 min"]


def hidden_error(r, part, key="middle"):
    return over_days(r, lambda v: [h[key] for h in v["hidden"] if h["part"] == part][0])


def middle_by_both(r, state, periods=DAYTIME):
    """The middle bus at one congestion now, in different parts of the day (log, against a free road)."""
    return [r["one_section"]["result"]["shapes"]["by_both"][state][p]["quantiles"][2] for p in periods]


def same_way(r, level):
    """same_hour_or_level.py: how far a half hour at this level is from the other days' half hours at the same time of day, or at the same congestion."""
    return R(r, "same_hour_or_level")["by_level"][level]


def nearby(r, steps):
    """next_section.py: the section this many further along ("0": over 8 km away), by the level of the first one."""
    return R(r, "next_section")["steps"][steps]["levels"]


def width(r):
    """The range that holds 90% of the buses at each congestion now, in logs."""
    return {v["state"]: v["quantiles"][4] - v["quantiles"][0] for v in R(r, "one_section")["shapes"]["by_state"]}


def hour_range(r, periods=DAYTIME):
    return max(np.ptp(middle_by_both(r, s, periods)) for s in ("1.1–1.25", "1.25–1.5", "1.5–1.8"))


def by_level(r):
    """The fair check of families.py: half hours with the same congestion on their day taken together, any hour, 250 buses each way."""
    return list(R(r, "families_state_250")["1"]["by_state"].values())


def states(r):
    return list(R(r, "families")["1"]["by_state"].values())


def clear_and_jam(r, k=1, level=5):
    """The shape of the same stretches on a clear road and at a level of congestion (5: over 2.5), each compared with itself."""
    spread, skew = (np.array([v[:2] for v in R(r, "families")[str(k)][c] if v[2] == level]) for c in ("same_stretch", "same_stretch_skew"))
    return {"stretches": len(spread), "spread": np.median(spread, axis=0), "skew": np.median(skew, axis=0), "wider": np.mean(spread[:, 1] > spread[:, 0]), "more_fast": np.mean(skew[:, 1] < skew[:, 0])}


def within(r, unit, cell, key="r", i=2, kind="next"):
    """within_levels.py: the correlation (or slope) of two buses' deviations on a pair of sections, at a pair of classes, on the typical pair."""
    return R(r, "within_levels")[kind][unit][cell][key][i]


def ahead(r, part, key, way, i=2):
    """hour_or_before.py: on the typical section, a forecast's error (s) or share of the error above the floor, overall or after a class."""
    v = R(r, "hour_or_before")["all"] if part == "all" else R(r, "hour_or_before")["by_before"][part]
    return v[key][way][i]


def lim(r, part, way, key, i=2):
    """hour_or_before.py: a slow limit on the typical section, over all buses or after a class of the half hour before."""
    v = R(r, "hour_or_before")["all"] if part == "all" else R(r, "hour_or_before")["by_before"][part]
    return v["limits"][way][key][i]


def same_hour_ahead(r, kind="queues", step="jammed"):
    """bends.py: the section behind when the one ahead is jammed rather than slow (or slow rather than clear), at the same half hour of the day."""
    return R(r, "bends")["same_hour"][kind][step]


def off(v, family):
    """The largest error in the share of buses, on the typical section."""
    return v["families"][family]["off"][2]


def early(v, family, limit):
    return 1 - v["families"][family]["over"][limit]


def comes_back(v):
    """Whether the correlation comes back a cycle later: at 100-120 s against 50-60 and 160-170."""
    c, e = np.array(v["correlation"]), np.array(v["error"])
    back, gone = c[10:12].mean(), (c[5], c[16])
    return back > 0.05 and all(back - g > 5 * np.hypot(e[10:12].max(), e[i]) for g, i in zip(gone, (5, 16)))


def clearly(a, b, times=2):
    """a is larger than b by more than `times` standard errors."""
    return a[0] - b[0] > times * np.hypot(a[1], b[1])


def rises(pairs):
    return all(a[0] < b[0] for a, b in zip(pairs, pairs[1:]))


def lines_q(r, k, i=2, unit="seconds"):
    """How much lines differ on the typical section (i=2) or at the quartiles (1, 3); correlation of the two halves of the days."""
    v = R(r, "lines")
    return v["correlation"][i] if k == "correlation" else v[unit]["quantiles"][k][i]


def secs(r, k, *path):
    """A value from in_seconds.py, in seconds, for runs of k sections."""
    v = R(r, "in_seconds")[str(k)]["seconds"]
    for step in path:
        v = v[step]
    return v


def typical(r, k, part, i=2):
    """The share of one part of the variance on the typical section (i=2), or at the quartiles (1, 3)."""
    return secs(r, k, "quantiles", part)[i]


def slope(r, k, i=2):
    return secs(r, k, "slopes", "quantiles")[i]


def setting(r, name):
    return r["in_seconds"]["made"]["settings"][name]


def gains(r, family, k="1"):
    return [v["families"][family]["gain"] for v in R(r, "families")[k]["by_state"].values()]


def again(r, key):
    rows = R(r, "bends")[key]["again"]
    return sum(v["again"] for v in rows) / sum(v["found"] for v in rows), np.mean([v["all_over_2"] / v["all"] for v in rows])


def pred(r, step, i=2, what="share"):
    """The forecast of one bus (predict.py): the share of a section's variance a step removes, on the typical section (i=2) or a quantile."""
    return R(r, "predict")[what][step][i]


def pred_level(r, level, step, i=2):
    return R(r, "predict")["levels"][level]["share"][step][i]


def at_level(r):
    """by_congestion.py: the same sections at the four levels under 1.8, each half hour's level set by other buses than those measured."""
    return R(r, "by_congestion")["1_split"]["same_set"]


def tail(r, k, level, key, i=2):
    """tails.py: how far a tail lies from the median, in seconds, at one level (on the typical section, or a quantile over sections)."""
    return R(r, "tails")[str(k)]["tails"][level][key][i]


def limit(r, k, level, step, key="late", i=2):
    return R(r, "tails")[str(k)]["limits"][level][step][key][i]


def differs(r, k, what, level, key, i=2):
    return R(r, "tails")[str(k)]["differs"][what][level][key][i]


def ridge_q95(r, example, feature):
    """The 95% limits of the groups in one ridge plot, lowest and highest."""
    v = [g["quantiles"][2] for g in R(r, "ridges")["examples"][example][feature]]
    return min(v), max(v)


def usable(r, what, level, key, i=2) -> float:
    """real_or_usable.py: a measure of lines or half hours at one level, on the typical section (or a share of sections)."""
    v = R(r, "real_or_usable")[what][level][key]
    return float(v) if isinstance(v, (int, float)) else float(v[i])


def arrival(r, key, i=2):
    return R(r, "arrivals")[key]["quantiles"][i]


def _bus(r, k):
    """What makes buses differ, for stretches of k sections (bus_differences.py)."""
    return R(r, "bus_differences")["runs"][str(k)]


CONCLUSIONS = {
    "stop_times": ("For a bus that drives past, nine out of ten stop times are less than about 20 seconds off", "with reports 45–75 s apart, nine in ten estimates are less than 25 s off", lambda r: hidden_error(r, 1, "nine") < 25),
    "arrival_fixed": ("Buses first seen standing at a stop no longer look slower on the section before it", "on the typical section, they take over 5 s longer than other buses of the same half hour and day with the old times, and less than 2 s more or less with the new ones",
        lambda r: arrival(r, "end_there_old") > 5 and abs(arrival(r, "end_there_new")) < 2),
    "arrival_scatter": ("The corrected stop times are right on average, but make single buses look more different, most where reports are far apart", "the spread between buses of a half hour is larger than with the old times on over two thirds of the sections; on the typical section by over 3%, and by over 10% where reports come over 120 s apart, where standing buses take less than 5 s more or less than the others",
        lambda r: (v := R(r, "arrivals")["scatter"])["all"]["share_larger"] > 2 / 3 and v["all"]["ratio"][2] > 1.03 and v["over 120 s"]["ratio"][2] > 1.1 and abs(R(r, "arrivals")["by_gap"]["over 120 s"]["new"]["quantiles"][2]) < 5),
    "stop_error_normal": ("At nearly every stop, a truncated normal describes where in the gap a bus really arrived almost as well as anything we tried", "on held-out days, stop by stop: at nine stops in ten it beats 'anywhere in the gap' by over 0.3 per case, and no other family beats it by over 0.05 per case",
        lambda r: _stops(r)["gain"]["truncated normal"][0] > 0.3 and max(v[4] for v in _stops(r)["vs_normal"].values()) < 0.05),
    "stop_error_stops": ("How early buses really arrive, compared with constant speed, is different from stop to stop", "the real spread between stops is over twice the one from chance, measured with two halves of the days",
        lambda r: _stops(r)["differ"]["shift_s"]["real_sd"] > 2 * _stops(r)["differ"]["shift_s"]["chance_sd"]),
    "stop_error_standing": ("Where buses are more often caught standing, they really arrived earlier than constant speed says", "rank correlation over stops above 0.3", lambda r: _stops(r)["differ"]["shift_s"]["with_standing"] > 0.3),
    "waited_late": ("A bus that waited between two reports gets a stop time that is often too late", "with the report at the stop hidden, constant speed puts the arrival after the moment the bus was already standing there in over 25% of cases, while a bus rolling past is timed within 10 s at the median",
        lambda r: R(r, "stop_bounds")["test"]["standing"]["interp"]["late_share"] > 0.25 and abs(R(r, "stop_bounds")["test"]["moving"]["interp"]["error"][2]) < 10),
    "shared_stop_error": ("Errors in our stop times spread a bus's delay over two sections when its reports come about a minute apart, and make it look slow on one and fast on the next when they come two minutes apart or more",
        "with 55–70 s between reports, a bus's delay goes along with the next section over 1.2 times as much as with the one after it; with 100–150 s and with more, clearly less than with the one after it, and clearly below 0",
        lambda r: (v := R(r, "one_section")["timing"]["shared_stop"]) and v["next"][3][0] > 1.2 * v["one_apart"][3][0] and all(clearly(v["one_apart"][i], v["next"][i]) and clearly([0, 0], v["next"][i]) for i in (5, 6))),
    "shared": ("Most sections, and nearly all buses, are on roads that several lines share", "over half of the sections and over 85% of the buses are on sections with two lines or more", lambda r: several_lines(r, "sections") > 0.5 and several_lines(r, "buses") > 0.85),
    "line": ("Some lines really are slower or faster than others on the same section at the same time of day", "on the typical section, the two halves of the days agree with a correlation over 0.3, and lines differ by at least 3 seconds at the same half hour",
        lambda r: lines_q(r, "correlation") > 0.3 and lines_q(r, "hour") > 3),
    "line_hour": ("How a line differs depends on the time of day", "on the typical section, what the half hour adds to a line's average over the day is at least 0.8 times that average, and the difference at the same half hour is over 1.25 times the day's average",
        lambda r: lines_q(r, "part") >= 0.8 * lines_q(r, "day") and lines_q(r, "hour") > 1.25 * lines_q(r, "day")),
    "usual_beats_before": ("In advance, the usual time of the half hour tells more about a bus than the half hour before it, unless that was jammed", "each section by itself, on days not learnt from: the usual time removes more of the error above the floor than the half hour before on over 70% of the sections; after a jammed half hour, the half hour before does better on over 55% of them",
        lambda r: (v := R(r, "hour_or_before"))["all"]["before_beats_usual"] < 0.3 and v["by_before"]["jammed"]["before_beats_usual"] > 0.55),
    "both_best": ("Knowing both is best, except after a clear half hour", "on the typical section, knowing both removes more of the error above the floor than either one alone, over all buses and after a slow or jammed half hour",
        lambda r: (v := R(r, "hour_or_before"))["all"]["share"]["both"][2] > max(v["all"]["share"]["usual"][2], v["all"]["share"]["half hour before"][2]) and all(v["by_before"][c]["share"]["both"][2] > max(v["by_before"][c]["share"]["usual"][2], v["by_before"][c]["share"]["half hour before"][2]) for c in ("slow", "jammed"))),
    "width_congestion": ("Relative to their travel time, the buses of a class of congestion are about equally spread up to about 1.5, and more and more beyond that (the road differing within a class, see 7.3)", "the range that holds 90% of the buses (in logs) varies by less than 10% for a congestion of 1 to 1.5, grows with every class above that, and is over 1.3 times as wide above 2.5 as at 1.25 to 1.5",
        lambda r: (w := width(r)) and max(w[s] for s in ("1–1.1", "1.1–1.25", "1.25–1.5")) / min(w[s] for s in ("1–1.1", "1.1–1.25", "1.25–1.5")) < 1.1 and w["1.25–1.5"] < w["1.5–1.8"] < w["1.8–2.5"] < w["over 2.5"] and w["over 2.5"] > 1.3 * w["1.25–1.5"]),
    "family": (
        "Two lognormals mixed together describe the travel times about as well as anything could, at every level of congestion, in the middle and at both ends",
        "on one section and on three, at every level, their largest error is at most 0.5 points above that of a smoothed histogram of the other days; and on one section, where the fastest and slowest 1% and 5% begin is typically at most 1.5 times (and 3 s) as far off as the fitting days' own",
        lambda r: all(off(v, "two lognormals") < off(v, "no family (smoothed)") + 0.005 for k in ("1", "3") for v in R(r, "families")[k]["by_state"].values())
        and all(v["families"]["two lognormals"]["seconds_off"][1][q] <= max(1.5 * v["raw_off"][1][q], v["raw_off"][1][q] + 3) for v in states(r) for q in (0, 1, 3, 4)),
    ),
    "family_one_slow": ("In a jam, one lognormal puts the slow end clearly too early or too late", "on one section, at 1.8 to 2.5 and over 2.5, where the slowest 5% begin is typically at least twice as far off as the fitting days' own",
        lambda r: all((v := R(r, "families")["1"]["by_state"][n])["families"]["lognormal"]["seconds_off"][1][3] > 2 * v["raw_off"][1][3] for n in ("1.8–2.5", "over 2.5"))),
    "family_one": ("A single lognormal is a rough description", "on one section, at every level of congestion, its largest error is over 0.8 points above that of two lognormals", lambda r: all(off(v, "lognormal") > off(v, "two lognormals") + 0.008 for v in states(r))),
    "family_early": ("In a heavy jam, more buses are early than a single lognormal says", "above a congestion of 2.5, over 1.8% of the buses are faster than its limit for the fastest 1%; with two lognormals under 1.5%",
        lambda r: early(states(r)[-1], "lognormal", 6) > 0.018 and early(states(r)[-1], "two lognormals", 6) < 0.015),
    "family_normal": ("The normal distribution makes very slow buses look rarer than they are", "at every level of congestion, over 2% of the buses on one section are slower than its limit for the slowest 1%", lambda r: all(v["families"]["normal"]["over"][4] > 0.02 for v in states(r))),
    "groups": ("On many sections the shape that one lognormal can't follow is really there, not made by our stop times", "without using our stop times, two lognormals are clearly better in over 30% of the cases, against under 5% for simulated buses with one lognormal", lambda r: R(r, "two_groups")["intervals"]["better"] > 0.3 and R(r, "two_groups")["made_up"]["better"] < 0.05),
    "groups_not_lines": ("The shape is not simply different lines", "two lognormals are clearly better in single lines at least 0.7 times as often as in as many buses of all lines", lambda r: R(r, "two_groups")["line"]["better"] > 0.7 * R(r, "two_groups")["as_many"]["better"]),
    "groups_grow": ("How often two lognormals win grows with the number of buses, but how often they win clearly doesn't", "on a clear road, two lognormals are better by over two standard errors at least twice as often with all buses as with 250, while the share where the gain is large enough to see differs by under 5 points",
        lambda r: (a := R(r, "families")["1"]["by_state"]["under 1.1"])["two_better"] > 2 * (b := R(r, "families_state_250")["1"]["by_state"]["under 1.1"])["two_better"] and abs(a["two_groups"] - b["two_groups"]) < 0.05),
    "groups_not_jams": ("At the same congestion, the shape doesn't come from a road that is jammed one moment and clear the next", "a bus that comes up to 10 minutes after a slow one of its line is less than 20 points more likely to be slow than after a quick one, and under a congestion of 1.1 two lognormals are clearly better in over 30% of the cases",
        lambda r: (v := R(r, "two_groups")["same_luck"])["after_slow"] - v["after_quick"] < 0.2 and R(r, "two_groups")["by_state"]["under 1.1"]["intervals"] > 0.3),
    "lights": ("Where a bus falls in the traffic-light cycle is part of why it's slower or faster than the next", "the correlation between two buses 100–120 s apart is over 0.05 and five standard errors above that at 50–60 s and at 160–170 s, also for buses that report out of step; over half of the sections show it clearly, and under 5% the opposite",
        lambda r: all(comes_back(R(r, "lights")[k]) for k in ("all", "out_of_step")) and R(r, "lights")["share_clear"] > 0.5 and R(r, "lights")["share_against"] < 0.05),
    "bunching": ("On a clear road, a bus soon after the last one of its line is faster, and one long after it is slower, on most stretches", "under 1.25 times the free-road time, for one section and for 8: over 2.5% faster and over 2.5% slower on the median stretch, and on at least three quarters of the stretches in that direction",
        lambda r: all((v := _bus(r, k)["by_level"])["near"]["under 1.25"]["q"][2] < -0.025 and v["far"]["under 1.25"]["q"][2] > 0.025 and v["near"]["under 1.25"]["q"][3] < 0 < v["far"]["under 1.25"]["q"][1] for k in (1, 8))),
    "bunching_jam": ("In a heavy jam, a bus soon after the last one of its line is no longer faster", "on single sections measured both ways: over 3% faster on the median section on a clear road, and under 2% faster or slower over 1.8 times the free-road time; less of an advantage on over two thirds of them",
        lambda r: (v := _bus(r, 1)["same_stretches"]["near"]["over 1.8"])["low"] < -0.03 and abs(v["up"]) < 0.02 and v["share_lower"] < 1 / 3),
    "bus_unknown": ("On most stretches, the line, the gaps ahead and the ride so far explain only a small part of how buses differ", "on other days than those learnt from, at every level of congestion with at least 30 stretches, the three together explain less than 10% on the median stretch and less than 20% on nine in ten, for one section and for 8",
        lambda r: all(v["rest"][lv][2] > 0.9 and v["rest"][lv][0] > 0.8 for v in (_bus(r, k)["by_level"] for k in (1, 8)) for lv, n in v["stretches"].items() if n >= 30)),
    "jam_unknown": ("On the same section, the three explain less in a heavy jam than on a clear road", "on single sections measured both ways, the part not explained is larger in a heavy jam on at least two thirds of them",
        lambda r: _bus(r, 1)["same_stretches"]["rest"]["over 1.8"]["share_lower"] < 1 / 3),
    "road_differs": ("How much of the differences the road explains is very different from section to section", "a tenth of the sections have over three times the share of another tenth, and the real standard deviation between sections is over three times that of chance",
        lambda r: (v := _bus(r, 1)["all"]["road"])["q"][4] > 3 * v["q"][0] and v["real_sd"] > 3 * v["chance_sd"]),
    "family_changes": ("On the same section, travel times spread out more in a heavy jam than on a clear road, and in logs the odd ones out are more often fast than slow", "on the sections seen both under 1.1 and over 2.5, each compared with itself: the standard deviation of the log is larger in the jam on over 70% of them, typically by over 15%; its skewness is lower on over 75%, and typically goes from above 0 to below -0.15",
        lambda r: (w := clear_and_jam(r)) and w["wider"] > 0.7 and w["spread"][1] > 1.15 * w["spread"][0] and w["more_fast"] > 0.75 and w["skew"][0] > 0 and w["skew"][1] < -0.15),
    "sections_differ": ("How much of the uncertainty is about the bus differs a lot from section to section", "in seconds, on one section, a quarter of the sections have a bus part under 45% and a quarter over 70%", lambda r: typical(r, 1, "bus", 1) < 0.45 and typical(r, 1, "bus", 3) > 0.7),
    "explained": ("On the typical section most of the uncertainty is about the bus; the longer the ride, the more it's about the road", "in seconds, on the typical section the differences between buses make up 50–70% of its variance, less on three sections, and less again on eight",
        lambda r: 0.5 < typical(r, 1, "bus") < 0.7 and typical(r, 1, "bus") > typical(r, 3, "bus") > typical(r, 8, "bus")),
    "level_bus": ("At the same level of congestion, buses on the same road differ several times more than lines do", "on the same sections at the four levels under 1.8, each half hour's level set by other buses than those measured: on the typical section, two buses at most 5 minutes apart differ at least 2.5 times as much, in seconds, as the lines at that level",
        lambda r: all((v := at_level(r))[s]["close"][2] > 2.5 * v[s]["line"][2] for s in STATES[:4])),
    "predict_hour": ("Of what we know in advance, the half hour of the day tells most about a bus's travel time, and its line alone hardly anything", "on days not learnt from, on the typical section, the average at that half hour removes over 5 times as much of the variance as the line's average", lambda r: pred(r, "the hour") > 5 * pred(r, "the line")),
    "predict_live": ("The last buses before it improve the forecast a little, and how slow the bus itself was on its last sections hardly at all", "on the typical section, added to the forecast from line and half hour, the last buses remove at least 2 more points of the variance, and the bus's own last sections less than 1",
        lambda r: pred(r, "+ the road now") - pred(r, "line and hour") >= 0.02 and pred(r, "+ the ride so far") - pred(r, "line and hour") < 0.01),
    "predict_little": ("Only a small part of one bus's travel time can be predicted, and once the congestion is known to within a class, almost nothing", "on days not learnt from, everything we tried together removes less than 25% of the variance on the typical section, and less than 5% within each of the four levels under 1.8",
        lambda r: pred(r, "+ road, ride and gap") < 0.25 and all(pred_level(r, n, "+ ride, road and gap") < 0.05 for n in STATES[:4])),
    "tails_depth": ("Much of how long the slow end is in half hours over 2.5 comes from putting jams of different depth together", "on the typical section, the slowest 1% are at least 15% closer to the median in half hours at 2.5 to 3.5 than in all half hours over 2.5",
        lambda r: R(r, "tails_around")["same_sections"]["2.5–3.5"]["late_99"][2] < 0.85 * tail(r, 1, "over 2.5", "late_99")),
    "tails_around": ("Labelling each bus by the road around it, instead of by its half hour, changes the tails little: the fast end in a jam is not a product of the half hour", "at 2.5 to 3.5, 3.5 to 5 and over 5, on the same sections: the 5th and 1st percentiles below the median differ by under 15% between the two ways on the typical section, and the 99th above it by under 20%",
        lambda r: all(abs((v := R(r, "tails_around")["same_sections"][c])[k + "_around"][2] / v[k][2] - 1) < t for c in ("2.5–3.5", "3.5–5", "over 5") for k, t in (("early_95", 0.15), ("early_99", 0.15), ("late_99", 0.2)))),
    "lean_seconds": ("In seconds, the slow side is longer than the fast side at every level of congestion, but less so in jams", "on the typical section, the lean (q95 + q05 - 2 q50) / (q95 - q05) is above 0 at every class both ways, and lower at 2.5 to 3.5 than under 1.1",
        lambda r: all(v[k][2] > 0 for v in R(r, "tails_around")["same_sections"].values() for k in ("lean", "lean_around")) and (v := R(r, "tails_around")["same_sections"])["2.5–3.5"]["lean"][2] < v["under 1.1"]["lean"][2]),
    "tails_minutes": ("In heavy congestion the slow end is minutes from the median, on a clear road well under two", "on the typical section, the slowest 1% are over 150 s above the median in half hours over 2.5 and under 90 s in half hours under 1.1; over 3 sections in a row, the slowest 5% are over 300 s above it over 2.5",
        lambda r: tail(r, 1, "over 2.5", "late_99") > 150 and tail(r, 1, "under 1.1", "late_99") < 90 and tail(r, 3, "over 2.5", "late_95") > 300),
    "limits_jam": ("After a jammed half hour, a slow limit learnt from the usual time of day is passed about twice as often as it promises; one that knows the half hour before keeps its promise by being higher", "on days not learnt from, over all buses every limit is passed by 4% to 6% on the typical section; after a jammed half hour, the usual time's limit by over 8%, the limits that know the half hour before by under 7%, and they are over 20 seconds higher",
        lambda r: all(0.04 < lim(r, "all", w, "pass") < 0.06 for w in ("usual", "half hour before", "both")) and lim(r, "jammed", "usual", "pass") > 0.08 and all(lim(r, "jammed", w, "pass") < 0.07 and lim(r, "jammed", w, "height") > lim(r, "jammed", "usual", "height") + 20 for w in ("half hour before", "both"))),
    "differs_jam": ("At the same level of congestion, lines and hours of the day differ by two to three and a half times as many seconds in a heavy jam as on a clear road, at the median and at the slow end", "on one section, the typical difference between lines and between half hours, in the median and in the 95% limit, is between 1.75 and 3.75 times as large over 2.5 as under 1.1; and on a tenth of the sections the lines' 95% limits differ by over 40 s over 2.5",
        lambda r: all(1.75 < differs(r, 1, w, "over 2.5", key) / differs(r, 1, w, "under 1.1", key) < 3.75 for w in ("line", "half hour") for key in ("median", "limit_95")) and differs(r, 1, "line", "over 2.5", "limit_95", 4) > 40),
    "real_not_usable": ("In a jam, lines differ by more seconds than on a clear road, but too little to estimate from the buses we have", "on one section, on the typical section: over 1.8, the lines' true spread is smaller than the chance error of a line's average, and using the line removes under 1% of the variance on new days; under 1.1, the true spread is the larger and using the line helps on over 75% of the sections",
        lambda r: all(usable(r, "lines", s, "true_s") < usable(r, "lines", s, "noise_s") and usable(r, "lines", s, "share") < 0.01 for s in ("1.8–2.5", "over 2.5")) and usable(r, "lines", "under 1.1", "true_s") > usable(r, "lines", "under 1.1", "noise_s") and usable(r, "lines", "under 1.1", "helps") > 0.75),
    "hour_not_groups": ("One lognormal is not enough for one hour of the day at a time either", "with 250 buses for learning and 250 for judging in every case, at each of the four levels under 1.8, two lognormals are clearly better in at least 15% of the hours, and at least 0.8 times as often as in half hours of the same congestion taken together",
        lambda r: all(h["two_better"] >= 0.15 and h["two_better"] >= 0.8 * c["two_better"] for h, c in zip(list(R(r, "families_hour_250")["1"]["by_state"].values())[:4], list(R(r, "families_state_250")["1"]["by_state"].values())[:4]))),
    "percent": ("On one section, buses differ by close to a fixed percentage of the travel time; over several sections in a row, by clearly less than that", "when a section takes longer, the differences between buses in seconds grow with a typical slope (on a log scale) between 0.8 and 1.05; on 3 sections it is under 0.7, and on 8 lower still",
        lambda r: 0.8 < slope(r, 1) < 1.05 and 0.7 > slope(r, 3) > slope(r, 8)),
    "whole_time": ("In a jam, it is the whole travel time that is roughly lognormal, not only the delay beyond a least time", "over 2.5, on the typical case: a lognormal from a fitted least time is less than 0.5 points closer than a plain lognormal, and the fitted least time is under 5% of the quickest buses' time",
        lambda r: (f := R(r, "families")["1"]["by_state"]["over 2.5"]["families"]) and f["lognormal"]["off"][2] - f["lognormal from a least time"]["off"][2] < 0.005 and f["lognormal from a least time"]["parameters"]["least time"][1] < 0.05),
    "percent_congestion": ("The same holds when half hours are compared by their actual congestion", "over the classes of congestion, the typical slope is between 0.75 and 1.05 on one section and under 0.75 on 3; on the stretches measured both ways, it is within 0.1 of the slope over the half hours of the day",
        lambda r: (v := R(r, "spread_by_congestion")) and 0.75 < v["1"]["congestion"]["quantiles"][2] < 1.05 and v["3"]["congestion"]["quantiles"][2] < 0.75 and all(abs(v[k]["same"]["congestion"][2] - v[k]["same"]["time of day"][2]) < 0.1 for k in "13")),
    "slowest_few_days": ("In a heavy jam, the slowest 1% on one section come from only a few days", "on the typical section over 2.5, at least a third of its slowest 1% come from one single day, and under 1.1 less than a fifth",
        lambda r: tail(r, 1, "over 2.5", "one_day") >= 1 / 3 and tail(r, 1, "under 1.1", "one_day") < 0.2),
    "ahead_clear": ("When the road was clear in the half hour before, one lognormal gives both ends of the distribution to within a few seconds", "after a congestion under 1, on the typical section: the fastest 5% begin within 3 s and the slowest 5% within 6 s of where one lognormal puts them, on days it was not fitted to",
        lambda r: (v := just_before(r, "under 1")["both, lognormal"]["off"]) and v[1][2] < 3 and v[3][2] < 6),
    "ahead_jam": ("After a heavy jam, one lognormal puts the slow end far off", "after a congestion over 2.5, on the typical section: the slowest 5% begin over 20 s and the slowest 1% over 40 s from where one lognormal puts them",
        lambda r: (v := just_before(r, "over 2.5")["both, lognormal"]["off"]) and v[3][2] > 20 and v[4][2] > 40),
    "ahead_two": ("Two lognormals give both ends better than one, at every congestion", "at the 1st, 5th, 95th and 99th percentile and after every class of congestion, the quantile loss of two lognormals is lower on over 60% of the sections",
        lambda r: all(v["against"]["both, two lognormals / both, lognormal"]["better"][j] > 0.6 for v in R(r, "tails_ahead")["by_before"].values() for j in (0, 1, 3, 4))),
    "ahead_flat": ("Up to a congestion of 1.8 the error of two lognormals at the slowest 1% hardly changes, and above it, it grows much faster than the travel time", "on the typical section the error is under 10 s after every congestion under 1.8 and over 25 s above; as a part of the 99th percentile it is under 5% below 1.8 and over 8% above",
        lambda r: all((just_before(r, n)["both, two lognormals"]["off"][4][2] < 10 and part_of_limit(r, n, "both, two lognormals") < 0.05) if i < 3 else (just_before(r, n)["both, two lognormals"]["off"][4][2] > 25 and part_of_limit(r, n, "both, two lognormals") > 0.08) for i, n in enumerate(NAMES_AHEAD))),
    "fits_all": ("On the typical section two lognormals from the last 30 minutes give the right share of slow buses, on a clear road and after a jam", "after a congestion under 1 and over 2.5, on the typical section: 4 to 6% of the buses are later than the 5% limit and 9 to 11% later than the 10% limit",
        lambda r: all(0.04 <= v["late"][3][2] <= 0.06 and 0.09 <= v["late"][4][2] <= 0.11 for n in ("under 1", "over 2.5") for v in [R(r, "tails_examples")["ends"][n]["two lognormals"]])),
    "fits_peaks": ("On one of the three sections, buses in slow traffic come in groups two minutes apart", "on section C, at both levels over 1.8: the distance at which the histogram is most like itself is 110 to 130 s, with a correlation over 0.4; on sections A and B the correlation is under 0.25 at every level",
        lambda r: all(110 <= peaks(r, "bad", n)["seconds"] <= 130 and peaks(r, "bad", n)["alike"] > 0.4 for n in ("1.8–2.2", "2.7–3.3")) and all(v["spacing"]["alike"] < 0.25 for k in ("good", "middle") for v in R(r, "tails_examples")["examples"][k]["levels"].values())),
    "lead_all": ("Over all buses, what the buses on the section show adds almost nothing to the time of day, however fresh it is", "on the typical section the quantile loss at the 95th percentile is less than 2% lower than for the time of day alone, at every lead",
        lambda r: all(lead_gain(r, "all", m) < 0.02 for m in R(r, "lead_time")["leads"])),
    "lead_jam": ("After a heavy jam, the buses say more than the time of day for about an hour and a half, but more than half of the gain is gone after 20 minutes", "seen over 2.5, on the typical section: the quantile loss at the 95th percentile is over 2% lower up to 90 minutes ahead and less than 2% lower from 120; at 20 minutes the gain is under half of that at 0",
        lambda r: all(lead_gain(r, "jam", m) > 0.02 for m in (0, 10, 20, 30, 45, 60, 90)) and all(lead_gain(r, "jam", m) < 0.02 for m in (120, 180)) and lead_gain(r, "jam", 20) < lead_gain(r, "jam", 0) / 2),
    "lead_range": ("After a heavy jam the buses put the range in the right place, but do not make it narrower", "seen over 2.5, on the typical section, up to an hour ahead: the range that holds 90% of the buses is less than 5% narrower than with the time of day alone, while over 8% of the buses are later than the 5% limit of the time of day and under 7.5% later than that with the buses",
        lambda r: all(abs(v["narrower_part"][i][2]) < 0.05 and v["beyond"][i][0][3][2] > 0.08 and v["beyond"][i][2][3][2] < 0.075 for v in [lead(r, "jam")] for i in range(6))),
    "heavy_jam": ("In a heavy jam, the slow end is no heavier than that of a lognormal", "over 2.5, on the typical section, the shape of the excesses of the slowest 5% and of the slowest 10% in the log is under -0.08 (0 is a power law) and within 0.05 of that of as many buses from a lognormal",
        lambda r: all(v["log"][2] < -0.08 and abs(v["log"][2] - v["normal"][2]) < 0.05 for t in ("0.05", "0.1") for v in [R(r, "tail_shape")[t]["over 2.5"]])),
    "light_two_minutes": ("On section C, the groups two minutes apart come from a traffic light with a round of 120 seconds", "light_groups.py, in slow traffic: of all clocks of 50 to 180 seconds the one of 120 fits the moments at both stops best, over twice as well as that of 60, and over 5 times as well as those of 118 and 122; and over 80% of the standing is in the 200 metres before the last junction with a light",
        lambda r: (v := R(r, "light_groups")) and all((c := dict(zip(v["cycles"], v["clock"]["slow"][k]))) and max(c, key=c.get) == 120 and c[120] > 2 * c[60] and c[120] > 5 * max(c[118], c[122]) for k in ("start", "end")) and light_before(v) > 0.8),
    "heavy_clear": ("On a clear road, the slowest buses are spread about as a power law, heavier than a lognormal", "under 1.1, on the typical section, the shape of the excesses of the slowest 5% in the log is within 0.05 of 0, and at least 0.08 above that of as many buses from a lognormal",
        lambda r: (v := R(r, "tail_shape")["0.05"]["under 1.1"]) and abs(v["log"][2]) < 0.05 and v["log"][2] - v["normal"][2] > 0.08),
    "heavy_families": ("Heavy-tailed distributions put the slowest 1% in a heavy jam further off than one lognormal does, and more than twice as far as two", "over 2.5, on the typical section, on days they were not fitted to: the start of the slowest 1% by the log Student, the log-logistic and the log-Laplace",
        lambda r: all(heavy_off(r, n) > heavy_off(r, "lognormal") and heavy_off(r, n) > 2 * heavy_off(r, "two lognormals") for n in ("log Student", "log-logistic", "log-Laplace"))),
    "heavy_gammas": ("In a heavy jam, two gammas do about as well as two lognormals", "over 2.5: the average log score of a bus is less than 0.005 lower, and on the typical section the slowest 5% and 1% are not further off",
        lambda r: (v := R(r, "more_families")["by_state"]["over 2.5"]["families"]) and v["two lognormals"]["gain"] - v["two gammas"]["gain"] < 0.005 and all(heavy_off(r, "two gammas", j) <= heavy_off(r, "two lognormals", j) for j in (3, 4))),
    "fresh_now": ("Right after a jam, the buses still on the section and whether it is growing improve the forecast for the bus that enters now, on most sections", "seen over 2.5, at lead 0: with both, the quantile loss at the 95th percentile is lower than with the mean of the last 30 minutes alone on over 80% of the sections, and over 4% lower on the typical one",
        lambda r: (v := fresh(r, "jam")["against"]["both, nearest / seen, nearest"]) and v["better"][0][3] > 0.8 and v["change"][0][3][2] < -0.04),
    "jam_seen_gain": ("Once a heavy jam is seen, the formula is much better than the time of day for about half an hour", "seen over 5 times the free road: at 0, 10 and 30 minutes ahead, the formula's error on the slowest 5% is at least 40%, 25% and 10% lower than the clock's on the typical section, and lower on over 80% of the sections",
        lambda r: all(jam_way(r, "over", m, "formula", "gain") > least and extreme(r, "over", m)["ways"]["formula"]["beats_clock"][3] > 0.8 for m, least in ((0, 0.4), (10, 0.25), (30, 0.1)))),
    "whole_same_buses": ("Followed on the same buses, the formula's distribution gets better as the bus comes nearer, and that of the time of day doesn't", "same_buses.py, buses before which a jam of over 5 times was seen 60, or 30, minutes before they started: the formula's error over the whole distribution, on the typical section, is smaller at every lead than at the one before it, and at 0 minutes over 14% below that of the time of day",
        lambda r: all((v := [same(r, k, m, "formula") for m in leads]) and all(x < y for x, y in zip(v, v[1:])) and same(r, k, 0, "formula", "whole_gain") > 0.14 and len({same(r, k, m, "clock") for m in leads}) == 1 for k, leads in (("60", (0, 10, 30, 60)), ("30", (0, 10, 30))))),
    "levels_same_buses": ("On the same buses after a jam, the congestion levels give a better distribution than the formula when the bus starts, and a worse one from half an hour before", "same_buses.py, both sets of buses picked by the jam seen before: the levels' error over the whole distribution is lower than the formula's on over 60% of the sections at 0 minutes, on 40 to 60% at 10, and on under 40% at 30 and 60",
        lambda r: all((v := {m: R(r, "same_buses")["sets"][SAME[k]]["leads"][str(m)]["levels"]["beats_formula"] for m in leads}) and v[0] > 0.6 and 0.4 <= v[10] <= 0.6 and all(v[m] < 0.4 for m in leads if m >= 30) for k, leads in (("60", (0, 10, 30, 60)), ("30", (0, 10, 30))))),
    "level_lognormal": ("If the level is known, its lognormal has the right slow end up to a congestion of 2.5, and one that is too slow above it", "on the typical section, 4% to 6% of the buses are slower than the lognormal's slowest 5% at every level under 2.5, and under 4% at every level above",
        lambda r: all((0.04 <= v["beyond"][3][2] <= 0.06) if n in ("under 0.9", "0.9–1", "1–1.1", "1.1–1.25", "1.25–1.5", "1.5–1.8", "1.8–2.5") else v["beyond"][3][2] < 0.04 for n, v in R(r, "same_buses")["lognormals"].items())),
    "level_steps": ("Exponential steps between levels say rightly how long a jam stays over 3.5, and clear the road under 1.8 too soon", "after a block over 3.5, on the typical section: the steps are within 3 points of what was seen for over 3.5, at 10 to 60 minutes; for over 1.8 at 60 minutes they are over 5 points too low, and too low on over 70% of the sections",
        lambda r: (o := R(r, "level_times")["ahead"]["over 3.5"]) and all(abs(o[str(m)]["steps_off"][0][2]) < 0.03 for m in (10, 20, 30, 60)) and o["60"]["steps_off"][1][2] < -0.05 and o["60"]["steps_low"][1] > 0.7),
    "worst_levels": ("On the worst sections, once the jam is seen, only the congestion levels put the slow limit about right; the other ways put it too early", "worst_jams.py, the quarter of the sections that lose most in jams of over 5 times, at 0, 10 and 30 minutes: on the typical one, 3.5 to 5.5% of the buses are slower than the levels' slowest 5%, over 6.5% than that of the formula learnt from jams, over 7.5% than the formula's and over 15% than the clock's",
        lambda r: all(0.035 <= worst(r, "levels", m) <= 0.055 and worst(r, "jam formula", m) > 0.065 and worst(r, "formula", m) > 0.075 and worst(r, "clock", m) > 0.15 for m in (0, 10, 30))),
    "worst_whole": ("Over the whole distribution, the levels and the formula learnt from jams are about equal on the worst sections", "the same sections: their errors over the whole distribution are within 6% of each other on the typical one, at 0, 10 and 30 minutes, and both at least 10% under that of the clock",
        lambda r: all(abs(worst(r, "levels", m, "whole", None) / worst(r, "jam formula", m, "whole", None) - 1) < 0.06 and min(worst(r, w, m, "whole_gain", None) for w in ("levels", "jam formula")) > 0.1 for m in (0, 10, 30))),
    "moves_nothing": ("Where the congestion goes next is told by its level and the hour; the last buses' trend and the sections around add almost nothing", "level_moves.py: for all five questions, 10 to 60 minutes later, on the typical section the log score is under 0.5% lower with any one sign, or with all of them",
        lambda r: all(abs(v["ways"][w]["added"][2]) < 0.005 for q in R(r, "level_moves")["questions"].values() for v in q.values() for w in ("trend", "waiting", "beside", "nearby", "all"))),
    "moves_nearby": ("The sections within 1 km do know a little that far roads don't, ten minutes ahead", "for all five questions, 10 minutes later: with the sections nearby the log score is lower than with as many far ones on over 55% of the sections",
        lambda r: all(q["10"]["ways"]["nearby"]["better_than_check"] > 0.55 for q in R(r, "level_moves")["questions"].values())),
    "levels_no_better": ("Congestion levels do no better in a heavy jam than the formula, except for a bus that starts now", "seen over 5 times: from 10 minutes ahead, the levels' error over the whole distribution is lower than the formula's on under half of the sections; at 0 minutes on over half",
        lambda r: all(extreme(r, "over", m)["ways"][LEVELS]["whole_beats_formula"] < 0.5 for m in (10, 30, 60, 120)) and extreme(r, "over", 0)["ways"][LEVELS]["whole_beats_formula"] > 0.5),
    "ordinary_mark": ("In ordinary traffic the formula is no worse than the time of day on the typical section, and the congestion levels are", "last 30 minutes under 1.8 times the free road: the formula's error on the slowest 5% is no higher than the clock's at every lead on the typical section; that of the levels is higher from 30 minutes ahead",
        lambda r: all(jam_way(r, "ordinary", m, "formula", "gain") >= 0 for m in (0, 10, 30, 60, 120)) and all(jam_way(r, "ordinary", m, LEVELS, "gain") < 0 for m in (30, 60, 120))),
    "jam_not_daily": ("On most sections, extreme jams don't come at the same time every day", "on over two thirds of the sections with extreme jams, no half hour of the day has one on half of the days or more", lambda r: R(r, "extreme_jams")["regular"]["none"] > 2 / 3),
    "signs_beside": ("In a visible jam, the sections beside it tell no more about what comes next than a section drawn at random", "seen over 3.5 and over 5 times, at 0 to 60 minutes ahead: adding the next section, the one before or the one two ahead changes the error over the whole distribution by less than 1% on the typical section, and never lowers it by over 0.3% more than the random one",
        lambda r: all(abs(sign(r, g, m, w)) < 0.01 and sign(r, g, m, w) - sign(r, g, m, "elsewhere") < 0.003 for g in ("low", "over") for m in (0, 10, 20, 30, 60) for w in ("ahead", "behind", "two ahead"))),
    "signs_growing": ("Whether the jam is growing helps for the bus that starts now, and hardly from 20 minutes ahead", "seen over 5 times: it lowers the error over the whole distribution by over 2% at 0 minutes, and by under 0.5% from 20 minutes ahead, on the typical section",
        lambda r: sign(r, "over", 0, "growing") > 0.02 and all(sign(r, "over", m, "growing") < 0.005 for m in (20, 30, 60))),
    "formula_mean": ("From half an hour ahead, the formula is a weighted mean, in logs, of the usual and of the last half hour moved to the bus's hour", "at leads of 30 to 180 minutes, on the typical section, all sections and those that jam: b + c is within 0.03 of 0 and d within 0.02 of 1",
        lambda r: all(abs(formula(r)["weights"][g][str(m)][k][2] - t) < tol for g in ("all", "jams") for m in (30, 60, 90, 120, 180) for k, t, tol in (("bc", 0, 0.03), ("d", 1, 0.02)))),
    "formula_fades": ("The weight on the last half hour falls with the lead, and an hour ahead it is small", "on the typical section that jams, b falls from each lead to the next, from 0 to 180 minutes, and is under 0.25 at 60 minutes",
        lambda r: all(formula_b(r, "jams", a) > formula_b(r, "jams", b) for a, b in zip((0, 10, 30, 60, 90, 120), (10, 30, 60, 90, 120, 180))) and formula_b(r, "jams", 60) < 0.25),
    "formula_bends": ("A big deviation lasts longer than a small one, more than one weight allows", "in the sections that jam, ten minutes ahead, the buses keep over 1.5 times the share of the deviation when the last 30 minutes were over 3 times the usual than when they were 1.1 to 1.25 times it",
        lambda r: formula_kept(r, 10, -1) > 1.5 * formula_kept(r, 10, 3)),
    "formula_rare": ("The day of the example was a bad afternoon on the two sections that jam, but not a unique one", "on sections 2 and 3, the median time between 15:30 and 17:30 was higher than on 90% of the days, and at least two other days came within 15% of it",
        lambda r: all(formula_days(r, i)["rank"] > 0.9 and formula_days(r, i)["alike"] >= 2 for i in (2, 3))),
    "formula_fails": ("On that afternoon, from an hour ahead, the slow limit failed in the jam though it held over the day", "on sections 2 and 3, at 60 and 120 minutes ahead: over 20% of the buses of 15:30 to 17:30 were slower than the predicted slowest 5%, and under 11% over the whole day",
        lambda r: all(formula_beyond(r, i, m) > 0.2 and formula_beyond(r, i, m, False) < 0.11 for i in (2, 3) for m in (60, 120))),
    "formula_unseen": ("An hour before, the jam on section 2 could not be seen on it", "for the buses that started section 2 between 16:00 and 16:30, the median of the last 30 minutes seen an hour before was below their usual",
        lambda r: (v := formula_bus(r, 2, 60, 16.0, 16.5)) and np.median(v["seen"]) < np.median(v["usual"])),
    "length_short": ("On the typical section, most jams are over within an hour, however they are counted", "on the typical section, under half of the jams are still going 60 minutes after they started, counted with blocks of 2 buses and with blocks of 4",
        lambda r: all(lasting_at(r, k, 60) < 0.5 for k in RULES)),
    "length_noise": ("Counted from few buses, jams look shorter", "on the same sections, the share of jams still going after 30 minutes is at least 10 points higher with blocks of 4 buses than with blocks of 2",
        lambda r: lasting_at(r, "four", 30) > lasting_at(r, "two", 30) + 0.1),
    "length_mix": ("Within a section, a jam that has lasted long is only a little more likely to go on; most of the rise over all sections is the mix of sections", "on the typical section, the chance of 30 more minutes after lasting 30 or 60 minutes is less than 10 points above the section's own chance at the start, with both counts; and over all sections, the median chance after 60 minutes is more than twice that far above the median at the start",
        lambda r: all(length_more(r, k, d, "rise") < 0.1 for k in RULES for d in (30, 60)) and length_more(r, "all", 60) - length_more(r, "all", 0) > 2 * length_more(r, "all", 60, "rise")),
    "length_sections": ("Sections differ in how long their jams last far more than a jam's length so far changes it", "the middle half of the sections spans more than 20 points in the share of jams still going after 30 minutes, with both counts, more than twice the typical section's rise after 60 minutes",
        lambda r: all((w := lasting_at(r, k, 30, 3) - lasting_at(r, k, 30, 1)) > 0.2 and w > 2 * length_more(r, k, 60, "rise") for k in ("two", "four"))),
    "left_exponential": ("If there is a jam now, the time left until it ends is close to exponential on each section", "on the typical section, the measured share with more time left is within 5 points of the section's own exponential at 10, 30, 60 and 120 minutes, in both counts; and on 90% of the sections within 15 points at 30 and 60 minutes, in the first count",
        lambda r: all(abs(left_at(r, k, t, "exp_off")) < 0.05 for k in RULES for t in (10, 30, 60, 120)) and all(left_at(r, k, t, "exp_off_abs", 4) < 0.15 for k in ("all", "two") for t in (30, 60))),
    "left_like_length": ("From any moment of a jam, the time left is about as long as a jam lasts from its start", "on the typical section, the share of moments with more than 30 minutes left is within 5 points of the share of jams that last more than 30 minutes, in both counts",
        lambda r: all(abs(left_at(r, k, 30) - lasting_at(r, k, 30)) < 0.05 for k in RULES)),
    "left_level": ("The heavier the jam is now, the longer it will go on", "section by section, the share with more than 30 minutes left is higher when the congestion now is over 3.5 than when it is 1.8 to 2.5, by more than 15 points on the typical section and on over 85% of the sections, in both counts",
        lambda r: all(length(r, k)["remaining_heavy"]["30"][2] > 0.15 and length(r, k)["remaining_heavy_positive"]["30"] > 0.85 for k in RULES)),
    "fine_not_mixed": ("The two groups are not half hours that hold a clear road and a jam", "on the same sections and levels, taking the level from the buses within 15 or within 5 minutes instead of the half hour changes the share of cases with two groups plain to see by less than 3 points, and lowers the gain of two lognormals on less than 60% of the cases",
        lambda r: all(abs(fine(r)["matched"][w]["clearly_now"] - fine(r)["matched"][w]["clearly_then"]) < 0.03 and fine(r)["matched"][w]["lower"] < 0.6 for w in FINE.values())),
    "fresh_ahead": ("From twenty minutes ahead, fresher news about the section adds almost nothing", "after a congestion over 2.5, of 1.8 to 2.5, and over all buses, at leads of 20, 30 and 60 minutes: on the typical section the quantile loss at the 95th percentile is less than 1% lower",
        lambda r: all(fresh(r, g)["against"]["both, nearest / seen, nearest"]["change"][i][3][2] > -0.01 for g in ("jam", "slow", "all") for i in (2, 3, 4))),
    "ahead_window": ("After a jam, the last 30 minutes say more about the slow end than a longer stretch of time", "after a congestion over 2.5, on the typical section, the quantile loss at the 95th and 99th percentile is lower for the last 30 minutes than for the last 60, and for the last 60 than for the last 120",
        lambda r: (v := just_before(r, "over 2.5")) and all(v["last 30, nearest"]["loss_of_clock"][j][2] < v["last 60, nearest"]["loss_of_clock"][j][2] < v["last 120, nearest"]["loss_of_clock"][j][2] for j in (3, 4))),
    "ahead_neighbours": ("The sections before and after add almost nothing to the ends of the distribution", "added to the section's own last 30 and 120 minutes and the time of day, they lower the quantile loss by less than 1% on the typical section, at every percentile and after every class of congestion",
        lambda r: all(abs(q[2]) < 0.01 for v in R(r, "tails_ahead")["by_before"].values() for q in v["against"]["both+neighbours, nearest / both, nearest"]["change"])),
    "ahead_clock": ("Unless the road was slow, the last half hour adds almost nothing to the time of day", "after a congestion under 1.8, the last 30 and 120 minutes with the time of day lower the quantile loss by less than 2% against the time of day alone at the 5th and 95th percentile, on the typical section",
        lambda r: all(just_before(r, n)["both, nearest"]["loss_of_clock"][j][2] > 0.98 for n in ("under 1", "1–1.25", "1.25–1.8") for j in (1, 3))),
    "lights_clear": ("On a clear road, sections with a traffic light have a longer slow end", "of the sections with a light, compared with sections close by, about as long, without one: over 80% have the 95th percentile further above the median, by over 15 s on the typical one",
        lambda r: (v := R(r, "why_sections_differ")["measures"]["clear"]["close_by"])["often"] > 0.8 and v["more"][2] > 15),
    "lights_jam": ("In a jam, the lights make no difference to the slow end that we can see", "the same comparison in half hours over 1.8: between 40% and 60% of the sections with a light have the longer slow end",
        lambda r: 0.4 < R(r, "why_sections_differ")["measures"]["jam"]["close_by"]["often"] < 0.6),
    "lights_log": ("With a traffic light, buses differ by a larger percentage on a clear road, and by a smaller one in a jam", "the variance of the log travel time between buses of the same half hour is higher on the section with a light in over 75% of the comparisons on a clear road, and lower in over 65% of them in a jam; in seconds, the jam gives between 40% and 60%",
        lambda r: (v := R(r, "why_sections_differ")["spread"]) and v["log_clear"]["often"] > 0.75 and v["log_jam"]["often"] < 0.35 and 0.4 < v["spread_jam"]["often"] < 0.6),
    "map_not_enough": ("How often a section is jammed can't be told from what it looks like on a map, though it is a lasting property of the section", "all properties together explain under 15% of the differences between sections on parts of the area they were not fitted on, while over 90% of the differences are the same on both halves of the days",
        lambda r: (v := R(r, "why_sections_differ")["measures"]["jammed"])["together"]["all"]["share"] < 0.15 and v["most"] > 0.9),
    "hour_days": ("At the same time of day, the road differs a lot from one day to the next on some sections, and little on most", "in the worst half hour of the day of each section, days typically differ by under 25 s on half of the sections, and by over 60 s on a tenth of them",
        lambda r: (v := R(r, "same_hour")["worst"]["differ"])[2] < 25 and v[4] > 60),
    "hour_jams": ("Most times of day at which a section is ever jammed are jammed only on few days", "of the times of day at which a section is ever jammed, over half are jammed on under a fifth of the days, and under 10% on over four fifths of them",
        lambda r: R(r, "same_hour")["ever"]["rarely"] > 0.5 and R(r, "same_hour")["ever"]["mostly"] < 0.1),
    "heavy_jams_usual": ("On sections with heavy jams, most jams come at times of day that are jammed on most days", "on the typical section with at least 20 half hours over 2.5, over half of them are at times of day over 1.8 on more than half of the other days and under 15% at times over 1.8 on fewer than one in five; its half hours over 1.8 too are more often at such usual times than at such rare ones",
        lambda r: (w := R(r, "same_hour")["where"])["over 2.5"]["often"][2] > 0.5 and w["over 2.5"]["rare"][2] < 0.15 and w["over 1.8 where over 2.5"]["often"][2] > w["over 1.8 where over 2.5"]["rare"][2]),
    "jams_by_place": ("Over all sections with jams, the typical one has more of its jams at rarely jammed times of day than at usually jammed ones", "on the typical section with at least 20 half hours over 1.8, the share at times over 1.8 on fewer than one other day in five is larger than the share at times over 1.8 on more than half of them",
        lambda r: (w := R(r, "same_hour")["where"]["over 1.8"])["rare"][2] > w["often"][2]),
    "weekday": ("On the typical section, the day of the week tells us almost nothing", "on the typical section, two days of the same weekday differ by at most 5% less than two days of different weekdays", lambda r: (v := R(r, "same_hour")["weekday"])["same"][2] > 0.95 * v["other"][2]),
    "late_days": ("The late buses of a section come together on a few days only a little more than chance would have it", "on the typical section, the worst tenth of the days hold more of the late buses than when lateness is shuffled among the buses, but by under 6 points, and under a quarter of them in all",
        lambda r: (v := R(r, "disrupted_days")["together"]) and 0 < v["days"]["buses"][2] - v["buses"]["buses"][2] < 0.06 and v["days"]["buses"][2] < 0.25),
    "bad_everywhere": ("None of our days was bad on most of the network", "on no day we use did over 15% of the sections have a bad day (at least 15% of the buses late, where 5% is normal)",
        lambda r: max(d["bad"] for d in R(r, "disrupted_days")["days"] if d["ordinary"]) < 0.15),
    "bad_days_tails": ("On the typical section, the slow end does not come from the days that stand out", "without the days that stand out, the slowest 1% of the typical section is less than 2 s closer to or further from the median, and on at least three quarters of the sections less than 5 s closer",
        lambda r: (v := R(r, "disrupted_days")["tails"]["without them"]["d99"]) and abs(v[2]) < 2 and v[1] > -5),
    "lasting": ("A heavy jam is still there more often than the time of day alone says, for an hour or two, on almost every section", "on the same sections, after a congestion over 2.5: half an hour and an hour later, the road is over 1.8 more often than at that later time of day on the other days on over 90% of the sections, by over 5 points on the typical section; four hours later by under 3 points",
        lambda r: (v := R(r, "later")["same"]["over 2.5"])["beyond_positive"][0] > 0.9 and v["beyond_positive"][1] > 0.9 and v["beyond"][1][2] > 0.05 and v["beyond"][3][2] < 0.03),
    "lasting_clock": ("Most of how often a jam is still there an hour later comes from the time of day", "on the typical section, the share of half hours over 1.8 an hour after a congestion over 2.5 is less than twice what the other days show at that later time",
        lambda r: (v := R(r, "later")["same"]["over 2.5"])["over18"][1][2] < 2 * v["hour"][1][2]),
    "lasting_hour": ("An afternoon jam is still there more often than a morning one, but mostly because the afternoon stays congested on other days too", "on the sections with both, an hour and two hours after a congestion over 2.5: still over 1.8 more often in the afternoon by over 5 points on the typical section, but beyond the same time on other days by under 5 points more, and less than half of the first difference",
        lambda r: all((w := R(r, "later")["parts"][t]["afternoon"]["over 2.5"])["more"][2] > 0.05 and w["more_beyond"][2] < 0.05 and w["more_beyond"][2] < 0.5 * w["more"][2] for t in ("60", "120"))),
    "later_tail": ("The more congested the road is now, the later the slowest buses half an hour from now, by much more than the typical one", "on the typical section, the 95% limit is further above the median at every higher level of congestion, and over three times as far over 2.5 as under 1.1",
        lambda r: (v := [x["up"][2] for x in R(r, "later")["buses"]["30"].values()]) == sorted(v) and v[-1] > 3 * v[0]),
    "fixed_margin": ("A margin that is always the same fails just when the road is jammed, on both sides", "learnt so that 5% of a section's buses are later and 5% earlier over all levels: half an hour after a congestion over 2.5, over 10% are later and over 10% earlier on the typical section",
        lambda r: min((v := R(r, "later")["margin"]["over 2.5"])["fixed_late"][2], v["fixed_early"][2]) > 0.1),
    "next_jammed": ("When a section is heavily jammed, the next one is jammed much more often than usual, but on the typical pair still less than half of the time", "each pair by itself: on the typical pair, the next section is over 1.8 at least three times as often when the first is over 2.5 as when it is at 1.1 to 1.25, and in under 50% of those half hours; for sections over 8 km apart it rises by under 5 points",
        lambda r: (v := nearby(r, "1")) and v["over 2.5"]["over18"][2] > 3 * v["1.1–1.25"]["over18"][2] and v["over 2.5"]["over18"][2] < 0.5 and abs(nearby(r, "0")["over 2.5"]["over18"][2] - nearby(r, "0")["1.1–1.25"]["over18"][2]) < 0.05),
    "noise_typical": ("Setting a section's congestion from only a few buses doesn't change how often the typical pair shares a heavy jam", "on the pairs that have half hours with at least 6 buses in each group, setting the congestion from only 3 of them, drawn at random, moves how often the next section is over 1.8 after the first is over 2.5 by under 5 points on the typical pair",
        lambda r: abs((d := R(r, "neighbour_noise")["directions"]["next"]["by_least"])["6/taken"]["heavy"][2] - d["6/6"]["heavy"][2]) < 0.05),
    "noise_base": ("But a few buses make a nearly clear road look jammed more often, so they understate how much more likely a jam is next to a jam", "with 3 buses instead of 6 or more, the next section is over 1.8 after a first section at 1.1 to 1.25 at least twice as often on the typical pair",
        lambda r: (d := R(r, "neighbour_noise")["directions"]["next"]["by_least"])["6/taken"]["clear"][2] > 2 * d["6/6"]["clear"][2]),
    "busy_pairs_share": ("Busier pairs of sections share heavy jams more often, and not because their congestion is better known", "on the typical pair, the next section is over 1.8 after the first is over 2.5 at least 10 points more often on the busiest third of the pairs than on the quietest third",
        lambda r: (v := R(r, "neighbour_noise")["directions"]["next"]["by_buses"])[-1]["heavy"][2] > v[0]["heavy"][2] + 0.1),
    "before_not_more": ("The section before a heavy jam is not jammed more often than the one after it", "on the pairs measured both ways, the section before is over 1.8 when the next is over 2.5 more often than the other way round on under half of the pairs",
        lambda r: R(r, "neighbour_noise")["both_ways"]["before_more"] < 0.5),
    "next_differs": ("How much of a jam reaches the next section differs a lot from place to place", "when the first section is over 2.5, the next one is over 1.8 in fewer than 15% of the half hours on a quarter of the pairs, and in over 60% on another quarter",
        lambda r: (v := nearby(r, "1")["over 2.5"]["over18"])[1] < 0.15 and v[3] > 0.6),
    "next_reach": ("Two sections further on, little of the jam is left on most roads", "when the first section is over 2.5, the typical section two further on is over 1.8 less than half as often as the typical next one", lambda r: nearby(r, "2")["over 2.5"]["over18"][2] < 0.5 * nearby(r, "1")["over 2.5"]["over18"][2]),
    "next_same_hours": ("At the same congestion of one section, the next one is about as congested in the afternoon as in the morning, on the typical pair", "on the pairs seen in both, the median ratio of afternoon to morning is within 10% of 1 at every level of congestion, and so is that of noon to morning",
        lambda r: all(abs(x["ratio"][2] - 1) < 0.1 for v in R(r, "next_section")["less_morning"].values() for x in v.values())),
    "next_itself": ("In advance, a section's own half hour before tells much more than its neighbour's, and once it is known the neighbour adds little", "on days not learnt from, after a jammed half hour, the typical section's own half hour before removes over twice as much of the error above the floor as the neighbour's; adding the neighbour to it removes under 3 points more, over all buses and after a jam",
        lambda r: (j := R(r, "hour_or_before")["by_before"]["jammed"]["share"])["half hour before"][2] > 2 * j["neighbour before"][2] and all((v := (R(r, "hour_or_before")["all"] if p == "all" else R(r, "hour_or_before")["by_before"][p])["share"])["itself and neighbour"][2] - v["half hour before"][2] < 0.03 for p in ("all", "jammed"))),
    "jam_starts": ("Which of two neighbours jams first depends on the place", "a pair counts as clear when its split is too uneven for chance (2.5% of the pairs would pass by luck in each direction): over 10% of the pairs clearly start ahead, and over 10% clearly behind",
        lambda r: min((v := R(r, "next_section")["which_first"]["starts"])["surely_ahead"], v["surely_behind"]) > 0.1),
    "jam_ends": ("Jams more often clear first on the section behind", "over twice as many pairs clearly clear first behind as clearly clear first ahead", lambda r: (v := R(r, "next_section")["which_first"]["ends"])["surely_behind"] > 2 * v["surely_ahead"]),
    "queues": ("In dozens of pairs, the section behind is fine until the one ahead gets really slow, and then it gets slow too, as if a queue backed up into it", "at least 50 pairs, and over four times as many as by chance", lambda r: (v := R(r, "bends")["plain_behind"])["queues"] >= 50 and v["queues"] > 4 * v["queues_by_luck"]),
    "queues_behind": ("It happens mostly behind the slow section, less in front of it, and not between roads far apart", "more than twice as many behind as ahead, and far apart about as many as by chance",
        lambda r: (b := R(r, "bends"))["plain_behind"]["queues"] > 2 * b["plain_ahead"]["queues"] and b["plain_far"]["queues"] <= 1.5 * b["plain_far"]["queues_by_luck"] + 3),
    "queues_again": ("It keeps happening at the same places", "a pair found on half of the days is over four times as likely as any other pair to show it on the other half", lambda r: (v := again(r, "plain_behind"))[0] > 4 * v[1]),
    "within_jam": ("Within the same congestion, a bus that is off on one section tells almost nothing about a different bus on the next one, unless both are jammed", "on the typical pair of neighbours, the correlation of the two buses' deviations from their class is under 0.06 when both are clear or both slow, over 0.15 when both are jammed, and over five times that of sections far apart when both are jammed",
        lambda r: (v := R(r, "within_levels")["next"]["seconds"])["clear–clear"]["r"][2] < 0.06 and v["slow–slow"]["r"][2] < 0.06 and v["jammed–jammed"]["r"][2] > 0.15 and v["jammed–jammed"]["r"][2] > 5 * R(r, "within_levels")["far"]["seconds"]["jammed–jammed"]["r"][2]),
    "within_beyond_class": ("Part of that tie in a jam is only both sections being deeper in the same wide class, but not all of it", "taking each bus off the road around it instead of off its class, the typical correlation when both are jammed is lower, but still over 0.07, while it is under 0.02 for sections far apart and when both are clear",
        lambda r: (v := R(r, "within_levels")["next"]["seconds from the road around"])["jammed–jammed"]["r"][2] < R(r, "within_levels")["next"]["seconds"]["jammed–jammed"]["r"][2] and v["jammed–jammed"]["r"][2] > 0.07 and abs(v["clear–clear"]["r"][2]) < 0.02 and abs(R(r, "within_levels")["far"]["seconds from the road around"]["jammed–jammed"]["r"][2]) < 0.02),
    "within_part_typical": ("At the same congestion, the tie between two neighbours' buses is about the same in the morning, around noon and in the afternoon on the typical pair", "on the same pairs, the median correlation of the parts of the day differs by under 0.02 when both are clear or both slow, and by under 0.04 when both are jammed",
        lambda r: all(max(v := [R(r, "within_levels")["checks"]["by_part"][c][p][2] for p in ("morning", "noon", "afternoon")]) - min(v) < t for c, t in (("clear", 0.02), ("slow", 0.02), ("jammed", 0.04)))),
    "within_part_pairs": ("Pair by pair, the tie differs between morning and afternoon a little more than chance and other days give", "the differences between afternoon and morning, each divided by its chance error, spread more than the same differences between the two halves of the days within one part of the day, at all three levels, but by under half again",
        lambda r: all(1 < (v := R(r, "within_levels")["checks"]["part_against_chance"][c])["sd_z"] / v["sd_z_halves"] < 1.5 for c in ("clear", "slow", "jammed"))),
    "timing_jam_small": ("In a jam, our stop times can account for only a small part of how much buses differ", "on the typical section, the variance of a section's time that our stop times give, measured at twice the usual gap between reports, is under 15% of the variance between two buses close in time over 2.5",
        lambda r: (R(r, "section_error")["sd"][2] / R(r, "by_congestion")["1_split"]["by_state"]["over 2.5"]["close"][2]) ** 2 < 0.15),
    "timing_clear_unknown": ("On a clear road we can't rule out that much of how much buses differ is our own timing", "on the typical section, that upper limit is over half of the variance between two buses close in time under 1.1",
        lambda r: (R(r, "section_error")["sd"][2] / R(r, "by_congestion")["1_split"]["by_state"]["under 1.1"]["close"][2]) ** 2 > 0.5),
    "within_pairs_unknown": ("With our days, we can't tell one pair of sections from another by how tied their buses are", "the correlation of a pair at given classes on one half of the days agrees with that on the other half by a correlation under 0.5",
        lambda r: R(r, "within_levels")["checks"]["halves"]["agree"] < 0.5),
    "queues_same_hour": ("At these places, at the same time of day, the section behind is slower on the days when the one ahead is jammed", "pairs picked on half of the days and measured on the other half: when the section ahead is over 1.8 rather than at 1.25 to 1.8, the one behind is more congested on over 90% of the pairs",
        lambda r: same_hour_ahead(r)["more"] > 0.9),
    "queues_part_hour": ("But part of it is the rush hour", "on the typical one of these pairs, the difference at the same time of day is less than 60% of the difference over all hours", lambda r: (v := same_hour_ahead(r))["same_hour"][2] - 1 < 0.6 * (v["any_hour"][2] - 1)),
    "meet_linked": ("A heavy jam is shared far less often when no line connects the two sections, even if one follows the other", "at 200–400 m, when the first section is over 2.5, the typical one that follows it without a common line is over 1.8 less than half as often as the typical one on the same line",
        lambda r: (k := R(r, "meeting_sections")["kinds"])["follows"]["levels"]["over 2.5"]["over18"][2] < 0.5 * k["the same line"]["levels"]["over 2.5"]["over18"][2]),
    "meet_common": ("The more of the buses go on from one section to the next, the more often a heavy jam is on both", "at 200–400 m on the same line, when the first section is over 2.5: how often the next one is over 1.8 grows with every class of the share of common buses, and is over twice as high where nearly all go on as where 25 to 50% do",
        lambda r: (v := [x["levels"]["over 2.5"]["over18"][2] for x in R(r, "meeting_sections")["in_common"] if "over 2.5" in x["levels"]]) == sorted(v) and v[-1] > 2 * v[0]),
    "luck_share": ("As a percentage, buses differ about as much in traffic as on a clear road, so in minutes they differ more", "from a clear road to three times slower, the difference in logs varies by less than 20%, while in time it more than doubles",
        lambda r: (v := [x for k, x in R(r, "luck")["now"].items()]) and max(x["log"] for x in v) / min(x["log"] for x in v) < 1.2 and v[-1]["times_free"] > 2 * v[1]["times_free"]),
}  # fmt: skip


def span(values, digits=0):
    """The range of some values in words: "7 to 9", or "about 6" when both ends round to the same."""
    low, high = (f"{f(values):.{digits}f}" for f in (min, max))
    return f"about {low}" if low == high else f"{low} to {high}"


def percent(f, digits=0):
    return lambda r: f"{f(r):.{digits}%}"


def seconds(f, digits=0):
    return lambda r: f"{f(r):.{digits}f}"


def plain(f, digits=2):
    return lambda r: f"{f(r):.{digits}f}"


def times(f):
    """A log written as a share: 0.1 is 11%."""
    return lambda r: f"{np.exp(f(r)) - 1:.0%}"


NUMBERS = {
    "days_used": lambda r: str(len(r["neighbours"]["made"]["days"])),
    "weekdays": lambda r: span(np.unique([date.fromisoformat(d).weekday() for d in r["neighbours"]["made"]["days"]], return_counts=True)[1]),
    **{f"range_{k}": seconds(lambda r, s=s: np.exp(width(r)[s]), 1) for k, s in (("clear", "1–1.1"), ("middle", "1.25–1.5"), ("jam", "over 2.5"))},
    "days_left_out": lambda r: str(len(r["neighbours"]["made"]["left_out"])),
    "passages_million": lambda r: f"{R(r, 'neighbours')['passages'] / 1e6:.0f}",
    "timed": percent(lambda r: over_days(r, lambda v: sum(v["by_hour"]["timed"]) / sum(v["by_hour"]["planned"]))),
    "report_gap": seconds(lambda r: over_days(r, lambda v: v["report_gap"])),
    "hidden_45": seconds(lambda r: hidden_error(r, 1)), "hidden_105": seconds(lambda r: hidden_error(r, 3)), "hidden_45_nine": seconds(lambda r: hidden_error(r, 1, "nine")),
    "sections_shared": percent(lambda r: several_lines(r, "sections")), "buses_shared": percent(lambda r: several_lines(r, "buses")),
    **{f"line_{k}_s": seconds(lambda r, k=k: lines_q(r, k)) for k in ("hour", "day", "part")}, "line_hour_log": times(lambda r: lines_q(r, "hour", unit="log")),
    "line_hour_s_low": seconds(lambda r: lines_q(r, "hour", 1)), "line_hour_s_high": seconds(lambda r: lines_q(r, "hour", 3)),
    "line_share": percent(lambda r: lines_q(r, "share"), 1), "line_share_high": percent(lambda r: lines_q(r, "share", 3), 1),
    "lines_least_buses": lambda r: str(r["lines"]["made"]["settings"]["least_buses"]), "lines_least_places": lambda r: str(r["lines"]["made"]["settings"]["least_places"]),
    "hour_range": times(hour_range), "hour_range_all": times(lambda r: np.ptp([v["quantiles"][2] for v in R(r, "one_section")["shapes"]["by_hour"]])),
    **{f"condition_{k}": percent(lambda r, k=k: 1 - typical(r, k, "bus")) for k in (1, 3, 8)},
    **{f"part_{k}_{c}": (lambda r, k=k, c=c: f"{typical(r, k, c):.0%} ({typical(r, k, c, 1):.0%} to {typical(r, k, c, 3):.0%})") for k in (1, 3, 8) for c in ("hour", "day", "within", "bus")},
    "road_low_1": percent(lambda r: 1 - typical(r, 1, "bus", 3)), "road_high_1": percent(lambda r: 1 - typical(r, 1, "bus", 1)),
    "level_close_low": seconds(lambda r: at_level(r)[STATES[0]]["close"][2]), "level_close_high": seconds(lambda r: at_level(r)[STATES[3]]["close"][2]),
    **{f"level_{k}": (lambda r, k=k: span([at_level(r)[s][k][2] for s in STATES[:4]])) for k in ("between", "hour", "line")},
    "level_sections": lambda r: f"{at_level(r)['sections']:,}",
    "pred_gain_road": percent(lambda r: pred(r, "+ the road now") - pred(r, "line and hour"), 1), "pred_gain_ride": percent(lambda r: pred(r, "+ the ride so far") - pred(r, "line and hour"), 1),
    "pred_within_rest": lambda r: f"{max(pred_level(r, n, '+ ride, road and gap') for n in STATES[1:4]):.1%}",
    **{f"slow_{n}_{c}": (lambda r, l=l, c=c: f"{tail(r, 1, l, {'buses': 'slow_buses', 'days': 'slow_days'}[c]):.0f}") for n, l in (("jam", "over 2.5"), ("clear", "under 1.1")) for c in ("buses", "days")},
    "slow_jam_one": percent(lambda r: tail(r, 1, "over 2.5", "one_day")), "slow_clear_one": percent(lambda r: tail(r, 1, "under 1.1", "one_day")),
    "tail_same_n": lambda r: f"{R(r, 'tails')['1']['same_sections']['over 2.5']['sections']:,}",
    **{f"tail_same_{n}": seconds(lambda r, l=l: R(r, "tails")["1"]["same_sections"][l]["late_99"][2]) for n, l in (("jam", "over 2.5"), ("clear", "under 1.1"))},
    "double_1": percent(lambda r: 2 ** slope(r, 1) - 1), "double_3": percent(lambda r: 2 ** slope(r, 3) - 1), "known_error": lambda r: f"{100 * setting(r, 'largest_error_of_a_share'):.0f}", "least_pairs": lambda r: str(setting(r, "least_pairs_for_slope")),
    "slowest_over_quickest": lambda r: f"{setting(r, 'slowest_over_quickest'):g}",
    "gap_5": times(lambda r: over_days(r, lambda v: v["spread"]["by_gap"][0])), "gap_120": times(lambda r: over_days(r, lambda v: v["spread"]["by_gap"][7])),
    **{f"pilot_{n}_{w}": percent(lambda r, k=k, i=i: over_days(r, lambda v: v["road_link"][k][0][i])) for n, k in (("touching", "touching, downstream"), ("far", "over 8 km apart")) for w, i in (("clear", 0), ("jam", 3))},
    "same_bus_clear": plain(lambda r: over_days(r, lambda v: v["same_bus"]["estimate"][0])), "same_bus_slow": plain(lambda r: over_days(r, lambda v: v["same_bus"]["estimate"][8])),
    "again_found": lambda r: str(sum(v["found"] for v in R(r, "bends")["plain_behind"]["again"])), "again_again": lambda r: str(sum(v["again"] for v in R(r, "bends")["plain_behind"]["again"])),
    **{f"ahead_{kind}_{step}_{key}": f(lambda r, kind=kind, step=step, key=key, minus=minus: same_hour_ahead(r, kind, step)[key][2] - minus) for kind in ("queues", "straight") for step in ("slow", "jammed") for key, f, minus in (("same_hour", percent, 1), ("any_hour", percent, 1), ("over", percent, 0), ("over_high", percent, 0))},
    **{f"within_{u}_{c}": (lambda r, unit=unit, cell=cell: f"{within(r, unit, cell):.2f}") for u, unit in (("class", "seconds"), ("road", "seconds from the road around")) for c, cell in (("clear", "clear–clear"), ("slow", "slow–slow"), ("jam", "jammed–jammed"))},
    **{f"within_far_{u}_jam": (lambda r, unit=unit: f"{within(r, unit, 'jammed–jammed', kind='far'):.2f}") for u, unit in (("class", "seconds"), ("road", "seconds from the road around"))},
    **{f"within_60_{u}": (lambda r, unit=unit: f"{60 * within(r, unit, 'jammed–jammed', 'slope'):.0f}") for u, unit in (("class", "seconds"), ("road", "seconds from the road around"))},
    **{f"ahead_{p[:4]}_{w[:4]}": percent(lambda r, p=p, w=w: ahead(r, p, "share", w)) for p in ("all", "clear", "slow", "jammed") for w in ("usual", "half hour before", "both")},
    **{f"ahead_{p[:4]}_{w[:4]}_s": seconds(lambda r, p=p, w=w: ahead(r, p, "error_s", w), 1) for p in ("all", "jammed") for w in ("nothing", "usual", "half hour before", "both", "floor")},
    **{f"ahead_{p[:4]}_beats": percent(lambda r, p=p: (R(r, "hour_or_before")["all"] if p == "all" else R(r, "hour_or_before")["by_before"][p])["before_beats_usual"]) for p in ("all", "jammed")},
    **{f"lim_{p[:4]}_{w[:4]}_{k}": (percent(lambda r, p=p, w=w, k=k: lim(r, p, w, k), 1) if k == "pass" else seconds(lambda r, p=p, w=w, k=k: lim(r, p, w, k))) for p in ("all", "clear", "jammed") for w in ("usual", "half hour before", "both") for k in ("pass", "height", "late")},
    **{f"ahead_{p[:4]}_{w[:5]}": percent(lambda r, p=p, w=w: ahead(r, p, "share", w)) for p in ("all", "jammed") for w in ("neighbour before", "itself and neighbour")},
    **{f"within_part_{c}_{k}": (lambda r, c=c, k=k: f"{R(r, 'within_levels')['checks']['part_against_chance'][c][k]:.2f}") for c in ("clear", "slow", "jammed") for k in ("sd_z", "sd_z_halves")},
    **{f"within_part_{c}_{k}": percent(lambda r, c=c, k=k: R(r, "within_levels")["checks"]["part_against_chance"][c][k]) for c in ("clear", "slow", "jammed") for k in ("beyond_2", "beyond_2_halves")},
    **{f"within_part_{c}_share": percent(lambda r, c=c: 1 - ((v := R(r, "within_levels")["checks"]["part_against_chance"][c])["sd_z_halves"] / v["sd_z"]) ** 2) for c in ("clear", "slow", "jammed")},
    **{f"within_part_{c}_pairs": (lambda r, c=c: str(R(r, "within_levels")["checks"]["part_against_chance"][c]["pairs"])) for c in ("clear", "slow", "jammed")},
    **{f"within_bypart_{c}_{p}": (lambda r, c=c, p=p: f"{R(r, 'within_levels')['checks']['by_part'][c][p][2]:.2f}") for c in ("clear", "slow", "jammed") for p in ("morning", "noon", "afternoon")},
    "within_bypart_jam_pairs": lambda r: str(R(r, "within_levels")["checks"]["by_part"]["jammed"]["pairs"]),
    **{f"noise_{k.replace('/', '_')}_{lvl}": percent(lambda r, k=k, lvl=lvl: R(r, "neighbour_noise")["directions"]["next"]["by_least"][k][lvl][2]) for k in ("6/6", "6/taken", "10/10", "10/3") for lvl in ("clear", "heavy")},
    **{f"noise_{k.replace('/', '_')}_heavy_q{j}": percent(lambda r, k=k, j=j: R(r, "neighbour_noise")["directions"]["next"]["by_least"][k]["heavy"][j]) for k in ("6/6", "6/taken") for j in (1, 3)},
    "noise_pairs_6": lambda r: str(R(r, "neighbour_noise")["directions"]["next"]["by_least"]["6/6"]["pairs"]),
    "noise_pairs_10": lambda r: str(R(r, "neighbour_noise")["directions"]["next"]["by_least"]["10/10"]["pairs"]),
    **{f"noise_buses_{i}": percent(lambda r, i=i: R(r, "neighbour_noise")["directions"]["next"]["by_buses"][i]["heavy"][2]) for i in (0, -1)},
    **{f"noise_both_{k}": percent(lambda r, k=k: R(r, "neighbour_noise")["both_ways"][k][2]) for k in ("next", "before")},
    "noise_both_pairs": lambda r: str(R(r, "neighbour_noise")["both_ways"]["pairs"]),
    "noise_before_more": percent(lambda r: R(r, "neighbour_noise")["both_ways"]["before_more"]),
    "secerr_sd": seconds(lambda r: R(r, "section_error")["sd"][2]),
    **{f"secerr_q{j}": seconds(lambda r, j=j: R(r, "section_error")["sd"][j]) for j in (1, 3)},
    "secerr_one_end": seconds(lambda r: R(r, "section_error")["sd_one_end"][2]),
    "secerr_corr": lambda r: f"{R(r, 'section_error')['correlation']:.2f}",
    "secerr_sections": lambda r: f"{R(r, 'section_error')['sections']:,}",
    "secerr_buses": lambda r: f"{R(r, 'section_error')['buses_used']:,}",
    **{f"secerr_close_{i}": seconds(lambda r, n=n: R(r, "by_congestion")["1_split"]["by_state"][n]["close"][2]) for i, n in ((0, "under 1.1"), (3, "1.5–1.8"), (5, "over 2.5"))},
    **{f"secerr_share_{i}": percent(lambda r, n=n: (R(r, "section_error")["sd"][2] / R(r, "by_congestion")["1_split"]["by_state"][n]["close"][2]) ** 2) for i, n in ((0, "under 1.1"), (3, "1.5–1.8"), (5, "over 2.5"))},
    **{f"ta_{c[:3].replace('.', '').replace('–', '')}_{k}{w}": seconds(lambda r, c=c, k=k, w=w: R(r, "tails_around")["same_sections"][c][k + w][2]) for c in ("2.5–3.5", "3.5–5", "over 5", "under 1.1") for k in ("late_99", "early_95", "early_99", "q50") for w in ("", "_around")},
    **{f"ta_{c[:3].replace('.', '').replace('–', '')}_sections": (lambda r, c=c: str(R(r, "tails_around")["same_sections"][c]["sections"])) for c in ("2.5–3.5", "3.5–5", "over 5")},
    **{f"ta_{c[:3].replace('.', '').replace('–', '')}_lean{w}": (lambda r, c=c, w=w: f"{R(r, 'tails_around')['same_sections'][c]['lean' + w][2]:+.2f}") for c in ("under 1.1", "2.5–3.5", "over 5") for w in ("", "_around")},
    **{f"ta_{c[:3].replace('.', '').replace('–', '')}_near{w}": percent(lambda r, c=c, w=w: R(r, "tails_around")["same_sections"][c]["near" + w][2], 1) for c in ("2.5–3.5",) for w in ("", "_around")},
    **{f"fs_{fam}_{n}_{q}": seconds(lambda r, fam=f2, n=n2, q=i: R(r, "families")["1"]["by_state"][n]["raw_off"][1][q] if fam is None else R(r, "families")["1"]["by_state"][n]["families"][fam]["seconds_off"][1][q]) for fam, f2 in (("one", "lognormal"), ("two", "two lognormals"), ("own", None)) for n, n2 in (("jam", "over 2.5"), ("clear", "under 1.1")) for q, i in (("q95", 3), ("q99", 4), ("q05", 1), ("q01", 0))},
    "within_agree": lambda r: f"{R(r, 'within_levels')['checks']['halves']['agree']:.2f}",
    **{f"ahead_{kind}_{step}_s": (lambda r, kind=kind, step=step: f"{same_hour_ahead(r, kind, step)['seconds'][2]:.0f}") for kind in ("queues", "straight") for step in ("slow", "jammed")},
    "again_all": percent(lambda r: again(r, "plain_behind")[1]), "change_middle": plain(lambda r: np.median(R(r, "luck")["change"])),
    "luck_1": plain(lambda r: R(r, "one_section")["runs"]["1"]["all"]["bus"][0] ** 0.5), "luck_8": plain(lambda r: R(r, "one_section")["runs"]["8"]["all"]["bus"][0] ** 0.5),
    "luck_8_alone": plain(lambda r: (R(r, "one_section")["runs"]["1"]["all"]["bus"][0] / 8) ** 0.5),
    "bunching": percent(lambda r: (v := R(r, "one_section")["lines"])["g_same"] / v["g_other"] - 1),
    "spread_clear": plain(lambda r: list(R(r, "families")["1"]["by_state"].values())[0]["log_spread"][1]), "spread_jam": plain(lambda r: list(R(r, "families")["1"]["by_state"].values())[-1]["log_spread"][1]),
    "skew_clear": lambda r: f"{list(R(r, 'families')['1']['by_state'].values())[0]['log_skew'][1]:+.2f}", "skew_jam": lambda r: f"{list(R(r, 'families')['1']['by_state'].values())[-1]['log_skew'][1]:+.2f}",
    **{f"same_{c}_{w}": (lambda r, c=c, i=i: f"{clear_and_jam(r)[c][i]:{'+.2f' if c == 'skew' else '.2f'}}") for c in ("spread", "skew") for w, i in (("clear", 0), ("jam", 1))},
    "same_sections": lambda r: str(clear_and_jam(r)["stretches"]), "same_wider": percent(lambda r: clear_and_jam(r)["wider"]), "same_more_fast": percent(lambda r: clear_and_jam(r)["more_fast"]),
    **{f"level_off_any_{w}": (lambda r, i=i: f"{100 * off(by_level(r)[i], 'no family (smoothed)'):.1f}") for w, i in (("clear", 0), ("jam", -1))},
    "three_spread": lambda r: " to ".join(f"{f(v['log_spread'][1] for v in R(r, 'families')['3']['by_state'].values()):.2f}" for f in (min, max)),
    **{f"off_{k}_{w}": (lambda r, n=n, i=i: f"{100 * off(states(r)[i], n):.1f}") for k, n in (("one", "lognormal"), ("two", "two lognormals"), ("any", "no family (smoothed)")) for w, i in (("clear", 0), ("jam", -1))},
    **{f"early_{k}": (lambda r, n=n: f"{100 * early(states(r)[-1], n, 6):.1f}") for k, n in (("one", "lognormal"), ("two", "two lognormals"))},
    **{f"tail_{k}_{s}_{key}": seconds(lambda r, k=k, s=s, key=key: tail(r, k, NAME[s], key)) for k in (1, 3, 8) for s in ("clear", "jam", "heavy") for key in ("late_95", "late_99", "early_95", "early_99", "median") if not (k == 8 and s == "jam")},
    **{f"limit_{k}_{s}_{n}": percent(lambda r, k=k, s=s, st=st: limit(r, k, NAME[s], st)) for k in (1, 3) for s in ("clear", "jam") for n, st in (("section", "the section"), ("hour", "the half hour"), ("last", "the last buses"), ("level", "the level"), ("line", "level and line"))},
    **{f"how_late_{k}_{n}": seconds(lambda r, k=k, st=st: limit(r, k, "over 2.5", st, "how_late")) for k in (1, 3) for n, st in (("hour", "the half hour"), ("last", "the last buses"), ("level", "the level"))},
    **{f"differs_{k}_{w[:4]}_{key}_{s}": seconds(lambda r, k=k, w=w, key=key, s=s: differs(r, k, w, NAME[s], key)) for k in (1, 3) for w in ("line", "half hour") for key in ("median", "limit_95") for s in ("clear", "jam")},
    **{f"differs_{k}_{w[:4]}_top_jam": seconds(lambda r, k=k, w=w: differs(r, k, w, "over 2.5", "limit_95", 4)) for k in (1, 3) for w in ("line", "half hour")},
    **{f"ridge_{e}_{n}": (lambda r, e=e, f=f: " to ".join(f"{v:.0f}" for v in ridge_q95(r, e, f))) for e in (0, 1, 2) for n, f in (("last", "the last buses"), ("hour", "the hour"), ("line", "the line"), ("ride", "its ride so far"), ("gap", "the gap"))},
    **{f"usable_{w[:4]}_{s}_{k}": seconds(lambda r, w=w, s=s, k=k: usable(r, w, NAME[s], k)) for w in ("lines", "half hours") for s in ("clear", "jam") for k in ("true_s", "noise_s", "buses_s")},
    **{f"usable_{w[:4]}_{s}_share": percent(lambda r, w=w, s=s: usable(r, w, NAME[s], "share"), 1) for w in ("lines", "half hours") for s in ("clear", "jam")},
    **{f"usable_{w[:4]}_{s}_helps": percent(lambda r, w=w, s=s: usable(r, w, NAME[s], "helps")) for w in ("lines", "half hours") for s in ("clear", "jam")},
    "usable_half_worse": lambda r: span([100 * (1 - usable(r, "half hours", s, "helps")) for s in ("1.1–1.25", "1.25–1.5", "1.5–1.8", "1.8–2.5", "over 2.5")]) + "%",
    "least_in_half_hour": lambda r: str(r["by_congestion"]["made"]["settings"]["least_in_half_hour"]),
    **{f"pred_{k}": (lambda r, k=k: str(r["predict"]["made"]["settings"][k])) for k in ("road_buses", "sections_before", "sections_before_from", "least_buses", "least_buses_per_half")},
    **{f"late_s_{k}": (lambda r, n=n: f"{states(r)[-1]['families'][n]['seconds_off'][1][3]:.0f}") for k, n in (("one", "lognormal"), ("two", "two lognormals"))},
    "road_real": lambda r: f"{100 * _bus(r, 1)['all']['road']['real_sd']:.0f}", "road_chance": lambda r: f"{100 * _bus(r, 1)['all']['road']['chance_sd']:.0f}",
    "line_real": lambda r: f"{100 * _bus(r, 1)['by_level']['line']['under 1.25']['real_sd']:.1f}", "line_chance": lambda r: f"{100 * _bus(r, 1)['by_level']['line']['under 1.25']['chance_sd']:.1f}",
    **{f"{n}_clear": (lambda r, n=n: f"{100 * abs(np.expm1(_bus(r, 1)['by_level'][n]['under 1.25']['q'][2])):.0f}%") for n in ("near", "far", "close")},
    "near_clear_s": lambda r: f"{abs(_bus(r, 1)['by_level']['near_s']['under 1.25'][2]):.0f}",
    **{f"{n}_clear_8_s": (lambda r, n=n: f"{abs(_bus(r, 8)['by_level'][f'{n}_s']['under 1.25'][2]):.0f}") for n in ("near", "far")},
    "near_same_low": lambda r: f"{-100 * np.expm1(_bus(r, 1)['same_stretches']['near']['over 1.8']['low']):.0f}%",
    "near_same_up": lambda r: f"{abs(v):.1f}% {'slower' if v > 0 else 'faster'}" if abs(v := 100 * np.expm1(_bus(r, 1)["same_stretches"]["near"]["over 1.8"]["up"])) >= 0.05 else "no faster",
    "ride_same_up": lambda r: f"{v:.1%}" if abs(v := _bus(r, 1)["same_stretches"]["ride"]["over 1.8"]["up"]) >= 0.0005 else "nothing",
    "ride_8_min": lambda r: f"{_bus(r, 8)['by_level']['median_s']['under 1.25'][2] / 60:.0f}",
    "normal_99": lambda r: " to ".join(f"{f(v['families']['normal']['over'][4] for v in states(r)) * 100:.1f}" for f in (min, max)),
    "late_one": lambda r: " to ".join(f"{f(v['families']['lognormal']['over'][3] for v in states(r)) * 100:.1f}" for f in (min, max)),
    "groups_apart": lambda r: " to ".join(f"{R(r, 'two_groups')['seconds_apart'][i]:.0f}" for i in (0, 2)),
    "same_more": lambda r: f"{100 * (R(r, 'two_groups')['same_luck']['after_slow'] - R(r, 'two_groups')['same_luck']['after_quick']):.0f}",
    **{f"pair_{k}": (lambda r, i=i: f"{round(np.mean(R(r, 'lights')['all']['correlation'][i]), 2) + 0:.2f}") for k, i in (("now", slice(0, 1)), ("half", slice(5, 6)), ("cycle", slice(10, 12)), ("off", slice(16, 17)))},
    "cycle_usual": lambda r: " to ".join(str(10 * int(np.searchsorted(np.cumsum(c := np.array(R(r, "lights")["cycles"])), q * c.sum()))) for q in (0.1, 0.9)),
    "gap_3": seconds(lambda r: R(r, "one_section")["timing"]["gaps"]["1"]["gap"][3]),
    **{f"scatter_{n}": (lambda r, g=g: f"{R(r, 'arrivals')['scatter'][g]['ratio'][2] - 1:.0%}") for n, g in (("all", "all"), ("short", "up to 75 s"), ("long", "over 120 s"))},
    **{f"shared_error_{i}": (lambda r, i=i: f"{np.sqrt(max((v := R(r, 'one_section')['timing']['shared_stop'])['one_apart'][i][0] - v['next'][i][0], 0)):.0f}") for i in (5, 6)},
    "spread_minute": lambda r: f"{np.expm1(np.sqrt(R(r, 'one_section')['timing']['gaps']['1']['log_var'][3][0])):.0%}",
    "long_gap_share": lambda r: f"{sum(R(r, 'one_section')['timing']['gaps']['1']['share'][5:]):.0%}",
    "arrival_days": lambda r: str(len(r["arrivals"]["made"]["days"])), "braking": lambda r: f"{r['arrivals']['made']['settings']['braking_m_s2']:g}",
    "arrival_old": plain(lambda r: arrival(r, "end_there_old"), 1), "arrival_new": plain(lambda r: arrival(r, "end_there_new"), 1), "arrival_next": seconds(lambda r: arrival(r, "there_new")),
    "arrival_low": seconds(lambda r: arrival(r, "end_there_new", 1)), "arrival_high": seconds(lambda r: arrival(r, "end_there_new", 3)), "arrival_error": seconds(lambda r: R(r, "arrivals")["end_there_new"]["typical_error"]),
    "rise": lambda r: str(r["bends"]["made"]["settings"]["rise"]),
}  # fmt: skip
# Counts given in the captions of chapters 1 and 2.
NUMBERS |= {
    "hidden_reports": lambda r: f"{sum(h['n'] for v in used_days(r) for h in v['hidden']):,}",
    "lines_sample": lambda r: f"{len(R(r, 'lines')['halves']):,}",
    "example_buses": lambda r: f"{len(R(r, 'one_section')['example']['t']):,}",
}


def _and(items):
    items = list(items)
    return ", ".join(items[:-1]) + " and " + items[-1] if len(items) > 1 else items[0]


def _family_example(r, kind):
    """The section and levels of congestion of one row of the family-example figure: the clearest, one in between and the most congested (as the figure picks them)."""
    rows = R(r, "families")["1"]["examples"][kind]
    picked = rows[0], rows[len(rows) // 2], rows[-1]
    return f"{picked[0]['metres']:.0f} m long, at a congestion of {_and(v['state'] for v in picked)}, with {_and(f'{v['n']:,}' for v in picked)} buses"


def _groups_hours(r):
    """The hours of the two-groups-hours figure, picked as the figure picks them: their congestion and number of buses."""
    every = R(r, "two_groups")["by_hour"]
    rows = [every[i] for i in np.unique(np.linspace(0, len(every) - 1, min(len(every), 5)).round().astype(int))]
    return f"the typical congestion of the half hour was {_and(f'{v['now']:.2f}' for v in rows)}, and the numbers of buses were {_and(f'{v['buses']:,}' for v in rows)}"


# Counts and descriptions given in the captions of chapter 2, sections 2.4 to 2.8.
NUMBERS |= {
    "fam_ex_typical": lambda r: _family_example(r, "typical"),
    "fam_ex_busiest": lambda r: _family_example(r, "busiest"),
    "groups_cases": lambda r: f"{len(R(r, 'two_groups')['apart_and_share']):,}",
    "groups_hours": _groups_hours,
    "cycle_sections": lambda r: f"{int(sum(R(r, 'lights')['cycles'])):,}",
}

NUMBERS |= {
    "stop_days": lambda r: str(len(r["stop_bounds"]["made"]["days"])),
    "stop_reports": lambda r: f"{R(r, 'stop_bounds')['test']['standing']['reports'] + R(r, 'stop_bounds')['test']['moving']['reports']:,}",
}

# Counts given in the captions of chapter 4: the days on which each pilot measurement could be made.
NUMBERS |= {
    "road_link_days": lambda r: str(sum("road_link" in v for v in R(r, "foundations")["days"].values())),
    "same_bus_days": lambda r: str(sum("same_bus" in v for v in R(r, "foundations")["days"].values())),
}


# Numbers given in the captions and text of chapter 7: the top class of the previous buses, the fewest buses behind a point, and the sections compared.
NUMBERS |= {
    "luck_sections": lambda r: f"{len(R(r, 'luck')['change']):,}",
}



def in_words(n):
    return ["no", "one", "two", "three", "four", "five", "six"][n] if n <= 6 else str(n)


# Counts in words, and the slopes of the examples of chapter 6, of which there can be fewer than six.
NUMBERS |= {
    "both_gaps": lambda r: in_words(len(R(r, "stop_error")["both_gaps"])),
    "meet_pairs": lambda r: in_words(len(R(r, "roads_that_meet")["examples"])),
    "meet_slopes": lambda r: _and(f"({'abcdef'[i]}) {v['slope_clear']:+.2f} to {v['slope_slow']:+.2f}" for i, v in enumerate(R(r, "roads_that_meet")["examples"])),
}

# Chapter 3: how much single buses scatter, worked out from the gap between the averages' answer and the pairs' at each number of buses.

# Section 2.2: the same time of day against the same congestion, in seconds on the typical section.
NUMBERS |= {
    **{f"same_{w}_{s}": seconds(lambda r, way=way, level=level: same_way(r, level)[way]["off"][2]) for w, way in (("hour", "time of day"), ("level", "congestion")) for s, level in (("clear", "under 1.1"), ("middle", "1.25–1.5"), ("heavy", "1.8–2.5"), ("jam", "over 2.5"))},
    "same_hour_jam_above": seconds(lambda r: same_way(r, "over 2.5")["time of day"]["above"][2]),
    "same_level_jam_closer": percent(lambda r: same_way(r, "over 2.5")["closer"]),
    **{f"spread_{w}_{s}": seconds(lambda r, way=way, level=level: same_way(r, level)[way]["spread"][2]) for w, way in (("hour", "time of day"), ("level", "congestion")) for s, level in (("clear", "under 1.1"), ("jam", "over 2.5"))},
    **{f"less_spread_{s}": percent(lambda r, level=level: same_way(r, level)["less_spread"]) for s, level in (("clear", "under 1.1"), ("jam", "over 2.5"))},
}
NUMBERS |= {
    f"next_{name}{at}": percent(lambda r, steps=steps, level=level, i=i: nearby(r, steps)[level]["over18"][i])
    for name, steps, level in (("clear", "1", "1.1–1.25"), ("jam", "1", "over 2.5"), ("two_jam", "2", "over 2.5"), ("eight_jam", "8", "over 2.5"), ("far_clear", "0", "1.1–1.25"), ("far_jam", "0", "over 2.5"))
    for at, i in (("", 2), ("_low", 1), ("_high", 3))
}
NUMBERS |= {"next_hours_most": percent(lambda r: max(abs(x["ratio"][2] - 1) for v in R(r, "next_section")["less_morning"].values() for x in v.values()))}
NUMBERS |= {"next_times": lambda r: f"{nearby(r, "1")["over 2.5"]["over18"][2] / nearby(r, "1")["1.1–1.25"]["over18"][2]:.0f}"}
NUMBERS |= {
    **{f"still_{t}": percent(lambda r, i=i: R(r, "later")["same"]["over 2.5"]["over18"][i][2]) for i, t in enumerate((30, 60, 120, 240))},
    **{f"still_{part}_{t}": percent(lambda r, t=t, k=k: R(r, "later")["parts"][str(t)]["afternoon"]["over 2.5"][k][2]) for t in (60, 120) for part, k in (("morning", "over18"), ("afternoon", "over18_late"))},
    "afternoon_jams": lambda r: str(R(r, "later")["parts"]["60"]["afternoon"]["over 2.5"]["sections"]),
    "class_width_minute": lambda r: f"{60 * ((v := r['later']['made']['settings']['states'])[1] - v[0]):.0f}",  # seconds that the class 1.1 to 1.25 spans on a section with a free road of a minute
    "still_any": percent(lambda r: R(r, "later")["same"]["over 2.5"]["any"][2]),
    **{f"still_hour_{t}": percent(lambda r, i=i: R(r, "later")["same"]["over 2.5"]["hour"][i][2]) for i, t in enumerate((30, 60, 120, 240))},
    **{f"still_beyond_{t}": (lambda r, i=i: f"{100 * R(r, 'later')['same']['over 2.5']['beyond'][i][2]:.0f}") for i, t in enumerate((30, 60, 120, 240))},
    **{f"still_beyond_60_q{j}": (lambda r, j=j: f"{100 * R(r, 'later')['same']['over 2.5']['beyond'][1][j]:.0f}") for j in (1, 3)},
    **{f"still_positive_{t}": percent(lambda r, i=i: R(r, "later")["same"]["over 2.5"]["beyond_positive"][i]) for i, t in enumerate((30, 60, 120, 240))},
    **{f"still_{part}_hour_{t}": percent(lambda r, t=t, k=k: R(r, "later")["parts"][str(t)]["afternoon"]["over 2.5"][k][2]) for t in (60, 120) for part, k in (("morning", "hour"), ("afternoon", "hour_late"))},
    **{f"still_{part}_beyond_{t}": (lambda r, t=t, k=k: f"{100 * R(r, 'later')['parts'][str(t)]['afternoon']['over 2.5'][k][2]:.0f}") for t in (60, 120) for part, k in (("morning", "beyond"), ("afternoon", "beyond_late"))},
    **{f"still_more_beyond_{t}_q{j}": (lambda r, t=t, j=j: f"{100 * R(r, 'later')['parts'][str(t)]['afternoon']['over 2.5']['more_beyond'][j]:+.0f}") for t in (60, 120) for j in (1, 2, 3)},
    **{f"still_level_{part}": (lambda r, k=k: f"{R(r, 'later')['parts']['60']['afternoon']['over 2.5'][k][2]:.2f}") for part, k in (("morning", "level"), ("afternoon", "level_late"))},
}
NUMBERS |= {"worst_section_min": lambda r: f"{R(r, 'same_hour')['example']['most_days'] / 60:.0f}"}


def central(s):
    """The sections (rows of latitude, longitude, share) that start in or next to central Tel Aviv: latitude 32.04 to 32.12, west of 34.86."""
    return (s[:, 0] >= 32.04) & (s[:, 0] < 32.12) & (s[:, 1] < 34.86)


def bad_day(r, day):
    return next(d for d in R(r, "disrupted_days")["days"] if d["date"] == day)


NUMBERS |= {
    **{f"bad_{name}": percent(lambda r, day=day: bad_day(r, day)["bad"], 1) for name, day in (("eve", "2026-10-26"), ("oct29", "2026-10-29"), ("sep8", "2026-09-08"), ("protest", "2026-10-07"), ("storm", "2026-12-02"), ("storm_after", "2026-12-03"), ("flood", "2026-12-06"), ("hanukkah", "2026-12-10"), ("election", "2026-10-27"))},
    **{f"bad_eve_{name}": percent(lambda r, f=f: f(np.array(R(r, "disrupted_days")["map"]["sections"], float))) for name, f in (
        ("centre_share", lambda s: central(s)[s[:, 2] >= 0.15].mean()), ("centre_sections", lambda s: central(s).mean()), ("centre", lambda s: (s[central(s), 2] >= 0.15).mean()), ("rest", lambda s: (s[~central(s), 2] >= 0.15).mean()))},
    "bad_stand_out": lambda r: str(len(R(r, "disrupted_days")["stand_out"])),
    "bad_hour_most": percent(lambda r: max(h for d in R(r, "disrupted_days")["days"] if d["ordinary"] for h in d["hours"] if h is not None), 1),
    "bad_less_99": (lambda r: f"{abs(R(r, 'disrupted_days')['tails']['without them']['d99'][2]):.1f}"),
    "bad_less_99_tenth": (lambda r: f"{-R(r, 'disrupted_days')['tails']['without them']['d99'][0]:.0f}"),
    "bad_less_99_others": (lambda r: f"{-R(r, 'disrupted_days')['tails']['without others']['d99'][0]:.0f}"),
}


def why(r, name):
    return R(r, "why_sections_differ")["measures"][name]


NUMBERS |= {
    **{f"why_{n}_{k.replace(' ', '_')}": percent(lambda r, n=n, k=k: why(r, n)["together"][k]["share"]) for n in ("clear", "jam", "jammed") for k in ("length", "length and lights", "without speed", "all")},
    **{f"why_clear_{w}": (lambda r, at=at: f"{next(g for g in why(r, 'clear')['by_lights'] if g['length'] == at and g['lights'] == 0)['q'][2]:.0f}") for w, at in (("short", 0), ("long", 4))},
    "lights_log_lower": percent(lambda r: 1 - R(r, "why_sections_differ")["spread"]["log_jam"]["often"]),
    **{f"why_{n}_real": percent(lambda r, n=n: why(r, n)["most"]) for n in ("clear", "jam", "jammed")},
    **{f"why_{n}_more": (lambda r, n=n: f"{why(r, n)['close_by']['more'][2]:.0f}") for n in ("clear", "jam")},
    **{f"why_{n}_often": percent(lambda r, n=n: why(r, n)["close_by"]["often"]) for n in ("clear", "jam", "jammed")},
    **{f"why_{n}_{c}": (lambda r, n=n, c=c: f"{why(r, n)['together']['without speed'][c]:.0f}") for n in ("clear", "jam") for c in ("miss", "miss_plain")},
    **{f"why_{n}_{lights}": (lambda r, n=n, lights=lights: f"{next(g for g in why(r, n)['by_lights'] if g['length'] == 1 and g['lights'] == lights)['q'][2]:.0f}") for n in ("clear", "jam") for lights in (0, 1, 2)},
}


NUMBERS |= {
    f"least_{name}{end}": (lambda r, state=state, family=family: f"{100 * R(r, 'families')['1']['by_state'][state]['families'][family]['off'][2]:.1f}")
    for name, state in (("clear", "under 1.1"), ("jam", "over 2.5")) for end, family in (("", "lognormal from a least time"), ("_plain", "lognormal"))
} | {"least_clear_share": percent(lambda r: R(r, "families")["1"]["by_state"]["under 1.1"]["families"]["lognormal from a least time"]["parameters"]["least time"][1])}


def just_before(r, name="all"):
    v = R(r, "tails_ahead")
    return (v["all"] if name == "all" else {**v["by_usual"], **v["by_hour"], **v["by_before"]}[name])["ways"]


def peaks(r, kind, level):
    return R(r, "tails_examples")["examples"][kind]["levels"][level]["spacing"]


LEAD = {"all": ("all", "all"), "jam": ("seen", "over 2.5"), "odd": ("unusual", "over 1.6"), "quick": ("unusual", "under 0.8")}


def lead(r, group):
    kind, name = LEAD[group]
    return R(r, "lead_time")[kind][name]


def lead_gain(r, group, minutes, way="seen", j=3):
    return 1 - lead(r, group)[f"loss_{way}"][R(r, "lead_time")["leads"].index(minutes)][j][2]


NUMBERS |= {f"lead_{g}_{way}_{m}": percent(lambda r, g=g, m=m, way=way: lead_gain(r, g, m, way)) for g in LEAD for m in (0, 10, 20, 30, 60, 90, 120, 180) for way in ("seen", "known")}
for _name, _at in {"late": lambda v, i, w: 100 * v["beyond"][i][w][3][2], "miss": lambda v, i, w: v["middle"][i][w][2], "range": lambda v, i, w: v["range"][i][w][2], "limit": lambda v, i, w: v["given"][i][w][3][2]}.items():
    NUMBERS |= {f"lead_{g}_{_name}_{way}_{m}": (lambda r, g=g, m=m, w=w, at=_at, d=1 if _name in ("late", "miss") else 0: f"{at(lead(r, g), R(r, 'lead_time')['leads'].index(m), w):.{d}f}") for g in LEAD for m in (0, 30, 60, 120) for w, way in enumerate(("clock", "known", "seen"))}
NUMBERS |= {f"lead_{g}_share": percent(lambda r, g=g: lead(r, g)["buses"][0] / lead(r, "all")["buses"][0], 1) for g in LEAD}
NUMBERS |= {f"lead_{g}_sections": (lambda r, g=g: f"{lead(r, g)['sections']:,}") for g in LEAD}
NUMBERS |= {f"fits_{k}_off": seconds(lambda r, k=k: R(r, "tails_examples")["examples"][k]["off"], 0) for k in ("good", "middle", "bad")}
NUMBERS |= {f"fits_{k}_free": (lambda r, k=k: f"{R(r, 'tails_examples')['examples'][k]['free']:.0f}") for k in ("good", "middle", "bad")}
NUMBERS |= {f"fits_peaks_{n}_{key}": (lambda r, level=level, key=key, d=d: f"{peaks(r, 'bad', level)[key]:.{d}f}") for n, level in (("slow", "1.8–2.2"), ("jam", "2.7–3.3")) for key, d in (("seconds", 0), ("alike", 2))}
NUMBERS |= {f"fits_{a}_{b}_{end}_{q}": (lambda r, n=n, how=how, end=end, i=i: f"{100 * R(r, 'tails_examples')['ends'][n][how][end][i][2]:.1f}") for a, n in (("clear", "under 1"), ("jam", "over 2.5")) for b, how in (("one", "lognormal"), ("two", "two lognormals")) for end in ("early", "late") for q, i in ((1, 1), (5, 3))}


def fresh(r, group):
    return R(r, "jam_ahead")["groups"][group]


FRESH = {"seen": "seen, nearest", "both": "both, nearest", "known": "known", "seen_line": "seen, own line", "trend_line": "trend, own line", "waiting_line": "waiting, own line", "both_line": "both, own line"}
NUMBERS |= {f"fresh_{g}_{k}_{m}": percent(lambda r, g=g, w=w, i=i: 1 - fresh(r, g)["ways"][w]["loss_of_clock"][i][3][2]) for g in ("jam", "unusual", "slow", "all") for k, w in FRESH.items() for i, m in enumerate((0, 10, 20, 30, 60))}
NUMBERS |= {f"fresh_{g}_often_{m}": percent(lambda r, g=g, i=i: fresh(r, g)["against"]["both, nearest / seen, nearest"]["better"][i][3]) for g in ("jam", "unusual") for i, m in enumerate((0, 10, 20, 30, 60))}
NUMBERS |= {f"fresh_{g}_sections": (lambda r, g=g: f"{fresh(r, g)['sections']:,}") for g in ("jam", "unusual", "slow")} | {"fresh_jam_on": percent(lambda r: fresh(r, "jam")["on"][0])}


def formula(r):
    return R(r, "formula_day")


def formula_b(r, group, lead, j=2):
    return formula(r)["weights"][group][str(lead)]["b"][j]


def formula_bus(r, i, lead, start, end):
    """On the day of formula_day, for the i-th section of the stretch (from 1) and lead: per bus that started between `start` and `end` (hours), its time,
    the formula's value, the slow limit, the usual and the last 30 minutes, in minutes; and every bus of the day's time and slow limit."""
    m = formula(r)
    f = m["day"][str(m["keys"][i - 1])]
    hour, x = np.array(f["minute"]) / 60, np.array(f["seconds"]) / 60
    g = f[str(lead)]
    q = np.array(g["range"]) / 60
    some = (hour >= start) & (hour < end)
    return {"x": x[some], "formula": np.array(g["formula"])[some] / 60, "slow": q[some, 3], "middle": q[some, 2], "usual": np.array(g["usual"])[some] / 60,
            "seen": np.array(g["seen"])[some] / 60, "x_day": x, "slow_day": q[:, 3]}


def formula_beyond(r, i, lead, peak=True):
    """The share of the buses slower than the predicted slowest 5%, in the afternoon jam (15:30 to 17:30) or over the whole day."""
    v = formula_bus(r, i, lead, 15.5, 17.5)
    return float(np.mean(v["x"] > v["slow"])) if peak else float(np.mean(v["x_day"] > v["slow_day"]))


def formula_days(r, i):
    """The day's median time between 15:30 and 17:30 on the i-th section, every day's, and the share of days with a lower one."""
    m = formula(r)
    v = m["days"][str(m["keys"][i - 1])]
    med = np.array(v["median"]) / 60
    here = med[v["date"].index(m["date"])]
    return {"here": here, "all": med, "rank": float(np.mean(med < here)), "alike": int(np.sum((med >= 0.85 * here) & (med != here)))}


def formula_kept(r, lead, k):
    """In the sections that jam, the share of a deviation (in logs) that the buses kept, in class k of how much slower than usual the last 30 minutes were."""
    v = formula(r)["carry"]["jams"][str(lead)]
    return float(np.log(v["bus"][k]) / np.log(v["seen"][k]))


NUMBERS |= {f"formula_b_{g}_{m}": (lambda r, g=g, m=m: f"{formula_b(r, g, m):.2f}") for g in ("jams", "all") for m in (0, 10, 30, 60, 120, 180)}
NUMBERS |= {f"formula_sections_{g}": (lambda r, g=g: f"{formula(r)['weights'][g]['60']['sections']:,}") for g in ("jams", "all")}
NUMBERS |= {f"formula_more_{m}": (lambda r, m=m: f"{2 ** formula_b(r, 'jams', m) - 1:.0%}") for m in (10, 60, 120)}
NUMBERS |= {f"formula_top_seen": lambda r: f"{formula(r)['carry']['jams']['10']['seen'][-1]:.1f}"}
NUMBERS |= {f"formula_top_bus_{m}": (lambda r, m=m: f"{formula(r)['carry']['jams'][str(m)]['bus'][-1]:.2f}") for m in (10, 60, 120)}
NUMBERS |= {f"formula_line_top_{m}": (lambda r, m=m: f"{(v := formula(r)['carry']['jams'][str(m)])['seen'][-1] ** v['b']:.2f}") for m in (10, 60, 120)}
NUMBERS |= {f"formula_kept_{n}_{m}": percent(lambda r, k=k, m=m: formula_kept(r, m, k)) for n, k in (("small", 3), ("top", -1)) for m in (10, 60)}
NUMBERS |= {f"formula_peak_{i}_{m}": percent(lambda r, i=i, m=m: formula_beyond(r, i, m)) for i in (1, 2, 3) for m in (10, 60, 120)}
NUMBERS |= {f"formula_whole_{i}_{m}": percent(lambda r, i=i, m=m: formula_beyond(r, i, m, False), 1) for i in (1, 2, 3) for m in (10, 60, 120)}
NUMBERS |= {f"formula_peak_middle_{i}_{m}": (lambda r, i=i, m=m: f"{np.median(formula_bus(r, i, m, 15.5, 17.5)['middle']):.1f}") for i in (2, 3) for m in (10, 60, 120)}
NUMBERS |= {f"formula_peak_real_{i}": (lambda r, i=i: f"{np.median(formula_bus(r, i, 10, 15.5, 17.5)['x']):.1f}") for i in (2, 3)}
NUMBERS |= {f"formula_day_{i}_{k}": (lambda r, i=i, k=k: f"{formula_days(r, i)['here']:.1f}" if k == "here" else f"{formula_days(r, i)['rank']:.0%}" if k == "rank" else str(formula_days(r, i)["alike"])) for i in (2, 3) for k in ("here", "rank", "alike")}
NUMBERS |= {f"formula_day_{i}_{k}": (lambda r, i=i, f=f: f"{f(formula_days(r, i)['all']):.1f}") for i in (2, 3) for k, f in (("low", np.min), ("high", np.max))}
NUMBERS |= {"formula_days": lambda r: str(len(formula_days(r, 2)["all"]))}
for _name, _lead, _start, _key in (("before", 60, 16.0, "seen"), ("before_usual", 60, 16.0, "usual"), ("before_took", 60, 16.0, "x"), ("near_seen", 10, 16.5, "seen"), ("near_formula", 10, 16.5, "formula"), ("near_took", 10, 16.5, "x"), ("near_usual", 10, 16.5, "usual")):
    NUMBERS[f"formula_{_name}"] = lambda r, lead=_lead, start=_start, key=_key: f"{np.median(formula_bus(r, 2, lead, start, start + 0.5)[key]):.1f}"
NUMBERS |= {"formula_own_b_10": lambda r: f"{formula(r)['carry']['stretch'][str(formula(r)['keys'][1])]['10']['b']:.2f}"}
NUMBERS |= {f"formula_own_{k}": (lambda r, k=k: f"{formula(r)['carry']['stretch'][str(formula(r)['keys'][1])]['10'][k][-1]:.1f}") for k in ("seen", "bus")}


def length(r, rule):
    """jam_length, counted with blocks of 2 buses or more on all sections (all), on the sections of the check (two), or with blocks of 4 or more (four)."""
    m = R(r, "jam_length")
    return {"all": m, "two": m["check_same"], "four": m["check"]}[rule]


def lasting_at(r, rule, minutes, j=2):
    return np.array(length(r, rule)["lasting"])[j, minutes // 10]


def length_more(r, rule, d, key="more", j=2):
    return np.array(length(r, rule)[key]["30"])[j, R(r, "jam_length")["lasted"].index(d)]


def length_example(r, i):
    m = R(r, "jam_length")
    return m["examples"][str(m["examples_order"][i - 1])]


RULES = ("all", "two", "four")
NUMBERS |= {f"length_sections_{k}": (lambda r, k=k: f"{length(r, k)['sections']:,}") for k in RULES}
NUMBERS |= {f"length_jams_{k}": (lambda r, k=k: f"{length(r, k)['all_jams']:,}") for k in RULES}
NUMBERS |= {f"length_still_{k}_{t}": percent(lambda r, k=k, t=t: lasting_at(r, k, t)) for k in RULES for t in (10, 30, 60, 120)}
NUMBERS |= {f"length_still_{k}_30_q{q}": percent(lambda r, k=k, j=j: lasting_at(r, k, 30, j)) for k in RULES for q, j in ((1, 1), (3, 3))}
NUMBERS |= {f"length_ended_{k}": percent(lambda r, k=k: length(r, k)["ended"][2]) for k in RULES}
NUMBERS |= {f"length_median_{k}": (lambda r, k=k: f"{length(r, k)['median'][2]:.0f}") for k in RULES}
NUMBERS |= {f"length_more_{k}_{d}": percent(lambda r, k=k, d=d: length_more(r, k, d)) for k in RULES for d in (0, 30, 60, 120)}
NUMBERS |= {f"length_more_sections_{k}_{d}": (lambda r, k=k, d=d: f"{length(r, k)['more_sections']['30'][R(r, 'jam_length')['lasted'].index(d)]:,}") for k in RULES for d in (0, 30, 60, 120)}
points = lambda v: f"{int(round(100 * v))}".replace("-", "−")
NUMBERS |= {f"length_rise_{k}_{d}": (lambda r, k=k, d=d: points(length_more(r, k, d, "rise"))) for k in RULES for d in (30, 60, 120)}
NUMBERS |= {f"length_rise_{k}_60_q{q}": (lambda r, k=k, j=j: points(length_more(r, k, 60, "rise", j))) for k in RULES for q, j in ((1, 1), (3, 3))}
NUMBERS |= {f"length_rise_positive_{k}_60": percent(lambda r, k=k: length(r, k)["rise_positive"]["30"][R(r, "jam_length")["lasted"].index(60)]) for k in RULES}
NUMBERS |= {f"length_k_{k}": (lambda r, k=k: f"{length(r, k)['k'][2]:.2f}") for k in RULES}
NUMBERS |= {f"length_k_under_{k}": percent(lambda r, k=k: length(r, k)["k_under_1"]) for k in RULES}
NUMBERS |= {f"length_parts_sections_{k}": (lambda r, k=k: f"{length(r, k)['parts_sections']:,}") for k in RULES}
NUMBERS |= {f"length_{n}_{k}_{t}": percent(lambda r, k=k, n=n, t=t: np.array(length(r, k)["parts"][n])[2, t // 10]) for k in RULES for n in ("morning", "afternoon") for t in (30, 60, 120)}
NUMBERS |= {f"length_example_{i}_{t}": percent(lambda r, i=i, t=t: length_example(r, i)["lasting"][t // 10]) for i in (1, 2, 3) for t in (30, 60)}
NUMBERS |= {f"length_example_{i}_jams": (lambda r, i=i: str(length_example(r, i)["jams"])) for i in (1, 2, 3)}
NUMBERS |= {f"length_example_{i}_median": (lambda r, i=i: f"{length_example(r, i)['median']:.0f}") for i in (1, 2, 3)}


def left_at(r, rule, minutes, key="remaining", j=2):
    return np.array(length(r, rule)[key])[j, minutes // 10]


NUMBERS |= {f"left_{k}_{t}": percent(lambda r, k=k, t=t: left_at(r, k, t)) for k in RULES for t in (10, 30, 60, 120)}
NUMBERS |= {f"left_{k}_30_q{q}": percent(lambda r, k=k, j=j: left_at(r, k, 30, j=j)) for k in RULES for q, j in ((1, 1), (3, 3))}
NUMBERS |= {f"left_mean_{k}": (lambda r, k=k: f"{length(r, k)['exp_mean'][2]:.0f}") for k in RULES}
NUMBERS |= {f"left_mean_{k}_q{q}": (lambda r, k=k, j=j: f"{length(r, k)['exp_mean'][j]:.0f}") for k in RULES for q, j in ((1, 1), (3, 3))}
NUMBERS |= {f"left_off_{k}_{t}": (lambda r, k=k, t=t: points(left_at(r, k, t, "exp_off"))) for k in RULES for t in (10, 30, 60, 120)}
NUMBERS |= {f"left_off90_{k}_{t}": (lambda r, k=k, t=t: points(left_at(r, k, t, "exp_off_abs", 4))) for k in RULES for t in (30, 60, 120)}
NUMBERS |= {f"left_level_{k}_{n}_{t}": percent(lambda r, k=k, name=name, t=t: np.array(length(r, k)["remaining_levels"][name])[2, t // 10]) for k in RULES for n, name in (("light", "1.8–2.5"), ("middle", "2.5–3.5"), ("heavy", "over 3.5")) for t in (30, 60)}
NUMBERS |= {f"left_level_sections_{k}_{n}": (lambda r, k=k, name=name: f"{length(r, k)['remaining_levels_sections'][name]:,}") for k in RULES for n, name in (("light", "1.8–2.5"), ("middle", "2.5–3.5"), ("heavy", "over 3.5"))}
NUMBERS |= {f"left_heavy_{k}_{t}": (lambda r, k=k, t=t: points(length(r, k)["remaining_heavy"][str(t)][2])) for k in RULES for t in (30, 60)}
NUMBERS |= {f"left_heavy_{k}_30_q{q}": (lambda r, k=k, j=j: points(length(r, k)["remaining_heavy"]["30"][j])) for k in RULES for q, j in ((1, 1), (3, 3))}
NUMBERS |= {f"left_heavy_positive_{k}_{t}": percent(lambda r, k=k, t=t: length(r, k)["remaining_heavy_positive"][str(t)]) for k in RULES for t in (30, 60)}
NUMBERS |= {f"left_heavy_sections_{k}": (lambda r, k=k: f"{length(r, k)['remaining_heavy_sections']:,}") for k in RULES}
NUMBERS |= {f"left_example_{i}_{t}": percent(lambda r, i=i, t=t: length_example(r, i)["remaining"][t // 10]) for i in (1, 2, 3) for t in (30, 60)}
NUMBERS |= {f"left_example_{i}_{n}_30": percent(lambda r, i=i, name=name: length_example(r, i)["remaining_levels"][name][3]) for i in (2, 3) for n, name in (("light", "1.8–2.5"), ("heavy", "over 3.5"))}


def fine(r):
    return R(r, "fine_levels")


FINE = {"15": "within 15 min", "5": "within 5 min"}
NUMBERS |= {f"fine_change_{w}": (lambda r, way=way: f"{fine(r)['matched'][way]['change'][2]:.3f}".replace("-", "−")) for w, way in FINE.items()}
NUMBERS |= {f"fine_lower_{w}": percent(lambda r, way=way: fine(r)["matched"][way]["lower"]) for w, way in FINE.items()}
NUMBERS |= {f"fine_clearly_{w}": percent(lambda r, way=way: fine(r)["matched"][way]["clearly_now"]) for w, way in FINE.items()}
NUMBERS |= {"fine_clearly_half": percent(lambda r: fine(r)["matched"]["within 5 min"]["clearly_then"]), "fine_cases": lambda r: str(fine(r)["matched_cases"]),
            "fine_sections": lambda r: str(fine(r)["sections"]), "fine_buses": percent(lambda r: fine(r)["buses"] / fine(r)["buses_all"]),
            "fine_gain_half": lambda r: f"{fine(r)['by_way']['half hour']['gain'][2]:.3f}"}
NUMBERS |= {f"fine_example_{k}_{w}": (lambda r, k=k, lv=lv, way=way: f"{fine(r)['examples'][k][way][lv]['gain']:.3f}") for k, lv in (("typical", "1.25–1.5"), ("busiest", "1.5–1.8")) for w, way in (("half", "half hour"), ("5", "within 5 min"))}


def heavy_off(r, family, j=4, state="over 2.5"):
    """By how many seconds a family puts a percentile off on the typical section."""
    return R(r, "more_families")["by_state"][state]["families"][family]["seconds_off"][1][j]


HEAVY = {"student": "log Student", "logistic": "log-logistic", "laplace": "log-Laplace", "one": "lognormal", "two": "two lognormals", "gammas": "two gammas", "general": "generalised gamma", "burr": "Burr", "pareto": "lognormal with a Pareto end", "logpareto": "lognormal with a log-Pareto end", "fitted": "lognormal with a fitted end", "rounds": "driving and rounds of a light"}
NUMBERS |= {f"heavy_{k}_q{q}": (lambda r, n=n, j=j: f"{heavy_off(r, n, j):.0f}") for k, n in HEAVY.items() for q, j in ((95, 3), (99, 4))}
NUMBERS |= {f"heavy_{k}_{what}": percent(lambda r, n=n, what=what: R(r, "more_families")["by_state"]["over 2.5"]["families"][n][what]) for k, n in HEAVY.items() for what in ("best", "beats_two")}
NUMBERS |= {f"heavy_raw_q{q}": (lambda r, j=j: f"{R(r, 'more_families')['by_state']['over 2.5']['raw_off'][1][j]:.0f}") for q, j in ((95, 3), (99, 4))}
NUMBERS |= {f"heavy_shape_{k}_{what}": (lambda r, s=s, what=what: f"{R(r, 'tail_shape')['0.05'][s][what][2]:.2f}".replace("-", "−")) for k, s in (("clear", "under 1.1"), ("jam", "over 2.5")) for what in ("log", "normal")}
NUMBERS |= {f"heavy_{k}_shape": (lambda r, n=n: f"{R(r, 'more_families')['by_state']['over 2.5']['families'][n]['parameters']['shape of the end'][1]:.2f}".replace("-", "−")) for k, n in (("logpareto", "lognormal with a log-Pareto end"), ("fitted", "lognormal with a fitted end"))}
NUMBERS |= {"heavy_power": (lambda r: f"{R(r, 'more_families')['by_state']['over 2.5']['families']['lognormal with a Pareto end']['parameters']['power'][1]:.0f}"), "heavy_round": (lambda r: f"{R(r, 'more_families')['by_state']['over 2.5']['families']['driving and rounds of a light']['parameters']['round, seconds'][1]:.0f}")}
NUMBERS |= {f"heavy_sections_{k}": (lambda r, s=s: f"{R(r, 'more_families')['by_state'][s]['cells']}") for k, s in (("jam", "over 2.5"), ("clear", "under 1.1"))}


NAMES_AHEAD = ("under 1", "1–1.25", "1.25–1.8", "1.8–2.5", "over 2.5")


def part_of_limit(r, name, way, j=4):
    """The typical error of a percentile as a part of the typical value of that percentile."""
    return just_before(r, name)[way]["off"][j][2] / R(r, "tails_ahead")["by_before"][name]["actual"][j][2]


AHEAD = {"clear": "under 1", "jam": "over 2.5", "all": "all", "six": "6:00–7:00", "late": "21:00–23:00", "below_usual": "under 0.8", "to_125": "1–1.25", "to_18": "1.25–1.8", "to_25": "1.8–2.5"}
ENDS_AHEAD = {"q01": 0, "q05": 1, "q50": 2, "q95": 3, "q99": 4}
NUMBERS |= {
    f"ahead_{a}_{b}_{c}_{q}": (lambda r, n=n, way=way, kind=kind, j=j, d=d: f"{(100 if kind == 'beyond' else 1) * just_before(r, n)[way][kind][j][2]:.{d}f}")
    for a, n in AHEAD.items()
    for b, way in {"clock": "clock, nearest", "one": "both, lognormal", "two": "both, two lognormals", "past": "both, nearest", "chance": "chance, nearest", "thirty": "last 30, nearest"}.items()
    for c, kind, d in (("off", "off", 0), ("beyond", "beyond", 1), ("away", "away", 0))
    for q, j in ENDS_AHEAD.items()
}
NUMBERS |= {f"ahead_{a}_took_{q}": (lambda r, n=n, j=j: f"{(R(r, 'tails_ahead')['all'] if n == 'all' else {**R(r, 'tails_ahead')['by_usual'], **R(r, 'tails_ahead')['by_hour'], **R(r, 'tails_ahead')['by_before']}[n])['actual'][j][2]:.0f}") for a, n in AHEAD.items() for q, j in ENDS_AHEAD.items()}
NUMBERS |= {f"ahead_{a}_gain_{w}_{q}": (lambda r, n=n, way=way, j=j: f"{100 * (1 - just_before(r, n)[way]['loss_of_clock'][j][2]):.0f}%") for a, n in AHEAD.items() for w, way in {"15": "last 15, nearest", "30": "last 30, nearest", "60": "last 60, nearest", "120": "last 120, nearest", "both": "both, nearest", "known": "known, nearest"}.items() for q, j in ENDS_AHEAD.items()}
NUMBERS |= {f"ahead_{a}_two_{name}_q99": (lambda r, n=n, at=at: f"{just_before(r, n)['both, two lognormals']['off'][4][at]:.0f}") for a, n in AHEAD.items() for name, at in (("quarter", 3), ("tenth", 4))}
NUMBERS |= {f"ahead_{a}_two_part_q99": percent(lambda r, n=n: part_of_limit(r, n, "both, two lognormals")) for a, n in AHEAD.items() if n in NAMES_AHEAD}
NUMBERS |= {"ahead_share": percent(lambda r: R(r, "tails_ahead")["share_of_buses"])}


def light_last(v):
    """light_groups.py: where the last junction with a light begins: the first of the lights less than 60 metres apart from the next, up to the last one."""
    at = v["lights"]
    i = len(at) - 1
    while i and at[i] - at[i - 1] < 60:
        i -= 1
    return at[i]


def light_before(v):
    stood, place = np.array(v["standing"]["slow"]), 20 * np.arange(len(v["standing"]["slow"])) + 10
    return stood[(place < light_last(v)) & (place > light_last(v) - 200)].sum() / stood.sum()


NUMBERS |= {"light_slow_n": lambda r: f"{R(r, 'light_groups')['groups']['slow']['buses']:,}", "light_last": lambda r: f"{light_last(R(r, 'light_groups')):.0f}"}
NUMBERS |= {f"light_fit_{k}_actual": (lambda r, n=n: f"{np.quantile(R(r, 'tails_examples')['examples']['bad']['levels'][n]['times'], 0.95, method='weibull'):.0f}") for k, n in (("slow", "1.8–2.2"), ("jam", "2.7–3.3"))}
NUMBERS |= {f"light_fit_{k}_{w}": (lambda r, n=n, how=how: f"{np.interp(0.95, (v := R(r, 'tails_examples')['examples']['bad']['levels'][n])[how], v['grid']):.0f}") for k, n in (("slow", "1.8–2.2"), ("jam", "2.7–3.3")) for w, how in (("one", "lognormal"), ("two", "two lognormals"))}
NUMBERS |= {f"light_stand_{k}": (lambda r, k=k: f"{sum(R(r, 'light_groups')['standing'][k]):.0f}") for k in ("slow", "clear")}


LEVELS = "levels to 7, any"
JAM_GROUPS = {"over": "seen, over 5", "low": "seen, 3.5–5", "hours": "jam hours", "ordinary": "ordinary", "unseen": "met, not seen"}
SIGN_GROUPS = {"over": "seen, over 5", "low": "seen, over 3.5"}


def extreme(r, group, lead):
    return R(r, "extreme_jams")["groups"][JAM_GROUPS[group]][str(lead)]


def jam_way(r, group, lead, way, what, j=3, q=2):
    """extreme_jams.py: a number of one way in one group, on the typical section (q = 2) or another; j: the percentile (3: the slowest 5%)."""
    v = extreme(r, group, lead)["ways"][way][what]
    return v[q] if what in ("whole", "whole_gain", "range") else v[j][q]


def signs(r, group, lead):
    return R(r, "jam_neighbours")["groups"][SIGN_GROUPS[group]][str(lead)]


def sign(r, group, lead, way):
    """jam_neighbours.py: how much lower the error over the whole distribution is with this sign, on the typical section."""
    return signs(r, group, lead)["ways"][way]["whole_added"][2]


def jam_case(r, i):
    """extreme_days.py: the buses of one day before which a jam was seen 10 minutes ahead, and what each way said for them."""
    d = R(r, "extreme_days")
    c, at = d["cases"][i], d["leads"].index(10)
    some = np.array(c["seen"][at], float) >= r["extreme_days"]["made"]["settings"]["extreme"]
    return c, np.array(c["seconds"])[some], {w: np.array(c["q"][k][at])[some] for k, w in enumerate(d["ways"])}


JAM_WAYS = {"clock": "clock", "formula": "formula", "levels": LEVELS, "first": "levels to 3.5, any"}
signed = lambda v, d=0: f"{100 * (round(v, d + 2) + 0.0):.{d}f}%".replace("-", "−")
NUMBERS |= {f"xjam_{g}_{w}_whole_{m}": (lambda r, g=g, way=way, m=m: f"{jam_way(r, g, m, way, 'whole'):.0f}") for g in JAM_GROUPS for w, way in JAM_WAYS.items() for m in (0, 10, 30, 60, 120)}
NUMBERS |= {f"xjam_{g}_{w}_gain_{m}": (lambda r, g=g, way=way, m=m: signed(jam_way(r, g, m, way, "gain"))) for g in JAM_GROUPS for w, way in JAM_WAYS.items() for m in (0, 10, 30, 60, 120)}
NUMBERS |= {f"xjam_{g}_{w}_wgain_{m}": (lambda r, g=g, way=way, m=m: signed(jam_way(r, g, m, way, "whole_gain"))) for g in JAM_GROUPS for w, way in JAM_WAYS.items() for m in (0, 10, 30, 60, 120)}
NUMBERS |= {f"xjam_{g}_{w}_wworst_{m}": (lambda r, g=g, way=way, m=m: signed(jam_way(r, g, m, way, "whole_gain", q=0))) for g in ("ordinary",) for w, way in JAM_WAYS.items() for m in (0, 10, 30, 60, 120)}
NUMBERS |= {f"xjam_{g}_{w}_worst_{m}": (lambda r, g=g, way=way, m=m: signed(jam_way(r, g, m, way, "gain", q=0))) for g in ("ordinary",) for w, way in JAM_WAYS.items() for m in (0, 10, 30, 60, 120)}
NUMBERS |= {f"xjam_{g}_{w}_late_{m}": (lambda r, g=g, way=way, m=m: f"{100 * jam_way(r, g, m, way, 'beyond'):.1f}%") for g in JAM_GROUPS for w, way in JAM_WAYS.items() for m in (0, 10, 30, 60, 120)}
NUMBERS |= {f"xjam_{g}_sections_{m}": (lambda r, g=g, m=m: f"{extreme(r, g, m)['sections']:,}") for g in JAM_GROUPS for m in (0, 10, 30, 60, 120)}
NUMBERS |= {f"xjam_often_{k}_{m}": (lambda r, n=n, m=m: f"{extreme(r, 'over', m)['by_buses'][n]['whole_beats_formula'][LEVELS]:.0%}") for k, n in (("few", "under 200"), ("many", "over 300")) for m in (0, 10)}
NUMBERS |= {"xjam_sections": lambda r: f"{R(r, 'extreme_jams')['sections']:,}", "xjam_regular_none": percent(lambda r: R(r, "extreme_jams")["regular"]["none"]), "xjam_regular_all": percent(lambda r: R(r, "extreme_jams")["regular"]["all"]), "xjam_regular_sections": lambda r: str(R(r, "extreme_jams")["regular"]["sections"])}


def jam_example(r, lead):
    return next(e for e in R(r, "extreme_jams")["examples"] if e["key"] == R(r, "extreme_jams")["shown"][1] and e["group"] == JAM_GROUPS["over"] and e["lead"] == lead)


NUMBERS |= {f"xjam_example_{w}_{m}": (lambda r, way=way, m=m: f"{jam_example(r, m)['whole'][R(r, 'extreme_jams')['ways'].index(way)]:.0f}") for w, way in JAM_WAYS.items() for m in (0, 10, 30)}
_minutes = lambda low, middle, high: f"{middle / 60:.1f} ({low / 60:.1f}–{high / 60:.1f})"  # of 5, 50 and 95%
NUMBERS |= {f"xday_{i}_took": (lambda r, i=i: f"{np.median(jam_case(r, i)[1]) / 60:.1f}") for i in range(11)}
NUMBERS |= {f"xday_{i}_took_range": (lambda r, i=i: _minutes(*np.quantile(jam_case(r, i)[1], (0.05, 0.5, 0.95)))) for i in range(11)}
NUMBERS |= {f"xday_{i}_{w}_range": (lambda r, i=i, way=way: _minutes(*np.median(jam_case(r, i)[2][way], 0))) for i in range(11) for w, way in JAM_WAYS.items()}
NUMBERS |= {f"xday_{i}_{w}": (lambda r, i=i, way=way: f"{np.median(jam_case(r, i)[2][way][:, 1]) / 60:.1f}") for i in range(11) for w, way in JAM_WAYS.items()}
NUMBERS |= {f"xday_{i}_late_{w}": (lambda r, i=i, way=way: f"{np.mean(jam_case(r, i)[1] > jam_case(r, i)[2][way][:, 2]):.0%}") for i in range(11) for w, way in JAM_WAYS.items()}
NUMBERS |= {f"xday_{i}_from_to": (lambda r, i=i: " to ".join(R(r, "extreme_days")["cases"][i]["stops"])) for i in range(11)}
NUMBERS |= {f"xday_{i}_free": (lambda r, i=i: f"{R(r, 'extreme_days')['cases'][i]['free']:.0f}") for i in range(11)}
NUMBERS |= {"xday_0_top": lambda r: f"{np.nanmax(np.array(R(r, 'extreme_days')['cases'][0]['seen'][0], float)):.0f}"}
NUMBERS |= {"xday_candidates": lambda r: str(R(r, "extreme_days")["candidates"])}
NUMBERS |= {f"sign_{g}_{w}_{m}": (lambda r, g=g, way=way, m=m: signed(sign(r, g, m, way), 1)) for g in SIGN_GROUPS for w, way in (("growing", "growing"), ("lasted", "lasted"), ("ahead", "ahead"), ("behind", "behind"), ("two", "two ahead"), ("else", "elsewhere")) for m in (0, 10, 20, 30, 60)}
NUMBERS |= {f"sign_{g}_{w}_whole_{m}": (lambda r, g=g, way=way, m=m: f"{signs(r, g, m)['ways'][way]['whole'][2]:.0f}") for g in SIGN_GROUPS for w, way in (("own", "own"), ("growing", "growing"), ("known", "known"), ("formula", "formula"), ("clock", "clock")) for m in (0, 10, 20, 30, 60)}
NUMBERS |= {f"sign_{g}_{w}_late_{m}": (lambda r, g=g, way=way, m=m: f"{100 * signs(r, g, m)['ways'][way]['beyond'][3][2]:.1f}%") for g in SIGN_GROUPS for w, way in (("own", "own"), ("growing", "growing"), ("formula", "formula")) for m in (0, 10, 20, 30, 60)}
NUMBERS |= {f"sign_{g}_beats_{m}": (lambda r, g=g, m=m: f"{signs(r, g, m)['ways']['growing']['whole_beats_formula']:.0%}") for g in SIGN_GROUPS for m in (0, 10, 20, 30, 60)}
NUMBERS |= {f"sign_{g}_sections_{m}": (lambda r, g=g, m=m: str(signs(r, g, m)["sections"])) for g in SIGN_GROUPS for m in (0, 60)}
NUMBERS |= {f"xjam_{g}_took_{m}": (lambda r, g=g, m=m: f"{extreme(r, g, m)['actual'][2][2]:.0f}") for g in JAM_GROUPS for m in (0, 10, 30, 60, 120)}


def worst(r, way, lead, what="beyond", j=3, group="worst, over 5"):
    """worst_jams.py: a number of one way on the typical section of a group; j: the limit (3: the slowest 5%, 4: 1%), None for a measure of the whole distribution."""
    v = R(r, "worst_jams")["groups"][group]["leads"][str(lead)][way][what]
    return v[2] if j is None else v[j][2]


WORST_WAYS, WORST_GROUPS = {"clock": "clock", "formula": "formula", "jams": "jam formula", "levels": "levels"}, {"": "worst, over 5", "mid_": "all, 5–7", "top_": "all, over 7"}
NUMBERS |= {f"worst_{k}{w}_late_{m}": percent(lambda r, g=g, way=way, m=m: worst(r, way, m, group=g), 1) for k, g in WORST_GROUPS.items() for w, way in WORST_WAYS.items() for m in (0, 10, 30)}
NUMBERS |= {f"worst_{k}{w}_early_{m}": (lambda r, g=g, way=way, m=m: f"{worst(r, way, m, 'shift', group=g):+.0f}".replace("-", "−")) for k, g in WORST_GROUPS.items() for w, way in WORST_WAYS.items() for m in (0, 10, 30)}
NUMBERS |= {f"worst_{w}_{what}_{m}": (lambda r, way=way, what=what, m=m: f"{worst(r, way, m, what, None):.0f}") for w, way in WORST_WAYS.items() for what in ("whole", "range") for m in (0, 10, 30)}
NUMBERS |= {f"worst_{w}_opt_{m}": percent(lambda r, way=way, m=m: R(r, "worst_jams")["groups"]["worst, over 5"]["leads"][str(m)][way]["optimistic"]) for w, way in WORST_WAYS.items() for m in (0, 10, 30)}
NUMBERS |= {f"worst_{k}sections": (lambda r, g=g: str(R(r, "worst_jams")["groups"][g]["sections"])) for k, g in {**WORST_GROUPS, "all_": "all, over 5"}.items()}
NUMBERS |= {f"worst_{n}": (lambda r, i=i: f"{R(r, 'worst_jams')['groups']['worst, over 5']['took'][i][2]:.0f}") for n, i in (("took", 2), ("slow", 3))} | {"worst_free": lambda r: f"{R(r, 'worst_jams')['groups']['worst, over 5']['free'][2]:.0f}", "worst_lost": lambda r: f"{R(r, 'worst_jams')['groups']['worst, over 5']['lost'][2]:.0f}"}
NUMBERS |= {f"worst_{i + 1}_from_to": (lambda r, i=i: " to ".join(R(r, "worst_jams")["examples"][i]["stops"])) for i in range(6)}
NUMBERS |= {"worst_1_days": lambda r: str(R(r, "worst_jams")["examples"][0]["days"]), "worst_1_buses": lambda r: f"{len(R(r, 'worst_jams')['examples'][0]['seconds']):,}"}


def moved(r, question, lead, way, what, q=2):
    return R(r, "level_moves")["questions"][question][str(lead)]["ways"][way][what][q]


MOVED = {"stay": "over 3.5: still over 3.5?", "up": "1.8 to 3.5: up to over 3.5?", "start": "under 1.8: up to over 2.5?"}
NUMBERS |= {f"moves_{k}_{w}_{m}": percent(lambda r, q=q, w=w, m=m: moved(r, q, m, w, "gain"), 1) for k, q in MOVED.items() for w in ("level", "all") for m in (10, 30, 60)}
NUMBERS |= {f"moves_{k}_n_{m}": (lambda r, q=q, m=m: str(R(r, "level_moves")["questions"][q][str(m)]["sections"])) for k, q in MOVED.items() for m in (10, 30, 60)}
NUMBERS |= {f"moves_{k}_happened_{m}": percent(lambda r, q=q, m=m: R(r, "level_moves")["questions"][q][str(m)]["share"][2]) for k, q in MOVED.items() for m in (10, 30, 60)}
NUMBERS |= {"moves_near": lambda r: f"{R(r, 'level_moves')['nearby']:.0f}", "moves_sections": lambda r: f"{R(r, 'level_moves')['sections']:,}", "moves_most": percent(lambda r: max(abs(v["ways"][w]["added"][2]) for q in R(r, "level_moves")["questions"].values() for v in q.values() for w in ("trend", "waiting", "beside", "nearby", "all")), 1)}


SAME = {"60": "jam seen 60 before", "30": "jam seen 30 before", "in": "drove in a jam"}


def same(r, k, lead, way, what="whole"):
    """same_buses.py: a number of one way on the typical section, in one of the sets of buses."""
    return R(r, "same_buses")["sets"][SAME[k]]["leads"][str(lead)][way][what][2]


_leads = lambda k: (0, 10, 30) if k == "30" else (0, 10, 30, 60)
NUMBERS |= {f"same_{k}_{w}_{what}_{m}": (lambda r, k=k, w=w, what=what, m=m: f"{same(r, k, m, w, what):.0f}") for k in SAME for w in ("clock", "formula", "levels", "level known") for what in ("whole", "said", "range") for m in _leads(k)}
NUMBERS |= {f"same_{k}_{w}_{what}_{m}": percent(lambda r, k=k, w=w, what=what, m=m: same(r, k, m, w, what)) for k in SAME for w in ("clock", "formula", "levels", "level known") for what in ("late", "early", "whole_gain") for m in _leads(k)}
NUMBERS |= {f"same_{k}_took": (lambda r, k=k: f"{R(r, 'same_buses')['sets'][SAME[k]]['took'][2]:.0f}") for k in SAME}
NUMBERS |= {f"same_{k}_sections": (lambda r, k=k: str(R(r, "same_buses")["sets"][SAME[k]]["sections"])) for k in SAME}
NUMBERS |= {f"same_{k}_levels_beat_{m}": percent(lambda r, k=k, m=m: R(r, "same_buses")["sets"][SAME[k]]["leads"][str(m)]["levels"]["beats_formula"]) for k in SAME for m in _leads(k)}
NUMBERS |= {f"lognormal_{k}": (lambda r, n=n: f"{100 * R(r, 'same_buses')['lognormals'][n]['beyond'][3][2]:.0f}%") for k, n in (("light", "1.8–2.5"), ("mid", "2.5–3.5"), ("heavy", "3.5–5"), ("top", "over 7"))}
NUMBERS |= {f"times_{g}_{k}_{i}_{m}": percent(lambda r, n=n, k=k, i=i, m=m: R(r, "level_times")["ahead"][n][str(m)][k][i][2]) for g, n in (("low", "over 3.5"), ("over", "over 5")) for k in ("seen", "steps", "direct") for i in (0, 1) for m in (10, 20, 30, 60)}
NUMBERS |= {f"times_{g}_sections": (lambda r, n=n: str(R(r, "level_times")["ahead"][n]["sections"])) for g, n in (("low", "over 3.5"), ("over", "over 5"))}
NUMBERS |= {f"times_leave_{k}": percent(lambda r, n=n: R(r, "level_times")["leaving"][n]["first"][2]) for k, n in (("light", "1.8–2.5"), ("heavy", "3.5–5"))}
NUMBERS |= {f"times_move_{i}": percent(lambda r, i=i: R(r, "level_times")["moves"]["over 3.5"]["share"][i][2]) for i in range(5)}

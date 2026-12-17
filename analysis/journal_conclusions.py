"""The conclusions of the journal, each with the condition that makes it true, and the numbers that are worked out from several results.

CONCLUSIONS: name -> (what it says, the condition in words, the condition itself). Conditions read the saved results only.
When days are added and everything runs again, a conclusion whose condition fails is shown as not holding.
"""

import numpy as np

WHERE = ["usually clear (under 1.25)", "in between", "usually congested (over 1.5)"]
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


def hidden_error(r, part, key="middle"):
    return over_days(r, lambda v: [h[key] for h in v["hidden"] if h["part"] == part][0])


def middle_by_both(r, state, periods=DAYTIME):
    """The middle bus at one congestion now, in different parts of the day (log, against a free road)."""
    return [r["one_section"]["result"]["shapes"]["by_both"][state][p]["quantiles"][2] for p in periods]


def hour_range(r, periods=DAYTIME):
    return max(np.ptp(middle_by_both(r, s, periods)) for s in ("1.1–1.25", "1.25–1.5", "1.5–1.8"))


def clearly(a, b, times=2):
    """a is larger than b by more than `times` standard errors."""
    return a[0] - b[0] > times * np.hypot(a[1], b[1])


def rises(pairs):
    return all(a[0] < b[0] for a, b in zip(pairs, pairs[1:]))


def bus_share(r, k, state=None):
    row = R(r, "one_section")["runs"][str(k)]
    if state is None:
        return row["all"]["bus_share"][0]
    b = row["by_usual"][state]
    return b["bus"][0] / (b["day"][0] + b["within"][0] + b["bus"][0])


def ahead(r, where, seen, when="the next half hour"):
    return next(v for v in R(r, "spread_ahead")["rows"] if v["when"] == when and v["where"] == where and v["seen"] == seen)


def gains(r, family, k="1"):
    return [v["families"][family]["gain"] for v in R(r, "families")[k]["by_state"].values()]


def again(r, key):
    rows = R(r, "bends")[key]["again"]
    return sum(v["again"] for v in rows) / sum(v["found"] for v in rows), np.mean([v["all_over_2"] / v["all"] for v in rows])


CONCLUSIONS = {
    "stop_times": ("Nine out of ten stop times are less than about 20 seconds off", "with reports 45–75 s apart, nine in ten estimates are less than 25 s off", lambda r: hidden_error(r, 1, "nine") < 25),
    "blur": (
        "Our timing errors spread delays over neighbouring sections, but don't make equal buses look different",
        "with reports under 25 s apart, a bus's delay goes along with the next section no more than with the one after it; with 55–70 s, over 1.5 times as much; and never clearly less",
        lambda r: (v := R(r, "one_section")["timing"]["shared_stop"]) and not clearly(v["next"][0], v["one_apart"][0]) and v["next"][3][0] > 1.5 * v["one_apart"][3][0] and not any(clearly(b, a) for a, b in zip(v["next"], v["one_apart"])),
    ),
    "shared": ("Most sections, and nearly all buses, are on roads that several lines share", "over half of the sections and over 85% of the buses are on sections with two lines or more", lambda r: several_lines(r, "sections") > 0.5 and several_lines(r, "buses") > 0.85),
    "line": ("Some lines really are a bit slower or faster than others on the same section", "measured on two halves of the days, the differences have a correlation over 0.8, and are typically between 3% and 10%", lambda r: (v := R(r, "one_section")["lines"]["lasting"])["correlation"] > 0.8 and 0.03 < v["size"] < 0.1),
    "hour_is_congestion": (
        "During the day, it's the traffic that makes buses slow, not the hour",
        "from 7:00 to 19:00, on equally congested roads (1.1 to 1.8), the medians of the three parts of the day are less than 8% apart",
        lambda r: hour_range(r) < 0.08,
    ),
    "width_congestion": ("Relative to their travel time, buses are about equally predictable until the road is badly jammed", "the range that holds 90% of the buses (in logs) varies by less than 17% for a congestion of 1 to 1.8, and is over 1.3 times as wide above 2.5",
        lambda r: (w := {v["state"]: v["quantiles"][4] - v["quantiles"][0] for v in R(r, "one_section")["shapes"]["by_state"]}) and max(w[s] for s in ("1–1.1", "1.1–1.25", "1.25–1.5", "1.5–1.8")) / min(w[s] for s in ("1–1.1", "1.1–1.25", "1.25–1.5", "1.5–1.8")) < 1.17 and w["over 2.5"] > 1.3 * w["1.25–1.5"]),
    "family": (
        "Travel times on a section are close to lognormal, with or without traffic",
        "on days not used for the fit, for one section and for three, at every level of congestion: 4–6% of the buses exceed the 95% limit, 0.5–1.5% exceed the 99% limit, and a smoothed histogram is less than 0.05 per bus better",
        lambda r: all(0.04 <= round(v["families"]["lognormal"]["over"][3], 2) <= 0.06 and 0.005 < v["families"]["lognormal"]["over"][4] < 0.015 and v["families"]["no family (smoothed)"]["gain"] < 0.05 for k in ("1", "3") for v in R(r, "families")[k]["by_state"].values()),
    ),
    "family_normal": ("The normal distribution makes very slow buses look rarer than they are", "at every level of congestion it fits worse than the lognormal, and on one section over 2% of the buses exceed its 99% limit", lambda r: all(max(gains(r, "normal", k)) < 0 for k in ("1", "3")) and all(v["families"]["normal"]["over"][4] > 0.02 for v in R(r, "families")["1"]["by_state"].values())),
    "family_two": ("Two lognormals mixed together fit slightly better than one", "better at every level of congestion, but by less than 0.05 per bus", lambda r: all(0 < min(gains(r, "two lognormals", k)) and max(gains(r, "two lognormals", k)) < 0.05 for k in ("1", "3"))),
    "family_changes": ("In a jam travel times spread out more, and the odd ones out are more often fast than slow", "on one section, from clear to jammed, the standard deviation of the log grows by over 15%, and its skewness goes from about zero to below -0.15",
        lambda r: (v := list(R(r, "families")["1"]["by_state"].values())) and v[-1]["log_spread"][1] > 1.15 * v[0]["log_spread"][1] and v[0]["log_skew"][1] > -0.1 and v[-1]["log_skew"][1] < -0.15),
    "explained": ("On one section most of the uncertainty is about the bus; the longer the ride, the more it's about the road", "the bus itself makes up 50–70% of the variance on one section, less on three, and less again on eight", lambda r: 0.5 < bus_share(r, 1) < 0.7 and bus_share(r, 1) > bus_share(r, 3) > bus_share(r, 8)),
    "explained_jam": ("Knowing how the road is today helps a lot where there's usually traffic, and hardly at all where there isn't", "once place and time are known, the bus itself makes up less than half of the variance where the usual congestion is over 1.8, and over 80% where it's under 1.1", lambda r: bus_share(r, 1, "over 1.8") < 0.5 and bus_share(r, 1, "under 1.1") > 0.8),
    "size_congestion": ("The more congested a road usually is, the more it differs from day to day", "the size of the differences grows through all five levels of congestion", lambda r: rises(R(r, "neighbours")["size_by_state"])),
    "size_hour": ("It's the traffic and not the hour that makes days differ", "at a usual congestion of 1.25 to 1.8, the three parts of the day from 7:00 to 19:00 are less than 40% apart",
        lambda r: all(max(v) < 1.4 * min(v) for c in (2, 3) if (v := [R(r, "neighbours")["size_by_period_state"][p][c][0] for p in (1, 2, 3)]))),
    "scarcity": ("Days really do differ; it's not just that we have few buses", "after throwing away three quarters of the buses, the size and the correlation change by less than 10%, while with averages the size changes by more than 20%",
        lambda r: (v := R(r, "neighbours")["scarcity"]) and abs(v[2]["size"][0] / v[0]["size"][0] - 1) < 0.1 and abs(v[2]["link"][0] / v[0]["link"][0] - 1) < 0.1 and v[2]["plain_size"] / v[0]["plain_size"] > 1.2),
    "weekday": ("The day of the week tells us little", "it explains less than 15% of how days differ", lambda r: (v := R(r, "neighbours")["weekday_share"])[0] + 2 * v[1] < 0.15),
    "lasting": ("A slow road is mostly back to normal within a few hours, also where there's traffic", "the correlation with later is over 0.45 after half an hour and under 0.3 after two hours, and never clearly higher on congested roads",
        lambda r: (v := {x["minutes"]: x for x in R(r, "neighbours")["lasting"]})[30]["all"][0] > 0.45 and v[120]["all"][0] < 0.3 and not any(clearly(x["congested"], x["clear"]) for x in v.values())),
    "link_congestion": ("Neighbouring sections are slow together, and more so where there's traffic", "the correlation grows through all five levels of congestion; sections far apart show none; and simulated data with a fixed correlation stays flat",
        lambda r: rises(R(r, "neighbours")["close_link_by_state"]) and max(abs(v[0]) for v in R(r, "neighbours")["far_by_state"] if v) < 0.1 and np.ptp([v[0] for v in R(r, "neighbours")["check"][1]["by_state"]]) < 0.06),
    "link_same_pairs": ("It's not about the place: the same two sections go together more when they're congested", "for the same pairs, the correlation is higher in their congested hours by over three standard errors", lambda r: clearly(R(r, "neighbours")["same_pairs"]["congested"], R(r, "neighbours")["same_pairs"]["clear"], 3)),
    "link_not_hour": ("It's not about the hour either, at least from 7:00 to 19:00", "predicted from congestion alone, the correlation is less than 0.07 off at every hour", lambda r: max(abs(R(r, "neighbours")["link_by_hour"][str(h)][0] - R(r, "neighbours")["link_by_hour_predicted"][str(h)]) for h in range(7, 19)) < 0.07),
    "reach": ("Two sections further on, it's nearly gone", "the correlation two sections apart is less than a third of that between neighbours", lambda r: (v := R(r, "neighbours")["along"])[1]["local"][0] < v[0]["local"][0] / 3),
    "direction": ("On average slowness moves forward, in the direction of driving", "half an hour and an hour apart, the section behind now and the one ahead later go together more than the reverse, by over two standard errors",
        lambda r: all(clearly(v["behind_first"], v["ahead_first"]) for v in R(r, "neighbours")["direction"][:2])),
    "queues": ("In over a hundred pairs, the section behind is fine until the one ahead gets really slow, and then it gets slow too, as if a queue backed up into it", "at least 100 pairs, and over four times as many as by chance", lambda r: (v := R(r, "bends")["plain_behind"])["queues"] >= 100 and v["queues"] > 4 * v["queues_by_luck"]),
    "queues_behind": ("It happens behind the slow section, rarely in front of it, and not between roads far apart", "more than twice as many behind as ahead, and far apart about as many as by chance",
        lambda r: (b := R(r, "bends"))["plain_behind"]["queues"] > 2 * b["plain_ahead"]["queues"] and b["plain_far"]["queues"] <= 1.5 * b["plain_far"]["queues_by_luck"] + 3),
    "queues_again": ("It keeps happening at the same places", "a pair found on half of the days is over four times as likely as any other pair to show it on the other half", lambda r: (v := again(r, "plain_behind"))[0] > 4 * v[1]),
    "queues_day": ("At these places, a bad day ahead mostly reaches the section behind; elsewhere only a small part does", "the part that reaches the section behind is over twice as large as for pairs without a bend", lambda r: R(r, "bends")["day_slope_queues"] > 2 * R(r, "bends")["day_slope_straight"]),
    "meet_linked": ("Sections that follow each other go together even if no line connects them, but less", "at 200–400 m, the correlation is over five standard errors above zero, and clearly below that of sections on the same line", lambda r: (k := R(r, "roads_that_meet")["kinds"])["follows"]["fixed"][0] > 5 * k["follows"]["fixed"][1] and clearly(k["the same line"]["fixed"], k["follows"]["fixed"])),
    "meet_not_buses": ("It's the road that ties sections together, not the buses they share", "for neighbours on a line, sharing nearly all buses or less than a quarter changes the correlation by less than 0.08",
        lambda r: abs((v := R(r, "roads_that_meet")["in_common"])[-1]["link"][0][0] - v[0]["link"][0][0]) < 0.08),
    "luck_share": ("As a percentage, buses differ about as much in traffic as on a clear road, so in minutes they differ more", "from a clear road to three times slower, the difference in logs varies by less than 20%, while in time it more than doubles",
        lambda r: (v := [x for k, x in R(r, "luck")["now"].items()]) and max(x["log"] for x in v) / min(x["log"] for x in v) < 1.2 and v[-1]["times_free"] > 2 * v[1]["times_free"]),
    "unusual_jam": ("A jam where there usually isn't one makes buses less predictable; a jam where it's normal doesn't", "compared with what's normal for the section, buses differ over 1.1 times as much in unusual jams on clear roads, and less than 1.05 times on congested ones",
        lambda r: R(r, "luck")["usually clear"]["over +0.40"]["own"] > 1.1 and R(r, "luck")["usually congested"]["over +0.40"]["own"] < 1.05),
    "fixed_width": ("A fixed margin fails just when the road is slow", "after buses that were over 0.4 (log) slower than usual, over 10% exceed a limit meant for 5%", lambda r: min(ahead(r, w, "over +0.4")["over"] for w in WHERE) > 0.1),
}  # fmt: skip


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
    "days_left_out": lambda r: str(len(r["neighbours"]["made"]["left_out"])),
    "passages_million": lambda r: f"{R(r, 'neighbours')['passages'] / 1e6:.0f}",
    "timed": percent(lambda r: over_days(r, lambda v: sum(v["by_hour"]["timed"]) / sum(v["by_hour"]["planned"]))),
    "report_gap": seconds(lambda r: over_days(r, lambda v: v["report_gap"])),
    "hidden_45": seconds(lambda r: hidden_error(r, 1)), "hidden_105": seconds(lambda r: hidden_error(r, 3)), "hidden_45_nine": seconds(lambda r: hidden_error(r, 1, "nine")),
    "sections_shared": percent(lambda r: several_lines(r, "sections")), "buses_shared": percent(lambda r: several_lines(r, "buses")),
    "line_5": times(lambda r: R(r, "one_section")["lines"]["lasting"]["quantiles"][0]), "line_95": times(lambda r: R(r, "one_section")["lines"]["lasting"]["quantiles"][4]),
    "line_of_bus": percent(lambda r: R(r, "one_section")["lines"]["lasting"]["size"] ** 2 / R(r, "one_section")["runs"]["1"]["all"]["bus"][0]),
    "hour_range": times(hour_range), "hour_range_all": times(lambda r: np.ptp([v["quantiles"][2] for v in R(r, "one_section")["shapes"]["by_hour"]])),
    "condition_1": percent(lambda r: 1 - bus_share(r, 1)), "condition_3": percent(lambda r: 1 - bus_share(r, 3)), "condition_8": percent(lambda r: 1 - bus_share(r, 8)),
    "now_1": percent(lambda r: (v := R(r, "one_section")["runs"]["1"]["all"])["day_share"][0] + v["within_share"][0]), "now_8": percent(lambda r: (v := R(r, "one_section")["runs"]["8"]["all"])["day_share"][0] + v["within_share"][0]),
    "jam_condition_1": percent(lambda r: 1 - bus_share(r, 1, "over 1.8")), "clear_condition_1": percent(lambda r: 1 - bus_share(r, 1, "under 1.1")),
    "jam_condition_8": percent(lambda r: 1 - bus_share(r, 8, "over 1.8")), "clear_condition_8": percent(lambda r: 1 - bus_share(r, 8, "under 1.1")),
    "gap_5": times(lambda r: over_days(r, lambda v: v["spread"]["by_gap"][0])), "gap_120": times(lambda r: over_days(r, lambda v: v["spread"]["by_gap"][7])),
    **{f"pilot_{n}_{w}": percent(lambda r, k=k, i=i: over_days(r, lambda v: v["road_link"][k][0][i])) for n, k in (("touching", "touching, downstream"), ("far", "over 8 km apart")) for w, i in (("clear", 0), ("jam", 3))},
    "same_bus_clear": plain(lambda r: over_days(r, lambda v: v["same_bus"]["estimate"][0])), "same_bus_slow": plain(lambda r: over_days(r, lambda v: v["same_bus"]["estimate"][8])),
    "again_found": lambda r: str(sum(v["found"] for v in R(r, "bends")["plain_behind"]["again"])), "again_again": lambda r: str(sum(v["again"] for v in R(r, "bends")["plain_behind"]["again"])),
    "day_again_found": lambda r: str(sum(v["found"] for v in R(r, "bends")["departures_behind"]["again"])), "day_again_again": lambda r: str(sum(v["again"] for v in R(r, "bends")["departures_behind"]["again"])),
    "again_all": percent(lambda r: again(r, "plain_behind")[1]), "change_middle": plain(lambda r: np.median(R(r, "luck")["change"])),
    "predicted_worst": plain(lambda r: max(abs(R(r, "neighbours")["link_by_hour"][str(h)][0] - R(r, "neighbours")["link_by_hour_predicted"][str(h)]) for h in range(7, 19))),
    "blurred": percent(lambda r: 2 * ((v := R(r, "one_section")["timing"])["shared_stop"]["next"][3][0] - v["shared_stop"]["one_apart"][3][0]) / v["var"]),
    "luck_1": plain(lambda r: R(r, "one_section")["runs"]["1"]["all"]["bus"][0] ** 0.5), "luck_8": plain(lambda r: R(r, "one_section")["runs"]["8"]["all"]["bus"][0] ** 0.5),
    "luck_8_alone": plain(lambda r: (R(r, "one_section")["runs"]["1"]["all"]["bus"][0] / 8) ** 0.5), "known_hour_1": percent(lambda r: (v := R(r, "one_section")["runs"]["1"]["all"]) and (v["day"][0] + v["within"][0]) / (v["total"][0] - v["hour"][0])),
    "bunching": percent(lambda r: (v := R(r, "one_section")["lines"])["g_same"] / v["g_other"] - 1),
    "spread_clear": plain(lambda r: list(R(r, "families")["1"]["by_state"].values())[0]["log_spread"][1]), "spread_jam": plain(lambda r: list(R(r, "families")["1"]["by_state"].values())[-1]["log_spread"][1]),
    "skew_clear": lambda r: f"{list(R(r, 'families')['1']['by_state'].values())[0]['log_skew'][1]:+.2f}", "skew_jam": lambda r: f"{list(R(r, 'families')['1']['by_state'].values())[-1]['log_skew'][1]:+.2f}",
    "three_spread": lambda r: " to ".join(f"{f(v['log_spread'][1] for v in R(r, 'families')['3']['by_state'].values()):.2f}" for f in (min, max)),
    "best_gain": lambda r: " to ".join(f"{f(gains(r, 'no family (smoothed)')):.2f}" for f in (min, max)),
    "over_95": lambda r: " to ".join(f"{f(v['families']['lognormal']['over'][3] for v in R(r, 'families')['1']['by_state'].values()) * 100:.1f}" for f in (min, max)),
    "over_99": lambda r: " to ".join(f"{f(v['families']['lognormal']['over'][4] for v in R(r, 'families')['1']['by_state'].values()) * 100:.1f}" for f in (min, max)),
    "normal_99": lambda r: " to ".join(f"{f(v['families']['normal']['over'][4] for v in R(r, 'families')['1']['by_state'].values()) * 100:.1f}" for f in (min, max)),
    "two_groups": lambda r: " to ".join(f"{f(v['two_groups'] for v in R(r, 'families')['1']['by_state'].values()):.0%}" for f in (min, max)),
    "gap_3": seconds(lambda r: R(r, "one_section")["timing"]["gaps"]["1"]["gap"][3]),
    "rise": lambda r: str(r["bends"]["made"]["settings"]["rise"]),
    "mix_gain": lambda r: " to ".join(f"{f(gains(r, 'two lognormals')):.2f}" for f in (min, max)),
}  # fmt: skip
for _w, _k in zip(WHERE, ("clear", "between", "jam")):
    NUMBERS[f"over_{_k}"] = percent(lambda r, w=_w: ahead(r, w, "over +0.4")["over"])
    NUMBERS[f"wide_{_k}"] = plain(lambda r, w=_w: ahead(r, w, "over +0.4")["against_own"])
    for _i, _q in enumerate(("10", "50", "90", "95")):
        NUMBERS[f"next_{_k}_{_q}"] = lambda r, w=_w, i=_i: f"{np.exp(ahead(r, w, 'over +0.4')['quantiles'][i]):.1f}"
        NUMBERS[f"normal_{_k}_{_q}"] = lambda r, w=_w, i=_i: f"{np.exp(ahead(r, w, '-0.03 to +0.03')['quantiles'][i]):.1f}"

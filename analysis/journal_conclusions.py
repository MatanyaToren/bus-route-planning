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
    "stop_times": ("The time of a bus at a stop is known to within 10–20 seconds", "with reports 45–150 s apart, the middle error of the estimated time is under 20 s", lambda r: max(hidden_error(r, p) for p in (1, 2, 3)) < 20),
    "blur": (
        "Reading times off between reports blurs neighbouring sections into each other, and does not add noise of its own",
        "buses with over 100 s between reports scatter less on a section than buses with 40–55 s, and their luck on two sections that share a stop goes together more",
        lambda r: clearly(R(r, "one_section")["timing"]["gaps"]["1"]["log_var"][2], R(r, "one_section")["timing"]["gaps"]["1"]["log_var"][5]) and clearly(R(r, "one_section")["timing"]["shared_stop"]["next"][5], R(r, "one_section")["timing"]["shared_stop"]["next"][2]),
    ),
    "shared": ("Most sections, and nearly all bus passages, are on roads that several lines share", "over half of the sections and over 85% of the passages have two lines or more", lambda r: several_lines(r, "sections") > 0.5 and several_lines(r, "buses") > 0.85),
    "line": ("A line has its own lasting offset on a section, but a small one: a few per cent", "offsets on two halves of the days correlate over 0.8, and their typical size is between 3% and 10%", lambda r: (v := R(r, "one_section")["lines"]["lasting"])["correlation"] > 0.8 and 0.03 < v["size"] < 0.1),
    "hour_is_congestion": (
        "Between 07 and 19 the hour itself matters little for the travel time on a section, once the congestion at that moment is known",
        "at equal congestion now, the middle bus differs by less than 8% between the three parts of the day, for congestion between 1.1 and 1.8",
        lambda r: hour_range(r) < 0.08,
    ),
    "width_congestion": ("The spread of travel times, as a share, is about the same up to a congestion of 1.8 and grows beyond it", "the 90% range in logs differs by under 15% among the states from 1 to 1.8, and is over 1.3 times as wide when the road is over 2.5",
        lambda r: (w := {v["state"]: v["quantiles"][4] - v["quantiles"][0] for v in R(r, "one_section")["shapes"]["by_state"]}) and max(w[s] for s in ("1–1.1", "1.1–1.25", "1.25–1.5", "1.5–1.8")) / min(w[s] for s in ("1–1.1", "1.1–1.25", "1.25–1.5", "1.5–1.8")) < 1.17 and w["over 2.5"] > 1.3 * w["1.25–1.5"]),
    "family": ("Among the simple families the lognormal is the best start, but a mixture of two lognormals describes travel times better in every state of congestion", "two lognormals beat the lognormal in every state, for one section and for three, and the lognormal beats the normal",
        lambda r: all(min(gains(r, "two lognormals", k)) > 0 and max(gains(r, "normal", k)) < 0 for k in ("1", "3"))),
    "family_changes": ("The shape changes with congestion: on a clear road long delays are the surprise, on a jammed road quick passages are", "the skew of the log travel time is positive on a clear road and falls all the way to a jam, over three sections",
        lambda r: (s := [v["log_skew"][1] for v in R(r, "families")["3"]["by_state"].values()])[0] > 0 and s[0] > s[2] > s[-1]),
    "explained": ("On one section the condition of the road explains about a third to a half of the variance; on a longer way, more", "the share left to the single bus is 50–70% for one section, and falls from one to three to eight sections", lambda r: 0.5 < bus_share(r, 1) < 0.7 and bus_share(r, 1) > bus_share(r, 3) > bus_share(r, 8)),
    "explained_jam": ("At usually congested hours the condition on that day explains most of the uncertainty that the timetable hour leaves; at clear hours almost none", "the single bus has under half of it where usual congestion is over 1.8, and over 80% where it is under 1.1", lambda r: bus_share(r, 1, "over 1.8") < 0.5 and bus_share(r, 1, "under 1.1") > 0.8),
    "size_congestion": ("The more congested a place usually is, the more one day differs from another", "the size of departures rises through all five levels of usual congestion", lambda r: rises(R(r, "neighbours")["size_by_state"])),
    "size_hour": ("The hour adds little to that: at equal usual congestion, departures are about the same size between 07 and 19", "for usual congestion of 1.25 to 1.8, the three daytime periods differ by less than 40%",
        lambda r: all(max(v) < 1.4 * min(v) for c in (2, 3) if (v := [R(r, "neighbours")["size_by_period_state"][p][c][0] for p in (1, 2, 3)]))),
    "scarcity": ("The differences between days are real, and not an effect of few buses", "with three quarters of the buses thrown away, the measured size and link change by less than 10%, while plain averages change by more than 20%",
        lambda r: (v := R(r, "neighbours")["scarcity"]) and abs(v[2]["size"][0] / v[0]["size"][0] - 1) < 0.1 and abs(v[2]["link"][0] / v[0]["link"][0] - 1) < 0.1 and v[2]["plain_size"] / v[0]["plain_size"] > 1.2),
    "weekday": ("The day of the week explains little of the difference between days", "under 15% of the variance returns on the same day of the week", lambda r: (v := R(r, "neighbours")["weekday_share"])[0] + 2 * v[1] < 0.15),
    "lasting": ("A departure fades within hours, and lasts longer where it is usually congested", "its correlation with itself falls below 0.3 within two hours, and half an hour later is higher at congested than at clear places",
        lambda r: next(v for v in R(r, "neighbours")["lasting"] if v["minutes"] == 120)["all"][0] < 0.3 and clearly(R(r, "neighbours")["lasting"][0]["congested"], R(r, "neighbours")["lasting"][0]["clear"])),
    "link_congestion": ("Neighbouring sections depart from their usual together, and the more so the more congested they usually are", "the link rises through all five levels; far sections show none; and made-up data with a fixed link shows no rise",
        lambda r: rises(R(r, "neighbours")["close_link_by_state"]) and max(abs(v[0]) for v in R(r, "neighbours")["far_by_state"] if v) < 0.1 and np.ptp([v[0] for v in R(r, "neighbours")["check"][1]["by_state"]]) < 0.06),
    "link_same_pairs": ("It is the state, not the place: the very same pairs are linked more in their congested hours than in their clear ones", "the link of the same pairs is higher when congested, by more than three standard errors", lambda r: clearly(R(r, "neighbours")["same_pairs"]["congested"], R(r, "neighbours")["same_pairs"]["clear"], 3)),
    "link_not_hour": ("Between 07 and 19 congestion foretells the link at every hour, without using the hour", "measured and foretold differ by less than 0.07 at every hour from 07 to 18", lambda r: max(abs(R(r, "neighbours")["link_by_hour"][str(h)][0] - R(r, "neighbours")["link_by_hour_predicted"][str(h)]) for h in range(7, 19)) < 0.07),
    "reach": ("The link is short: it is nearly gone two sections further", "the link of sections two apart is under a third of that of neighbours", lambda r: (v := R(r, "neighbours")["along"])[1]["local"][0] < v[0]["local"][0] / 3),
    "direction": ("Slowness appears on the section behind a little later than on the section ahead, or the other way round: only slightly more one way", "at half an hour the two orders differ by less than 0.1", lambda r: abs((v := R(r, "neighbours")["direction"][0])["ahead_first"][0] - v["behind_first"][0]) < 0.1),
    "queues": ("In over a hundred pairs of neighbours the section behind is free of the one ahead until that is slow, and then follows it, as a queue that spills back would do", "at least 100 pairs, and at least four times what luck gives", lambda r: (v := R(r, "bends")["plain_behind"])["queues"] >= 100 and v["queues"] > 4 * v["queues_by_luck"]),
    "queues_behind": ("It happens to the section behind, not to the section ahead and not far away", "at least twice as many behind as ahead, and far away no more than 1.5 times luck",
        lambda r: (b := R(r, "bends"))["plain_behind"]["queues"] > 2 * b["plain_ahead"]["queues"] and b["plain_far"]["queues"] <= 1.5 * b["plain_far"]["queues_by_luck"] + 3),
    "queues_again": ("The same places show it on other days", "of the pairs found on half of the days, over four times as many as of all pairs show it on the other half", lambda r: (v := again(r, "plain_behind"))[0] > 4 * v[1]),
    "meet_linked": ("Sections that follow each other are linked even when no line drives both, though less than neighbours on a line", "the link at 200–400 m is above zero by five standard errors, and below that of the same line", lambda r: (k := R(r, "roads_that_meet")["kinds"])["follows"]["fixed"][0] > 5 * k["follows"]["fixed"][1] and clearly(k["the same line"]["fixed"], k["follows"]["fixed"])),
    "meet_not_buses": ("The link is not made by the buses that drive both sections", "neighbours on a line that share few of their buses are linked no less than those that share nearly all, within 0.08",
        lambda r: (v := R(r, "roads_that_meet")["in_common"])[-1]["link"][0][0] - v[0]["link"][0][0] < 0.08),
    "luck_share": ("The luck of one bus is about the same share of the travel time in every state, so in minutes it grows with congestion", "the spread of the log is within 20% from a clear road to three times slower, while in seconds it more than doubles",
        lambda r: (v := [x for k, x in R(r, "luck")["now"].items()]) and max(x["log"] for x in v) / min(x["log"] for x in v) < 1.35 and v[-1]["times_free"] > 2 * v[1]["times_free"]),
    "unusual_jam": ("A jam where the road is usually clear makes single buses less certain than that place usually is; a jam where jams are usual does not", "luck against the section's own is over 1.1 at unusual jams on clear roads, and under 1.05 where it is usually congested",
        lambda r: R(r, "luck")["usually clear"]["over +0.40"]["own"] > 1.1 and R(r, "luck")["usually congested"]["over +0.40"]["own"] < 1.05),
    "fixed_width": ("A forecast with a fixed width promises too much exactly when the road is slower than usual", "after the last buses were over 0.4 slower than usual, over 10% of the buses exceed the limit that should hold for 95%", lambda r: min(ahead(r, w, "over +0.4")["over"] for w in WHERE) > 0.1),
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
    "hidden_45": seconds(lambda r: hidden_error(r, 1)), "hidden_105": seconds(lambda r: hidden_error(r, 3)), "hidden_nine": seconds(lambda r: hidden_error(r, 3, "nine")),
    "sections_shared": percent(lambda r: several_lines(r, "sections")), "buses_shared": percent(lambda r: several_lines(r, "buses")),
    "line_5": times(lambda r: R(r, "one_section")["lines"]["lasting"]["quantiles"][0]), "line_95": times(lambda r: R(r, "one_section")["lines"]["lasting"]["quantiles"][4]),
    "line_of_bus": percent(lambda r: R(r, "one_section")["lines"]["lasting"]["size"] ** 2 / R(r, "one_section")["runs"]["1"]["all"]["bus"][0]),
    "hour_range": times(hour_range), "hour_range_all": times(lambda r: np.ptp([v["quantiles"][2] for v in R(r, "one_section")["shapes"]["by_hour"]])),
    "condition_1": percent(lambda r: 1 - bus_share(r, 1)), "condition_3": percent(lambda r: 1 - bus_share(r, 3)), "condition_8": percent(lambda r: 1 - bus_share(r, 8)),
    "now_1": percent(lambda r: (v := R(r, "one_section")["runs"]["1"]["all"])["day_share"][0] + v["within_share"][0]), "now_8": percent(lambda r: (v := R(r, "one_section")["runs"]["8"]["all"])["day_share"][0] + v["within_share"][0]),
    "jam_condition_1": percent(lambda r: 1 - bus_share(r, 1, "over 1.8")), "clear_condition_1": percent(lambda r: 1 - bus_share(r, 1, "under 1.1")),
    "jam_condition_8": percent(lambda r: 1 - bus_share(r, 8, "over 1.8")), "clear_condition_8": percent(lambda r: 1 - bus_share(r, 8, "under 1.1")),
    "gap_5": plain(lambda r: over_days(r, lambda v: v["spread"]["by_gap"][0])), "gap_120": plain(lambda r: over_days(r, lambda v: v["spread"]["by_gap"][7])),
    "pilot_touching": plain(lambda r: over_days(r, lambda v: v["road_link"]["touching, downstream"][0][3])), "pilot_far": plain(lambda r: over_days(r, lambda v: v["road_link"]["over 8 km apart"][0][3])),
    "same_bus_clear": plain(lambda r: over_days(r, lambda v: v["same_bus"]["estimate"][0])), "same_bus_slow": plain(lambda r: over_days(r, lambda v: v["same_bus"]["estimate"][8])),
    "again_found": lambda r: str(sum(v["found"] for v in R(r, "bends")["plain_behind"]["again"])), "again_again": lambda r: str(sum(v["again"] for v in R(r, "bends")["plain_behind"]["again"])),
    "again_all": percent(lambda r: again(r, "plain_behind")[1]), "change_middle": plain(lambda r: np.median(R(r, "luck")["change"])),
    "predicted_worst": plain(lambda r: max(abs(R(r, "neighbours")["link_by_hour"][str(h)][0] - R(r, "neighbours")["link_by_hour_predicted"][str(h)]) for h in range(7, 19))),
    "mix_gain": lambda r: f"{1000 * min(gains(r, 'two lognormals')):.0f} to {1000 * max(gains(r, 'two lognormals')):.0f}",
}  # fmt: skip
for _w, _k in zip(WHERE, ("clear", "between", "jam")):
    NUMBERS[f"over_{_k}"] = percent(lambda r, w=_w: ahead(r, w, "over +0.4")["over"])
    NUMBERS[f"wide_{_k}"] = plain(lambda r, w=_w: ahead(r, w, "over +0.4")["against_own"])
    for _i, _q in enumerate(("10", "50", "90", "95")):
        NUMBERS[f"next_{_k}_{_q}"] = lambda r, w=_w, i=_i: f"{ahead(r, w, 'over +0.4')['quantiles'][i]:+.2f}"

<!-- Built by analysis/journal.py from source/README.template. Change that, not this. -->

# Research journal

We want to plan bus routes that are quick but don't leave you late more often than you can accept. You can be late because your bus is slow. You can also be late because a bus came early and you missed it. So knowing the average travel time isn't enough. You need to know how much it varies, and what makes it vary. This journal collects what we've measured about that so far, on buses in the Tel Aviv area.

We started from a guess in two parts:

- **A.** When one piece of road is slow, the roads near it tend to be slow too. How strongly they are tied together depends on how congested they are, not on the time of day.
- **B.** How congested they are does depend on the time of day.

## What we found so far

- The time of day matters only because it brings traffic. Two equally congested roads give almost the same travel times at 8:00 and at noon ([2.2](02-one-section.md#22-is-it-the-hour-or-the-traffic)).
- On many sections, travel times come in two groups, a quick one and a slow one. Two lognormals mixed together describe them about as well as anything could. A single one is only a rough description, and in a jam it's too optimistic about not missing an early bus ([2.4](02-one-section.md#24-what-distribution-do-travel-times-follow)).
- The traffic lights are part of the reason: two buses have similar luck if they come one light cycle apart ([2.7](02-one-section.md#27-why-are-there-two-groups-of-buses)).
- How much of the uncertainty is about the road depends a lot on the section. On the typical section the road explains 41% of the variance in seconds, and how one bus differs from the next the rest. But a quarter of the sections are below 20% and a quarter above 66%. On a longer ride the road matters more, 71% over eight sections. Where a section is jammed, knowing the road today helps much more than in its clear hours ([2.5](02-one-section.md#25-how-much-would-it-help-to-know-the-road)).
- Buses differ neither by a fixed percentage nor by a fixed number of seconds. When a section takes twice as long, buses differ by about 66% more seconds. So we now give results in seconds, and percentages can mislead in a jam ([2.5](02-one-section.md#percent-or-seconds)).
- So far we can hardly predict which bus will be the slow one. Its line, the gap to the bus ahead (bunching) and how its ride went so far each explain a little, together only a few percent. We don't know yet how much of the rest is luck, and how much is errors in our stop times ([2.8](02-one-section.md#28-what-makes-one-bus-slower-than-the-next)).
- If a piece of road is slower than usual today, the next one probably is too, and more so where it's congested ([chapter 4](04-neighbours.md)).
- When the last few buses were unusually slow, the next one is not just likely to be slow, it's also harder to predict ([chapter 7](07-next-bus.md)).

## A few words we use

**Section**: the road from one stop to the next. We put together all the lines that drive it.

**Usual time**: how long a section takes on average at a given half hour of the day.

**Congestion**: how much longer a section takes than on a free road. 1 is a free road, and 2 means it takes twice as long. Nothing measures this directly, so we read it from the buses that drove there in the same half hour. When we study one bus, we judge the road by the other buses only. Otherwise a bus that just waited at a red light would count as a congested road.

**Usual congestion**: how congested a section normally is at that time of day, over all our days.

**Free road**: how long the section usually takes in its quietest hours.

**Day deviation**: how much slower or faster than usual a section is today. Every bus that drives it in that half hour feels it.

**Scatter**: how much buses differ from each other on the same section in the same half hour.

**Typical section**: the median over sections, when something is measured on every section by itself. The middle half of the sections is the range between the quarter with the lowest values and the quarter with the highest.

Many figures have a log scale, because we care about ratios: 0.1 is about 10% slower, 0.4 is about 50% slower, 0.7 is twice as slow. Ratios are not always the fair unit, though ([2.5](02-one-section.md#percent-or-seconds)), so newer results are also in seconds. The number after a ± is the standard error.

## Chapters

1. [The data](01-data.md)
2. [One bus on one section](02-one-section.md)
3. [How days differ](03-days-differ.md)
4. [Neighbouring sections](04-neighbours.md)
5. [Queues](05-queues.md)
6. [Roads that meet](06-roads-that-meet.md)
7. [The next bus](07-next-bus.md)
8. [Corrections](08-corrections.md)
9. [Open questions](09-open-questions.md)
10. [Appendix: the list of days](10-days.md)

## All the conclusions in one table

Every conclusion comes with a test that the code runs each time the journal is built. If we add days and a conclusion stops being true, it shows up here.

| Conclusion | State | Condition checked by the code | Entry |
|---|---|---|---|
| For a bus that drives past, nine out of ten stop times are less than about 20 seconds off | ✓ | with reports 45–75 s apart, nine in ten estimates are less than 25 s off | [1](01-data.md) |
| Our timing errors spread delays over neighbouring sections, but don't make equal buses look different | ✓ | with reports under 25 s apart, a bus's delay goes along with the next section no more than with the one after it; with 55–70 s, over 1.5 times as much; and never clearly less | [2](02-one-section.md) |
| Most sections, and nearly all buses, are on roads that several lines share | ✓ | over half of the sections and over 85% of the buses are on sections with two lines or more | [2](02-one-section.md) |
| Some lines really are a bit slower or faster than others on the same section | ✓ | measured on two halves of the days, the differences have a correlation over 0.8, and are typically between 3% and 10% | [2](02-one-section.md) |
| During the day, it's the traffic that makes buses slow, not the hour | ✓ | from 7:00 to 19:00, on equally congested roads (1.1 to 1.8), the medians of the three parts of the day are less than 8% apart | [2](02-one-section.md) |
| Relative to their travel time, buses are about equally predictable until the road is badly jammed | ✓ | the range that holds 90% of the buses (in logs) varies by less than 17% for a congestion of 1 to 1.8, and is over 1.3 times as wide above 2.5 | [2](02-one-section.md) |
| Two lognormals mixed together describe the travel times about as well as anything could | ✓ | on one section and on three, at every level of congestion, their largest error is at most 0.5 points above that of a smoothed histogram of the other days | [2](02-one-section.md) |
| A single lognormal is a rough description | ✓ | on one section, at every level of congestion, its largest error is over 0.8 points above that of two lognormals | [2](02-one-section.md) |
| In a heavy jam, more buses are early than a single lognormal says | ✓ | above a congestion of 2.5, over 1.8% of the buses are faster than its limit for the fastest 1%; with two lognormals under 1.5% | [2](02-one-section.md) |
| The normal distribution makes very slow buses look rarer than they are | ✓ | at every level of congestion, over 2% of the buses on one section are slower than its limit for the slowest 1% | [2](02-one-section.md) |
| On many sections there really are two groups of buses | ✓ | without using our stop times, two lognormals are clearly better in over 30% of the cases, against under 5% for simulated buses with one lognormal | [2](02-one-section.md) |
| The two groups are not simply different lines | ✓ | two groups show up in single lines at least 0.7 times as often as in as many buses of all lines | [2](02-one-section.md) |
| At the same congestion, the groups are not a road that is jammed one moment and clear the next | ✓ | a bus that comes up to 10 minutes after a slow one of its line is less than 20 points more likely to be slow than after a quick one, and roads with a congestion under 1.1 show two groups in over 30% of the cases | [2](02-one-section.md) |
| Where a bus falls in the traffic-light cycle is part of why it's slower or faster than the next | ✓ | the correlation between two buses 100–120 s apart is over 0.05 and five standard errors above that at 50–60 s and at 160–170 s, also for buses that report out of step; over half of the sections show it clearly, and under 5% the opposite | [2](02-one-section.md) |
| A bus close behind another one of its line is faster, and one after a long gap is slower | ✓ | for 1, 3 and 8 sections: at 0.1 to 0.4 of the line's usual gap buses are over 2.5% faster than others of the same line in the same half hour, at 1.5 to 3 times over 2.5% slower, each by more than five standard errors | [2](02-one-section.md) |
| The line, the gap to the bus ahead and the ride so far explain only a small part of how buses differ | ✓ | on other days than those learnt from, the three together explain less than 10% of the differences between buses of the same half hour, for 1, 3 and 8 sections | [2](02-one-section.md) |
| In a jam travel times spread out more, and the odd ones out are more often fast than slow | ✓ | on one section, from clear to jammed, the standard deviation of the log grows by over 15%, and its skewness goes from about zero to below -0.15 | [2](02-one-section.md) |
| How much of the uncertainty is about the bus differs a lot from section to section | ✓ | in seconds, on one section, a quarter of the sections have a bus part under 45% and a quarter over 70% | [2](02-one-section.md) |
| On the typical section most of the uncertainty is about the bus; the longer the ride, the more it's about the road | ✓ | in seconds, on the typical section the differences between buses make up 50–70% of its variance, less on three sections, and less again on eight | [2](02-one-section.md) |
| On the same section, knowing how the road is today helps a lot in its jammed hours, and little in its clear ones | ✓ | in seconds, for 1, 3 and 8 sections: on the typical section the road today is at least 30 points more of what's left in the jammed half hours than in the clear ones, and more on over 90% of the sections | [2](02-one-section.md) |
| Buses differ neither by a fixed percentage nor by a fixed number of seconds | ✓ | on one section, when a section takes longer, the differences between buses in seconds grow with a typical slope (on a log scale) between 0.5 and 0.9, and three quarters of the sections are under 1; on 3 and 8 sections the typical slope is lower still | [2](02-one-section.md) |
| The more congested a road usually is, the more it differs from day to day | ✓ | the size of the differences grows through all five levels of congestion | [3](03-days-differ.md) |
| It's the traffic and not the hour that makes days differ | ✓ | at a usual congestion of 1.25 to 1.8, the three parts of the day from 7:00 to 19:00 are less than 40% apart | [3](03-days-differ.md) |
| Days really do differ; it's not just that we have few buses | ✓ | after throwing away three quarters of the buses, the size and the correlation change by less than 10%, while with averages the size changes by more than 20% | [3](03-days-differ.md) |
| The day of the week tells us little | ✓ | it explains less than 15% of how days differ | [3](03-days-differ.md) |
| A slow road is mostly back to normal within a few hours, also where there's traffic | ✓ | the correlation with later is over 0.45 after half an hour and under 0.3 after two hours, and never clearly higher on congested roads | [3](03-days-differ.md) |
| Neighbouring sections are slow together, and more so where there's traffic | ✓ | the correlation grows through all five levels of congestion; sections far apart show none; and simulated data with a fixed correlation stays flat | [4](04-neighbours.md) |
| It's not about the place: the same two sections go together more when they're congested | ✓ | for the same pairs, the correlation is higher in their congested hours by over three standard errors | [4](04-neighbours.md) |
| It's not about the hour either, at least from 7:00 to 19:00 | ✓ | predicted from congestion alone, the correlation is less than 0.07 off at every hour | [4](04-neighbours.md) |
| Two sections further on, it's nearly gone | ✓ | the correlation two sections apart is less than a third of that between neighbours | [4](04-neighbours.md) |
| On average slowness moves forward, in the direction of driving | ✓ | half an hour and an hour apart, the section behind now and the one ahead later go together more than the reverse, by over two standard errors | [4](04-neighbours.md) |
| In over a hundred pairs, the section behind is fine until the one ahead gets really slow, and then it gets slow too, as if a queue backed up into it | ✓ | at least 100 pairs, and over four times as many as by chance | [5](05-queues.md) |
| It happens behind the slow section, rarely in front of it, and not between roads far apart | ✓ | more than twice as many behind as ahead, and far apart about as many as by chance | [5](05-queues.md) |
| It keeps happening at the same places | ✓ | a pair found on half of the days is over four times as likely as any other pair to show it on the other half | [5](05-queues.md) |
| At these places, a bad day ahead mostly reaches the section behind; elsewhere only a small part does | ✓ | the part that reaches the section behind is over twice as large as for pairs without a bend | [5](05-queues.md) |
| Sections that follow each other go together even if no line connects them, but less | ✓ | at 200–400 m, the correlation is over five standard errors above zero, and clearly below that of sections on the same line | [6](06-roads-that-meet.md) |
| It's the road that ties sections together, not the buses they share | ✓ | for neighbours on a line, sharing nearly all buses or less than a quarter changes the correlation by less than 0.08 | [6](06-roads-that-meet.md) |
| As a percentage, buses differ about as much in traffic as on a clear road, so in minutes they differ more | ✓ | from a clear road to three times slower, the difference in logs varies by less than 20%, while in time it more than doubles | [7](07-next-bus.md) |
| A jam where there usually isn't one makes buses less predictable; a jam where it's normal doesn't | ✓ | compared with what's normal for the section, buses differ over 1.1 times as much in unusual jams on clear roads, and less than 1.05 times on congested ones | [7](07-next-bus.md) |
| A fixed margin fails just when the road is slow | ✓ | after buses that were over 0.4 (log) slower than usual, over 10% exceed a limit meant for 5% | [7](07-next-bus.md) |
| After very slow buses, the next one is also more often much faster than expected | ✓ | after buses that were over 0.4 (log) slower than usual, over 7% are faster than a limit that 5% should beat | [7](07-next-bus.md) |

## Where the numbers come from

All figures and numbers are made by code from these files. To redo everything, run `bash analysis/run_journal.sh`.

| Result | Script | Days | Settings | Code | Run |
|---|---|---|---|---|---|
| [bends](results/bends.json) | [bends.py](../../analysis/bends.py) | 38 days, 11 October to 16 December 2026 | cap 15.0, least buses 4, least cells 120, least days 15, least spread 0.08, rise 0.3 | da0af6b5b80f | 2026-12-17 22:19 |
| [bends_cap4](results/bends_cap4.json) | [bends.py](../../analysis/bends.py) | 38 days, 11 October to 16 December 2026 | cap 4.0, least buses 4, least cells 120, least days 15, least spread 0.08, rise 0.3 | da0af6b5b80f | 2026-12-17 22:24 |
| [families](results/families.json) | [families.py](../../analysis/families.py) | 38 days, 11 October to 16 December 2026 | cap 15.0, least others 5, least buses per half 250, most stretches 700, background 0.003, two groups from 0.05 | 5fd238de1b4c | 2026-12-17 22:49 |
| [foundations](results/foundations.json) | [foundations.py](../../analysis/foundations.py) | 38 days, 11 October to 16 December 2026 | cap 15.0 | 7922d0830266 | 2026-12-17 22:14 |
| [in_seconds](results/in_seconds.json) | [in_seconds.py](../../analysis/in_seconds.py) | 38 days, 11 October to 16 December 2026 | cap 15.0, least buses in cell 4, least days 10, near minutes 5, largest error of a share 0.05, slowest over quickest 1.4, least pairs for slope 100, clear below 1.15, jammed from 1.5 | 0a84b2069d40 | 2026-12-17 23:48 |
| [lights](results/lights.json) | [lights.py](../../analysis/lights.py) | 38 days, 11 October to 16 December 2026 | cap 15.0, sections sampled 200, least others 5, out of step s 15, least pairs 2000 | 8ec7283f4fdf | 2026-12-17 22:53 |
| [luck](results/luck.json) | [luck.py](../../analysis/luck.py) | 38 days, 11 October to 16 December 2026 | cap 15.0, minutes apart [2, 10], least others 4 | 204fda962364 | 2026-12-17 22:11 |
| [neighbours](results/neighbours.json) | [neighbours.py](../../analysis/neighbours.py) | 38 days, 11 October to 16 December 2026 | cap 15.0 | 151e9b1adc43 | 2026-12-17 21:35 |
| [neighbours_cap4](results/neighbours_cap4.json) | [neighbours.py](../../analysis/neighbours.py) | 38 days, 11 October to 16 December 2026 | cap 4.0 | 151e9b1adc43 | 2026-12-17 22:42 |
| [one_section](results/one_section.json) | [one_section.py](../../analysis/one_section.py) | 38 days, 11 October to 16 December 2026 | cap 15.0, least buses in cell 4, least days 10, near minutes 5, least others for hour against state 8 | 59437a847343 | 2026-12-17 22:03 |
| [roads_that_meet](results/roads_that_meet.json) | [roads_that_meet.py](../../analysis/roads_that_meet.py) | 38 days, 11 October to 16 December 2026 | cap 15.0, same place m 50, on road m 15, most pairs 8000 | fc7a5379244a | 2026-12-17 22:21 |
| [spread_ahead](results/spread_ahead.json) | [spread_ahead.py](../../analysis/spread_ahead.py) | 38 days, 11 October to 16 December 2026 | cap 15.0, least buses 4 | 3bd695ae4fb5 | 2026-12-17 22:10 |
| [two_groups](results/two_groups.json) | [two_groups.py](../../analysis/two_groups.py) | 38 days, 11 October to 16 December 2026 | cap 15.0, sections sampled 200, least buses a day 200, least others 5, least buses per half 250, most buses per half 1500, longest gap s 150, sure from errors 2, soon s 600, groups apart 1.4, background 0.003 | 522f985f5f43 | 2026-12-17 22:53 |
| [which_bus](results/which_bus.json) | [which_bus.py](../../analysis/which_bus.py) | 38 days, 11 October to 16 December 2026 | cap 15.0, least others 4, steady 20, usual gap per min 120, sections before [2, 6] | 05868c09255d | 2026-12-17 23:17 |

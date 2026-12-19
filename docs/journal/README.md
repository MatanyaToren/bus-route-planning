<!-- Built by analysis/journal.py from source/README.template. Change that, not this. -->

# Research journal

We want to plan bus routes that are quick but don't leave you late more often than you can accept. You can be late because your bus is slow. You can also be late because a bus came early and you missed it. So knowing the average travel time isn't enough. You need to know how much it varies, and what makes it vary. This journal collects what we've measured about that so far, on buses in the Tel Aviv area.

We started from a guess in two parts:

- **A.** When one piece of road is slow, the roads near it tend to be slow too. How strongly they are tied together depends on how congested they are, not on the time of day.
- **B.** How congested they are does depend on the time of day.

## What we found so far

- The time of day matters only because it brings traffic. Two equally congested roads give almost the same travel times at 8:00 and at noon ([2.2](02-one-section.md#22-is-it-the-hour-or-the-traffic)).
- On many sections, travel times come in two groups, a quick one and a slow one, also within one hour of the day. Two lognormals mixed together describe them about as well as anything could. A single one is only a rough description, and in a jam it's too optimistic about not missing an early bus ([2.4](02-one-section.md#24-what-distribution-do-travel-times-follow)).
- The traffic lights are part of the reason: two buses have similar luck if they come one light cycle apart ([2.7](02-one-section.md#27-why-are-there-two-groups-of-buses)).
- How much of the uncertainty is about the road depends a lot on the section. On the typical section the road explains 33% of the variance in seconds, and how one bus differs from the next the rest. But a quarter of the sections are below 15% and a quarter above 58%. On a longer ride the road matters more, 69% over eight sections ([2.5](02-one-section.md#25-how-much-would-it-help-to-know-the-road)).
- At the same level of congestion, two buses on the same road differ by 26 to 34 seconds on the typical section. That's several times more than the half hours, the hours of the day or the lines at that level differ ([2.5](02-one-section.md#buses-at-the-same-level-of-congestion)).
- On one section, buses differ by close to a fixed percentage of the travel time: when the section takes twice as long, they differ by about 85% more seconds. Over three sections in a row it's only 50%, so there percentages mislead in a jam. We give results in seconds ([2.5](02-one-section.md#percent-or-seconds)).
- What matters for being late is the slow end, and that changes with congestion. In half hours over 2.5, the slowest 1% of the buses on the typical section are 335 seconds above the median, against 83 on a clear road. There, a limit learnt from the hour of the day is passed by 19% of the buses instead of 5%, and one learnt from the last buses before it by 13%. Lines and hours of the day differ by more seconds in a jam, but next to how much single buses differ there it's little, and we have too few buses per line in a jam to tell which line is the slow one ([2.9](02-one-section.md#real-but-can-we-use-it)).
- We can predict only a small part of one bus's time. On days the forecast never saw, the half hour of the day removes 10% of a section's variance, the line alone hardly anything, the last buses a little more, and how slow the bus itself has been so far almost nothing. That's over all buses; in a jam the picture is different (next point). Once the congestion of the half hour is known, nothing we tried helps much on most sections, though on a few the line does ([2.8](02-one-section.md#can-we-guess-which-bus-is-slower)). So a forecast has to give the whole distribution at that congestion ([2.5](02-one-section.md#what-can-tell-us-how-long-one-bus-will-take), [2.8](02-one-section.md#28-what-makes-one-bus-slower-than-the-next)).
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
| Buses first seen standing at a stop no longer look slower on the section before it | ✓ | on the typical section, they take over 5 s longer than other buses of the same half hour and day with the old times, and less than 2 s more or less with the new ones | [1](01-data.md) |
| The corrected stop times are right on average, but make single buses look more different, most where reports are far apart | ✓ | the spread between buses of a half hour is larger than with the old times on over two thirds of the sections; on the typical section by over 3%, and by over 10% where reports come over 120 s apart, where standing buses take less than 5 s more or less than the others | [1](01-data.md) |
| At nearly every stop, a truncated normal describes where in the gap a bus really arrived almost as well as anything we tried | ✓ | on held-out days, stop by stop: at nine stops in ten it beats 'anywhere in the gap' by over 0.3 per case, and no other family beats it by over 0.05 per case | [1](01-data.md) |
| How early buses really arrive, compared with constant speed, is different from stop to stop | ✓ | the real spread between stops is over twice the one from chance, measured with two halves of the days | [1](01-data.md) |
| Where buses are more often caught standing, they really arrived earlier than constant speed says | ✓ | rank correlation over stops above 0.3 | [1](01-data.md) |
| A bus that waited between two reports gets a stop time that is often too late | ✓ | with the report at the stop hidden, constant speed puts the arrival after the moment the bus was already standing there in over 25% of cases, while a bus rolling past is timed within 10 s at the median | [1](01-data.md) |
| Errors in our stop times spread a bus's delay over two sections when its reports come about a minute apart, and make it look slow on one and fast on the next when they come two minutes apart or more | ✓ | with 55–70 s between reports, a bus's delay goes along with the next section over 1.2 times as much as with the one after it; with 100–150 s and with more, clearly less than with the one after it, and clearly below 0 | [2](02-one-section.md) |
| Most sections, and nearly all buses, are on roads that several lines share | ✓ | over half of the sections and over 85% of the buses are on sections with two lines or more | [2](02-one-section.md) |
| Some lines really are slower or faster than others on the same section at the same time of day | ✓ | on the typical section, the two halves of the days agree with a correlation over 0.3, and lines differ by at least 3 seconds at the same half hour | [2](02-one-section.md) |
| How a line differs depends on the time of day | ✓ | on the typical section, what the half hour adds to a line's average over the day is at least 0.8 times that average, and the difference at the same half hour is over 1.25 times the day's average | [2](02-one-section.md) |
| During the day, it's the traffic that makes buses slow, not the hour | ✓ | from 7:00 to 19:00, on equally congested roads (1.1 to 1.8), the medians of the three parts of the day are less than 8% apart | [2](02-one-section.md) |
| To find half hours of other days that are like a heavily jammed one, look for the same congestion and not for the same time of day | ✓ | each section by itself: in half hours over 2.5, on the typical section, the other days' half hours at the same time of day are over 1.5 times as far off as those at the same congestion, and over 30 s too quick on average; congestion is closer on over 80% of the sections | [2](02-one-section.md) |
| Relative to their travel time, buses are about equally predictable up to a congestion of about 1.5, and less and less beyond that | ✓ | the range that holds 90% of the buses (in logs) varies by less than 10% for a congestion of 1 to 1.5, grows with every class above that, and is over 1.3 times as wide above 2.5 as at 1.25 to 1.5 | [2](02-one-section.md) |
| Two lognormals mixed together describe the travel times about as well as anything could, except in the hours that are usually heavily jammed | ✓ | taking each hour by itself, on one section and on three, at every usual congestion up to 2.5, their largest error is at most 0.5 points above that of a smoothed histogram of the other days; and also above 2.5 when half hours of the same congestion on their day are taken together | [2](02-one-section.md) |
| A single lognormal is a rough description | ✓ | on one section, at every level of congestion, its largest error is over 0.8 points above that of two lognormals | [2](02-one-section.md) |
| In a heavy jam, more buses are early than a single lognormal says | ✓ | above a congestion of 2.5, over 1.4% of the buses are faster than its limit for the fastest 1%, both when each hour is taken by itself and when half hours of the same congestion are taken together; with two lognormals under 1.5% both ways | [2](02-one-section.md) |
| The normal distribution makes very slow buses look rarer than they are | ✓ | at every level of congestion, over 2% of the buses on one section are slower than its limit for the slowest 1% | [2](02-one-section.md) |
| On many sections there really are two groups of buses | ✓ | without using our stop times, two lognormals are clearly better in over 30% of the cases, against under 5% for simulated buses with one lognormal | [2](02-one-section.md) |
| The two groups are not simply different lines | ✓ | two groups show up in single lines at least 0.7 times as often as in as many buses of all lines | [2](02-one-section.md) |
| At the same congestion, the groups are not a road that is jammed one moment and clear the next | ✓ | a bus that comes up to 10 minutes after a slow one of its line is less than 20 points more likely to be slow than after a quick one, and roads with a congestion under 1.1 show two groups in over 30% of the cases | [2](02-one-section.md) |
| Where a bus falls in the traffic-light cycle is part of why it's slower or faster than the next | ✓ | the correlation between two buses 100–120 s apart is over 0.05 and five standard errors above that at 50–60 s and at 160–170 s, also for buses that report out of step; over half of the sections show it clearly, and under 5% the opposite | [2](02-one-section.md) |
| On a clear road, a bus soon after the last one of its line is faster, and one long after it is slower, on most stretches | ✓ | under 1.25 times the free-road time, for one section and for 8: over 2.5% faster and over 2.5% slower on the median stretch, and on at least three quarters of the stretches in that direction | [2](02-one-section.md) |
| In a heavy jam, a bus soon after the last one of its line is no longer faster | ✓ | on single sections measured both ways: over 3% faster on the median section on a clear road, and under 2% faster or slower over 1.8 times the free-road time; less of an advantage on over two thirds of them | [2](02-one-section.md) |
| On most stretches, the line, the gaps ahead and the ride so far explain only a small part of how buses differ | ✓ | on other days than those learnt from, at every level of congestion with at least 30 stretches, the three together explain less than 10% on the median stretch and less than 20% on nine in ten, for one section and for 8 | [2](02-one-section.md) |
| On the same section, the three explain less in a heavy jam than on a clear road | ✓ | on single sections measured both ways, the part not explained is larger in a heavy jam on at least two thirds of them | [2](02-one-section.md) |
| How much of the differences the road explains is very different from section to section | ✓ | a tenth of the sections have over three times the share of another tenth, and the real standard deviation between sections is over three times that of chance | [2](02-one-section.md) |
| In a jam travel times spread out more, and the odd ones out are more often fast than slow | ✓ | on one section, from clear to jammed, the standard deviation of the log grows by over 15%, and its skewness goes from above -0.1 to below -0.15 | [2](02-one-section.md) |
| How much of the uncertainty is about the bus differs a lot from section to section | ✓ | in seconds, on one section, a quarter of the sections have a bus part under 45% and a quarter over 70% | [2](02-one-section.md) |
| On the typical section most of the uncertainty is about the bus; the longer the ride, the more it's about the road | ✓ | in seconds, on the typical section the differences between buses make up 50–70% of its variance, less on three sections, and less again on eight | [2](02-one-section.md) |
| At the same level of congestion, buses on the same road differ several times more than half hours, hours of the day or lines do | ✓ | on the same sections at the four levels under 1.8, each half hour's level set by other buses than those measured: on the typical section, two buses at most 5 minutes apart differ at least 2.5 times as much, in seconds, as half hours, hours or lines at that level | [2](02-one-section.md) |
| Of what we know in advance, the half hour of the day tells most about a bus's travel time, and its line alone hardly anything | ✓ | on days not learnt from, on the typical section, the average at that half hour removes over 5 times as much of the variance as the line's average | [2](02-one-section.md) |
| The last buses before it improve the forecast a little, and how slow the bus itself was on its last sections hardly at all | ✓ | on the typical section, added to the forecast from line and half hour, the last buses remove at least 2 more points of the variance, and the bus's own last sections less than 1 | [2](02-one-section.md) |
| Only a small part of one bus's travel time can be predicted, and once the congestion is known, almost nothing | ✓ | on days not learnt from, everything we tried together removes less than 25% of the variance on the typical section, and less than 5% within each of the four levels under 1.8 | [2](02-one-section.md) |
| In heavy congestion the slow end is minutes from the median, on a clear road well under two | ✓ | on the typical section, the slowest 1% are over 150 s above the median in half hours over 2.5 and under 90 s in half hours under 1.1; over 3 sections in a row, the slowest 5% are over 300 s above it over 2.5 | [2](02-one-section.md) |
| A limit learnt from the hour of the day fails in heavy congestion, and one from the last buses before it fails less | ✓ | on one and on three sections, in half hours over 2.5, the typical section has over 10% of its buses later than the 95% limit of its half hour, and fewer than that past the limit from the last buses; under 1.25 both are between 2% and 7% | [2](02-one-section.md) |
| At the same level of congestion, lines and hours of the day differ by two to three and a half times as many seconds in a heavy jam as on a clear road, at the median and at the slow end | ✓ | on one section, the typical difference between lines and between half hours, in the median and in the 95% limit, is between 1.75 and 3.75 times as large over 2.5 as under 1.1; and on a tenth of the sections the lines' 95% limits differ by over 40 s over 2.5 | [2](02-one-section.md) |
| In a jam, lines differ by more seconds than on a clear road, but too little to estimate from the buses we have | ✓ | on one section, on the typical section: over 1.8, the lines' true spread is smaller than the chance error of a line's average, and using the line removes under 1% of the variance on new days; under 1.1, the true spread is the larger and using the line helps on over 75% of the sections | [2](02-one-section.md) |
| Taking one hour of the day at a time doesn't remove the second group of buses | ✓ | with 250 buses for learning and 250 for judging in every case, at each of the four levels under 1.8, two lognormals are clearly better in at least 15% of the hours, and at least 0.8 times as often as in half hours of the same congestion taken together | [2](02-one-section.md) |
| On one section, buses differ by close to a fixed percentage of the travel time; over several sections in a row, by clearly less than that | ✓ | when a section takes longer, the differences between buses in seconds grow with a typical slope (on a log scale) between 0.8 and 1.05; on 3 sections it is under 0.7, and on 8 lower still | [2](02-one-section.md) |
| The more congested a road usually is, the more it differs from day to day | ✓ | the size of the differences grows through all five levels of congestion | [3](03-days-differ.md) |
| It's the traffic and not the hour that makes days differ | ✓ | at a usual congestion of 1.25 to 1.8, the three parts of the day from 7:00 to 19:00 are less than 40% apart | [3](03-days-differ.md) |
| Days really do differ; it's not just that we have few buses | ✓ | after throwing away three quarters of the buses, the size and the correlation change by less than 10%, while with averages the size changes by more than 20% | [3](03-days-differ.md) |
| The day of the week tells us little | ✓ | it explains less than 15% of how days differ | [3](03-days-differ.md) |
| A slow road is mostly back to normal within a few hours, also where there's traffic | ✓ | the correlation with later is over 0.45 after half an hour and under 0.3 after two hours, and never clearly higher on congested roads | [3](03-days-differ.md) |
| Neighbouring sections are slow together, and more so where there's traffic | ✓ | the correlation grows with every level of congestion from 1.1 up, and from 1.25 up it is clearly higher than under 1.1; sections far apart show none; and simulated data with a fixed correlation stays flat | [4](04-neighbours.md) |
| It's not about the place: the same two sections go together more when they're congested | ✓ | for the same pairs, the correlation is higher in their congested hours by over three standard errors | [4](04-neighbours.md) |
| It's not about the hour either, at least from 7:00 to 19:00 | ✓ | predicted from congestion alone, the correlation is less than 0.07 off at every hour | [4](04-neighbours.md) |
| Two sections further on, it's nearly gone | ✓ | the correlation two sections apart is less than a third of that between neighbours | [4](04-neighbours.md) |
| On average slowness moves forward, in the direction of driving | ✓ | half an hour and an hour apart, the section behind now and the one ahead later go together more than the reverse, by over two standard errors | [4](04-neighbours.md) |
| In dozens of pairs, the section behind is fine until the one ahead gets really slow, and then it gets slow too, as if a queue backed up into it | ✓ | at least 50 pairs, and over four times as many as by chance | [5](05-queues.md) |
| It happens mostly behind the slow section, less in front of it, and not between roads far apart | ✓ | more than twice as many behind as ahead, and far apart about as many as by chance | [5](05-queues.md) |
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
| [arrivals](results/arrivals.json) | [arrivals.py](../../analysis/arrivals.py) | 7 days, 2 December to 17 December 2026 | cap 15.0, least cells 20, bin minutes 30, gap cuts s [75, 120], least scatter 100, braking m s2 1.2 | c7f8c9cb168f | 2026-12-18 23:37 |
| [bends](results/bends.json) | [bends.py](../../analysis/bends.py) | 54 days, 2 September to 17 December 2026 | cap 15.0, least buses 4, least cells 120, least days 15, least spread 0.08, rise 0.3 | 6cf288e4cdac | 2026-12-19 00:22 |
| [bends_cap4](results/bends_cap4.json) | [bends.py](../../analysis/bends.py) | 54 days, 2 September to 17 December 2026 | cap 4.0, least buses 4, least cells 120, least days 15, least spread 0.08, rise 0.3 | 6cf288e4cdac | 2026-12-19 11:22 |
| [bus_differences](results/bus_differences.json) | [bus_differences.py](../../analysis/bus_differences.py) | 54 days, 2 September to 17 December 2026 | cap 15.0, least others 4, least in half hour 5, steady 20, least buses 300, levels [1.25, 1.8], line gap cuts [0.4, 0.7, 1.3, 2.0], any gap cuts min [0.5, 2.0, 5.0], sections before [2, 6], near [0.1, 0.4], far [1.5, 3.0], close min [0.25, 0.5], least bunched 30, runs [1, 8] | bba6e45509fb | 2026-12-18 23:40 |
| [by_congestion](results/by_congestion.json) | [by_congestion.py](../../analysis/by_congestion.py) | 54 days, 2 September to 17 December 2026 | cap 15.0, least in half hour 5, least buses 200, least days 10, least in group 5, near minutes 5, states [1.1, 1.25, 1.5, 1.8, 2.5] | 82725996836b | 2026-12-18 23:54 |
| [families](results/families.json) | [families.py](../../analysis/families.py) | 54 days, 2 September to 17 December 2026 | split hour, same size 0, cap 15.0, least others 4, least buses per half 250, most stretches 700, background 0.003, two groups from 0.05 | d5435cbaf855 | 2026-12-18 23:51 |
| [families_hour_250](results/families_hour_250.json) | [families.py](../../analysis/families.py) | 54 days, 2 September to 17 December 2026 | split hour, same size 250, cap 15.0, least others 4, least buses per half 250, most stretches 700, background 0.003, two groups from 0.05 | d5435cbaf855 | 2026-12-18 23:59 |
| [families_state_250](results/families_state_250.json) | [families.py](../../analysis/families.py) | 54 days, 2 September to 17 December 2026 | split state, same size 250, cap 15.0, least others 4, least buses per half 250, most stretches 700, background 0.003, two groups from 0.05 | d5435cbaf855 | 2026-12-19 00:00 |
| [foundations](results/foundations.json) | [foundations.py](../../analysis/foundations.py) | 54 days, 2 September to 17 December 2026 | cap 15.0 | b941dd83c9a4 | 2026-12-18 23:35 |
| [in_seconds](results/in_seconds.json) | [in_seconds.py](../../analysis/in_seconds.py) | 54 days, 2 September to 17 December 2026 | cap 15.0, least buses in cell 4, least days 10, near minutes 5, largest error of a share 0.05, slowest over quickest 1.4, least pairs for slope 100, clear below 1.15, jammed from 1.5 | 5b12c3f49e29 | 2026-12-19 00:19 |
| [lights](results/lights.json) | [lights.py](../../analysis/lights.py) | 54 days, 2 September to 17 December 2026 | cap 15.0, sections sampled 200, least others 4, out of step s 15, least pairs 2000 | 7a4e526ac2a9 | 2026-12-19 00:06 |
| [lines](results/lines.json) | [lines.py](../../analysis/lines.py) | 54 days, 2 September to 17 December 2026 | least buses 5, least places 10, least cell 4, cap 15.0 | 0f6f3fb817e2 | 2026-12-18 23:47 |
| [luck](results/luck.json) | [luck.py](../../analysis/luck.py) | 54 days, 2 September to 17 December 2026 | cap 15.0, minutes apart [2, 10], least others 4 | 8f2bc76348d6 | 2026-12-19 00:26 |
| [neighbours](results/neighbours.json) | [neighbours.py](../../analysis/neighbours.py) | 54 days, 2 September to 17 December 2026 | cap 15.0 | b6f9e2bb5108 | 2026-12-19 00:46 |
| [neighbours_cap4](results/neighbours_cap4.json) | [neighbours.py](../../analysis/neighbours.py) | 54 days, 2 September to 17 December 2026 | cap 4.0 | b6f9e2bb5108 | 2026-12-19 01:04 |
| [one_section](results/one_section.json) | [one_section.py](../../analysis/one_section.py) | 54 days, 2 September to 17 December 2026 | cap 15.0, least buses in cell 4, least days 10, near minutes 5, least others for hour against state 8, least buses for congestion 5 | 397a5de30a83 | 2026-12-18 23:47 |
| [predict](results/predict.json) | [predict.py](../../analysis/predict.py) | 54 days, 2 September to 17 December 2026 | cap 15.0, least buses 20, sections before 5, sections before from 2, gap part minutes 120, road buses 3, road minutes 30, least buses per half 400, least buses per level half 100, levels [1.1, 1.25, 1.5, 1.8, 2.5], least in half hour 5 | 79d17b5c86ae | 2026-12-18 23:53 |
| [real_or_usable](results/real_or_usable.json) | [real_or_usable.py](../../analysis/real_or_usable.py) | 54 days, 2 September to 17 December 2026 | cap 15.0, least buses per half 20, least groups 3, least in half hour 5 | eb431658bdd6 | 2026-12-18 23:56 |
| [ridges](results/ridges.json) | [ridges.py](../../analysis/ridges.py) | 54 days, 2 September to 17 December 2026 | cap 15.0, least buses 60, lines 6, sections before 5, sections before from 2, gap part minutes 120, bars 80, road buses 3, road minutes 30, ride cuts [-0.15, -0.05, 0.05, 0.15], gap cuts [0.5, 0.8, 1.25, 2.0], least in half hour 5, typical least buses 2000 | 562fe4520f90 | 2026-12-18 23:55 |
| [roads_that_meet](results/roads_that_meet.json) | [roads_that_meet.py](../../analysis/roads_that_meet.py) | 54 days, 2 September to 17 December 2026 | cap 15.0, same place m 50, on road m 15, most pairs 8000 | 40b516b30658 | 2026-12-19 00:24 |
| [same_hour_or_level](results/same_hour_or_level.json) | [same_hour_or_level.py](../../analysis/same_hour_or_level.py) | 54 days, 2 September to 17 December 2026 | cap 15.0, least in half hour 5, least left 2, least days 10, least half hours 100, least at level 20, states [1.1, 1.25, 1.5, 1.8, 2.5] | c4e5363fef1d | 2026-12-19 11:45 |
| [spread_ahead](results/spread_ahead.json) | [spread_ahead.py](../../analysis/spread_ahead.py) | 54 days, 2 September to 17 December 2026 | cap 15.0, least buses 4 | 2ab6c5082cd8 | 2026-12-19 00:26 |
| [stop_bounds](results/stop_bounds.json) | [stop_bounds.py](../../analysis/stop_bounds.py) | 7 days, 2 December to 17 December 2026 | kmh per m s 3.6, least buses 30, at stop m 25.0 | c2cfc49f6398 | 2026-12-18 23:38 |
| [stop_error](results/stop_error.json) | [stop_error.py](../../analysis/stop_error.py) | 38 days, 11 October to 16 December 2026 | gaps {'1 min': [45, 75], '2 min': [105, 135]}, least cases 600, selected cases 3000, at stop m 25.0, u0 kept [0.02, 0.98] | 51633769bb9a | 2026-12-18 23:17 |
| [tails](results/tails.json) | [tails.py](../../analysis/tails.py) | 54 days, 2 September to 17 December 2026 | cap 15.0, least buses 200, least days 10, least for a limit 40, least judged per half 100, road buses 3, road minutes 30, over s [120, 300], levels [1.1, 1.25, 1.5, 1.8, 2.5], least in half hour 5 | c3366d166c14 | 2026-12-18 23:55 |
| [two_groups](results/two_groups.json) | [two_groups.py](../../analysis/two_groups.py) | 54 days, 2 September to 17 December 2026 | cap 15.0, sections sampled 200, least buses a day 200, least others 4, least buses per half 250, most buses per half 1500, longest gap s 150, sure from errors 2, soon s 600, groups apart 1.4, background 0.003 | 65114a89f26c | 2026-12-19 00:06 |

<!-- Built by analysis/journal.py from source/README.template. Change that, not this. -->

# Research journal

We want to plan bus routes that are quick but don't leave you late more often than you can accept. For that, knowing the average travel time isn't enough. You need to know how much it varies, and what makes it vary. This journal collects what we've measured about that so far, on buses in the Tel Aviv area.

We started from a guess in two parts:

- **A.** When one piece of road is slow, the roads near it tend to be slow too. How strongly they are tied together depends on how congested they are, not on the time of day.
- **B.** How congested they are does depend on the time of day.

## What we found so far

- The time of day matters only because it brings traffic. Two equally congested roads give almost the same travel times at 8:00 and at noon ([2.2](02-one-section.md#22-is-it-the-hour-or-the-traffic)).
- However congested the road is, travel times follow a lognormal distribution quite closely ([2.4](02-one-section.md#24-what-distribution-do-travel-times-follow)).
- On a short piece of road, most of the uncertainty is about the bus itself: the road explains only 37% of the variance. On a longer ride the road matters more, 59% over eight sections ([2.5](02-one-section.md#25-how-much-would-it-help-to-know-the-road)).
- If a piece of road is slower than usual today, the next one probably is too, and more so where it's congested ([chapter 4](04-neighbours.md)).
- When the last few buses were unusually slow, the next one is not just likely to be slow, it's also harder to predict ([chapter 7](07-next-bus.md)).

## A few words we use

**Section**: the road from one stop to the next. We put together all the lines that drive it.

**Usual time**: how long a section takes on average at a given half hour of the day.

**Congestion**: how long a section takes compared with a free road. A congestion of 1.5 means it takes one and a half times as long. The time on a free road is the section's usual time in its quietest hours: we sort the half hours of the day from quick to slow, and take the one that only a tenth of them beat.

We need congestion in two versions:

- **Congestion at the moment** is about one half hour on one day. For every bus, we look at the other buses on the same section in the same half hour, and divide their average time by the time on a free road. The bus itself is left out, or its own delay would count as congestion.
- **Usual congestion** is about a normal day. It's the section's usual time at that half hour, divided by the time on a free road.

So a road can have a usual congestion of 1.2 at 8:00, and still be at 2 this morning.

**Day deviation**: how much slower or faster than usual a section is today. Every bus that drives it in that half hour feels it.

**Scatter**: how much buses differ from each other on the same section in the same half hour.

Many figures have a log scale, because we care about ratios: 0.1 is about 10% slower, 0.4 is about 50% slower, 0.7 is twice as slow. The number after a ± is the standard error.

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

## All the conclusions in one table

Every conclusion comes with a test that the code runs each time the journal is built. If we add days and a conclusion stops being true, it shows up here.

| Conclusion | State | Condition checked by the code | Entry |
|---|---|---|---|
| Nine out of ten stop times are less than about 20 seconds off | ✓ | with reports 45–75 s apart, nine in ten estimates are less than 25 s off | [1](01-data.md) |
| Our timing errors spread delays over neighbouring sections, but don't make equal buses look different | ✓ | with reports under 25 s apart, a bus's delay goes along with the next section no more than with the one after it; with 55–70 s, over 1.5 times as much; and never clearly less | [2](02-one-section.md) |
| Most sections, and nearly all buses, are on roads that several lines share | ✓ | over half of the sections and over 85% of the buses are on sections with two lines or more | [2](02-one-section.md) |
| Some lines really are a bit slower or faster than others on the same section | ✓ | measured on two halves of the days, the differences have a correlation over 0.8, and are typically between 3% and 10% | [2](02-one-section.md) |
| During the day, it's the traffic that makes buses slow, not the hour | ✓ | from 7:00 to 19:00, on equally congested roads (1.1 to 1.8), the medians of the three parts of the day are less than 8% apart | [2](02-one-section.md) |
| Relative to their travel time, buses are about equally predictable until the road is badly jammed | ✓ | the range that holds 90% of the buses (in logs) varies by less than 17% for a congestion of 1 to 1.8, and is over 1.3 times as wide above 2.5 | [2](02-one-section.md) |
| Travel times on a section are close to lognormal, with or without traffic | ✓ | on days not used for the fit, for one section and for three, at every level of congestion: 4–6% of the buses exceed the 95% limit, 0.5–1.5% exceed the 99% limit, and a smoothed histogram is less than 0.05 per bus better | [2](02-one-section.md) |
| The normal distribution makes very slow buses look rarer than they are | ✓ | at every level of congestion it fits worse than the lognormal, and on one section over 2% of the buses exceed its 99% limit | [2](02-one-section.md) |
| Two lognormals mixed together fit slightly better than one | ✓ | better at every level of congestion, but by less than 0.05 per bus | [2](02-one-section.md) |
| In a jam travel times spread out more, and the odd ones out are more often fast than slow | ✓ | on one section, from clear to jammed, the standard deviation of the log grows by over 15%, and its skewness goes from about zero to below -0.15 | [2](02-one-section.md) |
| On one section most of the uncertainty is about the bus; the longer the ride, the more it's about the road | ✓ | the bus itself makes up 50–70% of the variance on one section, less on three, and less again on eight | [2](02-one-section.md) |
| Knowing how the road is today helps a lot where there's usually traffic, and hardly at all where there isn't | ✓ | once place and time are known, the bus itself makes up less than half of the variance where the usual congestion is over 1.8, and over 80% where it's under 1.1 | [2](02-one-section.md) |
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

## Where the numbers come from

All figures and numbers are made by code from these files. To redo everything, run `bash analysis/run_journal.sh`.

| Result | Script | Days | Settings | Code | Run |
|---|---|---|---|---|---|
| [bends](results/bends.json) | [bends.py](../../analysis/bends.py) | 38 days, 11 October to 16 December 2026 | cap 15.0, least buses 4, least cells 120, least days 15, least spread 0.08, rise 0.3 | e050ef127534 | 2026-12-17 21:40 |
| [families](results/families.json) | [families.py](../../analysis/families.py) | 38 days, 11 October to 16 December 2026 | cap 15.0, least others 5, least buses per half 250, most stretches 700, background 0.003, two groups from 0.05 | 811f4cc9a13c | 2026-12-17 22:05 |
| [foundations](results/foundations.json) | [foundations.py](../../analysis/foundations.py) | 38 days, 11 October to 16 December 2026 | cap 15.0 | 7922d0830266 | 2026-12-17 22:14 |
| [luck](results/luck.json) | [luck.py](../../analysis/luck.py) | 38 days, 11 October to 16 December 2026 | cap 15.0, minutes apart [2, 10], least others 4 | 204fda962364 | 2026-12-17 22:11 |
| [neighbours](results/neighbours.json) | [neighbours.py](../../analysis/neighbours.py) | 38 days, 11 October to 16 December 2026 | cap 15.0 | 151e9b1adc43 | 2026-12-17 21:35 |
| [one_section](results/one_section.json) | [one_section.py](../../analysis/one_section.py) | 38 days, 11 October to 16 December 2026 | cap 15.0, least buses in cell 4, least days 10, near minutes 5, least others for hour against state 8 | 59437a847343 | 2026-12-17 22:03 |
| [roads_that_meet](results/roads_that_meet.json) | [roads_that_meet.py](../../analysis/roads_that_meet.py) | 38 days, 11 October to 16 December 2026 | cap 15.0, same place m 50, on road m 15, most pairs 8000 | 8d0bfa440f91 | 2026-12-17 21:47 |
| [spread_ahead](results/spread_ahead.json) | [spread_ahead.py](../../analysis/spread_ahead.py) | 38 days, 11 October to 16 December 2026 | cap 15.0, least buses 4 | 3bd695ae4fb5 | 2026-12-17 22:10 |

## The days

We use 38 days, Sunday to Thursday, from 06:00 to 23:00. Together they have 41 million cases of a bus driving a section. We dropped a day if, for any three hours, more than 15% of the usual rides or stop times were missing. The fingerprint is a hash of that day's raw files, so you can check that you have the same data.

| Day | Used | Source | Raw files | Fingerprint | Reports | Bus rides | Stops timed |
|---|---|---|--:|---|--:|--:|--:|
| Sun 11 Oct 2026 | yes | history service | 361 | `e2759bb4f75b9890` | 2,554,601 | 41,409 | 87% |
| Mon 12 Oct 2026 | yes | history service | 361 | `6fc8b0553c1a4fc5` | 2,550,156 | 41,501 | 88% |
| Tue 13 Oct 2026 | yes | history service | 361 | `b0b11ab5543a9c3f` | 2,551,801 | 41,345 | 88% |
| Wed 14 Oct 2026 | yes | history service | 361 | `3e3e240149436644` | 2,583,301 | 41,253 | 87% |
| Thu 15 Oct 2026 | yes | history service | 361 | `05bf02acb53edb66` | 2,515,836 | 41,116 | 89% |
| Sun 18 Oct 2026 | yes | history service | 361 | `4c12c738b219334f` | 2,449,089 | 41,326 | 87% |
| Mon 19 Oct 2026 | yes | history service | 361 | `150ec0517ee60c47` | 2,612,679 | 41,853 | 88% |
| Tue 20 Oct 2026 | yes | history service | 361 | `12bba74f563ef174` | 2,560,695 | 41,795 | 89% |
| Wed 21 Oct 2026 | yes | history service | 361 | `b10ce0413dff4ad0` | 2,574,577 | 41,794 | 88% |
| Thu 22 Oct 2026 | yes | history service | 361 | `a2d2e12a04004362` | 2,538,652 | 41,411 | 86% |
| Sun 25 Oct 2026 | yes | history service | 361 | `5e150671f2f34cbc` | 2,601,219 | 41,419 | 83% |
| Mon 26 Oct 2026 | yes | history service | 361 | `ce7725ba66d2401d` | 2,717,758 | 41,592 | 86% |
| Tue 27 Oct 2026 | no: rides down to 66% and timed stops down to 100% of the usual in some three hours | history service | 361 | `f25db7f7d899f058` | 1,642,930 | 29,532 | 90% |
| Wed 28 Oct 2026 | no: rides down to 97% and timed stops down to 76% of the usual in some three hours | history service | 361 | `11df4c6acd2a3e71` | 2,620,855 | 41,274 | 83% |
| Thu 29 Oct 2026 | yes | history service | 361 | `53965b96cf986657` | 2,656,360 | 41,106 | 86% |
| Sun 1 Nov 2026 | yes | history service | 361 | `2b168c03f1604453` | 2,363,183 | 40,028 | 87% |
| Mon 2 Nov 2026 | yes | history service | 361 | `4871e6fe69d8dcfc` | 2,598,173 | 41,557 | 90% |
| Tue 3 Nov 2026 | yes | history service | 361 | `868f6e1d25d83c83` | 2,548,098 | 41,517 | 90% |
| Wed 4 Nov 2026 | yes | history service | 361 | `535186681053bcd0` | 2,561,545 | 41,553 | 90% |
| Thu 5 Nov 2026 | yes | history service | 361 | `cd3b2b6fb0b4260d` | 2,538,868 | 41,400 | 91% |
| Sun 8 Nov 2026 | yes | history service | 361 | `6d25a28fd116391d` | 2,559,129 | 41,554 | 90% |
| Mon 9 Nov 2026 | yes | history service | 361 | `64e92b142f93602b` | 2,450,799 | 39,594 | 90% |
| Tue 10 Nov 2026 | yes | history service | 361 | `031165356c0aad92` | 2,583,302 | 41,332 | 89% |
| Wed 11 Nov 2026 | yes | history service | 361 | `4fd19ef1118fcc08` | 2,565,338 | 41,462 | 89% |
| Thu 12 Nov 2026 | yes | history service | 361 | `883756bae2504608` | 2,531,163 | 41,186 | 90% |
| Sun 15 Nov 2026 | yes | history service | 361 | `34557b132e376f22` | 2,446,937 | 40,963 | 88% |
| Mon 16 Nov 2026 | yes | history service | 361 | `dff700c81e609dcc` | 2,533,563 | 41,393 | 87% |
| Tue 17 Nov 2026 | yes | history service | 361 | `59fa567d6586c645` | 2,533,283 | 41,659 | 90% |
| Wed 18 Nov 2026 | no: rides down to 78% and timed stops down to 45% of the usual in some three hours | history service | 361 | `555211f6d0d2c667` | 2,366,677 | 39,361 | 86% |
| Thu 19 Nov 2026 | no: rides down to 0% and timed stops down to 2% of the usual in some three hours | history service | 361 | `aa9b332c7306a7cf` | 861,913 | 18,187 | 64% |
| Sun 22 Nov 2026 | yes | history service | 361 | `15df3540f8be6e25` | 2,467,122 | 41,644 | 88% |
| Mon 23 Nov 2026 | no: rides down to 98% and timed stops down to 84% of the usual in some three hours | history service | 361 | `b8f9500e86d8cdbe` | 2,509,772 | 41,251 | 83% |
| Tue 24 Nov 2026 | yes | history service | 361 | `2f009cc9e11bcb42` | 2,482,770 | 41,325 | 87% |
| Wed 25 Nov 2026 | yes | history service | 361 | `6cfdf02e5e71999e` | 2,507,721 | 41,568 | 88% |
| Thu 26 Nov 2026 | yes | history service | 361 | `e2f96a0286db1926` | 2,483,950 | 41,245 | 90% |
| Sun 29 Nov 2026 | no: rides down to 76% and timed stops down to 67% of the usual in some three hours | history service | 361 | `d42f9a6ecc44ae78` | 2,414,329 | 39,248 | 79% |
| Mon 30 Nov 2026 | yes | history service | 361 | `a967e35b23a9cd65` | 2,495,198 | 41,328 | 85% |
| Tue 1 Dec 2026 | yes | history service | 361 | `9ebd529699e9331c` | 2,551,959 | 41,377 | 90% |
| Wed 2 Dec 2026 | yes | history service | 361 | `ae6efa162d2c70cc` | 2,509,462 | 41,263 | 89% |
| Thu 3 Dec 2026 | yes | history service | 361 | `f606c598c6e9d5a1` | 2,528,757 | 40,754 | 88% |
| Thu 10 Dec 2026 | no: Hanukkah | snapshot files | 1,430 | `b2bf0d349059d8a2` | 2,334,981 | 38,724 | 82% |
| Sun 13 Dec 2026 | yes | snapshot files | 1,429 | `fbc34fdf0e4fafff` | 2,338,266 | 41,321 | 87% |
| Mon 14 Dec 2026 | yes | snapshot files | 1,428 | `80ad5efe797decf3` | 2,520,149 | 41,419 | 87% |
| Tue 15 Dec 2026 | yes | snapshot files | 1,431 | `d2898e461a046902` | 2,504,594 | 41,438 | 89% |
| Wed 16 Dec 2026 | yes | snapshot files | 1,430 | `aa056df08d7e9b5b` | 2,508,464 | 41,238 | 88% |

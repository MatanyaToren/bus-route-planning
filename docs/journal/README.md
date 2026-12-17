<!-- Built by analysis/journal.py from source/README.template. Change that, not this. -->

# Research journal

What the travel time of a bus depends on, and how uncertain it is. The aim is to plan routes with an accepted risk of arriving late.

**Hypothesis.** **A:** the link between the travel times of close stretches depends on congestion, not on the hour. **B:** congestion depends on the hour.

## Words

| | |
|---|---|
| **Section** | The road from one stop to the next, for all lines that drive it |
| **Usual** | The section's travel time at that half hour, averaged over the days |
| **Congestion** | Travel time ÷ time on the free road: 1.5 is one and a half times slower |
| **Departure** | How far a day is from the usual there, for buses in general |
| **Luck** | How far one bus is from the others of that section and half hour |
| **Link** | Correlation of the departures of two sections, always from different buses |

Departures and luck are logs: 0.10 is about 10% slower, 0.40 about 50%, 0.69 twice. After ± is one standard error, from leaving out one day at a time.

## Chapters

1. [The data](01-data.md)
2. [One bus on one section](02-one-section.md): hour, congestion, line; family of distributions; share explained
3. [How days differ](03-days-differ.md)
4. [Neighbouring sections](04-neighbours.md)
5. [Queues](05-queues.md)
6. [Roads that meet](06-roads-that-meet.md)
7. [The next bus](07-next-bus.md)
8. [Corrections](08-corrections.md)
9. [Open questions](09-open-questions.md)

## Conclusions

The conditions are checked again each time the journal is built.

| Conclusion | State | Condition checked by the code | Entry |
|---|---|---|---|
| A stop time is known to within 10–20 seconds | ✓ | with reports 45–150 s apart, the middle error of the estimated time is under 20 s | [1](01-data.md) |
| Reading times off between reports blurs neighbouring sections into each other; it adds no noise | **?** | with reports under 25 s apart, a bus's luck on the next section goes with this one no more than its luck on the section after it; with 55–70 s it does over 1.5 times as much; and at no distance does it less | [2](02-one-section.md) |
| Most sections, and nearly all bus passages, are shared by several lines | ✓ | over half of the sections and over 85% of the passages have two lines or more | [2](02-one-section.md) |
| A line has a small, lasting offset of its own on a section | **?** | offsets on two halves of the days correlate over 0.8, and their typical size is between 3% and 10% | [2](02-one-section.md) |
| From 07 to 19 the hour matters little once congestion at that moment is known | **?** | at equal congestion now, the middle bus differs by less than 8% between the three parts of the day, for congestion between 1.1 and 1.8 | [2](02-one-section.md) |
| The relative spread is constant up to a congestion of 1.8 and grows beyond it | **?** | the 90% range in logs differs by under 15% among the states from 1 to 1.8, and is over 1.3 times as wide when the road is over 2.5 | [2](02-one-section.md) |
| Travel time on a section is close to lognormal in every state of congestion | ✓ | in every state, for one section and for three, buses on days that were not used for fitting exceed the lognormal's 95% limit in 4–6% of cases and its 99% limit in 0.5–1.5%, and a description without any family gains under 0.05 per bus | [2](02-one-section.md) |
| The normal distribution understates the risk | ✓ | in every state the normal scores below the lognormal, and on one section over 2% of the buses exceed its 99% limit | [2](02-one-section.md) |
| A mixture of two lognormals is slightly better | ✓ | it gains in every state, by under 0.05 per bus | [2](02-one-section.md) |
| In a jam the spread is larger, and leans to the quick side | ✓ | on one section the spread of the log rises from the clearest to the most jammed state by over 15%, and the skew of the log falls through zero to below -0.15 | [2](02-one-section.md) |
| The road's condition explains over a third of the variance on one section, and more on longer stretches | **?** | the share left to the single bus is 50–70% for one section, and falls from one to three to eight sections | [2](02-one-section.md) |
| Today's condition explains most of the remaining uncertainty on congested roads, and almost none on clear ones | **?** | the single bus has under half of it where usual congestion is over 1.8, and over 80% where it is under 1.1 | [2](02-one-section.md) |
| The more congested a place usually is, the more its days differ | ✓ | the size of departures rises through all five levels of usual congestion | [3](03-days-differ.md) |
| At equal congestion, the hour hardly changes how much days differ (07–19) | ✓ | for usual congestion of 1.25 to 1.8, the three daytime periods differ by less than 40% | [3](03-days-differ.md) |
| Days really differ; it is not an effect of few buses | ✓ | with three quarters of the buses thrown away, the measured size and link change by less than 10%, while plain averages change by more than 20% | [3](03-days-differ.md) |
| The day of the week explains little | ✓ | under 15% of the variance returns on the same day of the week | [3](03-days-differ.md) |
| A departure fades within hours, and no slower at congested places | ✓ | its correlation with itself is over 0.45 half an hour later and under 0.3 two hours later, and at no time later is it clearly higher at congested places | [3](03-days-differ.md) |
| Neighbours depart from their usual together, and more so when congested | ✓ | the link rises through all five levels; far sections show none; and made-up data with a fixed link shows no rise | [4](04-neighbours.md) |
| It is the state, not the place: the same pairs are linked more in their congested hours | ✓ | the link of the same pairs is higher when congested, by more than three standard errors | [4](04-neighbours.md) |
| From 07 to 19 congestion alone foretells the link at every hour | ✓ | measured and foretold differ by less than 0.07 at every hour from 07 to 18 | [4](04-neighbours.md) |
| The link is nearly gone two sections further | ✓ | the link of sections two apart is under a third of that of neighbours | [4](04-neighbours.md) |
| On average slowness moves with the traffic, from the section behind to the one ahead | ✓ | at half an hour and at an hour, the link with the section behind first is the stronger by over two standard errors | [4](04-neighbours.md) |
| In over a hundred pairs the section behind is free until the one ahead is slow, and then follows it, like a queue spilling back | ✓ | at least 100 pairs, and at least four times what luck gives | [5](05-queues.md) |
| This happens behind the slow section, not ahead of it or far away | ✓ | at least twice as many behind as ahead, and far away no more than 1.5 times luck | [5](05-queues.md) |
| The same places show it on other days | ✓ | of the pairs found on half of the days, over four times as many as of all pairs show it on the other half | [5](05-queues.md) |
| There, most of a bad day ahead is passed on; elsewhere about a quarter | ✓ | the share passed on is over twice that of pairs without a bend | [5](05-queues.md) |
| Sections that follow each other are linked even without a common line, but less | ✓ | the link at 200–400 m is above zero by five standard errors, and below that of the same line | [6](06-roads-that-meet.md) |
| The road makes the link, not the shared buses | ✓ | neighbours on a line that share few of their buses are linked no less than those that share nearly all, within 0.08 | [6](06-roads-that-meet.md) |
| Luck is the same share of the travel time in every state, so in minutes it grows with congestion | ✓ | the spread of the log is within 20% from a clear road to three times slower, while in seconds it more than doubles | [7](07-next-bus.md) |
| Luck grows in a jam where the road is usually clear, and not where jams are usual | ✓ | luck against the section's own is over 1.1 at unusual jams on clear roads, and under 1.05 where it is usually congested | [7](07-next-bus.md) |
| A forecast of fixed width promises too much when the road is slower than usual | **?** | after the last buses were over 0.4 slower than usual, over 10% of the buses exceed the limit that should hold for 95% | [7](07-next-bus.md) |

## Results

Every figure and number comes from these files. Repeat all: `bash analysis/run_journal.sh`.

| Result | Script | Days | Settings | Code | Run |
|---|---|---|---|---|---|
| [bends](results/bends.json) | [bends.py](../../analysis/bends.py) | 38 days, 11 October to 16 December 2026 | cap 15.0, least buses 4, least cells 120, least days 15, least spread 0.08, rise 0.3 | e050ef127534 | 2026-12-17 21:40 |
| [families](results/families.json) | [families.py](../../analysis/families.py) | 38 days, 11 October to 16 December 2026 | cap 15.0, least others 5, least buses per half 250, most stretches 700, background 0.003 | eaae4a15090c | 2026-12-17 21:16 |
| [foundations](results/foundations.json) | [foundations.py](../../analysis/foundations.py) | 38 days, 11 October to 16 December 2026 | cap 15.0 | bac5219e2e70 | 2026-12-17 21:20 |
| [luck](results/luck.json) | [luck.py](../../analysis/luck.py) | 37 days, 12 October to 16 December 2026 | cap 15.0, minutes apart [2, 10], least others 4 | 2d23fec23249 | 2026-12-17 20:53 |
| [neighbours](results/neighbours.json) | [neighbours.py](../../analysis/neighbours.py) | 38 days, 11 October to 16 December 2026 | cap 15.0 | 151e9b1adc43 | 2026-12-17 21:35 |
| [roads_that_meet](results/roads_that_meet.json) | [roads_that_meet.py](../../analysis/roads_that_meet.py) | 38 days, 11 October to 16 December 2026 | cap 15.0, same place m 50, on road m 15, most pairs 8000 | 8d0bfa440f91 | 2026-12-17 21:47 |

## The days

Buses in Gush Dan, 06:00–23:00, Sunday to Thursday: 38 days, 41 million passages over a section. A day is left out when any three hours have under 85% of the usual rides or timed stops. The fingerprint is a hash of the day's raw files.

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

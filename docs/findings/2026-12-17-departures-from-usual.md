# How days differ, and whether close sections differ together

*17 December 2026. Buses in Gush Dan, 06:00–23:00, on 12 ordinary weekdays: 22–26 and 30 November, 1–3 and 13–15 December. 7,364 sections, 12.7 million bus passages. More weeks are being downloaded, and all of this will be repeated on them. A repeat on 24 days (add 1–5, 8–12 and 15–17 November, leave out the 23rd) gave the same picture: the link between neighbours was again 0.23 to 0.53 from clear to congested, and 0.31 against 0.47 for the same pairs at their clear and congested hours.*

The question is the study's hypothesis: **the link between the travel times of close stretches depends on how congested they are, not on the hour.** The pilot could not answer it, because most of the link it saw was the whole city filling and emptying at the same hours. With 12 days we can remove what is usual for each place and time, and look only at how a day departs from it.

## In short

1. **Days do differ, and it is not an effect of having few buses.** The same section at the same half hour is typically 5% away from its usual at 06:00, 15% at 08:00 and 13–14% at 16:00.
2. **The size of these differences follows congestion, not the hour:** about 6% on a usually clear road, 24% on one that is usually over 1.8 times slower than when free.
3. **Neighbouring sections depart together, and more so when congested.** The correlation climbs from 0.23 to 0.55 with usual congestion. The same pairs of sections have 0.29 at their clear hours and 0.48 at their congested hours. This supports the hypothesis.
4. **The hour adds little once congestion is known,** but the test of this is not yet sharp, and 06:00 and the evening do not fit well.
5. **On average there is no bend:** within each level of usual congestion, a neighbour takes on the same share of small and large departures.
6. **But about a hundred places do bend, and they look like queues.** There the section *behind* stays free until the section ahead is about twice as slow, and then jams quickly.
7. **Connected sections that no line drives together are linked too, about half as strongly** (0.22 against 0.38 at the same distance). Their link also grows with congestion, and queues back up between them as well. The cause is the road, not buses bunching together.
8. **The link is short.** It is strong for the next section (about 380 m), weak for the one after it, and nearly gone beyond 1–2 km.
9. **A departure fades within hours.** Half of it is still there after half an hour, a fifth after two hours.

## What is measured

A **section** is the road from one stop to the next, shared by all lines that drive it. Times are compared per section and half hour.

A day's **departure** is how far a section's travel time on that day is from its usual at that half hour, for buses in general. It is on the log scale, where 0.10 is about 10%. A single bus also has luck of its own: a red light, many passengers. That is not part of the departure, and it must not be mistaken for it.

**Usual congestion** is the usual travel time at that half hour divided by that of the section's clearest hours. A value of 1.5 means 1.5 times slower than a free road.

Two departures are **linked** when they tend to be high or low on the same days. We give the correlation: 0 is no link, 1 is moving in step.

Unless noted, the average departure of the whole city is removed first, so that a rainy morning does not count as a link between neighbours. This citywide part is small and leaves a correlation of only 0.03 between places over 8 km apart.

## Few buses do not create these differences

With three buses in a half hour, their average moves from day to day by luck alone. Plain averages would count that as a difference between days.

So we never use an average of buses directly. We multiply the deviations of **two different buses on the same day**, and subtract the same product for two buses on different days. The luck of one bus has nothing to do with that of another, so it cancels on average, however few buses there are. Fewer buses make the answer less certain, not larger.

To check it, we threw buses away at random and measured the same sections and half hours again:

| Buses per half hour | Size, plain averages | Size, our measure | Correlation of neighbours, plain | Correlation, our measure |
|---|---|---|---|---|
| 12.5 | 0.148 | 0.111 ±0.003 | 0.28 | 0.36 ±0.01 |
| 6.2 | 0.182 | 0.113 ±0.003 | 0.23 | 0.35 ±0.01 |
| 3.1 | 0.235 | 0.117 ±0.003 | 0.19 | 0.34 ±0.01 |

![Scarcity](figures/scarcity.png)

The concern was justified. With few buses, plain averages double the size of the differences and hide almost half of the link. Our measure hardly moves.

The ± throughout is one standard error, from leaving out one day at a time. It therefore covers the luck of which days we have, which matters more here than the number of buses. Bars in the figures are two standard errors.

## The differences follow congestion

| Usual congestion | under 1.1 | 1.1–1.25 | 1.25–1.5 | 1.5–1.8 | over 1.8 |
|---|---|---|---|---|---|
| Size of a day's departure | 0.059 | 0.077 | 0.106 | 0.159 | 0.235 |

At equal congestion, the morning, midday and afternoon give nearly the same size (left). The size is largest at rush hour because more roads are congested then.

![By congestion and period](figures/by_congestion_and_period.png)

Departures belong to the date, not to the day of the week. The part that returns on the same weekday is 0.00 ±0.04 of the total. With two or three dates per weekday this is an early result.

## The link between neighbours follows congestion

Correlation between a section and the next one on a line, both at the same level of usual congestion:

| Usual congestion of both | Neighbours | Neighbours 250–450 m apart | Over 8 km apart |
|---|---|---|---|
| under 1.1 | 0.23 ±0.02 | 0.23 ±0.03 | 0.03 ±0.02 |
| 1.1–1.25 | 0.33 ±0.02 | 0.36 ±0.03 | 0.00 ±0.02 |
| 1.25–1.5 | 0.37 ±0.01 | 0.38 ±0.01 | 0.00 ±0.01 |
| 1.5–1.8 | 0.43 ±0.02 | 0.43 ±0.02 | 0.03 ±0.02 |
| over 1.8 | 0.53 ±0.01 | 0.55 ±0.02 | 0.01 ±0.02 |

We tried to explain the rise away in five ways. It survived each:

- **Congested sections could simply be closer together.** It is the same at a fixed distance of 250–450 m.
- **Some roads could be both congested and tightly linked, at any hour.** About 2,900 pairs have both clear hours (under 1.25) and congested hours (over 1.5). *The same pairs* have 0.29 ±0.02 when clear and 0.48 ±0.01 when congested.
- **It could be rush hour rather than congestion.** Within rush hours alone (07–10 and 14–19), clear pairs have 0.30 ±0.02 and congested pairs 0.48 ±0.01.
- **One terrible day could raise both the congestion and the link.** Congestion is taken from one half of the days and departures from the other half, then the halves swap.
- **The method could produce it, since departures are larger in congestion.** On made-up data with the real numbers of buses, the real growth in size and a fixed link of 0.35, it returned 0.35–0.36 at every level.

### Does the hour matter beyond congestion?

For each hour we predicted the link from its mix of congestion alone, using only the other hours.

![By hour](figures/by_hour.png)

From 07:00 to 19:00 the prediction is within 0.05 of the measurement. This is weaker evidence than it looks, because the prediction itself only moves between 0.32 and 0.39 in those hours. Outside them it misses: 06:00 is lower than predicted (0.11 ±0.07 against 0.28), and 20:00 higher (0.34 ±0.03 against 0.28). At 12:00 and 15:00 the gap is small (0.04–0.05) but two to three standard errors. So congestion explains most of it, and we cannot yet say that the hour adds nothing.

### Is there a bend?

If congestion *on the day* strengthened the link, a section twice as far from its usual would pull its neighbour more than twice as far. The line in this figure would curve upwards.

![On the day](figures/on_the_day.png)

| Usual congestion | Share of a departure taken on by the neighbour | The same, for the largest slowdowns only |
|---|---|---|
| clear (under 1.25) | 0.31 ±0.02 | 0.29 ±0.02 |
| in between | 0.39 ±0.01 | 0.37 ±0.02 |
| congested (over 1.5) | 0.47 ±0.01 | 0.46 ±0.01 |

The lines are steeper where roads are usually congested, but each is straight. So on average, a normally clear road that jams today does not share the jam with its neighbour any more than usual. But these are averages over thousands of pairs, and they hide the ones that do bend.

### Pairs that bend

*25 days: the 24 above and 29 October.*

For each pair of neighbours we took the travel times of **different buses in the same half hour** and fitted a curve: the time on one section against the time on the other, both relative to a free road. Only products of different buses enter the fit, so that the scatter of single buses neither flattens nor bends it. A pair counts as bent when the bend is over three standard errors, leaving out one day at a time.

With thousands of pairs some look bent by luck. So we repeated the test on made-up data in which every pair follows a straight line and keeps its real deviations from it. Pairs over 8 km apart are the second control.

| Second section | Pairs | Steeper when slow | by luck | Flatter when slow | by luck |
|---|---|---|---|---|---|
| behind the first | 5,778 | **126** | 20 | 633 | 78 |
| ahead of the first | 5,812 | 48 | 21 | 1,015 | 98 |
| over 8 km away | 4,345 | 19 | 9 | 504 | 21 |

**Steeper when slow: a jam that reaches the section behind it.** It happens mostly backwards, which is how a queue grows, and hardly ever between distant sections.

![Steeper](figures/bends_steeper.png)

*Colour: pairs of buses, each half hour counting the same. Black: measured averages, with half hours sorted by how slow the first section is. Red: the fitted curve; its dip at the start comes from the simple shape of the curve.*

- *It repeats.* Of the pairs found on half of the days, 46–47% were clearly steeper again on the other half. For distant pairs it was 14–22%, of very few.
- *It comes with heavy congestion.* Where the section ahead never gets 1.6 times slower, the bent pairs are no more than luck gives. They are 2% of pairs when it reaches 1.6–2 times, 6% at 2–3 times and 18% beyond that. Part of this rise is only that a bend is easier to detect over a wide range.
- *It is not only two roads that fill at the same hours.* Taking off what is usual for the hour, the section behind takes on 0.65 of a day's departure in these pairs, against 0.29 in pairs without a bend.
- They are about 105 separate places, roughly 2% of the pairs.

**Flatter when slow says little.** It is the most common bend, but it is as common between sections 8 km apart (21% of pairs over two standard errors, against 19–27% for neighbours). It is what two roads with different rush hours look like. The figure is in `figures/bends_flatter.png`.

**After taking off what is usual for the hour, no bend could be confirmed.** Few pairs bend, and only 5–9% of the steeper ones did so again on the other half of the days. The test is weak, though: a typical pair's bend is only known to ±0.28, about the size of the slope itself.

## Reach and duration

![Reach and duration](figures/reach_and_duration.png)

| Distance along a line | 380 m | 780 m | 1.2 km | 1.6 km | 2.4 km | 4.8 km |
|---|---|---|---|---|---|---|
| Correlation | 0.35 | 0.08 | 0.03 | 0.03 | 0.01 | 0.01 |

- **Sections that share no line are linked too,** but less. See the next part.
- **Duration:** a section's departure correlates with its own by 0.50 half an hour later, 0.33 after an hour, 0.22 after two, 0.12 after four and 0.07 after ten. This is much the same on clear and congested roads.
- **Direction:** a slow section is followed by a slow section *ahead* of it (0.23 half an hour later) more than by one *behind* it (0.18). A queue that grows backwards would show the opposite. Half hours may be too coarse to see queues, and slow buses themselves move forward, so we draw no conclusion about the cause.

## Connected sections that no line drives together

*33 days: those above, with October from the 18th and 16 December. The count of queues uses 32 of them, without the 16th.*

Sections near each other can be related in different ways, so we sorted all pairs whose middles are within 700 m by how their roads meet. The table compares pairs 200–400 m apart. "Same place" means within 50 m.

| How the roads meet | Pairs | Correlation | Usually clear | Usually congested |
|---|---|---|---|---|
| One follows the other on some line | 8,868 | 0.38 | 0.33 ±0.01 | 0.52 ±0.01 |
| **One follows the other, no common line** | 4,313 | **0.22** | 0.20 ±0.02 | 0.30 ±0.02 |
| Both lead to the same place | 1,644 | 0.18 | 0.21 ±0.01 | 0.22 ±0.02 |
| The roads touch or cross elsewhere | 4,784 | 0.17 | 0.16 ±0.01 | 0.24 ±0.01 |
| Both leave the same place | 1,794 | 0.10 | 0.13 ±0.01 | 0.12 ±0.02 |
| The roads do not touch | 114,002 | 0.12 | 0.11 ±0.01 | 0.18 ±0.02 |
| *The two sides of one street* | 2,239 | 0.27 | 0.29 ±0.02 | – |
| *Partly the same road* | 9,797 | 0.46 | 0.45 ±0.02 | 0.60 ±0.01 |

The correlations in the third column have a standard error of 0.01.

- **A connection matters without a common line,** but about half as much as with one. Roads at the same distance that do not touch have 0.12, so part of even the 0.22 is the neighbourhood as a whole.
- **This link also grows with congestion,** from 0.20 to 0.30.
- **Two roads leaving the same place are linked no more than roads that do not touch.** What lies ahead is shared, what lies behind is not.
- **The buses are not the cause.** On the same line, the link is the same when under a quarter of the buses drive both sections (0.40 ±0.02) as when nearly all do (0.40 ±0.01). Buses bunching together would make the second larger. So it comes from the road. A likely reason for the weaker link without a common line is that little traffic makes that turn, but we have not measured traffic.

**Queues back up across lines too.** A pair looks like a queue when its curve steepens by over three standard errors and ends in a clear rise (slope over 0.3):

| Pair | Pairs tested | Look like a queue | by luck | Where the first section gets 2 times slower |
|---|---|---|---|---|
| Same line, the section behind | 5,778 | 120 (2.1%) | 18 | 7.9% |
| Same line, the section ahead | 5,812 | 45 (0.8%) | 17 | 1.0% |
| **No common line, the section behind** | 2,021 | **20 (1.0%)** | 6 | 3.5% |
| No common line, the section ahead | 2,078 | 3 (0.1%) | 1 | 0.2% |
| Roads cross | 2,148 | 13 (0.6%) | 2 | 0.8% |
| Both lead to the same place | 942 | 3 (0.3%) | 1 | 0.7% |
| Near, roads do not touch | 4,222 | 10 (0.2%) | 6 | 0.3% |
| Over 8 km apart | 4,345 | 4 (0.1%) | 6 | 0.0% |

![Queues without a common line](figures/bends_no_common_line.png)

The direction is what makes the case: backwards it is common, forwards it is nearly absent, with or without a common line. Twenty pairs are few, and about six of them are probably luck.

## How uncertain the next bus is

*35 days. The same section, half an hour later, after at least four buses have shown its state.*

For risk, the spread of the coming travel times matters as much as their average. It has two parts: the luck of the single bus, and what we do not know about the road.

| On a usually clear road, the last buses were | 10% | Half | 90% | 95% | Luck | Unknown state | Width against the same sections' usual |
|---|---|---|---|---|---|---|---|
| as usual (within 0.03) | -0.36 | 0.00 | 0.36 | 0.48 | 0.29 | 0.06 | 0.99 |
| slower by 0.2–0.4 | -0.39 | 0.04 | 0.48 | 0.61 | 0.34 | 0.11 | 1.03 |
| slower by over 0.4 | -0.35 | 0.13 | 0.80 | 1.08 | 0.38 | 0.32 | **1.33** |

- **Luck is the larger part.** No measurement of other buses can remove it. How it depends on congestion is in the next part.
- **Sections differ in how erratic they are.** Most of the growth in spread down such a table is this: erratic sections are the ones often found far from their usual. The last column removes it, by comparing each section and half hour with its own spread on the other days.
- **What remains is the rare jam on a road that is not usually congested.** The spread is then 1.33 times the section's own usual, and lopsided: half of the buses are nearly back to normal while one in twenty takes three times as long. The jam has either cleared or it has not. It is about 1% of the buses there. Where roads are usually congested, the same slowness widens the spread by 8%.
- **A fixed width fails exactly there.** We took the best straight-line forecast, with the width that is right on average for that level of usual congestion. Its 95% limit is exceeded by 5% of all buses, but by **16%** of those that follow such a jam (18% in between, 12% on usually congested roads).

The forecast and its limits were fitted on the same days they were tested on.

### Does luck depend on congestion?

*11 million pairs of buses that followed each other on a section 2–10 minutes apart. Luck is half their squared difference. Congestion at that moment comes from the other buses of the half hour. "Against own" compares each section with its own average.*

| Congestion now | Luck, × free travel time | Luck, as a share (log) | Against own |
|---|---|---|---|
| 0.9–1.1 | 0.37 | 0.30 | 1.00 |
| 1.25–1.5 | 0.44 | 0.30 | 0.99 |
| 1.8–2.2 | 0.63 | 0.32 | 1.00 |
| 2.2–3 | 0.77 | 0.31 | 0.99 |
| over 3 | 1.11 | 0.29 | 0.96 |

- **In minutes, yes, strongly.** Luck triples from a free road to one over three times slower.
- **As a share of the travel time, hardly, on average.** Luck grows in proportion to the travel time, so the log scale takes care of it.
- **An exception.** A jam on a road that is usually clear has 1.16 times the section's usual luck (1.10 in between, 0.98 where congestion is usual). So unusual congestion adds luck and usual congestion does not.
- **Sections differ.** For 993 sections seen often both clear and jammed, the share when jammed is 0.96 of that when clear for the middle section, but 0.77 for the lowest tenth and 1.27 for the highest. Part of this range is chance.

We have not settled whether the *shape* of luck changes, only its size.

## What this does and does not show

**Supported:** departures grow with usual congestion, and so does the link between neighbours, on the same roads and at the same hours.

**Not shown:**
- that the hour adds nothing beyond congestion;
- that the link depends on the congestion of the day itself. The bent pairs suggest it for about a hundred places, but the test that takes off the usual of the hour is too weak to confirm it;
- why neighbours are linked in general. It is not buses bunching together, but a shared junction would look the same as a queue unless the pair bends;
- anything about other seasons, Fridays, Saturdays or holidays.

**For route planning, if it holds:** delays on consecutive sections add up more in congestion, twice over. Each section varies more, and they vary together. Treating sections as independent would understate the risk of arriving late most where it is highest.

## Next

1. **Repeat everything on the longer period.**
2. **Pool the bent places** to test whether they bend on the day itself, which single pairs are too uncertain to show.
3. **Shorter time steps at those places,** to see whether the jam reaches the section behind later, as a queue would.

## Mistakes to avoid

- **Do not cap travel times at four times the section's median when studying jams.** It cuts off the slow buses, and made luck seem to shrink to 0.85 of the usual on roads over three times slower. With a cap at fifteen times it is 0.96. The correlations above still use the tighter cap and should be repeated with the looser one.
- **Do not take "no common line" to mean two different roads.** An express line and a local one can have different stops on the same street. An earlier version gave 0.28 for sections under 300 m apart with no common line; it included such pairs, whose correlation is 0.60.
- **Do not count every steepening curve as a queue.** Some only fall less steeply, as two roads with opposite rush hours do.
- **Do not compare a bus with a usual level that it helped to make.** An earlier version of the "bend" table did, and the largest slowdowns came out at 0.4–0.5 at every level of congestion. Taking the usual from other days changed this to 0.29, 0.37 and 0.46.
- **Do not check the method by shifting the days of one section.** With few days the result is not expected to be zero. Use made-up data with a known answer.
- **Do not rely on section numbers.** A running download adds routes and renumbers the sections. The scripts fix them at the start of a run, and saved results name sections by their stops and length.

## Days left out

| Day | Why |
|---|---|
| 10 December | Hanukkah |
| 18 and 19 November | the archive has almost no reports from about 22:00 on the 18th to 17:00 on the 19th |
| 27 and 28 October | fewer rides on the 27th (66% of the usual in one part of the day), fewer timed stops on the 28th (76%) |
| 23 November | in the repeat only: fewer timed stops than usual in one part of the day (83% of the usual) |
| 29 November | morning reports are sparse; 68% of the usual stops could be timed in the worst part of the day. Cause unknown |

A day is left out automatically when the rides or the share of timed stops fall under 85% of the usual in any three hours.

## Repeating it

```
uv run python analysis/neighbours.py                                    all the numbers, about 4 minutes
uv run python analysis/neighbours_figures.py docs/findings/figures      the figures, from the last run
uv run python analysis/bends.py                                         pairs that bend, about 2 minutes
uv run python analysis/bends_figures.py docs/findings/figures           their histograms
uv run python analysis/roads_that_meet.py                               pairs by how their roads meet, about 4 minutes and 11 GB of memory
uv run python analysis/spread_ahead.py                                  how uncertain the next bus is, about 2 minutes
uv run python analysis/luck.py                                          the luck of single buses by congestion, about 2 minutes
uv run python analysis/queues.py                                        the count of queues, from the last two runs
```

The measure itself is in `analysis/departures.py`.

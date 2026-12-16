# How days differ, and whether close sections differ together

*17 December 2026. Buses in Gush Dan, 06:00–23:00, on 12 ordinary weekdays: 22–26 and 30 November, 1–3 and 13–15 December. 7,364 sections, 12.7 million bus passages. More weeks are being downloaded, and all of this will be repeated on them.*

The question is the study's hypothesis: **the link between the travel times of close stretches depends on how congested they are, not on the hour.** The pilot could not answer it, because most of the link it saw was the whole city filling and emptying at the same hours. With 12 days we can remove what is usual for each place and time, and look only at how a day departs from it.

## In short

1. **Days do differ, and it is not an effect of having few buses.** The same section at the same half hour is typically 5% away from its usual at 06:00, 15% at 08:00 and 13–14% at 16:00.
2. **The size of these differences follows congestion, not the hour:** about 6% on a usually clear road, 24% on one that is usually over 1.8 times slower than when free.
3. **Neighbouring sections depart together, and more so when congested.** The correlation climbs from 0.23 to 0.55 with usual congestion. The same pairs of sections have 0.29 at their clear hours and 0.48 at their congested hours. This supports the hypothesis.
4. **The hour adds little once congestion is known,** but the test of this is not yet sharp, and 06:00 and the evening do not fit well.
5. **It is the *usual* congestion that matters here.** We have not seen the link grow on a day that is worse than usual: within each level of usual congestion, a neighbour takes on the same share of small and large departures.
6. **The link is short.** It is strong for the next section (about 380 m), weak for the one after it, and nearly gone beyond 1–2 km.
7. **A departure fades within hours.** Half of it is still there after half an hour, a fifth after two hours.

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

The lines are steeper where roads are usually congested, but each is straight. So a normally clear road that jams today does not share the jam with its neighbour any more than usual. This limits what we can claim: the link depends on the congestion that is *usual* for the place and time. These are averages over thousands of pairs, and a bend in some of them could be hidden.

## Reach and duration

![Reach and duration](figures/reach_and_duration.png)

| Distance along a line | 380 m | 780 m | 1.2 km | 1.6 km | 2.4 km | 4.8 km |
|---|---|---|---|---|---|---|
| Correlation | 0.35 | 0.08 | 0.03 | 0.03 | 0.01 | 0.01 |

- **The link belongs to the area, not to the line.** Sections that share no line have 0.28 when under 300 m apart, 0.09 at 300–600 m and 0.02 at 1–2 km. The two sides of a street have 0.24.
- **Duration:** a section's departure correlates with its own by 0.50 half an hour later, 0.33 after an hour, 0.22 after two, 0.12 after four and 0.07 after ten. This is much the same on clear and congested roads.
- **Direction:** a slow section is followed by a slow section *ahead* of it (0.23 half an hour later) more than by one *behind* it (0.18). A queue that grows backwards would show the opposite. Half hours may be too coarse to see queues, and slow buses themselves move forward, so we draw no conclusion about the cause.

## What this does and does not show

**Supported:** departures grow with usual congestion, and so does the link between neighbours, on the same roads and at the same hours.

**Not shown:**
- that the hour adds nothing beyond congestion;
- that the link depends on the congestion of the day itself;
- why neighbours are linked. A queue, a shared junction and buses bunching together would all look the same here;
- anything about other seasons, Fridays, Saturdays or holidays.

**For route planning, if it holds:** delays on consecutive sections add up more in congestion, twice over. Each section varies more, and they vary together. Treating sections as independent would understate the risk of arriving late most where it is highest.

## Next

1. **Repeat everything on the longer period.**
2. **Look for pairs that bend.** For each pair of neighbours with enough buses, draw the two-dimensional histogram of their travel times and test whether one grows in proportion to the other. Points to settle:
   - *Different buses in the same half hour,* because one slow bus is slow on both sections.
   - *Both plain travel times and departures from the usual.* Plain times also bend when the two sections fill at different hours.
   - *A straight-line comparison per pair.* Among thousands of pairs some will look bent by chance, so the number found must be compared with the number in made-up straight data.
   - *Days, not buses, are what is scarce.* One jammed day can bend a pair's histogram, so a bend must hold when any single day is left out.
3. **Shorter time steps on the busiest roads,** to see whether jams spread backwards.

## Mistakes to avoid

- **Do not compare a bus with a usual level that it helped to make.** An earlier version of the "bend" table did, and the largest slowdowns came out at 0.4–0.5 at every level of congestion. Taking the usual from other days changed this to 0.29, 0.37 and 0.46.
- **Do not check the method by shifting the days of one section.** With few days the result is not expected to be zero. Use made-up data with a known answer.
- **Do not let section numbers change during a run.** A running download adds routes and renumbers the sections; the scripts now fix them at the start.

## Days left out

| Day | Why |
|---|---|
| 10 December | Hanukkah |
| 19 November | the archive has almost no reports from about 04:00 to 17:00 |
| 29 November | morning reports are sparse; 68% of the usual stops could be timed in the worst part of the day. Cause unknown |

A day is left out automatically when the rides or the share of timed stops fall under 85% of the usual in any three hours.

## Repeating it

```
uv run python analysis/neighbours.py                                    all the numbers, about 4 minutes
uv run python analysis/neighbours_figures.py docs/findings/figures      the figures, from the last run
```

The measure itself is in `analysis/departures.py`.

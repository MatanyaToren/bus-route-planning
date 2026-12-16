# What the first four days show

*16 December 2026. Buses in Gush Dan on 10, 13, 14 and 15 December. The 10th was Hanukkah; the other three were ordinary weekdays.*

We stop developing the model here. Four days are too few to choose between models, so the next step is to repeat these measurements on at least two weeks of ordinary weekdays and let them decide.

A **stretch** below is a run of three sections (four stops). Spreads are on the log scale, so 0.20 means roughly 20%.

## What we know

**Lines that share a road can be measured together.** 65% of the sections between neighbouring stops serve two or more lines and carry 91% of the trips (10 and 15 December). On the same section in the same hour, a line's median is usually within 2% of the median for all lines. Some lines do differ, so the line stays recorded.

**Congestion changes continuously, so no fixed period of the day is right.** The longer the time between two buses on a stretch, the more their travel times differ, with no step anywhere:

| Time between the two buses | 13 Dec | 14 Dec | 15 Dec |
|---|---|---|---|
| under 5 min | 0.18 | 0.18 | 0.18 |
| 20–30 min | 0.21 | 0.21 | 0.20 |
| 1–1.5 h | 0.23 | 0.25 | 0.23 |
| 2–3 h | 0.26 | 0.29 | 0.26 |

A period of several hours mixes different conditions, and its histogram can show peaks that only reflect this. On Aluf Sade on 15 December, 15:00–19:00 looked as if it had two peaks. The median had climbed from 12 to 26 minutes and fallen back to 8, and the peaks vanished once each ride was compared with the buses around it.

**Most of the spread on a typical stretch is there between buses only minutes apart.** It comes from the single bus (signals, boarding, driver) and from measurement error. It depends little on congestion: 0.19 around the stretch's usual speed, 0.16–0.17 when the road is 1.5 to 2 times slower, and about 0.24 when it is much faster than usual.

**How congested a stretch is depends strongly on the time of day.** On 15 December, 1% of rides between 14:00 and 19:00 met a clear road, against 37% after 19:00.

## What we believe but have not shown

**The link between close stretches depends on congestion, not on the clock.** This is the hypothesis of the study. The link meant here is between the travel times of any buses, on any lines, on nearby stretches.

The raw numbers look like strong support. They show how much one stretch slows when another does (1 = equally):

| Congestion on the other stretch | Touching stretches, 13 / 14 / 15 Dec | Over 8 km apart, 13 / 14 / 15 Dec |
|---|---|---|
| near empty | 0.84 / 0.83 / 0.92 | 0.67 / 0.69 / 0.61 |
| 1.1–1.3 times slower | 0.74 / 0.91 / 0.77 | 0.64 / 0.66 / 0.60 |
| 1.3–1.6 times slower | 0.71 / 0.81 / 0.62 | 0.40 / 0.46 / 0.44 |
| over 1.6 times slower | 0.18 / 0.26 / 0.38 | 0.10 / 0.11 / 0.06 |

But distant stretches show nearly the same pattern, and they cannot affect each other. Most of the link is the whole city filling and emptying at the same hours. The local part is the difference between the two columns. It is about 0.1–0.35 and shows no steady trend with congestion. Separating it properly needs to know what is usual for each stretch at each time, and that takes many days.

**A bus that is slow on one stretch tends to be slow on the next, less so in congestion.** This is a separate effect from the road. With the congestion of both stretches known from other buses, the correlation was 0.25–0.29 when both were clear, 0.20–0.21 when usual and 0.14–0.17 when slow, on all three ordinary days. Our measure of congestion is rough, so part of this trend may be an artefact.

## Mistakes to avoid

- **Do not compare correlations by the average congestion of two stretches.** Fixing the average pushes the two apart. For the same bus on 15 December, it turned a fall from 0.29 to 0.17 into one from 0.26 to 0.04.
- **Do not read a link between stretches without a distant control.** The daily rhythm alone produces most of it.
- **Do not judge congestion by the bus being studied.** Use other buses.
- **Do not count the peaks of a histogram over several hours.** Look at the change through the period first.

## Questions for two weeks or more

First answers to most of these are in [How days differ, and whether close sections differ together](2026-12-17-departures-from-usual.md).

| Question | What the answer changes |
|---|---|
| How alike are ordinary days on the same stretch at the same time? | Whether "usual for this time" predicts well, or whether recent buses must carry most of the information |
| When today departs from the usual, how long does it last? | How long a live observation stays useful |
| Do departures from the usual move together on close stretches, more than on distant ones? | Whether a network of linked stretches is worth building |
| Does that link depend on congestion, or on the clock? | The study's hypothesis |
| How far does the link reach, and which way along the road? | Which neighbours matter |
| Does congestion build up gradually, or also jump? | Whether sudden incidents need their own treatment |
| What do the slowest rides look like? | The risk of arriving late, which is the purpose of all this |

## Data

- **Ordinary weekdays** (Sunday to Thursday): 13–16 December from the snapshot files, and 22 November – 3 December from Open Bus's history service, which is being downloaded. 16 December still needs its last hours. Together that is 14 days. Hanukkah (from the evening of 4 December to the 12th) is left out.
- **The two sources agree:** over four minutes of 15 December, 7,883 of 7,883 distinct reports matched, with the same vehicles and journeys. The history lacks trains, whose stop times are not usable anyway, and reports without a position.
- The intervals printed by the scripts come from resampling places within a day. They do not cover differences between days.

## Repeating the measurements

```
uv run python analysis/spread.py --days 2026-12-15          spread by time between buses and by congestion
uv run python analysis/road_link.py --days 2026-12-15       touching and distant stretches, different buses
uv run python analysis/same_bus_link.py --days 2026-12-15   the same bus on two close stretches
```

The Aluf Sade example is in the viewer's Travel times page: line 64, stops 19 to 22, 15 December.

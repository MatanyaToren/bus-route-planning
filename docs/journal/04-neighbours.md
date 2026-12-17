<!-- Built by analysis/journal.py from source/04-neighbours.template. Change that, not this. -->

# 4. Neighbouring sections

Part A of the hypothesis: the link depends on congestion, not on the hour.

## 4.1 First look, within single days

![How much of one stretch's slowness another shows, through different buses](figures/road-link.png)

*How much of one stretch's slowness another shows, through different buses. Dots: days.*

<sub>Data: [foundations](README.md#results): 38 days, 11 October to 16 December 2026, code bac5219e2e70</sub>

**Result.** Stretches 8 km apart look nearly as linked as touching ones. Most of this is the whole city filling and emptying, so below the usual of each place and hour is taken off first.

## 4.2 Does the link grow with congestion?

**Method.** Link of neighbours, less the city's average departure. Congestion comes from one half of the days, the link from the other.

![Left: with two controls, far sections and made-up data with a fixed link](figures/link-by-congestion.png)

*Left: with two controls, far sections and made-up data with a fixed link. Right: by part of the day.*

<sub>Data: [neighbours](README.md#results): 38 days, 11 October to 16 December 2026, code 151e9b1adc43</sub>

**Result.** From 0.28 ±0.01 on clear roads to 0.56 ±0.01 on jammed ones. Both controls are flat.

> **Neighbours depart from their usual together, and more so when congested.** ✓ holds

## 4.3 Is it congestion, the place, or the hour?

**Method.** Hold the pairs fixed; hold the hours fixed; foretell each hour's link from its congestion alone.

![Left: place or hour held fixed](figures/same-pairs.png)

*Left: place or hour held fixed. Right: link by hour, measured and foretold.*

<sub>Data: [neighbours](README.md#results): 38 days, 11 October to 16 December 2026, code 151e9b1adc43</sub>

**Result.** Same pairs: 0.36 clear, 0.48 congested. Same hours: 0.32 and 0.48. From 07 to 19 the forecast is off by at most 0.04.

> **It is the state, not the place: the same pairs are linked more in their congested hours.** ✓ holds

> **From 07 to 19 congestion alone foretells the link at every hour.** ✓ holds

**Limits.** It fails at the edges of the day: 0.19 at 06 (foretold 0.30), 0.37 at 20 (0.30).

## 4.4 How far does it reach?

![Left: along a line](figures/reach.png)

*Left: along a line. Right: without a common line.*

<sub>Data: [neighbours](README.md#results): 38 days, 11 October to 16 December 2026, code 151e9b1adc43</sub>

**Result.** Next section 0.36, the one after 0.08, then 0.04.

> **The link is nearly gone two sections further.** ✓ holds

**Limits.** Blur between sections ([2.6](02-one-section.md#26-is-luck-only-our-timing-error)) may raise the link of direct neighbours.

## 4.5 Which is slow first?

![Link of two sections at two times.](figures/direction.png)

*Link of two sections at two times.*

<sub>Data: [neighbours](README.md#results): 38 days, 11 October to 16 December 2026, code 151e9b1adc43</sub>

**Result.** Half an hour apart: behind first 0.25 ±0.01, ahead first 0.20 ±0.01.

> **On average slowness moves with the traffic, from the section behind to the one ahead.** ✓ holds

**Limits.** The cause is open: the same cars, or slow buses themselves, move forward. Half hours are too coarse to see a queue grow backwards.

## 4.6 Is the link straight?

![The neighbour's departure against the section's own, measured by separate buses.](figures/on-the-day.png)

*The neighbour's departure against the section's own, measured by separate buses.*

<sub>Data: [neighbours](README.md#results): 38 days, 11 October to 16 December 2026, code 151e9b1adc43</sub>

**Result.** Yes, on average. The neighbour shows 34% of the departure on clear roads and 48% on congested ones. Single places do bend ([chapter 5](05-queues.md)).

## 4.7 Does a slow bus stay slow?

![Correlation of one bus's luck on two close stretches.](figures/same-bus.png)

*Correlation of one bus's luck on two close stretches.*

<sub>Data: [foundations](README.md#results): 38 days, 11 October to 16 December 2026, code bac5219e2e70</sub>

**Result.** A little: 0.26 when both are clear, 0.15 when both are slow. Luck on five earlier single sections correlates ⚠ MISSING with luck on this one.

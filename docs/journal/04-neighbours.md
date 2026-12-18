<!-- Built by analysis/journal.py from source/04-neighbours.template. Change that, not this. -->

# 4. Neighbouring sections

This is part A of our guess: roads close to each other are slow together, and how strongly depends on the traffic and not on the hour.

## 4.1 A first look

![Figure 4.1. Say a stretch of road is 10% slower than it is in the evening](figures/road-link.png)

**Figure 4.1.** *Say a stretch of road is 10% slower than it is in the evening. How much of that do you see on the next stretch? 1 means all of it, 0 nothing. Each small dot is one day.*

<sub>Data: [foundations](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 7922d0830266</sub>

Quite a lot: on a clear road, 88% of it shows on the next stretch. But 64% of it also shows on a road 8 km away. Those two roads have nothing to do with each other, except that the whole city fills up in the morning and empties at night. That's not what we're after. So from here on we compare each road with its own usual time at that hour, and look only at how today is different.

(The lines go down to the right, which looks like traffic makes roads less connected. It doesn't mean that. Here only the first stretch has to be congested and the other one can be anything. The next figure does it properly.)

## 4.2 Are neighbours slow together?

We take two sections in a row, with different buses on each, and ask: when one is slower than usual today, is the other one too? We also take out whatever is slow in the whole city that day.

![Figure 4.2. Left: the correlation between neighbours, by how congested they usually are](figures/link-by-congestion.png)

**Figure 4.2.** *Left: the correlation between neighbours, by how congested they usually are. Two checks go with it: roads that are far apart (grey), and simulated data where we set the correlation to 0.35 ourselves (orange). Right: the same for different parts of the day.*

<sub>Data: [neighbours](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 151e9b1adc43</sub>

Yes, and more so where there's traffic. The correlation is 0.28 ±0.01 on clear roads and goes up to 0.56 ±0.01 on jammed ones. Both checks come out as they should: far-apart roads show nothing, and the simulated data stays flat, so it isn't our method that makes the line go up.

> **Neighbouring sections are slow together, and more so where there's traffic.** ✓ holds

## 4.3 Or is it the place, or the hour?

Maybe congested roads are just different roads, say big streets with many traffic lights. And congested hours are also particular hours. So we tried to rule out both.

![Figure 4.3. Left: the correlation when clear and when congested](figures/same-pairs.png)

**Figure 4.3.** *Left: the correlation when clear and when congested. Below, for the same pairs of sections. Above, for the same rush hours. Right: the correlation at each hour (blue), and what we'd expect if we only knew how congested the roads are then (orange).*

<sub>Data: [neighbours](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 151e9b1adc43</sub>

For the place, we took the same pairs of sections and compared their clear hours with their congested ones: 0.36 and 0.48. So it's not the place.

> **It's not about the place: the same two sections go together more when they're congested.** ✓ holds

For the hour, we stayed within the rush hours and compared clear roads with congested ones: 0.32 and 0.48. We also tried to predict the correlation at each hour from the congestion alone. From 7:00 to 19:00 that's never off by more than 0.04.

> **It's not about the hour either, at least from 7:00 to 19:00.** ✓ holds

Early and late it doesn't work. At 6:00 the correlation is 0.19 and we'd expect 0.30. At 20:00 it's 0.37 and we'd expect 0.30. We don't know why.

## 4.4 How far does it go?

![Figure 4.4. Left: two sections on the same line, by how far apart they are](figures/reach.png)

**Figure 4.4.** *Left: two sections on the same line, by how far apart they are. Right: two sections that no line connects.*

<sub>Data: [neighbours](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 151e9b1adc43</sub>

Not far. With the next section the correlation is 0.36, with the one after that 0.08, and then 0.04.

> **Two sections further on, it's nearly gone.** ✓ holds

Part of the jump between the first and the second may be our own doing, because we spread delays over neighbouring sections ([2.6](02-one-section.md#26-are-we-just-seeing-our-own-timing-errors)).

## 4.5 Which one gets slow first?

You'd expect a jam to grow backwards, so that the section ahead gets slow first and the one behind follows. To check, we look at one section now and at the other half an hour or an hour later.

![Figure 4.5. Blue: the section ahead now, the one behind later](figures/direction.png)

**Figure 4.5.** *Blue: the section ahead now, the one behind later. Orange: the other way round.*

<sub>Data: [neighbours](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 151e9b1adc43</sub>

On average it's the other way round. The section behind now tells us more about the one ahead later (0.25 ±0.01) than the reverse (0.20 ±0.01). Slowness travels along with the cars.

> **On average slowness moves forward, in the direction of driving.** ✓ holds

It may be the same traffic moving on, or the same slow buses. And half an hour is too coarse to catch a queue growing backwards. [Chapter 5](05-queues.md) looks for queues in another way.

## 4.6 Twice as slow here, twice as slow there?

![Figure 4.6. How much slower than usual one section is (across), and the other one with it (up)](figures/on-the-day.png)

**Figure 4.6.** *How much slower than usual one section is (across), and the other one with it (up). Left: its neighbour. Right: a section 8 km away.*

<sub>Data: [neighbours](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 151e9b1adc43</sub>

On average, yes: the lines on the left are close to straight. If a section is slower than usual, its neighbour gets 34% of that on clear roads and 48% on congested ones, whether the delay is small or large. That's the average over all places. Some places behave differently, and those are in [chapter 5](05-queues.md).

## 4.7 Does a slow bus stay slow?

So far we used different buses on the two sections. Now we follow one bus: if it's slower than the buses around it on one stretch, is it also slower on the next?

![Figure 4.7. The correlation for one bus on two stretches, by how the road was on each](figures/same-bus.png)

**Figure 4.7.** *The correlation for one bus on two stretches, by how the road was on each. Each dot is one day.*

<sub>Data: [foundations](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 7922d0830266</sub>

A little. The correlation is 0.26 when both stretches are clear and 0.15 when both are slow. So we can't tell much about a bus from how it did before, but it isn't nothing.

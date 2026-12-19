<!-- Built by analysis/journal.py from source/04-neighbours.template. Change that, not this. -->

# 4. Neighbouring sections

This is part A of our guess: roads close to each other are slow together, and how strongly depends on the traffic and not on the hour.

## 4.1 A first look

Say a stretch of road is 10% slower than it is in the evening. How much of that do you see on the next stretch?

![Figure 4.1. How much of a delay on one stretch of road shows on another stretch, by how congested the first stretch is, measured with different buses on the two](figures/road-link.png)

**Figure 4.1.** *How much of a delay on one stretch of road shows on another stretch, by how congested the first stretch is, measured with different buses on the two. A stretch is three sections in a row. The congestion of the first stretch is the travel time of other buses on it, within 10 minutes, divided by its median time in the evening (21:00 to midnight). The value is a slope: a slope of 0.5 means that when the first stretch is 10% slower than in the evening, the other is about 5% slower, so 1 means all of the delay shows and 0 none. *The next stretch* starts where the first one ends, and *the stretch before* ends where it starts. *A stretch over 8 km away* is picked at random among the stretches that far away; it can share only the city's daily rhythm. Small dots are single days (54 days); big dots and lines are the median day.*

<sub>Data: [foundations](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code b941dd83c9a4</sub>

Quite a lot: on a clear road, 81% of it shows on the next stretch. But 62% of it also shows on a road 8 km away. Those two roads have nothing to do with each other, except that the whole city fills up in the morning and empties at night. That's not what we're after. So from here on we compare each road with its own usual time at that hour, and look only at how today is different.

(The lines go down to the right, which looks like traffic makes roads less connected. It doesn't mean that. Here only the first stretch has to be congested and the other one can be anything. The next figure does it properly.)

## 4.2 Are neighbours slow together?

We take two sections in a row, with different buses on each, and ask: when one is slower than usual today, is the other one too? We also take out whatever is slow in the whole city that day.

![Figure 4.2. The correlation of the day deviations of two neighbouring sections, by how congested both usually are](figures/link-by-congestion.png)

**Figure 4.2.** *The correlation of the day deviations of two neighbouring sections, by how congested both usually are. Neighbouring sections are two sections in a row on a line, whose middles are 250 to 450 m apart along the road. Both sections must be in the same class of usual congestion, and the part that the whole city shares in that half hour of that day is taken out. Bars are ± one standard error, from leaving out one day at a time. (a) *Neighbouring sections*, with two checks. *Sections over 8 km apart* are pairs 8 to 16 km apart in a straight line that no line connects; they should give 0. *Simulated* data have the real numbers of buses and the measured sizes of the day deviations, and a correlation that we set to 0.35 at every congestion; the method should find a flat line there. (b) Neighbouring sections, separately in five parts of the day. Usual congestion is the section's usual travel time in that half hour divided by its free-road time, the time of its quickest half hours, measured on the other half of the days.*

<sub>Data: [neighbours](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code b6f9e2bb5108</sub>

Yes, and more so where there's traffic. Under a congestion of 1.25 it makes no difference how clear the road is: the correlation is 0.37 ±0.01 under 1.1 and 0.37 ±0.01 at 1.1 to 1.25. Above that it goes up with every level, from 0.41 ±0.01 at 1.25 to 1.5 to 0.55 ±0.01 over 1.8. Both checks come out as they should: far-apart roads show nothing, and the simulated data stays flat, so it isn't our method that makes the line go up.

> **Neighbouring sections are slow together, and more so where there's traffic.** ✓ holds

## 4.3 Or is it the place, or the hour?

Maybe congested roads are just different roads, say big streets with many traffic lights. And congested hours are also particular hours. So we tried to rule out both.

![Figure 4.3. Whether the higher correlation on congested roads comes from the place or from the hour](figures/same-pairs.png)

**Figure 4.3.** *Whether the higher correlation on congested roads comes from the place or from the hour. (a) The correlation of the day deviations of neighbouring sections when both are *usually clear* (usual congestion under 1.25) and when both are *usually congested* (over 1.5). *Same pairs of sections*: only pairs of sections that have both clear and congested half hours (2,226 pairs on one half of the days, 2,256 on the other). *Same rush hours*: only 07:00 to 10:00 and 14:00 to 19:00, with all pairs. (b) The correlation of neighbours at each hour of the day (*measured*), and the correlation that the mix of usual congestion at that hour would give if only congestion mattered (*expected from congestion alone*). For the expected value, each combination of the two sections' usual congestion gets the covariance and variances it has at the other hours, weighted by how often the combination occurs in this hour. Bars are ± one standard error, from leaving out one day at a time.*

<sub>Data: [neighbours](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code b6f9e2bb5108</sub>

For the place, we took the same pairs of sections and compared their clear hours with their congested ones: 0.40 and 0.47. So it's not the place.

> **It's not about the place: the same two sections go together more when they're congested.** ✓ holds

For the hour, we stayed within the rush hours and compared clear roads with congested ones: 0.34 and 0.47. We also tried to predict the correlation at each hour from the congestion alone. From 7:00 to 19:00 that's never off by more than 0.03.

> **It's not about the hour either, at least from 7:00 to 19:00.** ✓ holds

Early and late it doesn't work. At 6:00 the correlation is 0.26 and we'd expect 0.34. At 20:00 it's 0.38 and we'd expect 0.33. We don't know why.

## 4.4 How far does it go?

![Figure 4.4. How the correlation of day deviations falls with distance](figures/reach.png)

**Figure 4.4.** *How the correlation of day deviations falls with distance. Bars are ± one standard error, from leaving out one day at a time. (a) Two sections on the same line, from 1 to 16 sections apart, placed at the median distance along the road between their middles. *Usually clear* and *usually congested*: both sections have a usual congestion under 1.25, or both over 1.5; *all* has every pair. The part that the whole city shares is taken out. (b) Two sections that no line drives both, in classes of straight-line distance between their middles from 0 to 16,000 m, with 12,000 random pairs in each class. Each class is drawn at the geometric middle of its range (of 100 to 300 m for the first). *With the city-wide part* keeps what all sections share in that half hour of that day; *without the city-wide part* takes it out.*

<sub>Data: [neighbours](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code b6f9e2bb5108</sub>

Not far. With the next section the correlation is 0.35, with the one after that 0.07, and then 0.04.

> **Two sections further on, it's nearly gone.** ✓ holds

Part of the jump between the first and the second may be our own doing, because we spread delays over neighbouring sections ([2.6](02-one-section.md#26-are-we-just-seeing-our-own-timing-errors)).

## 4.5 Which one gets slow first?

You'd expect a jam to grow backwards, so that the section ahead gets slow first and the one behind follows. To check, we look at one section now and at the other half an hour or an hour later.

![Figure 4.5. Whether a slow-down shows first on the section ahead or on the section behind](figures/direction.png)

**Figure 4.5.** *Whether a slow-down shows first on the section ahead or on the section behind. Each point is the correlation between the day deviation of one section in a half hour and that of another section on the same line 30 or 60 minutes later, with the part that the whole city shares taken out. The two sections are 1, 2 or 3 sections apart along the line, and *ahead* means further along in the direction the buses drive. A queue that grows backwards would make *the one ahead now, the one behind later* higher; slowness that moves on with the traffic would make *the one behind now, the one ahead later* higher. Bars are ± one standard error, from leaving out one day at a time.*

<sub>Data: [neighbours](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code b6f9e2bb5108</sub>

On average it's the other way round. The section behind now tells us more about the one ahead later (0.25 ±0.01) than the reverse (0.20 ±0.00). Slowness travels along with the cars.

> **On average slowness moves forward, in the direction of driving.** ✓ holds

It may be the same traffic moving on, or the same slow buses. And half an hour is too coarse to catch a queue growing backwards. [Chapter 5](05-queues.md) looks for queues in another way.

## 4.6 Twice as slow here, twice as slow there?

![Figure 4.6. How much slower than usual a section's companion is, by how much slower than usual the section itself is on that day](figures/on-the-day.png)

**Figure 4.6.** *How much slower than usual a section's companion is, by how much slower than usual the section itself is on that day. Both axes are day deviations: positive when the section is slower than usual in that half hour, negative when it is quicker. The axes are on a log scale, labelled with the percentages they mean, so that a straight line through 0 means that the other section gets a fixed share of the delay. Each point is a class of section half hours with similar day deviations: across is the mean day deviation of the section, and up is the mean day deviation of the other section in the same half hour. Four separate groups of buses are used: two decide which class a half hour falls in, a third measures the section, and a fourth the other section, so that the scatter of single buses cannot link the two axes. The lines are for pairs of sections that are both *usually clear* (usual congestion under 1.25), both *in between*, or both *usually congested* (over 1.5). Bars are ± one standard error, from leaving out one day at a time. (a) Neighbouring sections, two in a row on a line. (b) Sections 8 to 16 km apart in a straight line that no line connects.*

<sub>Data: [neighbours](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code b6f9e2bb5108</sub>

On average, yes: the lines in (a) are close to straight. If a section is slower than usual, its neighbour gets 37% of that on clear roads and 48% on congested ones, whether the delay is small or large. That's the average over all places. Some places behave differently, and those are in [chapter 5](05-queues.md).

## 4.7 Does a slow bus stay slow?

So far we used different buses on the two sections. Now we follow one bus: if it's slower than the buses around it on one stretch, is it also slower on the next?

![Figure 4.7. Whether a bus that is slower than the buses around it on one stretch is also slower on a later stretch, by how the road was on each](figures/same-bus.png)

**Figure 4.7.** *Whether a bus that is slower than the buses around it on one stretch is also slower on a later stretch, by how the road was on each. Each stretch is three sections in a row, and there is one section between the two stretches, so that they share no estimated stop time. The road on a stretch is judged from the other buses that drove it within 15 minutes: *clear* when their median time was under 0.85 of the stretch's median that day, *slow* when it was over 1.15, and *usual* in between. Each bus's log travel time is compared with that of the other buses on the same pair of stretches in the same road states that day, and the correlation is between these differences on the two stretches. Small dots are single days (54 days); the bar is the median day.*

<sub>Data: [foundations](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code b941dd83c9a4</sub>

A little. The correlation is 0.25 when both stretches are clear and 0.14 when both are slow. So we can't tell much about a bus from how it did before, but it isn't nothing.

<!-- Built by analysis/journal.py from source/03-days-differ.template. Change that, not this. -->

# 3. How days differ

The same road at the same hour can be fine on Monday and terrible on Tuesday. How big are these differences, where do they happen, and how long do they last?

## 3.1 Are the differences real?

Say only three buses pass in a half hour, and one of them was held up. The average for that half hour goes up, even though the road was no slower than on other days. With few buses, days will always look different from each other.

![Figure 3.1. A drawing, not data, of the two reasons why a bus can take longer than usual on a section](figures/deviation-drawing.png)

**Figure 3.1.** *A drawing, not data, of the two reasons why a bus can take longer than usual on a section. The *usual time at this hour* (dashed) is the section's average travel time at each half hour of the day, over all days. The *typical time today* (blue) is what the section takes on one particular day, and each dot is one of the *single buses today*. The red arrow is the day deviation: how much slower or quicker than usual the section is that day, which every bus in that half hour feels. The orange arrow is the scatter: how much one bus differs from the other buses of the same day and half hour, for reasons of its own, such as a red light or a crowded stop.*

<sub>Illustration, no data.</sub>

So we don't use averages. We take two different buses from the same half hour of the same day, see how much slower than usual each one was, and multiply the two numbers. If one bus was held up by a red light, that has nothing to do with the other bus, and over many pairs it cancels out. If the whole road was slow, both buses were slow, and that doesn't cancel.

![Figure 3.2. A drawing of two ways to measure how much days differ](figures/pairs-drawing.png)

**Figure 3.2.** *A drawing of two ways to measure how much days differ. Each square is one bus on the same section in the same half hour of the day: three on a Sunday (blue) and two on a Monday (orange). (a) An average gives one number per day. It holds the day deviation, plus the part of the buses' scatter that has not averaged out, and that part is larger the fewer buses there are. (b) Instead we take how much slower than usual each bus was, and multiply the numbers of two different buses. Two buses of the same day (red arcs) share the day deviation but not their scatter, so over many pairs the scatter cancels. Two buses of different days (black line) share neither. The mean of their products is the zero point, which is subtracted from the mean over pairs of the same day.*

<sub>Illustration, no data.</sub>

Does it work? We took busy sections and threw away most of the buses. The roads didn't change, so the answer shouldn't either.

![Figure 3.3. How the two ways of measuring answer when buses are thrown away at random](figures/scarcity.png)

**Figure 3.3.** *How the two ways of measuring answer when buses are thrown away at random. The roads are the busiest section half hours, where 13 buses pass on average. We then kept 50% and 25% of the buses, chosen at random, which leaves 6 and 3.2 buses per half hour. The roads are the same each time, so a good measurement should not change. *From averages* uses the mean of each day's buses; *from pairs of buses* uses products of two different buses of the same day. (a) The typical day deviation: the standard deviation, over days, of how much slower or quicker than usual a section is in a half hour, written as the percentage it means. (b) The correlation of the day deviations of two neighbouring sections, one following the other on a line. In both, what all sections of the city share in that half hour of that day is taken out first. The bars on the estimates from pairs are ± one standard error, from leaving out one day at a time; they are mostly smaller than the dots.*

<sub>Data: [neighbours](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code b6f9e2bb5108</sub>

With 13 buses in a half hour, averages say that days typically differ by 18%. With 3 buses they say 30%. Pairs of buses say 13% both times. So the differences are real, and we use pairs from here on.

> **Days really do differ; it's not just that we have few buses.** ✓ holds

### Why pairs, and not simply more buses?

You asked whether this is just another kind of mean, a geometric one instead of an ordinary one, and why it would be better than looking at a larger population over many days, perhaps at the same level of congestion.

It isn't a mean of travel times at all. It measures how much the road itself changes from day to day. Say the road is 20 seconds slow today, and of two buses one had 30 seconds of bad luck and the other 30 seconds of good luck. They are 50 seconds slower and 10 seconds quicker than usual, and the product is 50 × (−10) = −500. Another pair gives another number. But luck pushes the product up as often as down, so over many pairs it cancels, and what's left is 20 × 20 = 400, the road's part squared.

We do use many days, all 54 of them. But more days don't put more buses into one half hour of one day. If three buses passed on Tuesday at 8:00, then three buses are all we'll ever know about that road at that time. The variance of such averages is the road's variance plus the buses' variance divided by the number of buses. The figure agrees: at all three numbers of buses, what averages see beyond the pairs comes to the same scatter of single buses, 48 to 50%. So one could also subtract that part from the averages and get the same answer. Pairs are only a convenient way to do it, also where each half hour has a different number of buses.

When does it matter? Only when we ask about the road and not about the bus:

- **How much could live data help?** It can tell us about the road, but not about the luck of the next bus. So we need the two apart.
- **Are neighbouring sections slow together?** Luck hides it. From averages, the correlation between neighbours is 0.28 with 13 buses in a half hour and only 0.16 with 3, on the same roads. From pairs it's 0.37 and 0.36. With averages, a quiet road would seem less tied to its neighbours just because fewer buses drive there.

For the question of how long one bus will take at a given level of congestion, your way is the right one, and pairs don't help. There we take all the buses of a section at that level, over all days, and look at their whole distribution, as in [2.4](02-one-section.md#24-what-distribution-do-travel-times-follow) and [2.9](02-one-section.md#29-when-is-a-bus-minutes-late). That is also what a forecast will need.

## 3.2 Where and when do days differ most?

![Figure 3.4. How much days typically differ, by hour of the day and by how congested the section usually is](figures/deviation-size.png)

**Figure 3.4.** *How much days typically differ, by hour of the day and by how congested the section usually is. The typical day deviation is the standard deviation, over days, of how much slower or quicker than usual a section is in a half hour. It is measured with pairs of buses over all sections, and written as the percentage it means. Bars are ± one standard error, from leaving out one day at a time. (a) By hour of the day. For *without the city-wide part*, we first subtract, in each half hour of each day, the average day deviation of all sections, which is what the whole city shares; *with the city-wide part* keeps it. (b) By the usual congestion of the section in that half hour, separately in five parts of the day, without the city-wide part. Usual congestion is the section's usual travel time at that half hour divided by its free-road time, the time of its quickest half hours. It is measured on the other half of the days, so that one bad day cannot both raise the usual congestion and make the deviation large. Combinations with too little data are not shown.*

<sub>Data: [neighbours](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code b6f9e2bb5108</sub>

In the rush hours, and on roads that are usually congested. At 6:00 days differ by 6%, at 8:00 by 17%. On roads that are usually clear it's 7%, on jammed ones 33%.

> **The more congested a road usually is, the more it differs from day to day.** ✓ holds

Again it's mostly the traffic and not the hour: in (b), the colours lie close together. Only between 6:00 and 7:00 do days differ less than the traffic would suggest.

> **It's the traffic and not the hour that makes days differ.** ✓ holds

## 3.3 Is it the day of the week?

If it were, two Sundays would be more alike than a Sunday and a Tuesday. They are, but barely: the day of the week explains 5% ±2% of how days differ.

> **The day of the week tells us little.** ✓ holds

We only have 9 to 12 of each weekday, and no Fridays or Saturdays, so this could still change.

## 3.4 If the road is slow now, for how long?

![Figure 3.5. How well a section's day deviation now tells its day deviation later on the same day](figures/lasting.png)

**Figure 3.5.** *How well a section's day deviation now tells its day deviation later on the same day. Each point is the correlation between the day deviation of a section in one half hour and that of the same section some hours later, over all sections and days, with the part that the whole city shares taken out. *Usually clear at both times*: the usual congestion of the section is under 1.25 at both times. *Usually congested at both times*: it is over 1.5 at both. *All* has every pair of times, also those in which the section goes from usually clear to usually congested in between; such changes are harder to follow, so this line is the lowest. Usual congestion is the usual travel time divided by the free-road time. Bars are ± one standard error, from leaving out one day at a time.*

<sub>Data: [neighbours](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code b6f9e2bb5108</sub>

Not long. After half an hour the correlation is 0.55, after an hour 0.38, after two hours 0.26. You might think that a jam on a busy road lasts longer than a hiccup on a quiet one, but we see no sign of that.

> **A slow road is mostly back to normal within a few hours, also where there's traffic.** ✓ holds

So looking at live data helps for the next hour or so. For later than that, you might as well go by what's usual.

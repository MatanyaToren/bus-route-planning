<!-- Built by analysis/journal.py from source/04-neighbours.template. Change that, not this. -->

# 4. Neighbouring sections

This is part A of our guess: roads close to each other are slow together, and how strongly depends on the traffic and not on the hour.

## 4.1 A first look

Say a stretch of road is 10% slower than it is in the evening. How much of that do you see on the next stretch?

![Figure 4.1. How much of a delay on one stretch of road shows on another stretch, by how congested the first stretch is, measured with different buses on the two](figures/road-link.png)

**Figure 4.1.** *How much of a delay on one stretch of road shows on another stretch, by how congested the first stretch is, measured with different buses on the two. A stretch is three sections in a row. The congestion of the first stretch is the travel time of other buses on it, within 10 minutes, divided by its median time in the evening (21:00 to midnight). The value is a slope: a slope of 0.5 means that when the first stretch is 10% slower than in the evening, the other is about 5% slower, so 1 means all of the delay shows and 0 none. *The next stretch* starts where the first one ends, and *the stretch before* ends where it starts. *A stretch over 8 km away* is picked at random among the stretches that far away; it can share only the city's daily rhythm. Small dots are single days (54 days); big dots and lines are the median day.*

<sub>Data: [foundations](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code cec2731afbb4</sub>

Quite a lot: on a clear road, 81% of it shows on the next stretch. But 61% of it also shows on a road 8 km away. Those two roads have nothing to do with each other, except that the whole city fills up in the morning and empties at night. So whatever we find for neighbours, we have to compare it with roads that are far apart.

(The lines go down to the right, which looks like traffic makes roads less connected. It doesn't mean that. Here a stretch can be slow on a congested road and still be close to its usual evening time. The next figure sorts both roads by how congested they really were.)

## 4.2 When one section is jammed, is the next one too?

For every two sections in a row we put together the half hours of all 54 days by how congested the first section was in them, whatever the time of day ([2.2](02-one-section.md#which-half-hours-of-different-days-can-we-compare) shows why). Then we look at how congested the next section was in the same half hours. Each pair of sections is measured by itself, and only then do we look at how the pairs differ.

Half of the buses tell us about the first section, and the other half about the next one. So no bus is counted on both, and a single slow bus can't make the two look connected.

![Figure 4.2. How congested a section is, by how congested the section before it is in the same half hour](figures/next-section.png)

**Figure 4.2.** *How congested a section is, by how congested the section before it is in the same half hour. (a), (b) Two pairs of sections. Each dot is one half hour of one day, seen by one half of the buses on the first section and by the other half on the next. Both are pairs with many half hours in which the first section is over 2.5: (a) the one with the most among the quarter of the pairs where the next section is then jammed most often, כביש 4/מחלף בר אילן to מחלף גבעת שמואל/מבצע קדש and from there to הרב כהנמן/קוקה קולה; (b) the one with the most among the quarter where it is jammed least often, מחלף גהה/כביש 4 to ג. שמואל/ גשר הולכי רגל and from there to מחלף גבעת שמואל/כביש 4. (c) The other section's median congestion over the half hours in which the first one had the congestion on the horizontal axis. (d) How often the other section is over 1.8 in those half hours. *The next section* starts where the first one ends (4,745 pairs). *A section over 8 km away* is 8 to 16 km away in a straight line, and no line drives both (3,779 random pairs); it shows what the city's daily rhythm does by itself. Lines show the typical (median) pair, and shaded bands hold the middle half of the pairs. A pair counts at a level when it has at least 20 half hours there, on at least 10 days, so heavily jammed levels rest on fewer pairs (930 over 2.5). Congestion is the typical travel time of the buses in the half hour, at least 3 of them, divided by the section's free-road time.*

<sub>Data: [next_section](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 80f74dcedafa</sub>

Often, but less often than we expected. Take the typical pair. When the first section is nearly clear (1.1 to 1.25), the next one is over 1.8 in 3% of the half hours. When the first is over 2.5, it's 33%. So a jam next door makes a jam here about 10 times as likely, and still the next section is usually not jammed. For sections far apart it stays at 4%, so this isn't the rush hour of the whole city.

> **When a section is heavily jammed, the next one is jammed much more often than usual, but on the typical pair still less than half of the time.** ✓ holds

The typical pair hides a lot. On a quarter of the pairs, the next section is jammed in fewer than 9% of those half hours, and on another quarter in more than 70%. In (a), the next section is over 1.8 in 87% of the half hours in which the first is over 2.5. In (b) it's 5%, although the first section is jammed again and again.

> **How much of a jam reaches the next section differs a lot from place to place.** ✓ holds

### Is that because a few buses set the congestion?

A half hour counts here when each of the two groups of buses has at least 3 buses. One bus scatters a lot around the road, and roads at 1.5 are many times more common than roads over 2.5. So some half hours counted as "the first section over 2.5" may not be heavy jams at all, and then of course the next section is seldom jammed. That would hold the 33% down, and more so on pairs with few buses.

To see how much, we took the 141 pairs that have enough half hours with at least 6 buses in each group, and measured them twice on the same half hours: once with all those buses, and once with only 3 of each group, drawn at random. Only the number of buses that set the congestion changes. We also looked the other way along the line: is the section before jammed when the next one is over 2.5? Jams grow backwards from a bottleneck (chapter 5), so that might give a higher number.

![Figure 4.3. Whether a congestion set by few buses, or the direction we look in, holds down how often neighbours share a heavy jam](figures/neighbour-noise.png)

**Figure 4.3.** *Whether a congestion set by few buses, or the direction we look in, holds down how often neighbours share a heavy jam. (a) On the 141 pairs with at least 20 half hours at each level that have at least 6 buses in each group: how often the next section is over 1.8 when the first is at 1.1 to 1.25 and when it is over 2.5, with the congestion of both set by all buses of the half hour, and by only 3 of each group drawn at random. (b) On all pairs, with at least 3 buses per group, by the typical number of buses per half hour and group on the quieter of the two sections, in thirds of the pairs. (c) On the 378 pairs that can be measured both ways: how often the next section is over 1.8 when the first is over 2.5, and how often the first is over 1.8 when the next is over 2.5. Dots are the typical (median) pair, bars hold the middle half of the pairs.*

<sub>Data: [neighbour_noise](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 1aab7f058e94</sub>

With 3 buses instead of all of them, the typical pair shares a heavy jam just as often: 30% against 29%. What changes is the quiet road. After a first section at 1.1 to 1.25, the next one looks jammed in 6% of the half hours with 3 buses, against 2% with all of them, because a few slow buses make a clear road look jammed. Few buses also pull the pairs together: the middle half of the pairs runs from 9% to 57% with 3 buses, and from 6% to 63% with all of them. So with exact congestion, a jam next door would make a jam here even more times as likely than we said, and pairs would differ even more. The share itself, about a third on the typical pair, is not held down. On the 23 pairs that can be measured with 10 buses per group it's 51%, against 57% with 3 or more.

> **Setting a section's congestion from only a few buses doesn't change how often the typical pair shares a heavy jam.** ✓ holds

> **But a few buses make a nearly clear road look jammed more often, so they understate how much more likely a jam is next to a jam.** ✓ holds

Busier pairs do share more: on the quietest third of the pairs, the next section is over 1.8 in 25% of the half hours after a heavy jam, and on the busiest third in 44%. Since fewer buses don't lower the share on the same pairs, this is about which roads are busy, not about how well we know their congestion.

> **Busier pairs of sections share heavy jams more often, and not because their congestion is better known.** ✓ holds

Looking the other way doesn't give a higher number. On the pairs that can be measured both ways, the next section is over 1.8 after a heavy jam on the first in 75% of the half hours, and the section before after a heavy jam on the next in 59%. The section before is the more often jammed on only 34% of the pairs. (These pairs are those with many heavy jams on both sections, so their numbers are higher than for all pairs.)

> **The section before a heavy jam is not jammed more often than the one after it.** ✓ holds

**What this means.** For the risk of a whole ride, it matters a lot whether the jams of its sections come together. There is no one number for that. It has to be learnt for each pair of sections. Few buses don't hide much sharing, but they do make neighbours look more alike than they are, and the clear road more often jammed.

**What this does not show.** Why some neighbours share their jams and others don't.

## 4.3 Or is it the hour?

This is the other half of part A: the traffic ties roads together, and not the time of day. If that's right, then once we know how congested the first section is, it shouldn't matter whether it's morning or afternoon.

![Figure 4.4. What the time of day adds once the congestion is known](figures/hour-or-neighbour.png)

**Figure 4.4.** *What the time of day adds once the congestion is known. Both panels are by the congestion of the first of two sections in a row. (a) The next section's median congestion around noon and in the afternoon, divided by its median congestion in the morning at the same congestion of the first section, on the pairs that were seen at that level in both parts of the day. At 1 the part of the day makes no difference. Lines show the typical pair, and shaded bands hold the middle half of the pairs. The last points rest on few pairs: over 2.5, 43 for noon and 108 for the afternoon. (b) How well a forecast of a bus's travel time on a section does, from what is known before it, on days the forecast was not learnt on: from the half hour before of *the neighbour* (the section before it on a line), of *itself*, of *itself and the neighbour*, or from *the usual time* of that half hour of the day. Each is a straight line learnt per section on the other half of the days. The share is how much of the error above the floor it removes, against knowing nothing; the floor is the differences between buses of the same half hour, which no forecast of the half hour can remove. The buses are split by the congestion of the section's own half hour before: *clear* under 1.25, *slow* 1.25 to 1.8, *jammed* over 1.8. Dots are the typical (median) section, bars the middle half of the sections.*

<sub>Data: [next_section](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 80f74dcedafa · [hour_or_before](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 10b16d67d29c</sub>

On the typical pair that's so. With the same congestion on the first section, the next one is within 6% of its morning value at every level. Single pairs differ more than that, in both directions. Some of it is chance, and some is real: in (b), the neighbour's half hour before removes 9% of the avoidable error on the typical section, and the usual time of the half hour 39%. So each section also has a daily pattern of its own, which its neighbour doesn't show.

> **At the same congestion of one section, the next one is about as congested in the afternoon as in the morning, on the typical pair.** ✓ holds

Of the two sections, the one to look at is the section itself. After a jammed half hour it removes 49% of the avoidable error, and the neighbour's 18%. Adding the neighbour to the section's own half hour gives 50% after a jam and 22% over all buses, against 20% without it.

> **In advance, a section's own half hour before tells much more than its neighbour's, and once it is known the neighbour adds little.** ✓ holds

**What this means.** To forecast one section, start from its usual time of day, and after a jam from its own recent buses ([2.2](02-one-section.md#what-tells-us-more-in-advance-the-hour-or-the-half-hour-before)). The neighbour can help when the section itself has had no buses lately. It matters again when we add sections up, because jams that come together make the slow end of the whole ride longer.

**What this does not show.** We used whole half hours before the bus; the last few buses may tell more. And (a) takes the median over pairs, so it can't tell whether single pairs depend on the part of the day, and it mixes how strongly two sections are tied with the next section's own daily pattern. It is also a loose test: the next section's median moves little with the first one's level, so a few percent is a large part of that. [4.7](#47-at-the-same-congestion-does-one-bus-tell-us-about-a-bus-on-the-next-section) measures the tie itself, pair by pair and against chance.

**A correction.** An earlier version forecast a half hour's buses from the other buses of the same half hour, which is not known in advance, and didn't take off the luck of single buses.

## 4.4 How far does it go?

![Figure 4.5. How often a section is jammed (over 1.8), by its distance from a section whose congestion is known in the same half hour](figures/how-far.png)

**Figure 4.5.** *How often a section is jammed (over 1.8), by its distance from a section whose congestion is known in the same half hour. The points are sections 1, 2, 3, 5 and 8 further along the same line, at the median distance between the middles of the two. The dots at the right, almost on top of each other, are sections 8 to 16 km apart that no line drives both. Lines show the typical (median) pair, and shaded bands hold the middle half of the pairs. The pairs are not the same ones at every distance, because longer distances need longer lines.*

<sub>Data: [next_section](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 80f74dcedafa</sub>

Not far, on most roads. When a section is over 2.5, the next one is jammed in 33% of the half hours, the one after that in 11%, and the eighth, about 3 km on, in 6%. But the band is wide here too: on a quarter of the pairs, the second one is still jammed in over 32%.

> **Two sections further on, little of the jam is left on most roads.** ✓ holds

## 4.5 Which one jams first?

You'd expect a jam to grow backwards: the section ahead fills up first, and then the one behind. To check, we took the jams that start on one of two neighbours and reach the other. In the first half hour neither is over 1.8, in the next one only one of them is, and in the one after both are. Which one had it first? We did the same for jams that end, and asked which of the two cleared first.

![Figure 4.6. Which of two sections in a row jams first, and which clears first](figures/which-first.png)

**Figure 4.6.** *Which of two sections in a row jams first, and which clears first. Each pair of sections is counted once, at the share of its jams (a) that start on the section ahead and then reach the one behind, or (b) that clear first on the section ahead. *Ahead* means further along in the direction the buses drive. A jam is a congestion over 1.8, and only whole sequences of three half hours in a row count. Pairs with at least 10 such jams are shown: 114 in (a) and 113 in (b). The dotted line is at half.*

<sub>Data: [next_section](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 80f74dcedafa</sub>

It depends on the place. On 27% of the pairs the section ahead clearly crosses 1.8 first, which fits a jam that starts ahead and backs up, and on 18% the section behind clearly does, which fits one that moves on with the traffic. By chance we'd get 2 or 3% of each. Those are readings, not findings: what we measure is which section crosses 1.8 times its own free road first, and a section that reacts more strongly to traffic crosses first wherever the jam starts.

> **Which of two neighbours jams first depends on the place.** ✓ holds

When the jam ends, it's more often the section behind that clears first: clearly so on 35% of the pairs, against 10% the other way. That fits a queue whose front stays where it is, while its tail gets shorter.

> **Jams more often clear first on the section behind.** ✓ holds

**What this does not show.** Only few pairs see enough jams that start on one section and reach the other, and those are among the most jammed roads. Half an hour is also coarse: a queue that grows faster than that fills both sections in the same half hour, and we don't count it.

## 4.6 Does a slow bus stay slow?

So far we used different buses on the two sections. Now we follow one bus: if it's slower than the buses around it on one stretch, is it also slower on the next?

![Figure 4.7. Whether a bus that is slower than the buses around it on one stretch is also slower on a later stretch, by how the road was on each](figures/same-bus.png)

**Figure 4.7.** *Whether a bus that is slower than the buses around it on one stretch is also slower on a later stretch, by how the road was on each. Each stretch is three sections in a row, and there is one section between the two stretches, so that they share no estimated stop time. The road on a stretch is judged from the other buses that drove it within 15 minutes: *clear* when their median time was under 0.85 of the stretch's median that day, *slow* when it was over 1.15, and *usual* in between. Each bus's log travel time is compared with that of the other buses on the same pair of stretches in the same road states that day, and the correlation is between these differences on the two stretches. Small dots are single days (54 days); the bar is the median day.*

<sub>Data: [foundations](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code cec2731afbb4</sub>

A little. The correlation is 0.25 when both stretches are clear and 0.14 when both are slow. So we can't tell much about a bus from how it did before, but it isn't nothing.

## 4.7 At the same congestion, does one bus tell us about a bus on the next section?

This was the first part of our starting guess, in the form you put it at the start: given how congested two neighbouring sections are, how does a bus's delay on one depend on a bus's delay on the other? Inside one pair of congestion levels, a normal distribution with one correlation might then be all we need.

Here the congestion is the road around each bus: the mean travel time of the other buses of its section that started within 15 minutes before or after it, divided by the section's free-road time. At least 6 other buses must be in that window, and the bus itself is left out, so its own luck never sets its level. We use three classes: *clear* (under 1.25), *slow* (1.25 to 1.8) and *jammed* (over 1.8). A bus's deviation is how many seconds longer it took than the average bus of its section in its class.

We pair each bus on a section with a different bus on the next section of the line: the last bus that started the next section at most 5 minutes before ours started its own. That bus left the next section's first stop before ours got there, so it is never the same bus. Then, for every pair of sections and every pair of classes, we take the correlation of the two deviations over all such bus pairs (at least 50). As a control we do the same for sections 8 to 16 km apart that no line drives both.

![Figure 4.8. How much the deviation of one bus on a section goes together with that of a different bus on the next section, at given congestion of both](figures/within-levels.png)

**Figure 4.8.** *How much the deviation of one bus on a section goes together with that of a different bus on the next section, at given congestion of both. (a), (b) The pair of sections with the most bus pairs when both are jammed: from תיכון חדש רבין/דרך נמיר through דרך נמיר/ז'בוטינסקי to ת. רכבת תל אביב - סבידור/דרך נמיר. Each dot is a bus on the first section (across) and the last bus that started the next section at most 5 minutes before it (up), each in seconds longer than the average of its section in its class; at most 3,000 bus pairs are shown, drawn at random, and each panel shows the middle 99% of its buses on each axis. (c)–(e) The correlation on the typical pair of sections (the median over pairs), by the class of the first section (rows) and of the second (columns). (c) Neighbours, each bus taken off the average of its section in its class. (d) Neighbours, each bus taken off the road around it instead (the geometric mean of the other buses of its section in its window). (e) The same as (d) for sections 8 to 16 km apart with no common line. A pair of sections counts at a pair of classes when it has at least 50 bus pairs there; pairs of classes with fewer than 10 such pairs of sections are left out. Congestion is the road around each bus, from the other buses of its section within 15 minutes before or after it.*

<sub>Data: [within_levels](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code d23c3d4313d9</sub>

When both sections are clear, or both slow, the two buses have almost nothing to do with each other: the typical correlation is 0.04 and 0.04. When both are jammed it's 0.20, against 0.01 for sections far apart. So the tie between neighbours does grow with congestion, as we guessed.

> **Within the same congestion, a bus that is off on one section tells almost nothing about a different bus on the next one, unless both are jammed.** ✓ holds

Part of that is only the class. *Jammed* has no upper end, so two neighbours that are both deep in a jam both look slow against the class average. Taking each bus off the road around it instead removes that. Then the correlation when both are jammed is 0.11, and when both are clear -0.00. For sections far apart it's 0.01.

> **Part of that tie in a jam is only both sections being deeper in the same wide class, but not all of it.** ✓ holds

What does that mean in seconds? When both are jammed, a bus that is 60 seconds slower than the road around it goes with a bus on the next section that is typically 6 seconds slower than its own road. Against its class it's 11 seconds. So even in a jam, one bus tells us little about another. Most of what neighbours share is the congestion level itself ([4.2](#42-when-one-section-is-jammed-is-the-next-one-too)).

Can each pair of sections have its own correlation? Not from our days. A pair's correlation on one half of the days agrees with the other half by only 0.29. Most of the differences between pairs are chance.

> **With our days, we can't tell one pair of sections from another by how tied their buses are.** ✓ holds

Does the tie depend on the time of day, once the congestion is the same? That is the other half of the guess. The figure below compares the parts of the day on the same pairs of sections. On the typical pair it makes no difference: when both are clear the correlation is 0.02 in the morning, 0.01 around noon and 0.01 in the afternoon, and when both are jammed 0.22, 0.21 and 0.22 (on only 86 pairs with enough buses in all three parts).

> **At the same congestion, the tie between two neighbours' buses is about the same in the morning, around noon and in the afternoon on the typical pair.** ✓ holds

A typical pair can hide pairs that go up and pairs that go down. So we also looked pair by pair. For each pair, the afternoon's correlation less the morning's is divided by its chance error, which is about one over the square root of the number of bus pairs. If the part of the day made no difference, and days were all alike, these would spread with a standard deviation of 1. But days differ too. So as the yardstick we take the same difference between the two halves of the days within one part of the day, which holds chance and the differences between days but not the part of the day. Afternoon against morning spreads by 1.23 when both are clear, against 1.10 between halves of the days; by 1.40 against 1.22 when both are slow; and by 2.48 against 2.05 when both are jammed. So the part of the day does matter on some pairs, but it accounts for only about 21% to 32% of how much pairs differ between morning and afternoon; the rest is chance and the days.

![Figure 4.9. Whether the tie between two neighbours' buses, at the same congestion, depends on the part of the day](figures/within-parts.png)

**Figure 4.9.** *Whether the tie between two neighbours' buses, at the same congestion, depends on the part of the day. Same bus pairs and deviations as in panel (c) of the figure above, with both sections in the same class. (a) The correlation in the morning (7:00–10:00), around noon (10:00–14:00) and in the afternoon (14:00–19:00), on the pairs of sections with at least 50 bus pairs in each part: the dot is the typical (median) pair and the bar holds the middle half of the pairs. (b) For each pair, the afternoon's correlation less the morning's, divided by its chance error (the square root of 1/n + 1/n, with n the bus pairs of each part); the bar is the standard deviation of that over pairs (1982, 1780 and 197 pairs). Grey: the same between the two halves of the days, within the morning and within the afternoon. The dotted line is 1, what chance alone would give.*

<sub>Data: [within_levels](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code d23c3d4313d9</sub>

> **Pair by pair, the tie differs between morning and afternoon a little more than chance and other days give.** ✓ holds

**What this means for the model.** At given congestion of two neighbours, their buses can be treated as nearly independent, except when both are jammed. Then a small correlation helps, and it can be one number for the pair of levels, shared by all pairs of sections.

**What this does not show.** These are correlations, which give the middle of the distribution most of their weight. We haven't checked whether the slowest buses on two neighbours come together more often than this says. And the deviations include our errors in the stop times, which make any tie look weaker.

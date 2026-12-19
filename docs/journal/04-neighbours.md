<!-- Built by analysis/journal.py from source/04-neighbours.template. Change that, not this. -->

# 4. Neighbouring sections

This is part A of our guess: roads close to each other are slow together, and how strongly depends on the traffic and not on the hour.

## 4.1 A first look

Say a stretch of road is 10% slower than it is in the evening. How much of that do you see on the next stretch?

![Figure 4.1. How much of a delay on one stretch of road shows on another stretch, by how congested the first stretch is, measured with different buses on the two](figures/road-link.png)

**Figure 4.1.** *How much of a delay on one stretch of road shows on another stretch, by how congested the first stretch is, measured with different buses on the two. A stretch is three sections in a row. The congestion of the first stretch is the travel time of other buses on it, within 10 minutes, divided by its median time in the evening (21:00 to midnight). The value is a slope: a slope of 0.5 means that when the first stretch is 10% slower than in the evening, the other is about 5% slower, so 1 means all of the delay shows and 0 none. *The next stretch* starts where the first one ends, and *the stretch before* ends where it starts. *A stretch over 8 km away* is picked at random among the stretches that far away; it can share only the city's daily rhythm. Small dots are single days (54 days); big dots and lines are the median day.*

<sub>Data: [foundations](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code b941dd83c9a4</sub>

Quite a lot: on a clear road, 81% of it shows on the next stretch. But 62% of it also shows on a road 8 km away. Those two roads have nothing to do with each other, except that the whole city fills up in the morning and empties at night. So whatever we find for neighbours, we have to compare it with roads that are far apart.

(The lines go down to the right, which looks like traffic makes roads less connected. It doesn't mean that. Here a stretch can be slow on a congested road and still be close to its usual evening time. The next figure sorts both roads by how congested they really were.)

## 4.2 When one section is jammed, is the next one too?

For every two sections in a row we put together the half hours of all 54 days by how congested the first section was in them, whatever the time of day ([2.2](02-one-section.md#which-half-hours-of-different-days-can-we-compare) shows why). Then we look at how congested the next section was in the same half hours. Each pair of sections is measured by itself, and only then do we look at how the pairs differ.

Half of the buses tell us about the first section, and the other half about the next one. So no bus is counted on both, and a single slow bus can't make the two look connected.

![Figure 4.2. How congested a section is, by how congested the section before it is in the same half hour](figures/next-section.png)

**Figure 4.2.** *How congested a section is, by how congested the section before it is in the same half hour. (a), (b) Two pairs of sections. Each dot is one half hour of one day, seen by one half of the buses on the first section and by the other half on the next. Both are pairs with many half hours in which the first section is over 2.5: (a) the one with the most among the quarter of the pairs where the next section is then jammed most often, כביש 4/מחלף בר אילן to מחלף גבעת שמואל/מבצע קדש and from there to הרב כהנמן/קוקה קולה; (b) the one with the most among the quarter where it is jammed least often, מחלף גהה/כביש 4 to ג. שמואל/ גשר הולכי רגל and from there to מחלף גבעת שמואל/כביש 4. (c) The other section's median congestion over the half hours in which the first one had the congestion on the horizontal axis. (d) How often the other section is over 1.8 in those half hours. *The next section* starts where the first one ends (4,745 pairs). *A section over 8 km away* is 8 to 16 km away in a straight line, and no line drives both (3,779 random pairs); it shows what the city's daily rhythm does by itself. Lines show the typical (median) pair, and shaded bands hold the middle half of the pairs. A pair counts at a level when it has at least 20 half hours there, on at least 10 days, so heavily jammed levels rest on fewer pairs (930 over 2.5). Congestion is the typical travel time of the buses in the half hour, at least 3 of them, divided by the section's free-road time.*

<sub>Data: [next_section](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 0c6bd48449c7</sub>

Often, but less often than we expected. Take the typical pair. When the first section is nearly clear (1.1 to 1.25), the next one is over 1.8 in 3% of the half hours. When the first is over 2.5, it's 33%. So a jam next door makes a jam here about 10 times as likely, and still the next section is usually not jammed. For sections far apart it stays at 4%, so this isn't the rush hour of the whole city.

> **When a section is heavily jammed, the next one is jammed much more often than usual, but on the typical pair still less than half of the time.** ✓ holds

The typical pair hides a lot. On a quarter of the pairs, the next section is jammed in fewer than 9% of those half hours, and on another quarter in more than 70%. In (a), the next section is over 1.8 in 87% of the half hours in which the first is over 2.5. In (b) it's 5%, although the first section is jammed again and again.

> **How much of a jam reaches the next section differs a lot from place to place.** ✓ holds

**What this means.** For the risk of a whole ride, it matters a lot whether the jams of its sections come together. There is no one number for that. It has to be learnt for each pair of sections.

**What this does not show.** Why some neighbours share their jams and others don't. With only a few buses in a half hour, we also sometimes put a half hour at the wrong level, which makes neighbours look a little less connected than they are.

## 4.3 Or is it the hour?

This is the other half of part A: the traffic ties roads together, and not the time of day. If that's right, then once we know how congested the first section is, it shouldn't matter whether it's morning or afternoon.

![Figure 4.3. What the time of day adds once the congestion is known](figures/hour-or-neighbour.png)

**Figure 4.3.** *What the time of day adds once the congestion is known. Both panels are by the congestion of the first of two sections in a row. (a) The next section's median congestion around noon and in the afternoon, divided by its median congestion in the morning at the same congestion of the first section, on the pairs that were seen at that level in both parts of the day. At 1 the part of the day makes no difference. Lines show the typical pair, and shaded bands hold the middle half of the pairs. The last points rest on few pairs: over 2.5, 43 for noon and 108 for the afternoon. (b) How far off a forecast of the next section's mean travel time in a half hour is, on the typical pair, by what the forecast knows. Each forecast is the median of the half hours that were alike in what is known, learnt on half of the days and judged on the other half. All of them are judged on the same half hours, between 7:00 and 19:00. Part of the error is the luck of the few buses that the mean is measured on, and no forecast can remove that.*

<sub>Data: [next_section](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 0c6bd48449c7</sub>

On the typical pair that's so. With the same congestion on the first section, the next one is within 6% of its morning value at every level. Single pairs differ more than that, in both directions. Some of it is chance, and some is real: in (b), a forecast that knows only the neighbour's congestion does worse than one that knows only the half hour of the day, until the neighbour is over 2.5. So each section also has a daily pattern of its own, which its neighbour doesn't show.

> **At the same congestion of one section, the next one is about as congested in the afternoon as in the morning, on the typical pair.** ✓ holds

The best thing to know is how congested the section itself is, from its other buses. When the neighbour is over 2.5, that forecast is off by 26 seconds, against 27 from the neighbour's congestion, 29 from the hour and 37 from neither. That isn't much better than the other two, because the luck of a few buses is in all of these numbers. But once we know it, the neighbour and the hour add almost nothing.

> **Once we know how congested a section itself is, its neighbour and the hour add almost nothing.** ✓ holds

**What this means.** To forecast one section, look at its own buses first. The neighbour can help when the section itself has had no buses lately. It matters again when we add sections up, because jams that come together make the slow end of the whole ride longer.

**What this does not show.** Everything here is in the same half hour. Whether a jam next door now tells us something about this section later is a different question, and we haven't measured it this way yet.

## 4.4 How far does it go?

![Figure 4.4. How often a section is jammed (over 1.8), by its distance from a section whose congestion is known in the same half hour](figures/how-far.png)

**Figure 4.4.** *How often a section is jammed (over 1.8), by its distance from a section whose congestion is known in the same half hour. The points are sections 1, 2, 3, 5 and 8 further along the same line, at the median distance between the middles of the two. The dots at the right, almost on top of each other, are sections 8 to 16 km apart that no line drives both. Lines show the typical (median) pair, and shaded bands hold the middle half of the pairs. The pairs are not the same ones at every distance, because longer distances need longer lines.*

<sub>Data: [next_section](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 0c6bd48449c7</sub>

Not far, on most roads. When a section is over 2.5, the next one is jammed in 33% of the half hours, the one after that in 11%, and the eighth, about 3 km on, in 6%. But the band is wide here too: on a quarter of the pairs, the second one is still jammed in over 32%.

> **Two sections further on, little of the jam is left on most roads.** ✓ holds

## 4.5 Which one jams first?

You'd expect a jam to grow backwards: the section ahead fills up first, and then the one behind. To check, we took the jams that start on one of two neighbours and reach the other. In the first half hour neither is over 1.8, in the next one only one of them is, and in the one after both are. Which one had it first? We did the same for jams that end, and asked which of the two cleared first.

![Figure 4.5. Which of two sections in a row jams first, and which clears first](figures/which-first.png)

**Figure 4.5.** *Which of two sections in a row jams first, and which clears first. Each pair of sections is counted once, at the share of its jams (a) that start on the section ahead and then reach the one behind, or (b) that clear first on the section ahead. *Ahead* means further along in the direction the buses drive. A jam is a congestion over 1.8, and only whole sequences of three half hours in a row count. Pairs with at least 10 such jams are shown: 114 in (a) and 113 in (b). The dotted line is at half.*

<sub>Data: [next_section](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 0c6bd48449c7</sub>

It depends on the place. On 27% of the pairs the jam clearly starts ahead and backs up, and on 18% it clearly starts behind and moves on with the traffic. By chance we'd get 2 or 3% of each.

> **Which of two neighbours jams first depends on the place.** ✓ holds

When the jam ends, it's more often the section behind that clears first: clearly so on 35% of the pairs, against 10% the other way. That fits a queue whose front stays where it is, while its tail gets shorter.

> **Jams more often clear first on the section behind.** ✓ holds

**What this does not show.** Only few pairs see enough jams that start on one section and reach the other, and those are among the most jammed roads. Half an hour is also coarse: a queue that grows faster than that fills both sections in the same half hour, and we don't count it.

## 4.6 Does a slow bus stay slow?

So far we used different buses on the two sections. Now we follow one bus: if it's slower than the buses around it on one stretch, is it also slower on the next?

![Figure 4.6. Whether a bus that is slower than the buses around it on one stretch is also slower on a later stretch, by how the road was on each](figures/same-bus.png)

**Figure 4.6.** *Whether a bus that is slower than the buses around it on one stretch is also slower on a later stretch, by how the road was on each. Each stretch is three sections in a row, and there is one section between the two stretches, so that they share no estimated stop time. The road on a stretch is judged from the other buses that drove it within 15 minutes: *clear* when their median time was under 0.85 of the stretch's median that day, *slow* when it was over 1.15, and *usual* in between. Each bus's log travel time is compared with that of the other buses on the same pair of stretches in the same road states that day, and the correlation is between these differences on the two stretches. Small dots are single days (54 days); the bar is the median day.*

<sub>Data: [foundations](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code b941dd83c9a4</sub>

A little. The correlation is 0.25 when both stretches are clear and 0.14 when both are slow. So we can't tell much about a bus from how it did before, but it isn't nothing.

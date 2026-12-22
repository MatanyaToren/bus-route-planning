<!-- Built by analysis/journal.py from source/02-one-section.template. Change that, not this. -->

# 2. One bus on one section

## 2.1 What is a section?

A single line doesn't run often enough to tell us much about a road at a given time. But many lines drive the same roads, so we put them together. A section is the road from one stop to the next, with every line that drives it.

![Figure 2.1. A drawing of how sections are made](figures/section-drawing.png)

**Figure 2.1.** *A drawing of how sections are made. Two bus lines drive the same road from stop A to stop C, and only line 1 goes on to stop D. A section is the road from one stop to the next, with all the lines that drive it: sections A–B and B–C have the buses of both lines, and section C–D only those of line 1.*

<sub>Illustration, no data.</sub>

![Figure 2.2. How many bus lines drive each section in a day](figures/shared.png)

**Figure 2.2.** *How many bus lines drive each section in a day. *Sections*: the share of all sections that have that many lines. *Buses*: the share of all buses that drove those sections, counting a bus once for each section it drove. Sections with 10 lines or more are counted together. Each share is the average over the 54 days.*

<sub>Data: [foundations](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code cec2731afbb4</sub>

64% of the sections have two lines or more, and 91% of the buses drive on those.

> **Most sections, and nearly all buses, are on roads that several lines share.** ✓ holds

## 2.2 Is it the hour, or the traffic?

Buses are slower in the rush hour. Is that because of the hour itself, or just because there's more traffic? If it's the traffic, then a jammed road at noon should be as slow as an equally jammed road at 8:00.

To compare them, we need to know how congested the road was when a bus drove it. Nothing measures that directly, so we use the buses themselves: if the buses of that half hour took twice as long as on a free road, the congestion is 2. There's one catch. If we counted the bus we're looking at, a bus that only waited at a red light would make the road look congested, and then of course buses would look slow on congested roads. So we judge the road by the other buses only.

![Figure 2.3. Travel times of the buses on one section, sorted in three different ways](figures/example-section.png)

**Figure 2.3.** *Travel times of the buses on one section, sorted in three different ways. The section runs from the stop יגאל אלון/דרך השלום to the stop יגאל אלון/קרמנצקי, on Aluf Sade Street, and is 453 m long. It had 30,115 buses in half hours with at least 4 buses. Each ridge is a histogram of the travel times of the buses in one row, all drawn to the same scale; the slowest 1.5% of the buses are beyond the right edge. The black mark on each ridge is its median, and the grey number is how many buses it has. (a) Rows by hour of the day, in two-hour steps. (b) Rows by the typical travel time of the other buses on the section in the same half hour of the same day, in six rows with equal numbers of buses; darker means slower other buses. (c) Rows by line, for the six lines with the most buses, at all hours together.*

<sub>Data: [one_section](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 613365946fab</sub>

![Figure 2.4. The travel time of a bus, as a multiple of its section's free-road time, by hour of the day and by congestion, with the buses of all sections together](figures/hour-and-state.png)

**Figure 2.4.** *The travel time of a bus, as a multiple of its section's free-road time, by hour of the day and by congestion, with the buses of all sections together. The line is the median bus; the dark band holds the *middle half of the buses* (25th to 75th percentile), and the light band *90% of the buses* (5th to 95th percentile). The dotted line at 1 is the free-road time. The free-road time of a section is its typical travel time in its quickest tenth of the half hours of the day. Congestion is the typical travel time of the other buses on the same section in the same half hour of the same day, divided by the section's free-road time. (a) By the hour in which the bus drove the section. (b) By congestion, in seven classes (under 1, 1 to 1.1, 1.1 to 1.25, 1.25 to 1.5, 1.5 to 1.8, 1.8 to 2.5, over 2.5), each placed at the average congestion of its buses. *As slow as the other buses*: on this dashed line a bus takes exactly as long as the other buses of its half hour.*

<sub>Data: [one_section](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 613365946fab</sub>

![Figure 2.5. The travel time of a bus by congestion and time of day at once, with the buses of all sections together](figures/hour-or-state.png)

**Figure 2.5.** *The travel time of a bus by congestion and time of day at once, with the buses of all sections together. Each colour is one part of the day. Only half hours with at least 8 other buses count, so that the congestion is well known, and a part of the day at one class of congestion is shown only when it has at least 3,000 buses. Congestion is the typical travel time of the other buses on the same section in the same half hour of the same day, divided by the section's free-road time. The free-road time of a section is its typical travel time in its quickest tenth of the half hours of the day. (a) The dot is the median travel time, as a multiple of the free-road time, and the vertical line holds 90% of the buses (5th to 95th percentile). The colours are set slightly apart so that they don't hide each other. (b) How wide the range in (a) is: its 95th percentile divided by its 5th. A value of 3 means that the slow end of the range takes three times as long as the fast end.*

<sub>Data: [one_section](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 613365946fab</sub>

The median changes by 41% between the fastest and the slowest hour. But once we compare roads that are equally congested, morning, midday and afternoon are within 3% of each other.

This is a description, not a test of the hour. The congestion is read from the other buses of the same half hour, and a bus is bound to be much like them, whatever the hour. If the hour itself slowed buses, it would slow the other buses too, and we'd count it as congestion. So it says that once we know how a half hour turned out, the hour adds little about the buses in it. It says nothing about what the hour tells us in advance. That is the question of [the next part](#what-tells-us-more-in-advance-the-hour-or-the-half-hour-before).

Panel (b) shows how unsure we are about a single bus, relative to its travel time: how many times longer the slow end of the range takes than the fast end. On a nearly free road that's 2.9 times, and at a congestion of 1.25 to 1.5 only a little more, 3.2. Beyond that it keeps growing, up to 6.1 times over 2.5. That range holds all buses of a class, and the higher classes are wide: over 2.5 they put shallow and deep jams together ([2.9](#are-those-the-tails-of-one-jam-or-of-jams-of-many-kinds)), and the road changes within the half hour. Buses close in time on the same road differ by about the same percentage in traffic as on a clear road ([7.3](07-next-bus.md#73-are-buses-less-predictable-in-traffic)). So the growth beyond 1.5 is mostly the road differing within a class, not buses on one road becoming less predictable.

> **Relative to their travel time, the buses of a class of congestion are about equally spread up to about 1.5, and more and more beyond that (the road differing within a class, see 7.3).** ✓ holds

### What tells us more in advance: the hour or the half hour before?

You suggested this test. Before a bus drives a section, we can know two things about it: how long the section usually takes at that half hour of the day, and how congested it was in the half hour before, today. Which tells us more about how long the bus will take?

We forecast each bus's travel time four ways: from nothing (the section's average), from the usual time of that half hour of the day, from the half hour before, and from both. Each forecast is learnt on one half of the days and judged on the other, section by section. No forecast can remove all the error, because buses of the same half hour differ from each other. We call that part the floor, and judge each forecast by how much of the error above the floor it removes.

We also split the buses by what was known before them, the congestion of the half hour before, and never by how their own half hour turned out. That would give the forecast's misses on bad half hours and nothing else.

![Figure 2.6. How well the usual time of the half hour of the day and the congestion of the half hour before forecast a bus's travel time, each section by itself, on the days the forecast was not learnt on](figures/hour-or-before.png)

**Figure 2.6.** *How well the usual time of the half hour of the day and the congestion of the half hour before forecast a bus's travel time, each section by itself, on the days the forecast was not learnt on. *The usual time*: the mean log travel time of the section at that half hour of the day on the other half of the days. *The half hour before*: a straight line in the mean log travel time of the section's buses in the half hour before, on the same day (at least 5 buses), learnt on the other half of the days. *Both*: a straight line in the two. *Nothing*: the section's mean on the other half of the days. Errors are the bus's travel time less the forecast, in seconds. The *floor* is the variance between buses of the same half hour, which no forecast of the half hour can remove. (a) The share of the error above the floor that each forecast removes, against knowing nothing: dots are the typical (median) section and bars hold the middle half of the sections. (b) The root-mean-square error on the typical section. The buses are split by the congestion of the half hour before them: *clear* under 1.25, *slow* 1.25 to 1.8, *jammed* over 1.8. A section counts with at least 200 buses, and in a class with at least 50; 3,463 sections in all.*

<sub>Data: [hour_or_before](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 10b16d67d29c</sub>

Over all buses, the usual time is the better forecast. On the typical section it removes 39% of the error above the floor, and the half hour before only 20%. The half hour before is better on only 23% of the sections. Knowing both removes 42%.

After a jammed half hour it's the other way round. Then the half hour before removes 49%, the usual time 37%, and both 52%. The half hour before is better on 67% of the sections. In seconds, the typical error after a jammed half hour is 73.1 knowing nothing, 65.0 from the usual time, 63.7 from the half hour before and 63.1 from both. The floor is 50.0.

> **In advance, the usual time of the half hour tells more about a bus than the half hour before it, unless that was jammed.** ✓ holds

> **Knowing both is best, except after a clear half hour.** ✓ holds

After a clear half hour, the usual time alone does better than both (40% against 33%). The straight line for both is learnt over all half hours of a section, and it doesn't suit the clear ones.

So the hour does tell us something in advance, and on most days it tells more than the road half an hour earlier. Today's road matters when it's jammed. A forecast should use both, but not with one straight line for all levels.

**What this does not show.** Most of the error is the floor, the differences between buses of the same half hour, so all the shares are of a small part. The half hour before is only one way to use today's road; the last few buses may tell more (chapter 7). And a straight line may not be the best way to use it.

### Which half hours of different days can we compare?

You pointed out, more than once, that the same half hour of the day can be clear on one day and jammed on another, so days should be compared by how congested the road was and not by the time of day. Here we check once how much that matters, for describing buses at a known congestion.

We take one half hour of one day on one section, and look at the same section on the other days in two ways: all half hours at the same time of day, and all half hours with the same level of congestion, at whatever time. Which of the two is closer to our half hour? To be fair, the congestion of every half hour is read from every other one of its buses, and the travel times are measured on the rest. Otherwise the same buses would set the level and be judged by it.

![Figure 2.7. Whether half hours of different days are alike when they are at the same time of day, or when they have the same congestion](figures/same-hour-or-level.png)

**Figure 2.7.** *Whether half hours of different days are alike when they are at the same time of day, or when they have the same congestion. (a), (b) The section with the most buses in heavy congestion, from the stop תיכון חדש רבין/דרך נמיר to the stop דרך נמיר/ז'בוטינסקי. Each dot is one half hour of one day: the mean travel time of half of its buses, (a) by the time of day and (b) by the congestion that the other half of its buses shows. (c), (d) Every section measured by itself. For each half hour, we take the difference between its true mean travel time and the mean of the other days' half hours at the *same time of day*, or at the *same congestion*, and sort the half hours by how congested they were themselves. (c) The shift: the average of these differences over the section's half hours at that level; above 0, the other days were quicker. (d) The spread: how far the differences scatter around that shift, as a standard deviation, with what the luck of a few buses adds (the variance between single buses of a half hour, divided by their number) taken off. At the same congestion the shift is 0 by construction, since the group is exactly the half hours at that level. Lines show the typical (median) section, and shaded bands hold the middle half of the sections. The same congestion means the same one of the six classes on the horizontal axis. A section counts at a level when it has at least 20 half hours there. Congestion is the typical travel time of the other buses in the half hour divided by the section's free-road time.*

<sub>Data: [same_hour_or_level](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 5676e040e82d</sub>

On the section in (a), a half hour in the late afternoon can take a few minutes on one day and over ten on another. Sorted by congestion in (b), the same half hours fall along one narrow band.

Over all sections, in heavy jams, over 2.5, the same time of day on other days is quicker by 68 seconds on average on the typical section, because most of those days weren't jammed. So the time of day puts jammed and clear half hours together.

That is all this comparison can show. The half hours were picked because they were jammed, so of course other days at that time are quicker on average, and other jammed half hours are not. How far single half hours still are from each other within a group depends mostly on how wide the class of congestion is, so we don't compare those sizes.

**What this means.** To describe how buses behave on a road at a given congestion, we compare half hours of different days by their congestion, not by the time of day. When the question is what we can know in advance, the hour matters, as the part above shows.

**What this does not show.** The class over 2.5 has no upper end, so it puts small and very large jams together. 

### When and where is there traffic?

![Figure 2.8. How much of the bus traffic meets each level of congestion, through the day](figures/congestion.png)

**Figure 2.8.** *How much of the bus traffic meets each level of congestion, through the day. For every half hour of the day, the bands give the share of the buses on all sections whose congestion was in each class, stacked; darker is more congested. Here the congestion of a section in a half hour of a day is the typical travel time of all its buses then, divided by the section's free-road time, and it is counted only where at least 3 buses drove the section in that half hour. The free-road time of a section is its typical travel time in its quickest tenth of the half hours of the day. The shares are taken over all 54 days together.*

<sub>Data: [foundations](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code cec2731afbb4</sub>

![Figure 2.9. The usual congestion on each section at three times of the day: (a) the half hour from 6:30, (b) from 8:30, (c) from 17:00](figures/map.png)

**Figure 2.9.** *The usual congestion on each section at three times of the day: (a) the half hour from 6:30, (b) from 8:30, (c) from 17:00. Each line is a section, drawn along its road, with north up. The usual congestion of a section in a half hour is its typical travel time in that half hour, averaged over the days with each day counting the same, divided by its free-road time. The free-road time of a section is its typical travel time in its quickest tenth of the half hours of the day. Sections with 2 or more are drawn in the darkest colour. Only sections with at least 2 buses in the half hour on an average day are drawn.*

<sub>Data: [foundations](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code cec2731afbb4</sub>

### Does a road stay the same for a while?

It would make life easier if a road were simply "jammed" from three to five and "clear" after that. Then all the buses between three and five would be alike, whether they came two minutes or an hour apart.

![Figure 2.10. How much two buses on the same stretch of road on the same day differ in travel time, by how far apart in time they drove it](figures/by-gap.png)

**Figure 2.10.** *How much two buses on the same stretch of road on the same day differ in travel time, by how far apart in time they drove it. A stretch here is three sections in a row, from 1.2 to 5 km of road, on days when at least 100 buses drove it; the first stop of a line is left out, because waiting there is not driving. For every pair of buses on the same stretch and day, we took the difference of the logarithms of their travel times, and averaged half its square within classes of time between the two buses (0–5, 5–10, 10–20, 20–30, 30–45, 45–60, 60–90, 90–120 and 120–180 minutes), first on each stretch, skipping classes with fewer than 20 pairs there, and then over the stretches. The square root of that average, written as a percentage, is the *typical difference*: if two buses each scatter by 20% around the same value, it is 20%. Each point is placed at the middle of its class. *One day*: each of the 54 days. *Median day*: the median over those days.*

<sub>Data: [foundations](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code cec2731afbb4</sub>

That's not what happens. Buses less than five minutes apart typically differ by 20%. The longer the time between them, the more they differ, up to 29% for buses almost two hours apart. The road keeps changing all the time.

![Figure 2.11. The travel time of every bus that drove one stretch of road on 15 December 2026, by the time it started the stretch](figures/one-day.png)

**Figure 2.11.** *The travel time of every bus that drove one stretch of road on 15 December 2026, by the time it started the stretch. The stretch is three sections in a row on Aluf Sade Street, from the stop אלוף שדה/כורזין to the stop מסוף אלוף שדה, and is 1,925 m long. Each dot is one bus.*

<sub>Data: [foundations](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code cec2731afbb4</sub>

If you put all the buses from 15:00 to 19:00 in one histogram you get two peaks, and it looks like there are two kinds of buses. Plotted in order, you can see it's one road that jams and then clears.

## 2.3 Are some lines slower than others?

We put all the lines on a section together. That's only fair if they take about the same time. But a line can be full in one direction in the morning and nearly empty in the afternoon, so it may be slow on a section at one hour and quick at another. So we compare a line with the other buses on the same section in the same half hour of the same day, and keep its difference for every half hour of the day separately.

A line will always look a little slower or faster just by chance. To see what's real, we work it out twice, on two halves of the days (every other day), and compare the same line on the same section at the same half hour. Chance in one half has nothing to do with chance in the other, so whatever the two halves have in common is real. (Precisely: the covariance of the two halves is the variance of the true differences.) We do this for each section by itself, and only in half hours with buses of at least two lines: where a line drives alone, there is no other line to compare it with. A line counts at a half hour when it has at least 5 buses there in each half of the days, and a section counts when it has at least 10 such lines and half hours. That leaves 4,493 sections.

![Figure 2.12. How much slower than the other buses one line is on one section, by half hour of the day, measured separately on two halves of the days](figures/line-example.png)

**Figure 2.12.** *How much slower than the other buses one line is on one section, by half hour of the day, measured separately on two halves of the days. It is line 5 from the stop הרכבת/המסגר to the stop הרכבת/סלומון, the line and section where the two halves agree most clearly. Each point is the average, over the days of one half, of how many seconds longer the line's buses took than the other buses of the same section in the same half hour of the same day. The days are numbered in date order: *days 1, 3, 5, …* are one half, and *days 2, 4, 6, …* the other. A half hour is shown when the line has at least 5 buses there in each half.*

<sub>Data: [lines](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code c290836ca96d</sub>

In that example the line is much slower than the others until about two in the afternoon, and a little quicker after that. Both halves of the days show it. One average over the whole day would hide the change.

![Figure 2.13. How much the lines on a section differ from each other, measured on each section by itself](figures/lines.png)

**Figure 2.13.** *How much the lines on a section differ from each other, measured on each section by itself. A line's difference is how many seconds longer its buses take than the other buses of the same section in the same half hour of the same day, averaged over the days. The days are numbered in date order; the odd-numbered days form one half and the even-numbered days the other. A line counts at a half hour of the day when it has at least 5 buses there in each half, and a section counts when it has at least 10 such lines and half hours. (a) Each dot is one line on one section at one half hour of the day, with its difference on one half of the days against its difference on the other half. The dots are 4,000 drawn at random from the 618,327 there are, and those beyond 60 s are outside the frame. Chance makes the two halves disagree, so whatever they have in common is real. (b) For each of the 4,493 sections, the typical size of the real differences between its lines: the square root of the covariance of the two halves. *At one half hour*: a line's difference at one half hour of the day; median over the sections 6 s. *Averaged over the day*: each line's differences averaged over all its half hours; median 4 s. *Added by the half hour*: how far a line's difference at one half hour is from its own average over the day; median 4 s. Where the two halves disagree more than they agree, no real difference is seen, and the size is drawn below 0. Sizes below −4 s or above 40 s are counted in the first or the last bar.*

<sub>Data: [lines](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code c290836ca96d</sub>

On the typical section, lines differ by about 6 seconds at the same half hour (8%). Averaged over the day it's only 4 seconds, because a line that is slow at one hour is often quick at another. What the half hour adds to a line's average is 4 seconds on the typical section. Sections differ here too: on a quarter of them lines differ by less than 4 seconds at the same half hour, and on another quarter by more than 9.

> **Some lines really are slower or faster than others on the same section at the same time of day.** ✓ holds

> **How a line differs depends on the time of day.** ✓ holds

It's still small next to how much single buses differ. On the typical section, the line at that half hour accounts for 4.4% of the variance between buses, and on three quarters of the sections for less than 7.9%. So we keep putting lines together, but a forecast for one bus should know its line and the hour ([2.8](#28-what-makes-one-bus-slower-than-the-next)).

We don't know why some lines are slower. How full they are is the obvious guess, and it would explain why it changes with the hour, but we haven't checked.

## 2.4 What distribution do travel times follow?

To know your chances of being late, we need the whole distribution of travel times, and both of its ends. A slow bus gets you there late. But a fast one can make you late too: it leaves your stop before you get there, and you wait for the next one.

We tried eleven kinds of distributions on 700 busy sections. A section can be clear at one moment and jammed at another, and the two together would of course look like a mix. So we took each section on its own, and on each section every level of congestion on its own. The congestion is the one each bus actually met, as the other buses of its half hour show it, whatever the time of day ([2.2](#22-is-it-the-hour-or-the-traffic) shows why). Each distribution was fitted to half of the days, and then compared with the buses on the other half.

![Figure 2.14. Travel times on two sections, each at three levels of congestion, with three distributions fitted to them](figures/family-example.png)

**Figure 2.14.** *Travel times on two sections, each at three levels of congestion, with three distributions fitted to them. (a)–(c) A typical section, 198 m long, at a congestion of under 1.1, 1.25–1.5 and 1.8–2.5, with 4,693, 5,506 and 638 buses. (d)–(f) The busiest section, 356 m long, at a congestion of under 1.1, 1.5–1.8 and over 2.5, with 14,993, 7,982 and 1,962 buses. The typical section is the one where a single lognormal falls short of a smoothed histogram by the median amount among all sections. Each title gives the congestion. Bars are a histogram of the travel times of all buses that met that congestion on the section, over all days and times of day, in 4-second bins. Lines are distributions fitted to the buses of every other day: *one lognormal*, a mixture of *two lognormals*, and the *normal* distribution. Each panel ends a little beyond the slowest 1% of its buses. The congestion a bus meets is how slow the other buses of the same half hour of that day were: their typical travel time divided by the section's free-road time, the time of its quickest half hours.*

<sub>Data: [families](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 822323f77fde</sub>

You can see the problem right away. A single lognormal has one peak with a smooth slow side, and some of these histograms have a sharp peak of quick buses and then a long shoulder of slower ones. A mix of two lognormals follows them much better.

How well does each one do overall? We take the share of buses that took less than some time, compare it with what the distribution says, and look for the time where they differ most. A perfect distribution would score 0. But the two halves of the days are never quite the same, so nothing gets there. To see what's possible, we also use no distribution at all, just the smoothed histogram of the other days ("no family").

![Figure 2.15. How far each distribution is from the buses of the days it was not fitted to, by congestion](figures/families.png)

**Figure 2.15.** *How far each distribution is from the buses of the days it was not fitted to, by congestion. A case is one section, or one stretch of sections, at one level of congestion, over all days and times of day: (a) 2,745 cases on 700 single sections, (b) 1,965 cases on 549 stretches of three sections in a row. Each distribution is fitted to the buses of every other day. Its error is the largest difference, over all travel times, between the share of the other days' buses that took less than that time and the share that the distribution gives, in percentage points; 0 would be perfect. Each dot is the median case at that congestion, from light (clear) to dark (jammed). The *smoothed histogram* uses no distribution at all, only the smoothed histogram of the fitting days (the text calls it "no family"); it shows how close the two halves of the days can come to each other. Rows are sorted by their error in (a), the best at the top. A case needs at least 250 buses on each half of the days. The congestion a bus meets is how slow the other buses of the same half hour of that day were: their typical travel time divided by the section's free-road time, the time of its quickest half hours.*

<sub>Data: [families](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 822323f77fde</sub>

| Largest error, in points of % | Clear road (under 1.1) | Heavy jam (over 2.5) |
|---|--:|--:|
| One lognormal | 4.4 | 7.9 |
| Two lognormals | 3.0 | 5.6 |
| No family | 3.0 | 6.3 |

That score looks for the largest gap between the two curves, and that is almost always somewhere in the middle. At the slowest 1% the two curves can't differ by more than one point. So the table says nothing about the ends, and the ends are what a passenger cares about. We therefore also asked, in seconds, how far off each distribution puts the times where the fastest and slowest 1% and 5% begin, against the buses of the days it wasn't fitted to. As a yardstick, we take the same for the fitting days' own times: how far their 1st, 5th, 95th and 99th percentiles are from those of the other days. That is what chance and the differences between days allow, and no distribution can be shown to do better.

![Figure 2.16. How many seconds off each distribution puts the start of the fastest 1% and 5% and of the slowest 5% and 1% of the buses, on the days it wasn't fitted to, on single sections, by congestion](figures/family-seconds.png)

**Figure 2.16.** *How many seconds off each distribution puts the start of the fastest 1% and 5% and of the slowest 5% and 1% of the buses, on the days it wasn't fitted to, on single sections, by congestion. Each point is the typical (median) case at that congestion; a case is one section at one level of congestion, as in the figure above. *The fitting days' own*: the percentile of the fitting days' buses themselves, against that of the other days.*

<sub>Data: [families](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 822323f77fde</sub>

Two lognormals stay close to that yardstick at every level and at both ends. In a heavy jam they put the start of the slowest 5% 22 seconds off on the typical section, against 18 for the fitting days' own buses, and the slowest 1% 67 against 66. One lognormal is 44 and 97 seconds off there. At the fast end in a jam it's 4 seconds for two lognormals, 8 for one, and 5 for the days' own.

> **Two lognormals mixed together describe the travel times about as well as anything could, at every level of congestion, in the middle and at both ends.** ✓ holds

> **In a jam, one lognormal puts the slow end clearly too early or too late.** ✓ holds

Note how large the yardstick itself is in a jam: where the slowest 1% begin differs by 66 seconds between the two halves of the days on the typical section. With our days, the one-in-a-hundred bus in a heavy jam is known only to about a minute, whatever distribution we use. And the class over 2.5 mixes jams of different depth ([2.9](#are-those-the-tails-of-one-jam-or-of-jams-of-many-kinds)), so here the distribution is fitted to that mix.

So at every level of congestion, two lognormals do about as well as the data allow, in the middle and at the ends. One lognormal is a rough description, and in a jam it gets the slow end wrong.

Every distribution is further off in a jam, and so is the histogram. That's mostly because we have fewer buses there. When we take exactly 250 buses to fit and 250 to judge in every case, the histogram's error only goes from 6.5 on a clear road to 8.2 in a heavy jam.

> **A single lognormal is a rough description.** ✓ holds

### Is it the travel time that is lognormal, or the delay?

You said that the variance of the log matters only because the delay behaves like a lognormal. That is the reason to use logs: if a time is lognormal, the variance of its log says how wide it is, whatever its middle. But it makes a difference which time. If a bus needs a fixed time and only the delay beyond it is lognormal, then the log should be taken of the delay, and a section with a longer fixed time would look less variable in the log of the whole travel time only because of that.

One of the distributions we tried is exactly this, a lognormal that starts from a least time ("lognormal from a least time" in the figure above), with the least time fitted for each case. In a jam it is no better than a lognormal of the whole travel time: over 2.5, its largest error on the typical case is 7.9 points against 7.9, and the fitted least time is practically zero. On a clear road (under 1.1) it is a little better, 3.8 against 4.4, with a least time of about 39% of the quickest buses' time.

> **In a jam, it is the whole travel time that is roughly lognormal, not only the delay beyond a least time.** ✓ holds

So logs of the whole travel time are the right ones to take in a jam. But one lognormal remains a rough description there, so the variance of the log alone doesn't give the slow end; two lognormals do. And for a passenger the seconds count, whatever the shape.

### Would a distribution with a heavier end do better in a jam?

You asked whether a log-Pareto, a log Student or another distribution with a heavy tail would describe heavy congestion better, and that we suggest others. A tail is heavy when extreme values stay likely: with a power law (Pareto), twice as late is always the same factor less likely, however late you already are. A lognormal's end falls off faster than that. A log-Pareto's or a log Student's falls off slower still.

So before fitting anything, we can ask the buses themselves which kind of end they have. We took the slowest 5% of the buses of each section at each level of congestion, and looked at how far beyond the start of that 5% they are, in the log of the time. One number, the shape, says how these distances are spread: 0 is a power law, above 0 is heavier, below 0 lighter. The estimate isn't perfect with few buses, so we did the same with as many made-up buses from a lognormal.

![Figure 2.17. How heavy the slow end of the travel times is, and how well distributions with heavier and lighter ends give it](figures/heavy-ends.png)

**Figure 2.17.** *How heavy the slow end of the travel times is, and how well distributions with heavier and lighter ends give it. (a) The shape of the slowest 5% of the buses, each section by itself, by the congestion they met; dots are the typical (median) section, bands the middle half of the sections. (b) On the 374 sections with at least 250 buses over 2.5 on each half of the days: by how many seconds each distribution, fitted to every other day, puts off the start of the slowest 5% and 1% of the buses of the days between, on the typical section. Dotted: how far the fitting days' own buses are off, which is what chance and the differences between days allow. Left out are four distributions whose score over all buses is no better than one lognormal's: the normal, the Weibull, the inverse Gaussian and the lognormal from a least time.*

<sub>Data: [tail_shape](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 2b584cc35ad7 · [more_families](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code ccf489995191</sub>

In a heavy jam the shape is −0.13 on the typical section, and a lognormal gives −0.14. So the end isn't heavy there.

> **In a heavy jam, the slow end is no heavier than that of a lognormal.** ✓ holds

It is on the clear road that the slowest buses are spread about as a power law: −0.02, where a lognormal gives −0.14. A likely reason, which we haven't checked: on a clear road a few buses are held up by something the others don't meet. In a jam nearly all are held up, and the median has already moved.

> **On a clear road, the slowest buses are spread about as a power law, heavier than a lognormal.** ✓ holds

The fits say the same. (They are on more jammed sections than the comparison at the start of 2.4, so the seconds differ a little from there.) In a heavy jam, the log Student puts the start of the slowest 1% 166 seconds off, the log-logistic 211 and the log-Laplace 149. One lognormal is 120 off, and two lognormals 68. The buses of the fitting days themselves are 54 off, and nothing can be shown to do better than that.

> **Heavy-tailed distributions put the slowest 1% in a heavy jam further off than one lognormal does, and more than twice as far as two.** ✓ holds

We tried the Pareto and the log-Pareto in the way that gives them the best chance, as an end put on a lognormal, since neither can describe the quick buses. When a lognormal is given a Pareto end, the fit makes that end so steep (a power of 55, the most we allowed) that it plays no part. When it is given a log-Pareto end, the fit pushes it to the lightest one allowed. When the shape is free, it comes out at −0.24, lighter than any power law.

So what else could do better than two lognormals? We tried distributions with lighter ends, and some made from how a bus is held up:

- **Two gammas.** Like two lognormals, but each group has a lighter end. In a heavy jam they put the slowest 1% 52 seconds off instead of 68. Over all buses their score is a little lower, and they fit better than two lognormals on 43% of the sections.
- **Generalised gamma.** One peak and three numbers instead of five: 55 seconds off at the slowest 1% and 25 at the slowest 5%. It is less good at the shape as a whole.
- **Driving and rounds of a light.** A lognormal driving time, plus a whole number of rounds of a traffic light of one length. It is 54 seconds off, and it is the best of all nineteen distributions on 13% of the sections. It is the only one whose numbers mean something on the road, and could follow the separate groups of [7.4](07-next-bus.md#what-the-distributions-look-like).

> **In a heavy jam, two gammas do about as well as two lognormals.** ✓ holds

**What this means.** A heavier tail is the wrong direction in a jam: it would promise very late buses that don't come, and the margin would be too large. Two groups remain the right idea. Whether the groups are lognormals or gammas matters little. As you pointed out, the gammas are no big improvement: over all buses they score slightly worse, and what they gain at the slowest 1% is small next to the 54 seconds by which our own days differ there. We haven't tested whether that gain is more than chance. So we stay with two lognormals.

**What this does not show.** The level over 2.5 holds jams of different depth, though comparing each bus with the others of its half hour gives nearly the same shape. We measured the slowest 5%; the one-in-a-thousand bus could still behave differently, and we have too few buses to say. These fits use the congestion the bus actually met. We haven't yet tried two gammas in the forecast from the last half hour (7.4). And a good fit with rounds of a light doesn't prove that there is a light.

### Is one lognormal enough if we take one hour at a time?

You suggested that splitting by hour would get rid of the second peak, since a section is clear at some hours and jammed at others. Above we split by the congestion itself, which should separate clear from jammed better than the hour does. But maybe the hour adds something that the congestion misses. So we tried it both ways.

It's not fair to compare the two directly. One hour of the day has fewer buses than all the half hours at one level of congestion, and with fewer buses it is harder to see that one lognormal doesn't fit. So we took exactly 250 buses for fitting and 250 for judging in every case, both ways. Two lognormals count as clearly better than one when they do better on the judging days by more than two standard errors.

![Figure 2.18. How often two lognormals fit the buses of one section clearly better than one, by level of congestion](figures/families-split.png)

**Figure 2.18.** *How often two lognormals fit the buses of one section clearly better than one, by level of congestion. Each point is the share of cases where a mixture of two lognormal distributions fits the travel times clearly better than a single lognormal. *By hour of the day*: each hour taken by itself, over all days, placed at the typical congestion of that hour, with 250 buses for fitting and as many for judging. *By congestion, any hour*: all the half hours at one level of congestion taken together, whatever their hour, with the same numbers of buses. *By congestion, all buses*: each level of congestion with all of its buses, as in the rest of this section. If the first line were much lower than the second, one lognormal would be enough once we take one hour at a time.*

<sub>Data: [families](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 822323f77fde · [families_hour_250](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 934624e272f1 · [families_state_250](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 934624e272f1</sub>

It isn't. With as many buses both ways, two lognormals are clearly better in 22% of the hours on a nearly free road and in 28% at a congestion of 1.8 to 2.5. Split by congestion it's 18% and 20%, so if anything a little less often. With all the buses at a level of congestion it's about half of the cases or more, because with more buses a small misfit is easier to see.

> **One lognormal is not enough for one hour of the day at a time either.** ✓ holds

So the shape doesn't come from clear and jammed hours put together. Where it does come from is the question of [2.7](#27-why-is-one-lognormal-not-enough).

### Are the fast and the slow end right?

If a distribution says that only 1% of the buses are faster than some time, is that true? And what about the slowest ones?

![Figure 2.19. How many buses are really beyond the limits that a distribution gives, on the days it was not fitted to, on single sections, by congestion](figures/family-limits.png)

**Figure 2.19.** *How many buses are really beyond the limits that a distribution gives, on the days it was not fitted to, on single sections, by congestion. (a) The share of buses faster than the distribution's limit for the fastest 5%; (b) the share slower than its limit for the slowest 5%; (c), (d) the same for the fastest and the slowest 1%. A perfect distribution gives the dashed line (*where it should be*). *One lognormal*, a mixture of *two lognormals* and the *normal* distribution are fitted to the buses of every other day and judged on the days between. A case is one section at one level of congestion, over all days and times of day. Each dot is the share over all cases at that congestion, each case weighted by its number of buses. Each vertical line holds 80% of the cases, from the 10th to the 90th percentile; lines that reach the top of a panel go on beyond it. The congestion a bus meets is how slow the other buses of the same half hour of that day were: their typical travel time divided by the section's free-road time, the time of its quickest half hours.*

<sub>Data: [families](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 822323f77fde</sub>

At the slow end, one lognormal isn't bad on average: 3.2 to 5.2% of the buses are slower than its limit for the slowest 5%. But in a heavy jam that limit itself is typically 44 seconds off, against 22 for two lognormals.

The fast end is worse. In a heavy jam, 2.3% of the buses are faster than its limit for the fastest 1%. So you'd miss the bus about twice as often as it says. With two lognormals it's 1.1%, about right.

> **In a heavy jam, more buses are early than a single lognormal says.** ✓ holds

Single sections can be off by much more than the average, as the long lines in the figure show.

The normal distribution goes wrong at both ends. It expects far too many fast buses, and 2.8 to 3.2% of the buses are slower than its limit for the slowest 1%.

> **The normal distribution makes very slow buses look rarer than they are.** ✓ holds

### What changes when there's traffic?

The median goes up with traffic, of course. What happens to the rest of the shape?

![Figure 2.20. How the shape of the distribution of travel times changes with congestion, on single sections and on three sections in a row](figures/family-parameters.png)

**Figure 2.20.** *How the shape of the distribution of travel times changes with congestion, on single sections and on three sections in a row. All three measures are of the logarithm of the travel time, leaving out the rare buses that are extremely far from the median. (a) The spread: the standard deviation of the log travel time, shown as the percentage it means, that is how much slower than the median a bus one standard deviation above it is. On the typical single section it goes from 0.32 in logs, or 38%, at a congestion under 1.1 to 0.45 in logs, or 57%, over 2.5. (b) The skewness: above 0, the slow side is longer than the fast side. (c) The excess kurtosis: above 0, the ends are heavier than those of a normal distribution. For a single lognormal, both the skewness and the excess kurtosis of the log would be 0 (black line). Lines with dots show the median case; shaded bands hold the middle half of the cases. A case is one section, or one stretch of three, at one level of congestion, over all days and times of day. The congestion a bus meets is how slow the other buses of the same half hour of that day were: their typical travel time divided by the section's free-road time, the time of its quickest half hours.*

<sub>Data: [families](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 822323f77fde</sub>

It gets wider, from 0.32 on a clear road to 0.45 in a heavy jam (this is the standard deviation of the log). So in a jam it's not only slower, it's also harder to say how long a bus will take, even relative to the longer time. ([7.3](07-next-bus.md#73-are-buses-less-predictable-in-traffic) looks at whether that's the buses or the road.) The shape also tilts: in logs, on a clear road the odd ones out are more often slow buses, and in a heavy jam more often fast ones. In seconds the slow side stays the longer one; in a jam the fast side is only longer than one lognormal expects ([2.9](#are-those-the-tails-of-one-jam-or-of-jams-of-many-kinds)).

But few sections are ever heavily jammed, so the two ends of the figure don't show the same sections. To be sure it's the traffic and not the sections, we compared each section with itself. We have 82 sections that we saw both under 1.1 and over 2.5. On 83% of them the spread is larger in the jam, and it typically goes from 0.35 to 0.45. The skewness is lower on 87% of them, and typically goes from +0.23 to -0.37. So it is not that different sections get jammed. Whether it is how buses behave on a jammed road, or jams of different depth put together in one class, this comparison can't say; [2.9](#are-those-the-tails-of-one-jam-or-of-jams-of-many-kinds) splits the class and follows the road around each bus.

Over three sections in a row it's narrower, 0.21 to 0.29, and traffic changes it less. The top of that range is over 2.5, where we have only 28 stretches of three sections, so it rests on few.

> **On the same section, travel times spread out more in a heavy jam than on a clear road, and in logs the odd ones out are more often fast than slow.** ✓ holds

Keep in mind that we could only test busy sections, and nothing rarer than one bus in a hundred. Also, the class over 2.5 has no upper end, so some of its spread comes from jams of different sizes put together. Why one lognormal is not enough is the question of [2.7](#27-why-is-one-lognormal-not-enough).

## 2.5 How much would it help to know the road?

A bus can be slow because the road is slow, or for its own reasons: a red light, a lot of passengers, a careful driver. Other buses can warn us about the road, but not about the rest. So how much is the road?

Take two buses that drove the same section at any two times, and see how much they differ. Now take two from the same half hour of the day, then from the same day as well, and finally two that came within five minutes of each other. Each time they have more in common, and each time they differ less. How much less tells us how much that thing mattered. Whatever is left at the end is how two buses differ on the same road at the same time. What that's made of is the question of [2.8](#28-what-makes-one-bus-slower-than-the-next).

We do this for every section by itself, from its own buses only, and in seconds, because seconds are what a passenger loses. We trust a section's result when its part that differs from bus to bus has a standard error of at most 5 points. That holds for 2,500 of the 4,793 sections; the others have too few buses. Over 3 and 8 sections in a row it's 2,637 and 1,514 stretches.

![Figure 2.21. How the variance of the travel time on a section splits into parts, with every section measured by itself and counting once](figures/each-section.png)

**Figure 2.21.** *How the variance of the travel time on a section splits into parts, with every section measured by itself and counting once. (a) The part between buses close in time: the share of a section's variance that is left between buses at most 5 minutes apart on the same day. It is measured once on the *travel time in seconds* (2,500 sections) and once on the *log of travel time*, which counts percentages (3,630 sections). Dotted lines mark the medians. (b) All four parts, in seconds: how much of the variance the *half hour of the day* explains; how much the day explains beyond that (*day to day*); how much buses of the same day and half hour differ when they are further apart than 5 minutes (*road changes within the half hour*); and what is left between buses close in time (*bus to bus*). The four parts of a section add up to 100%. Stretches of 3 and 8 sections in a row are measured in the same way. The white dot is the typical (median) section, the thick bar holds the middle half of the sections, and the thin line 90% of them. Only sections whose bus-to-bus part has a standard error of at most 5 percentage points are counted.*

<sub>Data: [in_seconds](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code b1fe8a0c16c0</sub>

On the typical section, 67% of the variance is how buses differ, and the road explains the other 33%. But sections are very different. On a quarter of them the bus is less than 42% of the variance, and on another quarter more than 85%. So there's no single answer for "a section", and a model will need each section's own.

> **How much of the uncertainty is about the bus differs a lot from section to section.** ✓ holds

| The typical section, in seconds (in brackets: the middle half of the sections) | 1 section | 3 sections | 8 sections |
|---|---|---|---|
| Time of day | 12% (6% to 22%) | 25% (16% to 35%) | 36% (27% to 46%) |
| Today is different from other days | 9% (3% to 19%) | 16% (9% to 26%) | 17% (11% to 25%) |
| The road changes within the half hour | 8% (4% to 13%) | 11% (7% to 15%) | 11% (7% to 14%) |
| Differs from bus to bus | 67% (42% to 85%) | 40% (26% to 59%) | 31% (21% to 42%) |

On a longer ride the differences between buses partly even out, and the road matters more: on the typical stretch of eight sections, the bus is 31% of the variance.

> **On the typical section most of the uncertainty is about the bus; the longer the ride, the more it's about the road.** ✓ holds

Leaving out the sections with too few buses doesn't change the picture much. Over all 4,793 sections, noisy ones included, the typical bus part is 69% instead of 67%.

### Buses at the same level of congestion

You pointed out a problem with comparing buses at the same half hour of the day. The same half hour mixes days: at 17:00 a road may be clear on one day and jammed on another. So how much buses differ "at 17:00" also contains how much the days differ, and that hides how much the buses themselves differ. So here we group by how congested the road is, instead of by the hour.

For every section, day and half hour with at least 5 buses, we take the median travel time of its buses and compare it with the section's free road. That ratio is the level of congestion of the half hour. We put it in one of six classes: under 1.1, 1.1 to 1.25, 1.25 to 1.5, 1.5 to 1.8, 1.8 to 2.5, and over 2.5. Then, for each section by itself, we take all its half hours at the same level, whatever their hour and day, and look at how much their buses differ.

There's a trap. A half hour whose buses happened to be slow gets a higher level, just because of those buses. Then the half hours in one class look more alike than they are. So we set the level of each half hour from every other one of its buses, and measure on the rest.

![Figure 2.22. Congestion through the day, and what still differs between buses at the same congestion](figures/levels.png)

**Figure 2.22.** *Congestion through the day, and what still differs between buses at the same congestion. (a) The share of each hour's buses that drive in half hours at each level of congestion, stacked; darker is more congested. (b) On one section at one level of congestion, how much things differ, as a standard deviation in seconds. *Between buses close in time*: one bus against another at most 5 minutes apart. *Between half hours*, *hours of the day* and *lines*: their true averages, with the part that chance gives an average of a few buses taken out. Solid lines show the typical (median) section; shaded bands hold the middle half of the sections. Congestion of a half hour is the typical travel time of the other buses on the section in that half hour, divided by the section's free-road time.*

<sub>Data: [by_congestion](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 38c78199c039</sub>

The left side shows when the roads are congested: in the morning and afternoon peaks most buses drive in half hours over 1.25, and early in the morning and late in the evening most are under 1.1.

The right side holds the 2,256 sections that have enough buses at each of the four levels under 1.8. On the typical one, two buses at most five minutes apart differ by 26 seconds at the lowest level and by 34 seconds at 1.5 to 1.8. The lines differ by only 4 to 5 seconds at the same level, so two buses close in time differ several times more than two lines do. Panel (b) also shows how much half hours and hours of the day differ at the same level (7 to 9 and 6 to 7 seconds), but we don't compare those with the buses. A half hour is put in a class by its own travel time, so inside a class half hours can't differ by more than the class is wide: on a section with a free road of a minute, the class 1.1 to 1.25 is 9 seconds wide. How much they differ is set by where we drew the class limits, not by the road.

> **At the same level of congestion, buses on the same road differ several times more than lines do.** ✓ holds

The two jammed classes are left out here, because few sections have enough buses in them at every level. There buses differ by more seconds, and so do half hours ([2.2](#which-half-hours-of-different-days-can-we-compare), [2.9](#29-when-is-a-bus-minutes-late)).

### What can tell us how long one bus will take?

You asked which of the things we know can predict a bus's travel time. If it's the driver, the start of the ride should tell us something about the rest. If it's the line or the hour, or both, that would help too. So we tried it as a forecast, on each section by itself, in seconds.

For each section we learn from every other day and judge on the days between, and then the other way round. So no bus is judged by a forecast that has seen its day. The forecast gets one more thing at each step:

1. the section's average time,
2. its average at that half hour of the day,
3. its average for that line, over the whole day,
4. its average for that line at that half hour,
5. plus how much slower than step 4 the last buses of any line were, up to 3 in the half hour before ("the last buses before it"),
6. or instead, plus how slow this same bus was on 5 earlier sections, starting 2 sections back ("this bus on its last sections"). On each of them we take how much slower the bus was than the other buses of that half hour, less how much slower its line usually is there (learnt on the other half of the days), and average them. The section just before is left out: it shares a stop time with this one, so an error in that stop time would show in both and look like a bus that stays slow,
7. plus both,
8. plus the time since the last bus of its own line at the section's first stop, against that line's usual gap there: the median gap of the line at that stop in the same 120 minutes of the day, learnt on the other half of the days.

An average from fewer than 20 buses is replaced by the next coarser one. Steps 5 to 8 are weighed by a straight-line fit on the learning days. What a forecast explains is the share of the section's variance, in seconds squared, that it removes on the judging days. We did this on the 5,035 sections with at least 400 buses in each half of the days.

![Figure 2.23. Forecasts of the travel time of one bus on one section, learnt on half of the days and judged on the other half](figures/predict.png)

**Figure 2.23.** *Forecasts of the travel time of one bus on one section, learnt on half of the days and judged on the other half. (a) Each row is one forecast: the section's average for that half hour of the day, for that line, or for both; then adding how slow the previous buses on the section were, how slow this bus was on its own last sections, both, and the time since the previous bus of its line. The dot is the share of the section's variance that the forecast removes on the typical section; the thick bar holds the middle half of the sections and the thin line 80% of them. *Error left*: the root mean square error on the typical section. (b) The same within one level of congestion of the half hour, starting from the section's average at that level and adding the line, the half hour, or everything in (a). Below 0, the addition makes the forecast worse on unseen days. Solid lines show the typical (median) section; shaded bands hold the middle half of the sections. Congestion of a half hour is the typical travel time of the other buses on the section in that half hour, divided by the section's free-road time.*

<sub>Data: [predict](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 2fdd18b1bd39</sub>

On the typical section, the half hour of the day removes 10% of the variance, and the line alone only 0.9%. Line and half hour together remove 12%. The last buses before it add a little, another 3.5% of the variance. How slow the bus itself was on its last sections, compared with the buses around it, adds almost nothing (0.1%). With both it's 16%, and the gap to the last bus adds hardly anything more. In seconds, the typical error goes from 36.2 to 32.6 seconds. Sections differ a lot: on a tenth of them the best forecast removes more than 44%, and on a quarter less than 9%.

> **Of what we know in advance, the half hour of the day tells most about a bus's travel time, and its line alone hardly anything.** ✓ holds

> **The last buses before it improve the forecast a little, and how slow the bus itself was on its last sections hardly at all.** ✓ holds

Is the half hour of the day useful only because it tells us how congested the road is? To see, we did the same within each level of congestion. Each bus gets the level of its half hour from the other buses of that half hour, not from itself. This isn't a forecast that anyone could make in advance, because it knows how the half hour turned out. It asks what still tells buses apart once we know the congestion.

At a known level, almost nothing helps. On a nearly free road, everything together removes 3.9% of what's left on the typical section, and at the other levels under 1.8 at most 1.2%. The hour of the day even makes the forecast slightly worse on new days: at the same level it says so little that the noise in its averages costs more than it brings. Back to the whole variance. Here we can only use the buses whose level we know, on 3,865 sections with enough buses at each level. On those, knowing the level of the half hour removes 6% of the variance on the typical section, about as much as the half hour of the day (8%), and on a tenth of the sections more than 39%. That the level does no better than the clock says that six classes are a coarse label: a half hour at 1.26 and one at 1.49 get the same class. So "a known level" here means known to within a class, and with the level as a number more would be explained.

> **Only a small part of one bus's travel time can be predicted, and once the congestion is known to within a class, almost nothing.** ✓ holds

So once the congestion is known to within a class, nothing we tried says much about which bus will be the slow one. What tells us more in advance, the hour or the half hour before, is asked in [2.2](#what-tells-us-more-in-advance-the-hour-or-the-half-hour-before). For a passenger, that means the forecast has to be the whole distribution at that level of congestion. A better average won't help much.

These are shares of the variance over all buses, and those are dominated by the ordinary bus. In a jam, lines and hours of the day differ by more seconds, but next to how much single buses differ there it is still little ([2.9](#real-but-can-we-use-it)), and the half hour before tells more than it does on a clear road ([2.2](#what-tells-us-more-in-advance-the-hour-or-the-half-hour-before)). We only tried simple forecasts with straight lines, and someone may find more. The bus's last sections are measured with our stop times, and their errors make them look less useful than they are. And this is for one section. Over a longer ride, the bus's own speed may count for more ([2.8](#28-what-makes-one-bus-slower-than-the-next)).

### Percent or seconds?

You asked whether we measure the variance in time or in some normalized quantity. Until now it was the logarithm of the travel time, which counts percentages: a bus 10% slower than another counts the same on a section of one minute and on one of five. That's a fair unit only if buses differ by a fixed percentage. Then a section that takes twice as long in the rush hour would have buses that differ by twice as many seconds.

We checked that on each section by itself. For every half hour of the day we took the average travel time, and how much buses that come within five minutes of each other differ, in seconds. (That puts clear and jammed days at the same time of day together. Below we do it again by actual congestion.) Then we fit a straight line on a log scale. Its slope says how the differences grow: 1 means in proportion to the time (a fixed percentage), and 0 means a fixed number of seconds. We use half hours with at least 100 such pairs, and sections whose slowest half hour takes at least 1.4 times as long as their quickest.

![Figure 2.24. Whether buses differ by a fixed percentage of the travel time or by a fixed number of seconds](figures/fair-percent.png)

**Figure 2.24.** *Whether buses differ by a fixed percentage of the travel time or by a fixed number of seconds. (a) Three sections, each dot one half hour of the day: the mean travel time in that half hour, and the spread between buses close in time, that is the standard deviation of the travel time between buses at most 5 minutes apart, both in seconds on log scales. The *fitted line* is a straight line on these log scales, weighted by the number of pairs of buses close in time, and the legend gives its slope. The dotted line, *fixed percentage*, has slope 1. The three sections stand at about the 10th, 50th and 90th percentile of all slopes. They run from the stop מרכז אליאב/אחוזה to the stop עיריית רעננה/אחוזה (green), from the stop מחלף לה גווארדייה to the stop המסגר/ריב''ל (blue), and from the stop ז'בוטינסקי/ אורלוב to the stop ת.רק''ל דנקנר/דרך ז'בוטינסקי (purple). (b) The slope of every section whose slope is known to within 0.2 (one standard error): 1,551 single sections, 907 stretches of 3 sections in a row and 130 of 8. A slope of 1 means that buses differ by a fixed percentage of the travel time (*fixed percentage*), and a slope of 0 that they differ by a fixed number of seconds (*fixed seconds*). Slopes beyond the ends of the axis are counted in the end bins. A half hour counts when it has at least 100 pairs of buses close in time, and a section when its slowest half hour takes at least 1.4 times as long as its quickest.*

<sub>Data: [in_seconds](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code b1fe8a0c16c0</sub>

On one section, a fixed percentage is nearly right. The slope on the typical section is 0.89: when the section takes twice as long, buses differ by 85% more seconds, where a fixed percentage would make it 100%. The sections differ here as well. Half of them are between 0.68 and 1.12, so there are many on both sides of 1.

Over several sections in a row it isn't right. The typical slope is 0.59 over 3 sections and 0.44 over 8. When 3 sections together take twice as long, buses differ by only 50% more seconds.

> **On one section, buses differ by close to a fixed percentage of the travel time; over several sections in a row, by clearly less than that.** ✓ holds

One half hour of the day puts clear and jammed days together, and that could bend the slope. So we did it again by how congested the road really was: the half hours of all days in the six classes of congestion, whatever their time of day. The class of a half hour comes from every other one of its buses, and we measure on the rest.

![Figure 2.25. Whether buses differ by a fixed percentage or by a fixed number of seconds, measured by actual congestion and by time of day](figures/percent-by-congestion.png)

**Figure 2.25.** *Whether buses differ by a fixed percentage or by a fixed number of seconds, measured by actual congestion and by time of day. The slope says how the spread between buses at most 5 minutes apart, in seconds, grows with the mean travel time, on log scales: 1 is a fixed percentage (dotted line) and 0 a fixed number of seconds. *By congestion*: over the classes of congestion of the half hours, on all days. *By time of day*: over the half hours of the day, with the same buses. The dot is the typical (median) stretch, the thick bar the middle half of the stretches and the thin line 90% of them. A stretch counts when its slope is known to within 0.2 (one standard error) and its slowest class or half hour takes at least 1.4 times as long as its quickest: by congestion 589 single sections, 293 stretches of 3 and 24 of 8; by time of day 474, 132 and 5 (too few to draw).*

<sub>Data: [spread_by_congestion](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 14dc7f42e65c</sub>

The answer stays the same. By actual congestion the slope is 0.84 on the typical section and 0.64 over 3 sections. On the 344 sections measured both ways with the same buses it's 0.82 by congestion and 0.84 by time of day, and on the 106 stretches of 3 it's 0.55 and 0.52. Over 8 sections only 24 stretches can be measured by congestion (0.44), so there it is less certain.

> **The same holds when half hours are compared by their actual congestion.** ✓ holds

A slope under 1 would follow if part of the difference between buses is a fixed number of seconds. A red light costs about the same seconds on a fast road and on a slow one, and so do our errors in the stop times. We haven't checked that this is the reason.

So we give results in seconds from now on, and in percent only where we say why. And the percent results in the rest of this journal should be read with this in mind: on a single section a fixed percentage is close, but over several sections it overstates how much buses differ in a jam.

### Why one average over all sections misled us

Before this, this entry gave a single number for all sections together, in logs: 68% of the variance was the bus. Worked out the same way in seconds, it becomes 45%. The unit changes the answer that much because an average over sections weighs each section by its variance. In seconds, the long and jammed sections have the most variance, and on them the road matters most. So that average describes them, and not the typical section. Neither number describes the spread between sections that the figures above show.

One more result here is still an average over all sections, in logs, and we haven't redone it section by section. If being slow on one section said nothing about the next, and the eight sections were all alike, the scatter would shrink from 0.33 on one section to 0.12 over eight (one section's scatter divided by the square root of 8). It only shrinks to 0.14. That fits a slow bus that tends to stay a bit slow, but it is weak evidence: sections of unequal length would also shrink less than that, with no persistence at all. The correlations in [2.6](#26-are-we-just-seeing-our-own-timing-errors) between sections further apart point the same way, and over a ride of 20 or 30 sections a small persistence adds up, so this needs a proper measurement, each ride by itself. If we just added up sections as if they were unrelated, we'd think a long ride is safer than it is.

Also, these numbers are for someone who knows exactly how the road is. In real life all you know is how the last few buses did. That's [chapter 7](07-next-bus.md).

## 2.6 Are we just seeing our own timing errors?

Our stop times are off by several seconds ([1.2](01-data.md#12-how-far-off-are-these-times)). Could that be why buses look so different from each other?

Here is how to tell. Two sections in a row share a stop. Say we put the bus at that stop too late. Then the first section looks too long and the second too short, so a bus that seems slow on one would seem fast on the next.

It could also go the other way. We assume a steady speed between reports, so if a bus gets stuck near the stop, we spread the delay over both sections. Then a bus that seems slow on one would seem slow on the next too.

![Figure 2.26. Whether errors in our stop times make buses look more different than they are](figures/timing.png)

**Figure 2.26.** *Whether errors in our stop times make buses look more different than they are. (a) How much a bus differs from the other buses of its section and half hour, by how far apart its reports are around the stops: for each end of its trip, the time between the report just before and the report just after it came to that stop, and the longer of the two. The spread is the standard deviation of the bus's log travel time minus the mean of the others, shown as the percentage it means (how much slower a bus one standard deviation above the others is). Buses are put into classes by the time between reports, and each dot sits at the mean time of its class. (b) For a bus on two sections, how its delays on them go together: the square root of their covariance, with its sign, in seconds (below 0: slow on one, fast on the other), by the time between its reports around the stop that ends the first section: with the *next section*, which starts at that stop, and with the *section after next*, which does not. A delay is how many seconds longer the bus took than the mean of the other buses on that section in the same half hour. (c) The correlation between a bus's delays, in logs, on one section and on a section 1 to 8 sections further on; the red bar is the next section, which shares a stop with the first. Vertical bars in (a) and (b) are one standard error, mostly smaller than the dots.*

<sub>Data: [one_section](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 613365946fab</sub>

The section after the next one doesn't share a stop with the first, so it shows what we'd get without timing errors. Both stories turn out to be true, depending on how often the bus reports.

When reports come about a minute apart, as most do, the next section goes along with the first one more strongly than the one after it (64 against 43 s²). That's the second story: our steady speed spreads a delay over both sections.

When they come about two minutes apart or more, it turns around. At a gap of about 120 seconds the covariance with the next section is -199 s², and at about 232 seconds it's -933 s². So a bus that looks slow on one section looks fast on the next. Nothing on the road would do that only to buses that report rarely. It's the first story: the time at the shared stop is wrong. To give such a covariance, it has to be off by about 14 seconds in the first case and 30 in the second (standard deviation). Much of that comes from the correction for buses seen standing, which has to guess more when reports are far apart ([1.2](01-data.md#right-on-average-but-less-sure-for-one-bus)).

> **Errors in our stop times spread a bus's delay over two sections when its reports come about a minute apart, and make it look slow on one and fast on the next when they come two minutes apart or more.** ✓ holds

So are we just seeing our own errors? This figure can't say. With reports a minute apart, the two stories pull in opposite directions, and a small sum of two opposite effects doesn't mean that either is small.

### How large is our error next to how much buses differ?

To size it, we need the error of a whole section, not of one stop. Its two stop times may be off the same way, and then the errors cancel, or opposite ways, and then they add up. So we took the buses that have a report rolling past the stop at both ends of a section, on the same ride. Each report is hidden by itself, its stop time is worked out from the reports on either side as everywhere, and compared with the moment the bus really passed. The section's error is the error at its end less the error at its start. Buses found standing are left out, because there we don't know when they really arrived.

Two buses on the same section share any shift that its stops have, and that cancels when we compare them. So for each section we take how much the error differs from bus to bus, around the section's own average. Hiding a report makes the gap between the reports around the stop twice as long as usual, about two minutes instead of one, and errors grow with the gap. So these are errors from gaps twice as long as most buses have: an upper limit.

![Figure 2.27. How far off our stop times make a section's travel time, against how much two buses close in time differ on it](figures/timing-share.png)

**Figure 2.27.** *How far off our stop times make a section's travel time, against how much two buses close in time differ on it. *Two buses close in time*: at most 5 minutes apart on the same section, at the same congestion of the half hour (the root of half their mean squared difference, with each half hour's level set by other buses than those measured, as in [2.5](#buses-at-the-same-level-of-congestion)); the dot is the typical section, the bar the middle half of the sections. *Our timing, at most*: for each of the 1,830 sections with at least 30 buses rolling past both of its stops, the standard deviation of the error of the section's time around that section's own average, from hidden reports at gaps of 105 to 135 seconds, about twice the usual; the dashed line is the typical section and the shaded band the middle half of the sections. Errors over 300 seconds are left out. There are 139,871 such buses.*

<sub>Data: [by_congestion](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 38c78199c039 · [section_error](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code c102f847478b</sub>

On the typical section, a section's time is off by up to 22 seconds (standard deviation) because of our stop times, and on the middle half of the sections by 18 to 26. A single stop time is off by 14. The two errors of one bus don't cancel: their correlation is -0.14, so if anything they add up a little.

Next to how much buses differ, that is small in a jam and not small on a clear road. Over 2.5, two buses close in time differ by 68 seconds on the typical section, so our timing gives at most 11% of that variance. At 1.5 to 1.8 it's at most 42% of 34 seconds. Under 1.1, buses differ by only 24 seconds, and the upper limit is 83% of it, so there we can't tell how much of the difference is real.

> **In a jam, our stop times can account for only a small part of how much buses differ.** ✓ holds

> **On a clear road we can't rule out that much of how much buses differ is our own timing.** ✓ holds

So for the slow end in heavy traffic, which is what makes people late, the differences between buses are mostly real. On a clear road they may be largely ours, but there they are also small: about 24 seconds. Either way the model should carry each stop time's uncertainty, as we planned. The numbers of 2.5 (the share of a section's uncertainty that is "the bus") include our timing; on a clear road that share is likely too high.

We also don't know why the buses with the shortest gaps between reports differ the most in panel (a) of the figure above. They should be the best timed. Buses that report that often may be of other operators, lines or places, and with all sections together the panel can't separate the effect of the gap from that.

**What this does not show.** Here all sections are taken together, so this says that the errors exist and about how large they are, but not on which sections. The limit for our timing holds for buses that were rolling when they passed the stops; buses found standing get a guessed arrival (1.2) that may be further off, and they are not in it. And it comes from the sections where enough buses happen to be caught at both stops, which are not all the sections of the comparison: we compare the typical section of each, not section by section.

## 2.7 Why is one lognormal not enough?

In [2.4](#24-what-distribution-do-travel-times-follow) two lognormals fit much better than one. That says the shape is not one lognormal. It doesn't by itself say that there are two separate groups of buses: a sharp peak with a long slow shoulder, or a slow side that is longer than a lognormal's, also fits two lognormals better than one.

Two things say that it may well not be two groups. First, how often two lognormals win depends on how many buses we have. On a clear road they beat one lognormal by more than two standard errors in 66% of the cases with all buses, but in only 18% with 250 buses to fit and 250 to judge. A test that finds more the more buses it has is finding a shape that is a little off everywhere, not groups on some sections and none on others. The share of cases where the gain is large enough to see in a histogram stays about the same: 9% with all buses and 9% with 250. Second, when we split the buses the way the two lognormals do, the slow part holds anything from a few to nearly all of the buses (panel (b) of the second figure below), and the typical example in the first figure below looks like one group with a long slow side.

> **How often two lognormals win grows with the number of buses, but how often they win clearly doesn't.** ✓ holds

We haven't tested directly whether the travel times have two peaks. So below, the *quick part* and the *slow part* are the two lognormals of the fit, and not two kinds of buses. There are four things that could cause the shape, and we checked each.

### Is it our own stop times?

It could be. Buses report about once a minute. If a report comes while the bus is standing at the stop, we say it arrived at that moment, although it may have arrived up to a minute before. That's the case for 23% of the buses, so they could make a false slow part.

So we did it again without any stop times. All we really know is that a bus came to a stop somewhere between two reports. That's enough to work out the distribution, if you have many buses.

![Figure 2.28. Travel times on two sections, worked out in two ways](figures/two-groups.png)

**Figure 2.28.** *Travel times on two sections, worked out in two ways. *From our stop times*: a histogram of the travel times that our stop times give, in 5-second bins. *Without stop times*: the distribution of the travel times worked out only from knowing that each bus came to each stop at some moment between two of its reports, without assuming any kind of distribution. (a) A typical section, all lines together, in the hour from 12:00, with 1,969 buses: both ways show one group with a long slow side. (b) The busiest section, in the hour from 9:00, only the line whose travel times vary most among the section's largest lines in that hour, with 207 buses: without stop times there is one large group, a smaller one on its quick side and another on its slow side, which the bars only hint at. Both use all days.*

<sub>Data: [two_groups](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 38bd87116252</sub>

We did this on 197 sections picked at random. As a check, we also made simulated buses that follow one lognormal and have the same kind of reports.

![Figure 2.29. How often two lognormals fit the travel times on a section better than one, and what the two parts look like, on 197 sections picked at random among those with at least 200 buses a day](figures/two-groups-count.png)

**Figure 2.29.** *How often two lognormals fit the travel times on a section better than one, and what the two parts look like, on 197 sections picked at random among those with at least 200 buses a day. A case is one section at one level of congestion, with the buses of all half hours at that level taken together, over all days; it needs at least 250 buses on each half of the days. (a) The share of cases in which a mixture of two lognormals fits the buses of the days not used for fitting better than a single lognormal, by more than 2 standard errors: with the travel times *from our stop times*, *without stop times* (as in the figure above), and for *simulated* buses whose travel times follow *one lognormal* and that report in the same way as the real ones. (b) Each dot is one of the 306 cases where two lognormals are clearly better without stop times: how many seconds the median of the slow part is above the median of the quick part, and what share of the buses is in the slow part. The 2% of cases furthest apart are beyond the right edge. Congestion of a half hour is the typical travel time of the other buses on the section in that half hour, divided by the section's free-road time.*

<sub>Data: [two_groups](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 38bd87116252</sub>

From our stop times, two lognormals are clearly better in 54% of the cases. Without them it's 37%, and for the simulated buses 1%. So our stop times make the misfit look more common than it is, but most of it is real. The medians of the two parts are usually 39 to 67 seconds apart. The true number is probably higher, because without stop times we need a lot of buses to see the misfit.

> **On many sections the shape that one lognormal can't follow is really there, not made by our stop times.** ✓ holds

### Is it different lines?

On some sections yes, for example on the busiest one. But in general no. If we take only one line per section, two lognormals are clearly better in 23% of the cases. If we take just as many buses from all lines, it's 19%, so about the same.

> **The shape is not simply different lines.** ✓ holds

### Is it a road that jams and clears?

Here we take together the half hours of a section that have the same level of congestion on their day (as in [2.5](#buses-at-the-same-level-of-congestion)), because one hour of a single line has too few buses. But that level is an average over half an hour. If the road jams and clears within it, we'd still get a mix.

If that were the reason, two buses shortly after each other would nearly always be both in the quick part or both in the slow part. They aren't. After a slow bus, the next one of the same line within 10 minutes is slow in 50% of the cases. After a quick one that still happens in 39%. And on clear roads, where there's nothing to jam, two lognormals are better at least as often as on jammed ones: in 39% of the cases under 1.1, and in 31% over 2.5.

> **At the same congestion, the shape doesn't come from a road that is jammed one moment and clear the next.** ✓ holds

That test is indirect, so we also tried it directly. Instead of the half hour, we took a bus's level of congestion from the other buses of the same section that started within 15 minutes before or after it, and then within 5 minutes, with at least 2 such buses. If one half hour held a clear road and a jam, these narrower levels would put the quick and the slow buses apart, and the two groups would go away. We did this on 133 sections, with the two sections of figure 2.14 among them, and kept only the buses that have all three levels (72% of them), so that every way has the same buses.

The groups stay. On the 270 cases (a section at one level) that all three ways have, two groups are plain to see in a histogram in 11% of the cases with the half hour, 10% with 15 minutes and 10% with 5 minutes. What two lognormals gain over one changes by −0.001 per bus on the typical case with 5 minutes, and it is lower in 52% of the cases, as often as it is higher. On the busiest section at 1.5–1.8, the panel with the clearest two peaks in figure 2.14, the gain is 0.030 with the half hour and 0.028 with 5 minutes.

![Figure 2.30. Taking a bus's level of congestion from the buses around it instead of its half hour](figures/fine-levels.png)

**Figure 2.30.** *Taking a bus's level of congestion from the buses around it instead of its half hour. (a) The typical section of figure 2.14 at 1.25–1.5 and (b) the busiest section at 1.5–1.8: histograms of the travel times, in 4-second bins, of the buses at that level by the other buses of their half hour, and by the other buses that started within 5 minutes before or after them (at least 2). (c) On 133 sections, the share of the cases (a section at one level, with at least 250 buses on each half of the days) in which two lognormals, fitted on every other day, beat one on the days between by more than 0.05 in log score per bus, which is when two groups are plain to see in a histogram; by the level of congestion and the way it is taken. Only buses that have all three levels are used.*

<sub>Data: [fine_levels](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 723ca1a22be4</sub>

> **The two groups are not half hours that hold a clear road and a jam.** ✓ holds

So the second peak isn't a road that changes within the half hour, at least down to ten minutes. It is in the buses themselves, which is why we looked next at the traffic lights. A level taken from two or three buses is noisy, and some buses land at the wrong level, but the window of 15 minutes has more buses and shows the same.

The hour of the day does matter in another way, on at least one line:

![Figure 2.31. Travel times of one line on the busiest section at five hours of the day, from (a) to (e), spread evenly over the hours in which the line has enough buses](figures/two-groups-hours.png)

**Figure 2.31.** *Travel times of one line on the busiest section at five hours of the day, from (a) to (e), spread evenly over the hours in which the line has enough buses. It is the line of (b) in the first figure of this section. *From our stop times*: a histogram of the travel times that our stop times give, in 5-second bins. *Without stop times*: the distribution worked out only from knowing that each bus came to each stop between two of its reports. All days are used. From (a) to (e), the typical congestion of the half hour was 0.94, 1.29, 1.25, 1.34 and 1.02, and the numbers of buses were 157, 285, 246, 259 and 152. The congestion of an hour here is the median, over the line's buses in that hour, of the typical travel time of the other buses in their half hour divided by the section's free-road time.*

<sub>Data: [two_groups](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 38bd87116252</sub>

Early in the morning and late in the evening nearly all the buses are in one group. From mid-morning to the afternoon there are two, and the quick one stays about where it was. This is one line on one section, and we haven't measured how general it is.

### Is it the traffic lights?

Yes, at least in part. A traffic light goes through the same cycle again and again. If two buses reach it exactly one cycle apart, they meet it in the same state, and should both be lucky or both unlucky. If they come half a cycle apart, they shouldn't. Passengers, drivers and traffic don't keep such a rhythm.

So we took pairs of buses on the same section and looked at how many seconds were between them. For each bus we know how much slower it was than the others in its half hour, and we checked whether that goes together.

![Figure 2.32. How much the delays of two buses on the same section go together, by the time between them](figures/lights.png)

**Figure 2.32.** *How much the delays of two buses on the same section go together, by the time between them. A bus's delay is how much slower it was than the other buses of its section and half hour, in logs, after taking away what is usual for its line on that section. A pair is any two buses on the same section and day, placed by the seconds between their arrivals at the first stop of the section, in classes of 10 seconds. From each correlation we take away the one we get when the delays are dealt out at random among the buses of the half hour. The data are 3,384,512 buses on 200 sections picked at random. (a) *All pairs*, and only *pairs reporting out of step*, that is pairs whose reports come at least 15 seconds apart within the minute, so that regular reports cannot make the pattern; vertical bars are two standard errors. (b) All pairs, in four parts of the day.*

<sub>Data: [lights](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 53e808057acd</sub>

Two buses less than 10 seconds apart have a correlation of 0.27. At 50 to 60 seconds it's down to 0.05. And then it comes back: at 100 to 120 seconds it's 0.14, before it goes away (0.00 at 160 to 170 seconds) and comes back a second time at about 240.

Could it be the reports, which also come at regular times? Then it should come back at 60 seconds, and it doesn't. It's also still there for buses that report at different moments.

> **Where a bus falls in the traffic-light cycle is part of why it's slower or faster than the next.** ✓ holds

![Figure 2.33. The traffic-light pattern on each section by itself, on the 199 sections with at least 2,000 pairs of buses](figures/lights-sections.png)

**Figure 2.33.** *The traffic-light pattern on each section by itself, on the 199 sections with at least 2,000 pairs of buses. On every other day we look for the cycle at which the correlation of two buses a whole cycle apart stands out most above that of buses half a cycle and one and a half cycles apart. On the days between we measure how much it stands out at that cycle, and then the other way round. (a) How much it stands out: the correlation one cycle apart minus the mean correlation half a cycle and one and a half cycles apart. *Clearly above 0*: more than two standard errors above 0. (b) The length of the cycle, on the 125 sections where the pattern is clearly above 0 and both halves of the days found cycles at most 10 seconds apart; each bar counts the sections whose cycle lies in that 10-second range.*

<sub>Data: [lights](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 53e808057acd</sub>

It's clear on 64% of the sections. The cycle is usually 90 to 130 seconds long.

We didn't use any data about where the lights are or how they're set, so this is indirect. And we only know that lights make buses differ. A bus that meets a red light waits anything from nothing to the whole red, so lights would give a peak of buses that got through and a flat shoulder of buses that waited, not a second lognormal. That shape, a driving time plus, with some chance, a wait spread up to the red time with the cycle found here, needs fewer numbers than two lognormals. We haven't yet tried it against them on days not fitted to.

## 2.8 What makes one bus slower than the next?

Two buses on the same road at the same time still differ, and on a single section that's most of the variance ([2.5](#25-how-much-would-it-help-to-know-the-road)). Is it the line, the particular ride, or just chance? That matters, because we know them at different times:

- **The line** is known in advance, so we can plan with it.
- **The gap to the bus ahead** is known a little before the bus comes. This is bunching: a bus close behind another one should find fewer passengers waiting, and get through faster.
- **The ride** (its driver, how full it is) shows once the bus is on its way. Like the gap, it could help a live forecast.
- **Chance** can't be known in advance. It has to be part of the risk.

The first version of this entry put all sections and all levels of congestion together. You asked whether it was about one section, and it wasn't. You also asked us to take stretches one at a time, check that they give similar results, and find out why when they don't: on some of them the road might explain much more than on others, and in traffic the line or the ride might matter differently. So we did it again that way.

Every stretch is now measured alone, as one section and as 8 sections in a row. It must have at least 300 buses in each half of the days. That leaves 3,140 single sections and 1,471 stretches of 8. Within a stretch, we also measure each level of congestion alone: half hours when buses take less than 1.25 times the free-road time, 1.25 to 1.8 times, and over 1.8 times.

### How much does the road explain?

First, how much of the differences is the road: the hour of the day, and that day's traffic? That is the part of the variance between half hours. The rest is between buses of the same half hour.

![Figure 2.34. How much the road explains on each stretch by itself](figures/road-share.png)

**Figure 2.34.** *How much the road explains on each stretch by itself. (a) The share of the variance of a bus's log travel time that lies between half hours, each half hour of each day being one group; a histogram over stretches. (b) What is left, in seconds: the standard deviation between buses of the same half hour, at three levels of congestion. The dot is the median stretch, the thick bar the middle half of the stretches, and the thin line 80% of them. *Congestion of the half hour*: the mean time of its buses divided by the stretch's free-road time. Levels with fewer than 30 stretches are not drawn.*

<sub>Data: [bus_differences](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code ccd248fe81ff</sub>

This is not the same share as in [2.5](#25-how-much-would-it-help-to-know-the-road), where the road explains 33% on the typical section: there it is in seconds and counts changes within the half hour as road, here it is in logs, counts them as bus, and the sections differ. Stretches differ a lot. On the typical section the road explains 20%, but on a tenth of them less than 7%, and on another tenth more than 46%. That isn't chance. Measured on two separate sets of days, a section's own number is off by about 3 percentage points by chance, while sections really differ by 16 (standard deviations). Over 8 sections the typical stretch is at 50%, because the differences between single buses partly even out along the way, and the road's don't.

> **How much of the differences the road explains is very different from section to section.** ✓ holds

Why do they differ? Mostly, sections with more traffic have more that the road can explain: the rank correlation of the road's share with a section's typical congestion is 0.43, and with its travel time 0.36. The number of lines has nothing to do with it (0.03).

What's left between buses of one half hour also grows with the traffic. On the typical section it's 21 seconds on a clear road. On the 467 sections that we can measure both on a clear road and in a heavy jam, it goes from 27 to 65 seconds.

### Can we guess which bus is slower?

Now we look only at what's left: each bus against the others of its half hour. We try to guess that difference, first from how its line usually does on that stretch, then also from the gaps ahead of it, and then also from how slow this ride was on the sections before. Everything is learned on the same stretch and at the same level of congestion, from half of the days, and tested on the other half.

![Figure 2.35. How much of the differences between buses of the same half hour could have been guessed, on each stretch and at each level of congestion by itself](figures/which-bus.png)

**Figure 2.35.** *How much of the differences between buses of the same half hour could have been guessed, on each stretch and at each level of congestion by itself. *Its line*: how the line usually differs from the others there at that half hour of the day. *The gaps ahead*: how long before it the last bus of its own line, and the last bus of any line, came to the same stop. *Its ride so far*: how much slower than its line the same bus was on the sections 2 to 6 before this one; the one just before is left out, since it shares a stop time with this one. Each is added to the ones above it, learnt on half of the days and judged on the other half; below 0, the guess made things worse. The dot is the median stretch, the thick bar the middle half of the stretches, and the thin line 80% of them. Levels with fewer than 30 stretches are not drawn.*

<sub>Data: [bus_differences](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code ccd248fe81ff</sub>

On most stretches we can guess very little. On a clear road the line gives 2.0% on the typical section, the gaps 0.5%, and the ride 0.6%. Over 8 sections it's 2.2%, 1.8% and 2.3%.

> **On most stretches, the line, the gaps ahead and the ride so far explain only a small part of how buses differ.** ✓ holds

In traffic we can guess even less. Comparing each section with itself, on the 467 sections measured at both levels, the line goes from 2.0% on a clear road to 0.4% in a heavy jam, and the ride from 0.5% to nothing. Some of that may be because a section has fewer buses in a jam to learn from.

> **On the same section, the three explain less in a heavy jam than on a clear road.** ✓ holds

Do stretches agree? On most of them the answer is "very little", but not on all. Here are four sections by themselves.

![Figure 2.36. The same on four single sections: how much of the differences between buses of the same half hour could have been guessed from the line, from the gaps ahead and from the ride so far, at each level of congestion](figures/which-bus-examples.png)

**Figure 2.36.** *The same on four single sections: how much of the differences between buses of the same half hour could have been guessed from the line, from the gaps ahead and from the ride so far, at each level of congestion. (a) The section with the most buses, from דרך נמיר/ז'בוטינסקי to ת. רכבת תל אביב - סבידור/דרך נמיר. (b) The one with the most buses in heavy jams, from תיכון חדש רבין/דרך נמיר to דרך נמיר/ז'בוטינסקי. (c) A typical one: the median number of buses among the sections measured at all three levels, from מרכז מסחרי/אצ''ל to רוז'נסקי/דוד רזיאל. (d) The one with the most lines that each carry at least 5% of its buses, from דרך נמיר/שדרות שאול המלך to קניון עזריאלי/דרך מנחם בגין.*

<sub>Data: [bus_differences](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code ccd248fe81ff</sub>

On the section in (d), the line explains 19% on a clear road, while on the busiest one it's 3%. Over all sections, the line's share really differs by 3.0 percentage points on a clear road (standard deviation), against 0.8 from chance. We know only a little about why. It's a bit larger where more lines share the section (rank correlation 0.21) and where the section is short (-0.22). A natural guess is that lines that turn at the next crossing use another lane or light than those going straight, but we haven't checked.

### How much does bunching do?

A bus that comes soon after the last bus of its line should find fewer people waiting, and one that comes long after it, more. To be fair, we only compare buses of the same line, on the same stretch, in the same half hour of the same day. That way it can't be a difference between lines, or between quiet and busy hours.

![Figure 2.37. How much faster or slower a bus is, depending on when the last bus came to the same stop, on each stretch and at each level of congestion by itself](figures/bunching.png)

**Figure 2.37.** *How much faster or slower a bus is, depending on when the last bus came to the same stop, on each stretch and at each level of congestion by itself. *Soon after its line's last bus*: at 0.1 to 0.4 of the line's usual gap there. *Long after*: at 1.5 to 3 times the usual gap. Both against other buses of the same line in the same half hour of the same day. *Right behind any bus*: 15 to 30 seconds after the last bus of any line, against all the other buses of the half hour. The dot is the median stretch, the thick bar the middle half of the stretches, and the thin line 80% of them; part of this spread is chance. A stretch needs 30 such buses in each half of the days. Levels with fewer than 30 stretches are not drawn.*

<sub>Data: [bus_differences](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code ccd248fe81ff</sub>

On a clear road bunching is there on most stretches. On the typical section, a bus soon after its line's last one is 6% faster, about 4 seconds, and one long after it is 5% slower. Over 8 sections that's about 28 seconds faster and 29 seconds slower.

> **On a clear road, a bus soon after the last one of its line is faster, and one long after it is slower, on most stretches.** ✓ holds

In a heavy jam it's gone. On the 312 sections where we can compare the two, the same kind of bus is 6% faster on a clear road, and 0.3% slower in a heavy jam. Probably that's because everyone stands in the same queue there, and finding fewer people at the stop doesn't get a bus out of it. We haven't tested that explanation.

> **In a heavy jam, a bus soon after the last one of its line is no longer faster.** ✓ holds

Right behind a bus of any line it's the other way around: on the typical section such a bus is 3% slower on a clear road. Perhaps it has to wait for that bus at the stop, but we haven't checked.

So why does bunching explain so little? Because a few seconds is small next to the 21 seconds by which buses differ on the typical clear section. It may matter more than this shows, for two reasons. If our stop time is too late, the gap looks too long and the section too quick, and that hides part of the effect. And here we only look at the driving. Bunching also decides how long you wait at the stop, and that's probably where it matters most. We haven't measured waiting yet.

**What this does not show.** We can say little about 8 sections in a heavy jam: only 11 such stretches have enough buses. And stretches with few buses aren't here at all.

### Is the rest really luck?

We can't say that. All we know is that the line, the gaps and the ride, as we measure them, don't explain it. "The rest" is three things together:

- **Traffic lights.** Two buses a whole cycle apart have a correlation of 0.14, so at least about that share of it is the light. A light is only luck to someone who doesn't know its timing.
- **Things we haven't looked at**, like the driver, or how many people get on apart from what the gap tells us.
- **Our own errors.** Two buses less than 10 seconds apart meet nearly the same road and the same light, and still the correlation is only 0.27. Part of that gap must be errors in our stop times. They also make the line, the gaps and the ride look less useful than they are.

How large is it in practice? On the typical section, buses of the same half hour differ by about 21 seconds on a clear road, where the section takes 66. Over 8 sections it's about 95 seconds on a ride of 11 minutes. And one bus in ten is off by more: at least 184 seconds there, even after using all we can guess.

To find out how much is really luck, we first have to take out the errors in the stop times, which are different at every stop ([1.2](01-data.md#what-distribution-does-the-true-stop-time-follow)).

This is about how a bus differs from the others around it. It doesn't mean live data is useless. Live data tells us how the road is, and on congested roads that's most of it ([2.5](#25-how-much-would-it-help-to-know-the-road)).

## 2.9 When is a bus minutes late?

You pointed out that the tails matter more than the whole population: a bus 20 seconds slower than usual costs a passenger little, a bus 5 minutes slower in heavy congestion costs a lot. And a feature like the line can mean little over all buses and a lot in a jam, or on an empty road. The shares of variance in [2.5](#25-how-much-would-it-help-to-know-the-road) can't show that, because they are dominated by the ordinary bus. So here we look at the two ends of the distribution, in seconds, at each level of congestion separately.

Every half hour of every day gets a level of congestion from its other buses, as in [2.5](#buses-at-the-same-level-of-congestion). Then, for each section by itself and each level, we take the travel times of all its buses at that level and see how far the slowest 5% and 1%, and the fastest 5% and 1%, are from the median. We do the same for 3 and 8 sections in a row, where a ride starts to take many minutes. A section counts at a level when it has at least 200 buses there, on at least 10 days. (These measurements use the corrected stop times.)

### How long are the tails?

![Figure 2.38. Where the slowest and the fastest buses begin, in seconds from the median travel time, by level of congestion: (a) on one section, (b) on three sections in a row, (c) on eight sections in a row](figures/tails.png)

**Figure 2.38.** *Where the slowest and the fastest buses begin, in seconds from the median travel time, by level of congestion: (a) on one section, (b) on three sections in a row, (c) on eight sections in a row. Above 0, the slow end: the 99th percentile (where the slowest 1% begin) and the 95th. Below 0, the fast end: the 5th and the 1st percentiles. Solid lines show the typical (median) section; shaded bands hold the middle half of the sections. Congestion of a half hour is the typical travel time of the other buses on the section in that half hour, divided by the section's free-road time.*

<sub>Data: [tails](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code ce8c27f56755</sub>

On a clear road (under 1.1), the slowest 1% of the buses on the typical section are 83 seconds above the median. In half hours over 2.5 they are 335 seconds above it, around a median of 219 seconds. Over 3 sections in a row, in half hours over 2.5, the slowest 5% are 344 seconds above the median and the slowest 1% 541. Over 8 sections at 1.8 to 2.5 it's 350 and 520 seconds.

Few sections are ever over 2.5, so these are not the same sections. On the 762 sections measured at both levels, the slowest 1% are 95 seconds above the median on a clear road and 335 over 2.5. So it is the jam and not the choice of sections.

> **In heavy congestion the slow end is minutes from the median, on a clear road well under two.** ✓ holds

The fast end grows too. In half hours over 2.5, the fastest 1% of the buses on one section are 157 seconds faster than the median. That's what makes you miss a bus: on this one section, one bus in a hundred is more than two minutes ahead of the median.

How sure are we about the slowest 1%? Not very, in a jam. On the typical section over 2.5, the slowest 1% are only 5 buses, on 3 different days, and 50% of them come from one single day. On a clear road they are 24 buses on 19 days, with 10% from the worst one. So in a jam the slowest 1% mostly describe the few worst days that we happened to see, and not how often such days come. The slowest 5% rest on five times as many buses.

> **In a heavy jam, the slowest 1% on one section come from only a few days.** ✓ holds

### Are those the tails of one jam, or of jams of many kinds?

The class over 2.5 holds everything from 2.5 to 15 times the free road, and within half an hour the road changes too. So the slowest 1% may simply be buses in the worst jams of the class, and the fastest ones buses that met a quicker moment of a jammed half hour: the jam hadn't started, had cleared, or a few slow buses put the half hour in the wrong class. Then these tails would not be how much buses differ on a jammed road, and part of them could be seen coming from the buses just before.

We checked both. First, we split the top class into 2.5 to 3.5, 3.5 to 5 and over 5. Second, instead of the congestion of its half hour, each bus got the road around it: the mean travel time of the other buses of its section within 15 minutes before or after it, at least 6 of them, with the bus itself left out. That follows the road as it changes, minute by minute.

![Figure 2.39. The ends of the distribution of travel times in finer classes of congestion, with the congestion read in two ways, on the same sections](figures/tails-around.png)

**Figure 2.39.** *The ends of the distribution of travel times in finer classes of congestion, with the congestion read in two ways, on the same sections. *By the half hour*: the typical travel time of the other buses of the bus's half hour, as everywhere else. *By the road around the bus*: the mean travel time of the other buses of its section within 15 minutes before or after it (at least 6, the bus itself left out). Both divided by the section's free-road time. Only sections with at least 200 buses on 10 days in the class both ways count: 457 at 2.5 to 3.5, 165 at 3.5 to 5, and 60 over 5. (a) The 99th, 95th, 5th and 1st percentiles, in seconds from the median, on the typical section. (b) Which side is longer: (q95 + q05 − 2 × median) / (q95 − q05), on the typical section; the band holds the middle half of the sections (by the half hour). Above 0 the slow side is longer.*

<sub>Data: [tails_around](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 032d02847810</sub>

Splitting the class matters. At 2.5 to 3.5 the slowest 1% begin 252 seconds above the median of 204 seconds on the typical section, at 3.5 to 5 283 seconds, and over 5 490, against 335 for the whole class. So much of the slow end over 2.5 comes from putting shallow and deep jams together.

> **Much of how long the slow end is in half hours over 2.5 comes from putting jams of different depth together.** ✓ holds

Following the road around the bus changes the tails little. At 2.5 to 3.5 the slowest 1% are 222 seconds above the median that way, against 252. The fastest 5% begin 111 seconds below it, against 111, and the fastest 1% 141 against 138. Even buses near the free-road time stay: 3.3% of them take under 1.25 times the free road, against 5.5%. So the fast end in a jam is not mostly a product of the half hour. Within minutes on the same road, some buses really do get through much faster than others. (Part of that can be our own stop times, but in a jam that is small; see [2.6](#how-large-is-our-error-next-to-how-much-buses-differ).)

> **Labelling each bus by the road around it, instead of by its half hour, changes the tails little: the fast end in a jam is not a product of the half hour.** ✓ holds

In seconds, the slow side is the longer one at every level: the lean is +0.30 on a clear road and +0.16 at 2.5 to 3.5. It is lower in jams, so the shape becomes more even. That is what 2.4 saw in logs, where it shows as a skewness below 0: in a jam the fast side is longer than one lognormal expects, not longer than the slow side.

> **In seconds, the slow side is longer than the fast side at every level of congestion, but less so in jams.** ✓ holds

### Can we say in advance where the limits are?

A passenger who wants to be late only once in twenty times needs to know the limit that 95% of the buses stay under. Such a limit has to be learnt before the bus, from what is known then. We tried three: from the usual time of that half hour of the day, from the half hour before on the same day, and from both. Each is the forecast of [2.2](#what-tells-us-more-in-advance-the-hour-or-the-half-hour-before) plus how much later than it 95% of the buses were, learnt on the other half of the days, section by section. The two that know the half hour before learn that margin separately after a clear, a slow and a jammed half hour, so they can widen it after a jam (where a class has fewer than 30 buses, the section's margin is used).

We judge the limits on the other half of the days. To see where a limit fails, we split the buses by what was known before them, the congestion of the half hour before. Splitting them by how their own half hour turned out would not be fair: any limit is passed more often in the half hours that turn out worst, because that's what a limit is.

![Figure 2.40. How well limits for the slowest 5% of buses hold, when they are learnt on other days from what is known before the bus](figures/limits-in-advance.png)

**Figure 2.40.** *How well limits for the slowest 5% of buses hold, when they are learnt on other days from what is known before the bus. *The usual time*: the usual travel time of that half hour of the day plus a margin learnt per section. *The half hour before*: a straight line in the section's travel time in the half hour before, plus a margin learnt per section and class of the half hour before. *Both*: the same with a straight line in the two. (a) The share of buses later than the limit; a good limit gives 5% (dashed line). (b) How high the limit is: its mean height above the median that the same forecast gives, in seconds. (c) When a bus is later than the limit, by how many seconds. The buses are split by the congestion of the half hour before them: *clear* under 1.25, *slow* 1.25 to 1.8, *jammed* over 1.8. Dots are the typical (median) section, and bars hold the middle half of the sections. A section counts with at least 200 buses, and in a class with at least 50.*

<sub>Data: [hour_or_before](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 10b16d67d29c</sub>

Over all buses, all three limits keep their promise, and they are about equally high: 62 seconds above the median for the usual time's, 64 for the half hour before's and 62 for both. So over all buses together, knowing the half hour before doesn't buy a lower limit. What it changes is where the limit is high and where it is low. On the typical section 5.1%, 5.1% and 5.2% of the buses are later. After a clear half hour they hold too. After a jammed half hour they don't all hold. Then 10.5% of the buses are later than the usual time's limit, about twice what it promises, by 59 seconds when they are. The limits that know the half hour before are passed by 5.7% and 6.0%. They manage that by being higher: 116 and 113 seconds above the median, against 83 for the usual time's limit.

> **After a jammed half hour, a slow limit learnt from the usual time of day is passed about twice as often as it promises; one that knows the half hour before keeps its promise by being higher.** ✓ holds

So after a jam, the clock alone is too optimistic about the slow end, and the road half an hour earlier puts the limit where it belongs. A passenger who plans from the timetable alone will be late more often than promised exactly on those days.

**What this does not show.** This is only the limit for the slowest 5%. The fastest buses, the 1% ends, and the actual last 30 minutes instead of the half hour of the clock are in [7.4](07-next-bus.md#74-how-well-do-we-know-the-whole-distribution-from-the-congestion-just-before).

**A correction.** An earlier version of this section sorted the buses by the congestion of their own half hour and found the hour's limit passed by 19% in heavy jams. That number was bound to be high: it counted the misses of a limit on the half hours that turned out worst.

### Do lines and hours matter more in a jam?

At the same level of congestion, on the same section, we compared the lines with each other and the half hours of the day with each other: how far apart their medians are, and how far apart their 95% limits. Each was worked out on both halves of the days, and only what the two halves have in common counts, so that chance doesn't.

![Figure 2.41. At the same level of congestion on the same section, how much the lines and the half hours of the day differ, in seconds (a standard deviation, with what chance alone would give taken out): (a), (c) their medians; (b), (d) their 95th percentiles, where the slowest 5% begin; (a), (b) on one section; (c), (d) on three sections in a row](figures/what-differs.png)

**Figure 2.41.** *At the same level of congestion on the same section, how much the lines and the half hours of the day differ, in seconds (a standard deviation, with what chance alone would give taken out): (a), (c) their medians; (b), (d) their 95th percentiles, where the slowest 5% begin; (a), (b) on one section; (c), (d) on three sections in a row. A difference of 10 s means that a line or a half hour typically adds or takes away about 10 s. *Sections where they differ most*: the 90th percentile over the sections. Solid lines show the typical (median) section; shaded bands hold the middle half of the sections. Congestion of a half hour is the typical travel time of the other buses on the section in that half hour, divided by the section's free-road time.*

<sub>Data: [tails](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code ce8c27f56755</sub>

On a clear road the lines' 95% limits differ by 7 seconds on the typical section, and in half hours over 2.5 by 14 seconds. On a tenth of the sections they differ there by more than 49 seconds. The 95% limits of the half hours of the day differ by 9 seconds on a clear road and by 30 seconds over 2.5, and on a tenth of the sections there by more than 111. Over 3 sections the lines' limits differ by 22 seconds in heavy congestion, and on a tenth of the stretches by more than 66.

> **At the same level of congestion, lines and hours of the day differ by two to three and a half times as many seconds in a heavy jam as on a clear road, at the median and at the slow end.** ✓ holds

So, in seconds, lines and half hours of the day differ more in a jam. Two cautions. The class over 2.5 has no upper end, so its half hours can still differ a lot in how jammed they are, and part of what looks like the hour or the line there may be that. And each level is measured on the sections that have enough buses at that level, so the jammed sections are not all the same ones as the clear ones. In heavy congestion there are few sections with enough buses of several lines, so the middle half of the sections reaches below zero there.

### Real, but can we use it?

This seems to clash with [2.5](#what-can-tell-us-how-long-one-bus-will-take), where the line and the half hour hardly improved a forecast at a known level, and with the limits above, where knowing the line didn't place the slow limit any better. You noticed that. Both can be true. A difference between lines can be real and still be too small to estimate from the buses we have: if a line's average at that level comes from a few dozen buses that differ by a minute and a half from each other, chance moves that average by more than the line really differs. So we measured both on the same sections, levels and buses: how much the groups truly differ (from the two halves of the days, so chance doesn't count), how far one group's average is off by chance (the variance within it over its number of buses), and what using it gains on days it wasn't learnt from.

![Figure 2.42. Whether the differences between lines and between half hours of the day at the same level of congestion are large enough to use, with the days we have](figures/real-or-usable.png)

**Figure 2.42.** *Whether the differences between lines and between half hours of the day at the same level of congestion are large enough to use, with the days we have. (a) Lines and (b) half hours, as standard deviations in seconds on a log scale: *between single buses* is how much single buses differ; *between lines* or *between half hours* is how much their true averages differ, with chance taken out; *noise* is how far one line's or half hour's average, from the days we have, is off by chance. Where the noise is above the real difference, the averages are mostly chance. (c) Lines and (d) half hours: what using that average gains on days it was not learnt from, in seconds, as the signed root of the fall in mean squared error; green bars help, red bars make the forecast worse. Each point and bar is the typical (median) section. Congestion of a half hour is the typical travel time of the other buses on the section in that half hour, divided by the section's free-road time.*

<sub>Data: [real_or_usable](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 3c1779519791</sub>

On a clear road the lines truly differ by 4 seconds, and a line's average is off by only 2 seconds, so using the line helps on 89% of the sections. Over 2.5 they differ by 10 seconds, but a line has few buses there and its average is off by 14 seconds. Using it helps on only 56% of the sections, and removes 0.1% of the variance on the typical one. Next to how much single buses differ there, 109 seconds, the lines' difference is small anyway. The half hours of the day are worse: at every level from 1.1 up, an average learnt on other days makes the forecast worse on 54 to 69% of the sections. Probably because the buses of one half hour on one day share the same road, so such an average is noisier than its number of buses suggests; we haven't checked that.

> **In a jam, lines differ by more seconds than on a clear road, but too little to estimate from the buses we have.** ✓ holds

So the line and the half hour do differ more in a jam, by seconds, and on some sections by a lot. Panel (c) shows that the line does help a little on unseen days on the typical section, by about as many seconds in a jam as on a clear road, but on only 56% of the sections in a jam. With 54 days we can't tell well which line on which section is the slow one. Two things would help. More past days at the same level, which are on the list of things to download. And trusting a line's average only as far as it is known: pulling it toward the section's own average at that level, the more the fewer buses it has. That uses only the section's own buses, and we haven't tried it.

### Ridge plots of three sections

You asked to see each feature against the travel time itself. A ridge plot does that: one histogram of travel times for each value of the feature, stacked. We draw them for single sections, never sections together: the busiest, the one with the most buses in heavy congestion, and a typical one. Panels (a) and (b) use all the buses of the section. Panels (c) to (e) hold the level of congestion fixed, so that we see what the line, the bus's own last sections and the gap to its line's last bus do beyond the congestion.

![Figure 2.43. Travel times on the section with the most buses in heavy congestion (72,154 buses)](figures/ridges-jammed.png)

**Figure 2.43.** *Travel times on the section with the most buses in heavy congestion (72,154 buses). The section runs from the stop תיכון חדש רבין/דרך נמיר to the stop דרך נמיר/ז'בוטינסקי. Each ridge is a histogram of the travel times of the buses in one row, scaled to its own peak; the number of buses in a row is in brackets. (a) Rows by how slow the previous buses on the section were: the typical travel time of up to 3 buses of any line in the 30 minutes before, divided by the free-road time. (b) Rows by hour of the day, all levels of congestion together. (c)–(e) Only the buses in half hours at the level of congestion named in the panel title: (c) rows by line, for the 6 largest lines; (d) rows by how slow the same bus was on 5 earlier sections, starting 2 sections back: on each, how much slower it was than the other buses of that half hour, less how much slower its line usually is there (learnt on the other half of the days), averaged; (e) rows by the time since the last bus of its own line passed, divided by that line's usual gap there: the median gap of the line at that stop in the same 120 minutes of the day, learnt on the other half of the days. Thick black mark: median; thin black marks: 5th and 95th percentiles; red mark: 99th percentile, where the slowest 1% begin. Rows with fewer than 60 buses are not drawn. Congestion of a half hour is the typical travel time of the other buses on the section in that half hour, divided by the section's free-road time.*

<sub>Data: [ridges](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code df0ce3f6e826</sub>

![Figure 2.44. Travel times on the busiest section (107,529 buses)](figures/ridges-busiest.png)

**Figure 2.44.** *Travel times on the busiest section (107,529 buses). The section runs from the stop סמינר הקיבוצים/דרך נמיר to the stop דרך נמיר/יהודה המכבי. Each ridge is a histogram of the travel times of the buses in one row, scaled to its own peak; the number of buses in a row is in brackets. (a) Rows by how slow the previous buses on the section were: the typical travel time of up to 3 buses of any line in the 30 minutes before, divided by the free-road time. (b) Rows by hour of the day, all levels of congestion together. (c)–(e) Only the buses in half hours at the level of congestion named in the panel title: (c) rows by line, for the 6 largest lines; (d) rows by how slow the same bus was on 5 earlier sections, starting 2 sections back: on each, how much slower it was than the other buses of that half hour, less how much slower its line usually is there (learnt on the other half of the days), averaged; (e) rows by the time since the last bus of its own line passed, divided by that line's usual gap there: the median gap of the line at that stop in the same 120 minutes of the day, learnt on the other half of the days. Thick black mark: median; thin black marks: 5th and 95th percentiles; red mark: 99th percentile, where the slowest 1% begin. Rows with fewer than 60 buses are not drawn. Congestion of a half hour is the typical travel time of the other buses on the section in that half hour, divided by the section's free-road time.*

<sub>Data: [ridges](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code df0ce3f6e826</sub>

![Figure 2.45. Travel times on a typical section, at the median number of buses among sections with at least 2,000, from the stop ביאליק/דרך אבא הלל to the stop ביאליק/ויינשל  (7,899 buses)](figures/ridges-typical.png)

**Figure 2.45.** *Travel times on a typical section, at the median number of buses among sections with at least 2,000, from the stop ביאליק/דרך אבא הלל to the stop ביאליק/ויינשל  (7,899 buses). Each ridge is a histogram of the travel times of the buses in one row, scaled to its own peak; the number of buses in a row is in brackets. (a) Rows by how slow the previous buses on the section were: the typical travel time of up to 3 buses of any line in the 30 minutes before, divided by the free-road time. (b) Rows by hour of the day, all levels of congestion together. (c)–(e) Only the buses in half hours at the level of congestion named in the panel title: (c) rows by line, for the 6 largest lines; (d) rows by how slow the same bus was on 5 earlier sections, starting 2 sections back: on each, how much slower it was than the other buses of that half hour, less how much slower its line usually is there (learnt on the other half of the days), averaged; (e) rows by the time since the last bus of its own line passed, divided by that line's usual gap there: the median gap of the line at that stop in the same 120 minutes of the day, learnt on the other half of the days. Thick black mark: median; thin black marks: 5th and 95th percentiles; red mark: 99th percentile, where the slowest 1% begin. Rows with fewer than 60 buses are not drawn. Congestion of a half hour is the typical travel time of the other buses on the section in that half hour, divided by the section's free-road time.*

<sub>Data: [ridges](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code df0ce3f6e826</sub>

On the most jammed section, from תיכון חדש רבין/דרך נמיר to דרך נמיר/ז'בוטינסקי, the limit of the slowest 5% goes from 134 to 554 seconds, depending on how slow the last buses before them were, and from 114 to 632 seconds depending on the hour. At a fixed level of congestion (over 2.5), it goes from 502 to 599 seconds between the lines, from 530 to 583 seconds with the gap to the line's last bus, and only from 533 to 573 seconds with how slow the bus was on its last sections. On the other two sections, a row at one level of congestion has too few buses to say how the rows differ.

These are three sections. The general statements are the ones above, measured on every section by itself. Two things are left out here. We judged only one limit, the slowest 5%; the slowest 1% needs more buses per section than most have at a level. And we haven't yet combined the sections of a whole ride, which is where a passenger's minutes add up.

## 2.10 Why do some sections have a longer slow end than others?

The slow end differs a lot from section to section, and so far we only measured it. If we knew why, we could say something about a section with few buses, and we would know what a forecast has to learn for each section by itself.

We measured three things on each section, by itself and over all days. The first is the slow end on a clear road (a congestion under 1.25): how many seconds the 95th percentile of the buses lies above their median. The second is the same in a jam (over 1.8). The third is how often the section is jammed: the share of its half hours over 1.8. Then we compared the sections by what they are like: their length, the traffic lights and sharp turns on the way, how many lines and buses drive there, and how far they are from the centre of Tel Aviv. The traffic lights come from [OpenStreetMap](https://www.openstreetmap.org/copyright) (© OpenStreetMap contributors).

![Figure 2.46. The slow end of a section and what the section is like](figures/why-sections-differ.png)

**Figure 2.46.** *The slow end of a section and what the section is like. (a) On a clear road, and (b) in a jam: how far the 95th percentile of a section's buses lies above their median, by the length of the section and the number of traffic lights on it. Each section is measured by itself. Dots show the typical (median) section and bars the middle half of the sections; a group is shown when it has at least 20 sections. There are 4,031 sections in (a) and 1,934 in (b), each with at least 200 buses on 10 days. A light belongs to a section when it is within 25 m of its road; lights less than 60 m apart count as one. (c) How much of the differences between sections their properties explain, on parts of the area that the fit had not seen (a linear fit on logs; the slow end is also in logs there). Grey: how much of the differences is real and not chance, from comparing the two halves of the days. No forecast can explain more than that.*

<sub>Data: [why_sections_differ](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code e309113290ab</sub>

**On a clear road, the lights matter most.** Take sections of 250 to 350 meters. Without a light, the typical one has its 95th percentile 31 seconds above the median. With one light it's 57, and with two 68. Length matters less: without lights, it goes from 26 seconds on sections under 250 meters to 49 on sections over 800.

Lights stand on busier roads, so the lights could just be a sign of something else. So we compared each section that has a light with sections without one that start in the same square of 2 by 2 km and are about as long (within 20%). The section with the light has the longer slow end in 85% of the cases, by 21 seconds on the typical one.

> **On a clear road, sections with a traffic light have a longer slow end.** ✓ holds

**In a jam we can't see the lights any more.** The same comparison gives 46%, no better than a coin. The slow end is much longer there with or without a light: 144 seconds without lights and 132 with one, on the same lengths. Over all lengths, sections with more lights still have a slightly longer slow end (the rank correlation among sections of about the same length is 0.11, against 0.61 on a clear road), so with several lights they may still add a little. And this doesn't show that lights delay nobody in a jam. A wait at a light that comes on top of a slow end this long would move it by only a few seconds, less than such sections differ anyway.

> **In a jam, the lights make no difference to the slow end that we can see.** ✓ holds

**Is it the light on the next section?** A jam on a section without a light could be the queue from a light further on. So we took only the sections without a light, and compared those where the next section has one with those where it doesn't, again close by and about as long. In a jam, the slow end is longer in 49% of 117 cases, and they are jammed more often in 49% of 313. So we see no sign of it, but there are few such sections in a jam, and we didn't check how far the light is from the end of the section.

**How much can we tell from the map?** On a clear road, length and lights explain 48% of the differences between sections, on parts of the area the fit had not seen, and all the properties 52%. With the speed on a free road as well it's 75%. But that speed needs buses to measure, and it already holds the usual wait at the lights, so it is not a separate cause. In a jam, the properties explain only 27%: guessing a section's slow end from them is typically 47 seconds off, against 55 when we guess the same for all.

The map says almost nothing about how often a section is jammed (6% explained). Yet that is a lasting property of the section: comparing the two halves of the days, 99% of the differences between sections are real and not chance.

> **How often a section is jammed can't be told from what it looks like on a map, though it is a lasting property of the section.** ✓ holds

### Do buses differ as much with a light as without one?

You asked whether, in jams, sections with a light have a similar variance to those without. The slow end above is not the variance, so we measured it: how much the buses of the same half hour differ from each other, in seconds and as the variance of the log travel time. We compared the sections in the same way, each section with a light against those without one that are close by and about as long.

![Figure 2.47. How much buses of the same half hour differ, on sections with a traffic light and on sections without one that are close by and about as long](figures/lights-spread.png)

**Figure 2.47.** *How much buses of the same half hour differ, on sections with a traffic light and on sections without one that are close by and about as long. (a) The standard deviation in seconds. (b) The variance of the log travel time. (c) The median travel time. Clear is a half hour with a congestion under 1.25, and jam one over 1.8. Dots show the typical (median) section, thick bars the middle half of the sections and thin bars the middle 80%. There are 1,933 sections with a light on a clear road and 811 in a jam, each with at least 200 buses.*

<sub>Data: [why_sections_differ](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code e309113290ab</sub>

In seconds, yes: in a jam, the standard deviation is 70 seconds on the typical section with a light and 73 without. In logs, no: the variance is lower with a light, 0.17 against 0.22, and it is lower in 73% of the comparisons.

The two agree once we look at the travel time. In a jam, a section with a light typically takes 154 seconds and one without 120. The buses differ by about as many seconds, but on a longer time, so by a smaller percentage.

On a clear road it is the other way round, and both measures agree: with a light the variance of the log is 0.12 against 0.08, and higher in 84% of the comparisons.

> **With a traffic light, buses differ by a larger percentage on a clear road, and by a smaller one in a jam.** ✓ holds

So a light makes buses differ more on a clear road, but in a jam it doesn't add to the difference that is already there. One caution: we call a road jammed when it takes over 1.8 times its free-road time, and with a light that time already holds the usual wait. So a jam on a section with a light is more seconds of delay than a jam on one without.

### What follows from this

**What this means.** There are two different kinds of slow end. On a clear road the traffic lights are the largest part of it that we can see, and for a section with few buses its lights and length give a fair first guess. In a jam it comes from something we don't have on the map, so it has to be learned from the buses of that section, and so does how often it jams. The sections that matter most for being late are the ones we can't guess.

**What this does not show.** That sections with lights are slower fits what we saw of the light cycle in [2.7](#is-it-the-traffic-lights), but a comparison of places can't prove a cause: junctions with lights also have crossing traffic. Volunteers draw the map, so lights may be missing or misplaced, which would make their effect look smaller than it is. We don't know which lights give buses priority, or whether the bus has its own lane, and a bus lane is what we would look at next for the jams. Only 1,934 sections have enough buses in a jam to be measured, so (b) is about sections that jam often.

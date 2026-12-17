<!-- Built by analysis/journal.py from source/02-one-section.template. Change that, not this. -->

# 2. One bus on one section

## 2.1 What is a section?

A single line doesn't run often enough to tell us much about a road at a given time. But many lines drive the same roads, so we put them together. A section is the road from one stop to the next, with every line that drives it.

![Two lines that share part of the way](figures/section-drawing.png)

*Two lines that share part of the way. Sections A–B and B–C have buses of both lines, C–D only of line 1.*

<sub>Illustration, no data.</sub>

![How many lines drive a section.](figures/shared.png)

*How many lines drive a section.*

<sub>Data: [foundations](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 7922d0830266</sub>

64% of the sections have two lines or more, and 91% of the buses drive on those.

> **Most sections, and nearly all buses, are on roads that several lines share.** ✓ holds

## 2.2 Is it the hour, or the traffic?

Buses are slower in the rush hour. Is that because of the hour itself, or just because there's more traffic? If it's the traffic, then a jammed road at noon should be as slow as an equally jammed road at 8:00.

To compare them, we need to know how congested the road was when a bus drove it. Nothing measures that directly, so we use the buses themselves: if the buses of that half hour took twice as long as on a free road, the congestion is 2. There's one catch. If we counted the bus we're looking at, a bus that only waited at a red light would make the road look congested, and then of course buses would look slow on congested roads. So we judge the road by the other buses only.

![One section, on Aluf Sade Street](figures/example-section.png)

*One section, on Aluf Sade Street. The same buses are sorted by hour, by congestion and by line. The black marks are medians, the grey numbers count buses.*

<sub>Data: [one_section](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 59437a847343</sub>

![All sections together, by hour and by congestion](figures/hour-and-state.png)

*All sections together, by hour and by congestion. On the red dashed line, a bus takes exactly as long as the others around it.*

<sub>Data: [one_section](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 59437a847343</sub>

![Both at once](figures/hour-or-state.png)

*Both at once. Each colour is a part of the day. Left: the median and the range that holds 90% of the buses. Right: how wide that range is.*

<sub>Data: [one_section](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 59437a847343</sub>

The median changes by 42% between the fastest and the slowest hour. But once we compare roads that are equally congested, morning, midday and afternoon are within 3% of each other. So it's the traffic.

> **During the day, it's the traffic that makes buses slow, not the hour.** ✓ holds

The right side shows how unsure we are about a single bus, relative to its travel time. That stays about the same until the road gets badly jammed, and then it grows.

> **Relative to their travel time, buses are about equally predictable until the road is badly jammed.** ✓ holds

### When and where is there traffic?

![How much of the bus traffic meets each level of congestion, through the day.](figures/congestion.png)

*How much of the bus traffic meets each level of congestion, through the day.*

<sub>Data: [foundations](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 7922d0830266</sub>

![The usual congestion on each section at three times of the day.](figures/map.png)

*The usual congestion on each section at three times of the day.*

<sub>Data: [foundations](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 7922d0830266</sub>

### Does a road stay the same for a while?

It would make life easier if a road were simply "jammed" from three to five and "clear" after that. Then all the buses between three and five would be alike, whether they came two minutes or an hour apart.

![How much two buses on the same road and day differ, by how far apart they came.](figures/by-gap.png)

*How much two buses on the same road and day differ, by how far apart they came.*

<sub>Data: [foundations](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 7922d0830266</sub>

That's not what happens. Buses less than five minutes apart typically differ by 19%. The longer the time between them, the more they differ, up to 29% for buses almost two hours apart. The road keeps changing all the time.

![One road on one day](figures/one-day.png)

*One road on one day. If you put all buses from 15:00 to 19:00 in one histogram you get two peaks, and it looks like there are two kinds of buses. Plotted in order, you can see it's one road that jams and then clears.*

<sub>Data: [foundations](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 7922d0830266</sub>

## 2.3 Are some lines slower than others?

We put all the lines on a section together. That's only fair if they take about the same time, so we checked how much slower or faster each line is than all the buses around it.

A line will always look a little slower or faster just by chance. To see what's real, we worked it out twice, each time from half of the days. If a line really is slow, it should be slow in both halves.

![Left: each dot is one line on one section, measured on one half of the days and on the other](figures/lines.png)

*Left: each dot is one line on one section, measured on one half of the days and on the other. Right: how big the differences are, and how big they would be by chance alone.*

<sub>Data: [one_section](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 59437a847343</sub>

The two halves agree very well (correlation 0.94), so lines really do differ. But not by much: 7% is typical, and nine out of ten are between -12% and +8%. That's only 5% of the variance between buses, so we keep putting lines together.

> **Some lines really are a bit slower or faster than others on the same section.** ✓ holds

We don't know why some lines are slower. It could be bigger buses, more passengers, or something in how they report their position.

## 2.4 What distribution do travel times follow?

To know your chances of being late, we need the whole distribution of travel times, and both of its ends. A slow bus gets you there late. But a fast one can make you late too: it leaves your stop before you get there, and you wait for the next one.

We tried eleven kinds of distributions on 700 busy sections. We took each level of congestion on its own, because clear and jammed roads together would of course look like a mix. Each distribution was fitted to half of the days, and then compared with the buses on the other half.

![A typical section and the busiest one, when clear, in between and jammed](figures/family-example.png)

*A typical section and the busiest one, when clear, in between and jammed. Bars are the buses, lines are fitted distributions.*

<sub>Data: [families](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 5fd238de1b4c</sub>

You can see the problem right away. A single lognormal has one peak, and some of these histograms have two. A mix of two lognormals follows them much better.

How well does each one do overall? We take the share of buses that took less than some time, compare it with what the distribution says, and look for the time where they differ most. A perfect distribution would score 0. But the two halves of the days are never quite the same, so nothing gets there. To see what's possible, we also use no distribution at all, just the smoothed histogram of the other days ("no family").

![The largest error in the share of buses, on the median section](figures/families.png)

*The largest error in the share of buses, on the median section. Further left is better, and 0 would be perfect.*

<sub>Data: [families](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 5fd238de1b4c</sub>

| Largest error, in points of % | Clear road | Heavy jam |
|---|--:|--:|
| One lognormal | 4.4 | 8.6 |
| Two lognormals | 3.1 | 6.9 |
| No family | 3.0 | 7.4 |

So two lognormals do as well as you can do at all. One lognormal is a rough description.

> **Two lognormals mixed together describe the travel times about as well as anything could.** ✓ holds

> **A single lognormal is a rough description.** ✓ holds

### Are the fast and the slow end right?

If a distribution says that only 1% of the buses are faster than some time, is that true? And what about the slowest ones?

![How many buses are really beyond the limits that each distribution gives](figures/family-limits.png)

*How many buses are really beyond the limits that each distribution gives. It should be on the dashed line. Dots are averages, and each line holds 80% of the sections.*

<sub>Data: [families](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 5fd238de1b4c</sub>

At the slow end, one lognormal isn't bad on average: 4.1 to 4.6% of the buses are slower than its limit for the slowest 5%. But in a heavy jam that limit itself is typically 41 seconds off, against 16 for two lognormals.

The fast end is worse. In a heavy jam, 2.3% of the buses are faster than its limit for the fastest 1%. So you'd miss the bus more than twice as often as it says. With two lognormals it's 1.3%.

> **In a heavy jam, more buses are early than a single lognormal says.** ✓ holds

Single sections can be off by much more than the average, as the long lines in the figure show.

The normal distribution goes wrong at both ends. It expects far too many fast buses, and 2.4 to 3.1% of the buses are slower than its limit for the slowest 1%.

> **The normal distribution makes very slow buses look rarer than they are.** ✓ holds

### What changes when there's traffic?

The median goes up with traffic, of course. What happens to the rest of the shape?

![How the shape changes with congestion](figures/family-parameters.png)

*How the shape changes with congestion. The bands hold half of the sections. For a single lognormal, the skewness and kurtosis would be zero.*

<sub>Data: [families](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 5fd238de1b4c</sub>

It gets wider, from 0.30 on a clear road to 0.40 in a jam (this is the standard deviation of the log). So in a jam it's not only slower, it's also harder to say how long a bus will take, even relative to the longer time. ([7.3](07-next-bus.md#73-are-buses-less-predictable-in-traffic) looks at whether that's the buses or the road.) The shape also tilts a bit: in a jam, the odd ones out are more often fast buses than slow ones.

Over three sections in a row it's narrower, 0.21 to 0.23, and traffic changes it less.

> **In a jam travel times spread out more, and the odd ones out are more often fast than slow.** ✓ holds

Keep in mind that we could only test busy sections, and nothing rarer than one bus in a hundred. Why there are two groups is the question of [2.7](#27-why-are-there-two-groups-of-buses).

## 2.5 How much would it help to know the road?

A bus can be slow because the road is slow, or for its own reasons: a red light, a lot of passengers, a careful driver. Other buses can warn us about the road, but not about the rest. So how much is the road?

Take two buses that drove the same section at any two times, and see how much they differ. Now take two from the same half hour of the day, then from the same day as well, and finally two that came within five minutes of each other. Each time they have more in common, and each time they differ less. How much less tells us how much that thing mattered. Whatever is left at the end is how two buses differ on the same road at the same time. What that's made of is the question of [2.8](#28-what-makes-one-bus-slower-than-the-next).

We do this for every section by itself, from its own buses only, and in seconds, because seconds are what a passenger loses. We trust a section's result when its part that differs from bus to bus has a standard error of at most 5 points. That holds for 2,278 of the 4,929 sections; the others have too few buses. Over 3 and 8 sections in a row it's 2,430 and 1,318 stretches.

![Left: on one section, the part of the variance that differs from bus to bus, measured in seconds and in logs (percent)](figures/each-section.png)

*Left: on one section, the part of the variance that differs from bus to bus, measured in seconds and in logs (percent). Each section counts once. Right: all four parts, in seconds. The white dot is the typical (median) section, the thick bar holds the middle half of the sections, and the thin line 90% of them.*

<sub>Data: [in_seconds](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 0a84b2069d40</sub>

On the typical section, 59% of the variance is how buses differ, and the road explains the other 41%. But sections are very different. On a quarter of them the bus is less than 34% of the variance, and on another quarter more than 80%. So there's no single answer for "a section", and a model will need each section's own.

> **How much of the uncertainty is about the bus differs a lot from section to section.** ✓ holds

| The typical section, in seconds (in brackets: the middle half of the sections) | 1 section | 3 sections | 8 sections |
|---|---|---|---|
| Time of day | 16% (9% to 26%) | 27% (18% to 38%) | 37% (28% to 49%) |
| Today is different from other days | 10% (4% to 21%) | 16% (9% to 26%) | 16% (9% to 25%) |
| The road changes within the half hour | 9% (4% to 15%) | 11% (7% to 16%) | 11% (7% to 15%) |
| Differs from bus to bus | 59% (34% to 80%) | 37% (23% to 56%) | 29% (20% to 40%) |

On a longer ride the differences between buses partly even out, and the road matters more: on the typical stretch of eight sections, the bus is 29% of the variance.

> **On the typical section most of the uncertainty is about the bus; the longer the ride, the more it's about the road.** ✓ holds

Leaving out the sections with too few buses doesn't change the picture much. Over all 4,929 sections, noisy ones included, the typical bus part is 65% instead of 59%.

### Where there's traffic

When you plan a trip you already know the place and the time of day. What would it add to know how the road is today? To answer that without mixing sections, we compare each section with itself: its half hours that are usually clear (usual congestion under 1.15) against those that are usually jammed (over 1.5).

![Each dot is one section, or one stretch of 3 or 8 sections, that has both kinds of half hours](figures/same-section-jam.png)

*Each dot is one section, or one stretch of 3 or 8 sections, that has both kinds of half hours. It shows how much of the variance that's left once the place and the time of day are known comes from the road today, in seconds. Above the dashed line, the road matters more in the jammed hours.*

<sub>Data: [in_seconds](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 0a84b2069d40</sub>

On the typical section, the road today is 10% of what's left in its clear hours, and 58% in its jammed hours. That's true of nearly every section: the road matters more when it's jammed on 96% of them. So live data is worth having where there's traffic, and hardly where there isn't.

> **On the same section, knowing how the road is today helps a lot in its jammed hours, and little in its clear ones.** ✓ holds

### Percent or seconds?

You asked whether we measure the variance in time or in some normalized quantity. Until now it was the logarithm of the travel time, which counts percentages: a bus 10% slower than another counts the same on a section of one minute and on one of five. That's a fair unit only if buses differ by a fixed percentage. Then a section that takes twice as long in the rush hour would have buses that differ by twice as many seconds.

We checked that on each section by itself. For every half hour of the day we took the average travel time, and how much buses that come within five minutes of each other differ, in seconds. Then we fit a straight line on a log scale. Its slope says how the differences grow: 1 means in proportion to the time (a fixed percentage), and 0 means a fixed number of seconds. We use half hours with at least 100 such pairs, and sections whose slowest half hour takes at least 1.4 times as long as their quickest.

![Left: three sections, each dot one half hour of the day](figures/fair-percent.png)

*Left: three sections, each dot one half hour of the day. Solid: the line that fits; dotted: what a fixed percentage would give. The sections are דרך השלום/חביבה רייק to דרך השלום/דרך יצחק רבין (green), מטה מרחב ירקון/ראול ולנברג to ראול ולנברג/הנחושת (blue) and יפת/סייפן to יפת/מנדס פראנס (purple). Right: the slope of every section whose slope we know to within 0.2.*

<sub>Data: [in_seconds](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 0a84b2069d40</sub>

Neither unit is right. On the typical section the slope is 0.73: when the section takes twice as long, buses differ by 66% more seconds, not by twice as many. Over 3 and 8 sections the typical slope is 0.52 and 0.38. The sections differ here as well: half of them are between 0.50 and 0.97.

> **Buses differ neither by a fixed percentage nor by a fixed number of seconds.** ✓ holds

A slope under 1 would follow if part of the difference between buses is a fixed number of seconds. A red light costs about the same seconds on a fast road and on a slow one, and so do our errors in the stop times. We haven't checked that this is the reason.

So we give results in seconds from now on, and in percent only where we say why. And the percent results in the rest of this journal should be read with this in mind: in a jam, a fixed percentage overstates how much buses differ.

### Why one average over all sections misled us

Before this, this entry gave a single number for all sections together, in logs: 63% of the variance was the bus. Worked out the same way in seconds, it becomes 38%. The unit changes the answer that much because an average over sections weighs each section by its variance. In seconds, the long and jammed sections have the most variance, and on them the road matters most. So that average describes them, and not the typical section. Neither number describes the spread between sections that the figures above show.

One more result here is still an average over all sections, in logs, and we haven't redone it section by section. If being slow on one section said nothing about the next, the scatter would shrink from 0.30 on one section to 0.11 over eight. It only shrinks to 0.13, because a slow bus tends to stay a bit slow. If we just added up sections as if they were unrelated, we'd think a long ride is safer than it is.

Also, these numbers are for someone who knows exactly how the road is. In real life all you know is how the last few buses did. That's [chapter 7](07-next-bus.md).

## 2.6 Are we just seeing our own timing errors?

Our stop times are off by several seconds ([1.2](01-data.md#12-how-far-off-are-these-times)). Could that be why buses look so different from each other?

Here is how to tell. Two sections in a row share a stop. Say we put the bus at that stop too late. Then the first section looks too long and the second too short, so a bus that seems slow on one would seem fast on the next.

It could also go the other way. We assume a steady speed between reports, so if a bus gets stuck near the stop, we spread the delay over both sections. Then a bus that seems slow on one would seem slow on the next too.

![Left: how much buses differ, by the time between reports](figures/timing.png)

*Left: how much buses differ, by the time between reports. Middle: how much a bus's delay on one section goes along with its delay on the next (red), and on the one after that (grey). Right: the same, further down the road.*

<sub>Data: [one_section](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 59437a847343</sub>

The section after the next one doesn't share a stop with the first, so it shows what we'd get without timing errors. When reports come very often, the two are the same (42 and 42 s²). When they come about a minute apart, the next section goes along with the first one more strongly (109 against 54 s²). So it's the second story: our errors spread delays out, and they don't make equal buses look different.

> **Our timing errors spread delays over neighbouring sections, but don't make equal buses look different.** ✓ holds

In other words, the differences between buses are real. On a single section they're even bigger than we measure, because we smooth some of them away. How much bigger, we can't say well. From the middle figure it should be about 10% in variance. But on the left, buses with very frequent reports differ far more than that on a single section. Those are only about 1% of the buses, and they may drive on other kinds of roads. Over three sections or more the line is nearly flat, so there it hardly matters.

## 2.7 Why are there two groups of buses?

In [2.4](#24-what-distribution-do-travel-times-follow) two lognormals fit much better than one. There are four things that could cause that, and we checked each.

### Is it our own stop times?

It could be. Buses report about once a minute. If a report comes while the bus is standing at the stop, we say it arrived at that moment, although it may have arrived up to a minute before. That's the case for 41% of the buses, so they could form a false second group.

So we did it again without any stop times. All we really know is that a bus came to a stop somewhere between two reports. That's enough to work out the distribution, if you have many buses.

![Travel times from our stop times (blue), and worked out without them (red)](figures/two-groups.png)

*Travel times from our stop times (blue), and worked out without them (red). Left: the second bump is mostly our own doing. Right: the two groups are real, and even clearer than we thought.*

<sub>Data: [two_groups](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 522f985f5f43</sub>

We did this on 194 sections picked at random. As a check, we also made simulated buses that follow one lognormal and have the same kind of reports.

![Left: how often two lognormals are clearly better than one, on days not used for the fit](figures/two-groups-count.png)

*Left: how often two lognormals are clearly better than one, on days not used for the fit. Right: how far apart the two groups are and how large the slow one is. Each dot is one section at one level of congestion.*

<sub>Data: [two_groups](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 522f985f5f43</sub>

From our stop times, two lognormals are clearly better in 47% of the cases. Without them it's 37%, and for the simulated buses 1%. So our stop times add some false groups, but most are real. Their medians are usually 37 to 66 seconds apart. The true number is probably higher, because without stop times we need a lot of buses to see a second group.

> **On many sections there really are two groups of buses.** ✓ holds

### Is it different lines?

On some sections yes, for example on the busiest one. But in general no. If we take only one line per section, we find two groups in 18% of the cases. If we take just as many buses from all lines, it's 19%, so about the same.

> **The two groups are not simply different lines.** ✓ holds

### Is it a road that jams and clears?

We compare buses at the same level of congestion, but that level is an average over half an hour. If the road jams and clears within it, we'd still get a mix.

If that were the reason, two buses shortly after each other would nearly always be in the same group. They aren't. After a slow bus, the next one of the same line within 10 minutes is slow in 53% of the cases. But after a quick one it's slow nearly as often, in 45%. And clear roads, where there's nothing to jam, show two groups more often than any others.

> **At the same congestion, the groups are not a road that is jammed one moment and clear the next.** ✓ holds

Congestion does matter in another way. It changes how many buses end up in the slow group:

![One line on the busiest section](figures/two-groups-congestion.png)

*One line on the busiest section. The two groups stay in about the same place, near 90 and 150 seconds. With more congestion, more of the buses are in the slow one.*

<sub>Data: [two_groups](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 522f985f5f43</sub>

This is one line on one section, and we haven't measured how general it is.

### Is it the traffic lights?

Yes, at least in part. A traffic light goes through the same cycle again and again. If two buses reach it exactly one cycle apart, they meet it in the same state, and should both be lucky or both unlucky. If they come half a cycle apart, they shouldn't. Passengers, drivers and traffic don't keep such a rhythm.

So we took pairs of buses on the same section and looked at how many seconds were between them. For each bus we know how much slower it was than the others in its half hour, and we checked whether that goes together.

![How much the delays of two buses go together, by the time between them](figures/lights.png)

*How much the delays of two buses go together, by the time between them. Left: all pairs, and only those that report at different moments of the minute. Right: at different times of the day.*

<sub>Data: [lights](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 8ec7283f4fdf</sub>

Two buses less than 10 seconds apart have a correlation of 0.37. At 50 to 60 seconds it's down to 0.06. And then it comes back: at 100 to 120 seconds it's 0.17, before it goes away (-0.01 at 160 to 170 seconds) and comes back a second time at about 240.

Could it be the reports, which also come at regular times? Then it should come back at 60 seconds, and it doesn't. It's also still there for buses that report at different moments.

> **Where a bus falls in the traffic-light cycle is part of why it's slower or faster than the next.** ✓ holds

![Left: how strong the pattern is on each section](figures/lights-sections.png)

*Left: how strong the pattern is on each section. Right: how long the cycle is, where both halves of the days agree on it.*

<sub>Data: [lights](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 8ec7283f4fdf</sub>

It's clear on 62% of the sections. The cycle is usually 90 to 130 seconds long.

We didn't use any data about where the lights are or how they're set, so this is indirect. And we only know that lights make buses differ, and that there are two groups. That the groups are the buses that caught the green light and those that didn't is likely, but we haven't shown it.

## 2.8 What makes one bus slower than the next?

Two buses on the same road at the same time still differ, and on a single section that's most of the variance ([2.5](#25-how-much-would-it-help-to-know-the-road)). Is it the line, the particular ride, or just chance? That matters, because we know them at different times:

- **The line** is known in advance, so we can plan with it.
- **The gap to the bus ahead** is known a little before the bus comes. This is bunching: a bus close behind another one should find fewer passengers waiting, and get through faster.
- **The ride** (its driver, how full it is) shows once the bus is on its way. Like the gap, it could help a live forecast.
- **Chance** can't be known in advance. It has to be part of the risk.

So we tested it as a forecast. We compared every bus with the others in its half hour. Then we tried to guess the difference: first from how its line usually does on that section, then also from the gaps, and then also from how slow this ride was on the sections before. We learned from half of the days and tested on the others.

![How much of the differences between buses we could have guessed.](figures/which-bus.png)

*How much of the differences between buses we could have guessed.*

<sub>Data: [which_bus](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 05868c09255d</sub>

Each of them helps a little. On one section the line explains 2.6%, the gaps 1.1% and the ride 1.0%. Over eight sections the gaps and the ride are worth more, 2.8% and 3.5%, because they work in the same direction all the way, while other differences partly even out. Together the three explain 8% there.

> **The line, the gap to the bus ahead and the ride so far explain only a small part of how buses differ.** ✓ holds

### How much does bunching do?

![How much slower or faster a bus is, by the time since the last bus came to the same stop](figures/bunching.png)

*How much slower or faster a bus is, by the time since the last bus came to the same stop. Left: the last bus of its own line, where the gap is compared with the line's usual one there at that time of day. Right: the last bus of any line.*

<sub>Data: [which_bus](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 05868c09255d</sub>

To be fair, on the left we only compare buses of the same line, on the same section, in the same half hour of the same day. That way it can't be a difference between lines, or between quiet and busy hours.

Bunching is clearly there. A bus that comes at 0.1 to 0.4 of the usual gap is 5% faster on one section, and one that comes after 1.5 to 3 times the usual gap is 4% slower. Over eight sections it's 3% faster and 4% slower.

> **A bus close behind another one of its line is faster, and one after a long gap is slower.** ✓ holds

Right behind a bus of any line it's the other way around: 15 to 30 seconds behind it, a bus is 4% slower. Perhaps it has to wait for that bus at the stop, but we haven't checked.

So why does bunching explain so little? Because a few percent is small next to the 31% by which buses differ on one section. It may matter more than this shows, for two reasons. If our stop time is too late, the gap looks too long and the section too quick, and that hides part of the effect. And here we only look at the driving. Bunching also decides how long you wait at the stop, and that's probably where it matters most. We haven't measured waiting yet.

### Is the rest really luck?

We can't say that. All we know is that the line, the gaps and the ride, as we measure them, don't explain it. "The rest" is three things together:

- **Traffic lights.** Two buses a whole cycle apart have a correlation of 0.17, so at least about a sixth of it is the light. A light is only luck to someone who doesn't know its timing.
- **Things we haven't looked at**, like the driver, or how many people get on apart from what the gap tells us.
- **Our own errors.** Two buses less than 10 seconds apart meet nearly the same road and the same light, and still the correlation is only 0.37. Part of that gap must be errors in our stop times. They also make the line, the gaps and the ride look less useful than they are.

How large is it in practice? On one section, buses in the same half hour differ by about 31%, so some 25 seconds if the section takes 80. Over eight sections it's about 14%, so less than two minutes on a ride of 12.

To find out how much is really luck, we first have to fix the stop times, and then do this again.

This is about how a bus differs from the others around it. It doesn't mean live data is useless. Live data tells us how the road is, and on congested roads that's most of it ([2.5](#25-how-much-would-it-help-to-know-the-road)).

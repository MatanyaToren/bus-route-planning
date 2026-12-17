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

To compare them, we need to know how congested the road was when a bus drove it. We can't use the bus's own time for that, because then we'd be explaining its time with itself. So we take the other buses that drove the section in the same half hour of that day, and divide their average time by the time it takes on a free road. If the answer is 1.5, the others took one and a half times as long as on a free road.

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

Being late is about the slow buses, so we need the whole distribution to be right, and especially its slow end. We tried eleven kinds of distributions on 700 busy sections, each level of congestion on its own.

We fitted each one on half of the days and tested it on the other half. We looked at two things. How likely does the distribution make the buses we actually saw? And if it says that only 5% of the buses, or 1%, take longer than some time, is that true?

![A typical section and the busiest one, when clear, in between and jammed.](figures/family-example.png)

*A typical section and the busiest one, when clear, in between and jammed.*

<sub>Data: [families](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code e59c73516941</sub>

![How well each distribution does compared with the lognormal](figures/families.png)

*How well each distribution does compared with the lognormal. Further right is better. "No family" is just a smoothed histogram, and shows roughly how well anything could do.*

<sub>Data: [families](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code e59c73516941</sub>

The lognormal does well on both. The smoothed histogram is only 0.02 to 0.03 better per bus, which is very little. And when the lognormal says that 5% of the buses take longer than some time, 4.1 to 4.6% really do, depending on congestion. When it says 1%, it's 0.8 to 1.2%.

> **Travel times on a section are close to lognormal, with or without traffic.** ✓ holds

The normal distribution is worse, and in the direction that hurts. When it says 1%, it's really 2.4 to 3.1%.

> **The normal distribution makes very slow buses look rarer than they are.** ✓ holds

Mixing two lognormals works slightly better than one, but hardly enough to be worth the extra parameters.

> **Two lognormals mixed together fit slightly better than one.** ✓ holds

### What changes when there's traffic?

A lognormal has two numbers: the median, and how wide it is around the median. The median goes up with traffic, of course. The question is what happens to the width.

![How the shape changes with congestion](figures/family-parameters.png)

*How the shape changes with congestion. The bands hold half of the sections. For a perfect lognormal, the skewness and kurtosis would be zero. Bottom right: how many buses take longer than the lognormal's 95% limit (full line) and 99% limit (dashed).*

<sub>Data: [families](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code e59c73516941</sub>

It gets wider, from 0.30 on a clear road to 0.40 in a jam (this is the standard deviation of the log). So in a jam it's not only slower, it's also harder to say how long a bus will take, even relative to the longer time. ([7.3](07-next-bus.md#73-are-buses-less-predictable-in-traffic) looks at whether that's the buses or the road.) The shape also tilts a bit: in a jam, the odd ones out are more often fast buses than slow ones.

Over three sections in a row it's narrower, 0.21 to 0.23, and traffic changes it less.

> **In a jam travel times spread out more, and the odd ones out are more often fast than slow.** ✓ holds

Two things to keep in mind. We could only test busy sections, and nothing rarer than one bus in a hundred. And on some sections (8% to 21%, depending on congestion) there clearly are two groups of buses. Maybe some catch a green light and others don't, but we haven't checked.

## 2.5 How much would it help to know the road?

A bus can be slow because the road is slow, or for its own reasons: a red light, a lot of passengers, a careful driver. Other buses can warn us about the road, but not about the rest. So how much is the road?

Take two buses that drove the same section at any two times, and see how much they differ. Now take two from the same half hour of the day, then from the same day as well, and finally two that came within five minutes of each other. Each time they have more in common, and each time they differ less. How much less tells us how much that thing mattered. Whatever is left at the end is the bus itself.

![Left: what the variance is made of, for 1, 3 and 8 sections in a row](figures/parts.png)

*Left: what the variance is made of, for 1, 3 and 8 sections in a row. Right: what's left once you know the place and the time of day, by how congested the place usually is. The number on each bar says how many sections.*

<sub>Data: [one_section](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 59437a847343</sub>

| Where the variance comes from | 1 section | 3 sections | 8 sections |
|---|---|---|---|
| Time of day | 20% | 30% | 38% |
| Today is different from other days | 10% | 13% | 14% |
| The road changes within the half hour | 6% | 8% | 7% |
| **The road, all together** | **37%** | **51%** | **59%** |
| The bus itself | 63% | 49% | 41% |

On one section it's mostly the bus. On a longer ride the differences between buses partly even out, and the road matters more.

> **On one section most of the uncertainty is about the bus; the longer the ride, the more it's about the road.** ✓ holds

When you plan a trip you already know the place and the time of day. What would it add to know how the road is today? On roads that are usually clear, very little: 7% of the variance that's left. On roads that are usually jammed, a lot: 62%. So live data is worth having where there's traffic.

> **Knowing how the road is today helps a lot where there's usually traffic, and hardly at all where there isn't.** ✓ holds

One warning for later. If being slow on one section said nothing about the next, the scatter would shrink from 0.30 on one section to 0.11 over eight. It only shrinks to 0.13, because a slow bus tends to stay a bit slow. If we just added up sections as if they were unrelated, we'd think a long ride is safer than it is.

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

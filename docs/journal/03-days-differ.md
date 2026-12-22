<!-- Built by analysis/journal.py from source/03-days-differ.template. Change that, not this. -->

# 3. How days differ

Say all we know is the section and the time, as when we plan a trip for next week. The same road at the same hour can be fine on Monday and terrible on Tuesday. How big are these differences, can we see them coming, and once there is a jam, how long does it last?

## 3.1 How different can the same hour be?

We took each section at each half hour of the day, and compared its mean travel time over 54 days. With few buses, days always look a little different from each other, only because one bus was lucky and another wasn't. We know how much buses of the same half hour differ, so we know how much this luck adds, and we take it off. What's left is the road.

![Figure 3.1. How much the same time of day differs from one day to another](figures/same-hour.png)

**Figure 3.1.** *How much the same time of day differs from one day to another. (a) The section whose days are furthest apart in its worst half hour of the day (from the 10th to the 90th percentile of the days), from the stop יוסף לישנסקי/דוד סחרוב to the stop בן גוריון/רבינוביץ. Each dot is the mean travel time of the buses in one half hour of one day. (b) The typical difference between days, in seconds, by the time of day: the standard deviation over the days of a section's mean travel time in that half hour, less what the luck of a few buses adds. The line is the typical (median) section, the shaded band holds the middle half of the sections, and a tenth of the sections are above the dashed line. (c) All the times of day at which a section is jammed on at least one day, by the share of the days on which it is. A jam is a half hour with a congestion over 1.8: the travel time of its buses divided by the section's free-road time. A half hour of a day counts when it has at least 5 buses, and a section's time of day when it has at least 20 such days. There are 3,986 sections.*

<sub>Data: [same_hour](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 1f2b30fc426c</sub>

On most sections, not very. Even in its worst half hour of the day, the typical section differs by 16 seconds between days. But a quarter of the sections differ by more than 40 seconds then, and a tenth by more than 75. The section in (a) is the extreme case. In its worst half hour of the day, its slowest days take at least 15 minutes more than its quickest ones (the 90th percentile of the days against the 10th).

> **At the same time of day, the road differs a lot from one day to the next on some sections, and little on most.** ✓ holds

**What this means.** For a trip planned days ahead, most of the risk from the road sits on a small part of the sections. A plan has to know which ones.

## 3.2 Does the hour tell us when there will be a jam?

It depends on how we count. Take all the times of day at which a section is ever jammed. On 74% of them it's jammed on fewer than one day in five, and on only 3% of them on more than four days in five ([panel c](#31-how-different-can-the-same-hour-be) above).

> **Most times of day at which a section is ever jammed are jammed only on few days.** ✓ holds

But that counts times of day, not jams. A single bad day puts a time of day on the list, so most of the list is rare events. A passenger meets jams as often as they happen, so we also count each jammed half hour of each day, and ask how often the same time of day is jammed on the other days. The figure below shows it for each section.

![Figure 3.2. Of a section's jammed half hours, the share that fall at times of day that are jammed on few of the other days, and on most of them](figures/where-jams.png)

**Figure 3.2.** *Of a section's jammed half hours, the share that fall at times of day that are jammed on few of the other days, and on most of them. Each section by itself; dots show the typical (median) section, thick bars the middle half of the sections and thin bars the middle 80%. Jammed is a congestion over 1.8 at the time of day on the other days. Light: all half hours over 1.8, on the 1,968 sections with at least 20 of them. Middle: the same, on only the 845 sections that have at least 20 heavy jams (over 2.5). Dark: only the heavy jams, on those same sections. A time of day counts when it has at least 20 days with at least 5 buses.*

<sub>Data: [same_hour](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 1f2b30fc426c</sub>

Counted this way, sections differ more than anything else. Over all sections with jams, the typical one has 38% of its half hours over 1.8 at times of day that are jammed on fewer than one other day in five, and 0% at times jammed on more than half of them. On a quarter of the sections over 78% of the jams come at such unusual times, and on another quarter over 52% come at times that are usually jammed.

The sections with many heavy jams are of the second kind. On them, only 8% of the heavy jams come at unusual times on the typical section, and 63% at times jammed on more than half of the other days. Their lighter jams are much the same (18% and 48%). So it is not that heavy jams keep to the clock and light ones don't: the places with heavy jams are places that are jammed at the same hours on most days. On 73% of them, more heavy jams come at usual times than at unusual ones.

> **Over all sections with jams, the typical one has more of its jams at rarely jammed times of day than at usually jammed ones.** ✓ holds

> **On sections with heavy jams, most jams come at times of day that are jammed on most days.** ✓ holds

It works the other way round too. Say we see a section with a congestion over 2.5. On the typical section, the same time on other days is jammed on 55% of them, and on a quarter of the sections on fewer than 34%.

**What this means.** Most heavy jams come at times of day that are jammed on most days, so the clock carries much of the risk of a heavy jam. On many other sections, the few jams there are come at unusual times, and there only live data can see them. Either way, a plan made in advance can't say "there's a jam at 8:00"; it can only say how likely one is, section by section. And when we learn from past days, we have to look for days that were as congested as today, not for the same hour ([2.2](02-one-section.md#which-half-hours-of-different-days-can-we-compare)).

## 3.3 Is it the day of the week?

If it were, two Sundays would be more alike than a Sunday and a Tuesday, at the same time of day. They are, but barely. On the typical section, two days with the same weekday differ by 10.3 seconds, and two days with different ones by 10.5.

> **On the typical section, the day of the week tells us almost nothing.** ✓ holds

We only have 9 to 12 of each weekday, and no Fridays or Saturdays, so this could still change. And this is the typical section, where days hardly differ at all. Where it would matter is on the sections and hours where days differ by a minute or more, and for how often a jam comes; with so few days of each weekday we haven't been able to test it there.

## 3.4 If there's a jam now, how long does it last?

We took every half hour with a congestion over 2.5, and looked at the same section later that day. How often is the road still over 1.8 then?

That share alone says little. A heavy jam happens in the rush hour, and an hour later it is often still the rush hour. So the fair thing to compare it with is how often the same section is over 1.8 at that same later time of day on the other days. If today's jam adds nothing, the two are equal. (An earlier version compared it with how often the section is jammed at any time of the day; see the list of corrections.)

![Figure 3.3. How often a section is jammed some hours after a jam, today and at the same time of day on other days](figures/how-long.png)

**Figure 3.3.** *How often a section is jammed some hours after a jam, today and at the same time of day on other days. Each section is measured by itself; lines show the typical (median) section, and shaded bands hold the middle half of the sections. Jammed means a congestion over 1.8 in that later half hour. Dashed lines: for each jam, the share of the other days on which the same section is over 1.8 at that same later half hour (at least 10 other days), averaged over the jams of the section. (a) After a congestion over 2.5, on the 643 sections that can be measured at all four times, and after 1.8 to 2.5, on 1,436 sections. (b) After a congestion over 2.5 that was seen in the morning (7:00–10:00) or in the afternoon (14:00–19:00), on the sections seen in both: 92 after half an hour, and 86 after four hours. (c) The difference between today and the other days of panel (a), section by section, in points of percent. A level counts for a section when it has at least 20 half hours at it, on at least 10 days.*

<sub>Data: [later](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 2a2c5aac4894</sub>

On the typical section, the road is still over 1.8 half an hour after a heavy jam in 69% of the cases, after an hour in 48%, after two hours in 26%, and after four hours in 6%. At those same times of day, on the other days, the same sections are over 1.8 in 43%, 31%, 16% and 5% of the cases. So most of what looked like a jam lasting is the clock: an hour after a jam, the road would usually be busy anyway.

Today's jam does add something. Half an hour later it adds 18 points on the typical section, an hour later 10 (from 5 to 19 on the middle half of the sections), two hours later 4, and after four hours 1. It is more than zero on 98% of the sections half an hour later and on 93% an hour later, so this is not a few places pulling the median up.

> **A heavy jam is still there more often than the time of day alone says, for an hour or two, on almost every section.** ✓ holds

> **Most of how often a jam is still there an hour later comes from the time of day.** ✓ holds

The morning and the afternoon look different at first. On the 95 sections that have heavy jams both in the morning and in the afternoon, the morning jam is still there an hour later in 49% of the cases and the afternoon one in 61%. After two hours it's 22% and 41%. But the afternoon also stays busy on other days: at those later times the same sections are over 1.8 in 35% and 41% of the other days an hour later, and in 16% and 28% two hours later. What today's jam adds is much closer: 9 and 13 points an hour later, 3 and 7 two hours later. Section by section, the afternoon adds +4 points an hour later (from -5 to +12 on the middle half of the sections). The jams being compared are equally heavy: the typical one is at 3.03 in the morning and 3.00 in the afternoon.

> **An afternoon jam is still there more often than a morning one, but mostly because the afternoon stays congested on other days too.** ✓ holds

**What this means.** For the next hour or two, the time of day already tells most of how congested a section will be. Knowing that there is a jam now adds about ten points to the chance of a jam an hour later, and less after that. That is real and on nearly every section, but it is smaller than the share we used to quote. Most of why an afternoon jam seems to last longer than a morning one is that the afternoon is busy for longer on all days; what is left is a few points, and on a quarter of the sections it goes the other way.

**What this does not show.** We count a half hour as jammed by its mean congestion, and a road that hovers around 1.8 goes in and out of that. The comparison is between shares of half hours over 1.8, not seconds of travel time; 2.2 asks the same question in seconds, for the half hour right after, and finds the same thing: after a jam, the half hour before tells more than the usual time of day, and knowing both is best. For longer times, in seconds, see [7.5](07-next-bus.md#75-how-long-in-advance-do-the-buses-help). How long one jam lasts, followed from its start to its end, is in [3.7](#37-how-long-does-one-jam-last).

## 3.5 What happened to the pairs of buses?

An earlier version of this chapter measured how days differ with pairs of buses: how much slower than usual each of two buses was, multiplied, and averaged over many pairs. You asked whether that's just another kind of mean, and why it would be better than looking at many more buses over many days, at the same level of congestion.

It wasn't better. It did one thing right: the luck of single buses cancels out. But the same can be done by subtracting what that luck adds, as in 3.1. And it compared each day with the usual time at that hour, which mixes days when the road was clear with days when it was jammed. So chapters 3, 4 and 7 now put together all the buses of a section at the same congestion, over all days, and look at the whole distribution.

## 3.6 Do the late buses come on a few bad days?

If 5% of the buses are late over all days, it could be that one bus in twenty is late on every day, or that hardly any is on most days and half of them are on a few terrible ones. For a passenger these are very different risks. We also wanted to know which days were disrupted, because a forecast should be tested on them by themselves.

We called a bus late when it took longer than 95% of the buses of its section take at that time of day. We learned that limit on half of the days and used it on the other half. Here we compare with the time of day on purpose, because the question is which days were worse than the clock promises. Then we took each section's worst tenth of the days, and counted how many of its late buses fell on them.

The worst days always hold more than a tenth, even if days mean nothing, because we pick them after the fact. So we counted the same after two shufflings. In one, we shuffled which buses are late among all buses of that section and time of day. In the other, we moved whole half hours from day to day, so that the late buses of one jam stay together but a day has no meaning.

![Figure 3.4. How much of a section's lateness falls on its worst tenth of the days](figures/bad-days-together.png)

**Figure 3.4.** *How much of a section's lateness falls on its worst tenth of the days. (a) The share of its late buses. (b) The share of the seconds its buses are over the limit; the worst days are then picked by seconds. Each section by itself: dots show the typical (median) section, thick bars the middle half of the sections and thin bars the middle 80%. The dotted line is a tenth. Late is over the 95% limit of the section at that half hour of the day, learned on the other half of the days, from at least 40 buses. A day counts for a section when it has at least 20 buses, and a section when it has at least 40 such days. There are 5,982 sections.*

<sub>Data: [disrupted_days](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 69d53094780f</sub>

On the typical section, the worst tenth of the days hold 19% of the late buses. Shuffled buses give 16% and shuffled half hours 17%. So late buses do come together, but not by much: some of it is that a jam makes several buses in a row late, and a little more is that some days are worse as a whole. Counted in seconds it is stronger, 32% against 23%, so on the bad days buses are not just late more often but also later. On a tenth of the sections, over 52% of the late seconds fall on the worst tenth of the days (shuffled buses: 37%).

> **The late buses of a section come together on a few days only a little more than chance would have it.** ✓ holds

This is about all late buses. The very slowest buses in a heavy jam are another matter: there are few of them, and on the typical section many come from one day ([2.9](02-one-section.md#how-long-are-the-tails)).

### Were any days bad everywhere?

We said that a section had a bad day when at least 15% of its buses were late, three times the normal share. Then we counted, for each day, on how many of the sections it was a bad day.

![Figure 3.5. How bad each day was](figures/bad-days.png)

**Figure 3.5.** *How bad each day was. (a) The share of the sections that had a bad day: at least 15% of their buses that day over the 95% limit. Open circles: days we left out of all measurements (Hanukkah, election day, and days with missing data), judged by the limits of the other days. Dashed line: the median of the days we use plus 3 robust standard deviations (1.48 times the median distance from the median). Dotted line: the share when lateness is shuffled among the buses. (b) Where the sections with a bad day were on the day that had most of them. Each dot is the first stop of a section.*

<sub>Data: [disrupted_days](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 69d53094780f</sub>

On the median day, 2.0% of the sections had a bad day. By chance it would be 0.8%, so some days really are worse in some places. But no day was bad on much of the network. The worst was Monday 26 October, the day before the election, with 9.8%. Most of them were in and around central Tel Aviv: the part between latitudes 32.04 and 32.12, west of 34.86, has 36% of the sections and 56% of the bad ones. There 15% of the sections had a bad day, and elsewhere 7%. It was worst from 16:00 to 21:00. Two more days are just over our limit, 29 October (5.4%) and 8 September, in the week before the new year holiday (4.8%). They are so close to it that a slightly different limit would drop them. We also looked hour by hour. In the worst hour of all, at least half of the buses were late on 5.2% of the sections.

> **None of our days was bad on most of the network.** ✓ holds

The rule that picks these days uses only travel times. We compared its days with the news, and they match badly. We found no report that explains 26 October. On 7 October a [protest stopped the Ayalon highway](https://hadnews.com/protesters-shut-down-tel-aviv-highway-exactly-three-years-after-october-7-attack/), and that is one of our calmest days (1.1%); the report doesn't say for how long it was closed. In the storm of 2 to 6 December, [Wednesday the 2nd had the most reports of hazards on the intercity roads](https://www.ynetnews.com/environment/article/s1oqhpge7x), and here it is an ordinary day (2.1%; 3.8% on the 3rd). On Sunday the 6th the Tel Aviv area was flooded. That day is in Hanukkah, so we don't use it, but we downloaded it to judge it here: 6.3% of the sections had a bad day. That is more than on all but one of the days we use, and still far from the whole network. Our other day in Hanukkah, without a flood, had 4.8%, so not all of it is the flood.

### Do these days make the slow end?

We took the 3 days that stand out away and measured the slow end again. On the typical section, the slowest 1% are 120 seconds above the median, and that changes by 0.2 seconds. On a tenth of the sections it drops by more than 8 seconds; without 3 other days, drawn at random, by more than 2.

> **On the typical section, the slow end does not come from the days that stand out.** ✓ holds

**What this means.** On most sections, being late is a risk of every day and not of a few bad ones. A plan can't avoid it by watching the news, and a forecast can learn the slow end from ordinary days. The exceptions are single places on single days.

**What this does not show.** The flooded Sunday is the only day we know to be badly disrupted, and it is one day, in a holiday. So we can't say what a strike or a closed city would do. A day's share also hides short events: a road closed for an hour makes few of a day's buses late. A bus that was cancelled is not late here, it is missing. And that a day had an event doesn't show that the event caused its delays.

## 3.7 How long does one jam last?

Section 3.4 asked how often a road is still jammed some time after a jam. Here we follow each jam from its start to its end. We want to know how long jams last, and whether a jam that has already lasted long is likely to go on. The second question matters for prediction. If a long jam is more likely to go on, then how long the jam has lasted so far is worth knowing. If not, the chance that a jam ends is the same at every minute. That is what a model with two states of the road, clear and jammed, that switch at random assumes (a hidden Markov model, like the filter with two regimes we tried for 7.6).

On each section and day, we put the buses into blocks of 10 minutes by the time they entered the section. A block's congestion comes from its buses: the mean of their log travel time, over the free road. A jam starts when a block is over 2.5, and it goes on while the blocks stay over 1.8, the level that 3.4 counts as still jammed. If the congestion climbs slowly, the jam counts from the block where it passes 2.5. A block with too few buses is stepped over if the gap is at most 20 minutes. A longer gap, or the end of the service day, cuts the jam, and then we know only that it lasted at least that long. The share of jams still going after a given time counts such a jam for as long as we saw it (the Kaplan–Meier estimate). We know a length only to 10 minutes: a jam seen in one block counts as 10 minutes long.

On the 2,358 sections with at least 20 jams in our days (176,485 jams in all), most jams are short. On the typical section, 31% of the jams are still going after 30 minutes, 11% after an hour, and 1% after two hours.

That count is too short, because a block of two or three buses is noisy. One slow bus can lift it over 2.5 and one quick bus can drop it under 1.8. So a few slow buses make a short jam that isn't one, and a few quick buses cut a real jam in two. We counted again with blocks of at least 4 buses. That leaves the 784 busier sections that still have enough jams. On those same sections, the first count has 34% of the jams still going after 30 minutes and 13% after an hour, and the second count has 55% and 28%. So real jams last longer than the first count says. Still, on the typical section most of them are over within an hour.

> **On the typical section, most jams are over within an hour, however they are counted.** ✓ holds

> **Counted from few buses, jams look shorter.** ✓ holds

![Figure 3.6. How long jams last](figures/jam-length.png)

**Figure 3.6.** *How long jams last. A jam starts when a 10-minute block of buses is over 2.5 times the free-road time and lasts while the blocks stay over 1.8. Each section is measured by itself; lines show the typical (median) section and shaded bands hold the middle half of the sections. (a) The share of a section's jams still going after each number of minutes (Kaplan–Meier: a jam cut by a gap in the buses counts for as long as it was seen), counted with blocks of at least 2 and of at least 4 buses, on the 784 sections with at least 20 jams in the second count. (b) For a jam that has lasted so many minutes, the chance that it lasts 30 minutes more, minus the same section's chance at the start of a jam, in points of percent. A section counts at a time only if at least 10 of its jams lasted longer than that. (c) The share still going on the three sections of Aluf Sade street from the failing day of [7.6](07-next-bus.md#a-day-when-it-fails), counted with blocks of at least 2 buses.*

<sub>Data: [jam_length](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 9e032a1014a4</sub>

Taken over all sections, a long jam does look more likely to go on. On the typical section, the chance of 30 more minutes is 31% when a jam starts, 56% after it has lasted an hour, and 69% after two hours. But these medians come from different sections. At the start every section counts (2,358), and after two hours only the 162 that have enough long jams. So we compared each section with itself instead (panel b). The chance of 30 more minutes rises by 4 points after a jam has lasted 30 minutes, and by 8 points after an hour (from −4 to 18 on the middle half of the sections). With blocks of 4 buses it rises by 0 and 2 points, and it rises at all on only 57% of the sections. So within a section, a jam's length so far tells little about how long it will go on. Part of the small rise in the first count is that the short jams made of a few slow buses end quickly. A Weibull distribution fitted to each section's lengths says the same. Its shape is 1 when the chance of ending is the same at every minute, and on the typical section it is 0.93 in the first count and 0.90 in the second.

> **Within a section, a jam that has lasted long is only a little more likely to go on; most of the rise over all sections is the mix of sections.** ✓ holds

What does differ is the section. On the middle half of the sections, the share of jams still going after 30 minutes is anywhere from 20% to 48% in the first count, and from 32% to 78% in the second. The three sections of Aluf Sade street show it in full (panel c). On section 3, 82% of its 146 jams last more than 30 minutes and 65% more than an hour. On section 2 it is 42% and 18% of 195 jams. Section 1 has only 21 jams, and 10% of them last 30 minutes.

> **Sections differ in how long their jams last far more than a jam's length so far changes it.** ✓ holds

Afternoon jams last longer than morning ones, at least on busy sections. With blocks of 4 buses, on the 241 sections that have enough jams at both times, 36% of the afternoon jams are still going after an hour, against 25% of the morning ones. After two hours the shares are 18% and 3%. In the first count, on 441 sections, the two are close: 10% and 9% after an hour. So the difference may be partly the noise of small blocks, which cuts long jams more than short ones.

### If there is a jam now, how long until it ends?

A forecast usually sees a jam in the middle, not at its start. So we also asked how long a jam goes on from a moment inside it. Every 10-minute block inside a jam counts as one moment "now", and we measured the time from it to the end of its jam. A long jam has more blocks than a short one, so it counts more often here. That is fair, because a long jam is also more likely to be the one going on when we look.

On the typical section, a jam that is going on now has more than 30 minutes left at 31% of the moments, more than an hour at 11%, and more than two hours at 1%. With blocks of 4 buses it is 52%, 26% and 9%. That is close to how long jams last from their start, above. This is what we expected after finding that a jam's length so far hardly matters: if the chance of ending is the same at every minute, the time left is the same from any moment.

> **From any moment of a jam, the time left is about as long as a jam lasts from its start.** ✓ holds

That same idea gives a shape for the time left: an exponential distribution, the one where each 10 minutes of a jam has the same chance of being its last. We fitted one to each section, and it follows the measured shares closely (panel b). On the typical section the two differ by 2 points at 30 minutes and 1 at an hour, and on 90% of the sections by less than 11 and 13 points. With blocks of 4 buses, a tenth of the sections are further off, up to 20 points at an hour. Those are mostly sections where gaps in the buses cut many jams, so their curve rests on few jams that were seen to end. The exponential has one number, its mean. On the typical section the mean time left is 29 minutes (from 20 to 46 on the middle half of the sections), and 44 minutes with blocks of 4 buses.

> **If there is a jam now, the time left until it ends is close to exponential on each section.** ✓ holds

![Figure 3.7. If there is a jam now, how long until it ends](figures/jam-left.png)

**Figure 3.7.** *If there is a jam now, how long until it ends. Every 10-minute block inside a jam is one moment, and the time left is counted from it to the end of its jam (a jam cut by a gap in the buses counts for as long as it was seen). Each section is measured by itself; lines show the typical (median) section and shaded bands hold the middle half of the sections. (a) The share of the moments with more than so many minutes left, counted with blocks of at least 2 and of at least 4 buses, on the 784 sections with at least 20 jams in the second count. (b) The same share minus that of an exponential distribution fitted to each section (the most likely chance per block of ending, with the cut jams), in points of percent. (c) The share with more time left, by the congestion of the block now, counted with blocks of at least 4 buses, on the sections with at least 20 moments at that congestion.*

<sub>Data: [jam_length](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 9e032a1014a4</sub>

The congestion now matters much more than the time so far (panel c). With blocks of 4 buses, a jam at over 3.5 now has more than 30 minutes left at 66% of the moments, one at 2.5 to 3.5 at 48%, and one at 1.8 to 2.5 at 32%. Those levels come from different sets of sections, so we compared each section with itself. On the 852 sections that have enough moments at both ends, the share with more than 30 minutes left is 25 points higher at over 3.5 than at 1.8 to 2.5 on the typical section (from 12 to 36 on the middle half), and higher on 94% of the sections. With blocks of 4 buses the difference is 26 points, higher on 93% of 225 sections. On Aluf Sade street, a jam on section 3 has more than 30 minutes left at 74% of the moments (55% at 1.8 to 2.5 now and 91% at over 3.5), on section 2 at 43% (27% and 55%), and on section 1 at 21%.

> **The heavier the jam is now, the longer it will go on.** ✓ holds

**What this means for prediction.** How long a jam has lasted so far is not worth much as an input of its own. Within a section the chance that a jam ends is close to the same at every minute, as a model with two states that switch at random assumes. So such a model doesn't need states that remember how long they have lasted (a semi-Markov model). What is worth using is each section's own jam lengths. A jam on section 3 now is very likely still there half an hour later, and on section 1 it almost never is. So a forecast should learn for each section how long its jams last, and from how heavy the jam is now. The formula of 7.6 does this through its weight on the last half hour, fitted per section and per lead, and the filter with two regimes through its chance per minute of leaving a jam. For a plan, all this gives a simple model of a jam that is going on: the time left is exponential, with a mean that depends on the section and on the congestion now. Neither the formula nor the filter tells when a new jam will start, and that was the failure of the day in 7.6: an hour before, the jam on section 2 wasn't there yet.

**What this does not show.** The lengths depend on our levels of 2.5 and 1.8 and on the 10-minute block. The second count shows that the first one is too short, but it keeps only busy sections, and gaps in the buses cut more of its jams: on the typical section 59% of its jams are seen to end, against 99% in the first count. So on quieter sections we don't know the true lengths. A jam here is a slow travel time on one section; we didn't follow a queue as it moves along the road. And we haven't tested in seconds whether a jam's length so far improves the forecast; the measurement here says it would add little.

<!-- Built by analysis/journal.py from source/03-days-differ.template. Change that, not this. -->

# 3. How days differ

Say all we know is the section and the time, as when we plan a trip for next week. The same road at the same hour can be fine on Monday and terrible on Tuesday. How big are these differences, can we see them coming, and once there is a jam, how long does it last?

## 3.1 How different can the same hour be?

We took each section at each half hour of the day, and compared its mean travel time over 54 days. With few buses, days always look a little different from each other, only because one bus was lucky and another wasn't. We know how much buses of the same half hour differ, so we know how much this luck adds, and we take it off. What's left is the road.

![Figure 3.1. How much the same time of day differs from one day to another](figures/same-hour.png)

**Figure 3.1.** *How much the same time of day differs from one day to another. (a) The section whose days are furthest apart in its worst half hour of the day (from the 10th to the 90th percentile of the days), from the stop יוסף לישנסקי/דוד סחרוב to the stop בן גוריון/רבינוביץ. Each dot is the mean travel time of the buses in one half hour of one day. (b) The typical difference between days, in seconds, by the time of day: the standard deviation over the days of a section's mean travel time in that half hour, less what the luck of a few buses adds. The line is the typical (median) section, the shaded band holds the middle half of the sections, and a tenth of the sections are above the dashed line. (c) All the times of day at which a section is jammed on at least one day, by the share of the days on which it is. A jam is a half hour with a congestion over 1.8: the travel time of its buses divided by the section's free-road time. A half hour of a day counts when it has at least 5 buses, and a section's time of day when it has at least 20 such days. There are 3,986 sections.*

<sub>Data: [same_hour](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 10a4b1a3236a</sub>

On most sections, not very. Even in its worst half hour of the day, the typical section differs by 16 seconds between days. But a quarter of the sections differ by more than 40 seconds then, and a tenth by more than 75. The section in (a) is the extreme case. In its worst half hour of the day, its slowest days take at least 15 minutes more than its quickest ones (the 90th percentile of the days against the 10th).

> **At the same time of day, the road differs a lot from one day to the next on some sections, and little on most.** ✓ holds

**What this means.** For a trip planned days ahead, most of the risk from the road sits on a small part of the sections. A plan has to know which ones.

## 3.2 Does the hour tell us when there will be a jam?

Seldom. Take all the times of day at which a section is ever jammed. On 74% of them it's jammed on fewer than one day in five, and on only 3% of them on more than four days in five ([panel c](#31-how-different-can-the-same-hour-be) above).

> **The hour seldom tells us for sure that there will be a jam.** ✓ holds

It works the other way round too. Say we see a section with a congestion over 2.5. On the typical section, the same time on other days is jammed on 55% of them, and on a quarter of the sections on fewer than 34%.

**What this means.** A plan made in advance can't say "there's a jam at 8:00". It can only say how likely one is, section by section. And when we learn from past days, we have to look for days that were as congested as today, not for the same hour ([2.2](02-one-section.md#which-half-hours-of-different-days-can-we-compare)).

## 3.3 Is it the day of the week?

If it were, two Sundays would be more alike than a Sunday and a Tuesday, at the same time of day. They are, but barely. On the typical section, two days with the same weekday differ by 10.3 seconds, and two days with different ones by 10.5.

> **The day of the week tells us almost nothing.** ✓ holds

We only have 9 to 12 of each weekday, and no Fridays or Saturdays, so this could still change.

## 3.4 If there's a jam now, how long does it last?

We took every half hour with a congestion over 2.5, and looked at the same section later that day.

![Figure 3.2. How often a section is still jammed some hours after a jam](figures/how-long.png)

**Figure 3.2.** *How often a section is still jammed some hours after a jam. Each section is measured by itself; lines show the typical (median) section, and shaded bands hold the middle half of the sections. Still jammed means a congestion over 1.8 in that later half hour. (a) After a congestion over 2.5, on the 651 sections that can be measured at all four times, and after 1.8 to 2.5, on 1,449 sections. The dotted lines show how often the same sections are over 1.8 at any time of the day. (b) After a congestion over 2.5 that was seen in the morning or in the afternoon, on the sections seen in both: 93 after half an hour, and 87 after four hours. A level counts for a section when it has at least 20 half hours at it, on at least 10 days.*

<sub>Data: [later](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code d09cad73c4ab</sub>

Half an hour later it's still jammed in 69% of the cases on the typical section, after an hour in 49%, and after two hours in 26%. After four hours it's 6%. That's less than at any random time (15%), probably because four hours after a rush hour is usually a quiet time.

> **A heavy jam is often still there an hour later, and mostly gone after four.** ✓ holds

Here the time of day does matter. On the 95 sections that have heavy jams both in the morning and in the afternoon, the morning one is still there an hour later in 49% of the cases and the afternoon one in 61%. After two hours it's 22% and 41%.

> **A jam in the afternoon lasts longer than an equally heavy one in the morning.** ✓ holds

**What this means.** How congested the road is now is worth knowing for a bus in the next hour or two. To say how the road changes from now on, we also need the time of day: the morning rush ends sooner than the afternoon one.

**What this does not show.** We count a half hour as jammed by its mean congestion, and a road that hovers around 1.8 goes in and out of that.

## 3.5 What happened to the pairs of buses?

An earlier version of this chapter measured how days differ with pairs of buses: how much slower than usual each of two buses was, multiplied, and averaged over many pairs. You asked whether that's just another kind of mean, and why it would be better than looking at many more buses over many days, at the same level of congestion.

It wasn't better. It did one thing right: the luck of single buses cancels out. But the same can be done by subtracting what that luck adds, as in 3.1. And it compared each day with the usual time at that hour, which mixes days when the road was clear with days when it was jammed. So chapters 3, 4 and 7 now put together all the buses of a section at the same congestion, over all days, and look at the whole distribution.

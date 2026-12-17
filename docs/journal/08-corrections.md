<!-- Built by analysis/journal.py from source/08-corrections.template. Change that, not this. -->

# 8. Corrections

Things we said earlier that turned out to be wrong.

| Date | What we said | What's true | What went wrong |
|---|---|---|---|
| 18 Dec 2026 | Lines on the same section differ by a few percent | At the same half hour of the day they differ more, and a line can be slow at one hour and quick at another ([2.3](02-one-section.md#23-are-some-lines-slower-than-others)) | We averaged each line over the whole day, so that its hours cancelled out |
| 18 Dec 2026 | Every stop time is the moment of the report around it | A bus first seen standing at a stop arrived earlier; we now work that out ([1.2](01-data.md#buses-seen-standing-at-a-stop)) | Taking the report at the stop made the section before it 8.7 seconds slower on the typical section |
| 17 Dec 2026 | On one section, 63% of the variance is how buses differ, and the road explains the rest | On the typical section, in seconds, it's 59%, and sections differ a lot: from under 34% on a quarter of them to over 80% on another quarter ([2.5](02-one-section.md#25-how-much-would-it-help-to-know-the-road)) | We averaged over all sections, which hides how they differ and weighs some far more than others. And we measured in logs, which assumes that buses differ by a fixed percentage. They don't |
| 18 Dec 2026 | On the same section, knowing the road today helps much more in its usually jammed half hours | We now ask it differently. At the same level of congestion, buses on the same road still differ by 25 to 30 seconds on the typical section, several times more than half hours, hours or lines do. Knowing the level of the half hour removes 7% of the variance on the typical section ([2.5](02-one-section.md#buses-at-the-same-level-of-congestion)) | We compared buses at the same half hour of the day, which mixes days with a clear road and days with a jam. So the measure was mostly how much the days differ in a section's jammed hours, and it hid how much the buses differ |
| 18 Dec 2026 | Two lognormals describe the travel times about as well as anything, at every level of congestion. In a heavy jam, over 1.8% of the buses beat a single lognormal's limit for the fastest 1% | With each hour of the day taken by itself, as you asked, that holds except in the hours that are usually heavily jammed, and the early buses in a jam are 1.6% to 2.4% ([2.4](02-one-section.md#are-the-fast-and-the-slow-end-right)) | Not an error, a different question. Before, we took together the half hours with the same congestion on their day. An hour that is usually heavily jammed mixes days that are less jammed, which is more than two lognormals can follow, and which makes a single lognormal wider |
| 18 Dec 2026 | (in a reply, not in the journal) Taking one hour of the day at a time makes two groups of buses much rarer | It doesn't. With as many buses both ways, two groups are about as common as before ([2.4](02-one-section.md#does-taking-one-hour-at-a-time-get-rid-of-the-two-peaks)) | One hour has fewer buses than all half hours at one level of congestion, and with fewer buses a second group is harder to see |
| 18 Dec 2026 | The half hours of a section at the same level of congestion differ by about 8 seconds | Some of that is chance, and some is that a half hour's own buses set its level. Set by other buses, and with chance taken out, they differ by 7 to 9 seconds ([2.5](02-one-section.md#buses-at-the-same-level-of-congestion)) | (In a reply.) We took the standard deviation of averages of a few buses, which chance alone makes several seconds wide |
| 17 Dec 2026 | Knowing the road today helps much more where the usual congestion is high | Replaced, see the row of 18 December above | Before, clear and jammed half hours came from different sections, so the difference could have been between the sections |
| 17 Dec 2026 | Nine out of ten stop times are less than about 20 seconds off | That's only for buses that were moving. For 24% of them, which reported while standing at the stop, our time is too late by an unknown amount ([1.2](01-data.md#12-how-far-off-are-these-times)) | Our test leaves out standing buses, and we forgot to say so |
| 17 Dec 2026 | Travel times follow a lognormal distribution quite closely | Two lognormals fit clearly better, and one is wrong about early buses in a jam ([2.4](02-one-section.md#24-what-distribution-do-travel-times-follow)) | We compared all the others with the lognormal, so it couldn't look bad. And we only checked the slow end, on average over all sections |
| 17 Dec 2026 | 7% to 21% of the sections have two clear groups of buses | It's at least 34% ([2.7](02-one-section.md#27-why-are-there-two-groups-of-buses)) | We had picked a limit for "clear" ourselves, and it was far too strict |
| 17 Dec 2026 | Lines on the same section don't differ more than by chance | They do ([2.3](02-one-section.md#23-are-some-lines-slower-than-others)) | We only looked at one day, and a line has too few buses in a day |
| 17 Dec 2026 | Buses look different mostly because our stop times are off | Our errors make them look more alike, if anything ([2.6](02-one-section.md#26-are-we-just-seeing-our-own-timing-errors)) | We assumed this and never measured it |
| 17 Dec 2026 | In a jam, buses differ less from each other, as a percentage | They differ about as much as on a clear road ([7.3](07-next-bus.md#73-are-buses-less-predictable-in-traffic)) | We cut off very long times, and in a jam those are real. We now cut much later |
| 17 Dec 2026 | Two buses on a section differ by about 20% | It's about 30% | The 20% was for three sections in a row |
| 17 Dec 2026 | Roads less than 300 m apart that share no line have a correlation of 0.28 | It's lower ([chapter 6](06-roads-that-meet.md)) | Some of them were partly the same road |
| 17 Dec 2026 | Every pair with a curve that gets steeper looks like a queue | Only if it really goes up at the end ([5.1](05-queues.md#51-are-there-places-where-a-jam-backs-up)) | Some curves went down, only less and less steeply |
| 17 Dec 2026 | The larger the delay, the smaller the part that reaches the next section | It's always about the same part ([4.6](04-neighbours.md#46-twice-as-slow-here-twice-as-slow-there)) | We compared buses with an average that they were part of themselves |
| 17 Dec 2026 | Mixing up the days shows that our method has a flaw | It doesn't. We now check the method on simulated data ([4.2](04-neighbours.md#42-are-neighbours-slow-together)) | Mixing up the days creates a small negative correlation by itself |
| 16 Dec 2026 | Aluf Sade Street has two kinds of buses in the afternoon | It's one road that jams and clears ([2.2](02-one-section.md#does-a-road-stay-the-same-for-a-while)) | We put four hours into one histogram |

## What cutting off long times did

A wrong record can give a bus a far too long time, and a few of those would ruin an average. So we cut times at some multiple of the section's median. At first that was 4 times, and it turned out to cut real jams. Now it's 15 times.

![The same measurements with both limits.](figures/cap.png)

*The same measurements with both limits.*

<sub>Data: [neighbours](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 151e9b1adc43 · [neighbours_cap4](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 151e9b1adc43 · [bends](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code da0af6b5b80f · [bends_cap4](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code da0af6b5b80f</sub>

On jammed roads, days typically differ by 31%, and with the old limit we got 28%. The correlation between neighbours there is 0.56, and was 0.56. We find 142 pairs that look like a queue, and found 165.

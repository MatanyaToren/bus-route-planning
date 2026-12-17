<!-- Built by analysis/journal.py from source/08-corrections.template. Change that, not this. -->

# 8. Corrections

Things we said earlier that turned out to be wrong.

| Date | What we said | What's true | What went wrong |
|---|---|---|---|
| 17 Dec 2026 | 7% to 21% of the sections have two clear groups of buses | It's 8% to 21% ([2.4](02-one-section.md#24-what-distribution-do-travel-times-follow)) | The search for the best two lognormals sometimes stopped too early, so now it starts from more places. The choice of the lognormal didn't change |
| 17 Dec 2026 | Lines on the same section don't differ more than by chance | They do, by a few percent ([2.3](02-one-section.md#23-are-some-lines-slower-than-others)) | We only looked at one day, and a line has too few buses in a day |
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

*(Figure to come: the measurement neighbours_cap4, bends_cap4 has not run yet.)*

On jammed roads, days typically differ by 31%, and with the old limit we got ⚠ MISSING. The correlation between neighbours there is 0.56, and was ⚠ MISSING. We find 142 pairs that look like a queue, and found ⚠ MISSING.

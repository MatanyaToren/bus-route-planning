<!-- Built by analysis/journal.py from source/01-data.template. Change that, not this. -->

# 1. The data

## 1.1 How do we know when a bus was at a stop?

We don't, exactly. Buses report where they are about once a minute, not when they reach a stop. So we take the report just before the stop and the one just after it, and assume the bus drove at a steady speed in between. If it was already standing at the stop when it reported, we take the time of that report, which can be too late ([2.7](02-one-section.md#is-it-our-own-stop-times)). That gives us a time for 88% of the planned stops.

![Figure 1.1. One ride](figures/ride.png)

**Figure 1.1.** *One ride. Blue dots are the reports, red diamonds are the stop times we worked out. On the right, five of the stops up close.*

<sub>Data: [foundations](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 7922d0830266</sub>

## 1.2 How far off are these times?

To find out, we play a trick. We hide one report, work out from its two neighbours when the bus should have been there, and compare that with the real time.

![Figure 1.2. Left: how much time there was between the two neighbours](figures/hidden.png)

**Figure 1.2.** *Left: how much time there was between the two neighbours. Right: how far off we were.*

<sub>Data: [foundations](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 7922d0830266</sub>

Around a real stop, the two reports are about a minute apart. In that case (45–75 s) we are off by less than 7 seconds half of the time, and by less than 21 seconds nine times out of ten.

> **For a bus that drives past, nine out of ten stop times are less than about 20 seconds off.** ✓ holds

This only tells us about buses that were moving, because only then does a report give the exact time at a place.

### Buses seen standing at a stop

Often the first report at a stop finds the bus already standing there. Then all we know is that it arrived somewhere between that report and the one before, which can be a minute earlier. Until 18 December we took the time of the report at the stop. That's too late whenever the bus had already been waiting, and it moves the waiting from the next section into this one.

Now we assume that the bus kept the speed it had between the two reports before, and then braked to a stop at 1.2 m/s². We do this only when the bus reports a speed of 0 at the stop. A bus that is still rolling when it's seen there has just arrived, and we keep the time of that report. We also never put the arrival later than the report at the stop.

No bus reports often enough to show the real arrival, so we can't test this the way we tested moving buses. But there's something a right time has to do. On the same section, in the same half hour of the same day, a bus that happens to be seen standing at the stop at the end of the section shouldn't take longer to get there than the others. Waiting at that stop belongs to the next section, which counts from arrival to arrival. We compared the two kinds of bus on each section by itself, over 7 days.

![Figure 1.3. Each section counts once: how many seconds longer its buses take when they're first seen at the stop at its end than its other buses, in the same half hour and day](figures/arrivals.png)

**Figure 1.3.** *Each section counts once: how many seconds longer its buses take when they're first seen at the stop at its end than its other buses, in the same half hour and day. Left: this section. Right: the next one, which now includes the waiting.*

<sub>Data: [arrivals](README.md#where-the-numbers-come-from): 7 days, 1 December to 16 December 2026, code 376e209d7b51</sub>

With the old times, the buses seen at the stop took 8.7 seconds longer on the typical section. With the new ones it's 1.0 seconds. The next section now takes 13 seconds longer for them, which is about how long they waited. That's what we'd expect: a bus that is caught standing at a stop is often one that stands there a long time.

> **Buses first seen standing at a stop no longer look slower on the section before it.** ✓ holds

The new times are still not exact. On a quarter of the sections the difference is under -4 seconds, and on another quarter over 5. A typical section's own error is about 3 seconds, so part of that spread is real. Where a bus drove fast and then met a queue before the stop, the new time is too early.

All the results in this journal were made again with the new times on 18 December. Where that changed a conclusion, it's in the [corrections](08-corrections.md).

## 1.3 Which days did we use?

We used 38 days, Sunday to Thursday, from 6:00 to 23:00. Together they have 41 million cases of a bus driving a section.

We collected 7 more days and dropped them. One is in Hanukkah, when traffic is different. The others had hours with a lot of data missing, and that would make some hours and days look different when they aren't. We dropped a day if, for any three hours, more than 15% of the usual rides or stop times were missing.

| Day we dropped | Rides in its worst three hours | Stop times in its worst three hours |
|---|--:|--:|
| Tue 27 Oct 2026 | 66% of the usual | 100% of the usual |
| Wed 28 Oct 2026 | 97% of the usual | 76% of the usual |
| Wed 18 Nov 2026 | 78% of the usual | 45% of the usual |
| Thu 19 Nov 2026 | 0% of the usual | 2% of the usual |
| Mon 23 Nov 2026 | 98% of the usual | 84% of the usual |
| Sun 29 Nov 2026 | 76% of the usual | 67% of the usual |
| Thu 10 Dec 2026 (Hanukkah) | – | – |

![Figure 1.4. Rides and timed stops on each day](figures/days.png)

**Figure 1.4.** *Rides and timed stops on each day. We dropped the grey ones.*

<sub>Data: [foundations](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 7922d0830266</sub>

![Figure 1.5. The same, by hour, for the days we kept](figures/timed-by-hour.png)

**Figure 1.5.** *The same, by hour, for the days we kept. The band covers 80% of the days.*

<sub>Data: [foundations](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 7922d0830266</sub>

Keep in mind that this is all autumn and early winter, with no Fridays, Saturdays or school holidays. All the days are listed in the [appendix](10-days.md).

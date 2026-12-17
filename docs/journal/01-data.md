<!-- Built by analysis/journal.py from source/01-data.template. Change that, not this. -->

# 1. The data

## 1.1 How do we know when a bus was at a stop?

We don't, exactly. Buses report where they are about once a minute, not when they reach a stop. So we take the report just before the stop and the one just after it, and assume the bus drove at a steady speed in between. If it was already standing at the stop when it reported, we take the time of that report, which can be too late ([2.7](02-one-section.md#is-it-our-own-stop-times)). That gives us a time for 88% of the planned stops.

![One ride](figures/ride.png)

*One ride. Blue dots are the reports, red diamonds are the stop times we worked out. On the right, five of the stops up close.*

<sub>Data: [foundations](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 7922d0830266</sub>

## 1.2 How far off are these times?

To find out, we play a trick. We hide one report, work out from its two neighbours when the bus should have been there, and compare that with the real time.

![Left: how much time there was between the two neighbours](figures/hidden.png)

*Left: how much time there was between the two neighbours. Right: how far off we were.*

<sub>Data: [foundations](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 7922d0830266</sub>

Around a real stop, the two reports are about a minute apart. In that case (45–75 s) we are off by less than 7 seconds half of the time, and by less than 21 seconds nine times out of ten.

> **For a bus that drives past, nine out of ten stop times are less than about 20 seconds off.** ✓ holds

This only tells us about buses that were moving, because only then does a report give the exact time at a place. In 41% of the cases the bus reported while standing at the stop. Then we only know that it arrived before that, up to a minute earlier, and our time is too late. We can't say yet by how much.

That's not nothing, since a section only takes about 80 seconds to drive. We come back to this in [2.6](02-one-section.md#26-are-we-just-seeing-our-own-timing-errors).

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

![Rides and timed stops on each day](figures/days.png)

*Rides and timed stops on each day. We dropped the grey ones.*

<sub>Data: [foundations](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 7922d0830266</sub>

![The same, by hour, for the days we kept](figures/timed-by-hour.png)

*The same, by hour, for the days we kept. The band covers 80% of the days.*

<sub>Data: [foundations](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 7922d0830266</sub>

Keep in mind that this is all autumn and early winter, with no Fridays, Saturdays or school holidays. All the days are listed in the [appendix](10-days.md).

<!-- Built by analysis/journal.py from source/01-data.template. Change that, not this. -->

# 1. The data

## 1.1 How do we know when a bus was at a stop?

We don't, exactly. Buses report where they are about once a minute, not when they reach a stop. So we take the report just before the stop and the one just after it, and assume the bus drove at a steady speed in between. That gives us a time for 88% of the planned stops.

![One ride](figures/ride.png)

*One ride. Blue dots are the reports, red diamonds are the stop times we worked out. On the right, five of the stops up close.*

<sub>Data: [foundations](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 7922d0830266</sub>

## 1.2 How far off are these times?

To find out, we play a trick. We hide one report, work out from its two neighbours when the bus should have been there, and compare that with the real time.

![Left: how much time there was between the two neighbours](figures/hidden.png)

*Left: how much time there was between the two neighbours. Right: how far off we were.*

<sub>Data: [foundations](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 7922d0830266</sub>

Around a real stop, the two reports are about a minute apart. In that case (45–75 s) we are off by less than 7 seconds half of the time, and by less than 21 seconds nine times out of ten.

> **Nine out of ten stop times are less than about 20 seconds off.** ✓ holds

That's not nothing, since a section only takes about 80 seconds to drive. We come back to this in [2.6](02-one-section.md#26-are-we-just-seeing-our-own-timing-errors).

## 1.3 Which days did we use?

Some days have hours with a lot of data missing. We dropped those days completely, because they would make some hours and days look different when they aren't.

![Rides and timed stops on each day](figures/days.png)

*Rides and timed stops on each day. We dropped the grey ones.*

<sub>Data: [foundations](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 7922d0830266</sub>

![The same, by hour, for the days we kept](figures/timed-by-hour.png)

*The same, by hour, for the days we kept. The band covers 80% of the days.*

<sub>Data: [foundations](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 7922d0830266</sub>

We kept 38 days and dropped 7. The [list of days](README.md#the-days) says why.

Keep in mind that this is all autumn and early winter, with no Fridays, Saturdays or school holidays.

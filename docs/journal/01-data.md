<!-- Built by analysis/journal.py from source/01-data.template. Change that, not this. -->

# 1. The data

## 1.1 From reports to stop times

Buses report their place about once a minute (61 s). The time at a stop is read off between the reports before and after it. 88% of the planned stops get a time.

![One ride](figures/ride.png)

*One ride. Blue: reports. Red: stops.*

<sub>Data: [foundations](README.md#results): 38 days, 11 October to 16 December 2026, code bac5219e2e70</sub>

## 1.2 How exact is a stop time?

**Method.** Hide a report whose time we know and estimate it from the two around it.

![Error of the estimate](figures/hidden.png)

*Error of the estimate. Real stops lie between reports about a minute apart.*

<sub>Data: [foundations](README.md#results): 38 days, 11 October to 16 December 2026, code bac5219e2e70</sub>

**Result.** Half of the errors are under 7 s with reports 45–75 s apart, and under 14 s with 105–150 s.

> **A stop time is known to within 10–20 seconds.** ✓ holds

**Limits.** A section takes about 80 s, so this is not small. Its effect is measured in [2.6](02-one-section.md#26-is-luck-only-our-timing-error).

## 1.3 Which days are usable?

![Rides and timed stops by day](figures/days.png)

*Rides and timed stops by day. Grey: left out.*

<sub>Data: [foundations](README.md#results): 38 days, 11 October to 16 December 2026, code bac5219e2e70</sub>

![The same by hour.](figures/timed-by-hour.png)

*The same by hour.*

<sub>Data: [foundations](README.md#results): 38 days, 11 October to 16 December 2026, code bac5219e2e70</sub>

38 days are used, 7 are left out ([list and reasons](README.md#the-days)).

**Limits.** Autumn and early winter only; no Fridays, Saturdays, or school holidays.

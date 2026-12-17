<!-- Built by analysis/journal.py from source/03-days-differ.template. Change that, not this. -->

# 3. How days differ

## 3.1 Is the difference real, or are there too few buses?

![The departure belongs to the road, luck to one bus.](figures/departure-drawing.png)

*The departure belongs to the road, luck to one bus.*

<sub>Illustration, no data.</sub>

**Method.** Averages of few buses move by luck. Products of two *different* buses do not: take them within a day, and subtract those between days.

![Two buses of one day share the day, not their luck.](figures/pairs-drawing.png)

*Two buses of one day share the day, not their luck.*

<sub>Illustration, no data.</sub>

![The same places with buses thrown away at random.](figures/scarcity.png)

*The same places with buses thrown away at random.*

<sub>Data: [neighbours](README.md#results): 38 days, 11 October to 16 December 2026, code 151e9b1adc43</sub>

**Result.** From 13 buses per half hour down to 3, the plain size grows from 0.16 to 0.24. Ours stays at 0.125 and 0.126.

> **Days really differ; it is not an effect of few buses.** ✓ holds

## 3.2 What does the size depend on?

![Size of a departure, by hour and by usual congestion.](figures/departure-size.png)

*Size of a departure, by hour and by usual congestion.*

<sub>Data: [neighbours](README.md#results): 38 days, 11 October to 16 December 2026, code 151e9b1adc43</sub>

**Result.** 0.05 at 06:00, 0.15 at 08:00, 0.16 at 16:00. From 0.06 on clear roads to 0.27 on jammed ones.

> **The more congested a place usually is, the more its days differ.** ✓ holds

> **At equal congestion, the hour hardly changes how much days differ (07–19).** ✓ holds

## 3.3 Does the day of the week explain it?

**Method.** Compare buses on two days of the same name with buses on any two days.

**Result.** It accounts for 5% ±2 points of the variance.

> **The day of the week explains little.** ✓ holds

**Limits.** Seven or eight of each weekday.

## 3.4 How long does a departure last?

![Correlation of a departure with itself, later that day.](figures/lasting.png)

*Correlation of a departure with itself, later that day.*

<sub>Data: [neighbours](README.md#results): 38 days, 11 October to 16 December 2026, code 151e9b1adc43</sub>

**Result.** 0.54 after half an hour, 0.37 after one, 0.24 after two, 0.14 after four.

> **A departure fades within hours, and no slower at congested places.** ✓ holds

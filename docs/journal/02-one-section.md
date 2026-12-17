<!-- Built by analysis/journal.py from source/02-one-section.template. Change that, not this. -->

# 2. One bus on one section

## 2.1 The unit

![A section is shared by all lines that drive it.](figures/section-drawing.png)

*A section is shared by all lines that drive it.*

<sub>Illustration, no data.</sub>

![Lines per section.](figures/shared.png)

*Lines per section.*

<sub>Data: [foundations](README.md#results): 38 days, 11 October to 16 December 2026, code bac5219e2e70</sub>

**Result.** 64% of the sections have two lines or more, and carry 91% of the passages.

> **Most sections, and nearly all bus passages, are shared by several lines.** ✓ holds

## 2.2 How does travel time change with the hour and congestion?

**Method.** Congestion at a moment is judged by the *other* buses of the same half hour.

*(Figure to come: the measurement one_section has not run yet.)*

*(Figure to come: the measurement one_section has not run yet.)*

*(Figure to come: the measurement one_section has not run yet.)*

**Result.** The middle bus differs by ⚠ MISSING between the best and the worst hour, but by at most ⚠ MISSING between parts of the day at equal congestion.

> **From 07 to 19 the hour matters little once congestion at that moment is known.** ? NOT CHECKED

> **The relative spread is constant up to a congestion of 1.8 and grows beyond it.** ? NOT CHECKED

**Limits.** The state is known with some error, which can create part of what is left for the hour.

### When and where is it congested?

![Share of the bus traffic at each level of congestion.](figures/congestion.png)

*Share of the bus traffic at each level of congestion.*

<sub>Data: [foundations](README.md#results): 38 days, 11 October to 16 December 2026, code bac5219e2e70</sub>

![Usual congestion at three times.](figures/map.png)

*Usual congestion at three times.*

<sub>Data: [foundations](README.md#results): 38 days, 11 October to 16 December 2026, code bac5219e2e70</sub>

### Is there a period in which the state is constant?

![Difference between two buses, by the time between them.](figures/by-gap.png)

*Difference between two buses, by the time between them.*

<sub>Data: [foundations](README.md#results): 38 days, 11 October to 16 December 2026, code bac5219e2e70</sub>

![One stretch on one day](figures/one-day.png)

*One stretch on one day. From 15:00 to 19:00 its histogram has two peaks, but in time order it is one road that jams and clears.*

<sub>Data: [foundations](README.md#results): 38 days, 11 October to 16 December 2026, code bac5219e2e70</sub>

**Result.** No. Two buses differ by 0.17 when under 5 minutes apart and by 0.26 at 1.5–2 hours, with no step between.

## 2.3 Does the line matter?

**Method.** Each line's offset from all buses of the same half hour, on two halves of the days. Chance does not return.

*(Figure to come: the measurement one_section has not run yet.)*

**Result.** Offsets return (correlation ⚠ MISSING). Typical size ⚠ MISSING; nine in ten are between ⚠ MISSING and +⚠ MISSING. They make up ⚠ MISSING of the variance between single buses.

> **A line has a small, lasting offset of its own on a section.** ? NOT CHECKED

**Limits.** The cause is unknown: bus size, boarding, or how the line reports.

## 2.4 Which family of distributions?

**Method.** 700 busy sections, split by congestion. Each family is fitted on every other day and judged on the days between: by its score per bus, and by how many buses exceed its 95% and 99% limits. On made-up data the method finds the true family.

*(Figure to come: families must be run again.)*

![Score against the lognormal](figures/families.png)

*Score against the lognormal. Right is better. "No family" is the best one can hope for.*

<sub>Data: [families](README.md#results): 38 days, 11 October to 16 December 2026, code eaae4a15090c</sub>

**Result.** The lognormal's limits hold: 4.1 to 4.6% of the buses exceed the 95% limit, and 0.8 to 1.2% the 99% limit. For the normal, 2.4 to 3.1% exceed the 99% limit. Having no family at all gains only 0.02 to 0.03 per bus.

> **Travel time on a section is close to lognormal in every state of congestion.** ✓ holds

> **The normal distribution understates the risk.** ✓ holds

> **A mixture of two lognormals is slightly better.** ✓ holds

### Its parameters, and how they change with congestion

Two parameters: the middle time, and the spread of the log.

![By congestion](figures/family-parameters.png)

*By congestion. Band: half of the sections. Right: buses beyond the lognormal's 95% (full) and 99% (dashed) limits.*

<sub>Data: [families](README.md#results): 38 days, 11 October to 16 December 2026, code eaae4a15090c</sub>

**Result.** From clear to jammed, the spread goes from 0.30 to 0.40 and the skew of the log from +0.02 to -0.31. Over three sections the spread stays at 0.21 to 0.23.

> **In a jam the spread is larger, and leans to the quick side.** ✓ holds

**Limits.** Busy sections only. Events rarer than 1 in 100 are not tested. On ⚠ MISSING of the sections (by state) two groups of buses are plain to see; the cause is unknown, perhaps a traffic light.

## 2.5 What part of the uncertainty does the road's condition explain?

**Method.** Compare pairs of buses with more and more in common: the section, the half hour, the day, and five minutes. Each step removes the part of the variance that it explains. The rest is the single bus.

*(Figure to come: the measurement one_section has not run yet.)*

| Share of the variance | 1 section | 3 sections | 8 sections |
|---|---|---|---|
| Usual pattern of the day | ⚠ MISSING | ⚠ MISSING | ⚠ MISSING |
| How that day differs | ⚠ MISSING | ⚠ MISSING | ⚠ MISSING |
| Changes within the half hour | ⚠ MISSING | ⚠ MISSING | ⚠ MISSING |
| **Condition, together** | **⚠ MISSING** | **⚠ MISSING** | **⚠ MISSING** |
| The single bus | ⚠ MISSING | ⚠ MISSING | ⚠ MISSING |

With place and half hour known, the condition of the day explains ⚠ MISSING of the rest on usually clear sections and ⚠ MISSING on usually jammed ones (⚠ MISSING over 8 sections).

> **The road's condition explains over a third of the variance on one section, and more on longer stretches.** ? NOT CHECKED

> **Today's condition explains most of the remaining uncertainty on congested roads, and almost none on clear ones.** ? NOT CHECKED

**Also.** Luck averages out slowly: its spread is ⚠ MISSING on one section and ⚠ MISSING over 8, not the ⚠ MISSING of independent sections. Adding sections as independent would understate the risk.

**Limits.** This is the condition known exactly. A forecast knows it only from earlier buses ([chapter 7](07-next-bus.md)).

## 2.6 Is luck only our timing error?

**Method.** Noise in stop times would push the luck of two sections that share a stop in *opposite* directions. Blur would push it in the *same* direction.

*(Figure to come: the measurement one_section has not run yet.)*

**Result.** With reports under 25 s apart, luck on the next section goes with this one as much as luck on the section after it (⚠ MISSING and ⚠ MISSING s²). With the usual ⚠ MISSING s it does so more (⚠ MISSING and ⚠ MISSING).

> **Reading times off between reports blurs neighbouring sections into each other; it adds no noise.** ? NOT CHECKED

So luck is real. On one section it is about ⚠ MISSING larger in variance than measured; over three or more the blur hardly matters.

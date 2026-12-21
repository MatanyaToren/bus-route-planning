<!-- Built by analysis/journal.py from source/05-queues.template. Change that, not this. -->

# 5. Queues

## 5.1 Are there places where a jam backs up?

Think of a queue in front of a traffic light. As long as it's short, only the section with the light is slow. Once it reaches back past the stop, the section behind gets slow too.

![Figure 5.1. A drawing, not data, of what a queue does to the travel times of two sections in a row](figures/queue-drawing.png)

**Figure 5.1.** *A drawing, not data, of what a queue does to the travel times of two sections in a row. (a) Squares are cars waiting in a queue, whose front (dark) is at the end of the section ahead; circles are bus stops, and the buses drive to the right. A *short queue* fits in the section ahead, so the section behind stays free. A *long queue* reaches back into the section behind, and from then on both slow down together. (b) The time on the section behind against the time on the section ahead, each divided by its free-road time, the time it takes on a clear road. *With a queue*, the section behind does not slow down at first, and then it does: the curve starts flat and then turns up, a change of slope. *Without a queue*, the two slow down together, along a straight line.*

<sub>Illustration, no data.</sub>

So for every two sections in a row we drew the time on one against the time on the other, and looked for a curve that starts flat and then goes up. We only count clear cases. The bend has to be more than three standard errors, and the rise at the end has to be steeper than 0.3. Some pairs will pass by chance, and to know how many, we did the same on simulated data without any bends.

![Figure 5.2. How many pairs of sections show the trace drawn in (b) of the drawing above, against how many chance alone would give](figures/bends-count.png)

**Figure 5.2.** *How many pairs of sections show the trace drawn in (b) of the drawing above, against how many chance alone would give. In each pair, the first section is where a queue might start, and the second is where it would back up to. The rows say where the second section is: right *behind* the first, right *ahead* of it (the wrong way for a queue), or *over 8 km away* (8 to 16 km in a straight line, with no line connecting them), where no queue can reach. A pair looks like a queue when its slope grows by more than three standard errors (from leaving out one day at a time) between the 10th and the 90th percentile of the first section's half hours, and when the slope at the 90th percentile is over 0.3. *Found in the data* counts such pairs; *by chance (simulated)* counts them in made-up data in which the second section follows the first along a straight line, with the real scatter of whole days around it. A pair is tested when it has at least 120 half hours with at least 4 buses on the first section, on at least 15 days; the number of pairs tested is under each row's name. The counts, found and by chance, are from top to bottom: 93 and 11; 46 and 24; 2 and 6.*

<sub>Data: [bends](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 9b7ea3768ad7</sub>

We found 93 pairs where the section behind acts like this, out of 5,502. By chance we'd get 11. They are in 76 different places.

Two things about that comparison. The simulated pairs follow a straight line, so passing it shows that the curve bends, and not that a queue bends it. And for roads far apart the simulation expects 6 such pairs where we find 2, so it doesn't match real roads exactly. With numbers this small that may be chance.

![Figure 5.3. The six pairs of sections that look most clearly like a queue, one in each panel, with no section in two panels](figures/queue-examples.png)

**Figure 5.3.** *The six pairs of sections that look most clearly like a queue, one in each panel, with no section in two panels. They have the largest change of slope against its standard error, among pairs whose slope changes the same way with every day left out, ends over 0.3, and whose section ahead takes over 1.6 times its free-road time in its slowest tenth of half hours. Across is the time on the section ahead, and up the time on the section behind, both divided by the section's free-road time, the time of its quickest half hours. The title names three stops: where the section behind starts, the stop between the two sections, and where the section ahead ends. *Pairs of buses*: two different buses in the same half hour of the same day, one on each section; the shade shows how many such pairs fall in each small square (on a square-root scale), with every half hour counting the same. *Fitted curve*: a parabola through the true travel times of the half hours, fitted from products of different buses so that the scatter of single buses cannot bend it, and drawn from the 10th to the 90th percentile of the half hours on the section ahead. *Averages of half hours*: the half hours sorted by how slow the section ahead was, in nine groups from the quickest fifth to the slowest 2%; each dot is the mean time of one group on both sections, measured with other buses than those that sorted it. The slope of the fitted curve where the section ahead is clear (its 10th percentile) and where it is slow (its 90th percentile): (a) +0.09 to +2.51, (b) -0.24 to +0.44, (c) -0.21 to +1.57, (d) +0.11 to +1.77, (e) +0.20 to +2.72, (f) +0.14 to +0.99.*

<sub>Data: [bends](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 9b7ea3768ad7</sub>

> **In dozens of pairs, the section behind is fine until the one ahead gets really slow, and then it gets slow too, as if a queue backed up into it.** ✓ holds

If these really are queues, it should happen behind a slow section and not in front of it. That's mostly so: the other way round we found 46 (by chance 24), and for roads far apart 2 (by chance 6).

> **It happens mostly behind the slow section, less in front of it, and not between roads far apart.** ✓ holds

## 5.2 Is it always the same places?

We split the days in two and searched each half on its own. Counting both halves we found 172 pairs, and 88 of them also showed up in the other half. If you pick any pair at all, the chance is only 4%. So yes, it's something about the place.

> **It keeps happening at the same places.** ✓ holds

## 5.3 Or is it just the rush hour?

There's a simpler explanation. Maybe both sections get slow in the rush hour, each for its own reasons, and the one behind only at the very peak. That would give the same curve without any queue.

We can check this by comparing days at the same time of day. Take 8:00 to 8:30. On some days the section ahead is jammed then, and on others it's only slow. If it's just the rush hour, the section behind should take the same time on both kinds of days. If a queue backs up, it should take longer on the days when the one ahead is jammed.

We did this for every half hour of the day, and counted each one by how many days of both kinds it has. *Clear* means that the section ahead has a congestion under 1.25, *slow* from there to 1.8, and *jammed* above that. We picked the places on half of the days and measured them on the other half, so they can't look like queues just because we chose them for it.

![Figure 5.4. How slow a section is when the one ahead of it is clear, slow or jammed, at the same time of day](figures/queues-same-hour.png)

**Figure 5.4.** *How slow a section is when the one ahead of it is clear, slow or jammed, at the same time of day. (a) One place: the section from the stop יצחק שדה/המסגר to קניון טי.אל.וי/קרליבך, with the section from there to הסינמטק/קרליבך ahead of it. Each dot is the average congestion of the section behind at that half hour of the day, over the days on which the section ahead had the congestion given in the legend; dots need at least 3 days. It is the place with the most days to compare, among the pairs that look like a queue on the other half of the days. (b) How many seconds longer the section behind takes when the section ahead is slow instead of clear, and jammed instead of slow, at the same half hour of the day. (c) The difference between jammed and slow in percent, once over all half hours together and once at the same half hour of the day. In (b) and (c), *places with a bend* are the pairs that look like a queue on one half of the days, and *other pairs* are those whose slope changes by less than one standard error; both are measured on the other half of the days. Dots are the median pair, and bars hold the middle half of the pairs. From slow to jammed there are 114 places with a bend and 1,681 other pairs, and from clear to slow 124 and 3,325. Congestion is the typical travel time in the half hour divided by the section's free-road time, the time of its quickest half hours. The two sections are measured with different buses.*

<sub>Data: [bends](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 9b7ea3768ad7</sub>

In the example it's easy to see. When the section ahead is slow, the one behind is about as quick as when it's clear. When the section ahead is jammed, the one behind is slow too, at nearly every hour of the day.

The other places show the same. When the section ahead is slow instead of clear, the one behind typically takes 2 seconds longer, hardly more than at other pairs (1). When it's jammed instead of slow, it takes 21 seconds longer, against 8 at other pairs. And it's jammed itself in 24% of those half hours instead of 8%. On 96% of these places, the section behind is slower when the one ahead is jammed.

That these places step up more than the other pairs is no evidence by itself. We chose them because the section behind rises steeply once the one ahead is slow, and we chose the other pairs because they follow a straight line. Bends repeat from one half of the days to the other (5.2), so the places with a bend had to show the larger step on the other half too.

> **At these places, at the same time of day, the section behind is slower on the days when the one ahead is jammed.** ✓ holds

The rush hour does play a part, though. If we compare jammed and slow half hours without looking at the time of day, the section behind is 38% more congested. At the same time of day it's 16%. So on the typical place, less than half of the difference is left once the time of day is the same. At the other pairs it is 13% over all hours and 7% at the same time of day, about the same share. So comparing at the same time of day takes away about as much at both kinds of places, and doesn't set the bends apart.

> **But part of it is the rush hour.** ✓ holds

**What this does not show.** Comparing at the same time of day doesn't rule out the simpler explanation. By the journal's own rule, the same time of day holds busy days and quiet days ([2.2](02-one-section.md#which-half-hours-of-different-days-can-we-compare)). On a day when the section ahead is jammed at 8:00, the whole neighbourhood may be busier, and the section behind may be slower for its own reasons. So 5.3 does not tell a queue from a busy day. The evidence that points to queues is the direction: the trace appears behind a slow section much more often than in front of it (5.1). A fair test would compare days on which a nearby section, one that no queue from this place can reach, is equally congested; or follow the buses between the stops. We never see the queue itself, only travel times, and a traffic light that changes its timing in heavy traffic could look the same.

## 5.4 What do the other pairs look like?

![Figure 5.5. Six pairs of sections without a change of slope, drawn as the six queues in 5.1](figures/straight-examples.png)

**Figure 5.5.** *Six pairs of sections without a change of slope, drawn as the six queues in 5.1. Among the pairs whose slope changes by less than half a standard error and whose slope is over 0.5, they are the six where the section ahead differs most between half hours, with no section twice. Across is the time on the section ahead, and up the time on the section behind, both divided by the section's free-road time, the time of its quickest half hours. The title names three stops: where the section behind starts, the stop between the two sections, and where the section ahead ends. *Pairs of buses*: two different buses in the same half hour of the same day, one on each section; the shade shows how many such pairs fall in each small square (on a square-root scale), with every half hour counting the same. *Fitted curve*: a parabola through the true travel times of the half hours, fitted from products of different buses so that the scatter of single buses cannot bend it, and drawn from the 10th to the 90th percentile of the half hours on the section ahead. *Averages of half hours*: the half hours sorted by how slow the section ahead was, in nine groups from the quickest fifth to the slowest 2%; each dot is the mean time of one group on both sections, measured with other buses than those that sorted it. The slope of the fitted curve where the section ahead is clear (its 10th percentile) and where it is slow (its 90th percentile): (a) +0.54 to +0.55, (b) +0.73 to +0.68, (c) +0.72 to +0.72, (d) +0.59 to +0.59, (e) +0.69 to +0.69, (f) +0.68 to +0.71.*

<sub>Data: [bends](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 9b7ea3768ad7</sub>

![Figure 5.6. Six pairs of sections whose curve starts steep and then flattens, drawn as the six queues in 5.1](figures/flatter-examples.png)

**Figure 5.6.** *Six pairs of sections whose curve starts steep and then flattens, drawn as the six queues in 5.1. They are the six where the slope falls most clearly, by more than three standard errors and the same way with every day left out, to less than half of its value where the section ahead is clear, with no section twice. Across is the time on the section ahead, and up the time on the section behind, both divided by the section's free-road time, the time of its quickest half hours. The title names three stops: where the section behind starts, the stop between the two sections, and where the section ahead ends. *Pairs of buses*: two different buses in the same half hour of the same day, one on each section; the shade shows how many such pairs fall in each small square (on a square-root scale), with every half hour counting the same. *Fitted curve*: a parabola through the true travel times of the half hours, fitted from products of different buses so that the scatter of single buses cannot bend it, and drawn from the 10th to the 90th percentile of the half hours on the section ahead. *Averages of half hours*: the half hours sorted by how slow the section ahead was, in nine groups from the quickest fifth to the slowest 2%; each dot is the mean time of one group on both sections, measured with other buses than those that sorted it. The slope of the fitted curve where the section ahead is clear (its 10th percentile) and where it is slow (its 90th percentile): (a) +1.07 to +0.27, (b) +0.80 to +0.20, (c) +2.87 to +1.42, (d) +1.58 to +0.61, (e) +1.90 to -0.48, (f) +1.04 to +0.21.*

<sub>Data: [bends](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 9b7ea3768ad7</sub>

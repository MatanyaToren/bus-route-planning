<!-- Built by analysis/journal.py from source/05-queues.template. Change that, not this. -->

# 5. Queues

## 5.1 Are there places where a jam backs up?

Think of a queue in front of a traffic light. As long as it's short, only the section with the light is slow. Once it reaches back past the stop, the section behind gets slow too.

![Figure 5.1. A drawing, not data, of what a queue does to the travel times of two sections in a row](figures/queue-drawing.png)

**Figure 5.1.** *A drawing, not data, of what a queue does to the travel times of two sections in a row. (a) Squares are cars waiting in a queue, whose front (dark) is at the end of the section ahead; circles are bus stops, and the buses drive to the right. A *short queue* fits in the section ahead, so the section behind stays free. A *long queue* reaches back into the section behind, and from then on both slow down together. (b) The time on the section behind against the time on the section ahead, each divided by its free-road time, the time it takes on a clear road. *With a queue*, the section behind does not slow down at first, and then it does: the curve starts flat and then turns up, a change of slope. *Without a queue*, the two slow down together, along a straight line.*

<sub>Illustration, no data.</sub>

So for every two sections in a row we drew the time on one against the time on the other, and looked for a curve that starts flat and then goes up. We only count clear cases. The bend has to be more than three standard errors, and the rise at the end has to be steeper than 0.3. Some pairs will pass by chance, and to know how many, we did the same on simulated data without any bends.

![Figure 5.2. How many pairs of sections show the trace drawn in (b) of the drawing above, against how many chance alone would give](figures/bends-count.png)

**Figure 5.2.** *How many pairs of sections show the trace drawn in (b) of the drawing above, against how many chance alone would give. In each pair, the first section is where a queue might start, and the second is where it would back up to. The rows say where the second section is: right *behind* the first, right *ahead* of it (the wrong way for a queue), or *over 8 km away* (8 to 16 km in a straight line, with no line connecting them), where no queue can reach. In the last two rows each travel time is first taken *as a difference from a usual day*, that is, less the average of the same half hour on the other days, so that the rush hour by itself cannot make the curve. A pair looks like a queue when its slope grows by more than three standard errors (from leaving out one day at a time) between the 10th and the 90th percentile of the first section's half hours, and when the slope at the 90th percentile is over 0.3. *Found in the data* counts such pairs; *by chance (simulated)* counts them in made-up data in which the second section follows the first along a straight line, with the real scatter of whole days around it. A pair is tested when it has at least 120 half hours with at least 4 buses on the first section, on at least 15 days; the number of pairs tested is under each row's name. The counts, found and by chance, are from top to bottom: 93 and 11; 46 and 24; 2 and 6; 26 and 1; 13 and 0.*

<sub>Data: [bends](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 6cf288e4cdac</sub>

We found 93 pairs where the section behind acts like this, out of 5,502. By chance we'd get 11. They are in 76 different places.

![Figure 5.3. The six pairs of sections that look most clearly like a queue, one in each panel, with no section in two panels](figures/queue-examples.png)

**Figure 5.3.** *The six pairs of sections that look most clearly like a queue, one in each panel, with no section in two panels. They have the largest change of slope against its standard error, among pairs whose slope changes the same way with every day left out, ends over 0.3, and whose section ahead takes over 1.6 times its free-road time in its slowest tenth of half hours. Across is the time on the section ahead, and up the time on the section behind, both divided by the section's free-road time, the time of its quickest half hours. The title names three stops: where the section behind starts, the stop between the two sections, and where the section ahead ends. *Pairs of buses*: two different buses in the same half hour of the same day, one on each section; the shade shows how many such pairs fall in each small square (on a square-root scale), with every half hour counting the same. *Fitted curve*: a parabola through the true travel times of the half hours, fitted from products of different buses so that the scatter of single buses cannot bend it, and drawn from the 10th to the 90th percentile of the half hours on the section ahead. *Averages of half hours*: the half hours sorted by how slow the section ahead was, in nine groups from the quickest fifth to the slowest 2%; each dot is the mean time of one group on both sections, measured with other buses than those that sorted it. The slope of the fitted curve where the section ahead is clear (its 10th percentile) and where it is slow (its 90th percentile): (a) +0.09 to +2.51, (b) -0.24 to +0.44, (c) -0.21 to +1.57, (d) +0.11 to +1.77, (e) +0.20 to +2.72, (f) +0.14 to +0.99.*

<sub>Data: [bends](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 6cf288e4cdac</sub>

> **In dozens of pairs, the section behind is fine until the one ahead gets really slow, and then it gets slow too, as if a queue backed up into it.** ✓ holds

If these really are queues, it should happen behind a slow section and not in front of it. That's mostly so: the other way round we found 46 (by chance 24), and for roads far apart 2 (by chance 6).

> **It happens mostly behind the slow section, less in front of it, and not between roads far apart.** ✓ holds

## 5.2 Is it always the same places?

We split the days in two and searched each half on its own. Counting both halves we found 172 pairs, and 88 of them also showed up in the other half. If you pick any pair at all, the chance is only 4%. So yes, it's something about the place.

> **It keeps happening at the same places.** ✓ holds

## 5.3 Or is it just the rush hour?

There's a simpler explanation. Maybe both sections get slow in the rush hour, each for its own reasons, and the one behind only at the very peak. That would give the same curve without any queue. So we took out what's usual for each hour, and looked only at how each day was different.

If a bad day ahead backs up, it should show behind. In the places we found, 92% of it does. Elsewhere it's 31%. That fits a queue.

> **At these places, a bad day ahead mostly reaches the section behind; elsewhere only a small part does.** ✓ holds

The bend itself is less clear. We still find 26 pairs with one (by chance 1), but when we split the days in two, only 3 of 42 come back. So we can't yet say at which places it happens. And we never see the queue itself, only travel times. A traffic light that changes its timing in the rush hour could look the same.

## 5.4 What do the other pairs look like?

![Figure 5.4. Six pairs of sections without a change of slope, drawn as the six queues in 5.1](figures/straight-examples.png)

**Figure 5.4.** *Six pairs of sections without a change of slope, drawn as the six queues in 5.1. Among the pairs whose slope changes by less than half a standard error and whose slope is over 0.5, they are the six where the section ahead differs most between half hours, with no section twice. Across is the time on the section ahead, and up the time on the section behind, both divided by the section's free-road time, the time of its quickest half hours. The title names three stops: where the section behind starts, the stop between the two sections, and where the section ahead ends. *Pairs of buses*: two different buses in the same half hour of the same day, one on each section; the shade shows how many such pairs fall in each small square (on a square-root scale), with every half hour counting the same. *Fitted curve*: a parabola through the true travel times of the half hours, fitted from products of different buses so that the scatter of single buses cannot bend it, and drawn from the 10th to the 90th percentile of the half hours on the section ahead. *Averages of half hours*: the half hours sorted by how slow the section ahead was, in nine groups from the quickest fifth to the slowest 2%; each dot is the mean time of one group on both sections, measured with other buses than those that sorted it. The slope of the fitted curve where the section ahead is clear (its 10th percentile) and where it is slow (its 90th percentile): (a) +0.54 to +0.55, (b) +0.73 to +0.68, (c) +0.72 to +0.72, (d) +0.59 to +0.59, (e) +0.69 to +0.69, (f) +0.68 to +0.71.*

<sub>Data: [bends](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 6cf288e4cdac</sub>

![Figure 5.5. Six pairs of sections whose curve starts steep and then flattens, drawn as the six queues in 5.1](figures/flatter-examples.png)

**Figure 5.5.** *Six pairs of sections whose curve starts steep and then flattens, drawn as the six queues in 5.1. They are the six where the slope falls most clearly, by more than three standard errors and the same way with every day left out, to less than half of its value where the section ahead is clear, with no section twice. Across is the time on the section ahead, and up the time on the section behind, both divided by the section's free-road time, the time of its quickest half hours. The title names three stops: where the section behind starts, the stop between the two sections, and where the section ahead ends. *Pairs of buses*: two different buses in the same half hour of the same day, one on each section; the shade shows how many such pairs fall in each small square (on a square-root scale), with every half hour counting the same. *Fitted curve*: a parabola through the true travel times of the half hours, fitted from products of different buses so that the scatter of single buses cannot bend it, and drawn from the 10th to the 90th percentile of the half hours on the section ahead. *Averages of half hours*: the half hours sorted by how slow the section ahead was, in nine groups from the quickest fifth to the slowest 2%; each dot is the mean time of one group on both sections, measured with other buses than those that sorted it. The slope of the fitted curve where the section ahead is clear (its 10th percentile) and where it is slow (its 90th percentile): (a) +1.07 to +0.27, (b) +0.80 to +0.20, (c) +2.87 to +1.42, (d) +1.58 to +0.61, (e) +1.90 to -0.48, (f) +1.04 to +0.21.*

<sub>Data: [bends](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 6cf288e4cdac</sub>

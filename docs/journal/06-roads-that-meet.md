<!-- Built by analysis/journal.py from source/06-roads-that-meet.template. Change that, not this. -->

# 6. Roads that meet

Two sections in a row are mostly driven by the same buses. So maybe they're slow together because of the buses, and not because of the road. To find out, we looked at sections that are close to each other but that no line connects.

![Figure 6.1. The ways in which two sections can meet, with one real pair for each, drawn to scale (the bar is 100 m)](figures/kinds-drawing.png)

**Figure 6.1.** *The ways in which two sections can meet, with one real pair for each, drawn to scale (the bar is 100 m). The middles of the two sections are 200 to 400 m apart, and each section is 250 to 600 m long. A circle is where a section starts and an arrow where it ends, in the direction the buses drive; *one section* is drawn thick in blue and *the other section* thin in orange. (a) *On the same line*: one section follows the other on some bus line. (b) *Follows, no common line*: one starts where the other ends, but no line drives both. (c), (d) The two *end at the same place* or *start at the same place*, by different roads. (e) The roads *cross* or touch somewhere else. (f) *Opposite sides of a street*: the same street in its two directions. (g) *Partly the same road*: they share more than a tenth of the shorter section, so they are linked by definition and kept apart from the rest. (h) *Near, do not touch*. The same place means within 50 m. Only (a) has a line in common.*

<sub>Data: [roads_that_meet](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code fc7a5379244a</sub>

![Figure 6.2. How strongly two sections near each other are slow on the same days, by how their roads meet](figures/meet.png)

**Figure 6.2.** *How strongly two sections near each other are slow on the same days, by how their roads meet. The measure is the correlation of their differences from a usual day: how much slower or quicker than usual each section is in a half hour, with the part that the whole city shares in that half hour taken out. *Usually clear*: both sections have a usual congestion under 1.25; *usually congested*: both have one over 1.5; *all*: every pair. Usual congestion is the section's usual travel time at that half hour divided by its free-road time, the time of its quickest half hours. Bars are ± one standard error, from leaving out one day at a time; a missing dot had too little data. (a) Pairs whose middles are 200 to 400 m apart, for each way of meeting drawn above. (b) Neighbouring sections on the same line, 200 to 400 m apart, by the share of buses that drive both: of the two sections, the share of the buses of the one with fewer buses that also drive the other. From left to right the classes hold 94, 210, 380, 322 and 4,097 pairs.*

<sub>Data: [roads_that_meet](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code fc7a5379244a</sub>

Sections that follow each other without sharing a line still go together (0.21 ±0.01), but less than sections on the same line (0.40 ±0.01). Sections that are just close, without touching, go together even less (0.12 ±0.01).

> **Sections that follow each other go together even if no line connects them, but less.** ✓ holds

That sounds as if the buses do matter. But look at neighbours on the same line. Some share almost all of their buses, others less than a quarter, and the correlation is about the same: 0.41 and 0.39. So it's the road.

> **It's the road that ties sections together, not the buses they share.** ✓ holds

Then why is it weaker when no line connects them? We don't know. If no bus drives from one to the other, maybe few cars do either. Or the cars that turn have their own traffic light.

## Do jams back up from one road into another?

We looked for queues as in [chapter 5](05-queues.md).

![Figure 6.3. How often a pair of sections looks like a queue, per thousand pairs, by how their roads meet (the ways drawn above)](figures/meet-queues.png)

**Figure 6.3.** *How often a pair of sections looks like a queue, per thousand pairs, by how their roads meet (the ways drawn above). The test is the one of chapter 5: the slope of the second section's time against the first's grows by more than three standard errors, and ends over 0.3. For sections on the same line, or that follow each other, the second section is either *behind* the first, where a queue could back up to, or *ahead* of it; for the other kinds the order is arbitrary. *Found in the data* counts such pairs; *by chance (simulated)* counts them in made-up data without a change of slope. Under each name is the number of pairs with enough buses to test, out of at most 8,000 tried of each kind; pairs on opposite sides of a street or partly on the same road were not tested. The counts, found and by chance, are from top to bottom: 32 and 8; 120 and 16; 5 and 3; 12 and 6; 5 and 1; 0 and 2; 11 and 5; 10 and 3.*

<sub>Data: [roads_that_meet](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code fc7a5379244a</sub>

![Figure 6.4. The six pairs of sections that look most clearly like a queue where no line drives both sections and one starts where the other ends, picked and drawn as the six queues in 5.1](figures/meet-examples.png)

**Figure 6.4.** *The six pairs of sections that look most clearly like a queue where no line drives both sections and one starts where the other ends, picked and drawn as the six queues in 5.1. Across is the time on the section ahead, and up the time on the section behind, both divided by the section's free-road time, the time of its quickest half hours. The title names three stops: where the section behind starts, the stop where the section behind ends, which is within 50 m of where the section ahead starts, and where the section ahead ends. *Pairs of buses*: two different buses in the same half hour of the same day, one on each section; the shade shows how many such pairs fall in each small square (on a square-root scale), with every half hour counting the same. *Fitted curve*: a parabola through the true travel times of the half hours, fitted from products of different buses so that the scatter of single buses cannot bend it, and drawn from the 10th to the 90th percentile of the half hours on the section ahead. *Averages of half hours*: the half hours sorted by how slow the section ahead was, in nine groups from the quickest fifth to the slowest 2%; each dot is the mean time of one group on both sections, measured with other buses than those that sorted it. The slope of the fitted curve where the section ahead is clear (its 10th percentile) and where it is slow (its 90th percentile): (a) -0.20 to +1.15, (b) -0.21 to +0.58, (c) -0.43 to +1.09, (d) -0.16 to +1.18, (e) +0.24 to +1.09, (f) -0.42 to +0.64.*

<sub>Data: [roads_that_meet](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code fc7a5379244a</sub>

Maybe, but there isn't much to see. Among sections that follow each other without a common line we found 12 out of 2,068, and we'd get 6 by chance.

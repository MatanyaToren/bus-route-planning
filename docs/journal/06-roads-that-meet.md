<!-- Built by analysis/journal.py from source/06-roads-that-meet.template. Change that, not this. -->

# 6. Roads that meet

Two sections in a row are mostly driven by the same buses. So do jams go from one to the next along any road, or only where the buses go too? To find out, we looked at sections that are close to each other but that no line connects.

![Figure 6.1. The ways in which two sections can meet, with one real pair for each, drawn to scale (the bar is 100 m)](figures/kinds-drawing.png)

**Figure 6.1.** *The ways in which two sections can meet, with one real pair for each, drawn to scale (the bar is 100 m). The middles of the two sections are 200 to 400 m apart, and each section is 250 to 600 m long. A circle is where a section starts and an arrow where it ends, in the direction the buses drive; *one section* is drawn thick in blue and *the other section* thin in orange. (a) *On the same line*: one section follows the other on some bus line. (b) *Follows, no common line*: one starts where the other ends, but no line drives both. (c), (d) The two *end at the same place* or *start at the same place*, by different roads. (e) The roads *cross* or touch somewhere else. (f) *Opposite sides of a street*: the same street in its two directions. (g) *Partly the same road*: they share more than a tenth of the shorter section, so they are linked by definition and kept apart from the rest. (h) *Near, do not touch*. The same place means within 50 m. Only (a) has a line in common.*

<sub>Data: [roads_that_meet](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 40b516b30658</sub>

As in [chapter 4](04-neighbours.md#42-when-one-section-is-jammed-is-the-next-one-too), we put together the half hours in which one section had the same congestion, and look at the other section in those half hours, seen by other buses.

![Figure 6.2. How often a section is jammed when another one 200 to 400 m away has a given congestion in the same half hour](figures/meet.png)

**Figure 6.2.** *How often a section is jammed when another one 200 to 400 m away has a given congestion in the same half hour. The distance is between the middles of the two sections. Jammed means a congestion over 1.8: the travel time of the section's buses divided by its free-road time. The two sections are always seen by different buses. (a) By how the roads of the two sections meet, as drawn above, when the first section is nearly clear (1.1 to 1.25) and when it is over 2.5. Dots show the typical (median) pair and bars the middle half of the pairs; a way of meeting with fewer than 20 pairs at a level is left out. (b) Two sections in a row on the same line, by the share of buses that drive both: of the two sections, the share of the buses of the one with fewer buses that also drive the other. Lines show the typical pair, and shaded bands hold the middle half. At over 2.5 the classes hold 40, 87, 80 and 320 pairs, from 25–50% on; under 25% there are too few.*

<sub>Data: [meeting_sections](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code efa12424c8ba</sub>

The line makes a big difference. When a section is over 2.5, the next one on the same line is jammed in 38% of the half hours on the typical pair. If one starts where the other ends but no line drives both, it's 14%. That's no more than for two sections that are just close and don't touch at all (13%).

> **A heavy jam is shared far less often when no line connects the two sections, even if one follows the other.** ✓ holds

On the same line too, it matters how many of the buses go on. Where 25 to 50% of them do, a heavy jam is also on the next section in 14% of the half hours. Where nearly all do, it's 45%.

> **The more of the buses go on from one section to the next, the more often a heavy jam is on both.** ✓ holds

**What this means.** It can't be the buses themselves, because we look at different buses on the two sections. More likely the buses show us where the traffic goes. Where most lines go straight on, most cars probably do too, and they bring the jam with them. Where many lines turn off, the traffic splits. So the share of common buses is a useful sign of which neighbours share their jams, and we know it for every pair.

**What this does not show.** We don't see the cars, so this explanation is a guess. And the bars are long: within each kind, some pairs share nearly all their heavy jams and others almost none.

## Do jams back up from one road into another?

We looked for queues as in [chapter 5](05-queues.md).

![Figure 6.3. How often a pair of sections looks like a queue, per thousand pairs, by how their roads meet (the ways drawn above)](figures/meet-queues.png)

**Figure 6.3.** *How often a pair of sections looks like a queue, per thousand pairs, by how their roads meet (the ways drawn above). The test is the one of chapter 5: the slope of the second section's time against the first's grows by more than three standard errors, and ends over 0.3. For sections on the same line, or that follow each other, the second section is either *behind* the first, where a queue could back up to, or *ahead* of it; for the other kinds the order is arbitrary. *Found in the data* counts such pairs; *by chance (simulated)* counts them in made-up data without a change of slope. Under each name is the number of pairs with enough buses to test, out of at most 8,000 tried of each kind; pairs on opposite sides of a street or partly on the same road were not tested. The counts, found and by chance, are from top to bottom: 41 and 11; 82 and 22; 4 and 2; 11 and 5; 5 and 1; 1 and 1; 4 and 1; 2 and 6.*

<sub>Data: [roads_that_meet](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 40b516b30658</sub>

![Figure 6.4. The five pairs of sections that look most clearly like a queue where no line drives both sections and one starts where the other ends (at most six, with no section in two panels), picked and drawn as the six queues in 5.1](figures/meet-examples.png)

**Figure 6.4.** *The five pairs of sections that look most clearly like a queue where no line drives both sections and one starts where the other ends (at most six, with no section in two panels), picked and drawn as the six queues in 5.1. Across is the time on the section ahead, and up the time on the section behind, both divided by the section's free-road time, the time of its quickest half hours. The title names three stops: where the section behind starts, the stop where the section behind ends, which is within 50 m of where the section ahead starts, and where the section ahead ends. *Pairs of buses*: two different buses in the same half hour of the same day, one on each section; the shade shows how many such pairs fall in each small square (on a square-root scale), with every half hour counting the same. *Fitted curve*: a parabola through the true travel times of the half hours, fitted from products of different buses so that the scatter of single buses cannot bend it, and drawn from the 10th to the 90th percentile of the half hours on the section ahead. *Averages of half hours*: the half hours sorted by how slow the section ahead was, in nine groups from the quickest fifth to the slowest 2%; each dot is the mean time of one group on both sections, measured with other buses than those that sorted it. The slope of the fitted curve where the section ahead is clear (its 10th percentile) and where it is slow (its 90th percentile): (a) -0.18 to +1.16, (b) -0.11 to +1.32, (c) -0.15 to +0.93, (d) -0.27 to +0.39 and (e) +0.06 to +0.91.*

<sub>Data: [roads_that_meet](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 40b516b30658</sub>

Maybe, but there isn't much to see. Among sections that follow each other without a common line we found 11 out of 1,752, and we'd get 5 by chance.

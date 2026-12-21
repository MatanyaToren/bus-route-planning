<!-- Built by analysis/journal.py from source/07-next-bus.template. Change that, not this. -->

# 7. The next bus

This is what it's all for. Some buses have just passed. What do they tell us about the one we want to take?

## 7.1 The last few buses were slow. Now what?

For each section by itself, we took all half hours in which the road had the same congestion, whatever the day and the hour. Then we looked at every bus that came half an hour later.

![Figure 7.1. How long the buses take half an hour after the road had a given congestion](figures/after-now.png)

**Figure 7.1.** *How long the buses take half an hour after the road had a given congestion. (a) The section with the most buses after a congestion over 2.5, from the stop תיכון חדש רבין/דרך נמיר to the stop דרך נמיר/ז'בוטינסקי: the distribution of the travel times of all buses half an hour later, by the congestion now, with the number of buses in brackets. Each distribution is scaled to the same height. (b) All sections, each measured by itself: the time that 5%, 50%, 95% and 99% of its buses stay under half an hour later, divided by the section's free-road time. Lines show the typical (median) section, and shaded bands hold the middle half of the sections. A section counts at a level when at least 200 buses came after it, on at least 10 days: 3,526 sections under 1.1, and 688 over 2.5. The congestion now is the mean time of all buses in that half hour, at least 5, divided by the free-road time.*

<sub>Data: [later](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 2a2c5aac4894</sub>

On a clear road, the typical bus half an hour later takes 1.1 times the free-road time, and one bus in twenty takes over 1.9 times. When the road is over 2.5 now, the typical one takes 2.3 times, and one in twenty over 5.4 times. In seconds, the slowest 5% are at least 213 seconds above the median on the typical section, against 55 on a clear road.

So after a jam the next bus isn't just likely to be slow. It's also much harder to say how slow. Section (a) shows why: half an hour after a heavy jam, many buses are still crawling, and some already drive as on a clear road.

> **The more congested the road is now, the later the slowest buses half an hour from now, by much more than the typical one.** ✓ holds

**What this means.** Live data narrows things down, but after a jam it leaves a wide range. The forecast has to give that range and not only its middle.

## 7.2 Can we just add a fixed margin?

The simplest forecast would be a best guess plus a margin that's always the same. We gave it a fair chance. The best guess is the median of the buses half an hour after that congestion, on that section. The margin is one number of seconds for each section, chosen so that over all its buses 5% are later and 5% are earlier. Both are learnt on half of the days and judged on the other half.

Both sides matter. If the bus is slow, you arrive late. If it's faster than you thought, it may leave your stop before you get there, and you wait for the next one.

![Figure 7.2. How two kinds of limits hold up on days they haven't seen, by the congestion half an hour before](figures/margin.png)

**Figure 7.2.** *How two kinds of limits hold up on days they haven't seen, by the congestion half an hour before. (a) The share of buses that are later than the upper limit. (b) The share that are earlier than the lower one. If a limit is right, both are 5%. *The same margin always*: the median at that congestion, plus or minus a margin in seconds that is the same for the section at every congestion. *Limits learnt at that congestion*: the times that 5% and 95% of the section's buses stayed under, half an hour after the same congestion. Lines show the typical (median) section, and shaded bands hold the middle half of the sections.*

<sub>Data: [later](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 2a2c5aac4894</sub>

Over all buses it's right, as it must be. But half an hour after a congestion over 2.5, 16% of the buses are later than it allows, and 24% are earlier. On a clear road it's the other way: the margin is wider than it needs to be. Limits learnt at each congestion are passed by about 5% at every level. That is no finding: both halves of the days are sorted by the same congestion, known in advance, so it only shows that the two halves are alike. It is the yardstick for the fixed margin.

> **A margin that is always the same fails just when the road is jammed, on both sides.** ✓ holds

So the margin has to depend on how congested the road is now, on both sides. This needs no model. It's enough to put together the section's past buses at the same congestion.

**What this does not show.** The limits are right on average over half of the days. We haven't checked whether they are right on each single bad day, and sections that are rarely jammed have too few buses to learn limits from at all.

## 7.3 Are buses less predictable in traffic?

Here we ask about the bus, not the road. Two buses drive the same section a few minutes apart, so they meet the same road. How much do they differ, and does that change when there's traffic?

![Figure 7.3. How much two buses that follow each other on a section differ, and whether that changes with traffic](figures/luck.png)

**Figure 7.3.** *How much two buses that follow each other on a section differ, and whether that changes with traffic. A pair is two buses on the same section in the same half hour, 2 to 10 minutes apart. The half hour must have at least 4 other buses, and these, never the two, tell how congested it is. How much two buses differ is the standard deviation of a single bus, worked out from half of the squared difference of the two. (a) By the congestion of the half hour: the other buses' time divided by the section's free-road time, the time of its quickest half hours. *As % of the free-road time*: the difference of the two times, in units of the free-road time. *As % of their own time*: the difference of their logs, which is about a share of their own time. (b) Each section that has at least 200 pairs in a jam (congestion over 1.8) and 200 on a clear road (under 1.25): how much two buses differ in a jam, divided by how much they differ on a clear road, both in logs. There are 1,265 such sections, and their *median* is 1.05. Left of 1 (*no change*), they differ less in a jam. Values beyond 0.4 and 2 are drawn at the edges.*

<sub>Data: [luck](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 273a5e04d13f</sub>

As a percentage it hardly changes. Two such buses differ by about 32% on a clear road and by about 35% when it takes three times as long. But a third of ten minutes is more than a third of three, so in minutes it does grow with the traffic.

That may sound odd after [2.4](02-one-section.md#what-changes-when-theres-traffic), where travel times spread out more in a jam. The difference is that there we took all the buses of a half hour, and here only buses that come right after each other. A jammed road changes a lot within half an hour ([2.5](02-one-section.md#25-how-much-would-it-help-to-know-the-road)). So the extra spread seems to come from the road and not from the buses.

> **As a percentage, buses differ about as much in traffic as on a clear road, so in minutes they differ more.** ✓ holds

This agrees well with [2.5](02-one-section.md#percent-or-seconds), where buses on one section also differ by close to a fixed percentage. The two are not exactly the same. Here, with each section's jammed hours against its own clear ones (panel b of the figure above), the typical ratio is 1.05, so as a percentage buses differ slightly more in a jam. There it would be slightly less. Measuring 2.5 by actual congestion too doesn't remove that small difference, so it isn't the time of day that makes it. The pairs of buses and the sections are chosen differently, and we haven't checked which of these does.

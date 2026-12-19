<!-- Built by analysis/journal.py from source/07-next-bus.template. Change that, not this. -->

# 7. The next bus

This is what it's all for. Some buses have just passed. What do they tell us about the one we want to take?

## 7.1 The last few buses were slow. Now what?

We took every half hour with at least four buses, looked at how much slower than usual they were on average, and then at the buses of the next half hour.

![Figure 7.1. How the buses of the next half hour did, by how much slower or quicker than usual the buses of the half hour before were on the same section](figures/ahead.png)

**Figure 7.1.** *How the buses of the next half hour did, by how much slower or quicker than usual the buses of the half hour before were on the same section. Across: the buses of the previous half hour on that section and day (at least 4 of them), as the mean of their log travel times compared with the usual for that section and half hour (the mean of the other days), written as the percentage it means. Up: each bus of the next half hour, its travel time divided by the usual time of that section and half hour, on a log scale. The band holds the *middle 80% of the buses* (10th to 90th percentile); the line is the *median*; 5% of the buses are above the *95th percentile*. (a) Usually clear sections, with a usual congestion under 1.25. (b) Sections in between. (c) Usually congested sections, over 1.5. Usual congestion is the section's usual travel time at that half hour divided by its free-road time. Each point holds at least 258,261 buses.*

<sub>Data: [spread_ahead](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 2ab6c5082cd8</sub>

Take a road that's usually clear, where the last buses were at least 49% slower than usual. Half of the next buses take less than 1.1 times the usual time, so for them it's mostly over. But one in twenty takes more than 3.0 times as long. On a normal day, one in twenty takes more than 1.7 times as long.

So the jam has usually cleared, but if it hasn't, it's bad. An average would hide that.

## 7.2 Can we just add a fixed margin?

The simplest forecast would be a best guess plus a margin that's always the same. We made the best one we could, with a margin on both sides: 5% of the buses should be slower than it allows, and 5% faster.

Both sides matter. If the bus is slow, you arrive late. If it's faster than you thought, it may leave your stop before you get there, and you wait for the next one.

![Figure 7.2. How a forecast with a fixed margin fares, by how much slower or quicker than usual the previous half hour's buses were (across, as in the figure above)](figures/ahead-limit.png)

**Figure 7.2.** *How a forecast with a fixed margin fares, by how much slower or quicker than usual the previous half hour's buses were (across, as in the figure above). The forecast is the best straight line from that number to the next bus's time. Its margin is fixed: the limits are set so that, over all cases together, 5% of the next buses are slower and 5% faster than it allows. Each line is one kind of section, with its own line and margin: *usually clear* (usual congestion under 1.25), *in between*, and *usually congested* (over 1.5). (a) The share of the next half hour's buses that are slower than the margin allows; if a fixed margin were right, it *should be 5%* everywhere. (b) The share that are faster than it allows. (c) The width the margin needed: the root mean square error of the forecast, divided by the usual spread of the buses on the same sections and half hours on the other days; 1 is the *usual width*.*

<sub>Data: [spread_ahead](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 2ab6c5082cd8</sub>

Most of the time it's fine. But after unusually slow buses, 14% of the next ones are too slow for it on clear roads, 16% on average ones and 10% on congested ones. That's two to three times as many as promised, and just when you'd want to rely on it.

> **A fixed margin fails just when the road is slow.** ✓ holds

The fast side goes wrong too, though less: 9%, 9% and 10% are faster than it allows. Probably the jam had cleared sooner than we thought. So the margin has to depend on what's going on, on both sides.

> **After very slow buses, the next one is also more often much faster than expected.** ✓ holds

We tested this on the same days that we used to make the forecast. On new days it would do a bit worse.

## 7.3 Are buses less predictable in traffic?

Here we ask about the bus, not the road. Two buses drive the same section a few minutes apart, so they meet the same road. How much do they differ, and does that change when there's traffic?

![Figure 7.3. How much two buses that follow each other on a section differ, and whether that changes with traffic](figures/luck.png)

**Figure 7.3.** *How much two buses that follow each other on a section differ, and whether that changes with traffic. A pair is two buses on the same section in the same half hour, 2 to 10 minutes apart. The half hour must have at least 4 other buses, and these, never the two, tell how congested it is. How much two buses differ is the standard deviation of a single bus, worked out from half of the squared difference of the two. (a) By the congestion of the half hour: the other buses' time divided by the section's free-road time, the time of its quickest half hours. *As % of the free-road time*: the difference of the two times, in units of the free-road time. *As % of their own time*: the difference of their logs, which is about a share of their own time. (b) The difference in logs, divided by the usual difference on that section over all its pairs, by how much slower or quicker than usual the other buses are that day (their mean log time compared with the usual for that section and half hour, written as the percentage it means). The lines are *usually clear* sections (usual congestion under 1.25), *in between*, and *usually congested* (over 1.5); 1 means the same as usual on that section. Bars are ± one standard error, from leaving out one day at a time. (c) Each section that has at least 200 pairs in a jam (congestion over 1.8) and 200 on a clear road (under 1.25): how much two buses differ in a jam, divided by how much they differ on a clear road, both in logs. There are 1,265 such sections, and their *median* is 1.05. Left of 1 (*no change*), they differ less in a jam. Values beyond 0.4 and 2 are drawn at the edges.*

<sub>Data: [luck](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 8f2bc76348d6</sub>

As a percentage it hardly changes. Two such buses differ by about 32% on a clear road and by about 35% when it takes three times as long. But a third of ten minutes is more than a third of three, so in minutes it does grow with the traffic.

That may sound odd after [2.4](02-one-section.md#what-changes-when-theres-traffic), where travel times spread out more in a jam. The difference is that there we took all the buses of a half hour, and here only buses that come right after each other. A jammed road changes a lot within half an hour ([2.5](02-one-section.md#25-how-much-would-it-help-to-know-the-road)). So the extra spread seems to come from the road and not from the buses.

> **As a percentage, buses differ about as much in traffic as on a clear road, so in minutes they differ more.** ✓ holds

This agrees well with [2.5](02-one-section.md#percent-or-seconds), where buses on one section also differ by close to a fixed percentage. The two are not exactly the same. Here, with each section's jammed hours against its own clear ones (panel c of the figure above), the typical ratio is 1.05, so as a percentage buses differ slightly more in a jam. There it would be slightly less. But here congestion is how the road is on that day, and there it's how it usually is at that time of day, and the pairs of buses are chosen differently. We haven't checked which of these makes the small difference.

There's one exception: jams in places where there usually aren't any. There, buses differ 1.14 times as much as they normally do on that section. Where jams are normal, it's 1.05 times, so no real change.

> **A jam where there usually isn't one makes buses less predictable; a jam where it's normal doesn't.** ✓ holds

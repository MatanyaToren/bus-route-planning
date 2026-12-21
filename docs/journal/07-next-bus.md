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

## 7.4 How well do we know the whole distribution, from the congestion just before?

You asked how well we can give the distribution of a bus's travel time from the congestion that the buses of the last half hour or more showed on its section, above all the two ends: the very short times, which make you miss a bus, and the very long ones, which make you late. If possible with one lognormal or another simple family, and with the help of the sections next to it if they help.

We did it for each section by itself. For every bus, we took only the buses that had already reached the end of the section when it started, so nothing that wasn't known yet. How slow those buses were in the last 30 minutes, in the last 120, and what is usual at that time of day, together give one number: a straight line in the three, fitted for the section on half of the days. Around that number we tried three ways to make a distribution:

- **One lognormal.** Its middle and its spread each change with that number along a straight line. That is 4 numbers for a section.
- **Two lognormals.** A quick group and a slow one, whose share changes with the congestion. That is 8 numbers.
- **The past buses themselves.** The 200 buses of the section, on the other days, that came at the most similar congestion, with no shape assumed.

Everything is judged on the half of the days it wasn't learned from. We split the buses by the congestion of the 30 minutes before them, which is known in advance. 73% of all buses could be judged: they need at least 3 buses in the last 30 minutes. That leaves out the sections and hours with few buses.

![Figure 7.4. How far off each way puts the ends of the distribution, by the congestion of the 30 minutes before](figures/tails-ahead.png)

**Figure 7.4.** *How far off each way puts the ends of the distribution, by the congestion of the 30 minutes before. Each panel is one end: where (a) the fastest 1%, (b) the fastest 5%, (c) the slowest 5% and (d) the slowest 1% of a section's buses begin. The error is by how many seconds that point would have to move so that exactly 1% or 5% of the buses were beyond it, on the days it wasn't learned from; dots are the typical (median) section. *Only the time of day*: the 200 past buses at the most similar usual time. *One lognormal*, *two lognormals* and *the past buses themselves* know the last 30 and 120 minutes and the time of day. *Chance alone*: the past buses at the most similar last 30 minutes, with buses and not days dealt into the two halves; it is what is left when the two halves have the same days. A section counts at a level with at least 300 buses on 10 days: 3,048 sections under 1 and 602 over 2.5.*

<sub>Data: [tails_ahead](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 3c670e2b4901</sub>

### What the distributions look like

You asked to see the actual travel times with the fitted lognormals on top. Here are three sections. We didn't pick them by eye. 360 sections have at least 200 buses at each of four levels of congestion. We ranked them by how far off two lognormals are at the slowest 5% after the heaviest jam, and took a good one (A, a quarter of the way down, 11 seconds off), the middle one (B, 27 seconds) and a bad one (C, nine tenths of the way down, 82 seconds). The curves know only the congestion of the last 30 minutes, and were fitted on the other half of the days.

![Figure 7.5. Actual travel times and the lognormals given in advance, on three sections, by the congestion of the 30 minutes before](figures/fits-ahead.png)

**Figure 7.5.** *Actual travel times and the lognormals given in advance, on three sections, by the congestion of the 30 minutes before. Section A is from the stop רוטשילד/גורדון to the stop רוטשילד/דב הוז (free-road time 48 s), section B from the stop הירקון/עזרא הסופר to the stop הירקון/יונה הנביא (free-road time 64 s) and section C from the stop ת.מרכזית תל אביב/דרך שלמה to the stop ת. רכבת ההגנה/החרש (free-road time 129 s). The numbers in the titles are the congestion of the last 30 minutes. Bars: all buses that came at that congestion. Curves: the mean of the distributions given for those same buses. Travel times are divided by the section's free-road time; the scale above each panel is in seconds. The slowest 0.5% may fall outside the panel.*

<sub>Data: [tails_examples](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code c76f3d09668d</sub>

The two ends are too thin to see in such a picture. So the next figure shows the same buses on a scale on which 1% is as easy to see as 20%.

![Figure 7.6. The two ends of the same distributions](figures/fits-ahead-ends.png)

**Figure 7.6.** *The two ends of the same distributions. Left of the peak: the share of the buses that are faster than each time. Right of the peak: the share that are slower. The peak is the median. Where a curve lies above the dots on the right, it expects more late buses than there were. Sections, levels and curves as in the figure above.*

<sub>Data: [tails_examples](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code c76f3d09668d</sub>

One lognormal falls too fast on the slow side in ordinary traffic (panels b, c, f, g): there really are more very late buses than it allows. Two lognormals follow the dots much further. On the fast side both are close.

Section C shows something neither can follow. In slow traffic its buses come in separate groups. The groups are 120 seconds apart at a congestion of 1.8 to 2.2, and 120 seconds at 2.7 to 3.3. That is what we would see if buses waited one, two or three rounds of a traffic light, but we haven't checked that there is such a light.

> **On one of the three sections, buses in slow traffic come in groups two minutes apart.** ✓ holds

Three sections prove little, so here is the same check on every section with enough buses.

![Figure 7.7. Do the given shares come true? All sections, each measured by itself](figures/fits-ahead-all.png)

**Figure 7.7.** *Do the given shares come true? All sections, each measured by itself. Across: the share of the buses that should be beyond the limit. Up: the share that really were. (a) and (b) after a congestion under 1, (c) and (d) after one over 2.5; (a) and (c) are the fastest buses, (b) and (d) the slowest. Dots are the typical (median) section, and bands hold the middle half of the sections. The fits know only the last 30 minutes.*

<sub>Data: [tails_examples](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code c76f3d09668d</sub>

On a clear road, 1.5% of the buses are later than the 1% limit of one lognormal, and 0.9% later than that of two. After a jam it is 0.5% and 0.8%. At the 5% limit, two lognormals give 4.9% and 4.5%. The bands are the reminder: right on the typical section isn't right on each.

> **On the typical section two lognormals from the last 30 minutes give the right share of slow buses, on a clear road and after a jam.** ✓ holds

### On a clear road, very well

You asked about the opposite of a jam too, when the road is clearer than its free-road time (under 1), as it often is at 6 in the morning. There, half of the buses of the typical section take under 63 seconds, the fastest 5% under 38 and the slowest 5% over 116. One lognormal puts the start of the fastest 5% 2 seconds off, and that of the slowest 5% 5. Only at the slowest 1% does it miss, by 12 seconds: it puts them too early, so 1.6% of the buses are later than its 1% limit. Two lognormals are 6 seconds off there.

> **When the road was clear in the half hour before, one lognormal gives both ends of the distribution to within a few seconds.** ✓ holds

It is the same at 6:00 to 7:00 by itself, whatever the congestion: one lognormal is 2 seconds off at the fastest 5%, 5 at the slowest 5% and 13 at the slowest 1%, and two lognormals 1, 4 and 9. At that hour, the last 30 minutes alone are worse than the time of day alone, because the road is just filling up.

A congestion under 1 could be only a few lucky buses and not a clear road. Mostly it isn't: where the last 30 minutes were typically at 0.93, the bus's own half hour was at 0.97.

A road that is clearer *than usual at that time of day* is something else. After 30 minutes that were over 20% quicker than usual, typically at 0.98, the road goes part of the way back, to 1.14. The last 30 minutes alone are then too optimistic: 9.4% of the buses are later than the 5% limit. With the time of day it is 5.5%.

### After a jam, much less well

After a congestion over 2.5, half of the buses of the typical section take over 190 seconds, the fastest 5% under 69 and the slowest 5% over 408. The fast end is still known well: at the fastest 5%, one lognormal is 4 seconds off. The slow end is not. One lognormal is 28 seconds off at the slowest 5% and 55 at the slowest 1%, two lognormals 25 and 52. The past buses themselves are at 19 and 42. The time of day alone is 92 and 134 seconds off, and 14.8% of the buses are later than its 5% limit.

> **After a heavy jam, one lognormal puts the slow end far off.** ✓ holds

Part of that is not the fault of the family. Take the past buses at the most similar last 30 minutes, the number by which we split here. Their 1% limit is 26 seconds off, and still 13 when both halves have the same days. The first number is the best we got from other days, and the difference between the two is that no two days' jams are quite alike.

### Is one lognormal enough?

> **Two lognormals give both ends better than one, at every congestion.** ✓ holds

One lognormal puts both of the extreme limits too early. Over all buses, 1.5% are later than its 1% limit and only 0.7% are earlier than its limit for the fastest 1%; two lognormals give 1.1% and 0.9%. So one lognormal will do for the 5% ends when the road isn't jammed. For the 1% ends two are clearly better there, and they are still a simple family. After a jam, two are better on most sections too, but only by a few seconds: there the family is not the main problem.

### Does the error of two lognormals really stay flat?

You noticed that the error of two lognormals looks surprisingly flat, even at the slowest 1%. It is flat only as long as the road isn't slow. In the first figure of this section, the time of day alone stretches the axis, and that hides the rest. Here is the slowest 1% without it.

![Figure 7.8. The error at the slowest 1%, by the congestion of the 30 minutes before](figures/slowest-ahead.png)

**Figure 7.8.** *The error at the slowest 1%, by the congestion of the 30 minutes before. (a) In seconds: dots are the typical (median) section, and the band is the middle half of the sections, for two lognormals. (b) The typical error as a part of the typical travel time at which the slowest 1% begin. The levels are not made of exactly the same sections: few sections have enough buses after a heavy jam.*

<sub>Data: [tails_ahead](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 3c670e2b4901</sub>

Up to a congestion of 1.8, two lognormals are 6, 5 and 8 seconds off at the three levels. The slowest 1% themselves move little there: they begin at 153, 169 and 204 seconds. So there is little for the forecast to get wrong, and the slow group takes care of the long slow side that one lognormal misses.

Above 1.8 the error goes up to 30 seconds and then to 52. That isn't only because everything takes longer in a jam. As a part of the travel time, the error goes from 4% to 9% and 10%. And these are typical sections. After a heavy jam, a quarter of the sections are over 111 seconds off, and a tenth over 212.

> **Up to a congestion of 1.8 the error of two lognormals at the slowest 1% hardly changes, and above it, it grows much faster than the travel time.** ✓ holds

### Which knowledge helps?

![Figure 7.9. How much each kind of knowledge improves the ends of the distribution, against knowing only the time of day, by the congestion of the 30 minutes before](figures/what-helps-ahead.png)

**Figure 7.9.** *How much each kind of knowledge improves the ends of the distribution, against knowing only the time of day, by the congestion of the 30 minutes before. The score is the quantile loss, which is lowest for the true percentile and rewards limits that are both right and narrow; lower is better, and 0 is as good as the time of day alone. Lines are the typical (median) section. Every way uses the 200 past buses at the most similar value of what it knows. *The bus's own half hour*: the congestion the other buses of its own half hour showed, which is only known afterwards: no knowledge of the congestion could do much better.*

<sub>Data: [tails_ahead](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 3c670e2b4901</sub>

Unless the road was slow in the last half hour, knowing it adds almost nothing to the time of day. After a jam it does: with the last 30 minutes, the score at the slowest 5% is 24% better on the typical section, and at the slowest 1% 31%. Even knowing the bus's own half hour would give 35% and 41%. So most of what the congestion can tell us, the last half hour already tells.

> **Unless the road was slow, the last half hour adds almost nothing to the time of day.** ✓ holds

Looking further back doesn't help after a jam. At the slowest 5% the last 60 minutes give 17%, and the last 120 6%: they mix in buses from before the jam.

> **After a jam, the last 30 minutes say more about the slow end than a longer stretch of time.** ✓ holds

And the neighbours don't help. We added the last 30 minutes of the section before and of the section after. Section by section, the scores hardly move.

> **The sections before and after add almost nothing to the ends of the distribution.** ✓ holds

This agrees with [4.3](04-neighbours.md#43-or-is-it-the-hour), where the neighbour added almost nothing to the forecast of the middle.

**What this means.** From a section's own last half hour and the time of day, a simple family gives honest odds at both ends as long as the road isn't jammed: when it says 5%, it is about 5%. After a jam the odds are still about right with two lognormals (6.3% instead of 5%), but the limit itself is uncertain by tens of seconds. And knowing the distribution well doesn't make it narrow. After a clear half hour the slowest 5% are still 51 seconds or more above the median, and after a jam 185.

**What this does not show.** The odds are right on average over many days, and we haven't checked them on single bad days. Buses still stuck on the section are not counted, though a bus that should have arrived and hasn't is a sign of a jam ([7.6](#76-does-fresher-news-tell-us-how-congested-it-will-be) counts them). This is one section; for a ride, the sections have to be put together, and a slow bus tends to stay slow ([2.5](02-one-section.md#25-how-much-would-it-help-to-know-the-road)). The neighbours were tried only through the mean of their last 30 minutes, in one straight line; they might still matter in the places where a queue reaches back ([chapter 5](05-queues.md)). And on a clear road the fastest 1% and the fastest 5% begin only a few seconds apart (31 and 38 seconds), no more than our own errors in the stop times can be ([2.6](02-one-section.md#how-large-is-our-error-next-to-how-much-buses-differ)).

## 7.5 How long in advance do the buses help?

You asked how long in advance the buses on a section tell us more than the usual traffic at that time of day, and how much of the uncertainty they take away. This matters for planning: a passenger who leaves home now reaches most sections of the ride only later.

For every bus, we went back 10, 20, 30 minutes and up to three hours before it started the section. At that moment we looked at the buses that had finished the section in the last half hour. From how slow they were, what is usual at that earlier time, and what is usual when the bus itself comes, we gave its distribution, as in 7.4: the 200 most similar past buses of the section, on the other half of the days. We compared it with the distribution from the time of day alone, on the same buses.

![Figure 7.10. What the buses on a section tell about a later bus, by how long before it they were seen](figures/lead-time.png)

**Figure 7.10.** *What the buses on a section tell about a later bus, by how long before it they were seen. All panels show the typical (median) section. (a) How much better the score at the slowest 5% is than with the time of day alone; the score is the quantile loss of 7.4, and bands hold the middle half of the sections. The groups are made by what the buses showed at that moment: a congestion over 2.5 (512 sections), or a time over 1.6 times (368 sections) or under 0.8 of (1,987 sections) what is usual at that time of day. (b) After a heavy jam: where the fastest 5%, the median (circle) and the slowest 5% begin, as given by the time of day alone, as given with the buses seen, and as it was. The first two are the ranges given for the middle bus of the group; the last is over all buses of the group, whose jams were not all equally heavy, so it is somewhat wider. (c) After a heavy jam: the share of the buses later than the limit that 5% should pass. The buses at one lead are not those at another, but the two ways are always judged on the same buses, and each group has the same sections at every lead.*

<sub>Data: [lead_time](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code b0eb1eb4667e</sub>

### Most of the time, they don't

Over all buses, even the freshest look improves the score by only 1%. The road is usually as it usually is, and then the time of day already says it.

> **Over all buses, what the buses on the section show adds almost nothing to the time of day, however fresh it is.** ✓ holds

### After a jam, for about an hour and a half

It is different when the buses show something out of the ordinary. When they show a heavy jam, as they do before about 1.7% of the buses, the score is 23% better right away. Ten minutes later it is 14%, after half an hour 8%, after an hour 5%, and after two hours 1%.

> **After a heavy jam, the buses say more than the time of day for about an hour and a half, but more than half of the gain is gone after 20 minutes.** ✓ holds

What counts most is how unusual the road is. When it is over 1.6 times slower than usual for that time of day (before about 0.7% of the buses), the gain is 40% right away, 15% after half an hour and 10% after an hour. The other way round there is less to gain: when the road is clearer than usual, it is 3% right away and 1% after half an hour.

The gain doesn't fade because congestion stops mattering. If we knew the congestion of the bus's own half hour, the score would still be 32% better an hour after a jam, against 5% with what we saw. It fades because we don't know what the jam will do in the meantime.

### Do they take away uncertainty?

Not in the way one would hope. With the time of day alone, the slowest 5% after a heavy jam are expected from 308 seconds; with the buses just seen, from 377. That is a correction, and a needed one: 14.6% of the buses are later than the first limit, and 6.4% later than the second. Half an hour ahead it is 10.3% against 6.5%, an hour ahead 9.0% against 6.4%.

But the range doesn't become narrower. We moved both ends of each range to where they hold exactly 90% of these buses, and measured how wide it is then. It is 339 seconds with the time of day alone and 325 with the buses just seen; half an hour ahead, 284 and 283. The best single guess does get closer: right away it misses by 76.1 seconds on average instead of 90.6, and an hour ahead by 55.0 instead of 56.8.

> **After a heavy jam the buses put the range in the right place, but do not make it narrower.** ✓ holds

**What this means.** More than an hour and a half ahead, the buses now on a section add nothing useful to the time of day. For the next hour, live buses matter on the few sections that are jammed or unusually slow. There they warn us that the usual limit is too early. They don't make the ride more certain, because most of what is left is the difference between one bus and the next in the same jam. So a plan that must arrive on time should leave a larger margin there or avoid the section.

**What this does not show.** We used one number for what was seen, the mean of the buses of half an hour, and not whether the jam was growing or shrinking, nor the buses still on the section; [7.6](#76-does-fresher-news-tell-us-how-congested-it-will-be) adds both. The neighbours added almost nothing for the next bus (7.4), but we haven't tried them further ahead. A jam seen a while ago is judged on other buses than one seen just now, so the lines compare similar moments and not the same ones. And all of this is about one section.

## 7.6 Does fresher news tell us how congested it will be?

An hour after a heavy jam, what we see now improves the forecast by about 5%, and knowing the congestion the bus will really meet would improve it by about 32% ([7.5](#75-how-long-in-advance-do-the-buses-help)). You asked how to estimate that congestion. The first thing to try was news that we have and didn't use.

There are two kinds. The first is the **buses still on the section**. So far we counted a bus only once it had come out, so in a jam our news is minutes old. But a bus that entered 6 minutes ago and is still there already tells us that it takes more than 6 minutes.

![Figure 7.11. What we know of a section at one moment](figures/still-on-drawing.png)

**Figure 7.11.** *What we know of a section at one moment. The blue bus has come out, so its time is known. The red one hasn't, so we know only the least it can take.*

<sub>Illustration, no data.</sub>

To turn that into a number, we took the bus that had been on the section the longest, and asked how long the section's past buses took that also took at least that long. No threshold has to be chosen: a bus that has only just entered says nothing, and one that has been there for long says a lot. After a heavy jam there is a bus on the section in 62% of the cases.

The second is whether the jam is **growing or shrinking**: the buses of the last 15 minutes against those of the 15 minutes before.

We added both to what 7.5 used, and judged it the same way, on the same kind of groups and on days it wasn't learned from.

![Figure 7.12. What fresher news adds to the forecast, by how long before the bus the road was seen](figures/jam-ahead.png)

**Figure 7.12.** *What fresher news adds to the forecast, by how long before the bus the road was seen. The gain is how much lower the quantile loss at the slowest 5% is than with the time of day alone. *Average of the last 30 minutes*: the way of 7.5. *With the fresher news*: also the bus that has been on the section the longest, and the last 15 minutes against the 15 before. *If its own half hour were known*: the congestion that the other buses of the bus's own half hour showed, which nobody can know before. Lines are the typical (median) section, and the band is the middle half of the sections, for the fresher news. (a) After a congestion over 2.5, 559 sections. (b) When the buses took over 1.6 times what is usual at that time, 434 sections. (c) After a congestion of 1.8 to 2.5, 1,278 sections.*

<sub>Data: [jam_ahead](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 1792fe62c215</sub>

### For the bus that enters now, yes

After a heavy jam, the gain for a bus that starts the section now goes from 23% to 28%, and it is better on 88% of the sections. Knowing the congestion of its own half hour would give 35%. After unusual congestion it goes from 39% to 46%, of 51%.

> **Right after a jam, the buses still on the section and whether it is growing improve the forecast for the bus that enters now, on most sections.** ✓ holds

Each of the two helps by itself, and together they help more. We could see that best when the weights were learned only from the section's own jams: 25% without them, 29% with growing or shrinking, 29% with the bus still on the section, and 32% with both.

### Further ahead, no

Ten minutes ahead little of it is left: 16% instead of 15%. At twenty minutes it is 11% instead of 10%, and at an hour 5% and 5%, while the congestion the bus will really meet is still worth 32%. After unusual congestion the fresher news lasts a little longer: 21% instead of 17% at twenty minutes, and 16% instead of 15% at thirty.

> **From twenty minutes ahead, fresher news about the section adds almost nothing.** ✓ holds

**What this means.** Fresher news tells us better how the road is now, not how it will be. It is worth using for a passenger at the stop, or on a bus about to enter the section. For a plan made twenty minutes ahead or more, looking harder at the section itself doesn't help. If the congestion at that time can be known better at all, it must come from somewhere else: from how such jams went on past days at the same time of day, or from the sections further along the road.

**What this does not show.** We took the buses' places as known at once. In a live system the reports come late, and that would hurt the freshest news most. A bus can stay on a section because it broke down, or because our stop time is wrong, and we don't tell these from a jam. The two kinds of news enter as straight lines, one number each. And the 32% is not a promise: part of what a jam will do may not be knowable at all.

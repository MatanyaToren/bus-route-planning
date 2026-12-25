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

Section C shows something neither can follow. In slow traffic its buses come in separate groups. The groups are 120 seconds apart at a congestion of 1.8 to 2.2, and 120 seconds at 2.7 to 3.3.

> **On one of the three sections, buses in slow traffic come in groups two minutes apart.** ✓ holds

You asked what happened there. It is a traffic light. If buses wait one, two or three rounds of a light, their times differ by whole rounds. We checked it in three ways, on the 2,030 buses that came when the last 30 minutes were at 1.8 times the free road or more.

![Figure 7.7. Section C in slow traffic: the last 30 minutes at 1.8 times the free road or more](figures/light-groups.png)

**Figure 7.7.** *Section C in slow traffic: the last 30 minutes at 1.8 times the free road or more. (a) The travel times of the buses. (b) Whether the moments at which buses of one day reach a stop fall at the same point of a clock, for clocks of 50 to 180 seconds. (c) Where the buses stand: the time between two reports of a bus that are less than 15 metres apart, by the place on the section. The triangles are the traffic lights of OpenStreetMap; several at one junction are drawn one by one.*

<sub>Data: [light_groups](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code ce4284643b5d</sub>

First, the buses follow a clock of exactly 120 seconds (b). They reach both stops at the same points of it, and a clock of 118 or 122 seconds shows nothing. Buses report about once a minute, which could make a clock of 60 seconds, but not a stronger one of 120. Second, the map has lights on the section, the last of them from 398 metres on. Third, the buses stand right before those lights (c). On a clear road they stand 12 seconds on average, close to the last junction. In slow traffic it is 94 seconds, and the queue reaches back about 200 metres. A bus at the end of such a queue doesn't get through in one green, so it waits another whole round, and sometimes several.

> **On section C, the groups two minutes apart come from a traffic light with a round of 120 seconds.** ✓ holds

**What we do about it.** You decided to keep the lognormals here, for two reasons. The first is that the fit is not bad. The smooth curve runs through the middle of the groups, and its slow end comes out near the right place. At a congestion of 1.8 to 2.2 the slowest 5% of the buses took over 656 seconds, and two lognormals had said 647. At 2.7 to 3.3 it was 759, and they had said 840, which is on the careful side. One lognormal had said 550 and 819, so at the lower of the two levels it is too early.

The second reason is that the groups can't be used in advance. How many rounds a bus will wait depends on the queue it meets and on where in the round it arrives, and neither is known until the bus is very close. Before that, all we can give is the chance of each number of rounds, and the lognormal already gives about the same spread. This second reason is an argument and not a measurement. What the curve gets wrong is only the detail inside the range: it says that a time between two groups is as likely as one inside a group. How to take the light into account is left for later ([chapter 9](09-open-questions.md#93-what-we-still-dont-know)).

We had also tried a distribution made of a driving time and a whole number of rounds, on every section in a heavy jam ([2.4](02-one-section.md#would-a-distribution-with-a-heavier-end-do-better-in-a-jam)). It puts the start of the slowest 1% 54 seconds off on the typical section, against 68 for two lognormals, but it fits the buses as a whole better than two lognormals on only 32% of the sections, and is the best of all we tried on 13%. So two lognormals stay the better choice on most sections.

This does not show how common such sections are. This one was picked because its prediction was bad, and we haven't looked for the same clock and the same queue on the others. We also don't have the light's own timing, only the clock that the buses follow.

Three sections prove little, so here is the same check on every section with enough buses.

![Figure 7.8. Do the given shares come true? All sections, each measured by itself](figures/fits-ahead-all.png)

**Figure 7.8.** *Do the given shares come true? All sections, each measured by itself. Across: the share of the buses that should be beyond the limit. Up: the share that really were. (a) and (b) after a congestion under 1, (c) and (d) after one over 2.5; (a) and (c) are the fastest buses, (b) and (d) the slowest. Dots are the typical (median) section, and bands hold the middle half of the sections. The fits know only the last 30 minutes.*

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

![Figure 7.9. The error at the slowest 1%, by the congestion of the 30 minutes before](figures/slowest-ahead.png)

**Figure 7.9.** *The error at the slowest 1%, by the congestion of the 30 minutes before. (a) In seconds: dots are the typical (median) section, and the band is the middle half of the sections, for two lognormals. (b) The typical error as a part of the typical travel time at which the slowest 1% begin. The levels are not made of exactly the same sections: few sections have enough buses after a heavy jam.*

<sub>Data: [tails_ahead](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 3c670e2b4901</sub>

Up to a congestion of 1.8, two lognormals are 6, 5 and 8 seconds off at the three levels. The slowest 1% themselves move little there: they begin at 153, 169 and 204 seconds. So there is little for the forecast to get wrong, and the slow group takes care of the long slow side that one lognormal misses.

Above 1.8 the error goes up to 30 seconds and then to 52. That isn't only because everything takes longer in a jam. As a part of the travel time, the error goes from 4% to 9% and 10%. And these are typical sections. After a heavy jam, a quarter of the sections are over 111 seconds off, and a tenth over 212.

> **Up to a congestion of 1.8 the error of two lognormals at the slowest 1% hardly changes, and above it, it grows much faster than the travel time.** ✓ holds

### Which knowledge helps?

![Figure 7.10. How much each kind of knowledge improves the ends of the distribution, against knowing only the time of day, by the congestion of the 30 minutes before](figures/what-helps-ahead.png)

**Figure 7.10.** *How much each kind of knowledge improves the ends of the distribution, against knowing only the time of day, by the congestion of the 30 minutes before. The score is the quantile loss, which is lowest for the true percentile and rewards limits that are both right and narrow; lower is better, and 0 is as good as the time of day alone. Lines are the typical (median) section. Every way uses the 200 past buses at the most similar value of what it knows. *The bus's own half hour*: the congestion the other buses of its own half hour showed, which is only known afterwards: no knowledge of the congestion could do much better.*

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

![Figure 7.11. What the buses on a section tell about a later bus, by how long before it they were seen](figures/lead-time.png)

**Figure 7.11.** *What the buses on a section tell about a later bus, by how long before it they were seen. All panels show the typical (median) section. (a) How much better the score at the slowest 5% is than with the time of day alone; the score is the quantile loss of 7.4, and bands hold the middle half of the sections. The groups are made by what the buses showed at that moment: a congestion over 2.5 (512 sections), or a time over 1.6 times (368 sections) or under 0.8 of (1,987 sections) what is usual at that time of day. (b) After a heavy jam: where the fastest 5%, the median (circle) and the slowest 5% begin, as given by the time of day alone, as given with the buses seen, and as it was. The first two are the ranges given for the middle bus of the group; the last is over all buses of the group, whose jams were not all equally heavy, so it is somewhat wider. (c) After a heavy jam: the share of the buses later than the limit that 5% should pass. The buses at one lead are not those at another, but the two ways are always judged on the same buses, and each group has the same sections at every lead.*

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

**What this does not show.** We used one number for what was seen, the mean of the buses of half an hour, and not whether the jam was growing or shrinking, nor the buses still on the section; [7.6](#76-does-fresher-news-tell-us-how-congested-it-will-be) adds both. The neighbours added almost nothing for the next bus (7.4), and further ahead they don't help either, not even in a jam ([7.8](#78-can-we-tell-a-jam-that-lasts-from-one-that-clears)). A jam seen a while ago is judged on other buses than one seen just now, so the lines compare similar moments and not the same ones. And all of this is about one section.

## 7.6 Does fresher news tell us how congested it will be?

An hour after a heavy jam, what we see now improves the forecast by about 5%, and knowing the congestion the bus will really meet would improve it by about 32% ([7.5](#75-how-long-in-advance-do-the-buses-help)). You asked how to estimate that congestion. The first thing to try was news that we have and didn't use.

There are two kinds. The first is the **buses still on the section**. So far we counted a bus only once it had come out, so in a jam our news is minutes old. But a bus that entered 6 minutes ago and is still there already tells us that it takes more than 6 minutes.

![Figure 7.12. What we know of a section at one moment](figures/still-on-drawing.png)

**Figure 7.12.** *What we know of a section at one moment. The blue bus has come out, so its time is known. The red one hasn't, so we know only the least it can take.*

<sub>Illustration, no data.</sub>

To turn that into a number, we took the bus that had been on the section the longest, and asked how long the section's past buses took that also took at least that long. No threshold has to be chosen: a bus that has only just entered says nothing, and one that has been there for long says a lot. After a heavy jam there is a bus on the section in 62% of the cases.

The second is whether the jam is **growing or shrinking**: the buses of the last 15 minutes against those of the 15 minutes before.

We added both to what 7.5 used, and judged it the same way, on the same kind of groups and on days it wasn't learned from.

![Figure 7.13. What fresher news adds to the forecast, by how long before the bus the road was seen](figures/jam-ahead.png)

**Figure 7.13.** *What fresher news adds to the forecast, by how long before the bus the road was seen. The gain is how much lower the quantile loss at the slowest 5% is than with the time of day alone. *Average of the last 30 minutes*: the way of 7.5. *With the fresher news*: also the bus that has been on the section the longest, and the last 15 minutes against the 15 before. *If its own half hour were known*: the congestion that the other buses of the bus's own half hour showed, which nobody can know before. Lines are the typical (median) section, and the band is the middle half of the sections, for the fresher news. (a) After a congestion over 2.5, 559 sections. (b) When the buses took over 1.6 times what is usual at that time, 434 sections. (c) After a congestion of 1.8 to 2.5, 1,278 sections.*

<sub>Data: [jam_ahead](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 1792fe62c215</sub>

### For the bus that enters now, yes

After a heavy jam, the gain for a bus that starts the section now goes from 23% to 28%, and it is better on 88% of the sections. Knowing the congestion of its own half hour would give 35%. After unusual congestion it goes from 39% to 46%, of 51%.

> **Right after a jam, the buses still on the section and whether it is growing improve the forecast for the bus that enters now, on most sections.** ✓ holds

Each of the two helps by itself, and together they help more. We could see that best when the weights were learned only from the section's own jams: 25% without them, 29% with growing or shrinking, 29% with the bus still on the section, and 32% with both.

### Further ahead, no

Ten minutes ahead little of it is left: 16% instead of 15%. At twenty minutes it is 11% instead of 10%, and at an hour 5% and 5%, while the congestion the bus will really meet is still worth 32%. After unusual congestion the fresher news lasts a little longer: 21% instead of 17% at twenty minutes, and 16% instead of 15% at thirty.

> **From twenty minutes ahead, fresher news about the section adds almost nothing.** ✓ holds

**What this means.** Fresher news tells us better how the road is now, not how it will be. It is worth using for a passenger at the stop, or on a bus about to enter the section. For a plan made twenty minutes ahead or more, looking harder at the section itself doesn't help. If the congestion at that time can be known better at all, it must come from somewhere else: from how such jams went on past days at the same time of day, or from the sections further along the road. ([7.8](#78-can-we-tell-a-jam-that-lasts-from-one-that-clears) has since tried those: they don't help.)

**What this does not show.** We took the buses' places as known at once. In a live system the reports come late, and that would hurt the freshest news most. A bus can stay on a section because it broke down, or because our stop time is wrong, and we don't tell these from a jam. The two kinds of news enter as straight lines, one number each. And the 32% is not a promise: part of what a jam will do may not be knowable at all.

### What the formula has learnt

You asked what the formula of 7.5 and 7.6 actually is. For each section and each lead it is a straight line in the logs:

log(time of the bus) = a + b · log(last 30 minutes) + c · log(usual then) + d · log(usual of the bus)

Here *last 30 minutes* is the mean time of the buses that came out of the section in the half hour before the forecast is made, *usual then* is the usual time at the hour those buses drove, and *usual of the bus* is the usual time at the hour our bus will drive. The weights a to d are fitted by least squares on one half of the days, separately for every section and every lead, and judged on the other half. Nothing ties the weights of one lead to those of another.

The fitted weights turn out simple. From half an hour ahead, c is about −b, d is about 1 and a is about 0, on almost every section. Then the formula is a weighted mean, in the logs, of two forecasts: the usual time of the bus's hour, with weight 1 − b, and the last half hour moved to the bus's hour (as much slower than its usual as the last half hour was than its own), with weight b.

> **From half an hour ahead, the formula is a weighted mean, in logs, of the usual and of the last half hour moved to the bus's hour.** ✓ holds

![Figure 7.14. What the formula has learnt](figures/formula-weights.png)

**Figure 7.14.** *What the formula has learnt. (a) The weight b on the last half hour, by how long before the bus starts the section the road was seen, on the typical section (line) and the middle half of the sections (band): the 583 sections that jam (at least 300 buses seen after a congestion over 2.5 at that lead) and all 3,406. (b) In the sections that jam, how much slower than usual the buses were, against how much slower than usual the last 30 minutes were, in classes of the second (below 0.8, 0.8–0.9, 0.9–1.1, 1.1–1.25, 1.25–1.5, 1.5–2, 2–3, over 3), as the median over the sections with at least 100 buses in a class; both axes are in logs. Dotted: what the formula assumes, the last 30 minutes ÷ their usual to the power b, with the typical b of that lead.*

<sub>Data: [formula_day](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code e6427a0ef3fc</sub>

As expected, the weight moves from today to the usual as the forecast reaches further ahead. In the sections that jam, b is 0.41 for a bus that starts now, 0.30 ten minutes ahead, 0.16 an hour ahead and 0.05 three hours ahead. Over all sections it is smaller still: 0.10 ten minutes ahead and 0.06 an hour ahead. What surprised us is how small it is. If the road was twice as slow as usual in the last half hour, the formula expects the bus to be only 23% slower than usual ten minutes later, and 12% an hour later.

> **The weight on the last half hour falls with the lead, and an hour ahead it is small.** ✓ holds

One weight is a compromise between small and large deviations, and panel (b) shows that they behave differently. Ten minutes ahead, a road 4.1 times slower than usual is followed by buses 2.16 times slower than usual, while the formula says 1.52. In the logs the buses keep 55% of a deviation that large, and only 19% of one of 1.1 to 1.25 times the usual. Most small deviations are wobbles that are gone in minutes, and they are most of the buses, so least squares sets b by them. An hour ahead the difference is smaller: 24% against 14%.

> **A big deviation lasts longer than a small one, more than one weight allows.** ✓ holds

### A day when it fails

Averages over sections can hide the afternoons that matter most. The figure below shows the stretch of road of [figure 2.11](02-one-section.md#does-a-road-stay-the-same-for-a-while) on 15 December 2026, its three sections one by one, with what the formula and the 200 nearest past buses predicted for each bus 10, 60 and 120 minutes before it started the section.

![Figure 7.15. The travel time of every bus on the three sections of the stretch of figure 2.11 (Aluf Sade Street) on 15 December 2026 (dots), and what was predicted for it from what was known 10, 60 and 120 minutes before it started the section: the median and the range from the fastest 5% to the slowest 5% of the 200 past buses (on the half of the days that 15 December is not in) whose formula value was nearest (line and band), and the usual time of its half hour (dashed)](figures/formula-day.png)

**Figure 7.15.** *The travel time of every bus on the three sections of the stretch of figure 2.11 (Aluf Sade Street) on 15 December 2026 (dots), and what was predicted for it from what was known 10, 60 and 120 minutes before it started the section: the median and the range from the fastest 5% to the slowest 5% of the 200 past buses (on the half of the days that 15 December is not in) whose formula value was nearest (line and band), and the usual time of its half hour (dashed). Section 1 (a–c) starts at the stop אלוף שדה/כורזין, section 3 (g–i) ends at the stop מסוף אלוף שדה.*

<sub>Data: [formula_day](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code e6427a0ef3fc</sub>

On sections 2 and 3 the afternoon jam is far outside what was predicted. Between 15:30 and 17:30 the median bus took 9.3 minutes on section 2 and 7.3 on section 3. On section 2 the predicted median was 5.8 minutes ten minutes ahead and 3.4 an hour ahead, and 23%, 31% and 35% of the buses were slower than the predicted slowest 5%, ten, sixty and 120 minutes ahead. On section 3 it was 3% ten minutes ahead, but 27% and 37% an hour and two hours ahead. Over the whole day the same limits look fine: an hour ahead 5.6% of section 2's buses and 7.8% of section 3's were slower. The good day hides the bad afternoon.

> **On that afternoon, from an hour ahead, the slow limit failed in the jam though it held over the day.** ✓ holds

**Was it an unusual day?** Yes, but not a rare one. Between 15:30 and 17:30 the median bus took longer than on 93% of the 54 days on section 2, and than on 96% on section 3. Yet 4 other days on section 2 and 5 on section 3 came within 15% of it. The days are very different at this hour: on section 2 the median ranges from 1.9 to 10.8 minutes.

![Figure 7.16. The median travel time of the buses that started each section of the stretch of figure 2.11 between 15:30 and 17:30, on each of the 54 days (dots, spread a little up and down so that they don't hide each other), and on 15 December 2026 (red).](figures/formula-days.png)

**Figure 7.16.** *The median travel time of the buses that started each section of the stretch of figure 2.11 between 15:30 and 17:30, on each of the 54 days (dots, spread a little up and down so that they don't hide each other), and on 15 December 2026 (red).*

<sub>Data: [formula_day](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code e6427a0ef3fc</sub>

> **The day of the example was a bad afternoon on the two sections that jam, but not a unique one.** ✓ holds

**Why didn't the formula predict it?** For two different reasons, one far ahead and one close in time.

An hour ahead there was nothing to see. For the buses that started section 2 between 16:00 and 16:30, which took 10.8 minutes, the last half hour seen an hour before had taken 2.6 minutes, less than the usual 4.0 of their hour. The jam grew within that hour. Nothing on the section itself could have shown it, so the formula gave about the usual, and the 200 past buses with about the usual value were mostly ordinary afternoon buses.

> **An hour before, the jam on section 2 could not be seen on it.** ✓ holds

Ten minutes ahead the jam was plain to see, and the formula used little of it. For the buses that started between 16:30 and 17:00, which took 13.9 minutes, the last half hour had taken 10.0 minutes, against a usual of 3.3, and the formula said 5.0. On section 2 its weight on today is 0.42 ten minutes ahead, and that is right on average there: when the last half hour was 3.6 times its usual, the buses ten minutes later were 1.7 times theirs. Most jams on this section ease within minutes. This one did not, and the formula has no way of telling the two kinds apart.

**What this means.** Better weights would not fix this. Close in time we need to tell a jam that lasts from one that eases, for example by how long it has lasted and whether it is still growing, and a weight that grows with the size of the deviation (panel b) is a first step ([7.8](#78-can-we-tell-a-jam-that-lasts-from-one-that-clears) tries both, and only the growing helps, for minutes). Far ahead the knowledge is not on the section at all: it would have to come from the roads that feed it, or from past days whose afternoon began like this one. And where it can't be known, the distribution for that hour has to be wide enough to include days like this one: on section 2, one afternoon in about ten.

**What this does not show.** It is one day on one stretch, chosen because figure 2.11 had shown it, not at random; the rank of the day and the failure of the limit are measured, but how often such afternoons fail on other sections is not. The classes of panel (b) are formed by the last 30 minutes, which are noisy themselves, so part of the bending may come from that noise. The local times of the day are taken as Israel winter time.

## 7.7 Once a jam is there, how well do we predict?

You said what a prediction has to do. In ordinary traffic it only must not be worse than the base level, which we take to be the time of day alone. In an extreme jam, like the one of [figure 2.11](02-one-section.md#does-a-road-stay-the-same-for-a-while), it has to be much better, once the jam is there. So here we judge the two apart, and never as one average.

**A model made of congestion levels.** You also proposed how to do it. Split the congestion of a section into levels, give each level its own lognormal travel time, and let the road stay at a level for an exponential time before it moves to another. How a bus will do later is then a mixture of the lognormals, weighted by the chance that the road is at each level by then. After a long enough time the road can be several levels away, and the levels below normal count too.

We built that for each section by itself. The level can't be seen, only the buses can, so the model works out the chance of each level from every bus that comes out. How fast a level clears is learnt from the section's own days. How often the road goes up a level depends on the time of day, so that an average day comes out right. Our first version had nine levels, and its highest was everything over 3.5 times the free road. In the jam of figure 2.11 the last half hour reached 10 times the free road, so one lognormal had to cover everything from 3.5 up to there. The version shown here has eleven, with borders at 5 and 7 as well.

**How it was measured.** We took the 519 sections where buses met a congestion over 3.5 at least 60 times, on at least 10 days. A jam is *seen* when the buses that came out in the 30 minutes before the prediction took over 5 times the free road; that is known at that moment, so no model gains by always saying "slow". Every section is learnt on one half of the days and judged on the other. The ways are the time of day only, the formula of [7.6](#what-the-formula-has-learnt), and the levels.

**How a distribution is judged.** At first we compared the ways by how far the predicted median was from the bus. You said that this is the wrong measure, because we want to predict the distribution and not one number, and that is right: a prediction can have a good middle and wrong ends. So we judge every percentile that is predicted. At one percentile the error is the quantile loss of 7.4, in seconds, which is lowest for the true percentile. The *error over the whole distribution* is twice its average over 40 percentiles, from 1.25% to 98.75% (known as the continuous ranked probability score). A distribution pays both for being too wide and for buses that fall outside it, and the true one has the lowest error. That lowest error isn't zero, because buses differ. Beside it we look at the slow end alone, and at how many buses fall beyond the predicted limits.

### The days themselves

![Figure 7.17. The buses of section 2 of the stretch of figure 2.11 on 15 December 2026 (dots), and what was predicted for each of them, by the time it started the section](figures/extreme-section-2.png)

**Figure 7.17.** *The buses of section 2 of the stretch of figure 2.11 on 15 December 2026 (dots), and what was predicted for each of them, by the time it started the section. Rows: what was known 10, 30 and 60 minutes before. Columns: the time of day only, the formula of the last half hour, and the congestion levels. Line: the predicted median. Band: from the predicted fastest 5% to the slowest 5%. The day is predicted from the half of the days that it is not in.*

<sub>Data: [extreme_days](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code e6dd965d223e</sub>

![Figure 7.18. The same for section 3 of that stretch, on the same day.](figures/extreme-section-3.png)

**Figure 7.18.** *The same for section 3 of that stretch, on the same day.*

<sub>Data: [extreme_days](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code e6dd965d223e</sub>

![Figure 7.19. The same for section 2, ten minutes ahead, on the four other days with the most buses at over 5 times the free road.](figures/extreme-other-days.png)

**Figure 7.19.** *The same for section 2, ten minutes ahead, on the four other days with the most buses at over 5 times the free road.*

<sub>Data: [extreme_days](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code e6dd965d223e</sub>

On these days the levels follow the jam best. The table shows the buses before which a jam of over 3.5 times was already seen ten minutes ahead. The first number is the median, and the range in brackets goes from the fastest 5% to the slowest 5%, all in minutes. For the predictions these are the middle values of what was said for each of the buses.

| Section, day | The buses took | Time of day only | Formula | Levels, first version | Levels |
|---|---|---|---|---|---|
| 2, 15 December | 8.1 (2.3–18.2) | 2.6 (1.1–12.9) | 5.8 (1.3–13.5) | 5.3 (1.5–13.9) | 8.1 (1.8–16.5) |
| 3, 15 December | 7.0 (4.1–9.6) | 4.4 (2.3–7.3) | 6.5 (4.3–9.9) | 6.8 (3.7–11.1) | 6.9 (3.8–11.3) |
| 2, 8 November | 8.0 (1.2–13.0) | 3.0 (1.1–10.7) | 5.1 (1.2–12.0) | 5.0 (1.4–13.7) | 7.8 (1.7–16.5) |
| 2, 26 October | 4.9 (1.3–9.9) | 2.8 (1.0–8.3) | 3.5 (1.2–10.1) | 4.1 (1.2–11.7) | 4.5 (1.2–13.2) |
| 2, 12 October | 5.8 (1.2–13.3) | 3.1 (1.1–8.3) | 4.2 (1.3–13.3) | 5.4 (1.5–13.1) | 5.9 (1.5–16.1) |
| 2, 29 October | 7.6 (1.7–16.3) | 3.3 (1.1–12.9) | 5.8 (1.3–13.5) | 5.2 (1.4–13.8) | 7.1 (1.6–16.2) |

But these are the worst days, picked because they were the worst. On such a day a jam that is seen goes on, so whoever says "slow" is right. To see whether it holds elsewhere, we drew five more sections at random, out of the 181 that had at least 60 buses at over 5 times the free road on at least 10 days.

![Figure 7.20. The same, ten minutes ahead, for five sections drawn at random, each on its day with the most buses at over 5 times the free road](figures/extreme-random.png)

**Figure 7.20.** *The same, ten minutes ahead, for five sections drawn at random, each on its day with the most buses at over 5 times the free road. A: דרך ז'בוטינסקי/סוקולוב to דרך ז'בוטינסקי/הרב שך. B: ת.מרכזית תל אביב/דרך שלמה to ת. רכבת ההגנה/החרש. C: שדרות הרצל /אהרון בן יוסף to הרצל/מבצע קדש. D: הרי יהודה/עין שמש to יהודה הלוי/ישעיהו. E: גן הקופים/ארלוזורוב to ארלוזורוב/החשמונאים.*

<sub>Data: [extreme_days](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code e6dd965d223e</sub>

Here it is mixed. On section A nobody was close: the buses took 6.7 minutes, against 37 seconds on a free road, and the predicted medians were 0.8, 1.7 and 1.4 minutes. The buses were that slow nearly all day, which looks like a road closed or a detour. We haven't checked.

### All the days

![Figure 7.21. The three ways over all days, by how long before the bus the prediction was made, on the typical (median) section](figures/extreme-ways.png)

**Figure 7.21.** *The three ways over all days, by how long before the bus the prediction was made, on the typical (median) section. (a)–(c) A heavy jam was seen: 162 sections for a bus that starts now, 138 at two hours. (a) The error over the whole distribution. The buses at one lead are not those at another, so compare the ways at one lead, and not the leads. (b) How much lower the error on the slowest 5% (the quantile loss) is than with the time of day only; band: the middle half of the sections. (c) How many buses were slower than the predicted slowest 5%, which should be 5%. (d) As (b), in ordinary traffic: the last 30 minutes under 1.8 times the free road, on 518 of the same sections.*

<sub>Data: [extreme_jams](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code b57758b9cecc</sub>

Over all days, the picture of the worst days doesn't hold. Once a heavy jam is seen, both the formula and the levels give better distributions than the time of day, and about as good as each other. For a bus that starts now, the error over the whole distribution is 30% lower with the formula and 31% with the levels. Ten minutes ahead it is 19% and 16%, at 30 minutes 10% and 6%, and at an hour 4% and 0%.

The gain is larger at the slow end, which matters most for being late. The error on the slowest 5% is 42% lower with the formula for a bus that starts now, 29% ten minutes ahead, 17% at 30 minutes and 9% at an hour. With the levels it is 45%, 30%, 17% and 3%.

> **Once a heavy jam is seen, the formula is much better than the time of day for about half an hour.** ✓ holds

In seconds, ten minutes ahead, the error over the whole distribution is 118 with the time of day, 87 with the formula and 87 with the levels. Section 2 itself, over all its jams and not only the five days above, gives 147, 128 and 139 seconds.

> **Congestion levels do no better in a heavy jam than the formula, except for a bus that starts now.** ✓ holds

**The same buses, as they come nearer.** You asked how the error can get smaller further ahead, and pointed out that the leads are not of the same buses, so they can't be compared. That is right. In the figure above each lead has its own buses, and two hours after a jam was seen most of them drive after it has cleared. Only the ways at one lead can be compared there. To see what coming nearer is worth, we fixed the buses first, and then predicted all of them at every lead. The buses are picked by the jam that was seen before all these predictions were made, and not by what happened to them later.

![Figure 7.22. The predicted distributions on the same buses at every lead, on the typical (median) section](figures/same-buses.png)

**Figure 7.22.** *The predicted distributions on the same buses at every lead, on the typical (median) section. (a), (b) The error over the whole distribution, by how long before the bus started the prediction was made: the buses for which a jam of over 5 times the free road was seen 60 minutes before they started (146 sections), and 30 minutes before (144 sections). *If the level were known*: with the lognormal of the level that the other buses of the bus's own half hour showed, which nobody can know before. (c) The buses of (b), ten minutes before they started: how many of them were quicker than each predicted percentile. On the dashed line the distribution is right; under it, the buses were slower than predicted.*

<sub>Data: [same_buses](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 5ad73e152e0e</sub>

Now the formula gets better as the bus comes nearer, and the time of day stays where it was. For the buses of (a), the formula's error is 62 seconds an hour before, 60 at half an hour, 56 at ten minutes and 51 at the start, against 65 with the time of day.

> **Followed on the same buses, the formula's distribution gets better as the bus comes nearer, and that of the time of day doesn't.** ✓ holds

The slow end is where the time of day fails: 16% of the buses of (b) are slower than its slowest 5%. Ten minutes before, it is 8% with the formula and 5% with the levels. The levels pay for that with a wider range. From the fastest 5% to the slowest 5% they give 448 seconds, and the formula 386.

The limits differ more than the error does. Over all buses after a jam, 9.4% of the buses are slower than the formula's slowest 5% ten minutes ahead. With the levels it is 3.8%, a little too careful. With the time of day it is 21.0%.

Where the levels do help is the bus that starts now on a section with many buses. With over 300 buses a day, their distribution is better than the formula's on 69% of the sections, and with under 200 on 42%. Ten minutes ahead that is down to 48% and 24%. The levels use every bus as it comes out, so they need buses.

**In ordinary traffic**, the formula is no worse than the time of day on the typical section: 6% better on the slowest 5% now, 2% at half an hour and 1% at two hours. On the worst tenth of the sections the change at half an hour is −2% or worse, so it doesn't pass everywhere. The levels don't pass: −2% at half an hour and −2% at an hour, where minus means worse than the time of day, and −15% or worse on the worst tenth.

> **In ordinary traffic the formula is no worse than the time of day on the typical section, and the congestion levels are.** ✓ holds

### Can the start of a jam be known?

You said that we can't hope to predict the start of a jam, unless it is the same every day. Both parts hold. When the last half hour showed no jam (under 1.8) and the bus met one of over 3.5 an hour later, the formula's error over the whole distribution was 109 seconds and that of the time of day 109, so an hour before, the last half hour told nothing about it. And the same every day is rare. On 80% of the 491 sections, no half hour of the day has an extreme jam on half of the days or more. Of all the half hours in an extreme jam, 26% are at such a regular time.

> **On most sections, extreme jams don't come at the same time every day.** ✓ holds

**What this means.** The formula stays the way to beat. It passes on ordinary traffic on the typical section, and in a jam it is much better than the time of day for about half an hour. By the score over the whole distribution, the levels gain only for the bus that starts now. But their slow limit can be trusted more once a heavy jam is seen, and [7.10](#710-on-the-worst-sections-are-the-predictions-too-optimistic) looks at that on the worst sections.

**What this does not show.** The 519 sections are those that have extreme jams, so (d) says nothing about roads that never do. A jam is counted by the buses' own times, so a detour or a wrong stop time counts as one. The buses of one jam are alike, so what counts is the number of sections (152 at ten minutes) and of days, not of buses. Other ways to build the levels could do better; we tried two sets of borders and two rules for clearing (one level at a time, or several at once), and they came out alike.

## 7.8 Can we tell a jam that lasts from one that clears?

In 7.7 we see the jam and still have to give a wide range, because some jams go on and others clear. So we looked for a sign that tells them apart.

**How it was measured.** We took only the moments when a jam was seen, and fitted the formula again on those moments alone, on each section by itself. To have enough of them, it learns from every jam of over 2.5 times the free road, and is judged on those of over 5. Then we added one sign at a time:

- whether the jam is **growing**: the last 15 minutes against the 15 before,
- how long it has **lasted**: the time since the section was last under 1.8 times its free road,
- the **sections beside it**: the next one, the one before and the one two ahead, each as the last 30 minutes there against what is usual at that hour.

On a bad day all roads are slower, so a neighbour could seem to help only because the day is bad. As a check we added a section drawn at random in the same way.

![Figure 7.23. What tells a jam that lasts from one that clears, when a jam of over 5 times the free road was seen, by how long before the bus the prediction was made, on the typical (median) section of 161 (now) to 149 (an hour ahead)](figures/jam-signs.png)

**Figure 7.23.** *What tells a jam that lasts from one that clears, when a jam of over 5 times the free road was seen, by how long before the bus the prediction was made, on the typical (median) section of 161 (now) to 149 (an hour ahead). (a) How much lower the error over the whole distribution is when one sign is added to the formula learnt from jams only. (b) The error over the whole distribution; the buses at one lead are not those at another, so compare the ways at one lead. *If its own half hour were known*: with the congestion that the other buses of the bus's own half hour showed, which nobody can know before.*

<sub>Data: [jam_neighbours](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 5b07051c7e74</sub>

The sections beside the jam tell nothing. Ten minutes ahead the next section changes the error by −0.2%, the one before by −0.2%, and the random one by −0.1%. How long the jam has lasted adds 0.1%, as [3.7](03-days-differ.md#37-how-long-does-one-jam-last) led us to expect.

> **In a visible jam, the sections beside it tell no more about what comes next than a section drawn at random.** ✓ holds

Whether it is growing does help, but not for long: 3.5% for the bus that starts now, 0.8% ten minutes ahead and 0.0% at twenty.

> **Whether the jam is growing helps for the bus that starts now, and hardly from 20 minutes ahead.** ✓ holds

Learning from jams only, together with the growing, is a small step past the formula. Its error over the whole distribution is 82 seconds instead of 92 for a bus that starts now, and 83 instead of 84 ten minutes ahead, where it is better on 70% of the sections. Its limit is also nearer the truth: 6.3% of the buses are slower than the predicted slowest 5%, instead of 9.5%. From twenty minutes on there is little between them.

There is much more to gain in principle. If we knew the congestion of the bus's own half hour, the error ten minutes ahead would be 63 seconds, and an hour ahead 43 instead of 63.

**What this means.** In a jam, use the formula learnt from jams, with whether it is growing. Nothing else we have on the road and its neighbours tells how long the jam will last. Since that can't be known, the honest answer in a jam is a wide range, and a plan has to use its slow end.

**What this does not show.** We added each sign as a straight line with one weight. A neighbour could matter only at a few places, such as those where a queue backs up ([5.1](05-queues.md#51-are-there-places-where-a-jam-backs-up)), and the typical section would hide it. We looked at three sections along the bus's own road, and not at the roads that feed it. And we haven't tried days of the past that began alike.

## 7.9 Does the model of congestion levels work?

You asked whether the model of 7.7 works, and whether its time between levels is right. It has two parts, and they can fail separately: each level has a lognormal, and the road moves from level to level after exponential times. So we checked each part, and then both together, on the same buses at every lead.

![Figure 7.24. The parts of the model, on the typical (median) section](figures/level-parts.png)

**Figure 7.24.** *The parts of the model, on the typical (median) section. (a) The buses of each level, when the level is taken from the other buses of the same half hour: how many are slower or faster than the limits of that level's lognormal, learnt on the other half of the days. (b) The chance that the road is at another level in the next block of 10 minutes, by how long it has been at this one. With exponential times it doesn't depend on that. (c) What was seen after a block over 3.5 times the free road, and what follows from taking the 10-minute steps between levels one after the other, on 49 sections. Blocks have at least 4 buses.*

<sub>Data: [same_buses](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 5ad73e152e0e · [level_times](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 31de9cdf7ee5</sub>

**The lognormals.** Up to a congestion of 2.5 they are right: at 1.8 to 2.5, 5% of the buses are slower than the slowest 5%. In a jam their slow end is too slow. It is 3% at 2.5 to 3.5, 2% at 3.5 to 5 and 2% over 7.

> **If the level is known, its lognormal has the right slow end up to a congestion of 2.5, and one that is too slow above it.** ✓ holds

**The time between levels.** It is close to exponential. The chance to leave a level in the next 10 minutes hardly depends on how long the road has been there. It is high, 74% at 1.8 to 2.5 and 70% at 3.5 to 5, because the levels are narrow and the measured congestion wobbles. When the road leaves a level over 3.5, it goes down by one level in 46% of the cases and by two or more in 37%, so letting it skip levels was needed.

Taken one after the other, these steps say well how long a heavy jam lasts. After a block over 3.5, the road is still over 3.5 half an hour later in 26% of the cases, and the steps say 26%. After an hour it is 15% against 13%. But the way back to a clear road is slower than the steps say. An hour later the road is still over 1.8 in 53% of the cases, and the steps say 42%. So the level now is not all that matters: a road that comes from a heavy jam stays slow for longer than one that is at the same level on an ordinary day.

> **Exponential steps between levels say rightly how long a jam stays over 3.5, and clear the road under 1.8 too soon.** ✓ holds

**Together, on the same buses.** We took the buses for which a jam of over 5 times was seen an hour before they started, and predicted each of them four times. This is the error over the whole distribution ([the figure in 7.7](#all-the-days) shows it):

| Error over all percentiles (s) | 60 min before | 30 min before | 10 min before | As the bus starts |
|---|---|---|---|---|
| Time of day only | 65 | 65 | 65 | 65 |
| Last-half-hour formula | 62 | 60 | 56 | 51 |
| Congestion levels | 64 | 62 | 55 | 49 |
| If the level were known | 44 | 44 | 44 | 44 |

And this is how many of the same buses were slower than the predicted slowest 5%, which should be 5%:

| Slower than the slowest 5% | 60 min before | 30 min before | 10 min before | As the bus starts |
|---|---|---|---|---|
| Time of day only | 11% | 11% | 11% | 11% |
| Last-half-hour formula | 7% | 8% | 7% | 6% |
| Congestion levels | 4% | 4% | 5% | 4% |

As the bus starts, the levels give the better distribution, better than the formula's on 74% of the sections, though by a few seconds only. Ten minutes before they are even (51%), and from half an hour before the formula is better. The levels' slow limit is on the safe side at every lead.

> **On the same buses after a jam, the congestion levels give a better distribution than the formula when the bus starts, and a worse one from half an hour before.** ✓ holds

**What this means.** The parts are nearly right, and the model works for a bus that starts now. Further ahead it knows how many jams last, but not which ones. It also forgets the jam too quickly. The first can't be fixed with what we have on the section. The second can be tried: let the model remember that the road came from a jam, or that the day is a bad one.

**What this does not show.** That the quick forgetting is what makes the levels worse than the formula is our guess, not a measurement. The tables are of buses that start after a jam was seen, and say nothing of jams that nobody had seen yet. (c) rests on few sections, because a block needs 4 buses in 10 minutes, and those are the busiest roads. The levels of (b) and (c) are measured, with their wobble, while the model works with levels it can't see.

## 7.10 On the worst sections, are the predictions too optimistic?

You noticed that only the congestion levels didn't look too optimistic, and asked to look at the extremes only: the worst sections and the heaviest jams. In ordinary traffic the time of day is about the best we can do, so nothing here is about that.

**How it was measured.** We took the buses for which a jam of over 5 times the free road was seen 30 minutes before they started, on the 148 sections with at least 100 such buses on at least 10 days. The *worst sections* are the quarter of them where these buses lost the most time, 37 sections. On the typical one the free road takes 96 seconds, these buses typically took 399, and the slowest 5% took over 870. The same buses were predicted 30 and 10 minutes before they started, and as they started. Beside the time of day, the formula and the levels, we added the formula of [7.8](#78-can-we-tell-a-jam-that-lasts-from-one-that-clears) that learns only from past jams, because the ordinary formula learns mostly from ordinary buses.

![Figure 7.25. The travel times of the buses after a heavy jam was seen, and the distributions predicted for them ten minutes before they started, on the six sections where such buses lose the most time](figures/worst-distributions.png)

**Figure 7.25.** *The travel times of the buses after a heavy jam was seen, and the distributions predicted for them ten minutes before they started, on the six sections where such buses lose the most time. Bars: all these buses. Curves: the mean of the distributions predicted for the same buses, each learnt on the other half of the days. 1: דרך ז'בוטינסקי/סוקולוב to ת.רק''ל אהרונוביץ'/דרך ז'בוטינסקי. 2: יוסף לישנסקי/דוד סחרוב to בן גוריון/רבינוביץ. 3: ת.רק''ל יהודית/דרך מנחם בגין to ת.רק''ל קרליבך/דרך מנחם בגין A. 4: ת.מרכזית תל אביב/דרך שלמה to ת. רכבת ההגנה/החרש, which is section C of [7.4](#what-the-distributions-look-like). 5: דרך ז'בוטינסקי/אבן עזרא to דרך ז'בוטינסקי/הרב שך. 6: מתחם שרונה/אליעזר קפלן to ת. רכבת השלום. On section 1 all 1,034 buses are from 10 days, which looks like a long disturbance and not a daily jam.*

<sub>Data: [worst_jams](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 1d55e92c54d3</sub>

![Figure 7.26. The slow end of the same distributions: how many buses take longer than each time](figures/worst-slow-end.png)

**Figure 7.26.** *The slow end of the same distributions: how many buses take longer than each time. Where a curve is below the black line, the prediction is too optimistic. Dotted line: 5%.*

<sub>Data: [worst_jams](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 1d55e92c54d3</sub>

The next figure puts all the worst sections together, without mixing them. Every predicted distribution is cut into 20 parts that should hold 5% of the buses each, and we count how many really fell in each.

![Figure 7.27. Where the buses fell in their predicted distributions, on the 37 worst sections](figures/worst-within.png)

**Figure 7.27.** *Where the buses fell in their predicted distributions, on the 37 worst sections. Bars: the typical (median) section. Lines: the middle half of the sections. If the prediction is right, every bar is 5%. A high last bar means more slow buses than predicted.*

<sub>Data: [worst_jams](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 1d55e92c54d3</sub>

![Figure 7.28. The predicted slowest 5%, on the typical (median) section, by how long before the bus started: after a jam of 5 to 7 times (113 sections), of over 7 times (39 sections), and on the worst sections](figures/worst-limits.png)

**Figure 7.28.** *The predicted slowest 5%, on the typical (median) section, by how long before the bus started: after a jam of 5 to 7 times (113 sections), of over 7 times (39 sections), and on the worst sections. (a)–(c) How many buses were slower than it. (d)–(f) By how many seconds it would have to move to be right; below 0 it was too careful.*

<sub>Data: [worst_jams](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 1d55e92c54d3</sub>

What you saw holds on the typical worst section. The levels' distribution is close to right from end to end. Ten minutes before, 3.9% of the buses are slower than their slowest 5%, against 7.8% with the formula learnt from jams, 8.5% with the ordinary formula and 20.3% with the time of day. In seconds, the limit would have to move by −20, +54, +89 and +260, where plus means that it was too early.

> **On the worst sections, once the jam is seen, only the congestion levels put the slow limit about right; the other ways put it too early.** ✓ holds

But the levels aren't right everywhere. On 38% of the worst sections they too are too optimistic, for example on 4 of the figure above. And part of their safety is paid for with a wider range: 685 seconds from the fastest 5% to the slowest 5%, against 613 with the formula learnt from jams. Over the whole distribution the two are about equal: 125 and 119 seconds of error, against 162 with the time of day.

> **Over the whole distribution, the levels and the formula learnt from jams are about equal on the worst sections.** ✓ holds

**What this means.** When a heavy jam is seen, the levels are the way to give the slow limit, up to at least half an hour ahead. In 7.7 the levels gained only for the bus that starts now, but there we looked at the score, and here at whether the limit can be trusted, which is what a plan with a given risk needs. In ordinary traffic the time of day or the formula stays.

**What this does not show.** These buses start after a jam was seen. A jam that nobody has seen yet isn't covered, and there every way is too optimistic: of the buses that drove in a jam of over 5 times, 35% were slower than the levels' slowest 5% an hour before. (Those buses are picked by what happened to them, so part of that is unavoidable.) The worst sections were chosen by what the jams cost on all days, so their actual times may be a little high by chance. The buses of one jam are alike, so a section with buses from few days says little by itself.

## 7.11 Can we tell where the congestion goes next?

You asked whether we can predict the moves between congestion levels better if, besides the level now, we use the trend of the last buses, or the congestion of nearby sections.

**How it was measured.** Every ten minutes, on each of 3,862 sections, we asked what the congestion would be 10, 30 and 60 minutes later. Is a jam of over 3.5 times still there? Has a slow road (1.8 to 3.5) turned into a jam, or cleared? Has a clear road (under 1.8) become slow? For each question we predicted the chance, and judged it on days it was not learnt from by the log score, which is best for the true chance. We started with the level now and the usual of the hour, and then added one sign at a time: whether the last 15 minutes were slower than the 15 before, how long the bus that has waited longest has been on the section, the next and the previous section, and the mean of all sections within 1 km (66 on the typical section). On a bad day all roads are slow, so we also tried as many sections drawn at random from over 5 km away. How much weight a sign gets was chosen for each section on its learning days, so that a sign that tells nothing costs almost nothing.

![Figure 7.29. How well the next congestion level is predicted, on the typical (median) section](figures/level-moves.png)

**Figure 7.29.** *How well the next congestion level is predicted, on the typical (median) section. (a) Bars: with the level now and the hour. Diamonds: with all the signs added. (b) What each sign adds ten minutes ahead; lines hold the middle half of the sections.*

<sub>Data: [level_moves](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 979fc048cddd</sub>

The level now and the hour do tell something. For a jam of over 3.5 they lower the error of the chance that it is still there by 10.5% ten minutes later and 13.8% an hour later. For a slow road that turns into a jam it is 10.7% and 16.3%. But no sign adds to that. On the typical section the most that any of them changes, alone or all together, is 0.3%.

> **Where the congestion goes next is told by its level and the hour; the last buses' trend and the sections around add almost nothing.** ✓ holds

The sections nearby aren't quite useless. They do a little better than as many far ones, so they know something about this place. It is just too little to matter.

> **The sections within 1 km do know a little that far roads don't, ten minutes ahead.** ✓ holds

**What this means.** The trend and the neighbours won't tell us which jam will last. This agrees with [7.8](#78-can-we-tell-a-jam-that-lasts-from-one-that-clears), which asked the same about the travel times. So the model keeps what it has, the level and the hour, and gives a range that is wide enough.

**What this does not show.** Our first try of this test added all the signs with full weight, and even random sections made it 1 to 4% worse. That was the noise of learning from few cases, and the reason for choosing the weight. Few sections have enough heavy jams to be asked: 140 at ten minutes and 74 at an hour. On some sections a sign does help, but we haven't tested whether these are more than chance would give. Each sign enters as a straight line, and we haven't followed the roads that feed a jam one by one.

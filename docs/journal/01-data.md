<!-- Built by analysis/journal.py from source/01-data.template. Change that, not this. -->

# 1. The data

## 1.1 How do we know when a bus was at a stop?

We don't, exactly. Buses report where they are about once a minute, not when they reach a stop. So we take the report just before the stop and the one just after it, and assume the bus drove at a steady speed in between. If it was already standing at the stop when it reported, we take the time of that report, which can be too late ([2.7](02-one-section.md#is-it-our-own-stop-times)). That gives us a time for 88% of the planned stops.

![Figure 1.1. One bus ride of line 64 on 15 December 2026, with the stop times worked out from its reports](figures/ride.png)

**Figure 1.1.** *One bus ride of line 64 on 15 December 2026, with the stop times worked out from its reports. (a) The whole ride. Each blue dot is a position the bus reported, given as the distance along its route; the grey line joins the reports. Each red diamond is a stop of the ride, placed at the time we estimated for it from the report before the stop and the report after it, assuming the bus drove at a steady speed in between. The shaded strip is the part shown in (b). (b) Five stops of the same ride, enlarged. The thin horizontal lines mark where the stops are along the route.*

<sub>Data: [foundations](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code cec2731afbb4</sub>

## 1.2 How far off are these times?

To find out, we play a trick. We hide one report, work out from its two neighbours when the bus should have been there, and compare that with the real time.

![Figure 1.2. How far off a time worked out between two reports is, tested on reports whose real time we know](figures/hidden.png)

**Figure 1.2.** *How far off a time worked out between two reports is, tested on reports whose real time we know. We hid one report at a time, estimated from the report before it and the report after it when the bus was at that place, assuming a steady speed, and compared the estimate with the real time of the hidden report. The test used 94,606,714 hidden reports on the days we kept. (a) How the hidden reports divide by the time between the two reports around them. (b) The error of the estimate, in seconds on a log scale, by the same time between the two reports. *Median*: half of the errors are smaller than this. *90th percentile*: nine errors in ten are smaller than this. Each point is the median over the days of that day's value. The numbers next to two of the points are the ones quoted in the text.*

<sub>Data: [foundations](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code cec2731afbb4</sub>

Around a real stop, the two reports are about a minute apart. In that case (45–75 s) we are off by less than 7 seconds half of the time, and by less than 21 seconds nine times out of ten.

> **For a bus that drives past, nine out of ten stop times are less than about 20 seconds off.** ✓ holds

This only tells us about buses that were moving, because only then does a report give the exact time at a place.

### Buses seen standing at a stop

Often the first report at a stop finds the bus already standing there. Then all we know is that it arrived somewhere between that report and the one before, which can be a minute earlier. Until 18 December we took the time of the report at the stop. That's too late whenever the bus had already been waiting, and it moves the waiting from the next section into this one.

Now we assume that the bus kept the speed it had between the two reports before, and then braked to a stop at 1.2 m/s². We do this only when the bus reports a speed of 0 at the stop. A bus that is still rolling when it's seen there has just arrived, and we keep the time of that report. We also never put the arrival later than the report at the stop. Any stops it drove past on the way there, including the first stop of its ride, are timed with the same speed, so the stops keep their order.

No bus reports often enough to show the real arrival, so we can't test this the way we tested moving buses. But there's something a right time has to do. On the same section, in the same half hour of the same day, a bus that happens to be seen standing at the stop at the end of the section shouldn't take longer to get there than the others. Waiting at that stop belongs to the next section, which counts from arrival to arrival. We compared the two kinds of bus on each section by itself, over 7 days.

![Figure 1.3. Whether buses first seen standing at a stop get a stop time that is too late, with the old and the new way of timing them](figures/arrivals.png)

**Figure 1.3.** *Whether buses first seen standing at a stop get a stop time that is too late, with the old and the new way of timing them. For each section, we compared the buses first seen standing at the stop with the other buses of the same section, half hour and day, and averaged that difference in seconds over the section's half hours. This is the *extra time* on the horizontal axis. Each section counts once. A section needs at least 20 half hours that have both kinds of bus, which leaves 6,399 sections in (a). Differences beyond ±60 s are counted in the outermost bars. *Old stop times*: the time of the first report at the stop. *New stop times*: the bus is taken to have kept the speed it had before and then braked at 1.2 m/s². The dotted lines are the medians over the sections, in the colour of their stop times. (a) The section that ends at the stop where the bus was seen standing. With right stop times the extra time here is about 0, since waiting at the stop belongs to the next section. (b) The section that starts at that stop, which includes the waiting.*

<sub>Data: [arrivals](README.md#where-the-numbers-come-from): 7 days, 2 December to 17 December 2026, code df3912879c4f</sub>

With the old times, the buses seen at the stop took 8.6 seconds longer on the typical section. With the new ones it's 1.1 seconds. The next section now takes 13 seconds longer for them, which is about how long they waited. That's what we'd expect: a bus that is caught standing at a stop is often one that stands there a long time.

> **Buses first seen standing at a stop no longer look slower on the section before it.** ✓ holds

This check takes it that buses seen standing should take no longer than the others on the section before. But a bus caught standing is more often one that stands long, and such buses may be a little slower on the road too ([2.8](02-one-section.md#28-what-makes-one-bus-slower-than-the-next) finds that a bus long after its line's last one is slower on the road as well). So the right difference is probably a few seconds above zero, and a correction that brings it to zero may go slightly too far.

The new times are still not exact. On a quarter of the sections the difference is under -4 seconds, and on another quarter over 5. A typical section's own error is about 3 seconds, so part of that spread is real. Where a bus drove fast and then met a queue before the stop, the new time is too early.

### Right on average, but less sure for one bus

While running everything again we saw that buses of the same half hour now differ more from each other than before. Is that the correction? It could be, because it's a guess about each bus: one that met a queue did not keep its speed, and is now put at the stop too early. The longer the time between its reports, the further off that guess can be. So we took the same buses on the same sections, once with the old times and once with the new ones, each section by itself.

![Figure 1.4. What the correction of stop times does when reports come close together and far apart, over 7 days](figures/arrivals-cost.png)

**Figure 1.4.** *What the correction of stop times does when reports come close together and far apart, over 7 days. (a) How much longer buses seen standing at the end of a section take than the moving buses of the same half hour and day, as in the figure above, by the time between the two reports around that stop. With right stop times it would be about 0. (b) The spread between buses of the same half hour and day with the new times, divided by the spread of the same buses with the old times; the spread is the standard deviation in seconds, and the classes go by the longer gap between reports at the section's two ends. 1 means no change. In both, the dot is the median section, the thick bar the middle half of the sections, and the thin line 80% of them.*

<sub>Data: [arrivals](README.md#where-the-numbers-come-from): 7 days, 2 December to 17 December 2026, code df3912879c4f</sub>

The correction does what it should at every gap. Where reports come over two minutes apart, standing buses used to take 31 seconds too long on the typical section, and now it's 2. But the price is there too. With the new times the spread between buses is 7% larger on the typical section, 4% where reports are at most 75 seconds apart, and 20% where they are over two minutes apart. It's larger on 83% of the sections.

> **The corrected stop times are right on average, but make single buses look more different, most where reports are far apart.** ✓ holds

Some of that could be real: waiting that was hidden before now counts in the right section. But not all of it. With long gaps, a bus that looks slow on one section tends to look fast on the next one, and that only happens when the time at the stop between them is wrong ([2.6](02-one-section.md#26-are-we-just-seeing-our-own-timing-errors)).

**What this means.** We keep the new times, because the old ones were wrong on average, and that would go into every section's usual time. But a single stop time after a long gap can be far off. This is one more reason to give the model the uncertainty of each stop time, and to let it grow with the gap.

All the results in this journal were made again with the new times. Where that changed a conclusion, it's in the [corrections](08-corrections.md).

### Buses that waited between two reports

You asked whether stop times are also wrong when no report finds the bus standing. Between two reports we assume the bus drove at a constant speed along its route. If it waited somewhere in between, at the stop or at a light, that waiting is spread evenly over the whole stretch, and the arrival can come out too late.

You also suggested a window for each arrival. Say the last report before the stop is dA metres before it, at speed vA, and the first report after it is dB metres past it, at speed vB. If the bus never drove faster than those speeds, it reached the stop no earlier than dA/vA after the first report, and no later than dB/vB before the second. Whatever lies between is time that driving at those speeds does not explain.

We tried both ideas on the last 7 ordinary days. The window turned out to be of little use. For 46% of the arrivals of moving buses, the report before the stop has a speed of 0, so the window has no start. Where it has one, it is impossible in 37% of cases: its start comes after its end, because the bus did drive faster than the speed it reported. A reported speed is one moment, and buses speed up and slow down all the time. Where the window does hold, it is 18 seconds wide at the typical stop, and our time is 9 seconds after its start.

A cleaner test uses reports that happen to catch the bus at a stop, 2,848,452 of them. We hide such a report and work out the arrival from the reports on either side, as we always do. If the hidden report finds the bus standing, a right arrival must come before it. If it finds the bus rolling past, a right arrival is about at that moment. Hiding a report makes the gap twice as long as usual, about 133 seconds, so the errors here are larger than in ordinary use.

![Figure 1.5. How far off an arrival is when the bus may have waited between two reports](figures/stop-bounds.png)

**Figure 1.5.** *How far off an arrival is when the bus may have waited between two reports. A report that caught the bus at a stop is hidden, and its arrival is estimated from the reports on either side. *Constant speed*: the bus drove at one speed between those two reports, as we assume everywhere. *Kept its reported speed*: it drove at the speed it reported in the report before the stop until it got there. (a) Hidden reports that found the bus standing at the stop: a right estimate is at or before 0, and the shaded part is impossible. (b) Hidden reports that found the bus rolling past the stop: a right estimate is near 0. Estimates outside -55 to 115 seconds are not drawn. (c) The window of each arrival, from the speeds reported before and after the stop, for arrivals where it holds: its typical (median) width at each stop that has at least 30 such arrivals. Each stop counts once.*

<sub>Data: [stop_bounds](README.md#where-the-numbers-come-from): 7 days, 2 December to 17 December 2026, code a10ce3014b9e</sub>

With constant speed, 39% of the buses that were standing at the stop get an arrival after the moment they were already there. So our times do run late when a bus waited. For buses rolling past, constant speed is about right: the median error is 3 seconds, and the middle half of the errors lie between -11 and 16 seconds. Keeping the reported speed fixes the first case (15% too late) but spoils the second: its median error is -10 seconds (too early), and a tenth of its estimates are over 74 seconds late. No single rule is right in both cases, and we can't tell from the reports which case we are in.

> **A bus that waited between two reports gets a stop time that is often too late.** ✓ holds

**What this means.** The waiting at a stop belongs to the section that starts there. When the arrival comes out late, part of that waiting moves into the section before. Sections that end at busy stops look a little slower, and the next ones a little faster. Whole rides are not affected, because the time only moves from one section to the next.

**What it does not show.** We don't know how much earlier the standing buses really arrived, only that they were already there. And this test has gaps twice as long as usual.

**Decision (18 December 2026).** We keep constant speed between reports, which is simple and right for buses that drive through. Instead, the model will treat each stop time as uncertain, with the size of that uncertainty measured from the data.

### What distribution does the true stop time follow?

To carry the uncertainty of a stop time into the model, we need its distribution. You asked which family of distributions fits best, and then whether a Poisson, an exponential or a lognormal would do, and you asked to see the histograms. You also asked to do this for single stops, without mixing them. Our first answer had put all stops together, so this is a new one.

The bus reached the stop after the report before it and before the report after it, so the true arrival lies somewhere in that gap. Constant speed gives one moment in the gap. The question is how far from that moment the bus really came, and how often.

We use the same trick as above: hide a report that caught the bus at the stop, and look at the gap that is left, here about two minutes (105 to 135 seconds). If the hidden report finds the bus rolling past, we know its true arrival. If it finds the bus standing, we only know that it arrived before that report. We looked closely at four stops, chosen by a rule and not by how they look: the stop with the most cases, and, among the stops with at least 3,000 cases, those where buses are caught standing rarely, typically and often.

![Figure 1.6. What the hidden reports say at four stops, one column per stop, when the two reports around the stop are about two minutes apart](figures/stop-error-data.png)

**Figure 1.6.** *What the hidden reports say at four stops, one column per stop, when the two reports around the stop are about two minutes apart. The horizontal axis is the time after (positive) or before (negative) the moment that constant speed gives, which is the red line. (a)–(d) Buses rolling past when the hidden report was made, so this is their true arrival. (e)–(h) Buses standing at the stop at that moment. They had arrived earlier, so this is the latest they can have come. From left to right, the stops have 29,261, 3,418, 7,400 and 4,937 cases, of which 77%, 56%, 76% and 89% were standing. Cases outside the drawn range are not shown.*

<sub>Data: [stop_error](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 31ada6a28dc8</sub>

The stops don't look alike. Where constant speed is right on average at one, buses come half a minute earlier at another.

We then fitted six families to each stop by itself. Each is confined to the gap, because the bus can't have come before the first report or after the second. Each is fitted to both kinds of case at once: the exact arrivals, and the ones where we only know the latest moment. We fit on half of the days and judge on the other half, both ways round. The Poisson isn't among them because it counts things (0, 1, 2 buses), while an arrival can be at any moment. The continuous distribution that goes with it is the exponential, which is here.

![Figure 1.7. Six families of distributions fitted to the true arrival at the same four stops, for gaps of about two minutes](figures/stop-error.png)

**Figure 1.7.** *Six families of distributions fitted to the true arrival at the same four stops, for gaps of about two minutes. *Estimated from the data*: the histogram that makes all the cases together most likely, the exact arrivals and the ones with only a latest moment, without assuming any family. Where nearly all buses were standing, as in (d), few cases say when a bus really came, so this histogram is uncertain itself. The curves are the families, each fitted to the stop's own cases. A curve can have two bumps because a stop doesn't always lie at the same place between the two reports.*

<sub>Data: [stop_error](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 31ada6a28dc8</sub>

![Figure 1.8. The same at every stop that has at least 600 cases at gaps of about two minutes: 3,502 stops, each fitted by itself](figures/stop-error-stops.png)

**Figure 1.8.** *The same at every stop that has at least 600 cases at gaps of about two minutes: 3,502 stops, each fitted by itself. (a) How much better or worse each family is than the truncated normal on days it was not fitted to: the difference in log-likelihood per 1,000 cases, where higher is better. The grey marks are the four stops of the figures above. (b) The family that does best at each stop, as a share of the stops. (c) How much earlier than constant speed the bus came on average at each stop, by the truncated normal fitted there. (d) The spread (standard deviation) of the true arrival at each stop, by the same fit.*

<sub>Data: [stop_error](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code 31ada6a28dc8</sub>

A mixture of two truncated normals is the best family at 69% of the stops, but it wins by very little. The plain truncated normal is close to it almost everywhere. The lognormal is the best at 10% of the stops and clearly worse at many others. The exponential is the worst nearly everywhere: it says that the likeliest moment is right after the first report, and that isn't what buses do.

> **At nearly every stop, a truncated normal describes where in the gap a bus really arrived almost as well as anything we tried.** ✓ holds

None of them is perfect. At some stops the histogram has a narrower peak than any of the curves.

What matters more than the family is that stops differ. On the typical stop the bus came 14 seconds earlier than constant speed says, but on a tenth of the stops it's less than 2, and on another tenth over 29. These differences are real: between two halves of the days they repeat, with a spread between stops of 10 seconds, against 1 from chance. Around its own average, the arrival at one stop has a spread of 16 seconds on the typical stop, and between 10 and 21 on 80% of them.

> **How early buses really arrive, compared with constant speed, is different from stop to stop.** ✓ holds

Part of the reason is how often buses stand there. The more of a stop's buses are caught standing, the earlier they really came. The rank correlation is 0.42. That makes sense: a bus that waits at the stop spends part of the gap there, and constant speed spreads that waiting over the road before it.

> **Where buses are more often caught standing, they really arrived earlier than constant speed says.** ✓ holds

**Does the error grow with the gap?** In the first version we said it does, in proportion, by comparing all cases at one minute with all cases at two. Stop by stop we can't say. Only four stops have enough cases at both gaps, because few buses report twice a minute. More indirectly, [2.6](02-one-section.md#26-are-we-just-seeing-our-own-timing-errors) shows that errors are larger where the gap is longer.

**What it does not show.** A report is more likely to catch a bus at the stop when the bus stands there for long, so waiting is more common here than among all buses. The shape can be used, but the real shift at an ordinary stop time is probably smaller. And all this is for gaps of two minutes, while the usual gap is about one.

**What this means for the model.** A stop time can be described by a truncated normal between its two reports, with its own shift and spread at each stop. One shift for all stops would be wrong by tens of seconds at some of them.

## 1.3 Which days did we use?

We used 54 days, Sunday to Thursday, from 6:00 to 23:00. Together they have 58 million cases of a bus driving a section.

We collected 7 more days and dropped them. One is in Hanukkah, when traffic is different. Another, 27 October, was [election day](https://www.i24news.tv/en/news/israel-election-s-2026/artc-israel-s-public-transportation-will-be-free-on-election-day), a day off with fewer rides. The others had hours with a lot of data missing, and that would make some hours and days look different when they aren't. We dropped a day if, for any three hours, more than 15% of the usual rides or stop times were missing.

| Day we dropped | Rides in its worst three hours | Stop times in its worst three hours |
|---|--:|--:|
| Tue 27 Oct 2026 | 66% of the usual | 100% of the usual |
| Wed 28 Oct 2026 | 98% of the usual | 76% of the usual |
| Wed 18 Nov 2026 | 78% of the usual | 45% of the usual |
| Thu 19 Nov 2026 | 0% of the usual | 2% of the usual |
| Mon 23 Nov 2026 | 98% of the usual | 83% of the usual |
| Sun 29 Nov 2026 | 76% of the usual | 67% of the usual |
| Thu 10 Dec 2026 (Hanukkah) | – | – |

![Figure 1.9. How much data each day we collected has, and which days we used](figures/days.png)

**Figure 1.9.** *How much data each day we collected has, and which days we used. (a) The number of bus rides in the data. (b) The share of the planned stops of those rides that got a stop time. *Used*: the 54 days used in all the measurements. *Left out*: the 7 days we dropped; the table above gives the reason for each.*

<sub>Data: [foundations](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code cec2731afbb4</sub>

![Figure 1.10. The same data by hour of the day, on the 54 days we used](figures/timed-by-hour.png)

**Figure 1.10.** *The same data by hour of the day, on the 54 days we used. Each ride counts in the hour it starts. (a) The number of bus rides that start in each hour. (b) The share of the planned stops of those rides that got a stop time. The line is the median day, and the band holds 80% of the days, from the 10th to the 90th percentile. In (a) the days are so alike that the band is hidden behind the line.*

<sub>Data: [foundations](README.md#where-the-numbers-come-from): 54 days, 2 September to 17 December 2026, code cec2731afbb4</sub>

Keep in mind that this is all autumn and early winter, with no Fridays, Saturdays or holidays. We didn't collect the days around the autumn holidays, so there is a gap there. All the days are listed in the [appendix](10-days.md).

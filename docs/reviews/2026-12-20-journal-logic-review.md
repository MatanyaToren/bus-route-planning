# Review of the research journal: does the analysis support the conclusions?

20 December 2026. Read: `docs/journal/README.md`, chapters 1 to 10, the figures that carry an argument, and saved numbers in `docs/journal/results/*.json` where a number needed checking. No code was read. This review is about logic only: whether each conclusion follows from its measurement.

## The pattern behind the most serious findings

"Congestion" of a half hour is worked out from the travel times of the buses in that same half hour. So it is not a cause that we observe separately. It is the result itself, known only when the half hour is over.

Sorting buses by it is fine for one purpose: describing how single buses spread around the level of their half hour. It goes wrong in three other uses, and the journal makes all three:

- as evidence that "the traffic, not the hour" is what matters (findings 2, 4, 10),
- as the yardstick for forecasts that could not know it (finding 1),
- as if one class, "over 2.5", were one state of the road (finding 3).

Findings are ordered by how much they matter for the risk of being late and for the planned forecast. There are 14 numbered findings and a short list of smaller points.

---

## 1. Limits are judged after sorting the buses by how the half hour turned out

**Where.** 2.9, "Can we say in advance where the limits are?", Figure 2.33. README summary, seventh point. Conclusions table.

**The claim.** "A limit learnt from the hour of the day fails in heavy congestion, and one from the last buses before it fails less." In half hours over 2.5, 19% of the buses pass the hour's limit and 13% pass the last buses' limit, "instead of 5%". "Only the level of the half hour, known afterwards, gets it right (5%)."

**The problem.** The buses are sorted by the congestion of their own half hour, which is the outcome. Then we count how many passed a limit that did not know that outcome.

Any honest 95% limit must be passed by more than 5% of the buses in the half hours that turned out worst, and by fewer than 5% in those that turned out best. That is what a limit is. Over all buses the hour's limit is right: the saved results give 4.7%, 4.8%, 5.3%, 6.5%, 9.4% and 19% from the clearest class to the most jammed, which fits about 5% over all buses, because most buses are in the clear classes. So the hour's limit does not "fail". It is passed mostly on bad half hours, as it must be.

The 5% for "the level known afterwards" is true by construction. The limit is learnt from buses in half hours over 2.5 and judged on buses in half hours over 2.5.

So this figure cannot rank the limits. The comparison of 19% with 13% does say that the last buses know something the clock does not. But it does not say how much better the limit is for a passenger, because both are right on average and the figure does not show how high each limit has to be.

**Why it matters.** This is the journal's main evidence on the central design question: how much does live data improve the slow limit over the clock alone? It is not answered. The README sentence reads as if limits from the hour are wrong by a factor of four, which would be a reason to distrust any plan made in advance. That does not follow.

What the numbers do show is different and worth saying plainly: lateness comes in clumps. Most of the buses that pass a limit do so in the same few jammed half hours. That matters for a passenger, but it is a statement about how risk is spread over days, not about a limit that fails.

**What would settle it.**
- Sort the buses by what the forecast knew, not by the outcome: by the height of the limit itself, or by the congestion the last buses showed. Then check the 5% in each group. (Chapter 7.2 does this correctly for the fixed margin.)
- To compare the clock with the last buses, use one score that rewards a limit for being both right and low, on each section, in seconds. For example: at equal 5% over all buses, how many seconds above the median each limit sits on average, and the average number of seconds by which late buses pass it.
- Show the clumping directly: what share of all buses that pass the hour's limit fall on the worst tenth of the days.

**Confidence.** High.

---

## 2. "It's the traffic, not the hour" is true by construction

**Where.** 2.2, Figures 2.5 and 2.6. README, first point. 9.1. Three rows of the conclusions table.

**The claim.** "The median changes by 41% between the fastest and the slowest hour. But once we compare roads that are equally congested, morning, midday and afternoon are within 3% of each other. So it's the traffic." And: "To find half hours of other days that are like a heavily jammed one, look for the same congestion and not for the same time of day."

**The problem.** In Figure 2.5 a bus is put in a class by the median travel time of the other buses of its half hour. Then we look at its own travel time. A bus is like the other buses of its half hour, so its median must land near the class value, at 8:00 and at noon alike. No result of this measurement could have come out as "it's the hour". If the hour itself slowed buses, it would slow the other buses too, and be counted as congestion.

The second part has the same shape. Half hours are picked because they were over 2.5. Their own travel times are then compared with other days at the same time of day (68 seconds quicker) and with other half hours that were also over 2.5 (shift 0). Picking half hours for being slow and finding that the average half hour is quicker is selection on the result. Finding that other slow half hours are equally slow is the definition of the class. The journal notes that the zero shift is by construction, but the whole comparison is.

The spread in panel (d) does not rescue it. At the same congestion, half hours still scatter by 49 seconds over 2.5 and by 7 seconds under 1.1. Those sizes are set by how wide the classes are ("over 2.5" runs up to 15). And the time-of-day figure next to them (51 and 4 seconds) is the spread among half hours that were all picked from the same outcome class, so it is squeezed by the same class limits. Neither number is the error someone would make by using the time of day.

Where the journal does test the hour against something that is not the outcome itself, the hour keeps mattering:
- 4.3, panel (b): knowing only the hour predicts a section better than knowing only its neighbour's congestion, at every level below 2.5.
- 3.4: after the same congestion now, the road an hour later differs between morning and afternoon (49% against 61% still jammed).
- 2.5: on the typical section the half hour of the day removes 8% of the variance and the level of the half hour, known afterwards, only 6%.

**Why it matters.** This is the first line of the summary and the basis for the verdict on the starting guess. What the data support is narrower: once we know how a half hour turned out, the clock adds little about single buses in it. That is useful for describing buses on a known road. It says nothing about what the clock is worth before the half hour, and that is the question for a plan made in advance.

The automated checks for these conclusions cannot fail (medians "less than 8% apart"; "the same congestion is closer on over 80% of the sections"). They will stay green whatever days are added.

**What would settle it.** Ask the question with a congestion that is known before the bus: the level shown by the buses of the previous half hour, or of the last few buses. Then compare, section by section and in seconds, how well the hour alone, that earlier level alone, and both together give the next buses' times and their slow limit. If the hour adds nothing once the earlier level is known, the claim holds in the form that matters.

**Confidence.** High that the conclusions as written are circular. The narrower statement is probably true.

---

## 3. "Over 2.5" is not one state of the road, so its tails are not the tails of buses on a known road

**Where.** 2.4 ("What changes when there's traffic?", "Are the fast and the slow end right?"), 2.9 ("How long are the tails?"), 7.1, and the second conclusion of 2.2. README, second and seventh points.

**The claim.** In half hours over 2.5 "the slowest 1% ... are 335 seconds above the median". "The fastest 1% ... are 157 seconds faster than the median. That's what makes you miss a bus." "The odd ones out are more often fast than slow" (skewness from +0.23 to -0.37). "In a heavy jam, more buses are early than a single lognormal says." After a jam the next bus is "much harder to predict".

**The problem.** The class holds every half hour from 2.5 to 15 times the free-road time, and within one half hour the road changes too. The journal says both things itself, in 2.4, 2.9 and 7.3, but then reads the numbers of this class as if they described buses at one known congestion.

Its own numbers show how much is mixed in. Two buses a few minutes apart in a jam differ by about 35% (7.3). All buses "at" over 2.5 on a section have a spread of 0.45 in logs (2.4). In variance that means roughly 40% to 55% of the spread in this class is the road differing, between jams and within the half hour, and not buses differing on the same road.

Look at what the fast end means. The median is 219 seconds. The fastest 5% take under about 91 seconds and the fastest 1% under about 62. If a typical jam in this class is about three times the free-road time, the free-road time is near 70 seconds. So one bus in twenty drives at close to free-road speed in a half hour labelled as a heavy jam. The plain explanation is that it met a different road: the jam had not started, had cleared, or the half hour was put in the wrong class by a few slow buses. That is the same mistake as the 16 December correction (four hours of Aluf Sade in one histogram), at the scale of half an hour.

The change of skewness has the same alternative. A half hour gets its class from the median of its buses. In the top class, the buses that met a quicker moment form a fast tail. In the bottom class, the buses that met a slower moment form a slow tail. Sorting by the class produces a slow tail at the bottom and a fast tail at the top without any change in how buses behave. Comparing each section with itself (the 82 sections) does not remove this.

The table of conclusions carries the tension openly. One row says buses are "less and less" predictable relative to their travel time above 1.5 (2.2). Another says "as a percentage, buses differ about as much in traffic as on a clear road" (7.3). Both can be true only if the first is about the class and not about buses.

Two smaller points on the same numbers. The 83 and 335 seconds are medians over different sets of sections (3,837 and 774). And with 200 buses as the minimum, the "slowest 1%" of a section is its two slowest buses, most likely from its single worst jam.

**Why it matters.** The planned forecast needs "how long a bus takes on such a road" as a separate piece from "how the road changes" (9.2). In jams, which are the cases that make people late, the journal has not measured that piece. The fast end, which decides whether a passenger misses a bus, may belong mostly to the road changing, and then it is partly predictable from the buses just before. The model proposal ("unusual jams a larger width") builds the mixture into the bus.

**What would settle it.**
- Label each bus by what the few buses just before it showed (say the last 2 to 10 minutes), not by its half hour, and redo the tails, the skewness and the fast 1% in seconds. This is also what a live forecast would know.
- Split the top class on the sections that have enough buses (2.5 to 3.5, 3.5 to 5, over 5), or use the level as a number, and see how much of the 335 and 157 seconds is left within a narrow band.
- A simulation: buses with one fixed spread around a road level that drifts within the half hour, sorted into classes the same way. If it shows the same change of skewness and the same excess of early buses, those are products of the sorting.
- Compare 83 with 335 seconds on the same sections.

**Confidence.** High that the inference from the class to "buses on a jammed road" is not valid. Medium on how much the numbers would change.

---

## 4. "Its own congestion is the best thing to know" predicts a half hour from itself

**Where.** 4.3, Figure 4.3(b). README, eleventh point. Conclusions table.

**The claim.** "The best thing to know is how congested the section itself is, from its other buses... once we know it, the neighbour and the hour add almost nothing." The README turns this into: "To know how a section is now, its own last buses are the best source."

**The problem.** Three things.

First, "its own congestion" is taken from the other buses of the same half hour. The forecast predicts the mean of half of a half hour's buses from the other half. That is not a forecast, and it is not "its last buses". The README states something that was not measured.

Second, all the errors sit on a floor of bus luck that the journal does not take off. At a congestion of 1.25 to 1.5 the errors are 15.3 seconds knowing nothing, 15.2 with the neighbour, 14.4 with the hour and 14.2 with the section's own level. Even knowing the half hour's own level barely beats knowing nothing. So the mean being predicted is mostly the luck of a few buses, and "adds less than 3% of the error" cannot tell "adds nothing" from "adds a large part of what could be removed". Over 2.5 the neighbour takes the error from 26.5 to 26.0 seconds. If these are root-mean-square errors, that is 24 squared seconds out of about 700. If the floor of bus luck were near 600, to take an example, it would be a quarter of everything that was left to explain. The journal does not give the floor, so we cannot say.

Third, the half hours are grouped by the neighbour's class, so the comparison is made within narrow bands of one of the things being compared.

**Why it matters.** The conclusion decides the design: "to forecast one section, look at its own buses first", and the neighbour only when the section has no recent buses. That may be right, but it has not been shown.

**What would settle it.** Forecast the next half hour (or the next bus) from the section's own previous half hour, from the neighbour's previous half hour, from the hour, and from combinations. Take off the part of the error that is bus luck (the variance between single buses divided by their number, as 3.1 already does). Report what share of the remaining error each one removes, in seconds, each pair by itself.

**Confidence.** High.

---

## 5. How long a jam lasts is compared with the wrong baseline

**Where.** 3.4, Figure 3.2. README, thirteenth point.

**The claim.** "A heavy jam is still there an hour later in 49% of the cases." "How congested the road is now is worth knowing for a bus in the next hour or two." "A jam in the afternoon lasts longer than an equally heavy one in the morning."

**The problem.** The 49% is set against how often the same sections are jammed "at any time of the day", 15%. But a heavy jam happens in the rush hour, and an hour later it is usually still the rush hour. The fair baseline is how often the section is jammed at that later time of day on other days.

The journal has a number that shows how high that baseline is. In 3.2: when a section is over 2.5, "the same time on other days is jammed on 55% of them". So at the same moment, without knowing anything about today, the chance is already 55%. An hour later on other days it will be lower, but the journal does not give it, and that is the number the 49% has to be compared with, not 15%. The journal uses this very reasoning for the four-hour number (6%, below 15%, "probably because four hours after a rush hour is usually a quiet time") but not for the one-hour number.

"Equally heavy" is not shown either. Both jams are "over 2.5", a class without an upper end. If afternoon jams are heavier within it (the example in Figure 2.6(a) reaches 12 minutes in the afternoon and 8 in the morning), they last longer for that reason alone. And an afternoon rush that is simply longer gives the same result with no difference in how jams behave.

**Why it matters.** The value of live data for the next hour or two is the case for the whole live part of the forecast. At present we do not know how much of the 49% is today's jam and how much is the clock.

**What would settle it.** For each section and each jam, compare "over 1.8 an hour later today" with "over 1.8 at that same later time of day on the other days". Report the difference, section by section. For morning against afternoon, match jams by their level as a number, or use narrower classes.

**Confidence.** High that the baseline is wrong. Unknown how much is left; possibly a good deal.

---

## 6. "Two lognormals do as well as anything could" rests on a test that cannot see tails and has little power in jams

**Where.** 2.4, Figures 2.14 and 2.16. README, second point.

**The claim.** "At every level of congestion, two lognormals do as well as you can do at all."

**The problem.** The score is the largest gap between the two curves of "share of buses that took less than some time". That gap is almost always near the middle of the distribution. At the slowest 1% the two curves cannot differ by more than one point. So a score of 3 to 6 points says nothing about the tails, and the tails are what the project is for.

In jams the score is at the level of chance. With exactly 250 buses to learn from and 250 to judge, the smoothed histogram itself is off by 6.5 to 7.8 points, which is about what two samples of 250 from the same distribution give. The jam numbers (5.6 for two lognormals, 6.3 for the histogram, 7.9 for one lognormal) are in that range. Two lognormals "beating" the benchmark that was meant to show the best possible shows that the benchmark is noisy, not that the fit is as good as can be. Over three sections in a jam nearly all the families, the normal included, lie within less than a point of each other, from about 5.6 to 6.4 (Figure 2.14(b)); only the Weibull is worse. The buses of one half hour also share a road, so there are effectively fewer independent buses than the count suggests.

The separate tail check (Figure 2.16) is an average over all sections weighted by buses. "1.1%, about right" is that average. The lines in the figure show single cases from 0% to nearly 3%, and nothing separates real differences between sections from chance. In a heavy jam the 95% limit of two lognormals is "typically 22 seconds off".

**Why it matters.** The choice of distribution for the model is being made on evidence that is silent where it matters. A family can pass this test and be wrong about the one-in-twenty and one-in-a-hundred bus in a jam.

**What would settle it.** Judge each family by its limits, in seconds, section by section: how far its 95% and 99% limits (and 5% and 1%) are from those of the held-out days, with the chance error of that comparison shown next to it. Say plainly where the data cannot tell families apart. Note also finding 3: in the top class the thing being fitted is a mixture of jams.

**Confidence.** High on the logic. The practical conclusion (two lognormals are a reasonable working choice) may survive.

---

## 7. Neighbours: the level of each section comes from one or two buses, and only one direction is reported

**Where.** 4.2, 4.4, chapter 6. README, ninth point.

**The claim.** When a section is over 2.5, the next one is jammed "on the typical pair still only in 33% of the half hours... From place to place this goes from almost never to almost always." Misplaced half hours make neighbours look "a little less connected than they are".

**The problem.** A half hour counts with "at least 3" buses, and the buses are split in two, half for each section. As I read it, a section's level can then rest on one or two buses. (If the 3 is meant for each section after the split, the journal should say so; the noise is then smaller but not gone.) One bus scatters by 30% to 40% around the level of its half hour. A single bus on a road at 1.5 comes out over 2.5 about one time in fourteen, and roads at 1.5 are many times more common than roads over 2.5. So a real share of the half hours counted as "first section over 2.5" were not heavy jams, and in those the next section is of course not jammed. The same noise sits in "the next one is over 1.8". By this arithmetic the effect need not be "a little", and it is larger on pairs with fewer buses. The journal gives no number for it. Figure 4.2(a) shows the scatter: at the same level of the first section the dots for the next one run from 0.7 to 3.

This also touches the second claim. Pairs with few buses per half hour will show less sharing for this reason alone. Part of the spread "from almost never to almost always" may be how well each pair is measured.

Separately, the measurement goes one way only: given the first section, how is the one further along the route. Jams grow backwards from a bottleneck, as chapter 5 argues, so the road after a bottleneck is expected to be clear. "Is the section before jammed when this one is?" may give a clearly higher number. The pair in Figure 4.2(b) may be such a case.

(One thing I checked and that holds: the "10 times as often" compares 3% and 33% on the same pairs. The saved results give 3.8% and 33% on the 897 pairs seen at both levels.)

**Why it matters.** Whether the jams of a ride's sections come together decides the slow end of the whole ride. If the true sharing is well above 33%, the risk of a ride is higher than these numbers suggest.

**What would settle it.** Repeat with half hours that have at least 8 to 10 buses on each section and see where the 33% and the quarter points move. Plot each pair's sharing against its usual number of buses per half hour. Report both directions.

**Confidence.** Medium to high that the 33% is biased low. Medium that it changes the picture.

---

## 8. Errors in the stop times: the argument that they are "not mostly" the cause is not valid, and their size is never set against the bus-to-bus differences

**Where.** 2.6, Figure 2.22. It bears on 2.5 (67% "bus"), 2.7, 2.9 (the fast end) and 2.8.

**The claim.** "So are we just seeing our own errors? Not mostly. Buses that report every minute or so don't show it."

**The problem.** The journal names two effects of a wrong stop time that pull in opposite directions: a shared stop makes two sections look opposite, and steady speed spreads a delay over both and makes them look alike. For buses that report every minute the net is positive (64 against 43 seconds squared for the section after next). A small net from two opposing effects does not show that either is small.

The journal's own numbers suggest the error is not small next to what it is compared with. A moving bus's stop time is off by 7 seconds at the median with reports a minute apart (1.2), which is a spread of roughly 10 seconds, and that test was run mostly away from stops. At stops, with two-minute gaps, the spread is 16 seconds around a shift that differs from stop to stop (1.2). A section's time has two stop times. With 10 seconds at each end, the error alone gives about 14 seconds of spread, or about 200 seconds squared. Two buses at the same congestion differ by 26 seconds, about 680 seconds squared. So something like a third of the "bus-to-bus" variance on a typical section could be our own timing, and more on short sections and at long gaps. This is my rough arithmetic from the journal's numbers, not a measurement.

Figure 2.22(a) also has a result that does not make sense as it stands and is not mentioned: buses whose reports are 20 to 35 seconds apart, the best-timed ones, differ the most (about 50%, against 38% at a minute). So the classes of reporting gap hold different kinds of buses or places, and comparing them, with all sections together, cannot isolate the effect of the gap.

**Why it matters.** The headline that most of the uncertainty on a section is "the bus" (67%), the two groups, the weak value of "the ride so far", and above all the fast end that makes a passenger miss a bus, all include this error. The journal lists it as an open question, but states the headline numbers without it. The 19 December correction already says the road's share "is probably higher".

**What would settle it.** The journal has what it needs: the error of a stop time at each stop from hidden reports (1.2). Take twice that variance off each section's bus-to-bus variance and show both numbers. Check it against stretches of three sections, where the inner stop times cancel. Explain the 50% at short gaps.

**Confidence.** High that the argument in 2.6 does not hold. Medium on the size.

---

## 9. "The hour seldom tells us there will be a jam" counts times of day, not jams

**Where.** 3.2, Figure 3.1(c). README, twelfth point.

**The claim.** "At most times of day when a section is ever jammed, it's jammed on fewer than one day in five" (74%).

**The problem.** Every time of day on a section counts once if it was jammed on at least one of 54 days. A single incident, or a few unlucky buses, puts a time of day on the list. 60% of the listed times were jammed on fewer than a tenth of the days, that is on one to five days. So the 74% mostly describes rare events.

A passenger meets jams in proportion to how often they happen. Counted that way the picture reverses. The saved results hold it (`same_hour.json`, `jams_by_share`), though the text does not quote it: only 27% of all jammed half hours fall at times of day that are jammed on fewer than one day in five, and 42% fall at times jammed on more than half of the days. The journal's own next paragraph points the same way (55% of the other days are jammed at the time of a heavy jam).

**Why it matters.** The two readings lead to different designs. "The clock rarely knows" argues for leaning on live data. "Most jams happen at times that are jammed on most days" says the clock carries a lot of the risk, which is also what finding 2 suggests.

**What would settle it.** Put the jam-weighted figure next to the other one, section by section, and separately for jams over 2.5.

**Confidence.** High.

---

## 10. "At the same congestion, buses differ several times more than half hours, hours or lines" compares with numbers that the classes hold down

**Where.** 2.5, "Buses at the same level of congestion", Figure 2.19(b). README, fifth point.

**The claim.** Two buses differ by 26 to 34 seconds; at the same level, half hours "still differ by 7 to 9 seconds", hours by 6 to 7, lines by 4 to 5.

**The problem.** Half hours are put in a class by their own travel time. Inside a class they cannot differ by more than the class is wide. On a section with a free-road time of 66 seconds, the class 1.1 to 1.25 is 10 seconds wide, so its half hours can differ by about 3 seconds at most (as a standard deviation); the rest of the 7 to 9 is half hours put in the wrong class. The number is set by where the class limits were drawn. Narrower classes would make it smaller, wider ones larger. So "buses differ several times more than half hours" follows from the choice of classes. The journal sees that classes are wide but concludes only that the numbers are "more likely too high".

The comparison also leaves out the two jammed classes. There, by the journal's numbers, half hours at the same level scatter by 49 seconds (2.2) and single buses by 109 (2.9), about twice and not several times.

A related oddity in the same section: knowing the level of the half hour after the fact removes 6% of the variance on the typical section, less than the clock (8%). So on the typical section six classes describe the road more coarsely than the time of day does, and "once the congestion is known, almost nothing helps" is a statement about a coarse label.

**Why it matters.** The 26 to 34 seconds between buses close in time is a sound and useful number by itself (subject to finding 8). The comparison adds nothing and reads as if the road were nearly known once its class is known.

**What would settle it.** Drop the comparison, or make it with the level as a number: how much of a bus's time is left unexplained after a smooth curve of the level, against the differences between buses minutes apart.

**Confidence.** High on the logic. Moderate importance.

---

## 11. "Two groups of buses" is read from "one lognormal does not fit"

**Where.** 2.4, 2.7, 9.2. README, second and third points.

**The claim.** "On many sections there really are two groups of buses", a quick one and a slow one.

**The problem.** The test is whether a mixture of two lognormals fits held-out days better than one lognormal. That detects any shape that is not one lognormal: a longer slow side, a sharper peak, a shoulder. It does not show two groups. Three things in the journal point that way:
- The share of cases with "two groups" grows with the number of buses: about 20% with 250 buses, about half with all of them. That is how a test behaves when the simple shape is slightly wrong everywhere, not when some sections have groups and others do not.
- In Figure 2.24(b) the slow "group" holds anything from 5% to 95% of the buses, evenly.
- The journal's own typical example (Figure 2.23(a)) is described as "one group with a long slow side".

The explanation by traffic lights is well supported as a cause of differences between buses (the return of the correlation at about 110 seconds is convincing). But a bus that meets a red light waits anything from nothing to the full red, which gives a peak with a flat shoulder, not a second lognormal. And the model idea in 9.2, that congestion "mostly changes how many buses are in the slow group", comes from one line on one section.

**Why it matters.** The model would carry five numbers per section and level with a physical story attached to them that has not been shown. If the real structure is "driving time plus a wait at the light", a model built on that would need fewer unexplained numbers and would extend to sections with few buses.

**What would settle it.** A direct test for two peaks, section by section. Then try the shape that lights predict (a quick time plus, with some probability, a wait spread evenly up to the red time) against two lognormals on held-out days, using the cycle lengths already found in 2.7.

**Confidence.** Medium. The fit is real; the reading as two groups is not established.

---

## 12. The verdict "Part A is mostly right" is not what 4.3 shows

**Where.** 4.3, Figure 4.3(a). 9.1.

**The claim.** "At the same congestion of one section, the next one is about as congested in the afternoon as in the morning, on the typical pair" (within 6%). From this: roads are tied together "by traffic and not by the hour".

**The problem.** The guess is about each pair. The test takes, over pairs, the median of afternoon divided by morning. A median near 1 holds also if most pairs depend clearly on the part of the day, some up and some down. The band in the figure (middle half of the pairs from about 0.9 to 1.15) is not compared with what chance gives, so we cannot tell.

The tolerance is also loose next to the effect. From the clearest class to 1.5–1.8 on the first section, the next section's median congestion rises only from 1.11 to 1.30. A difference of 6% between afternoon and morning is a third of that.

And panel (b) of the same figure says the opposite of the verdict for most half hours: below 2.5, the hour alone predicts the next section better than the neighbour's congestion does. The journal says so ("each section also has a daily pattern of its own") but 9.1 still calls part A "mostly right". Over 2.5, where the neighbour does better, the test rests on 43 and 108 pairs.

Last, the test does not separate two things: how strongly the pair is tied, and the next section's own daily pattern. The guess is about the first.

**Why it matters.** It decides whether the tie between neighbours can be one function of congestion or needs the time of day as well.

**What would settle it.** For each pair, measure the tie itself (how often the next is over 1.8 when the first is over 2.5, or the slope) in the morning and in the afternoon, after allowing for how often the next section is jammed at that part of the day anyway. Compare the spread of the differences over pairs with what chance gives.

**Confidence.** Medium to high that the verdict is stronger than the evidence.

---

## 13. Queues: the control for the rush hour does not control, and "more than at other places" is by selection

**Where.** 5.1 and 5.3, Figures 5.2 and 5.4. README, tenth point.

**The claim.** "It's not only the rush hour: at these places, at the same time of day, the section behind is slower on the days when the one ahead is jammed, and by more than at other places" (21 seconds against 8).

**The problem.** The simpler explanation is that both sections slow down with demand, the one behind only when demand is very high. Comparing days at the same time of day does not rule that out, by the journal's own main rule: the same time of day has busy days and quiet days. On the days when the section ahead is jammed at 8:00, demand is higher, and the section behind may be slower for its own reasons. The journal says this under "what this does not show" but still draws the conclusion.

"By more than at other places" cannot fail. The places with a bend were chosen because the section behind rises steeply once the one ahead is slow. The "other pairs" were chosen because they follow a straight line. Since bends repeat between the two halves of the days (5.2), the first group must show a larger step from slow to jammed on the other half. Also, the share of the difference that survives at the same time of day is about the same in both groups (16% of 38% at the bends, about 7% of 13% at the other pairs, read from Figure 5.4(c)), so the same-hour comparison does not set the bends apart.

The chance counts come from made-up data in which one section follows the other along a straight line. A bend without a queue is not in that null. And for far-apart pairs the data show fewer cases (2) than the null predicts (6), which hints that the null is not well matched.

The evidence that does point to queues is the direction: 93 behind against 46 ahead. That argument is sound and could carry the entry alone.

**Why it matters.** Little for the forecast as planned. It matters if the model is given a queue mechanism.

**What would settle it.** Compare at the same congestion of the section behind's own surroundings (for example a parallel or nearby section that no queue from this bottleneck can reach), not at the same time of day. Or use the bus positions between stops, as 9.3 suggests.

**Confidence.** Medium to high on the logic of 5.3. The queue reading itself may well be right.

---

## 14. What "congestion" measures, and that it is measured in several ways

**Where.** The whole journal. Definitions in 2.2 (also under Figure 2.7), 2.5, 3.1, 4.1, 4.2, 4.6, 7.1.

**The claim.** Congestion is "how much longer a section takes than on a free road", and it is read as the state of the road: traffic, jams, queues.

**The problem.** A section's time runs from arrival at one stop to arrival at the next (1.2). So it holds the time standing at the first stop and the wait at lights, as well as driving. The typical section takes 66 seconds on a free road. Twenty seconds more for boarding at a busy hour is a "congestion" of 1.3 with no change on the road. Boarding follows the clock and the line, differs from stop to stop, and does not spread to the next section. That is an untested alternative for several findings at low and middle levels: that each section has "a daily pattern of its own, which its neighbour doesn't show" (4.3), that lines differ by the hour (2.3), and that neighbours share little. For heavy jams it is less likely to matter.

The word also covers different measurements: the median of the other buses (2.2, with at least 4 or 8), of every other bus (2.5), the mean of all buses with at least 5 (chapters 3 and 7.1), a few buses split in two with at least 3 (chapter 4), and in 4.1 and 4.6 a time relative to the evening or to the day's median. A mean of five buses with times cut only at 15 times the median can be carried over 2.5 by one bus. So "over 2.5" is not the same set of half hours from chapter to chapter, and numbers from different chapters are set side by side (for example 2.9 with 7.1).

**Why it matters.** The model treats congestion as a property of the road shared by all buses and passed on to neighbours. If part of it is time at the stop, that part behaves differently.

**What would settle it.** Use the reports to split a section's time into standing at the first stop and the rest, at least for buses seen standing. See how much of the daily pattern at levels under 1.5 is standing time. Use one definition of congestion throughout, or name the variants.

**Confidence.** Medium that time at the stop matters at low levels; I cannot size it from the journal. High that the definitions differ.

---

## Smaller points

- **2.5 contradicts 2.9.** 2.5 still says: "In a jam, the line, the hour and the last buses matter far more, as 2.9 shows." The corrected 2.9 concludes that the line and the hour cannot be used in a jam, and Figure 2.20(b) shows everything together removing about 2.5% of the remaining variance over 2.5. The sentence is left over from the withdrawn first version of 2.9. Confidence high.
- **"Real, but can we use it?" against its own panel.** The text says a line's average in a jam cannot be used and that this "needs more past days, not a cleverer model". Figure 2.35(c) shows the line helping on unseen days at every level on the typical section, by about as many seconds over 2.5 as on a clear road (the text adds that it helps on only 56% of the sections there). And when an average is noisier than the real difference, the standard step is to trust it in proportion to how well it is known (towards the same section's own average, so no other section is involved). That was not tried, so "more days is the only way" is not shown. Confidence medium.
- **Day of the week (3.3)** is judged on the typical section, where days hardly differ at all (10 seconds). The question matters on the sections and hours where days differ by a minute, and for how often a jam occurs. With 9 to 12 of each weekday the test may have no power there, but that is where it should be asked. Confidence medium.
- **Percent or seconds (2.5)** fits the slope over half hours of the day, which mixes jammed and clear days, against the journal's own rule since 20 December. 7.3 measures the same thing by actual congestion and gets a slightly different answer; the journal notes the difference and leaves it. The slopes for 3 and 8 sections (0.59, 0.44) decide which unit the whole journal uses and should be redone by actual congestion. Confidence medium.
- **The eight-section scatter (2.5).** "0.12 if unrelated, 0.14 observed, because a slow bus tends to stay a bit slow." The journal does not say how 0.12 was worked out. If it is 0.33 divided by the square root of 8, it assumes eight equal sections; sections of unequal length give more than 0.12 with no persistence at all. The correlations in Figure 2.22(c) (about 0.05 between sections further apart) do support some persistence, and over a ride of 20 to 30 sections that adds up, so this deserves the proper measurement that 9.3 already asks for. Confidence low to medium.
- **"The road explains 33%" (2.5) and "the road explains 20%" (2.8)** are both said of the typical section. They differ in unit, in whether changes within the half hour count as road, and in which sections are in. The text should say so where the second number appears. Confidence high, low importance.
- **Which section jams first (4.5).** What is measured is which of two sections crosses 1.8 times its own free-road time first. A section that reacts more strongly to demand crosses first wherever the jam "starts". "Backs up" and "moves on with the traffic" are readings, not findings. Confidence medium.
- **Buses seen standing (1.2).** The check assumes these buses should take no longer than others on the section before. But buses caught standing are more often those that stand long, and 2.8 finds that a bus long after its line's last one is about 5% slower on the road as well. So the true difference is probably a few seconds above zero, and a correction tuned to give zero may go slightly too far. Confidence low.

## Conclusions whose automated check cannot fail

These conditions in the table will hold on any data, so they do not guard the conclusion:

- "During the day, it's the traffic..." (medians of the parts of the day less than 8% apart at the same congestion). See finding 2.
- "To find half hours of other days that are like a heavily jammed one..." (the same congestion is closer on over 80% of the sections). See finding 2.
- "A limit learnt from the hour of the day fails in heavy congestion..." (over 10% late in half hours over 2.5). Any limit that does not know the outcome will pass this or come close. See finding 1.
- "It's not only the rush hour... and by more than at other places" (the second half). See finding 13.
- Nearly so: "limits learnt at each congestion, 4 to 6.5% at every level" (7.2). The two halves of the days are sorted by the same thing, so this checks only that the halves are alike. The journal says as much under "what this does not show".

## What I checked and found sound

Briefly, so that silence is not read as doubt: the traffic-light pattern in 2.7 (the return at about 110 seconds, also for buses reporting out of step); the lines' real differences from two halves of the days in 2.3; the fixed-margin test in 7.2, which sorts by what is known in advance; the negative link between neighbouring sections at long reporting gaps in 2.6 as proof that stop-time errors exist; the same-pairs comparison behind "10 times as often" in 4.2; the direction argument for queues in 5.1; and the spread between sections in 2.5 and 2.8, which is checked against chance.

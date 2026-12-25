<!-- Built by analysis/journal.py from source/09-open-questions.template. Change that, not this. -->

# 9. Open questions

## 9.1 So, was our guess right?

**Part A, that roads are tied together by traffic and not by the hour.** The first half holds, but the tie is weaker than we thought. When one section is jammed, the next one is jammed far more often than chance ([4.2](04-neighbours.md#42-when-one-section-is-jammed-is-the-next-one-too)), but on the typical pair still in fewer than half of the half hours, and how strongly two neighbours are tied depends more on the place than on anything else. At a given congestion of both sections, one bus tells almost nothing about another on the next section unless both are jammed; then the correlation is about 0.20, against 0.04 when both are clear ([4.7](04-neighbours.md#47-at-the-same-congestion-does-one-bus-tell-us-about-a-bus-on-the-next-section)). So the tie does grow with congestion, as we guessed.

The second half, "not by the hour", holds on the typical pair: at the same congestion the tie is about the same in the morning and in the afternoon. Pair by pair the part of the day matters a little more than chance and other days give, but it explains only a small part of how pairs differ ([4.7](04-neighbours.md#47-at-the-same-congestion-does-one-bus-tell-us-about-a-bus-on-the-next-section)). Each section also has a daily pattern of its own, which its neighbour doesn't show ([4.3](04-neighbours.md#43-or-is-it-the-hour)). So a model can take the tie between neighbours as a function of their congestion, but it still needs the time of day for each section by itself.

**Part B, that traffic depends on the hour**, holds, and the hour matters more than we had said. In advance, the usual time of a half hour tells more about the next buses than the road half an hour before, except after a jam; knowing both is best ([2.2](02-one-section.md#what-tells-us-more-in-advance-the-hour-or-the-half-hour-before)). Most heavy jams come at times of day that are jammed on most days ([3.2](03-days-differ.md#32-does-the-hour-tell-us-when-there-will-be-a-jam)), and most of how often a jam is still there an hour later is the clock ([3.4](03-days-differ.md#34-if-theres-a-jam-now-how-long-does-it-last)). But the hour gives a chance of a jam and not a yes or no, and on many sections the jams that do happen come at unusual times, where only live data can see them.

## 9.2 How we might build a forecast

This is a proposal. Nothing here has been built.

What we want is the distribution of one bus's travel time, given everything we've seen today. One way is to go through the road: what the buses so far say about the road now, what the road will be like when our bus gets there, and how long a bus takes on such a road.

p(t | {t}, θ) = ∫∫ p(t | road later) · p(road later | road now, θ) · p(road now | {t}, θ)

![Figure 9.1. A drawing, not data, of the proposed forecast](figures/estimate-drawing.png)

**Figure 9.1.** *A drawing, not data, of the proposed forecast. It goes from left to right: from every travel time seen so far today, {t}, to the congestion of the section now, kept as several possibilities, each with a probability; then to the congestion when the bus gets there; and from that to the distribution of one bus's travel time, p(t | …). Congestion is what the formula above calls the road: how slow the section is for every bus at that time. The grey boxes below are what is learned from past days, θ: how much buses differ at a given congestion, and how congestion changes over time and spreads to neighbouring sections.*

<sub>Illustration, no data.</sub>

What we measured says a few things about how to do it:

- **The road now.** Keep several possibilities, each with a probability, not one best guess. A bus that hasn't arrived yet also tells us something: if it's been four minutes, the road isn't clear.
- **The road later.** A jam may have cleared by then, or not, and how fast depends on the time of day ([3.4](03-days-differ.md#34-if-theres-a-jam-now-how-long-does-it-last), [7.1](07-next-bus.md#71-the-last-few-buses-were-slow-now-what)). One best guess with a fixed margin can't say that.
- **The bus.** Two lognormals ([2.4](02-one-section.md#24-what-distribution-do-travel-times-follow)), fitted for each section and level of congestion; they do as well as our days allow. A shape that follows from traffic lights, a driving time plus a wait of up to one red phase with some chance, would need fewer numbers and might carry over to sections with few buses; it has yet to be tried against two lognormals ([2.7](02-one-section.md#is-it-the-traffic-lights)). On one line we saw that congestion mostly changes how many buses are in the slower part; that is one line, not a finding.
- **The stop times themselves.** We keep constant speed between reports, but each stop time is uncertain, by more when the bus may have waited in between ([1.2](01-data.md#buses-that-waited-between-two-reports)). The model should carry that uncertainty, measured from hidden reports, and keep it apart from how much buses really differ.
- **The whole ride.** We can't treat sections as unrelated, because a slow bus tends to stay slow ([2.5](02-one-section.md#25-how-much-would-it-help-to-know-the-road)).

We'd test it on days it hasn't seen. When it says there's a 10% chance of being late, are we late 10% of the time? And is that also true in a jam? We'd ask the same about missing a bus because it came early.

## 9.3 What we still don't know

- How the scatter adds up over eight sections in [2.5](02-one-section.md#why-one-average-over-all-sections-misled-us) is still one average over all sections. It should be done again section by section, with a longer stretch of road or more past days where one section has too few buses.
- Why do buses differ by less than a fixed percentage over several sections in a row, while on one section they nearly do? Is it the traffic lights, our timing errors, or something else?
- Which lines are slow in a jam, on which sections? The differences are real, but our days give too few buses per line in heavy congestion to say ([2.9](02-one-section.md#real-but-can-we-use-it)). More past days would.
- How do the differences between buses add up over a whole ride?
- What do the slowest buses have in common?
- Why do some sections jam often, and why is the slow end in a jam longer on some than on others? Length, lights, turns, lines and the distance from the centre explain little of it ([2.10](02-one-section.md#210-why-do-some-sections-have-a-longer-slow-end-than-others)). Bus lanes, the number of lanes and the next junction are still to be tried.
- How much of what we call congestion is time standing at the stop? A section's time includes boarding at its first stop, which follows the clock and the line, differs from stop to stop and does not spread to the next section. It could explain part of each section's own daily pattern (4.3) at low and middle levels. The reports could split a section's time into standing at the first stop and the rest, at least for the buses seen standing there.
- What happens on a day of severe disruption, such as a strike? We have only one flooded day, in Hanukkah ([3.6](03-days-differ.md#36-do-the-late-buses-come-on-a-few-bad-days)). A forecast should be tested on it by itself.
- Do short events, such as a road closed for an hour, make the late buses of the sections around them?
- Does the day of the week matter where days differ a lot, and for how often a jam comes ([3.3](03-days-differ.md#33-is-it-the-day-of-the-week))? With 9 to 12 of each weekday we can't tell yet.
- Are there really two groups of buses, or one group with a long slow side? A direct test for two peaks, section by section, would say. And do the buses that caught the green light and those that didn't explain the shape? We know the lights matter ([2.7](02-one-section.md#27-why-is-one-lognormal-not-enough)), but not if they explain it.
- How much of the difference between buses is just our own error in the stop times? We now correct buses first seen standing at a stop ([1.2](01-data.md#buses-seen-standing-at-a-stop)), and we know how large the remaining error is at single stops ([1.2](01-data.md#what-distribution-does-the-true-stop-time-follow)) and at most on a whole section ([2.6](02-one-section.md#how-large-is-our-error-next-to-how-much-buses-differ)). But that is an upper limit, so we haven't taken it out of the results. Over three sections in a row the stops in between cancel, which would be a good check, and we haven't done it.
- What makes two buses on the same road, at the same level of congestion, differ by half a minute? Nothing we know in advance or on the way explains much of it ([2.5](02-one-section.md#what-can-tell-us-how-long-one-bus-will-take)).
- Where the section behind gets slow once the one ahead is jammed, is it really a queue? We only see travel times ([5.3](05-queues.md#53-or-is-it-just-the-rush-hour)). The bus positions between the stops might show where the buses stand.
- Why do some neighbouring sections share their jams and others not ([4.2](04-neighbours.md#42-when-one-section-is-jammed-is-the-next-one-too))? They do so more often where most buses go on from one to the next ([chapter 6](06-roads-that-meet.md)), but that's only part of it. Is it also a traffic light between them, or the length of the section?
- Does a jam next door tell us about this section half an hour later? For a bus that starts the section now, it adds almost nothing ([7.4](07-next-bus.md#74-how-well-do-we-know-the-whole-distribution-from-the-congestion-just-before)).
- How should the forecast take a traffic light into account? On section C of [7.4](07-next-bus.md#what-the-distributions-look-like) buses in slow traffic come in groups two minutes apart, because they wait whole rounds of a light. For now we keep the lognormals: they are not far off there, and how many rounds a bus will wait can't be known until it is very close. It could matter for a bus that is about to enter the section, when the queue and the point in the round are nearly known. We also don't know on how many sections this happens. A distribution made of driving and rounds of a light is the best of all on 13% of the sections in a heavy jam ([2.4](02-one-section.md#would-a-distribution-with-a-heavier-end-do-better-in-a-jam)), but we haven't checked that there are lights on those sections, with rounds as long as the fits say.
- How congested will a section be in twenty minutes or an hour? Fresher news about the section itself doesn't tell ([7.6](07-next-bus.md#76-does-fresher-news-tell-us-how-congested-it-will-be)). Do past days that looked alike at that time of day, or the sections further along the road?
- Why is the slow end after a heavy jam so far off on some sections? Are these single bad days, or buses still stuck on the section, which that measurement doesn't count ([7.4](07-next-bus.md#does-the-error-of-two-lognormals-really-stay-flat))?
- Why is so much data missing on 29 November?
- How much does bunching change the time you wait at the stop? We only know what it does to the driving ([2.8](02-one-section.md#how-much-does-bunching-do)).
- How long do you wait at the stop? And what about weekends, holidays and the rest of the year? We have no data on those yet.

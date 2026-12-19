<!-- Built by analysis/journal.py from source/09-open-questions.template. Change that, not this. -->

# 9. Open questions

## 9.1 So, was our guess right?

**Part A, that roads are tied together by traffic and not by the hour**, is mostly right, but there's less of it than we thought. Neighbouring sections are jammed together far more often than chance ([4.2](04-neighbours.md#42-when-one-section-is-jammed-is-the-next-one-too)), and at the same congestion it hardly matters on the typical pair whether it's morning or afternoon ([4.3](04-neighbours.md#43-or-is-it-the-hour)). But how strongly two neighbours are tied depends more on the place than on anything else. On many pairs a heavy jam on one section doesn't reach the next.

**Part B, that traffic depends on the hour**, is true but not the whole story. The hour is the biggest single thing we know in advance about a road ([2.5](02-one-section.md#25-how-much-would-it-help-to-know-the-road)). But it gives a chance of a jam and not a yes or no ([3.2](03-days-differ.md#32-does-the-hour-tell-us-when-there-will-be-a-jam)). It also matters in a way we hadn't guessed: the same jam lasts longer in the afternoon than in the morning ([3.4](03-days-differ.md#34-if-theres-a-jam-now-how-long-does-it-last)).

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
- **The bus.** Two lognormals, one for the quick buses and one for the slow ones ([2.4](02-one-section.md#24-what-distribution-do-travel-times-follow)). Each section needs its own, and unusual jams a larger width. On one line we saw that congestion mostly changes how many buses are in the slow group. If that's true in general, it makes the model simpler.
- **The stop times themselves.** We keep constant speed between reports, but each stop time is uncertain, by more when the bus may have waited in between ([1.2](01-data.md#buses-that-waited-between-two-reports)). The model should carry that uncertainty, measured from hidden reports, and keep it apart from how much buses really differ.
- **The whole ride.** We can't treat sections as unrelated, because a slow bus tends to stay slow ([2.5](02-one-section.md#25-how-much-would-it-help-to-know-the-road)).

We'd test it on days it hasn't seen. When it says there's a 10% chance of being late, are we late 10% of the time? And is that also true in a jam? We'd ask the same about missing a bus because it came early.

## 9.3 What we still don't know

- Several results are still one average over all sections, or put sections together by their congestion: the distributions in [2.4](02-one-section.md#24-what-distribution-do-travel-times-follow) and how the scatter adds up over eight sections in [2.5](02-one-section.md#why-one-average-over-all-sections-misled-us). Each should be done again section by section, with a longer stretch of road or more past days where one section has too few buses.
- Why do buses differ by less than a fixed percentage over several sections in a row, while on one section they nearly do? Is it the traffic lights, our timing errors, or something else?
- Which lines are slow in a jam, on which sections? The differences are real, but our days give too few buses per line in heavy congestion to say ([2.9](02-one-section.md#real-but-can-we-use-it)). More past days would.
- How do the differences between buses add up over a whole ride?
- What do the slowest buses have in common?
- Are the two groups the buses that caught the green light and those that didn't? We know the lights matter ([2.7](02-one-section.md#27-why-are-there-two-groups-of-buses)), but not if they explain the groups.
- How much of the difference between buses is just our own error in the stop times? We now correct buses first seen standing at a stop ([1.2](01-data.md#buses-seen-standing-at-a-stop)), and we know how large the remaining error is at single stops ([1.2](01-data.md#what-distribution-does-the-true-stop-time-follow)), but we haven't taken it out of the results yet.
- What makes two buses on the same road, at the same level of congestion, differ by half a minute? Nothing we know in advance or on the way explains much of it ([2.5](02-one-section.md#what-can-tell-us-how-long-one-bus-will-take)).
- Do queues back up on particular days at particular places? We have too few days to say for one place, but we could put places together.
- Why do some neighbouring sections share their jams and others not ([4.2](04-neighbours.md#42-when-one-section-is-jammed-is-the-next-one-too))? They do so more often where most buses go on from one to the next ([chapter 6](06-roads-that-meet.md)), but that's only part of it. Is it also a traffic light between them, or the length of the section?
- Does a jam next door tell us about this section half an hour later?
- Why is so much data missing on 29 November?
- How much does bunching change the time you wait at the stop? We only know what it does to the driving ([2.8](02-one-section.md#how-much-does-bunching-do)).
- How long do you wait at the stop? And what about weekends, holidays and the rest of the year? We have no data on those yet.

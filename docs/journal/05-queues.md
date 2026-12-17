<!-- Built by analysis/journal.py from source/05-queues.template. Change that, not this. -->

# 5. Queues

## 5.1 Are there places where a jam spills back?

![Once a queue is longer than the section, the one behind slows down too.](figures/queue-drawing.png)

*Once a queue is longer than the section, the one behind slows down too.*

<sub>Illustration, no data.</sub>

**Method.** Fit the time on one section against its neighbour's, with a bend. It counts as a queue when the bend exceeds three standard errors and the slope at the slow end is over 0.3. Made-up straight data gives the number expected by luck.

![Pairs that look like a queue.](figures/bends-count.png)

*Pairs that look like a queue.*

<sub>Data: [bends](README.md#results): 38 days, 11 October to 16 December 2026, code e050ef127534</sub>

**Result.** 142 of 6,016 sections behind (luck: 12), in 113 places. Ahead: 38 (luck: 18). Far away: 2 (luck: 2).

![The clearest six](figures/queue-examples.png)

*The clearest six. Each title: the stops before, between, and after the two sections.*

<sub>Data: [bends](README.md#results): 38 days, 11 October to 16 December 2026, code e050ef127534</sub>

> **In over a hundred pairs the section behind is free until the one ahead is slow, and then follows it, like a queue spilling back.** ✓ holds

> **This happens behind the slow section, not ahead of it or far away.** ✓ holds

## 5.2 Do the same places return?

**Result.** Of 203 found on half of the days, 93 show it on the other half. Of all pairs, 4% do.

> **The same places show it on other days.** ✓ holds

## 5.3 Is it only the hour?

**Method.** The same after taking off the usual of the hour.

**Result.** In these places 0.82 of a day's departure ahead is passed on, against 0.28 elsewhere. 53 pairs still bend (luck: 5), but only 5 of 54 return on other days.

> **There, most of a bad day ahead is passed on; elsewhere about a quarter.** ✓ holds

**Limits.** The bend within equal hours is not yet tied to places. And we see travel times, not queues: a signal plan could leave the same trace.

## 5.4 The other pairs

![A link without a bend.](figures/straight-examples.png)

*A link without a bend.*

<sub>Data: [bends](README.md#results): 38 days, 11 October to 16 December 2026, code e050ef127534</sub>

![A link that flattens.](figures/flatter-examples.png)

*A link that flattens.*

<sub>Data: [bends](README.md#results): 38 days, 11 October to 16 December 2026, code e050ef127534</sub>

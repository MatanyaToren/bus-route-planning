<!-- Built by analysis/journal.py from source/05-queues.template. Change that, not this. -->

# 5. Queues

## 5.1 Are there places where a jam backs up?

Think of a queue in front of a traffic light. As long as it's short, only the section with the light is slow. Once it reaches back past the stop, the section behind gets slow too.

![Figure 5.1. What a queue does, and what it would look like in our data: the section behind doesn't care how slow the one ahead is, up to a point](figures/queue-drawing.png)

**Figure 5.1.** *What a queue does, and what it would look like in our data: the section behind doesn't care how slow the one ahead is, up to a point. Then it does.*

<sub>Illustration, no data.</sub>

So for every two sections in a row we drew the time on one against the time on the other, and looked for a curve that starts flat and then goes up. We only count clear cases. The bend has to be more than three standard errors, and the rise at the end has to be steeper than 0.3. Some pairs will pass by chance, and to know how many, we did the same on simulated data without any bends.

![Figure 5.2. How many pairs look like a queue, and how many we'd get by chance.](figures/bends-count.png)

**Figure 5.2.** *How many pairs look like a queue, and how many we'd get by chance.*

<sub>Data: [bends](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code da0af6b5b80f</sub>

We found 142 pairs where the section behind acts like this, out of 6,016. By chance we'd get 12. They are in 113 different places.

![Figure 5.3. The six clearest ones](figures/queue-examples.png)

**Figure 5.3.** *The six clearest ones. The titles give the stops before, between and after the two sections.*

<sub>Data: [bends](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code da0af6b5b80f</sub>

> **In over a hundred pairs, the section behind is fine until the one ahead gets really slow, and then it gets slow too, as if a queue backed up into it.** ✓ holds

If these really are queues, it should happen behind a slow section and not in front of it. That's mostly so: the other way round we found 38 (by chance 18), and for roads far apart 2 (by chance 2).

> **It happens behind the slow section, rarely in front of it, and not between roads far apart.** ✓ holds

## 5.2 Is it always the same places?

We split the days in two and searched each half on its own. Counting both halves we found 203 pairs, and 93 of them also showed up in the other half. If you pick any pair at all, the chance is only 4%. So yes, it's something about the place.

> **It keeps happening at the same places.** ✓ holds

## 5.3 Or is it just the rush hour?

There's a simpler explanation. Maybe both sections get slow in the rush hour, each for its own reasons, and the one behind only at the very peak. That would give the same curve without any queue. So we took out what's usual for each hour, and looked only at how each day was different.

If a bad day ahead backs up, it should show behind. In the places we found, 82% of it does. Elsewhere it's 28%. That fits a queue.

> **At these places, a bad day ahead mostly reaches the section behind; elsewhere only a small part does.** ✓ holds

The bend itself is less clear. We still find 53 pairs with one (by chance 5), but when we split the days in two, only 5 of 54 come back. So we can't yet say at which places it happens. And we never see the queue itself, only travel times. A traffic light that changes its timing in the rush hour could look the same.

## 5.4 What do the other pairs look like?

![Figure 5.4. Most pairs are like this](figures/straight-examples.png)

**Figure 5.4.** *Most pairs are like this. The slower one section is, the slower the other, with no bend.*

<sub>Data: [bends](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code da0af6b5b80f</sub>

![Figure 5.5. A few go the other way: the curve starts steep and then flattens.](figures/flatter-examples.png)

**Figure 5.5.** *A few go the other way: the curve starts steep and then flattens.*

<sub>Data: [bends](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code da0af6b5b80f</sub>

<!-- Built by analysis/journal.py from source/06-roads-that-meet.template. Change that, not this. -->

# 6. Roads that meet

Two sections in a row are mostly driven by the same buses. So maybe they're slow together because of the buses, and not because of the road. To find out, we looked at sections that are close to each other but that no line connects.

![Figure 6.1. The ways in which two sections can meet, with a real example of each](figures/kinds-drawing.png)

**Figure 6.1.** *The ways in which two sections can meet, with a real example of each. A circle is where a section starts, an arrow where it ends.*

<sub>Data: [roads_that_meet](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code fc7a5379244a</sub>

![Figure 6.2. Left: the correlation for each kind, for sections 200–400 m apart](figures/meet.png)

**Figure 6.2.** *Left: the correlation for each kind, for sections 200–400 m apart. Right: neighbours on the same line, by how many of their buses drive both.*

<sub>Data: [roads_that_meet](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code fc7a5379244a</sub>

Sections that follow each other without sharing a line still go together (0.21 ±0.01), but less than sections on the same line (0.40 ±0.01). Sections that are just close, without touching, go together even less (0.12 ±0.01).

> **Sections that follow each other go together even if no line connects them, but less.** ✓ holds

That sounds as if the buses do matter. But look at neighbours on the same line. Some share almost all of their buses, others less than a quarter, and the correlation is about the same: 0.41 and 0.39. So it's the road.

> **It's the road that ties sections together, not the buses they share.** ✓ holds

Then why is it weaker when no line connects them? We don't know. If no bus drives from one to the other, maybe few cars do either. Or the cars that turn have their own traffic light.

## Do jams back up from one road into another?

We looked for queues as in [chapter 5](05-queues.md).

![Figure 6.3. How many pairs look like a queue, out of every thousand, for each way of meeting.](figures/meet-queues.png)

**Figure 6.3.** *How many pairs look like a queue, out of every thousand, for each way of meeting.*

<sub>Data: [roads_that_meet](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code fc7a5379244a</sub>

![Figure 6.4. Six that look like a queue, where no line drives both sections.](figures/meet-examples.png)

**Figure 6.4.** *Six that look like a queue, where no line drives both sections.*

<sub>Data: [roads_that_meet](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code fc7a5379244a</sub>

Maybe, but there isn't much to see. Among sections that follow each other without a common line we found 12 out of 2,068, and we'd get 6 by chance.

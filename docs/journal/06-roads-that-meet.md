<!-- Built by analysis/journal.py from source/06-roads-that-meet.template. Change that, not this. -->

# 6. Roads that meet

**Question.** Are sections linked because their roads meet, or because the same buses drive both?

![One real pair of each kind](figures/kinds-drawing.png)

*One real pair of each kind. Circle: start.*

<sub>Data: [roads_that_meet](README.md#results): 38 days, 11 October to 16 December 2026, code 8d0bfa440f91</sub>

![Left: link by kind, at 200–400 m](figures/meet.png)

*Left: link by kind, at 200–400 m. Right: neighbours on a line, by the share of buses that drive both.*

<sub>Data: [roads_that_meet](README.md#results): 38 days, 11 October to 16 December 2026, code 8d0bfa440f91</sub>

**Result.** On the same line 0.40 ±0.01; following without a common line 0.21 ±0.01; near but not touching 0.12 ±0.01. Neighbours that share under a quarter of their buses have 0.39, and those that share nearly all 0.41.

> **Sections that follow each other are linked even without a common line, but less.** ✓ holds

> **The road makes the link, not the shared buses.** ✓ holds

**Queues between them**

![Pairs that look like a queue, per thousand.](figures/meet-queues.png)

*Pairs that look like a queue, per thousand.*

<sub>Data: [roads_that_meet](README.md#results): 38 days, 11 October to 16 December 2026, code 8d0bfa440f91</sub>

![Examples without a common line.](figures/meet-examples.png)

*Examples without a common line.*

<sub>Data: [roads_that_meet](README.md#results): 38 days, 11 October to 16 December 2026, code 8d0bfa440f91</sub>

**Result.** 12 of 2,068 sections behind without a common line (luck: 6). A weak sign.

**Limits.** Why the link is weaker without a common line is not known. Turning traffic may have its own signal phase.

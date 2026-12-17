<!-- Built by analysis/journal.py from source/09-open-questions.template. Change that, not this. -->

# 9. Open questions

## 9.1 The hypothesis so far

| | For | Against or missing |
|---|---|---|
| **A.** The link depends on congestion, not the hour | Grows with congestion for the same pairs and within the same hours ([4.3](04-neighbours.md#43-is-it-congestion-the-place-or-the-hour)) | Fails at 06 and in the evening |
| **B.** Congestion depends on the hour | The hour is the largest part of the road's condition ([2.5](02-one-section.md#25-what-part-of-the-uncertainty-does-the-roads-condition-explain)) | Days differ, most where it is congested ([3.2](03-days-differ.md#32-what-does-the-size-depend-on)) |

## 9.2 A way to the estimate (proposal)

p(t | {t}, θ) = ∫∫ p(t | road later) · p(road later | road now, θ) · p(road now | {t}, θ)

![{t}: all measurements so far](figures/estimate-drawing.png)

*{t}: all measurements so far. θ: learned from past days.*

<sub>Illustration, no data.</sub>

| Step | What the measurements ask for |
|---|---|
| Road now | Many weighted states, not one best guess. Buses still on the way count too: "not there after 4 minutes" |
| Road later | Either still jammed or cleared ([7.1](07-next-bus.md#71-what-do-the-last-buses-say-about-the-next)), so not a fixed width |
| The bus | Lognormal ([2.4](02-one-section.md#24-which-family-of-distributions)), spread by section, wider in unusual jams |
| Along the route | Luck is not independent between sections ([2.5](02-one-section.md#25-what-part-of-the-uncertainty-does-the-roads-condition-explain)) |

Judged on unseen days: are 10% of the buses later than the 10% limit, also in jams?

## 9.3 Not answered

- How does luck add up over a whole ride?
- What do the slowest buses have in common?
- What sets apart the two groups of buses on some sections: the line, or a traffic light?
- Does the bend of queue places hold within single days, taken together?
- What differs at 06 and in the evening?
- Why is the record of 29 November weak?
- Waiting time at the stop, weekends, holidays, other seasons: no data yet.

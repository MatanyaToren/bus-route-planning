<!-- Built by analysis/journal.py from source/03-days-differ.template. Change that, not this. -->

# 3. How days differ

The same road at the same hour can be fine on Monday and terrible on Tuesday. How big are these differences, where do they happen, and how long do they last?

## 3.1 Are the differences real?

Say only three buses pass in a half hour, and one of them was held up. The average for that half hour goes up, even though the road was no slower than on other days. With few buses, days will always look different from each other.

![Figure 3.1. The two things we want to keep apart](figures/deviation-drawing.png)

**Figure 3.1.** *The two things we want to keep apart. The whole road is slower than usual today (red), and one bus is slower than the others (orange).*

<sub>Illustration, no data.</sub>

So we don't use averages. We take two different buses from the same half hour of the same day, see how much slower than usual each one was, and multiply the two numbers. If one bus was held up by a red light, that has nothing to do with the other bus, and over many pairs it cancels out. If the whole road was slow, both buses were slow, and that doesn't cancel.

![Figure 3.2. An average still has the trouble of single buses in it](figures/pairs-drawing.png)

**Figure 3.2.** *An average still has the trouble of single buses in it. A product of two buses only keeps what they share. Pairs from different days share nothing, so we use them as the zero point.*

<sub>Illustration, no data.</sub>

Does it work? We took busy sections and threw away most of the buses. The roads didn't change, so the answer shouldn't either.

![Figure 3.3. The same roads with fewer and fewer buses](figures/scarcity.png)

**Figure 3.3.** *The same roads with fewer and fewer buses. Orange uses averages, blue uses pairs of buses.*

<sub>Data: [neighbours](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 151e9b1adc43</sub>

With 13 buses in a half hour, averages say that days typically differ by 17%. With 3 buses they say 28%. Pairs of buses say 13% both times. So the differences are real, and we use pairs from here on.

> **Days really do differ; it's not just that we have few buses.** ✓ holds

## 3.2 Where and when do days differ most?

![Figure 3.4. How much days typically differ, by hour and by how congested the road usually is.](figures/deviation-size.png)

**Figure 3.4.** *How much days typically differ, by hour and by how congested the road usually is.*

<sub>Data: [neighbours](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 151e9b1adc43</sub>

In the rush hours, and on roads that are usually congested. At 6:00 days differ by 6%, at 8:00 by 17%. On roads that are usually clear it's 7%, on jammed ones 31%.

> **The more congested a road usually is, the more it differs from day to day.** ✓ holds

Again it's mostly the traffic and not the hour: on the right, the colours lie close together. Only between 6:00 and 7:00 do days differ less than the traffic would suggest.

> **It's the traffic and not the hour that makes days differ.** ✓ holds

## 3.3 Is it the day of the week?

If it were, two Sundays would be more alike than a Sunday and a Tuesday. They are, but barely: the day of the week explains 5% ±2% of how days differ.

> **The day of the week tells us little.** ✓ holds

We only have seven or eight of each weekday, and no Fridays or Saturdays, so this could still change.

## 3.4 If the road is slow now, for how long?

![Figure 3.5. How well the road now tells you about the same road later that day](figures/lasting.png)

**Figure 3.5.** *How well the road now tells you about the same road later that day. The orange line also has the cases where a road goes from clear to congested in between. Those are harder to tell, so it's the lowest.*

<sub>Data: [neighbours](README.md#where-the-numbers-come-from): 38 days, 11 October to 16 December 2026, code 151e9b1adc43</sub>

Not long. After half an hour the correlation is 0.54, after an hour 0.37, after two hours 0.24. You might think that a jam on a busy road lasts longer than a hiccup on a quiet one, but we see no sign of that.

> **A slow road is mostly back to normal within a few hours, also where there's traffic.** ✓ holds

So looking at live data helps for the next hour or so. For later than that, you might as well go by what's usual.

<!-- Built by analysis/journal.py from source/07-next-bus.template. Change that, not this. -->

# 7. The next bus

## 7.1 What do the last buses say about the next?

**Method.** The next half hour's buses, by the average departure of at least four buses before them.

*(Figure to come: the measurement spread_ahead has not run yet.)*

**Result.** After buses over 0.4 slower than usual on a usually clear road, the middle bus is ⚠ MISSING, 10% are below ⚠ MISSING, and 5% above ⚠ MISSING. Most are nearly back to the usual, and a few are still twice as slow.

## 7.2 Can a forecast have a fixed width?

*(Figure to come: the measurement spread_ahead has not run yet.)*

**Result.** After such slow buses ⚠ MISSING, ⚠ MISSING and ⚠ MISSING exceed it (clear, in between, congested roads) instead of 5%.

> **A forecast of fixed width promises too much when the road is slower than usual.** ? NOT CHECKED

**Limits.** Judged on the days it was fitted on, so the true failure is slightly worse.

## 7.3 Does luck change with congestion?

**Method.** Two buses 2–10 minutes apart. The state comes from the others.

![Left: by congestion now](figures/luck.png)

*Left: by congestion now. Middle: against the section's own luck. Right: each section, jammed against clear.*

<sub>Data: [luck](README.md#results): 37 days, 12 October to 16 December 2026, code 2d23fec23249</sub>

**Result.** As a share 0.30 on a clear road and 0.29 at three times slower; in time 0.37 and 1.10 of the free road's time. Unusual jams raise it 1.16 times on usually clear roads, and 0.97 on congested ones.

> **Luck is the same share of the travel time in every state, so in minutes it grows with congestion.** ✓ holds

> **Luck grows in a jam where the road is usually clear, and not where jams are usual.** ✓ holds

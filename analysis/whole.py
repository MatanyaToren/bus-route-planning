"""Judges a predicted distribution as a whole, and not only at the percentiles of tails_ahead.P.

Importing this adds FINE, 40 percentiles spread evenly from 1.25% to 98.75%, to tails_ahead.P (after its own five), so every way of predicting that fills in T.P gives them too.
`judged` is tails_ahead.judged for the first five, and:
  whole    the error of the whole distribution, in seconds: twice the quantile loss, averaged over FINE. This is the continuous ranked probability score (CRPS), up to the grid.
           The true distribution has the lowest one. A prediction that is a single number scores its average miss; a wide one pays for its width, and a narrow one for the buses outside it.
  under    the share of the buses that were quicker than each of FINE: equal to FINE if the distribution is right
  range    how far the slowest 5% begin after the fastest 5%, on average, in seconds
"""

import numpy as np
import tails_ahead as T

ENDS = T.P[:5].copy()
FINE = (np.arange(40) + 0.5) / 40
T.P = np.concatenate([ENDS, FINE])


def judged(x, q):
    """For the buses x and the predictions q (ways, buses, percentiles T.P)."""
    j = T.judged(x, q)
    return {k: v[:, : len(ENDS)] for k, v in j.items()} | {"whole": 2 * j["loss"][:, len(ENDS) :].mean(1), "under": (x[None, :, None] < q[..., len(ENDS) :]).mean(1), "range": (q[..., 3] - q[..., 1]).mean(1)}

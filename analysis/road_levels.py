"""A chain of congestion levels: the road of a section is at one of the levels of EDGES at each moment, a bus takes a lognormal time that depends on the level, the
road stays at a level for an exponential time and then moves to another level. For a bus that starts later, the chance of each level then gives its distribution, a
mixture of the levels' lognormals.

Each section by itself, learnt on one half of the days and judged on the other. Congestion is time over the section's free road (stretches.prepare), and the levels
go from faster than the free road to a heavy jam, so a road quicker than usual has levels of its own.
  lognormals   for each level, the mean and spread of the log time of the learning buses whose half hour (the other buses of it) was at that level. A level with fewer
               than LEAST_LEVEL such buses is left out on that section: the chain goes past it.
  the chain    time goes in steps of one minute on the clock of the day. The level is not seen; a bus that comes out of the section in a step is seen, with the
               lognormal of each level (a hidden Markov model). Going down: from each level, at a rate per minute that is the same at every hour, to the next level
               below (`single`) or to any level below (`any`), as a jam can clear at once. Going up: one level at a time, at a rate that changes over the day so that
               on an average day the chain follows the usual mix of levels at that time of day (the chances of the levels at each minute, from the learning
               buses' half hours, smoothed with a bell of MIX_MINUTES): each minute's step takes the usual mix of the minute before exactly to this minute's. For the
               cut between a level and those above it, what goes up is the change of the usual share above plus what comes down across the cut; when the usual
               share above falls faster than the jams clear by themselves, the rest comes down from the level above.
  learning     the down rates are those of ROUNDS rounds of expectation-maximisation (forward-backward) on the learning days. The lognormals stay as they
               were found, so that the levels keep their meaning, and so does the usual mix (USUAL_FROM): learnt from the chain's own chances, it drifted to
               levels whose lognormal fits single buses best.
  forecast     what the chain knew at the last whole minute `lead` minutes before the bus starts the section (the buses that had come out by then), carried forward
               minute by minute with the rates of those minutes to the bus's start; the mixture of the levels' lognormals gives its percentiles.
"""

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.special import ndtr

EDGES = np.array([0.9, 1.0, 1.1, 1.25, 1.5, 1.8, 2.5, 3.5])  # congestion: time over the free road; `use` changes them
K = len(EDGES) + 1
NAMES = ["under 0.9", *[f"{a:g}–{b:g}" for a, b in zip(EDGES[:-1], EDGES[1:])], "over 3.5"]
LEAST_LEVEL = 30  # learning buses a level needs on a section
ROUNDS = 6
MIX_MINUTES = 15
START_DOWN = 1 / 30  # per minute, the down rate the learning starts from
MAX_LEAVE = 0.95  # the most of a level that can leave it in one minute
FLOOR = 1e-4  # the least usual share of a level that is there
SPREAD = "bus"  # each level's spread: of the buses around their own half hour ("bus"), or of all the buses at that level ("all")
USUAL_FROM = "buses"  # the usual mix: from the levels of the learning buses' half hours ("buses"), or from the chain's own chances ("chain")


def use(edges, spread="bus"):
    """Sets the levels' edges and the spread for what follows in this process."""
    global EDGES, K, NAMES, SPREAD
    EDGES, K, SPREAD = np.array(edges), len(edges) + 1, spread
    NAMES = [f"under {EDGES[0]:g}", *[f"{a:g}–{b:g}" for a, b in zip(EDGES[:-1], EDGES[1:])], f"over {EDGES[-1]:g}"]


def lognormals(key_of, now, lx, learn, n_keys, others=None):
    """Per section and level: mean and spread of the log time, and whether the level is there (enough learning buses). With `others` (the mean log time of
    the other buses of each bus's half hour), the spread is that of the buses around their own half hour (SPREAD = "bus"): how the road varies within the level
    is then left to the mixture of levels, so that it is not counted twice."""
    ok = learn & np.isfinite(now)
    level = np.searchsorted(EDGES, now[ok], side="right")
    idx = key_of[ok] * K + level
    n = np.bincount(idx, minlength=n_keys * K).reshape(n_keys, K)
    s1 = np.bincount(idx, lx[ok], minlength=n_keys * K).reshape(n_keys, K)
    s2 = np.bincount(idx, lx[ok] ** 2, minlength=n_keys * K).reshape(n_keys, K)
    there = n >= LEAST_LEVEL
    m = np.where(there, s1 / np.maximum(n, 1), 0.0)
    sd = np.where(there, np.sqrt(np.maximum(s2 / np.maximum(n, 1) - m**2, 1e-4)), 1.0)
    if others is not None:
        d = (lx - others)[ok]
        v = np.bincount(idx, d**2, minlength=n_keys * K).reshape(n_keys, K) / np.maximum(n, 1) - (np.bincount(idx, d, minlength=n_keys * K).reshape(n_keys, K) / np.maximum(n, 1)) ** 2
        sd = np.where(there, np.sqrt(np.maximum(v, 1e-4)), 1.0)
    return m, sd, there, n


def allowed(there, kind):
    """Per section, which moves down are allowed (from, to): to the next level below that is there, or to any level below that is there."""
    n_keys = len(there)
    ok = np.zeros((n_keys, K, K), bool)
    for s in range(n_keys):
        levels = np.flatnonzero(there[s])
        for a, i in enumerate(levels):
            below = levels[:a]
            if len(below):
                ok[s, i, below if kind == "any" else below[-1:]] = True
    return ok


def steps_of(down, usual, there):
    """The chance of moving from each level to each in one minute, per section and minute (n_keys, steps, K, K), from the down rates (n_keys, K, K) and the
    usual mix (n_keys, steps, K): the step into minute t takes the usual mix of minute t - 1 exactly to that of minute t. At each cut between a level and the
    next one above, what has to go up is the change of the usual share above plus what comes down across the cut; if that is less than nothing (the usual share
    above falls faster than the jams clear by themselves), the rest comes down from the level above to this one."""
    n_keys, steps, _ = usual.shape
    prev = np.concatenate([usual[:, :1], usual[:, :-1]], 1)  # the usual mix of the minute before
    moves = down[:, None] * prev[..., None]  # (s, t, from, to): what goes down in one minute
    for s in range(n_keys):
        levels = np.flatnonzero(there[s])
        for a, (k, up) in enumerate(zip(levels[:-1], levels[1:])):
            above = levels[a + 1 :]
            grow = usual[s, :, above].sum(0) - prev[s, :, above].sum(0)
            across = moves[s][:, above][:, :, levels[: a + 1]].sum((1, 2))
            need = grow + across
            moves[s, :, k, up] += np.clip(need, 0, None)  # up, one level
            moves[s, :, up, k] += np.clip(-need, 0, None)  # or more down, to the level below
    leave = moves.sum(3)
    scale = np.where(leave > MAX_LEAVE * prev, MAX_LEAVE * prev / np.maximum(leave, 1e-300), 1.0)  # no level gives more than MAX_LEAVE of itself in a minute
    moves *= scale[..., None]
    A = moves / np.maximum(prev, 1e-300)[..., None]
    A += np.eye(K) * (1 - A.sum(3))[..., None]
    return A.astype(np.float32)


def seen(element, step_end, key_of, lx, m, sd, n_elements, steps):
    """The log chance of the buses that came out in each step, at each level: (n_elements, steps, K)."""
    mu, s = m[key_of], sd[key_of]
    log_p = -0.5 * ((lx[:, None] - mu) / s) ** 2 - np.log(s) - 0.5 * np.log(2 * np.pi)
    out = np.zeros((n_elements, steps, K), np.float32)
    np.add.at(out, (element, step_end), log_p.astype(np.float32))
    return out


def forward(A, which, obs, start, there, keep=True):
    """The chance of each level after each step, given the buses seen so far (scaled forward pass). Returns them and the log chance of each element's buses."""
    E, steps, _ = obs.shape
    alpha = np.empty((E, steps, K), np.float32) if keep else None
    a = start[which].astype(np.float64)
    score = np.zeros(E)
    absent = ~there[which]
    for t in range(steps):
        if t:
            a = np.einsum("ek,ekj->ej", a, A[which, t])
        o = np.where(absent, -np.inf, obs[:, t])
        top = o.max(1, keepdims=True)
        a = a * np.exp(o - top)
        c = a.sum(1, keepdims=True)
        score += np.log(np.maximum(c[:, 0], 1e-300)) + top[:, 0]
        a = a / np.maximum(c, 1e-300)
        if keep:
            alpha[:, t] = a
    return alpha, score


def learn_chain(element, step_end, step_start, key_of, lx, now, learn, which, learning, n_keys, steps, kind, others=None):
    """The chain of one kind on the learning days: lognormals, down rates, usual mix and the step chances. `which` and `learning`: the section of each element and
    whether it is a learning day."""
    m, sd, there, n = lognormals(key_of, now, lx, learn, n_keys, others if SPREAD == "bus" else None)
    ok = allowed(there, kind)
    down = np.where(ok, START_DOWN / np.maximum(ok.sum(2, keepdims=True), 1), 0.0)
    # the usual mix to start from: the levels of the learning buses' half hours by the minute they started, smoothed
    count = np.zeros((n_keys, steps, K))
    good = learn & np.isfinite(now)
    np.add.at(count, (key_of[good], step_start[good], np.searchsorted(EDGES, now[good], side="right")), 1)
    usual = smooth(count, there)
    E = len(which)
    obs = seen(element, step_end, key_of, lx, m, sd, E, steps)
    lrn = np.flatnonzero(learning)
    sec_l = which[lrn]
    firsts = np.flatnonzero(np.diff(sec_l, prepend=-1))  # learning elements are grouped by section
    secs = sec_l[firsts]
    progress = []  # the log chance of the learning days' buses in each round, per section
    for _ in range(ROUNDS):
        A = steps_of(down, usual, there)
        alpha, score = forward(A, sec_l, obs[lrn], usual[:, 0], there)
        progress.append(np.bincount(sec_l, score, minlength=n_keys))
        moves = np.zeros((n_keys, K, K))
        stay = np.zeros((n_keys, K))
        mix = np.zeros((n_keys, steps, K))
        b = np.ones((len(lrn), K))
        absent = ~there[sec_l]
        for t in range(steps - 1, -1, -1):
            g = alpha[:, t] * b
            g /= np.maximum(g.sum(1, keepdims=True), 1e-300)
            mix[secs, t] = np.add.reduceat(g, firsts, axis=0)
            if t:
                o = np.where(absent, -np.inf, obs[lrn, t])
                e = np.exp(o - o.max(1, keepdims=True)) * b
                xi = alpha[:, t - 1, :, None] * A[sec_l, t] * e[:, None, :]
                xi /= np.maximum(xi.sum((1, 2), keepdims=True), 1e-300)
                moves[secs] += np.add.reduceat(xi, firsts, axis=0)
                stay[secs] += np.add.reduceat(xi.sum(2), firsts, axis=0)
                b = np.einsum("ekj,ej->ek", A[sec_l, t], e)
                b /= np.maximum(b.sum(1, keepdims=True), 1e-300)
        down = np.where(ok, moves / np.maximum(stay, 1e-9)[:, :, None], 0.0)
        if USUAL_FROM == "chain":
            usual = smooth(mix, there)
    A = steps_of(down, usual, there)
    return {"m": m, "sd": sd, "there": there, "buses": n, "down": down, "usual": usual, "A": A, "obs": obs, "progress": np.array(progress)}


def smooth(count, there):
    """The share of each level at each minute, from counts per section, minute and level, smoothed over the day; levels that aren't there get none."""
    c = gaussian_filter1d(count, MIX_MINUTES, axis=1, mode="nearest")
    c = np.where(there[:, None, :], np.maximum(c / np.maximum(c.sum(2, keepdims=True), 1e-12), FLOOR), 0.0)
    return c / c.sum(2, keepdims=True)


def forecast(chain, alpha, which, element_of_bus, start_step, at, buses):
    """For the buses `buses`: the chance of each level when each starts the section, from what was known at step `at` (alpha, from `forward` on all elements;
    before the first step: the usual mix)."""
    e, sec = element_of_bus[buses], which[element_of_bus[buses]]
    a0, s0 = at[buses], start_step[buses]
    p = np.where((a0 >= 0)[:, None], alpha[e, np.maximum(a0, 0)], chain["usual"][sec, 0]).astype(np.float64)
    first = np.maximum(a0 + 1, 1)
    n = np.where(a0 >= 0, s0 - a0, s0)
    for o in range(int(n.max(initial=0))):
        go = n > o
        if not go.any():
            break
        p[go] = np.einsum("ek,ekj->ej", p[go], chain["A"][sec[go], first[go] + o])
    return p


def percentiles(p, m, sd, probs, rounds=25):
    """The percentiles `probs` of the log time under the mixture of lognormals with chances p (buses, K), means m and spreads sd: by halving."""
    lo = np.min(np.where(p > 0, m - 6 * sd, np.inf), 1)[:, None] + np.zeros(len(probs))
    hi = np.max(np.where(p > 0, m + 6 * sd, -np.inf), 1)[:, None] + np.zeros(len(probs))
    target = np.asarray(probs)[None, :]
    for _ in range(rounds):
        mid = (lo + hi) / 2
        cdf = np.einsum("bk,bqk->bq", p, ndtr((mid[:, :, None] - m[:, None, :]) / sd[:, None, :]))
        below = cdf < target
        lo, hi = np.where(below, mid, lo), np.where(below, hi, mid)
    return (lo + hi) / 2

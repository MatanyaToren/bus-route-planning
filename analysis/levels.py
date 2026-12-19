"""When is a section congested? A hidden Markov model for each section by itself, with a few discrete levels of congestion.

Each day of a section is cut into steps of STEP minutes, the resolution of our times. A step without buses says nothing, and the level
is carried through it by the chance of staying, which the model learns; so the level at any moment rests on the buses before and after it. In every step the section is at one of K levels, and from one step to the
next it may move to another level, with probabilities that the model learns (one table per section, the same at every hour).
A bus that starts the section in a step has a log travel time that is normal around its level's middle, with a spread of the level's
own; a small background (BACKGROUND, spread evenly over all times) takes wrong records. Steps without buses say nothing.

Fitted by EM (the Baum-Welch algorithm) on every other day of the section, for K = 1 to MOST_LEVELS, and judged by the log-likelihood
of the buses on the other days. The K that does best there is the section's number of levels. As a yardstick, the same days are
judged by the time of day alone: a normal for every half hour, learnt on the same days.

Every bus of the judged days then gets its level from the other buses of its day, before and after it, but not from itself: its own
likelihood is taken out of the step it is in. So a slow bus cannot put itself into a jam, and the spread within a level is honest.

uv run python analysis/levels.py
"""

from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import numpy as np
import polars as pl
import stretches
from departures import CAP, FIRST_MIN, LAST_MIN, LEFT_OUT, ordinary_days
from provenance import save
from scipy.special import logsumexp

STEP, MOST_LEVELS, BACKGROUND, BUSY, ROUNDS, SAMPLE = 1, 5, 0.003, 80, 200, 300  # BUSY: buses a day on average, for a section to be taken; SAMPLE: sections, at random
STEPS = (LAST_MIN - FIRST_MIN) // STEP
SURE = 0.9  # a bus counts in a level when the others put it there with at least this probability
Q = (0.1, 0.25, 0.5, 0.75, 0.9)


def emissions(y, mu, sd):
    """Log-likelihood of each bus at each level, with the background."""
    z = (y[:, None] - mu) / sd
    normal = -0.5 * z * z - np.log(sd * np.sqrt(2 * np.pi))
    return np.logaddexp(np.log1p(-BACKGROUND) + normal, np.log(BACKGROUND / (2 * np.log(CAP))))


def by_step(e, day, step, days):
    """The sum of the buses' log-likelihoods in every day and step: shape (days, STEPS, K)."""
    out = np.zeros((days, STEPS, e.shape[1]))
    np.add.at(out, (day, step), e)
    return out


def forward_backward(b, log_a, log_pi):
    """Posterior of the level in every day and step, the expected moves between levels, and the log-likelihood of every day.
    Scaled, in probabilities rather than logs, for speed."""
    d, t, k = b.shape
    top = b.max(2, keepdims=True)
    e, a, f, beta, scale = np.exp(b - top), np.exp(log_a), np.empty_like(b), np.empty_like(b), np.empty((d, t))
    f[:, 0] = np.exp(log_pi) * e[:, 0]
    scale[:, 0] = f[:, 0].sum(1)
    f[:, 0] /= scale[:, 0, None]
    for i in range(1, t):
        f[:, i] = (f[:, i - 1] @ a) * e[:, i]
        scale[:, i] = f[:, i].sum(1)
        f[:, i] /= scale[:, i, None]
    beta[:, -1] = 1
    for i in range(t - 2, -1, -1):
        beta[:, i] = ((e[:, i + 1] * beta[:, i + 1]) @ a.T) / scale[:, i + 1, None]
    post = f * beta
    pairs = a * np.einsum("dti,dtj->ij", f[:, :-1], e[:, 1:] * beta[:, 1:] / scale[:, 1:, None])
    return post, pairs, np.log(scale).sum(1) + top[:, :, 0].sum(1)


def fit(y, day, step, days, k):
    """Baum-Welch for k levels. Returns the middles, spreads, transition table and first-step probabilities, sorted by middle."""
    mu = np.quantile(y, (np.arange(k) + 0.5) / k)
    sd = np.full(k, y.std() / np.sqrt(k))
    log_a = np.log(np.full((k, k), 0.05 / max(k - 1, 1)) + np.eye(k) * (0.95 - 0.05 / max(k - 1, 1))) if k > 1 else np.zeros((1, 1))
    log_pi, last = np.full(k, -np.log(k)), -np.inf
    for _ in range(ROUNDS):
        e = emissions(y, mu, sd)
        post, pairs, total = forward_backward(by_step(e, day, step, days), log_a, log_pi)
        z = (y[:, None] - mu) / sd
        own = np.log1p(-BACKGROUND) - 0.5 * z * z - np.log(sd * np.sqrt(2 * np.pi))
        w = post[day, step] * np.exp(own - e)  # the level, and not the background
        mu = (w * y[:, None]).sum(0) / w.sum(0)
        sd = np.maximum(np.sqrt((w * (y[:, None] - mu) ** 2).sum(0) / w.sum(0)), 0.02)
        log_a = np.log(np.maximum(pairs / pairs.sum(1, keepdims=True), 1e-12))
        log_pi = np.log(np.maximum(post[:, 0].mean(0), 1e-12))
        if total.sum() - last < 1e-4 * len(y):
            break
        last = total.sum()
    order = np.argsort(mu)
    return mu[order], sd[order], log_a[np.ix_(order, order)], log_pi[order]


def score(y, day, step, days, model):
    mu, sd, log_a, log_pi = model
    return forward_backward(by_step(emissions(y, mu, sd), day, step, days), log_a, log_pi)[2].sum()


def section(task):
    """One section: the best number of levels on unseen days, and what the levels look like there."""
    key, g = task
    y, day, step, minute, line, t = (g[c] for c in ("y", "day", "step", "minute", "line", "t"))
    learn, judge = day % 2 == 0, day % 2 == 1
    # Days renumbered within each half.
    dl, dj = day[learn] // 2, day[judge] // 2
    nl, nj = dl.max() + 1, dj.max() + 1
    models, held = {}, {}
    for k in range(1, MOST_LEVELS + 1):
        models[k] = fit(y[learn], dl, step[learn], nl, k)
        held[k] = score(y[judge], dj, step[judge], nj, models[k]) / judge.sum()
    best = max(held, key=lambda k: held[k])
    # The yardstick: a normal for each half hour of the day, from the learning days.
    half = step * STEP // 30
    m = np.array([y[learn][half[learn] == h].mean() if (half[learn] == h).sum() >= 5 else y[learn].mean() for h in range(STEPS * STEP // 30)])
    s = np.array([y[learn][half[learn] == h].std() if (half[learn] == h).sum() >= 5 else y[learn].std() for h in range(STEPS * STEP // 30)])
    r = y[judge] - m[half[judge]]
    hour_only = float(np.mean(np.logaddexp(np.log1p(-BACKGROUND) - 0.5 * (r / s[half[judge]]) ** 2 - np.log(s[half[judge]] * np.sqrt(2 * np.pi)), np.log(BACKGROUND / (2 * np.log(CAP))))))
    # Levels of the judged buses, each from the others only.
    mu, sd, log_a, log_pi = models[best]
    e = emissions(y[judge], mu, sd)
    post, _, _ = forward_backward(by_step(e, dj, step[judge], nj), log_a, log_pi)
    others = np.log(np.maximum(post[dj, step[judge]], 1e-300)) - e
    others = np.exp(others - logsumexp(others, axis=1, keepdims=True))
    level = np.where(others.max(1) >= SURE, others.argmax(1), -1)
    # The most likely level in every step of the judged days, for how long a level lasts and when.
    path = viterbi(by_step(e, dj, step[judge], nj), log_a, log_pi)
    return {"key": int(key % 2**53), "buses": len(y), "days": int(nl + nj), "held": held, "best": best, "hour_only": hour_only, "middle": mu, "spread": sd, "stay": np.exp(np.diag(log_a)),
            "level": level, "t": t[judge], "minute": minute[judge], "line": line[judge], "day": dj, "path": path}  # fmt: skip


def viterbi(b, log_a, log_pi):
    d, t, k = b.shape
    v, back = log_pi + b[:, 0], np.zeros((d, t, k), int)
    for i in range(1, t):
        c = v[:, :, None] + log_a
        back[:, i], v = c.argmax(1), c.max(1) + b[:, i]
    path = np.empty((d, t), int)
    path[:, -1] = v.argmax(1)
    for i in range(t - 1, 0, -1):
        path[:, i - 1] = back[np.arange(d), i, path[:, i]]
    return path


def tasks(days):
    """The busy sections, a random sample of them: y is the log travel time as the shared preparation cuts it (stretches.with_others)."""
    r = stretches.read(1, days, None, ["line", "minute", "bin", "t"])
    busy = r.group_by("key").agg(n=pl.len()).filter(pl.col("n") >= BUSY * len(days)).collect().sort("key")["key"]
    busy = busy.sample(min(len(busy), SAMPLE), seed=3)
    r = stretches.with_others(r.filter(pl.col("key").is_in(busy.implode()))).collect()
    r = r.with_columns(y=pl.col("lx"), step=(pl.col("minute") - FIRST_MIN) // STEP)
    for (key,), g in r.sort("key", "day", "minute").group_by("key", maintain_order=True):
        yield key, {c: g[c].to_numpy() for c in ("y", "day", "step", "minute", "line", "t")}


def main():
    days = ordinary_days()
    stretches.ensure(days)
    with ProcessPoolExecutor(8, mp_context=get_context("spawn")) as pool:
        found = list(pool.map(section, tasks(days), chunksize=4))
    out: dict = {"sections": len(found), "step_minutes": STEP}
    best = np.array([f["best"] for f in found])
    out["levels"] = np.bincount(best, minlength=MOST_LEVELS + 1)[1:]
    gain = np.array([f["held"][f["best"]] - f["hour_only"] for f in found])
    out["gain_over_hour"] = np.quantile(gain, Q)
    lasting = np.concatenate([1 / (1 - f["stay"]) for f in found if f["best"] > 1])
    out["minutes_at_a_level"] = np.quantile(lasting, Q)
    out["short_levels"] = float(np.mean(lasting < 10))
    sure = np.concatenate([f["level"] >= 0 for f in found])
    out["sure"] = float(sure.mean())
    print(f"a level lasts (minutes), 10-90%: {out['minutes_at_a_level'].round(1)}; under 10 minutes: {out['short_levels']:.0%}; buses that the others place in a level for sure: {out['sure']:.0%}", flush=True)
    print(f"{len(found):,} sections; best number of levels 1..{MOST_LEVELS}: {out['levels']}; log-likelihood per bus over the time of day alone, 10-90%: {out['gain_over_hour'].round(3)}", flush=True)
    out["sections_detail"] = [{k: f[k] for k in ("key", "buses", "days", "held", "best", "hour_only", "middle", "spread", "stay")} for f in found]
    out["each"] = [{k: f[k] for k in ("key", "best", "level", "t", "minute", "line", "day", "path")} for f in found]
    save("levels", out, __file__, days, LEFT_OUT, sample=SAMPLE, step_minutes=STEP, most_levels=MOST_LEVELS, background=BACKGROUND, busy=BUSY, sure=SURE, cap=CAP)


if __name__ == "__main__":
    main()

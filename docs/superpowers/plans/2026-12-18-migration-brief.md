# Brief for moving analysis scripts onto the shared data layer

You work in the git worktree /home/matanya/projects/route-planning-layer (branch analysis-data-layer). `data` there is a link to the
main tree's data: read anything, but write only where your scripts already write, or into the new caches the shared layer manages.
Do not commit; the coordinator commits. Use `unset VIRTUAL_ENV; uv run ...` for every Python command (the project uses uv).

Read first: CLAUDE.md (project rules), docs/superpowers/plans/2026-12-18-analysis-data-layer.md (why and decisions),
docs/superpowers/plans/2026-12-18-analysis-data-layer-catalog.md (how each script prepared its data before: your scripts' entries),
and analysis/stretches.py and analysis/departures.py (the shared layer).

## What to do with each of your scripts

1. Read its travel times through the shared layer: `stretches.ensure(days)` then `stretches.read(k, days, buckets, columns)`; take a
   piece of the stretches with `stretches.pieces(n)` instead of `key.hash(3) % PIECES` (all buses of a stretch are in one group).
   Scripts on the departures path (`departures.load`, `rides_of`, `usual`) already read the cache through `rides_of`: keep that path.
2. Use the shared preparation instead of a copy: `stretches.prepare(r, n_days)` (or `with_others` when no free road is needed),
   `levels`, `state_of`, `STATES`/`STATE_NAMES`, `USUAL`/`USUAL_NAMES`, `held_out`, `features`/`read_features` (ride so far, gaps),
   `last_buses`, `jackknife`, `stop_names`, `ROAD`, `ROAD_MIN`, `BEFORE`. Delete the copies these replace (and their constants).
   The free road is now one definition (usual levels, as departures.usual); the congestion level of a half hour comes from the other
   buses with n_cell >= 5. Where a script used something else (another free road, a median including the bus, n_cell > 5, its own
   gap or ride-so-far definition, no CAP clip, a hard-coded 15), it now uses the shared one: write down each such change.
3. Keep everything else about the method as it is: what is measured, the result's name and structure (keys the journal reads), the
   settings saved with it. If a result key cannot stay, say exactly which and why. Do not rename results.
4. Do not edit shared files: analysis/stretches.py, analysis/departures.py, analysis/journal*.py, docs/journal/**, analysis/run*.sh,
   src/transit/**, or another group's scripts. If you need something added to a shared file, put it in your report (what, and why)
   and work around it locally for the test only if you must.
5. Follow CLAUDE.md "Reuse before writing": search before you write anything new.
6. Keep comments and docstrings in the scripts' existing style (plain words, no coined terms); update a script's docstring where the
   preparation it describes changed.

## How to test (keep memory low: other analyses are running)

- `uv run pyright <your files>` must show no new errors compared with before your change (`git stash` to compare if needed).
- Run each script on 3 days only, with its thresholds lowered if they need more data, under a memory cap, never more than one test at
  a time:
  `systemd-run --user --scope -q -p MemoryMax=2G -p MemorySwapMax=0 env POLARS_MAX_THREADS=4 uv run python -c "<patch ordinary_days to the first 3 days, and save to print instead of writing>"`
  (see how the coordinator did it: monkeypatch `module.ordinary_days = lambda: real(say=lambda *_: None)[:3]` and `module.save = lambda name, out, *a, **k: print(...)`).
  Do not let a test write into docs/journal/results.
- If a test is killed (code 137) wait a few minutes and retry with fewer days, not more memory.
- Do not run full analyses (analysis/run.sh); the coordinator runs everything at the end.

## Report

For each script: what now comes from the shared layer; each definition that changed (before -> after, with file:line of the old code),
which results/keys may move because of it; anything you could not do; anything you need added to a shared file; the test you ran and
what it printed (a few lines). Keep it compact.

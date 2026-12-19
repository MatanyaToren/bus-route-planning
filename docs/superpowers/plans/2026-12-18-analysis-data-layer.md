# Analysis data layer: one preparation, one cache, incremental runs

Approved by the user on 18 Dec 2026 ("yes. also do the other recomendations you had"), after the review of data layout and code reuse.
Work happens in the worktree `../route-planning-layer` (branch `analysis-data-layer`, `data` is a link to the main tree's data),
so that runs in the main tree keep their code. New caches go to new folders, so the two trees never write the same files.

## Why

- Every analysis works per stretch over all days; the cache is one file per day with all stretches, and an eighth of the stretches
  is picked with `key.hash(3) % 8`, which Parquet cannot skip: 8 full reads per run length. Memory high (WSL crashed before).
- Cache files are named by place in the day list (`1_000.parquet`), wrong once days are added.
- The cache is rebuilt from scratch by one_section, families (only k=1,3: deletes k=8), in_seconds and which_bus.
- The same preparation (cap, log, cell size, the others of the half hour, free road, level) is copied in 5-8 scripts with different
  definitions: free road from half-hour means / medians / usual per half hour of the day; level from the others / including the bus;
  least cell 4 / 5 / >5; level cuts differ. "Over 1.8" differs between chapters.
- Gap features defined three ways (which_bus exact stop times, predict whole minutes, ridges its own).
- Hidden reports at stops extracted from raw positions in stop_bounds and stop_error (private passage functions), next to the
  pipeline's HiddenReport table (moving buses anywhere).
- Two meanings of "stretch": common.py (3 sections grouped by stops and road length) and the sections of find_sections.
- A full rerun takes 1.5 h even when little changed.

## Decisions (mine, stated to the user as recommendations)

- One free road per stretch: the 10th percentile of its half-hour-on-a-day mean log times (half hours with >= 5 buses), stretches
  with >= 40 such half hours. Used for the level now and for usual congestion alike.
- Level of a bus's half hour: from the mean log time of the OTHER buses of the half hour (a bus's own slowness must not set its
  level); only half hours with >= 5 buses. Cuts STATES = 1.1, 1.25, 1.5, 1.8, 2.5; coarser groupings are unions of these.
- Usual congestion: mean over days of the half-hour means at that half hour of the day, against the same free road.
- Cell (half hour) minimum for "the others": 4 buses (as LEAST_CELL now) for comparing a bus with the others; 5 for levels.
- Halves of the days: the place of the day in the list of ordinary days, odd or even (as now).

## Tasks

1. `analysis/stretches.py`: cache by stretch bucket and date
   (`data/analysis/stretches/k={k}/bucket={b:02d}/{date}.parquet`, 32 buckets, sorted by key and minute), built only for missing
   dates, rebuilt when its own code changes (hash in a manifest). Readers: `read(k, days, buckets)` adds `day` (place in list) and
   `half`. Shared preparation: `prepare(r)` (cap, log, cell size, others, off, free, now, state), `usual(r)`, `held_out(...)`.
   Bus features per date (`data/analysis/stretches/features/{date}.parquet`: line gap, any gap, at section starts, exact times),
   with `gap_features(days)` and `ride_so_far(days)`.
2. Migrate every cache reader to it: one_section, families, in_seconds, which_bus->bus_differences, predict, by_congestion, tails,
   ridges, real_or_usable?, levels, lines, bends, luck?, spread_ahead?, two_groups, neighbours?, roads_that_meet? (check each).
3. common.py users (foundations, road_link, same_bus_link, spread): use k=3 runs of the cache with the same filters, or say why not.
4. Pipeline table of hidden reports at stops (`transit/stop_reports.py`, schema `StopHiddenReport`), backfilled; stop_bounds and
   stop_error read it. `_at_stops`, `_slices` made public. (Only after the download in the main tree has finished its pipeline.)
5. run.sh skips a step whose stamp (code hash, days, settings env) matches; FORCE=1 to run anyway.
6. Delete which_bus.py once 2.8 uses bus_differences.
7. Full rerun; compare every conclusion and number before/after; corrections list entries for each definition change that moved a
   result; journal text for the definitions (chapter 1 or 2).

## Status

(update as tasks finish)
- Task 1 done (stretches.py, cache built for 38 days; departures.rides_of reads it). Task 4 code done (StopHiddenReport, stop_reports.py,
  stop_error/stop_bounds read it); backfill for the 38 days started. Task 5 done (stamp.py, run.sh). run_journal.sh: stop_bounds,
  stop_error, bus_differences added, which_bus dropped (2.8 to be rewritten on bus_differences, then delete which_bus.py and its journal uses).
- Group chapter 1 (common, foundations, road_link, same_bus_link, spread, arrivals, two_groups, lights) migrated by an agent; its
  report lists every change (6-23 window and minute times in chapter 1 measures; foundations congestion now shared; two_groups free road
  B -> shared, n>5 -> n>=5; lights n>5 -> n>=5; arrivals CAP). TODO after the other agents finish: cache keeps ALL hours (read() filters
  to 6-23 unless all_hours=True) and start time in seconds (start_s); then chapter 1 scripts use all hours / seconds as before.
- Done: cache keeps all hours and start_s; chapter 1 uses all_hours=True and start_s. Tasks 2 and 3 done by four agents.
- Whole-branch review (fresh reviewer) done; fixes applied: CAP out of VERSION, VERSION also hashes find_sections and local_wall_clock;
  a date column in the cache files (no file-path parsing); one numbering of sections per process (`stretches.sections()`), used by all
  scripts and departures.load; ensure: per-date lock, done removed before a build, partial files named by process; levels' quantile
  linear as numpy's; features dir hashed with each day's stamps; usual_gaps built one half at a time; provenance.code_of sees imports
  inside functions; stamp covers HiddenReport, StopHiddenReport, patterns and roads, and every available day; one_section caps each day
  at the all-days median (`stretches.middles`); shared: `places`, `PIECES`, `signed_root`, stop_reports.KNOWN/STANDING/TRUTH_S/KMH,
  stretch_names for example names; journal text of predict and ridges describes the shared ride-so-far and gap definitions.
- Next: rebuild the cache (running), check one date, commit; backfill StopHiddenReport for the 17 downloaded days; full rerun; 2.8
  rewrite and delete which_bus; stop-time entry per stop; corrections.
- 19 Dec 2026: everything run on 54 days, journal built, all conclusions hold. Chapters 3, 4, 6 and 7 measured again by actual congestion
  (same_hour_or_level, same_hour, next_section, meeting_sections, later; spread_ahead removed). Merged into stage1-data-pipeline; the old
  caches (data/analysis/runs, predict, cache/<number>.parquet, meet_*.parquet) deleted. 5.3 and the main view of 2.4 were redone by actual congestion on 19 Dec; nothing is left.

## Rulings after the review (2026-12-18)

- Ruling: stretches without a free road (fewer than LEAST_BINS well-served half hours) stay dropped in `prepare`, also for predict and
  one_section — every forecast and measure of a chapter then rests on the same stretches — cost if wrong: those chapters lose the
  thinnest stretches; to note in the journal's corrections after the rerun, with how many stretches and buses it removed.
- Ruling: one numbering of the sections per process (`stretches.sections()`, cached), used by every analysis script — new days can add
  patterns while a run goes on — cost if wrong: none known.
- Ruling: CAP left out of the cache's VERSION (the cache keeps raw times; CAP is applied when read) — the CAP=4 runs no longer rebuild it.

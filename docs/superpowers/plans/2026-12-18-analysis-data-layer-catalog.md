# How each script got and prepared its data before the data layer (survey of 18 Dec 2026)

Line numbers refer to the code at commit 872103d. Use this to migrate a script without changing anything by accident, and to list
in the corrections what did change.

## Shared definitions (new)

`analysis/stretches.py`: cache by stretch group and date; `read(k, days, buckets, columns)`, `prepare(r, n_days)`, `levels(r, n_days)`,
`state_of`, `held_out`, `gaps(day)`, `usual_gaps(days)`, `pieces(n)`, `keys(k)`. Free road = 10th percentile over half hours of the
day of the usual level (mean over days of the half-hour mean, each day equal; half hours with >= 2 buses a day; >= 10 such half hours)
= departures.usual (definition E below). Level of a bus's half hour from the OTHER buses (n_cell >= 5), cut at STATES.
`departures.rides_of` now reads the cache (k=1), so departures.load and all its users read it too.

## Data paths before

- Cache `data/analysis/runs/{k}_{day:03d}.parquet` written by `one_section.write_runs` (rmtree first). Writers: one_section (1,3,8),
  in_seconds (1,3,8), which_bus (1,3,8), families (1,3: deletes 8). Readers: bends? no; by_congestion (1,3), families (1,3),
  in_seconds, levels (1), lines (1), one_section, predict (1), ridges (1), tails (1,3,8), which_bus, bus_differences (1,8), real_or_usable (via tails.buses).
- departures.load/rides_of/usual (transit tables directly): bends, luck, spread_ahead, neighbours, roads_that_meet, foundations.
- common.stretches (3 sections keyed by hash(stops, round(road_m/50)); filters: not first stop, unbroken, 800-5000 m, larger end report
  gap < 200 s, > 30 s): foundations, road_link, same_bus_link, spread.
- two_groups writes `data/analysis/ends/{i:03d}.parquet` (times from Position via join_asof), read by lights.
- arrivals recomputes passage_times from Position (last 7 days); clip hard-coded 15 instead of CAP.
- Private intermediate files: predict `data/analysis/predict/*.parquet`; bends `data/analysis/cache/{k}.parquet` (no CAP suffix: the
  CAP=4 run overwrites it; roads_that_meet rewrites it too); bus_differences `bus_features/`; meet_*, bends_* parquets read by nobody.
- Env: CAP (departures:31), SPLIT and SAME (families:35).

## Per-script preparation before

- one_section: piece(): `x=(x - x.median().over(key)).clip(-CLIP,CLIP)` (log, centred); cells (key,bin,day) n>=4; >=10 days per (key,bin).
  Usual level per (key,bin) bus-weighted mean over all days; free = q0.1 of these (A); usual = exp(level-free) cut USUAL.
  line_parts: off = x - mean over cell INCLUDING the bus; halves; k>=60. less_the_others: one day file, unclipped log, LOO, clip +-1.5
  (dt +-300k s). Shapes: others vs free A, NOW=[1,1.1,1.25,1.5,1.8,2.5]. timing: ride so far mean dx.shift(2..6). Jackknife BLOCKS=7.
- in_seconds: one_section.piece + seconds clip by key median AFTER piece's filters; parts in log and seconds; CLEAR, JAMMED = 1.15, 1.5
  on usual; close pairs inline copy.
- families: k 1,3; stretches with n>=2000 sampled; x=log t no CAP; cells n>5; free = q0.1 of per-(key,bin) all-days means with c>=100 (B);
  now = LOO vs B; split by hour (SPLIT=hour) or now.cut(STATES local copy); learn half 0, judge half 1 (one way); a,b>=250 per half;
  per-cell CAP clip inside judge around median(train).
- which_bus: per day file, no CAP; LOO off clip 1.5; line usual (key,line,bin) per half, /(c+20); gaps from Passage (gaps_of), usual gap
  median per (section,line,2h part) per half, >=10 seen; ratio=gap/usual.clip(1); classes LINE_GAPS, USUAL_GAPS, ANY_GAPS; ride so far
  own=off-usual, mean shift 2..6; jackknife.
- bus_differences: seconds clip by key median; LOO; free C'' (cell means n>=5, q0.1, >=40 periods); levels [1.25,1.8]; learnt(); gaps via
  which_bus; ride so far as which_bus; >=300 buses per half per stretch and level.
- predict: k=1; seconds clip; >=400 per half per key; LOO; free C (cells n_cell>=5 mean, q0.1, >=40 periods, LEFT join); state when
  n_cell > 5 (strict) cut STATES; halves both ways; fallback averages when n<20; res = x/p_both - 1; ride so far mean res.shift(1..5)
  (INCLUDES the section just before, which shares a stop time); road now = mean res of up to 3 previous buses within 30 min; gap from
  cache minutes: usual = median positive minute diff per (key,line,bin) on learning half; gap=log(clip(since/usual,0.1,10)).
- by_congestion: k 1,3; seconds clip; level = cell MEDIAN including the bus, n>=5 (split mode: even-ranked set the level, odd judged);
  free D = q0.1 of medians, >=40 periods; STATES defined here (predict, tails, ridges, real_or_usable import it); true_variance via
  halves covariance; close pairs over (key,state,day); LEAST=200, >=10 days.
- tails: k 1,3,8; seconds clip; LOO; free C (inner join); state when n_cell > 5; road = level of mean of up to 3 previous buses' lx within
  30 min; limits learnt on one half, judged on the other, both ways; fallback LEAST_Q=40. Exports buses (used by ridges, real_or_usable).
- ridges: whole k=1 lazily + tails.buses for picking; with_levels: free like C WITHOUT >=40 periods; state n_cell > 5; road over day;
  gap = since / median since over (line,bin), all days; ride so far: res = lx - median over (key,bin), mean shift 1..5.
- real_or_usable: tails.buses(1,p); halves covariance + held-out averages; LEAST=20, GROUPS=3.
- levels (HMM; not in run_journal.sh, no result yet): k=1, busy stretches >=80/day, 300 sampled seed 3; seconds clip, log; learn half 0, judge half 1.
- lines: k=1; log NOT clipped plus seconds clipped; cells n>=4; LOO for both; halves covariance, >=5 per (key,line,bin,half), >=10 places.
- bends: departures.load + rides_of; own cache data/analysis/cache/{k}.parquet; v = exp((x-median).clip - free) with free from
  departures.usual (E); cells n>=4, m>=2; pairs need 120 cells, 15 days; halves which[k::2].
- luck: departures.load/rides_of; pairs of consecutive buses 2-10 min apart in (s,bin,day), n>=6; others leave both out; now vs free E;
  NOW=[0.9,1.1,1.25,1.5,1.8,2.2,3.0]; usual classes [1.25,1.5]. No VARIANT suffix.
- spread_ahead: departures; "others" = mean over OTHER DAYS of the cell means (rest>=8); state digitize(exp(usual), [1.25,1.5]). No VARIANT.
- two_groups: own ends from Position; x=log t no clip; cells n>5; free B; LOO now; STATES local copy; train half 0 test half 1.
- lights: ENDS files; x = log t - mean over (section,line); cells n>5; x - cell mean incl. bus, scaled sqrt(n/(n-1)); |x|<1.5; own BLOCKS=7.
- neighbours: departures arrays; halves even/odd; usual from the other half, EDGES=[1.1,1.25,1.5,1.8]. roads_that_meet: neighbours.Half + bends.Cells.
- foundations: transit tables (shared_by_lines: own join; log no clip; median per (section, local hour) incl. bus; n>=5); common.stretches;
  spread/road_link/same_bus_link.measure per day; congestion: free E, now = cell mean (count>=3) - free, edges [1.1,1.25,1.5,1.8].
- road_link / same_bus_link / spread (run through foundations): common.stretches one day; their own congestion from nearby buses
  (within 600 s / 900 s / 10 min) against the key's evening or daily median. These are chapter 1 measures of correlation by design.
- arrivals: Position -> passage_times for 7 days; clip with 15 (should be CAP); cells na>0, nb>0; >=20 cells.

## Distinct definitions before (to list in corrections where a result moved)

Free road: A one_section/in_seconds (q0.1 of bus-weighted usual levels); B families/two_groups (q0.1 of usual levels with >=100 buses,
unclipped); C predict/tails (q0.1 of per-day half-hour means, n>=5, >=40); C' ridges (C without >=40); C'' bus_differences; D
by_congestion (per-day medians incl. the bus); E departures.usual (q0.1 of day-equal usual levels, >=2 a day): bends, luck,
spread_ahead, neighbours, roads_that_meet, foundations; F chapter-1 link measures (evening/daily median).
Level: LOO vs C with n_cell>5 (predict, tails, ridges, real_or_usable); LOO vs C'' with [1.25,1.8] (bus_differences); LOO vs B
(families, two_groups); LOO vs A with NOW (one_section.Shapes); cell median incl. bus vs D (by_congestion); pair left out vs E with luck's
NOW (luck); cell mean vs E (foundations); usual only (luck, spread_ahead, neighbours, roads_that_meet, one_section, in_seconds).
Least cell: >=4 (one_section, in_seconds, which_bus, bus_differences, lines); >5 (families, two_groups, lights, state in
predict/tails/ridges); >=5 for free road (predict, tails, ridges, by_congestion, bus_differences).
Gap features: Passage exact (which_bus, bus_differences); cache minutes + learnt usual (predict); cache minutes + all-days median (ridges);
ENDS seconds (two_groups).

## Other duplicates

Transit-table join x4 (write_runs, departures.rides_of, foundations.shared_by_lines, which_bus.gaps_of). CAP clip x9 (+ log-space in
one_section, departures; arrivals uses 15). LOO x12. Last-buses road x3 (tails, ridges, predict). Ride so far x5 (shift 2..6 in
which_bus, bus_differences, one_section; shift 1..5 in predict, ridges). Close pairs x3. STATES/NAMES copies in by_congestion, families,
two_groups; [1.1,1.25,1.5,1.8] in one_section, neighbours, foundations. Signed root x3 (by_congestion, lines, real_or_usable).
Jackknife SE x8. Stop/line names x4 (in_seconds.stops_of, one_section.example, lines.example, bus_differences.stretch_names). Q x10.

# Measurement study: segment travel-time deviations and their dependence

> **Status, 16 December 2026.** *(Decided by the user.)* Building a model is postponed. The models in 6.5 are not final: pilot data shows congestion changing continuously, while 6.5 assumes a few fixed states and hourly periods. First the measurements are repeated on at least two weeks of ordinary weekdays. See `docs/findings/2026-12-16-pilot-days.md`.

Date: 2026-12-14
Status: approved by the user (2026-12-15)

## 1. Intent

The long-term goal is public-transport route planning that minimises travel time subject to an accepted risk of arriving late. That needs a probabilistic travel-time model. The model is planned in three steps: segments first, then station-to-station travel on one line, then door-to-door journeys with transfers. A later version should take live data and give live estimates.

This study comes before any model. It measures, on real Israeli bus data:

1. how travel-time deviations on a segment are distributed, and how that changes across the day;
2. how a deviation observed on one segment informs the deviation on a nearby segment.

The results decide how the segment model is built. The user's experience is to measure first rather than commit to a model the data may contradict.

**The real target is a good estimate of the whole distribution of travel times**, not a mean, a correlation or a single quantile. A risk-aware planner needs the full distribution, with its centre, spread and tails all right. Every comparison in this study is therefore scored on the whole predicted distribution, and the hypothesis test below matters because it decides which structure gives the best distributions.

### The hypothesis under test

The user's position is that time of day has no physical effect on how segments depend on each other. Published findings that correlation changes with time of day (for example a Guangzhou bus route: 0.05 in the morning peak, 0.65 at night for one link pair) are explained by linear correlation measured over windows that mix different congestion states. Under this hypothesis:

- each segment is in one of a few congestion states at any moment;
- within a combination of states on two segments, their deviations are approximately jointly Gaussian, with a correlation of their own;
- time of day changes only how likely each state is, not the relationship within a state.

The study tests this against the alternative that time of day carries information beyond the states.

### Background

Two literature reports in `reports/` underlie this design:

- `Transit segment travel time models.md` (segment definitions, distributions, correlation, live prediction, rail);
- `Transit segment network propagation models.md` (learned dependence networks between segments).

Findings this design relies on:

- no published model covers data like ours (about one position per minute, Israeli network), so local measurement is needed;
- on a Zurich corridor, a model with regimes plus correlation within each regime beat both independent segments and regimes alone (error 44.8 independent, 30.1 regimes only, 24.7 regimes with within-regime correlation);
- dependence between neighbouring segments is uneven: pair-specific, mostly short-range, mostly in the same direction of travel.

## 2. Notation

- **Stretch:** the unit of measurement. A run of consecutive stops on one line pattern (see 6.2).
- **Traversal:** one bus crossing one stretch on one trip.
- **t:** the observed travel time of a traversal.
- **Modelled quantity x:** log(t), the log of the traversal's travel time. This is what the dependence models use (see 6.3).
- **Hourly median m:** the median travel time per stretch, hour of day and day type. Used only for the descriptive view in G3 (see 6.3).
- **State C:** a discrete congestion state of a stretch at a moment, with K possible values. It is latent, i.e. never observed directly. A state is defined only by its own distribution of log travel times, P(x | C). It carries no deviation value of its own. States differ in both the centre and the spread of that distribution.
- **Pair (i, j):** two stretches. x_j is observed first, and x_i is to be predicted.
- **Time gap τ:** the time between the observation on j and the traversal of i.

## 3. Goals

- **G1. Dataset.** Cleaned bus trajectories for the study area and period, turned into stop passage times, from which stretch traversal times are computed. The pipeline code is reusable by the later model.
- **G2. Data quality.** Report ping gaps, duplicate rows, trip-matching rate and missing rides by operator. This is needed to trust everything else.
- **G3. Deviation distributions.** For each stretch and pooled over stretches, by hour and day type, two views:
  - deviations from the hourly median m (the view the user asked for): spread, skew and tails by hour;
  - log travel time with nothing subtracted: whether the hourly differences look like the same states with shifting weights.

  Within each fitted state, check whether x is close to Gaussian, including in the tails, since a Gaussian that fits the centre but not the tails would understate the risk of large delays.
- **G4. Dependence.** Estimate P(x_i | x_j) under three competing models (section 6.5) and compare them on held-out days. Do this for two pair types (6.4), and as a function of τ.
- **G5. Sharing test.** Test whether a stretch's state-conditional mean and spread can be shared across all its neighbours (6.6).
- **G6. Measurement error.** Estimate the error in stretch travel times caused by one-minute position spacing, and correct for it (6.7).
- **G7. Report.** A written report with figures answering G2 to G6, including uncertainty in each conclusion.

## 4. Non-goals

- No live system, live data ingestion or recorder. Recording the Ministry's finer feed is a separate track.
- No route planner and no station-to-station or door-to-door model. Those are steps 2 and 3.
- No Jerusalem light rail and no Carmelit: spot checks found no usable trajectories for them in Open Bus.
- No pairs that mix modes (for example a bus feeding a train). Those belong to the door-to-door step.
- No graph neural networks or other learned-network models beyond the pairwise models in 6.5.
- No national scale. One metropolitan area only.
- No pairs beyond the immediately adjacent stretch, and no parallel or crossing streets (see 6.4b). No matching of routes to a road map: overlap between lines is found from their GTFS shapes and stop locations.

## 5. Anti-goals

The study fails, even if it runs, if its conclusions come from artefacts rather than traffic:

- **Range restriction.** Splitting by a state defined from the pair's own deviations would lower correlation within each group for purely statistical reasons. The design therefore compares models of the full conditional distribution and never compares correlations computed within self-selected groups.
- **Measurement error that varies with speed.** In peaks, buses are slower, so stretches span more position reports and are measured more accurately. That alone raises measured correlation in peaks. The error must be estimated and accounted for before comparing times of day.
- **Leakage between training and test.** Model comparison must hold out whole days. Traffic within a day is correlated, so randomly held-out traversals would overstate every model.
- **Overloading Open Bus.** It is a volunteer-run service. Downloads must be paced and cached so that nothing is fetched twice.

## 6. Design decisions

### 6.1 Data source, area and period

- **Source:** the Open Bus Stride API (`open-bus-stride-api.hasadna.org.il`). Vehicle positions come from `siri_vehicle_locations/list`, which supports latitude/longitude bounds and time ranges. Rides come from `siri_rides`, and the timetable, stops and shapes from GTFS via the same API or the Ministry feed. The API returns at most 15,000 rows per request.
- **Area and modes:**
  - Buses in Gush Dan (the Tel Aviv metropolitan area), as a bounding box or polygon. It is the densest network, so pairs get the most data.
  - The Tel Aviv light rail Red Line, which lies entirely inside Gush Dan.
  - The whole Israel Railways network. It is small (about 70 stations) and its trips run well beyond Gush Dan, so cutting it at the area boundary would make little sense.
- **Period for fitting:** about 4 to 6 recent weeks of ordinary weekdays (Sunday to Thursday). Fridays and Saturdays are excluded entirely, since service is different.
- **Disrupted days: tested on, never fitted on.** *(Decided by the user.)* Days with major disruptions (strikes, security events, severe weather, large incidents or closures) are downloaded too, kept out of all fitting, and used as a separate test set (see 6.5, "Stress test"). Jewish holidays and school-vacation weekdays such as Hanukkah are handled the same way: out of fitting, scored separately. *(Holidays and vacations: my call.)* The test set may need days from a longer window than the fitting period to contain enough disrupted days.
- **Identifying disrupted days** must not depend on the models being tested. Two sources, used together: a list of known events (news, operator and Ministry alerts), and a simple statistic from the data computed before any model is fitted, such as the share of the network running far slower than its usual level for that hour. The exact rule and threshold are left to the builder.
- **Volume estimate (rough):** about 1.5 to 2 million rows per day for Gush Dan including duplicates, so about 50 million rows and a few thousand requests in total. At a polite pace that is a few hours of downloading.

### 6.2 Unit of measurement: line-specific stretches

- A segment is a stop pair on a specific line pattern. Lines are not pooled in advance. Sharing between lines is something to measure, not assume.
- Travel times are measured on **stretches of several consecutive stops**, not single stop pairs. One-minute position spacing gives single stop pairs an error comparable to their travel time. *(Proposed and not objected to.)*
- The rule for stretch length is left to the builder, informed by the measurement-error estimate (6.7). A reasonable starting rule is that a typical traversal spans at least three position reports.
- **Stretches are defined at analysis time, not baked into the pipeline.** *(My call, after review.)* The pipeline stores an estimated passage time at every stop for every trip, together with the bracketing position reports so that its uncertainty is known. Any stretch, i.e. any run of consecutive stops, can then be computed on demand. For pairs that span different lines, stretches are cut from runs of stops that both lines serve, so the two lines' traversals cover exactly the same stops. Line stays a label on every traversal, so differences between lines remain measurable.

### 6.3 What is modelled

- **Nothing that varies by hour is subtracted before the dependence models.** *(Decided after review.)* States differ in both centre and spread, and peak hours are hours when slower states are more likely. Subtracting an hourly median would remove part of that, so the same state would produce a differently distributed value at different hours, purely as an artefact of the subtraction. The State-only model, which requires the within-state distribution to be the same all day, would be penalised for it.
- **Modelled quantity: x = log(t)**, per stretch, with nothing subtracted. *(Simplified at the user's suggestion.)* No reference value is needed: each stretch has its own state distributions, so subtracting any per-stretch constant would change nothing. For pooled plots across stretches, values are put on a common scale at plotting time only.
- **Why log:** travel times are right-skewed and congestion stretches them roughly in proportion, so within-state Gaussians are more likely to fit on the log scale, and predicted times cannot go negative. G3 compares t and log(t) within states, and the better-fitting form is used for all competing models alike.
- **Hourly median m:** per stretch, hour of day and day type, from training days only. It is used only for the descriptive view in G3. The timetable is not used, because it includes padding.

### 6.4 Pair types

1. **Same bus, consecutive stretches.** This gives the most data. It is needed later for station-to-station travel on one line. It also includes effects of that particular bus: passenger load, driver and bunching. This type is analysed first.
2. **Different buses on overlapping or nearby stretches, within a time window.** This is what live updating needs, because it measures the state of the road. There are far fewer pairs. Which stretches count as overlapping or nearby is defined in 6.4b, and includes other lines.

The two types are kept separate throughout. They may have different dependence, and mixing them would blur both.

For rail, type 2 means different trains at the same or adjacent stations within the time window, which in practice means trains on shared track.

### 6.4b Spatial neighbourhood: which pairs are checked

Pairs are chosen by where the stretches are, not by line. *(Decided by the user: overlapping stretches are essential; far pairs are not needed.)*

**Overlap (essential).** Two stretches, on any lines, whose paths physically coincide. Overlap is found from geometry, not only from shared stop codes, in three cases:

- **Same stops.** Both lines serve the same run of stops. This includes express and local services: for local stops A, B, C and express stops A, C, the stretch A→C is computed for both lines, since stretches are defined at analysis time (6.2).
- **Same locations, different stop codes.** At large stops, different lines often use different poles or platforms with their own codes. Stops within a short distance of each other, in the same direction of travel, are grouped as one location. The distance threshold is left to the builder.
- **Partial overlap.** Lines that share part of a road between stops. The GTFS shapes of the two stretches are compared directly (for example by buffering one and measuring how much of the other falls inside), and the overlap fraction is recorded with the pair. No matching to a road map is needed.

**Adjacency.** Stretches that follow or precede each other along the direction of travel, on any line:

- downstream: a stretch that starts where the target stretch ends;
- upstream: a stretch that ends where the target stretch starts.

The direction is recorded with every pair, because queues grow backwards against the direction of travel and the dependence may not be symmetric.

**Range.** Only overlapping stretches and the immediately adjacent stretch in each direction are checked. *(Decided by the user: no second hop.)* Parallel and crossing streets and more distant stretches are not checked.

**Reporting.** Every dependence result (model scores, within-state correlations, and how the coupling fades with τ) is broken down by relation: full overlap, partial overlap (by overlap fraction), adjacent downstream, and adjacent upstream.

### 6.4a Rail and light rail

Rail uses the same framework as buses: the same deviation, the same state-conditional mixtures and the same model comparison. *(Decided by the user.)* Results are reported separately by mode. Points to handle:

- **No early departures.** Trains, and in practice light rail, may not leave a station before the scheduled time, and timetables include recovery slack. This may create a pile-up of deviations at the scheduled time. A state with very small spread can represent it, but G3 must check whether a Gaussian within a state fits it or whether that state needs a different form. Buses show the same effect at timing points, so the finding informs both modes.
- **Express and stopping services** serve different stops, so they form different stretches automatically.
- **Measurement error should be smaller,** because stations are further apart than bus stops and a stretch spans more position reports. The estimate in 6.7 is made per mode.
- **Data coverage is unconfirmed.** Israel Railways and the Tel Aviv light rail appeared in Open Bus at about one position per minute, but this rests on one sampled ride per operator. G2 must confirm coverage before rail results are trusted.

### 6.5 Dependence models and the comparison

The quantity of interest is the conditional distribution P(x_i | x_j), not a correlation coefficient.

**State model.** Each stretch has K latent states. For a pair (i, j), each combination of states (c_i, c_j) has a bivariate Gaussian over (x_i, x_j) with its own means, standard deviations and correlation ρ. The conditional distribution is:

```
P(x_i | x_j) = Σ over (c_i, c_j) of
    P(c_i, c_j | x_j) · N( x_i ; μ_i + ρ·(σ_i/σ_j)·(x_j − μ_j),  σ_i²·(1 − ρ²) )
```

Here μ, σ and ρ belong to the state combination. P(c_i, c_j | x_j) follows by Bayes from the prior over state combinations and the likelihood of x_j under each. Independence within states (ρ = 0) is a special case to test, not an assumption.

**The competing models.** *(Re-specified after review so that the comparison is fair.)* All three are mixtures with the same number of components K, so none loses merely by being less flexible. They differ only in what is allowed to change with the hour of day, and each is a constrained version of the next:

| Model | Mixture components (means, spreads, ρ) | Component weights | What it says |
|---|---|---|---|
| State only | fixed across the day | change by hour bin | time of day only changes how likely each state combination is |
| State + hourly ρ | means and spreads fixed; ρ changes by hour bin | change by hour bin | the relationship within a state also depends on time of day |
| Time indexed | everything fitted separately per hour bin | change by hour bin | each hour is its own world |

**Reference models** (fitted and reported, but not competitors in the hypothesis test):

- **No neighbour:** P(x_i | hour), the same mixture for stretch i alone, with weights by hour. It uses no information from stretch j. The gap between it and the competing models is the value of conditioning on a neighbour, which is the main input to the later decision on whether a network of segments is worth building.
- **Single Gaussian per hour bin:** a bivariate Gaussian per hour. It would lose to any mixture on skewed data whatever the truth about time of day, so it only shows how much the mixture structure itself buys.

**Scoring: the whole distribution.** The target is the full predicted distribution of x_i given x_j, so the scores are ones that judge whole distributions:

- **Main score:** held-out conditional log-likelihood, averaged over traversals on held-out days. It rewards putting probability where outcomes actually fall, everywhere in the distribution. Because it is computed on held-out days, extra parameters that only fit noise are penalised automatically.
- **CRPS** (continuous ranked probability score): a second whole-distribution score, less sensitive than log-likelihood to rare extreme outcomes.
- **Calibration across the whole distribution:** PIT histograms (the predicted cumulative probability at each observed outcome should be uniform) and the coverage of central and one-sided intervals at 50, 80, 90, 95 and 99%. These are reported overall and stratified by hour, by fitted state, by pair type and by τ. A model that is miscalibrated in some stratum is flagged even if its overall score is good, because a planner will hit exactly those situations.
- **Quantile accuracy:** pinball loss at the 5th, 25th, 50th, 75th, 90th, 95th and 99th percentiles. The upper quantiles matter most for the risk of arriving late, and the lower ones for judging whether a transfer is too tight.

Uncertainty in the differences between models comes from a bootstrap over days: whole days are resampled, keeping all pairs within a day together.

**Stress test on disrupted days.** Every model fitted on ordinary days is also scored, with the same scores and calibration checks, on the disrupted days and on the holiday and vacation days (6.1). These are reported separately from the ordinary held-out days, never pooled with them. The questions are:

- Do the predicted distributions stay calibrated, or do intervals become far too narrow when conditions are unusual? A planner is most exposed on exactly these days.
- Does the State-only model cope better than the time-dependent ones? If disruptions are periods when slow states become far more likely than usual, a model built on states, informed by the neighbour's observation, should adapt, while models tied to the clock should not. This is a second, independent check on the hypothesis.
- How much does conditioning on a neighbour help compared with the No-neighbour reference? It may help more on disrupted days than on ordinary ones.

**Distribution of combined travel time.** For same-bus pairs, the fitted joint model implies a distribution for the total time over both stretches. It is compared with the empirical distribution of that total on held-out days, using the same scores and calibration checks. This is the first direct test of what step 2 (station-to-station travel on one line) will need: whether summing modelled stretches gives the right whole distribution.

**Interpretation, fixed in advance:**

- State only scores as well as the two time-dependent models (difference within the bootstrap interval): the hypothesis is supported, and time of day enters only through state probabilities.
- A time-dependent model clearly beats State only: time of day carries information beyond the states. That points to a missing state, for example signal plans, bus lanes active by hour, bunching or passenger demand, and the next step is to identify which.
- Even the Time-indexed model fits poorly (for example, residual dependence within states): the within-state Gaussian form or the number of states is wrong.

**Combining results across pairs.** *(My call, after review.)* There will be thousands of stretch pairs, and they may not all agree.

- Only pairs with enough co-observations are fitted. The builder sets the threshold from the data.
- The report gives the pooled held-out score both weighted per traversal and weighted equally per pair, so that busy corridors cannot dominate the conclusion unnoticed.
- It also gives the share of pairs where each model wins, with breakdowns by pair type, data volume, stretch length and corridor.
- Mixed results are an acceptable outcome. If they occur, the breakdowns are the result: they show where the hypothesis holds and where it does not.

**Number of states.** Fit K = 2, 3 and 4, and select by held-out score.

**Time gap.** The weights over state combinations depend on τ, binned (for example 0 to 5, 5 to 10, 10 to 20, 20 to 40 and over 40 minutes). How the coupling fades with τ is a reported result. For same-bus pairs τ is simply the travel time between the stretches.

**Check within states.** After fitting, check whether x_j still says anything about x_i beyond what the fitted ρ captures within each state combination. If it does, the states are too coarse or the within-state Gaussian form is wrong.

### 6.6 Shared parameters

- **Default:** a stretch's state-conditional mean and spread (μ_i^c, σ_i^c) belong to the stretch, not the pair. They are estimated once, from all traversals of the stretch, and shared across all its neighbours. Each pair then has only ρ for each state combination plus the prior over state combinations: for K = 2, 7 numbers per pair instead of 23.
- **Why:** pair data is scarce, since both stretches must be observed within the time window, while single-stretch data is plentiful. Shared parameters also make a state mean the same thing in every pair, which is needed when the pairs are later joined into a network.
- **Test (G5):** on pairs with enough data, compare the shared version with the full pair-specific version on held-out days. Also check directly whether μ_i in the congested state differs depending on c_j, for example through spill-back from a congested downstream stretch. If the sharing assumption fails only for downstream neighbours, allow a pair-specific term there only.

### 6.7 Measurement error

- Observed x is the true log travel time plus measurement error. The error comes from interpolating stop passage times between position reports about a minute apart, and from gaps in the reports.
- The error variance must be estimated, as a function of how many reports a traversal spans, and included in the state-conditional Gaussians. Otherwise it blurs the states and pulls ρ toward zero, more at off-peak than at peak.
- The estimation method is left to the builder. Options include repeated interpolation under different report alignments, or using the vehicle-reported `distance_from_journey_start` and `velocity` fields once they are validated against shape projection. A later cross-check against the Ministry's finer feed, once it is recorded, is desirable but not part of this study.

### 6.8 Known data issues to handle

From spot checks of the archive:

- The same position is stored again in consecutive snapshots: de-duplicate on `recorded_at_time` per ride.
- The median gap between distinct reports is about 66 seconds, a quarter of gaps exceed 98 seconds and 5% exceed 195 seconds, with occasional gaps of 20+ minutes.
- The ready-made nearest-stop fields are mostly empty, so stop passage times have to be derived from positions or distance travelled.
- GTFS tables are reloaded daily in the archive. Stable keys must come from persistent attributes (stop codes, line references, operator), not database row ids.
- First and last stretches of a trip (terminals, layovers) are unreliable and should be flagged or excluded.

### 6.9 Tools and layout *(my call)*

- Python: polars or pandas, numpy, scipy, scikit-learn; Parquet for storage.
- Raw downloads are cached under `data/raw/` and never re-fetched. Derived tables go under `data/derived/`. The `data/` folder is not to be committed.
- Pipeline code is in importable modules, so the later model can reuse it. Analysis lives in notebooks or scripts that produce the report figures.

### 6.10 Data model

*(Added 2026-12-16 at the user's request. Base table, its keys and the second copy for query speed decided by the user.)*

**Stop times are interpolated along the real road.** *(Decided by the user, 2026-12-16.)* The official timetable file gives the road each line follows. Every GPS report is placed on that road, under one rule: a vehicle only moves forward along its route. Stop times are then interpolated between reports along the road. The vehicle's own distance counter is not used. It freezes on detours and then jumps, is kilometres off for some operators, and on light rail only counts stops.

- A report more than 50 m from the road is not used, and stops between the reports around it are marked `detour` instead of timed. 97% of bus reports are within 50 m and 88% within 10 m; beyond that the share is small and flat.
- A report within 25 m of a stop, along the road, counts as at the stop, so GPS noise does not look like departing.
- Measured on 2026-12-15 against the counter: impossible speeds (over 120 km/h) between bus stops fell from 0.83% to 0.14% of traversals, and light rail has none.
- **Reports far in time from their ride are removed, and the stops around them count as missing.** *(Decided by the user, 2026-12-16.)* A ride is cut wherever it is silent for over 30 minutes. The part that drove the most of the route is kept. The rest is garbage of two kinds: an old stored position sent at the start of a ride, and a vehicle that keeps a ride's number for hours after it. The number of reports does not tell the parts apart, because a parked vehicle can report more than a driving one.
  - The limit comes from 15 December. Silences of 10–15, 15–20, 20–25, 25–30 and 30–35 minutes number 1,773, 592, 293, 91 and 37; from about 35 minutes the count levels off into a tail that lasts for hours. On 10 December (Hanukkah, weaker coverage) the fall is slower, with no clear break before about an hour.
  - It removes 1,157 reports from 177 rides on 15 December and 9,165 from 1,012 rides on 10 December (bus and light rail). Some of it is probably genuine driving: 8 and 77 of the removed parts covered more than 2 km on their route.
  - Silences of 10 to 30 minutes stay in the data, but a stop time estimated across one is marked `long_report_gap` and not used.
- **The error depends on the time between the two reports, and hardly on how near they are to the stop.** Measured by hiding reports of moving vehicles more than 300 m from the ends of their line: 90% of errors are under 37 s at 90–150 s between reports, 63 s at 200–300 s, 97 s at 300–450 s, 142 s at 450–600 s and 194 s at 10–20 minutes. With a report 50–100 m away it is still 171 s at 10–20 minutes, since a vehicle just before a stop may wait there. There is no natural break at 10 minutes, so stage 2 should use this error as a function of the gap, not rely on the cut-off.
- Interpolation error is measured directly: hide a real report, estimate it from its neighbours, compare. At a gap of about two minutes the median error is 15 s and the 90th percentile 46 s. Real stop times use about half that gap.
- **One time per stop, and travel times run arrival to arrival.** *(Decided by the user, 2026-12-16.)* A stop's time is the arrival, estimated between the last report before the stop and the first at it. At the first stop it is the departure, because vehicles wait there before setting off. Reports a minute apart cannot tell waiting from driving, so there is no departure time at other stops, and a travel time includes the wait at the stop it starts from. Consecutive stretches therefore add up exactly to the whole ride. It also keeps slow trips that were lost when a bus went silent after reaching a stop: stop-to-stop times over 10 minutes rose by about 9%.
- A vehicle that is first seen already standing at a stop arrived up to one gap earlier than the time given. Stage 2 must include this in the measurement error (6.7).
- **A stretch is shared by every line that drives the same stops in the same order over the same road** (lengths within 50 m). *(Added 2026-12-16 after the user asked about shared stretches.)* A line that skips one of the stops is left out. So is a line that starts at the first of them, because its time there is a departure and not an arrival.
  - Sharing is the normal case for buses on 10 and 15 December: 65% of stop-to-next-stop sections are used by two or more lines, and they carry 91% of the trips. Pooling the lines raises the median number of rides per section and day from 17.5 to 57.5.
  - Lines on the same section in the same hour take similar times: a line's median is 0.98–1.02 of the pooled median for the middle half, and 0.90–1.08 for 90% of cases. The line is part of its own comparison here, so the true differences are slightly larger.
  - 1.1% of shared sections have the same two stops but clearly different roads, so the stop codes alone do not identify a stretch.
- Trains have no road in the file, only station positions, and the feed often places a train at its last station while it is on its way. Their stop times are not usable yet.

**Base table: `passages`.** One row per ride and stop, computed from the raw vehicle reports. Everything the statistics use is derived from it.

| Column | Meaning |
|---|---|
| `pattern_id`, `stop_sequence`, `stop_code` | which stop of which line |
| `ride_id`, `day` | which ride; the day is also the unit for held-out tests and the bootstrap |
| `stop_time` | arrival; at the first stop, departure |
| `report_gap_s` | time between the two reports it was interpolated from: the last before it and the first after it (measurement error, 6.7) |
| `status` | `timed`, or why not usable: `long_report_gap` (the reports around it are over 10 minutes apart), `detour`, `no_report_on_one_side` |
| `day_part` | 04–06, 06–09, 09–15, 15–19, 19–24, 00–04 local |
| `cell` | 2 km map cell of the stop |

**Two copies, each sorted for one kind of question.** Data is duplicated only to make queries faster. The by-place copy is rebuilt from the by-line files whenever days are added.

| Copy | Partitioned by | Sorted by | Serves |
|---|---|---|---|
| by line | one file per day, so a new day never rewrites old ones | pattern, stop, time | one line or stretch over all days; same-bus pairs |
| by place | map cell, then part of day | stop, time | different buses on overlapping or adjacent stretches |

**Why not one partition by line, place and time together.** On one real day copied 30 times (17.5 million rows) this gives about 20,000 partitions with a median of 360 rows. Two copies cost about 200 MB each. The place copy reads a 6 × 6 km area in the morning peak in 16 ms (line copy: 41 ms), and the line copy reads one line in 4 ms as a single sorted file (place copy: 75 ms). Split into one file per day, one stretch over 30 days takes 36 ms.

**`traversals`, the table the statistics read, uses the by-place layout too:** Parquet's own folder partitioning by map cell (of the stretch's first stop) and part of day, sorted by stretch and start time inside each file. `stretches` records each stretch's cell, so a stretch lookup opens only its own folder. Measured on 15.2 million simulated traversals (1,110 files, 194 MB), every result equal to a full scan:

| Query over 30 days | Rows | Time |
|---|---|---|
| 6 × 6 km area | 2,852,250 | 39 ms |
| 6 × 6 km area, morning peak | 488,460 | 13 ms |
| one stretch | 14,460 | 12 ms |
| one stretch, morning peak | 3,030 | 9 ms |
| whole network, morning peak | 2,645,280 | 40 ms |

**Partitions speed up reading; they never decide what is compared.**

- Which stretches are close comes from a `neighbours` table (6.4b), not from sharing a cell: 33% of links between consecutive stops cross a 2 km cell border.
- Which vehicles are close in time comes from their actual times, not from sharing a part of the day, so a pair at 08:55 and 09:05 is kept.

**Derived tables**, cheap to rebuild:

| Table | One row per | Key |
|---|---|---|
| `patterns` | stop in a distinct stop sequence, with distance and position | `pattern_id` is a hash of the ordered stop codes and their distances along the road rounded to the metre, so it is stable between days |
| `roads` | corner of the road a pattern follows | pattern and point number |
| `rides` | ride: pattern, day, vehicle, operator, mode, scheduled start | defined from operator, line, journey number, vehicle and scheduled start |
| `stretches` | distinct run of stops, with its map cell | hash of its stop codes, split where the roads differ by over 50 m, so lines serving the same stops over the same road share it |
| `traversals` | ride over a stretch: start, end, log travel time, gaps | map cell, part of day, then stretch and start time |
| `neighbours` | pair of related stretches: overlap or adjacency, direction, overlap share | stretch pair |
| `days` | day: ordinary, holiday, vacation or disrupted; fit or test | date |

Pairs of traversals are joined when needed and not stored.

**Raw data is never changed.** *(Decided by the user.)* `data/raw/` holds only original downloads, exactly as received: the snapshot files for the whole country with every field, and the daily timetable files. The pipeline never changes these files, and recorded checksums show if one has changed. They are not locked, and there is no backup copy *(both decided by the user)*. Every table can be rebuilt from them, so a mistake in cleaning, a new area or a different stretch rule never needs a new download. Nothing the pipeline computes is written there.

**Sources.**

- **Positions** come from the per-minute snapshot files Open Bus publishes (about 230 MB a day), kept unchanged as the permanent source. They stay online for about 7 days. They hold the same reports as the API.
- **Rides** are not taken from the Open Bus database. It merges separate rides when an operator sends no journey number. Most reports without a number are not rides at all: between rides a vehicle sends one or two with a made-up start time and sometimes another line. They are told apart by one fact: their distance along the route never advances. On 2026-12-10 and 12-15 this removed 6,118 and 7,567 false rides and kept 350 and 504 real rides that lack a number. No false ride had a single timed stop.
- **Timetable:** the Ministry's full daily file (about 150 MB), from the archive Open Bus keeps of every day. It holds lines, stops, roads and planned departures, including those after midnight, so the Stride API is no longer used. Each line has one stop sequence and one road per day.

## 7. Approaches considered

For the overall next step:

| Approach | Summary | Outcome |
|---|---|---|
| A. Measure first | Measure deviations and dependence, then choose the model | **Chosen by the user**, from experience |
| B. Baseline first | Build an independent per-segment model with calibrated uncertainty, then add coupling and measure its gain | Not chosen. Its baseline may still serve as a yardstick later |
| C. Network directly | Build a state-based network model straight away | Not chosen: no baseline to judge it against and no published example |

For the dependence analysis itself:

| Approach | Outcome |
|---|---|
| Correlations split by time of day, then by congestion state | **Rejected.** Correlation is not the target quantity, and splitting by states defined from the pair's own values biases correlations downward (range restriction) |
| States with independence within states | **Rejected by the user.** Conditioning on states is an approximation that makes the within-state relationship close to Gaussian; it does not remove the dependence |
| Mixture of bivariate Gaussians per state combination, with the full conditional distribution compared across three models on held-out days | **Chosen** |

## 8. Decided by the user

- The real target is a good estimate of the whole distribution of travel times.
- Measure before modelling.
- Measure the distribution of deviations from expected travel time, split by time of day.
- The target is the conditional distribution P(x_i | x_j), not correlation.
- Condition on the congestion states of both segments; within a state combination, assume joint Gaussian and estimate the correlation.
- A state is defined by its own distribution of deviations, not by an expected deviation. States differ in both centre and spread.
- Nothing that varies by hour is subtracted before the dependence models (follows from the previous point; agreed after review).
- Time of day as such has no physical effect on dependence; the study tests this.
- Segments may be split finely (by line) if the dependence between them can be learned.
- Share each segment's state-conditional mean and spread across its neighbours, and test that assumption.
- Build on Open Bus data for now. The Ministry's finer feed is a separate track.
- Buses, light rail and trains use the same framework; there is no separate model for rail.
- Overlapping stretches, including those of different lines, are essential to check. Far-apart stretches are not needed.
- Disrupted days are not used for fitting, but performance is checked on them.
- Adjacency covers only the immediately adjacent stretch in each direction; no second hop.

## 9. Left to the builder

- Exact study period and area boundary, within 6.1.
- Stretch length rule, within 6.2.
- Method for matching rides to GTFS trips and deriving stop passage times.
- Fitting procedure for the mixture models (for example EM), initialisation and convergence checks.
- Time window for different-bus pairs, and the τ bins.
- Distance threshold for grouping stops at the same location, and the method and buffer width for measuring shape overlap (6.4b).
- Method for estimating measurement error, within 6.7.
- Hour bins for the time-dependent models.
- Download pacing, and whether the Open Bus project offers a bulk export that would be preferable to the API.
- Figure and report layout.

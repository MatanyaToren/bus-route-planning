#!/bin/bash
# Runs every measurement on all ordinary days that are processed, and builds the journal.
# One script after the other, each under the memory limit of analysis/run.sh. A script whose code, days, settings and input tables
# have not changed since its last good run is skipped (FORCE=1 runs everything). The travel times of every stretch are kept in
# data/analysis/stretches (analysis/stretches.py), built for new days by the first script that needs them.
set -e
export LIMIT=${LIMIT:-12G}  # hour_or_before, within_levels and neighbours need 7.5 to 9.3 GB, more than the 6G a single run gets by default
cd "$(dirname "$0")/.."
for step in foundations arrivals stop_bounds stop_error section_error same_hour_or_level one_section lines families; do bash analysis/run.sh $step; done
echo "the fair check of taking one hour at a time: as many buses in every case, by hour and by congestion"
for split in hour state; do SPLIT=$split SAME=250 LOG=families_${split}_250 bash analysis/run.sh families; done
LIMIT=12G bash analysis/run.sh fine_levels
for step in two_groups lights bus_differences in_seconds predict by_congestion spread_by_congestion tails tails_around ridges real_or_usable same_hour neighbours next_section neighbour_noise within_levels hour_or_before bends roads_that_meet meeting_sections later disrupted_days luck; do bash analysis/run.sh $step; done
echo "with the tighter cap of four times the median, for comparison"
for step in neighbours bends; do CAP=4 LOG=${step}_cap4 bash analysis/run.sh $step; done
uv run python analysis/traffic_signals.py  # the positions of the traffic lights, downloaded once
bash analysis/run.sh why_sections_differ
LIMIT=16G bash analysis/run.sh tails_ahead
LIMIT=14G bash analysis/run.sh tails_examples
bash analysis/run.sh light_groups
LIMIT=16G bash analysis/run.sh lead_time
LIMIT=16G bash analysis/run.sh jam_ahead
LIMIT=16G bash analysis/run.sh formula_day
LIMIT=16G bash analysis/run.sh jam_length
LIMIT=20G bash analysis/run.sh extreme_jams
LIMIT=8G bash analysis/run.sh extreme_days
LIMIT=20G bash analysis/run.sh same_buses
LIMIT=12G bash analysis/run.sh level_times
LIMIT=20G bash analysis/run.sh worst_jams
LIMIT=16G bash analysis/run.sh jam_neighbours
LIMIT=18G bash analysis/run.sh level_moves
LIMIT=12G bash analysis/run.sh tail_shape
LIMIT=16G bash analysis/run.sh more_families
bash analysis/run.sh journal

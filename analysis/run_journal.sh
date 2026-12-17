#!/bin/bash
# Runs every measurement on all ordinary days that are processed, and builds the journal.
# One script after the other, each under the memory limit of analysis/run.sh.
set -e
cd "$(dirname "$0")/.."
for step in foundations arrivals one_section lines families; do bash analysis/run.sh $step; done
echo "the fair check of taking one hour at a time: as many buses in every case, by hour and by congestion"
for split in hour state; do SPLIT=$split SAME=250 LOG=families_${split}_250 bash analysis/run.sh families; done
# in_seconds keeps the travel times of 1, 3 and 8 sections that predict and by_congestion read
for step in two_groups lights which_bus in_seconds predict by_congestion tails ridges real_or_usable neighbours bends roads_that_meet spread_ahead luck; do bash analysis/run.sh $step; done
echo "with the tighter cap of four times the median, for comparison"
for step in neighbours bends; do CAP=4 LOG=${step}_cap4 bash analysis/run.sh $step; done
bash analysis/run.sh journal

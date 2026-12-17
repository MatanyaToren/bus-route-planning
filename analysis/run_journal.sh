#!/bin/bash
# Runs every measurement on all ordinary days that are processed, and builds the journal.
# One script after the other, each under the memory limit of analysis/run.sh.
set -e
cd "$(dirname "$0")/.."
for step in foundations one_section families two_groups lights which_bus in_seconds neighbours bends roads_that_meet spread_ahead luck; do bash analysis/run.sh $step; done
echo "with the tighter cap of four times the median, for comparison"
for step in neighbours bends; do CAP=4 LOG=${step}_cap4 bash analysis/run.sh $step; done
bash analysis/run.sh journal

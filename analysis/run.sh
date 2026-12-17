#!/bin/bash
# Runs one analysis script with a hard limit on its memory, one at a time. A script that needs more is stopped by itself;
# without the limit it took down all of WSL (17 December 2026, several times).
#   bash analysis/run.sh neighbours            output in data/logs/neighbours.txt
cd "$(dirname "$0")/.."
name=$1; log=${LOG:-$name}; limit=${LIMIT:-6G}
exec 9> data/logs/analysis.lock; flock 9
echo "== $log, $(date +%H:%M)"
systemd-run --user --scope -q -p MemoryMax=$limit -p MemorySwapMax=0 env POLARS_MAX_THREADS=8 OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 \
  /usr/bin/time -f "%e s, %M KB" uv run python analysis/$name.py > data/logs/$log.txt 2>&1
code=$?
tail -1 data/logs/$log.txt
[ $code -eq 0 ] || echo "$log stopped with code $code (137: over the memory limit of $limit)"
exit $code

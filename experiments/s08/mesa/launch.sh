#!/bin/bash
# Usage: launch.sh RUN_DIR. Fresh attempt: the S06 seed, then the run. Appends one line per
# attempt to RUN_DIR/attempts.log (plan run_rules.per_attempt_record); the extras append the
# stop to LOGS/s08_stop.txt.
export MESASDK_ROOT=$HOME/mesasdk; source $MESASDK_ROOT/bin/mesasdk_init.sh
export MESA_DIR=$HOME/mesa/mesa-26.04.1 OMP_NUM_THREADS=2
cd "$1" || exit 1
echo "fresh start $(date -u +%FT%TZ) host $(hostname)" >> attempts.log
cp inlist_seed inlist && nice -n 10 ./rn > seed.log 2>&1 && cp inlist_run inlist && nice -n 10 ./rn > run.log 2>&1
st=$?
echo "fresh end $(date -u +%FT%TZ) exit $st" >> attempts.log
echo "exit $st" > finished.txt

#!/bin/bash
# Usage: restart.sh RUN_DIR [PHOTO]. After a host interruption only (plan run_budget): continues
# the run from its newest photo (or PHOTO, for the driver check). MESA appends to
# LOGS/history.data, the extras restore the retained branch's state from LOGS/s08_state.dat,
# and the wall clock keeps counting.
export MESASDK_ROOT=$HOME/mesasdk; source $MESASDK_ROOT/bin/mesasdk_init.sh
export MESA_DIR=$HOME/mesa/mesa-26.04.1 OMP_NUM_THREADS=2
cd "$1" || exit 1
photo=${2:-$(ls -t photos | head -1)}
test -n "$photo" || { echo "no photo in $1/photos"; exit 1; }
n=$(ls run.restart*.log 2>/dev/null | wc -l)
echo "restart start $(date -u +%FT%TZ) host $(hostname) photo $photo" >> attempts.log
cp inlist_run inlist && nice -n 10 ./re "$photo" > "run.restart$((n+1)).log" 2>&1
st=$?
echo "restart end $(date -u +%FT%TZ) exit $st" >> attempts.log
echo "exit $st" > finished.txt

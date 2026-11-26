#!/bin/bash
# Usage: setup.sh S06_INPUT S02_INPUT RUN_DIR CONTROL START
#   START is an S06 seed inlist name (inlist_seed, inlist_seed_deut), built by
#   launch.sh, or the path of a saved model, copied as start.mod.
# Same build recipe as S06's setup.sh; the S06 extras and run.f90 are used unchanged.
set -e
export MESASDK_ROOT=$HOME/mesasdk; source $MESASDK_ROOT/bin/mesasdk_init.sh
export MESA_DIR=$HOME/mesa/mesa-26.04.1 OMP_NUM_THREADS=2
s06=$1; s02=$2; run=$3
test ! -e "$run"
cp -r "$MESA_DIR/star/work" "$run"
cp "$s06/run.f90" "$s06/run_star_extras.f90" "$run/src/"
cp "$s02/inlist_$4" "$run/inlist_run"
case $5 in inlist_*) cp "$s06/$5" "$run/inlist_seed";; *) cp "$5" "$run/start.mod";; esac
cp "$MESA_DIR/star/defaults/history_columns.list" "$run/history_columns.list"
cat "$s06/history_columns_energy_additions.list" "$s02/history_columns_s02_additions.list" >> "$run/history_columns.list"
cd "$run" && nice -n 10 ./mk > mk.log 2>&1
sha256sum inlist_run src/run.f90 src/run_star_extras.f90 history_columns.list $(ls inlist_seed start.mod 2>/dev/null) > inputs.sha256
echo "built $run"

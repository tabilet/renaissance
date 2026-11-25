#!/bin/bash
# Usage: setup.sh INPUT_DIR RUN_DIR INLIST_NAME [SEED_INLIST]. Builds one run directory from MESA's work template.
set -e
export MESASDK_ROOT=$HOME/mesasdk; source $MESASDK_ROOT/bin/mesasdk_init.sh
export MESA_DIR=$HOME/mesa/mesa-26.04.1 OMP_NUM_THREADS=2
in=$1; run=$2
test ! -e "$run"
cp -r "$MESA_DIR/star/work" "$run"
cp "$in/run.f90" "$in/run_star_extras.f90" "$run/src/"
cp "$in/${4:-inlist_seed}" "$run/inlist_seed"; cp "$in/inlist_$3" "$run/inlist_run"
cp "$MESA_DIR/star/defaults/history_columns.list" "$run/history_columns.list"
cat "$in/history_columns_energy_additions.list" >> "$run/history_columns.list"
cd "$run" && nice -n 10 ./mk > mk.log 2>&1
sha256sum inlist_seed inlist_run src/run.f90 src/run_star_extras.f90 history_columns.list > inputs.sha256
echo "built $run"

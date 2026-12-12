#!/bin/bash
# Usage: setup.sh RUN_NAME RUN_DIR. Builds one S08 run directory (plan.json runs) from MESA's
# work template: S06's run.f90, seed inlist and history column additions, S08's extras and
# inlist_<RUN_NAME>, and the run's driver table as inflow.dat (none for h_qual).
set -e
here=$(cd "$(dirname "$0")" && pwd); s06=$here/../../s06/mesa; tables=$here/../inputs
export MESASDK_ROOT=$HOME/mesasdk; source $MESASDK_ROOT/bin/mesasdk_init.sh
export MESA_DIR=$HOME/mesa/mesa-26.04.1 OMP_NUM_THREADS=2
name=$1; run=$2
case $name in
   c_slow|h_slow|c_slow_t1|c_slow_t2|c_slow_t3) table=slow ;;
   c_mid|c_mid_mesh|c_mid_dt|h_mid) table=middle ;;
   c_fast|h_fast) table=fast ;;
   c_fast3072) table=fast_3072 ;;
   h_qual) table= ;;
   *) echo "unknown run $name"; exit 1 ;;
esac
test -f "$here/inlist_$name"
test ! -e "$run"
cp -r "$MESA_DIR/star/work" "$run"
cp "$s06/run.f90" "$here/run_star_extras.f90" "$run/src/"
cp "$s06/inlist_seed" "$run/inlist_seed"; cp "$here/inlist_$name" "$run/inlist_run"
cp "$MESA_DIR/star/defaults/history_columns.list" "$run/history_columns.list"
cat "$s06/history_columns_energy_additions.list" >> "$run/history_columns.list"
files="inlist_seed inlist_run src/run.f90 src/run_star_extras.f90 history_columns.list"
if [ -n "$table" ]; then cp "$tables/$table.dat" "$run/inflow.dat"; files="$files inflow.dat"; fi
echo "$name" > "$run/run_name.txt"
cd "$run" && nice -n 10 ./mk > mk.log 2>&1
sha256sum $files > inputs.sha256
echo "built $run ($name${table:+, $table.dat})"

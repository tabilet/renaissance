#!/bin/bash
export MESASDK_ROOT=$HOME/mesasdk; source $MESASDK_ROOT/bin/mesasdk_init.sh
export MESA_DIR=$HOME/mesa/mesa-26.04.1 OMP_NUM_THREADS=2
cd "$1" && cp inlist_seed inlist && ./rn > seed.log 2>&1 && cp inlist_run inlist && ./rn > run.log 2>&1; echo "exit $?" > finished.txt

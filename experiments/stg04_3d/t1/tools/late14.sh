#!/bin/bash
# late restart exactness, grackle on (Q) and off (P): full run stopped at cycle 92 against a run
# stopped at 90 and restarted to 92; plus H (grackle on, stopped at 90) restarted to 92 (H3)
B=/tmp/lopt/bin-fb15/enzo; IC=/tmp/lruns/cosmo_ic; R=/tmp/lruns/late14
FX=/home/claude/renaissance/experiments/stg04_3d/t1/fixtures_cosmo32.enzo
export OMPI_ALLOW_RUN_AS_ROOT=1 OMPI_ALLOW_RUN_AS_ROOT_CONFIRM=1
rm -rf $R; mkdir -p $R
mk() { mkdir -p $R/$1; sed -e "s/^StopCycle .*/StopCycle = $2/" -e 's/^CycleSkipDataDump .*/CycleSkipDataDump = 1000/' -e "s/^use_grackle .*/use_grackle = $3/" $FX > $R/$1/run.enzo
  for f in $IC/Grid* $IC/Particle*; do ln -s $f $R/$1/; done; }
mk Z0 92 1; mk Z90 90 1
sed -i 's/^CycleSkipDataDump .*/CycleSkipDataDump = 10/' $R/Z90/run.enzo
mk Z10 92 1; sed -i 's/^CycleSkipDataDump .*/CycleSkipDataDump = 10/' $R/Z10/run.enzo
for x in Z0 Z10 Z90; do (cd $R/$x && mpirun --oversubscribe -np 2 $B run.enzo > out.txt 2> err.txt; echo "$x rc=$?" >> $R/status) & done
wait
S=$(awk '{print $3}' $R/Z90/OutputLog | tail -1); SD=$(dirname $S); SN=$(basename $S)
mkdir -p $R/Z2/$SD && for f in $R/Z90/$SD/*; do ln $f $R/Z2/$SD/; done
rm $R/Z2/$SD/$SN && sed -e 's/^StopCycle .*/StopCycle = 92/' $R/Z90/$SD/$SN > $R/Z2/$SD/$SN
for f in $IC/Grid* $IC/Particle*; do ln -s $f $R/Z2/; done
(cd $R/Z2 && mpirun --oversubscribe -np 2 $B -r $SD/$SN > out.txt 2> err.txt; echo "Z2 rc=$?" >> $R/status)
echo done >> $R/status

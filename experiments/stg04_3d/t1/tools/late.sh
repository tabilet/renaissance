#!/bin/bash
# late restart exactness, grackle on (Q) and off (P): full run stopped at cycle 92 against a run
# stopped at 90 and restarted to 92; plus H (grackle on, stopped at 90) restarted to 92 (H3)
B=/tmp/lopt/bin-fb11/enzo; IC=/tmp/lruns/cosmo_ic; R=/tmp/lruns/late
FX=/home/claude/renaissance/experiments/stg04_3d/t1/fixtures_cosmo32.enzo
export OMPI_ALLOW_RUN_AS_ROOT=1 OMPI_ALLOW_RUN_AS_ROOT_CONFIRM=1
rm -rf $R; mkdir -p $R
mk() { mkdir -p $R/$1; sed -e "s/^StopCycle .*/StopCycle = $2/" -e 's/^CycleSkipDataDump .*/CycleSkipDataDump = 1000/' -e "s/^use_grackle .*/use_grackle = $3/" $FX > $R/$1/run.enzo
  for f in $IC/Grid* $IC/Particle*; do ln -s $f $R/$1/; done; }
mk Qfull 92 1; mk Pfull 92 0; mk P90 90 0
for x in Qfull Pfull P90; do (cd $R/$x && mpirun --oversubscribe -np 2 $B run.enzo > out.txt 2> err.txt; echo "$x rc=$?" >> $R/status) & done
# H3 from the z30 test's grackle-on stop at 90
mkdir -p $R/H3/DD0009 && for f in /tmp/lruns/z30/H/DD0009/*; do ln $f $R/H3/DD0009/; done
rm $R/H3/DD0009/DD0009 && sed -e 's/^StopCycle .*/StopCycle = 92/' -e 's/^CycleSkipDataDump .*/CycleSkipDataDump = 1000/' /tmp/lruns/z30/H/DD0009/DD0009 > $R/H3/DD0009/DD0009
for f in $IC/Grid* $IC/Particle*; do ln -s $f $R/H3/; done
(cd $R/H3 && mpirun --oversubscribe -np 2 $B -r DD0009/DD0009 > out.txt 2> err.txt; echo "H3 rc=$?" >> $R/status)
wait
S=$(awk '{print $3}' $R/P90/OutputLog | tail -1); SD=$(dirname $S); SN=$(basename $S)
mkdir -p $R/P2/$SD && for f in $R/P90/$SD/*; do ln $f $R/P2/$SD/; done
rm $R/P2/$SD/$SN && sed -e 's/^StopCycle .*/StopCycle = 92/' $R/P90/$SD/$SN > $R/P2/$SD/$SN
for f in $IC/Grid* $IC/Particle*; do ln -s $f $R/P2/; done
(cd $R/P2 && mpirun --oversubscribe -np 2 $B -r $SD/$SN > out.txt 2> err.txt; echo "P2 rc=$?" >> $R/status)
echo done >> $R/status

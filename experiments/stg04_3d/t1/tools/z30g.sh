#!/bin/bash
# F/G: segment-2 restart at 97 (from the z = 30 stop); H/H2: segment-1 restart at 90 (fresh start)
B=/tmp/lopt/bin-fb11/enzo; IC=/tmp/lruns/cosmo_ic; R=/tmp/lruns/z30; N=RedshiftOutput0000
FX=/home/claude/renaissance/experiments/stg04_3d/t1/fixtures_cosmo32.enzo
export OMPI_ALLOW_RUN_AS_ROOT=1 OMPI_ALLOW_RUN_AS_ROOT_CONFIRM=1
rm -rf $R/F $R/G $R/H $R/H2; mkdir -p $R/F/RD0000 $R/H
for f in $R/B/RD0000/*; do ln $f $R/F/RD0000/; done
rm $R/F/RD0000/$N && sed -e "s/^CosmologyFinalRedshift .*/CosmologyFinalRedshift = 25/" -e "s/^StopCycle .*/StopCycle = 97/" -e "s/^CycleSkipDataDump .*/CycleSkipDataDump = 1/" $R/B/RD0000/$N > $R/F/RD0000/$N
sed -e 's/^StopCycle .*/StopCycle = 90/' -e 's/^CycleSkipDataDump .*/CycleSkipDataDump = 10/' $FX > $R/H/run.enzo
echo "CosmologyOutputRedshift[0] = 30.0" >> $R/H/run.enzo
for x in F H; do for f in $IC/Grid* $IC/Particle*; do ln -s $f $R/$x/; done; done
(cd $R/F && mpirun --oversubscribe -np 2 $B -r RD0000/$N > out.txt 2> err.txt; echo "F rc=$?" >> $R/status) &
(cd $R/H && mpirun --oversubscribe -np 2 $B run.enzo > out.txt 2> err.txt; echo "H rc=$?" >> $R/status)
wait
# G from F's stop at 97; H2 from H's stop at 90, each with a dump every cycle
for pair in "F G" "H H2"; do set -- $pair
  S=$(awk '{print $3}' $R/$1/OutputLog | tail -1); SD=$(dirname $S); SN=$(basename $S)
  mkdir -p $R/$2/$SD && for f in $R/$1/$SD/*; do ln $f $R/$2/$SD/; done
  rm $R/$2/$SD/$SN && sed -e "s/^StopCycle .*/StopCycle = 101/" -e "s/^CycleSkipDataDump .*/CycleSkipDataDump = 1/" $R/$1/$SD/$SN > $R/$2/$SD/$SN
  for f in $IC/Grid* $IC/Particle*; do ln -s $f $R/$2/; done
done
(cd $R/G && mpirun --oversubscribe -np 2 $B -r $(awk '{print $3}' $R/F/OutputLog | tail -1) > out.txt 2> err.txt; echo "G rc=$?" >> $R/status) &
(cd $R/H2 && mpirun --oversubscribe -np 2 $B -r $(awk '{print $3}' $R/H/OutputLog | tail -1) > out.txt 2> err.txt; echo "H2 rc=$?" >> $R/status)
wait; echo gdone >> $R/status

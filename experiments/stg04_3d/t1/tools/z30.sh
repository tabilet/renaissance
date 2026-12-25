#!/bin/bash
# z = 30 hand-over: A unbroken to z = 25 with a redshift output at z = 30; B segment 1 to z = 30
# with the same output; C restarts from B's phase-1 stop with CosmologyFinalRedshift = 25.
B=/tmp/lopt/bin-fb11/enzo; IC=/tmp/lruns/cosmo_ic; R=/tmp/lruns/z30
FX=/home/claude/renaissance/experiments/stg04_3d/t1/fixtures_cosmo32.enzo
rm -rf $R && mkdir -p $R/A $R/B $R/C
mk() {  # dir finalz
  sed -e 's/^StopCycle .*/StopCycle = 100000/' -e 's/^CycleSkipDataDump .*/CycleSkipDataDump = 10/' \
      -e "s/^CosmologyFinalRedshift .*/CosmologyFinalRedshift = $2/" $FX > $1/run.enzo
  echo "CosmologyOutputRedshift[0] = 30.0" >> $1/run.enzo
  for f in $IC/Grid* $IC/Particle*; do ln -s $f $1/; done
}
export OMPI_ALLOW_RUN_AS_ROOT=1 OMPI_ALLOW_RUN_AS_ROOT_CONFIRM=1
mk $R/A 25; mk $R/B 30
(cd $R/A && mpirun --oversubscribe -np 2 $B run.enzo > out.txt 2> err.txt; echo "A rc=$?" >> $R/status) &
(cd $R/B && mpirun --oversubscribe -np 2 $B run.enzo > out.txt 2> err.txt; echo "B rc=$?" >> $R/status)
wait
# C: from B's last data dump (the stop), segment 2's end
S=$(ls -d $R/B/DD* | sort | tail -1); N=$(basename $S)
mkdir -p $R/C/$N && for f in $S/*; do ln $f $R/C/$N/; done
rm $R/C/$N/$N && sed -e "s/^CosmologyFinalRedshift .*/CosmologyFinalRedshift = 25/" $S/$N > $R/C/$N/$N
for f in $IC/Grid* $IC/Particle*; do ln -s $f $R/C/; done
(cd $R/C && mpirun --oversubscribe -np 2 $B -r $N/$N > out.txt 2> err.txt; echo "C rc=$?" >> $R/status)
echo done >> $R/status

#!/bin/bash
B=/tmp/lopt/bin-fb11/enzo; IC=/tmp/lruns/cosmo_ic; R=/tmp/lruns/z30
export OMPI_ALLOW_RUN_AS_ROOT=1 OMPI_ALLOW_RUN_AS_ROOT_CONFIRM=1
rm -rf $R/G $R/H2
for pair in "F G DD0012" "H H2 DD0009"; do set -- $pair
  mkdir -p $R/$2/$3 && for f in $R/$1/$3/*; do ln $f $R/$2/$3/; done
  rm $R/$2/$3/$3 && sed -e "s/^StopCycle .*/StopCycle = 101/" -e "s/^CycleSkipDataDump .*/CycleSkipDataDump = 1/" $R/$1/$3/$3 > $R/$2/$3/$3
  for f in $IC/Grid* $IC/Particle*; do ln -s $f $R/$2/; done
done
(cd $R/G && mpirun --oversubscribe -np 2 $B -r DD0012/DD0012 > out.txt 2> err.txt; echo "G rc=$?" >> $R/status) &
(cd $R/H2 && mpirun --oversubscribe -np 2 $B -r DD0009/DD0009 > out.txt 2> err.txt; echo "H2 rc=$?" >> $R/status)
wait; echo hdone >> $R/status

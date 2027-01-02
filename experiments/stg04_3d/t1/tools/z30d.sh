#!/bin/bash
# matched-schedule positive control: from the z = 30 stop, segment 2 stopped at cycle 100 by
# StopCycle (no dt clip) and resumed to z = 25, against the uninterrupted segment 2 (C)
B=/tmp/lopt/bin-fb11/enzo; IC=/tmp/lruns/cosmo_ic; R=/tmp/lruns/z30; N=RedshiftOutput0000
export OMPI_ALLOW_RUN_AS_ROOT=1 OMPI_ALLOW_RUN_AS_ROOT_CONFIRM=1
rm -rf $R/D $R/E; mkdir -p $R/D/RD0000
for f in $R/B/RD0000/*; do ln $f $R/D/RD0000/; done
rm $R/D/RD0000/$N && sed -e "s/^CosmologyFinalRedshift .*/CosmologyFinalRedshift = 25/" -e "s/^StopCycle .*/StopCycle = 100/" $R/B/RD0000/$N > $R/D/RD0000/$N
for f in $IC/Grid* $IC/Particle*; do ln -s $f $R/D/; done
(cd $R/D && mpirun --oversubscribe -np 2 $B -r RD0000/$N > out.txt 2> err.txt; echo "D rc=$?" >> $R/status)
S=$(awk '{print $3}' $R/D/OutputLog | tail -1); SD=$(dirname $S); SN=$(basename $S)
mkdir -p $R/E/$SD && for f in $R/D/$SD/*; do ln $f $R/E/$SD/; done
rm $R/E/$SD/$SN && sed -e "s/^StopCycle .*/StopCycle = 100000/" $R/D/$SD/$SN > $R/E/$SD/$SN
for f in $IC/Grid* $IC/Particle*; do ln -s $f $R/E/; done
(cd $R/E && mpirun --oversubscribe -np 2 $B -r $SD/$SN > out.txt 2> err.txt; echo "E rc=$?" >> $R/status)
echo ddone >> $R/status

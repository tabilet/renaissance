#!/bin/bash
B=/tmp/lopt/bin-fb11/enzo; IC=/tmp/lruns/cosmo_ic; R=/tmp/lruns/z30
mv $R/C $R/C_refused_DD0009; mkdir -p $R/C/RD0000
S=$R/B/RD0000; N=RedshiftOutput0000
for f in $S/*; do ln $f $R/C/RD0000/; done
rm $R/C/RD0000/$N && sed -e "s/^CosmologyFinalRedshift .*/CosmologyFinalRedshift = 25/" $S/$N > $R/C/RD0000/$N
for f in $IC/Grid* $IC/Particle*; do ln -s $f $R/C/; done
export OMPI_ALLOW_RUN_AS_ROOT=1 OMPI_ALLOW_RUN_AS_ROOT_CONFIRM=1
cd $R/C && mpirun --oversubscribe -np 2 $B -r RD0000/$N > out.txt 2> err.txt; echo "C2 rc=$?" >> $R/status

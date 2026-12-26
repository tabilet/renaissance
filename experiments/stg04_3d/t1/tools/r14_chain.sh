#!/bin/bash
# r9: final binary fb9 (fallback set + restart-regrid with stop-skip + restart-grackle)
B=/tmp/lopt/bin-fb14/enzo; BT=/tmp/lopt/bin-fb10t/enzo; C=/tmp/lruns/cosmo_ic
cd /tmp/lruns
mpi(){ mpirun --oversubscribe --allow-run-as-root "$@"; }
# stop-chain: run with StopCycle s1, then resume from the last DD with the next stop
stopchain(){ local d=$1 n=$2; shift 2; local stops="$@"; local first=1
  for s in $stops; do
    if [ $first = 1 ]; then sed -i "s/^StopCycle .*/StopCycle = $s/" $d/t1.enzo; (cd $d && mpi -np $n $B t1.enzo > enzo_$s.log 2>&1; echo "rc=$?" >> done.txt); first=0
    else L=$(cd $d && ls -d DD0* | tail -1); sed -i "s/^StopCycle .*/StopCycle           = $s/" $d/$L/$L; nn=$((10#${L#DD})); dn=$(awk '/^DataDumpNumber/{print $3}' $d/$L/$L); [ "$dn" -le "$nn" ] && sed -i "s/^DataDumpNumber .*/DataDumpNumber      = $((nn+1))/" $d/$L/$L; (cd $d && mpi -np $n $B -r $L/$L > enzo_$s.log 2>&1; echo "rc=$?" >> done.txt); fi
  done; }
for n in 8 2 1; do
  for f in c z; do
    a=r14_${f}full_$n; b=r14_${f}stop_$n; rm -rf $a $b; mkdir $a $b
    if [ $f = c ]; then cp fb_r_full/t1.enzo $a/; cp fb_r_full/t1.enzo $b/; stops="12 24 36 40"; [ $n != 8 ] && stops="37 40"
    else for x in $a $b; do cp $C/Grid* $C/Particle* $x/; cp $C/cosmo.enzo $x/t1.enzo; done; stops="10 20 30"; [ $n != 8 ] && stops="17 30"; fi
    last=${stops##* }; sed -i "s/^StopCycle .*/StopCycle = $last/" $a/t1.enzo
    (cd $a && mpi -np $n $B t1.enzo > enzo.log 2>&1; echo "rc=$?" > done.txt)
    stopchain $b $n $stops
    /tmp/cm4/venv/bin/python /tmp/scripts/cmpcycle.py $a $b > r14_cmp_${f}$n.txt 2>&1; echo "rc=$?" >> r14_cmp_${f}$n.txt
    echo "$f$n" >> r14_progress
  done
done
# late cosmology chain, 2 ranks: stops 30 60 90, end at the z = 30 stop
n=2; a=r14_lfull_2; b=r14_lstop_2; rm -rf $a $b; mkdir $a $b
for x in $a $b; do cp $C/Grid* $C/Particle* $x/; sed -e 's/^CycleSkipDataDump .*/CycleSkipDataDump = 10/' $C/cosmo.enzo > $x/t1.enzo; done
sed -i "s/^StopCycle .*/StopCycle = 100000/" $a/t1.enzo
(cd $a && mpi -np $n $B t1.enzo > enzo.log 2>&1; echo "rc=$?" > done.txt)
stopchain $b $n 30 60 90 100000
/tmp/cm4/venv/bin/python /tmp/scripts/cmpcycle.py $a $b > r14_cmp_l2.txt 2>&1; echo "rc=$?" >> r14_cmp_l2.txt
echo l2 >> r14_progress
# z = 30 to 25, matched: from the segment-1 stop, segment 2 straight, and interrupted at 97 and 100
R=/tmp/lruns/z30; N=RedshiftOutput0000
for arm in s2full s2int; do d=r14_$arm; rm -rf $d; mkdir -p $d/RD0000; for f in $R/B/RD0000/*; do cp $f $d/RD0000/; done
  sed -i -e "s/^CosmologyFinalRedshift .*/CosmologyFinalRedshift = 25/" -e "s/^StopCycle .*/StopCycle = 100000/" $d/RD0000/$N
  cp $C/Grid* $C/Particle* $d/; done
(cd r14_s2full && mpi -np 2 $B -r RD0000/$N > enzo.log 2>&1; echo "rc=$?" > done.txt)
d=r14_s2int; sed -i "s/^StopCycle .*/StopCycle = 97/" $d/RD0000/$N; (cd $d && mpi -np 2 $B -r RD0000/$N > enzo_97.log 2>&1; echo "rc=$?" >> done.txt)
for s in 100 100000; do L=$(cd $d && ls -d DD0* | tail -1); sed -i "s/^StopCycle .*/StopCycle           = $s/" $d/$L/$L; nn=$((10#${L#DD})); dn=$(awk '/^DataDumpNumber/{print $3}' $d/$L/$L); [ "$dn" -le "$nn" ] && sed -i "s/^DataDumpNumber .*/DataDumpNumber      = $((nn+1))/" $d/$L/$L; (cd $d && mpi -np 2 $B -r $L/$L > enzo_$s.log 2>&1; echo "rc=$?" >> done.txt); done
/tmp/cm4/venv/bin/python /tmp/scripts/cmpcycle.py r14_s2full r14_s2int 104 > r14_cmp_s2.txt 2>&1; echo "rc=$?" >> r14_cmp_s2.txt
echo s2 >> r14_progress
grep -c "STG04: writer reordered" r14_*/enzo*.log r14_*/*/enzo*.log 2>/dev/null > r14_writer_reorders.txt; echo all > r14_all.done

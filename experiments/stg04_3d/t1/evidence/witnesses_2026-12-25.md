# STG-04 T1 local witnesses, Dec 25 (my machine only; nothing ran on yixin)

The raw comparison files and the two adapter evidence.json files were lost: the disk filled
while the late tests ran, my copies came out empty, and the run directories had already been
removed to free space. What follows is transcribed from the command output as it was printed
during the session. The tools and scripts that produced them are in `t1/tools/`
(`r14_chain.sh`, `late14.sh`, `adapter_collision.py`, `adapter_redshift.py`) and can be rerun.

## Chains, build 7d3382ce (cmpcycle.py, rcmp2 value comparison per dump)
- Collapse fixture, 8 ranks, stops 12/24/36/40 vs unbroken: last lines "cycle 30/35/40 … differences: none", rc=0 (every common cycle).
- Cosmology, 8 ranks, stops 10/20/30: "cycle 20/25/30 … differences: none", rc=0.
- Collapse, 2 ranks, stops 37/40: "cycle 35 … none; cycle 40: DD0008 vs DD0009 … none", rc=0.
- Cosmology, 2 ranks, stops 17/30: "cycle 25/30 … none", rc=0.
- Collapse, 1 rank, stops 37/40: "cycle 40: DD0008 vs DD0009 … none", rc=0.
- Cosmology, 1 rank, stops 17/30: "cycle 30: DD0006 vs DD0007 … none", rc=0.
- Late cosmology, 2 ranks, stops 30/60/90 then to the z = 30 stop (cycle 95), full listing:
  cycles 0, 10, 20, 30, 40, 50, 70, 80, 95 none; cycle 60 (210 vs 217 grids) and 90 (798 vs 787)
  differ: the stopped run's DD0006 and DD0009 are phase 1 reason 2 (written before the loop
  rebuild), the unbroken run's are phase 0 (scheduled, after it); rc=1 only for those two.
- z = 30 → 25 from z30/B RD0000, straight vs stopped at 97 and 100: "cycle 104: DD0011 vs DD0012: 726 726 differences: none", rc=0.

## Writer reorders, build 7d3382ce (count of "STG04: writer reordered" per log)
Non-zero only on 2 and 8 ranks: collapse 8-rank unbroken 7, stopped 1+3+4+1; cosmology 8-rank
unbroken 1, stopped 1 (first leg); cosmology 2-rank unbroken 1, stopped 1 (first leg); late
2-rank unbroken 1, stopped 1 (first leg). Every 1-rank log 0; z30→25 logs 0. All on the
temporary combined top grid (CommunicationCombineGrids, ParallelRootGridIO = 0).

## Build 025602ad
- Collapse 8 ranks, 40 cycles: 0 writer reorders; all 9 dumps equal in value to 7d3382ce's.
- Late tests, cosmology 2 ranks to cycle 92: no dumps, dumps every 10, stop at 90 resumed: bitwise equal (compare_dumps); 0 writer reorders, 0 repeated identities in any log.
- Real adapter from RD0000/RedshiftOutput0000 (z = 30): pending slot 0 → "RuntimeError: … cannot be restarted: pending redshift output slot 0 would be written into …", source unchanged True, nothing linked; slot 1 at z = 27 → ran, dumps (100, cpu, DD0010/DD0010), (101, redshift, RD0001/RedshiftOutput0001), (104, cpu, DD0011/DD0011), source unchanged True.

## Build 35853876
- Real adapter collision (af4): leg 1 ok (DD0000, DD0001 at cycle 6); leg 2 "Failure: … left no restartable checkpoint …; the earlier resume point is kept", source unchanged True; argv `mpirun -np 2 … -r …/attempt-002/DD0001/DD0001`; new DD0002 in attempt-002; final resume attempt-001/DD0001.

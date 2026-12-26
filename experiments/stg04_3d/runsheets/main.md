# Run sheet: main run on yixin (plan section 3)

**Status:** written, not run. Launches only after Dots accepts and Peter approves the blind
amendment, and Peter approves the main run after the forecast (prep plan §6 item 7), under the
choice rule (plan §4).

- **What it does:** one run, 256³, 1.0 Mpc/h, level 8, v_bc = 1 σ, seed S_main
  (`params/generator.MAIN`), to the chosen option's endpoint (z = 15 for A, z = 16 for B), with the
  start and cadence combination the choice rule picks; then the final drain. Nothing else of the
  project on yixin meanwhile.
- **Inputs and hashes:** this repository at the commit of the frozen amendment; T1's selected binary by its recorded hash (the patched build if T1 accepted the patch, else the unpatched build under plan §6.2's fallback censoring); the ICs for S_main, hashed; every parameter file, hashed; the frozen thresholds,
  tolerances, reducer and driver from T2 (plan §5.1); the forecast and the choice record.
- **Commands:**
  1. ICs and T1's IC checks (b) and (c) on the main box.
  2. Segment 1 through `driver/segment1.Segment1Runner`, each chunk gated by `segment1_gate` and
     each StopCPUTime from `enzo_output.fill_segment1_stop` on T2's measured phases, every chunk's
     launch-to-verified time gated by `checkpoint_in_time` against an interval shortened to the
     time left of the 7 days, every attempt charged once to the driver's ledger
     (`Config.segment1_hours` = 0); the transition dump is the verified dump at z = 30, whatever
     Enzo calls it, and failed or partial files are kept as evidence.
  3. Segment 2, the reducer and the reference pass through `driver/chain.Driver` with role
     "main", `Config.evidence` T2's `gates.T2Evidence` (or Peter's `gates.Waiver`),
     `Config.sizes` T2's sizes × 8 × 1.25 (`gates.main_run_gb`), `Config.stops` the segment-1
     `gates.StopPlan` plus one stop for the last chunk, whose StopCPUTime is the budget left, via `experiments/stg04_3d/driver/run.py`.
  4. Scoring once at z = 16 under the frozen amendment, after the run closes.
- **Budget:** 7 days elapsed, counted across segments, chunks, restarts, down time, pauses and the
  final drain.
- **Cores:** N_mpi + N_red as fixed from T2, no more than T0's physical cores.
- **Outputs:** `/srv/kinet-data/renaissance/stg04-3d/main/`: the six kept dumps, the transition dump, the reducer and reference
  records, digests, logs and the driver's state; every kept file hashed.
- **Returns on:** `local/stg04-3d-main`, with the records, hashes and the closure (scored,
  imprecise or unscored, with its reason).
- **Checks that pass or stop:** the launch gate (every scheduled write at T2 × 8 × 1.25, every
  retained file reserved, the stops' reserve, 20 GB; if not, back to Peter) and each write gate,
  segment 1's included; the watcher (free disk under 20 GB, memory over 85% of RAM, no root step
  in 2 hours); one rule for checks, pauses and failures, one failure retry; stop rules in order:
  the endpoint, a second failure, 7 days elapsed. A run that stops before z = 16 closes unscored.
- **Approval it waits for:** Dots and Peter on the amendment; Peter on the main run after the
  forecast; Peter's yes for any combination other than (i), and the support check (plan §4,
  choice rule items 4 to 6).
- **Next:** scoring, the report and M22's closure.
- **Still to write before this sheet goes to Peter:** the T2 pieces it shares (`driver/run.py`'s main-run wiring, the
  Enzo snapshot reader and the segment-2 chunk adapter); the forecast and choice record from T2
  and T3.

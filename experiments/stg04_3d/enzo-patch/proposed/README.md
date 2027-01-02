# Proposed Enzo changes (not in any T1 build)

Source notes §42. These are trials built and run only on Duet's own machine, for Dots' review
and then Peter's decision. No build in `t1/run.ENZO_BUILDS` applies them, and their digests are
not in `run.py`.

- `stg04-floor-bounded-flux.diff` (against 7409c9a with `stg04-floor-history.diff` applied):
  with `FloorHistoryBoundedColour = 1` (default 0), each sweep replaces the floor scalar's flux
  by the mass flux times an upwind face value of phi = Floor_Colour/density with a monotonized
  central slope, so phi stays within its neighbours' range; no hydro flux changes.
- `stg04-periodic-wrap.diff` (against 7409c9a; applies in the order ordered receives, this,
  floor, diagnostics, bounded flux): adds `grid::WrapParticlesPeriodic`, which moves each
  particle on its owner processor back into the domain by whole periods (half-open, as the floor
  patch does), and calls it on every level-0 grid in `RebuildHierarchy` before particles are
  transferred, for periodic dimensions only. A run with one root grid then wraps its particles
  as a run with several grids does. It replaces the earlier single-grid-wrap trial.
- `stg04-restart-state.diff` (against 7409c9a; applies after the four above): a restart that is
  not a checkpoint restart left `LevelCycleCount` at zero, and that counter sets the hydro sweep
  order (cycle modulo rank), so the first step after a restart swept in a different order; and
  text outputs wrote times with 14 significant digits (`GOUTSYM ".14g"`), so the restarted time
  was not the time the run had reached. The patch reads `LevelCycleCount` from the dump's
  Metadata group on every restart and writes text values with 17 digits. On Duet's machine,
  with both: a restart repeats the unbroken run exactly (every field and tracer, every dump to
  the end) at 1 rank on a single grid and at 8 ranks with refinement; with either one alone it
  does not.
- `stg04-tracer-velocity.diff` (against 7409c9a; applies after the five above): Enzo set tracer
  velocities in `UpdateParticlePositions` from the updated fields, whose ghost zones are not
  yet set again, so a tracer within two cells of a grid edge read mixed-time values and its
  path depended on how the level was split into grids (1 rank: one fine grid; 2 or 8 ranks:
  four). The patch keeps the call where it was (after the first velocity kick, just before
  the push, on every substep) and samples the velocity from `OldBaryonField`, the copy with
  its ghost zones made just before that substep's hydro update; it fails if that copy is
  missing. Other callers (creation, output) are unchanged. On Duet's machine (trial switch in
  the wrap build): tracer positions at 1 and 2 ranks agree to 3.3e-16 (fields bitwise equal),
  1 and 8 ranks to 4.0e-14 (fields to 3e-13); without it, 2.3e-5 and 4.7e-4. It changes the
  tracers' time-centring from the updated velocity to the substep's starting velocity; both
  are first order. (An earlier version sampled once before the substep loop; Dots' 08:38 UTC
  review found that wrong for refined levels with more than one substep.)
- `stg04-tracer-passive.diff` (against 7409c9a; independent of the others): Enzo gives each
  tracer a mass of 1e-10 (`Grid_TracerParticleCreateParticles.C`) and deposits it for gravity
  and mass flagging like any particle. With this patch, particles of type
  `PARTICLE_TYPE_TRACER` deposit no mass in `DepositParticlePositions` and
  `DepositParticlePositionsLocal`, by type and whatever `TracerParticleOn` says (tracers are
  created from the `TracerParticleCreation*` parameters, and deposited, even with
  `TracerParticleOn = 0`); their stored mass is kept. The particle time-step limit is left as
  it is. On Duet's machine (trial switches, floor test 1's collapse, 8 ranks, 5 cycles with a
  dump at each): with the mass filter, the gas is bitwise equal at every dump, with the same
  times, to the same run with no particles at all; without it, it differs by 7e-13 after one
  cycle. Leaving tracers out of the time-step limit changed nothing in this run, with or
  without the filter.
- `stg04-t1-transport-ic.diff` (a change to `stg04-t1-diagnostics.diff`, applied on top of it):
  floor test 4's transport control (Peter's 13:10 UTC choice). With `T1TransportOn`, a new
  run sets every cell, ghost zones included, to the exact cell average of a periodic slab
  along `T1TransportAxis` between `T1TransportSlab` (density f*rho_in + (1 - f)*rho_out,
  Floor_Colour f*rho_in, uniform `T1TransportPressure` and `T1TransportVelocity`), and with
  `T1FloorColourRegionFlagTracers` flags the tracers inside. PPM only; bad inputs stop the run.
  Scoring is `t1/transport.py`.
- `stg04-floor-log.diff` (against 7409c9a; for the fallback route, Peter's 14:15 UTC choice;
  replaces `stg04-floor-history.diff` and `stg04-t1-diagnostics.diff` in that build, and
  applies after the restart, wrap, tracer-velocity and tracer-passive patches): with
  `FloorLog = 1`, each PPM call where the minimum-pressure floor raised a cell's pressure
  (floored pressure above the same pressure computed with coefficient 0, so the floor can only
  act on the finest allowed level) appends to `floor_log.<rank>.txt` a line
  `FLOOR t dx nall nact mact ntr ncell` (cells raised with ghosts, active cells raised, their
  mass, tracer hits, CELL lines). `FloorLogCells = 1` adds one `CELL t x y z active rho
  p_unfloored p_floored` line per raised cell (for tests only: 2.6 GB in a 40-cycle collapse).
  Each rank keeps the earliest time each tracer sat in a raised active cell, and before every
  dump writes them as `RAISED id t_first` (sorted by id) and closes the stretch with
  `CHECK t cycle nfloor nraised ncell`, written by every rank even with nothing to report.
  Write errors and non-finite pressures or tracer positions stop the run. It changes no field.
  On Duet's machine (8 ranks): floor test 1's collapse to level 8, 40 cycles, log on (with
  cells) and off: all 9 dumps bitwise equal; 57,398 FLOOR lines, 15.5 million raised cells
  (5.4 million active), 3,884 tracers raised; CHECK totals equal the lines. Pancake with the
  floor at 16 (raises every cell every step at this resolution): 5 dumps bitwise equal, CHECKs
  complete. Pancake with the floor at 1e-12: only CHECK lines.
- `stg04-restart-regrid.diff` (against 7409c9a; independent of the others; found while testing
  the floor log's restart join, source notes §42; revised after Dots' 16:36 UTC review): the main
  loop's rebuild from level 0 (`EvolveHierarchy.C`, just before each regular output check) flags
  cells over the whole grid allocation while the top grid's ghost zones still hold what the hydro
  step left; a restart from the dump written right after it sets them afresh before its own
  start-up rebuild, so the two rebuilds can make different grids (floor test 1's collapse
  restarted from its cycle-35 dump: 7 of 65 grids changed shape, root particles 6,066 vs 7,964,
  and the run differed from its second step on, in plain Enzo as with the other patches). The
  patch sets the top grid's ghost-zone **field** values just before that rebuild, as the start-up
  does: `grid::SetExternalBoundaryValues` gains `WithParticles` (default TRUE, so every native
  caller is unchanged), and the helper passes FALSE so no particle is moved; it copies overlaps
  with its own loop that stops the run on any failed copy (`CopyOverlappingZones` prints and
  returns SUCCESS); a boundary that fails is an error, not prepared on the fly; it refuses any
  hydro method but PPM, MHD and random forcing; it keeps the native `FORCE_MSG_PROGRESS`
  barriers; the rebuild's return is now checked. The hydro kernel is unchanged, but the mesh
  near top-grid edges changes, so runs differ from runs without it: a separately qualified mesh
  policy change, not a pass of the restart gate. On Duet's machine (8 ranks, the full fallback
  set): the collapse restarted from its cycle-35 dump, and the collapse stopped by Enzo's own
  scheduled restart (`CycleSkipRestartDump = 37`, restart dump, resume), are both bitwise equal
  to the unbroken run at cycle 40 with the same times; a restart that takes no step leaves the
  dump's grids unchanged; the first version (which also wrapped particles) gave bitwise the same
  collapse, and its KH control restarted from DD0002 was bitwise equal at DD0004 and DD0008.
  Communication is fail-closed (after Dots' 17:27 and 18:00 UTC reviews): the returns of
  `CommunicationSendRegion`, `CommunicationBufferedSend`, `MPI_Irecv` and the blocking `MPI_Recv`
  (with `MPI_Get_count`) are checked; before `CommunicationReceiveHandler` consumes any buffer,
  the helper completes every receive it posted with a checked `MPI_Waitall` and checks that each
  is an overlap copy, each request is null, the count equals the size posted, and the source and
  tag are the expected ones; afterwards every receive must have been consumed. Under
  `STG04_TRIAL_HOOKS` (trial builds only) `STG04_TRIAL_RECV_FAIL=count|status` injects a
  completion failure on `STG04_TRIAL_RECV_FAIL_RANK`. Receive-slot capacity is checked before any slot is written, the
  refresh refuses a non-empty receive stack on entry, and `CommunicationSendRegion`'s size
  products are checked before they are formed. The loop rebuild is also skipped on any stop
  (`Stop == TRUE`), not only on a scheduled restart, so a stop dump restarts exactly: a dump
  written after the loop rebuild is rebuilt again on restart, which in a cosmology run changes
  the subgrid size limits and the grids.
- `stg04-restart-grackle.diff` (against 7409c9a; independent of the others): Grackle is set up
  with the units at the time passed to `GrackleReadParameters`, and its rate tables are
  converted with them; in a comoving run Enzo passed the restart time on a restart, so the
  restarted run's chemistry differed from the unbroken run's from the first step. The patch
  passes the initial redshift's time (`InitialTimeInCodeUnits`) whenever `ComovingCoordinates`
  is on; a new run's `MetaData.Time` is exactly that time, so a new run is unchanged.

## stg04-particle-order.diff (proposed, after the restart-grackle patch)

Found on the real build, cosmology fixture (spec §7a): every dump write re-sorts each grid's
particles in memory with `SortParticlesByNumber`, a quicksort on the particle number alone.
Dark matter and tracer numbers overlap, so the sort is not canonical, and the new order changes
the rounding of later particle sums (deposition). Early in a run this did not show; by cycle 92
(z ≈ 32) an uninterrupted run that writes a dump every 10 cycles differs from one that writes
none, and a restart from a phase-1 stop differs from the run it was stopped from (up to about
2 × 10⁻⁸ relative in a trace species, 3 × 10⁻⁹ in velocities, 2 × 10⁻¹³ in energies, same grids
and tree). Two identical runs are bitwise equal, so the build is deterministic.

The patch adds `grid::Stg04SortParticlesCanonical`, a stable merge sort of an index permutation
by (type, number), which is a strict order (numbers are unique within a type), applied to every
particle array. `RebuildHierarchy` calls it on every grid of every rebuilt level after the grid
IDs are set, and the dump writers call it in place of `SortParticlesByNumber` (unless
`OutputParticleTypeGrouping`), so a write after a rebuild finds the order already canonical
and changes nothing, and a restart's start-up rebuild reaches the same order as the
uninterrupted run's loop rebuild. It changes only the order of particles in memory and in the
files, never a value; results differ from the unpatched build in the last bits.

Revised after Dots' 03:12 and 03:53 UTC reviews: the sort also runs on entry to
`RebuildHierarchy` (after its two early returns, which the sealed configuration must not take:
no `RebuildHierarchyCycleSkip`, `ConductionDynamicRebuildHierarchy = 0`) and again just before
`DepositParticleMassFlaggingField`, besides the end of the rebuild. It first scans the grid and
returns with no allocation when (type, number) is already strictly increasing; a repeated
(type, number) in one grid stops the run, in the scan and after sorting (identity across grids
is the census's separate check). Merge indices are `long long`, so `2*width` and `lo + 2*width`
cannot overflow; extra memory is two index arrays during the merge, then one index array and
one buffer of the widest particle field. **Correction (Dec 25):** the production build has
64-bit integers (`ENZO_INTEGERS = 64`, so Enzo's `int` is 8 bytes), which makes this 16 bytes per
particle in both phases, not the 8 and 12 that the source comment and my 10:44 UTC request gave
for 32-bit ints (measured 512 MiB for 33,554,432 shuffled particles, `t1/tools/sort_bench_int64.cc`;
`driver/memory_budget.py` carries the figures into the launch budget, with the combined-grid
construction peak for `ParallelRootGridIO = 0` and the production setting `ParallelRootGridIO = 1`,
where no combined copy is built). A writer's call
that finds a grid out of order prints `STG04: writer reordered grid …` to stderr and counts it,
so a run's logs show whether writer normalization ever had to move anything. On more than one
rank with `ParallelRootGridIO = 0`, the writers write a temporary combined top grid that
`CommunicationCombineGrids` builds tile by tile; it is sorted there, where it is built, so the
writer's count covers the running grids only (found on the 8-rank chain: 18 writer reorders on
build `7d3382ce`, every one on that temporary grid). The adapter
refuses dumps with `OutputParticleTypeGrouping`, `StarParticleCreation` or
`ConductionDynamicRebuildHierarchy` other than 0, any `AppendActiveParticleType`, or any
`RebuildHierarchyCycleSkip` (`enzo_chunk.order_problems`).
- `stg04-floor-log-v3.diff` (revision 3 of the floor log, increments 1 to 3 of
  `docs/drafts/stg04-t1-floorlog-rev3-plan.md`; a delta against the current fallback tree, fb15,
  replacing revision 1's `Grid_FloorLog.C`; to be folded into one `stg04-floor-log.diff` in the
  series once all increments are accepted): a CALL line for every eligible call, raised cells or
  none, keyed by rank, a per-rank counter, level, the level's cycle count, the grid's index, left
  edge, active dimensions, allocation and first active index, time, dtFixed and the floor
  coefficient; the branch and final predicates, counted active and ghost apart, with a DIFF line
  per cell where they differ; a count at the `SolveHydroEquations` call site per (level, cycle);
  a preflight in `SolveHydroEquations` before `SetMinimumSupport` and any pressure evaluation
  (rank, dimensions, indices, size, cell widths, dtFixed, field indices, every baryon field
  finite and density positive in the whole allocation), the coefficient checked before the
  pressure and the native `ComputePressure` return after it (both only with the log on); with the
  log on, a hydro call with no context stops the run; the level's grid list checked equal on every
  rank at the top of each substep of an eligible level (GRIDS lines); each tracer's cell found
  from the holder's own half-open faces (`Stg04CellOf`: the floor is only a candidate, moved at
  most one cell, else the run stops), a grid with particles required to have its types, IDs and
  positions, and each tracer classed by the ownership rule in `Stg04FloorLogOwner.h` (inside the domain, an active index, exactly one grid
  of the level holding the position in its half-open edges, the holder): active hit, active
  nonhit, ghost hit, ghost-held, with each tracer's earliest time per class written before each
  CHECK; a stray or non-finite position stops the run; `FloorLogDetail = 1` (tests and the
  oracle only) writes every tracer of every call as a TR line. START refuses any but the pinned
  configuration and records DualEnergyFormalism, MultiSpecies, Gamma, tiny_number and
  FloorLogDetail. `Stg04Sha256.C` (FIPS 180-4, no library) hashes the grid lists. With
  `-DSTG04_TRIAL_HOOKS`, `STG04_TRIAL_FLOORLOG` plants a bad ghost density, a non-finite value in
  the last baryon field, a bad active index, an unset call context or missing particle types. Increment 3, the
  coarse-held time window: each level-L step (L below the maximum) is one window on every rank,
  opened at the top of the substep, given the step's own interval right after `SetLevelTimeStep`,
  and closed at the end of the substep, after the push and every finer subcycle and before the
  level's rebuild, whether that rebuild happens or not, so a stop does not move it; at each push
  each tracer's position before and after is kept as an entry (the grid's time and dtFixed must
  be the step's); the union is the level-(L+1) grids present during the step, taken at the top
  and checked unchanged at the close, and grids the closing rebuild creates belong to the next
  step; every maximum-level grid seen must lie inside one grid of the union, or every entry is
  U; an entry is U when its swept box (closed, widened by one finest cell, rounded outward, with
  every periodic image that touches the domain) meets the union, touching included, or its
  displacement is not finite or spans the domain. WINDOW and WINDOW_U lines; with detail on,
  WINDOW_D, WINDOW_B and WINDOW_E give the oracle's inputs. A window still open at the next step
  or at a CHECK stops the run, and so does a CHECK from inside a level step; START refuses
  OutputFirstTimeAtLevel, OutputOnDensity, StopFirstTimeAtDensity,
  StopFirstTimeAtMetalEnrichedDensity, ExtraOutputs, FileDirectedOutput and a checkpoint restart
  (the trial build's `filedirected` lets FileDirectedOutput through to test the stop). Reader: `t1/floorlog3.py`, which
  recomputes every detailed window exactly; the ownership rule's standalone harness:
  `enzo-patch/tests/test_owner.C`.

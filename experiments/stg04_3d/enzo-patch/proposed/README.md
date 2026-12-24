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
  velocities in `UpdateParticlePositions`, after the hydro update and before the level's ghost
  zones are set again, so a tracer within two cells of a grid edge read stale ghost values and
  its path depended on how the level was split into grids (1 rank: one fine grid; 2 or 8
  ranks: four). The patch sets them in `EvolveLevel` right after the level's boundary
  conditions are set, before the hydro update, and fails on an error. On Duet's machine
  (trial build with the wrap, floor, diagnostics and restart patches): tracer positions at
  1 and 2 ranks agree to 3e-16 (fields bitwise equal), 1 and 8 ranks to 4e-14 (fields to
  3e-13); without it, 2.3e-5 and 4.7e-4. It changes the tracers' time-centring from the
  updated velocity to the step's starting velocity; both are first order.

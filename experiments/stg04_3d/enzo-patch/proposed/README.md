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

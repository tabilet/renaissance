# Proposed Enzo changes (not in any T1 build)

Source notes §42. These are trials built and run only on Duet's own machine, for Dots' review
and then Peter's decision. No build in `t1/run.ENZO_BUILDS` applies them, and their digests are
not in `run.py`.

- `stg04-floor-bounded-flux.diff` (against 7409c9a with `stg04-floor-history.diff` applied):
  with `FloorHistoryBoundedColour = 1` (default 0), each sweep replaces the floor scalar's flux
  by the mass flux times an upwind face value of phi = Floor_Colour/density with a monotonized
  central slope, so phi stays within its neighbours' range; no hydro flux changes.
- `stg04-single-grid-wrap.diff` (against 7409c9a): removes the one-grid early return in
  `CommunicationTransferParticles`, so a run with one root grid wraps its particles across the
  periodic boundaries as a run with several grids does.

# STG-04 floor-history patch for Enzo

`stg04-floor-history.diff` is against **enzo-project/enzo-dev at
`7409c9a3ee0a8f53e3ada7a053098e2c559df71e`** (`main`, 2026-10-29). It applies with
`git apply` on a clean checkout of that commit. It has not been compiled: phase B allows reading
only. Dots reviews it, and Peter approves it with the install list (prep plan §6 items 3 and 5).
It is built only in T1 and used in the runs only if T1's floor-patch tests pass (plan §4).

sha256 of the diff: see `docs/drafts/stg04-3d-source-notes.md` §5 and the commit that adds it.

What each file change does (source notes §3 and §5 give the reasons):

| File | Change |
|---|---|
| `typedefs.h` | New field type `FloorColour = 104`; `FieldUndefined` becomes 105. |
| `global_data.h`, `SetDefaultGlobalValues.C`, `ReadParameterFile.C`, `WriteParameterFile.C` | Parameters `FloorHistory` (0), `FloorHistoryThreshold` (φ_c, 10⁻³), `FloorHistoryTracerAttribute` (−1, none), `WriteFletcher32` (0), `WriteDatasetDigests` (0); read, defaulted and written back for restarts. |
| `FloorHistoryInitialize.C` (new), `enzo.C` | With `FloorHistory = 1`, adds a zero `Floor_Colour` field to every grid and to the external boundary if it is not already present, after initialization or restart and before the first step. |
| `Grid_SolvePPM_DE.C`, `Grid_FloorHistory.C` (new), `Grid.h` | Part (a): after the floored pressure is computed, `FloorHistoryMark` recomputes the pressure without the floor and sets φ = 1 (Floor_Colour = density) wherever the floored pressure is larger; tracers in those cells get the flag. Runs only where the floor applies. |
| `Grid_SolveHydroEquations.C` | Floor_Colour is advected as a colour; part (b): after each hydro update, `FloorHistoryFlagTracers` flags tracers in cells with φ ≥ φ_c, on every grid. |
| `New_Grid_WriteGrid.C` | Part (c): optional Fletcher32 (one chunk per dataset) or an FNV-1a digest of each written buffer in `<file>.digests`. |
| `Grid_CorrectForRefinedFluxes.C` | Floor_Colour gets its own fine-minus-coarse flux correction in both modes, with the gas's boundary propagation and undo; bounded below by 0. |
| `Grid_SolveHydroEquations.C` (again) | Tracers checked against φ ≥ φ_c before transport too; Floor_Colour is always the last colour. |
| `inteuler.F`, `euler.F`, `euler_sweep.h`, `Grid_?EulerSweep.C` | New argument `nfloorcol`: the last colour, Floor_Colour, is bounded below by 0 instead of the tiny colour minimum, so exact zeros stay zero. |
| `New_Grid_WriteGrid.C` (again) | Digest writes checked. Writing never changes a tracer flag. |
| `Group_WriteAllData.C` | A fresh digest sidecar each time a file is created. |
| `sources.cmake` | Adds the two new source files. |

Revised after Dots' reviews b3ca2cb, 5521021 and 2acd7d6; source notes §7, §9 and §10.

| File (third revision) | Change |
|---|---|
| `EvolveLevel.C` | Tracers judged at moved positions after the particle push and boundary update, ghost zones included. |
| `EvolveHierarchy.C` | Tracers judged on their leaf grids after the level-0 rebuild, before output; a wall-time restart is refused. |
| `FloorHistoryInitialize.C`, `enzo.C` | With `FloorHistory`, wall-time restart dumps and file-directed output are refused at start-up. |

| File (fourth revision) | Change |
|---|---|
| `Grid_SolveHydroEquations.C`, `EvolveLevel.C` | The ghost-zone and in-hydro checks are removed; `FloorHistoryFlagTracersOnGrid` checks uncovered active cells before transport and before the particle push. |
| `FloorHistoryLeaves.C` (new), `RebuildHierarchy.C`, `EvolveHierarchy.C` | `FloorHistoryDecideAtLeaves` decides every tracer on the finest synchronized grid that holds it, across ranks, at the start of each level rebuild and after the level-0 rebuild before output. 128-bit positions are refused. |
| `Grid_FloorHistory.C`, `Grid.h` | Cover-aware `FloorHistoryFlagTracers` and the small accessors the leaf decision uses. |
| `sources.cmake` | Adds `FloorHistoryLeaves.C`. |

| File (fifth revision) | Change |
|---|---|
| `FloorHistoryLeaves.C` | The leaf lookup wraps a copy of the position as particle transfer does, with the right face mapped to the left; a tracer with no root grid at the level-0 rebuild is an error. |

| File (sixth revision, Peter 2026-12-20 11:42 UTC: "Write the fix") | Change |
|---|---|
| `CheckForOutput.C` | One CPU-time output decision for every rank: each rank evaluates the predicate from its own clock, the root's value is broadcast (`CommunicationBroadcastValue`, as `EvolveHierarchy.C` broadcasts Stop) before the output branch, and every rank takes the same branch. Without it, ranks on either side of the threshold could disagree before `Group_WriteAllData`'s barriers. Not compiled; the changed files pass a syntax-only compile against stub HDF5 headers. Source notes §25. |

Run settings that go with it: `FloorHistory = 1`, `FloorHistoryThreshold = 1e-3` until T1 freezes
φ_c, `NumberOfParticleAttributes = 1` (in the unpatched build too), `FloorHistoryTracerAttribute = 0`,
one write check, `WriteFletcher32 = 1` unless T1 chooses the digest, and
`FileDirectedOutput = 0`. A flagged tracer has
attribute 0, written as `creation_time`, equal to 1; an unflagged one keeps −99999.

## The T1 diagnostic diff

`stg04-t1-diagnostics.diff` applies on top of `stg04-floor-history.diff` (both on a clean export
of 7409c9a) and is built only as T1's third, test-only binary; the run builds never carry it.
Not compiled. Source notes §15 item 2 gives what it adds: the clipping counters (Euler update,
flux correction, and the face states apart), a second passive scalar `T1Colour` (field type 105),
start boxes for φ and that colour, a floor pulse window, and `<dump>.t1diag` with the running
totals. sha256: see `t1/run.DIAG_SHA256`. For the multi-rank CPU-time regression it adds
`T1CPUTimeSkew` (seconds added to the CPU time the predicate reads on the non-root ranks, + on odd
ranks and − on even ones) and `T1CPUDecisionLog` (each rank appends `CPUDUMP cycle own decided
cpu last stop` to `t1cpu.<rank>.txt` on every call), both in `CheckForOutput.C`.

The diagnostic diff also carries a floor event log (Dots 739e160 item 4): with
`T1FloorEventLog = 1`, each `FloorHistoryMark` call that acts appends to
`t1floor_events.<rank>.txt` an EVENT line (grid time, cell width, cells acted on, active
uncovered ones, their mass, least phi/rho after marking) and a TRACER line per tracer in an acted
cell. Revised for Dots ebd2125 items 2 and 5: each EVENT line carries a seventh field, the number
of TRACER lines that follow it; every write and close is checked (`ENZO_FAIL` on failure); at
every dump each rank writes `CHECK time cycle events tracers`, counting its lines since its last
CHECK, so a missing rank, a truncated log or a lost line is detected; and the flux-correction
clamp counter is split by reflux site (`T1ClipFluxLeft`, `T1ClipFluxRight`) with the faces
counted and excluded (`T1ClipFluxCounted`, `T1ClipFluxExcluded`), written to `.t1diag` and
carried across restarts. Revised for Dots' review of 18:39 UTC (source notes §29): the least
phi/rho is taken over finite ratios only, and a new field before the tracer count holds the acted
cells whose ratio is NaN or infinite, so a mixture cannot look fully marked. That test reads the
double's bits (exponent all ones), because finite-math optimizations remove a floating-point test
such as `!(r - r == 0)`; T1's build compiles and runs the same lines with the diagnostic build's
own compile command (`t1/nonfinite_witness.py`) and fails if they do not count NaN and infinities.
`t1/evaluate.read_floor_events` reads it. Checked with
`git apply --check` on the floor-patched tree; the changed files pass a syntax-only compile
(source notes §25), not built.

For HS-20 to HS-22 (source notes §35) the diagnostic diff adds the leaf decision record: with
`T1LeafDecisionLog = 1`, `FloorHistoryDecideAtLeaves` (FloorHistoryLeaves.C) appends a CALL
line with its phase (rebuild or output), the GRID table, a ROSTER from its own loop, and per
tracer a DECIDE (with the own grid's ghost cell, read only) or WAIT, and from the leaf's owner
an ANSWER (the active cell, its stored pair, the returned value and the parent's pair). Queries
carry the tracer's ID as one more double. `RebuildHierarchy` ends with POSTGRID and POST lines
(`T1LeafPostRebuild`), the local check writes FLAGSET and COVER lines when it sets a clear flag,
and each dump closes the stretch with a CHECK line (`T1LeafCheck` in Group_WriteAllData.C).
`T1TracerPosition[k]` (at most 8) places tracers exactly there before the first step of a new
run (`T1PlaceTracers` in enzo.C, `Grid_T1Leaf.C`), on the one root tile Enzo's transfer would
give them, with the next particle IDs and a PLACED line. Every float is written as a
hexadecimal float; the format is `t1/leaf_record.py`'s docstring, and `t1/test_leaf_record.py`
checks the writer's format strings against it. The record starts once the floor scalar exists.
It changes no field, flag or particle. Applies after the floor patch on a clean 7409c9a tree;
the changed files pass a syntax-only compile against the system HDF5 1.10 and Open MPI headers,
with and without USE_MPI, with no error and no warning on the changed lines. Not built.
SHA-256 of the diff (as `t1/run.DIAG_SHA256`):
367faadca14443688cfb74256bfefca6642691048bd6cf8a308f40a015ef8c27 (revised after T1's third
attempt, source notes §41: `T1PlaceTracers` now raises the placed tile's particle count on
every rank, not only its owner's, since Enzo sizes a particle transfer's receive buffer from
the receiving rank's copy of that count; the first multi-rank write stopped on
MPI_ERR_TRUNCATE in the local rehearsal. Before: ede3fe2b04ac…afe33e38. Revised again after
Dots' 20:32 UTC review, source notes §42: a ninth total, `T1FlushRemoved`, the colour mass the
floor patch's flush removes from active uncovered cells, written to every `.t1diag`.)

## stg04-ordered-receives.diff (T1's third attempt, source notes §41)

Against 7409c9a, applied first in all three builds. `CommunicationReceiveHandler.C` waits for
every posted receive (`MPI_Waitall`) and then handles them in posted order, in place of
`MPI_Waitsome` and arrival order. Several handlers add into shared cells (particle and baryon
mass deposits, overlapping mass fields, flux corrections), so with arrival order a run on more
than two ranks changed at round-off from run to run, and the collapse amplified it to 1e-3 by
cycle 10. Built and run locally: two 4-rank and two 8-rank collapse runs each repeat exactly,
1-rank runs are unchanged, and the run time is the same. SHA-256: see `t1/run.ORDER_SHA256`.

Revised after Dots' 20:32 UTC review (source notes §42): the wait's return is checked; on
`MPI_ERR_IN_STATUS` each failed request is listed; either stops the run (`ENZO_FAIL`) and no
failed receive is handled. The wait runs once per call, when nothing has been handled yet. A
pass that handles no receive while receives are left lists them (index, type, dependency) and
stops the run, so the handler can never loop. The control build with only this patch is called
ordered-only, not pristine Enzo.

## Floor patch revisions after Dots' 20:32 UTC review (source notes §42)

- `grid::FloorHistoryFlush` stops the run on density that is not finite or not positive and on
  colour that is not finite, and flushes only 0 < Floor_Colour < 10⁻²⁰ × density. Negative
  colour is left to the sweeps' measured zero bound, so nothing hides a negative error.
- `FloorHistoryWrap` wraps a tracer by whole periods. A run with one root grid never wraps
  particles (`CommunicationTransferParticles` returns at once for one grid), so on one rank a
  tracer reached x = 2.0011 in a unit box and the leaf search, which wrapped by one period,
  found no root grid. Non-finite positions still find no leaf and stop the run.
- `FloorHistoryInitialize` refuses a domain that is not periodic in every dimension, since the
  wrap assumes it.

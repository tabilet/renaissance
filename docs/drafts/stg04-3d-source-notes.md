# STG-04 3D: phase B source notes

Draft 4, 2026-12-19, revised after Dots' reviews b3ca2cb, 5521021 and 2acd7d6 (all revise);
§7, §9 and §10 list the changes. Phase B of `docs/drafts/stg04-3d-implementation-prep.md` (§4): Peter's yes
on 2026-12-19 covered downloading the pinned upstream sources for reading, with no build and no
install. Nothing here was compiled or run, and nothing touched yixin. Each finding below is read
from source and is to be confirmed in T1 (plan §4), which is where the plan puts the source checks.
This note changes neither the accepted plan (draft 11) nor the prep plan.

## 1. Sources read

| Source | Ref | Commit | Commit date | `git archive` sha256 | Files |
|---|---|---|---|---|---|
| Enzo, `github.com/enzo-project/enzo-dev` | `main` | `7409c9a3ee0a8f53e3ada7a053098e2c559df71e` | 2026-10-29 | `26219fff…c3c6016516c7bc35326a62b8fd4` | 2703 |
| Grackle, `github.com/grackle-project/grackle` | tag `grackle-3.4.0` | `d70ea7181d8c30e5a3d8a460260d6da0e3cfd97d` | 2025-05-14 | `c9331683…f42ec55d9182` | 172 |
| MUSIC v2, `github.com/cosmo-sims/MUSIC` | `master` | `e66441e6266df62af7dc29eecb848463fddf0e46` | 2026-12-07 | `795e553f…2014ffc3b785f8eebd` | 101 |

Full sha256 values: Enzo `26219ffff1d85b5409839aaf607555b99b7bfc3c6016516c7bc35326a62b8fd4`,
Grackle `c93316831f1ab48977c24993df3d4f850a9586e2869a0afa8d36f42ec55d9182`, MUSIC
`795e553f9d09035322f624b69733bef9cf4fc4f9a7c8df2014ffc3b785f8eebd` (the tar stream of
`git archive --format=tar HEAD`). Each was fetched at depth 1 by commit or tag. The commit hash is
itself a hash of the tree, so a fetch at the same commit on yixin can be checked against both.

Also seen, not downloaded: Enzo tags `enzo-2.6` and `enzo-2.6.1` (2019); Grackle `grackle-3.4.1`,
a later patch release; MUSIC tag `v2.0-beta`. `cosmo-sims/MUSIC2` points at the same commit as
`cosmo-sims/MUSIC`. No trustworthy archive of MUSIC 1 was found: `github.com/ohahn/music` does not
exist, and the original Bitbucket repository is gone. Grackle's submodule `grackle_data_files`
(the Cloudy tables) was not fetched; with `primordial_chemistry = 2`, no metal cooling and no UV
background, no table is read (to confirm in T1).

## 2. Choices made from the reading

1. **Enzo commit: `main` at `7409c9a`**, not `enzo-2.6.1`. The 2.6 releases are from 2019; `main`
   has seven years of fixes, keeps the Grackle 3.x interface (Grackle 2 support ended in 2.6), and
   is the tree the patch is written against. The cost: `main` builds with **CMake 3.20 or newer**
   only; the old `make` configuration (`grackle-yes`, `opt-high`) the plan names is gone. The
   install request should carry the CMake equivalents (§4 below).
2. **Grackle: 3.4.0, as the plan pins.** 3.4.1 exists; I did not read it. Moving to it would be a
   change to the plan's pin and is not proposed here.
3. **IC generator: MUSIC v2 at `e66441e` (the plan's option (b)), with Enzo's `inits` at the same
   Enzo commit (option (c)) as the fallback.** Option (a) has no trustworthy source. MUSIC v2 has
   second-order LPT, separate CDM and baryon transfer from CAMB including velocity transfer, and an
   Enzo writer (`src/plugins/output_enzo.cc`) that writes separate gas and DM velocities. `inits`
   needs nothing beyond the Enzo tree and reads a CAMB table in CMBFast format with separate CDM and
   baryon columns (`EvaluatePowerSpectrum.C`, PowerSpectrumType 20), but it is first order only
   (no 2LPT anywhere in `src/inits`) and derives velocities from the density transfer. MUSIC v2
   calls itself version 2 beta and the pinned commit is twelve days old, so the plan's condition
   holds: it is accepted only after T1's IC checks. MUSIC v2 needs FFTW3, GSL, HDF5, OpenMP,
   pkg-config and CMake 3.11 or newer; PANPHASIA and CLASS are on by default and not needed, so
   both are switched off (`ENABLE_PANPHASIA=OFF`, `ENABLE_CLASS=OFF`). It is given the full CAMB
   table, velocity columns included. If `inits` is used instead, its velocities come from the
   density transfer and growth rate, not from CAMB's velocity transfer, and that limit is stated.

## 3. Answers to T1's source questions, as far as reading goes

File paths are under `src/enzo/` of the Enzo commit unless noted.

1. **The floor and where it acts.** `UseMinimumPressureSupport` applies only on grids at
   `level > MaximumRefinementLevel - 1`, that is at level 8 here (`Grid_SolveHydroEquations.C:309`).
   `Grid_SetMinimumSupport.C` sets the coefficient C = G_code / (4π) / (π γ (γ − 1)) × (1/a) × K × Δx²,
   with K = `MinimumPressureSupportParameter`, and `Grid_ComputePressure.C:150–158, 230–238` raises
   the pressure to C (γ − 1) ρ² wherever it is lower. Since Enzo's code-unit `GravitationalConstant`
   is 4πG, this keeps the Jeans length λ_J = (π γ P / (G ρ²))^½ at **√K cells**, so K = 16 holds it at
   **4 finest cells** (the comoving factor 1/a is to check in T1). The floor changes only the
   pressure array that the PPM sweeps use; it never writes the energy fields. That array is
   computed once per grid step at the start of `grid::SolvePPM_DE` (`Grid_SolvePPM_DE.C:61`) and
   used for all three directional sweeps. **Finding:** with `MultiSpecies > 1` (after its
   defaults, Enzo maps its own `MultiSpecies` to Grackle's `primordial_chemistry`,
   `GrackleReadParameters.C:165–193`), `ComputePressure` then
   scales every pressure, floored ones included, by the H₂ gamma correction (`Grid_ComputePressure.C:246–302`),
   so in H₂-rich gas the pressure used can fall below C (γ − 1) ρ². The patch therefore detects
   "the floor acted" by comparing the floored and unfloored pressures after all corrections, not
   against the formula.
2. **Jeans refinement.** `Grid_FlagCellsToBeRefinedByJeansLength.C`: a cell is flagged when
   Δx > λ_J / `RefineByJeansLengthSafetyFactor`, with λ_J² = γ π k T / (G ρ_gas μ m_H) using the
   global `Mu`, gas density only, and T from `ComputeTemperatureField` (or
   `JeansRefinementColdTemperature` if set). `RefineByJeansLengthSafetyFactor = 4` is "4 cells".
   **Finding:** `CosmologySimulationInitialize.C:401–405` forces `Mu = 0.6` for cosmology runs, so the
   Jeans criterion uses μ = 0.6, not the ≈1.22 of neutral primordial gas; λ_J is then about 1.43
   times longer than with the gas's own μ, and refinement is correspondingly later. This is
   Enzo's standard behaviour. Dots confirmed it and asked for a plan note; Peter chose on
   2026-12-19 to keep factor 4. The note's proposed wording is in §8, for Peter's approval.
3. **Grackle's hydrogen mass fraction.** Grackle 3.4.0 defaults to X = 0.76 when
   `primordial_chemistry ≥ 1` (`src/clib/initialize_chemistry_data.c:246–298`), and Enzo passes its
   own `HydrogenFractionByMass`, default 0.76 (`SetDefaultGlobalValues.C:516`), to Grackle
   (`GrackleReadParameters.C:193`). That is Y = 0.24, **not the plan's Y_He = 0.245**. Setting
   `HydrogenFractionByMass = 0.755` in the parameter files matches the plan; Grackle accepts any
   value at most 1 in this mode. This fills a value the plan already fixes (§1's x_H₂ conversion is
   "checked in T1 against Y_He = 0.245"), so I put it in the templates.
4. **Tracers.** `TracerParticleOn = 1` turns them on; `TracerParticleCreationSpacing` (code
   units) with `TracerParticleCreationLeftEdge` / `RightEdge` creates a lattice at cell centres, LeftEdge + Spacing (i + ½)
   (`Grid_TracerParticleCreateParticles.C:158–181`), once, at initialization; with
   `ParallelRootGridIO` on, creation happens in `CosmologySimulationInitialize.C` after the DM
   particles are read. A line `TracerParticleCreation = N` must not be written: it sets the
   initial cycle number to N (`TracerParticleCreation.C:72`). Tracers are particles of type 3 whose velocity is set to the interpolated
   gas velocity before each position update (`UpdateParticlePositions.C:42`,
   `Grid_TracerParticleSetVelocity.C`), and they carry the usual particle IDs and attributes. A
   256³ lattice in a unit box is Spacing = 1/256; T2's 128³ is 1/128.
5. **Passive scalars.** Colour fields are stored as densities (ρφ) and passed to the PPM solver
   as colours (`Grid_SolveHydroEquations.C:86–250`); a new field type outside the non-density ranges
   of `FieldTypeIsDensity` (`typedefs.h:196`) is interpolated and projected like the species. Field
   types are restored on restart from the integer list in the hierarchy file
   (`Grid_Group_ReadGrid.C:179`), so a new type's number must stay fixed.
6. **Particle attributes.** With no star formation, `NumberOfParticleAttributes` is 0 unless set
   (`InitializeNew.C:315`, `Group_ReadAllData.C:177`); a value set in the parameter file is kept.
   New tracers get `FLOAT_UNDEFINED` (−99999) in every attribute
   (`Grid_TracerParticleCreateParticles.C:210`); DM particles from the cosmology initializer get
   the same (`Grid_CosmologySimulationInitializeGrid.C:2697`). Attribute 0 is written as
   `creation_time` (`New_Grid_WriteGrid.C:100–107, 827–830`) and read back by that name
   (`Grid_Group_ReadGrid.C:89–96, 857–890`); attributes travel with particles between grids and
   ranks. The reader takes a tracer as flagged when its type is 3 and `creation_time` ≥ 0.5.
7. **Restart, and loading in full then stopping before the first step.** `EvolveHierarchy.C:176–177`
   sets Stop before the loop when `CycleNumber >= StopCycle` or `Time >= StopTime`; the loop is then
   skipped and a final dump is written (`EvolveHierarchy.C:764–773`) when `dtDataDump` or
   `CycleSkipDataDump` is set. Between loading and the loop, Enzo sets boundaries, may compute the
   level-0 potential, and calls `RebuildHierarchy` unless `CheckpointRestart` is set
   (`EvolveHierarchy.C:190–330`), so such a dump can differ from the one loaded; T1's round trip has
   to state which mode it uses. `dtRestartDump` (wall seconds) stops the run with a restart dump
   after that much wall time (`EvolveHierarchy.C:583–590`), skipping the level-0 rebuild, so the
   patch refuses it (§10); the plan's "restart dumps at least every 24 wall hours" is a
   `StopCPUTime = 86400` stop with a final dump, which the driver restarts. A value of exactly 18000 is silently turned off
   (`ReadParameterFile.C:1998`).
8. **Pausing between outputs.** With `FileDirectedOutput = 1` (the default), a file named `stopNow`
   in the run directory makes Enzo write a dump and exit at the next bottom of the hierarchy;
   `outputNow` writes a dump and continues; `checkpointDump` writes a checkpoint
   (`OutputFromEvolveLevel.C:165–255`). `StopCPUTime` stops on accumulated wall time
   (`EvolveHierarchy.C:578`). Dots found (5521021) that these files can make Enzo write from
   `EvolveLevel` before flux correction and projection, and through the interpolating writer, so
   such dumps are not used as restart points until T1 shows them safe, and the run files set
   `FileDirectedOutput = 0`; chunks stop only on `StopCPUTime` and their stop redshift.
9. **The HDF5 write path.** With `ENZO_NEW_GRID_IO` (on by default), every grid field and particle
   array goes through `grid::write_dataset` (`New_Grid_WriteGrid.C`), which creates each dataset
   with `H5P_DEFAULT` and writes it with the same type in memory and file, except `particle_type`,
   created directly (file type `HDF5_FILE_INT`, memory type `HDF5_INT`). Neither a checksum filter
   nor chunking is set anywhere, so **Fletcher32 needs a code change** too: HDF5 requires chunked
   layout for it. Both are in part (c) of the patch, off by default.
10. **Build options under CMake** (`cmake/EnzoOptions.cmake`): `ENZO_PRECISION=64` (default),
    `ENZO_PARTICLES=64`, `ENZO_INTEGERS=64`, `ENZO_USE_GRACKLE=ON` (default OFF), `ENZO_USE_MPI=ON`,
    `CMAKE_BUILD_TYPE=Release`. **Finding:** `ENZO_IO_PRECISION` defaults to 32; I suggest setting
    it to 64 so that nothing in the dumps is rounded, and checking in T1 which datasets it affects
    on the new-grid-IO path. `ENZO_USE_UUID` (default ON) needs libuuid, and `ENZO_TRANSFER`
    (default ON) builds radiative transfer, which these runs leave off.

## 4. What this adds to the install request (plan §5.2), for Peter's approval after T0

- System packages beyond §5.2's list, if T0 finds them missing: `cmake` (3.20 or newer),
  `pkg-config`, `uuid-dev` (or Enzo built with `ENZO_USE_UUID=OFF`), and for MUSIC v2
  `libfftw3-dev` with its OpenMP and threads libraries (already listed) and `libgsl-dev` (listed).
- Enzo at `7409c9a` built twice with the CMake options in §3 item 10: with the patch, and
  unpatched.
- Grackle 3.4.0 built with CMake (it needs C, C++ and Fortran compilers and HDF5).
- MUSIC v2 at `e66441e`, built with CMake; `inits` comes with Enzo if the fallback is needed.

## 5. The patch

`experiments/stg04_3d/enzo-patch/stg04-floor-history.diff`, against `7409c9a`, applies cleanly
(`git apply --check` on a clean export of the commit). It was not compiled. The README beside it
lists each change. In short (draft 1's patch; §7 gives the revisions after Dots' review):

- **(a) Floor scalar.** A new field type `FloorColour = 104` (`FieldUndefined` moves to 105),
  label `Floor_Colour`, added to every grid by `FloorHistoryInitialize` for a new run of any
  problem type (so T1's test problems get it too) and found by type on restart. It is advected as
  a colour. In `SolvePPM_DE`, right after the floored pressure is computed and before the sweeps,
  `FloorHistoryMark` recomputes the unfloored pressure and sets φ = 1 (FloorColour = ρ) wherever
  the floored pressure is larger. Only grids where the floor applies are touched.
- **(b) Sticky tracer flag.** In the same call, tracers in cells where the floor acted get
  attribute `FloorHistoryTracerAttribute` set to 1. After each hydro update, on every grid at every
  level, `FloorHistoryFlagTracers` sets it for tracers in cells with φ ≥ `FloorHistoryThreshold`
  (φ_c, default 10⁻³). The flag is never cleared. It needs `NumberOfParticleAttributes ≥ 1`.
- **(c) Write-time checks.** `WriteFletcher32 = 1` writes each dataset as one chunk with HDF5's
  Fletcher32 filter. `WriteDatasetDigests = 1` appends a 64-bit FNV-1a digest of each buffer
  handed to HDF5 to `<file>.digests`. Both default off; T1 chooses one (prep plan §5 item 6).

New parameters, all written back to restart parameter files: `FloorHistory`,
`FloorHistoryThreshold`, `FloorHistoryTracerAttribute`, `WriteFletcher32`, `WriteDatasetDigests`.

Points for review:
- Marking covers ghost zones too, so that neighbouring grids mark the same cells before the
  sweeps exchange fluxes; the tracer tests use active cells only.
- The tracer flag is a particle attribute with no star formation in the run; DM particles carry
  the same attribute at −99999. T1's unchanged-hydro test (floor-patch test 3) should include
  `NumberOfParticleAttributes = 1`, since Enzo has code paths that read attribute 0 as a star's
  creation time (for example `Grid_OutputStarParticleInformation.C:77`).
- `Grid_CreateFieldArray.C:128` loops to `FieldUndefined` over a shorter table; this is an
  existing out-of-range read used by the Python and libyt interfaces, which these runs do not
  build. Raising `FieldUndefined` by one does not change that.

## 6. Still open, for T1 or for a decision

(Draft 1's list, updated: the μ question is answered, and §7 settles the write check for
production.)

- The plan note on μ = 0.6 (§8): its wording waits for Peter's approval.
- `ENZO_IO_PRECISION=64` (§3 item 10): part of the install request.
- Fletcher32 or the buffer digest: T1 chooses; production files require one, Fletcher32 by
  default.
- The initial x_H₂ source (prep plan §5 item 4): read from a published figure, §16.
- The digest mechanism's sidecar is written by whichever rank writes the file; T1 checks that
  every dataset of a dump appears exactly once.

## 7. Revision after Dots' review b3ca2cb

1. **Floor mass across coarse–fine faces (blocking).** The floor scalar now gets its own
   fine-minus-coarse flux correction, like density, in both `FluxCorrection` modes
   (`Grid_CorrectForRefinedFluxes.C`): it is added to the directly corrected list after density
   and the energies, so the boundary-flux propagation and the undo after a negative density
   apply to it as to the gas, and it cannot trigger that undo. It is never divided by density.
   A negative result is set to 0, not `min_color`. This covers the faces Enzo corrects; exposed
   parent faces are corrected only with `CorrectParentBoundaryFlux`, off by default for this PPM
   setup and left off, for the gas as for the scalar (Dots 5521021 item 3, and §9).
2. **Missed exposures (blocking).** Tracers are now checked three times: at the start of
   `SolveHydroEquations` on every grid (φ ≥ φ_c before transport), at fresh marking in
   `SolvePPM_DE` (unchanged), and after the update (unchanged). Draft 2 also checked in
   `Group_WriteGrid`; §9 removes that, because a write must not change the history. Every
   decision uses the tracer's active owning cell.
3. **Exact zero.** The floor scalar is now always the last colour, and `inteuler.F` and
   `euler.F` take a new argument, `nfloorcol`, that exempts it from the tiny colour minimum
   (bounded below by 0 instead). The flux correction does the same (item 1). A scalar that is
   exactly zero stays exactly zero; no tolerance is introduced.
4. **Generated parameters.** `MinimumMassForRefinementLevelExponent = -0.2 -0.2 0` for methods
   2 4 6; no `TracerParticleCreation` line; both builds carry `NumberOfParticleAttributes = 1`,
   and only the patched build carries the patch's keys. The reader
   (`readers/hdf5.enzo_tracer_flags`, `flagged_ids`) takes type 3 and `creation_time` ≥ 0.5 and
   compares exact flagged ID sets, with a test across a regridding restart.
5. **μ note.** Proposed wording in §8.
6. **Initial gas state.** `inputs/gas_state.py` converts sourced T, x_e and x_H₂ into Enzo's
   inputs (T scaled by 0.6/μ for Enzo's `DEFAULT_MU`; the HII and H₂ coefficients unscaled
   from Enzo's formulas) and applies Enzo's formulas forward as an algebraic round trip, leaving
   out the minor ions and the H₂ gamma correction. The parameter files carry
   `@INITIAL_GAS_STATE@` until sourced values are given, so generation stays incomplete; T1 reads
   all three fields back before evolution. §9 tightens what the generator accepts.
7. **Integration.** Each chunk's file sets `InitialCPUTime = 0` beside its remaining budget,
   because Enzo adds the dump's stored CPU time to the clock that `StopCPUTime` limits; a test
   covers two chunks. Patched production files require one write check, `WriteFletcher32 = 1`
   by default. The digest option now starts a fresh sidecar each time a file is created and
   fails on a failed write or close.

T1 tests that Dots asked for, to go on the T1 run sheet: a mixed pulse across a coarse–fine face
with the floor off (leaf sum of ρφΔV, 0 ≤ φ ≤ 1, flagged IDs) through refinement,
derefinement and 1 and 8 ranks; ghost marking against the active owner, including fine ghosts
filled from a coarser level; a tracer starting in mixed gas above φ_c that dilutes, and one that
enters affected gas after the step's check, both with a rank crossing and a restart; the
unchanged-hydro control with one attribute in both builds; and the two-chunk budget.

## 8. Plan note on μ (approved by Peter 2026-12-19 18:01 UTC; now at the end of plan §1)

Peter chose to keep `RefineByJeansLengthSafetyFactor = 4` (2026-12-19). Dots' suggested
wording for a note in plan §1, not yet in the plan:

> Factor 4 refers to Enzo's Jeans length. For neutral atomic gas with X = 0.755, μ ≈ 1.225. At
> equal T, gas density and γ, Enzo's length is 1.43 times the neutral value. At the trigger
> boundary the neutral length spans about 2.80 cells. Mass criteria can refine sooner. T1 will
> check the actual resolution against local composition.

Dots also asked that the plan's 940 and 380 cm⁻³ estimates state their density and
sound-speed conventions, and that level 8's K = 16 be described as a separate nominal support
scale, subject to the H₂ pressure correction. Four neutral cells at the trigger boundary would
need a factor of about 5.72 and a new cost check; that is not proposed.

## 9. Second revision after Dots' review 5521021

1. **A dump no longer changes the sticky history (blocking).** The check in `Group_WriteGrid`
   is removed, so writing is read-only and the §2 restart check cannot recreate a lost flag.
   The decision at moved positions is the check before transport: it runs on every grid at
   every level after the previous step's motion and any hierarchy rebuild since, on the grid
   that holds the tracer. A tracer outside its grid's active region (a rebuild skipped on a last
   subcycle, or the wall-time restart path, which skips the level-0 rebuild before writing) is
   left unchanged and decided at the next step once it is owned; after a restart that is after
   the start-up rebuild. So a run with an extra output, or with a wall-time restart on a crossing,
   makes the same decisions as one without. File-directed output is off (§3 item 8), so no
   interpolated or mid-step dump is a restart point. T1 compares the same crossing with and
   without an extra output, including a wall-time restart on the crossing, reading flagged IDs
   before any verification write and after reload. §10 supersedes this item's sampling points.
2. **The initial gas state cannot be bypassed (blocking).** `enzo_file` now takes only
   `{"T", "x_e", "x_h2"}` with finite numbers and converts them itself; an empty, partial or
   extra mapping, already-converted keys, strings, booleans and non-finite values are refused,
   so nothing can overwrite another setting. `gas_state.enzo_settings` also refuses
   x_e + 2 x_H₂ > 1, the hydrogen available with helium neutral. Negative tests cover each case.
3. **Exposed parent faces.** §7 item 1 is qualified. T1 adds a three-level shared-face case if
   the test problems reach one, checking the leaf sum of ρφΔV, the mass added by zero clipping
   and 0 ≤ φ ≤ 1, with identical hydro controls; `t1/judge.shared_face_conservation` judges it.
   `CorrectParentBoundaryFlux` stays as it is.

## 10. Third revision after Dots' review 2acd7d6

1. **A tracer that moves into affected gas is flagged in the same step (blocking).** Two calls
   now decide at moved positions, before any regridding and before any dump:
   - in `EvolveLevel`, after the particle push and `SetBoundaryConditions`, on every grid of the
     level, with ghost zones included: a tracer that has left its grid's active region is judged
     on the ghost cells just filled from the sibling (on any rank) or parent that now holds that
     gas. This comes before the finer levels' steps, `OutputFromEvolveLevel`, flux correction,
     projection and the level's rebuild, so a cell later derefined (Dots' 2φ_c child among seven
     clean ones) has already been sampled;
   - in `EvolveHierarchy`, after the level-0 rebuild and before `CheckForOutput`, on every grid
     of every level: each tracer is then on the leaf grid that holds it, so the scheduled dump at
     that boundary carries the decision. The final dump after a stop comes after this too.
   The output paths that write from an unsynchronized state are refused at start-up with
   `FloorHistory` on: wall-time restart dumps (`dtRestartDump`, `CycleSkipRestartDump`), which
   skip the level-0 rebuild, and file-directed output. The generator replaces segment 1's
   24-hour restart dumps by `StopCPUTime = 86400` stops (`InitialCPUTime = 0`), and sets
   `CycleSkipDataDump = 1000000000` so that a `StopCPUTime` stop writes Enzo's final dump
   (`EvolveHierarchy.C:764–773`); a new run then also writes its initial dump at cycle 0.
   Writing and verification stay read-only. One case remains for T1: a tracer that moves within
   one step from a coarse cell into a region covered by a finer grid is judged on the coarse
   grid's own cell at the in-step check, and on the leaf after the level-0 rebuild; if the
   finer region is derefined by a level rebuild in between, the leaf value is not seen.
   `t1/judge.crossing_flags` replaces the agreement-only judge: the flagged IDs at the crossing
   dump must equal an independently expected, nonempty set without and with an extra output, a
   terminal step, a rank crossing and a restart before another hydro call, and after reload,
   and a clean control must flag nothing.
2. **Shared-face evidence.** `t1/judge.shared_face_conservation` now refuses an empty or missing
   leaf sample for any judged state and requires one sample set per state; clipping must be a
   cumulative record from 0 that never decreases; without it the result is `None`, unverified,
   which no acceptance rule counts as a pass. How T1 measures it: a T1-only diagnostic build adds
   a counter at each of the three zero bounds (`inteuler.F`, `euler.F`,
   `Grid_CorrectForRefinedFluxes.C`) that sums the removed negative ρφ times cell volume over
   active cells, excludes cells covered by a finer grid with the same coverage mask Enzo uses
   when it zeroes the solution under subgrids, and writes the running total with each dump. That
   diagnostic diff is not written yet; it goes to Dots with the T1 run sheet, and until it exists
   the shared-face check is unverified. The run build does not carry it.
3. **Gas-state precision.** `generator.gas_settings` now converts with the cosmology values as
   the parameter files write them (H₀/100 to four decimals, Ω to five), so the algebraic check
   matches what Enzo reads; the minor ions and the H₂ γ correction stay separate T1 terms.

## 11. Fourth revision after Dots' review 0e0ce31

1. **Tracer ownership (blocking).** Moved tracers are now decided only on the synchronized leaf
   that holds them, never from a covered parent cell or an interpolated ghost zone. The ghost-zone
   check after the particle push in `EvolveLevel` and the pre- and post-hydro checks in
   `Grid_SolveHydroEquations` are gone. In their place:
   - `EvolveLevel` calls `FloorHistoryFlagTracersOnGrid` before transport and before the particle
     push, on each grid's uncovered active cells only (the grid's children are the covers);
   - `RebuildHierarchy(level)` calls `FloorHistoryDecideAtLeaves(LevelArray, level)` first, where
     every level ≥ `level` is at one time with flux correction and projection done, and before
     particles are collected, moved or regridded; `EvolveHierarchy` calls it once more after the
     level-0 rebuild, before `CheckForOutput`, and fails if that cycle is a wall-time restart;
   - `FloorHistoryDecideAtLeaves` (new file `FloorHistoryLeaves.C`) finds, for every tracer on a
     grid at a level ≥ `level`, the finest grid at those levels whose active region holds it:
     it climbs from the tracer's own grid to the first ancestor that holds it (or searches the
     grids at `level`), then descends through children. A leaf on another rank gets a
     (leaf, grid, particle, position) query by `MPI_Alltoallv`, and its owner sends back the
     affected ones. A tracer that no grid at those levels holds waits for the coarser rebuild.
   Positions travel as doubles, which is exact for the 64-bit particle positions in
   `BUILD_CMAKE`; a 128-bit build is refused at compile time. The case §10 left for T1 (a tracer
   moved into a region derefined before the leaf check) is closed: the leaf decision runs before
   that rebuild changes any grid. Synthetic test: `t1/tracer_leaf.py` models the rule and
   `t1/test_tracer_leaf.py` checks that a covered parent and a ghost-zone source never decide,
   that a tracer moved to another rank's grid is queried and decided there, that a tracer whose
   leaf is coarser waits for that level's rebuild, and, on 40 random three-level hierarchies with
   tracers pushed up to a root cell past their grid, that the flags equal the finest holding
   grid's own cell and do not depend on how grids sit on three ranks. T1 checks the C code
   against the same cases on a built patch.
2. **Extra dumps at a StopCPUTime stop (blocking).** From `CheckForOutput.C:122–151`, a
   CPU-time dump is written on every root cycle with CPUTime + 2·last > StopCPUTime, whether or
   not the run stops, and redshift dumps can be written on the same cycle; the stopping cycle
   always meets the CPU-time rule, so a CPU stop needs no final dump, while segment 1's end at
   z = 30 on StopTime still needs `CycleSkipDataDump = 1000000000` for its final dump
   (`EvolveHierarchy.C:764–773`). `driver/enzo_output.py` models this per cycle
   (`dumps_written`), bounds the CPU-time dumps of one stop by ⌊2·last_max/last_min⌋ + 1
   (`max_cpu_dumps`), picks the restart point as the latest verified dump, a redshift dump first
   at one cycle (`resume_from`), and sets segment 1's StopCPUTime to 24 h less twice the longest
   root cycle and write (`segment1_stop`). The generator now writes `@SEGMENT1_STOP_S@` there,
   filled by `fill_segment1_stop` from T0's and then the run's measured times; a fixed cap such
   as T3's two hours is kept. `driver/gates.stop_dumps_reserve` adds those dumps to the disk
   reserve. Synthetic tests: `driver/test_enzo_output.py` (Dots' near-limit case, a coincident
   redshift, varying cycle times against the bound, the resume rule, the margin, the fill and
   the reserve). T1 checks the model on the real build.
3. **What the clipping counter counts.** The T1 diagnostic counts, at the `euler.F` cell update
   and at the two clamps in `Grid_CorrectForRefinedFluxes.C`, the actual increase in stored ρφ
   that each zero bound makes, times cell volume, over active cells not covered by a finer grid.
   The face-state bounds in `inteuler.F` change fluxes, not stored ρφ, so they go into a separate
   diagnostic and are not part of the conservation sum.
4. **x_H₂ in the gas round trip.** `SourceNames.test_gas_state_cannot_bypass_the_check` now
   checks that x_H₂ comes back from the written file as well as T and x_e.

The patch was not compiled; `git apply --check` passes against `7409c9a`. Nothing was built,
installed or run, and nothing was done on yixin.

## 12. Fifth revision after Dots' review of 98dd68a (fifth review, revise)

1. **Periodic seam (blocking).** The particle push leaves positions unwrapped until particle
   transfer (`Grid_UpdateParticlePosition.C:79–84`), and that transfer runs after the leaf
   decision at the start of `RebuildHierarchy`. The lookup now wraps a copy of the position the
   way the transfer does (`Grid_CommunicationTransferParticlesOpt.C:84–91`: one domain width
   when past either face) and maps a point on the right face to the left face, the same point
   under periodicity, so the half-open grid test finds it; the wrapped copy is also what a remote
   query carries, and the stored position is never changed. At the level-0 rebuild a tracer with
   no root grid after the wrap is now an error (`ENZO_VFAIL`), never a clean observation; above
   level 0 it still waits for the coarser rebuild. The run's boundaries are periodic on every
   face (`LeftFaceBoundaryCondition = 3 3 3`). Synthetic test, `t1/test_tracer_leaf`: Dots' case
   of a root-grid tracer pushed to x = L + ε whose wrapped destination lies in a fine child that
   the level-0 rebuild then removes, under a clean parent, with a marked and a clean child, on
   the same rank and on another rank (one query each); without the wrap the old leaf is missed;
   an unresolved root lookup raises; the 40 random hierarchies now include a fine grid on the
   far side of the seam, tracers pushed up to a root cell past the box, and the domain wrap.
2. **24-hour checkpoint gate.** `driver/enzo_output.stop_budget` replaces `segment1_stop`. It
   budgets, from launch, the startup before Enzo's clock (`EvolveHierarchy.C:178`), the
   stopping cycle's sample (at most a cycle's work plus the previous cycle's rebuild, leaf
   decision, CPU-time dump and coincident redshift dumps, since CPUTime is the wall time since
   that clock start), the stopping cycle's rebuild and leaf decision, its CPU-time dump and
   coincident redshift dumps, and the driver's verification, each as its own phase
   (`Phases`). With true upper bounds the result is labelled a hard bound; with prior maxima
   (T0's, then the run's) each phase is scaled by a headroom of 1.5 and the result is labelled a
   measured allowance, and each chunk's launch-to-verified time is still checked against 24 h
   (`checkpoint_in_time`). `simulate_chunk` steps the pinned loop (work, sample, stop test,
   rebuild, every dump of that cycle, verification); the timed test runs it with redshift dumps
   on the stopping cycle and on the one before, over many phase offsets, and checks the budget
   holds and that a stop which leaves out the post-sample phases misses. Space:
   `gates.stop_space_needed` replaces `stop_dumps_reserve` and counts the generation retained at
   the stop, every dump the stop can write (`max_cpu_dumps`, and `max_targets_in_window` on the
   chunk's own output redshifts over the near-limit window), at the measured size of the latest
   dump, plus the previous verified generation kept until the new one is verified.
3. **Accepted in scope.** The clipping-counter definition and the x_H₂ round trip.

The patch was not compiled; `git apply --check` passes against `7409c9a`. Nothing was built,
installed or run, and nothing was done on yixin.

## 13. Sixth revision after Dots' review of 734ac40 (sixth review, revise)

1. **Disk reserve for stops (launch-gate gap).** `gates.stop_space_needed`, which used the
   latest dump's measured size, is replaced by `gates.stop_reserve`, composed into
   `launch_requirement` and the driver's write-gate reservation (`chain.Config.stops`, a
   `gates.StopPlan`). Every CPU-time dump a stop can write is reserved at the frozen transient
   size, T2's measured sizes × 8 × 1.25 for the main run (plan §§2–3, `main_run_gb`), on top of
   the retained-file reserves, the at-most-two rule and the 20 GB floor, which stay as they
   were. Coincident redshift dumps are scheduled saves already reserved there and are not
   counted again. With deletion permitted the peak is one stop at a time, its CPU-time dumps
   plus the previous generation held until the new one verifies; that held generation is not
   counted at the first stop when it is already on the volume, since measured free space holds
   it. Without deletion every stop's dumps are kept and reserved. Synthetic tests: a latest
   dump of 8 GB below a frozen 12 GB next-dump size with the previous generation held, where
   the gate denies free space that a latest-dump estimate would have passed and accepts the
   composed requirement; and the driver pausing at launch for the stop reserve.
2. **Timing (resolved in design).** T0 and T1 time the whole interval between consecutive root
   samples and the whole stopping tail, restart read-back included in verification, so that no
   loop overhead falls outside the phase inputs; the budget stays an allowance until measured.
3. **Periodic seam and the rest.** Accepted in scope; the built T1 tests keep right-face
   equality and the retention of IDs and flags after transfer.

Nothing was built, installed or run, and nothing was done on yixin.

## 14. Seventh revision after Dots' review of de3ad3e (seventh review, revise)

1. **Reserve size and launch composition.** Accepted; kept as it is.
2. **Per-invocation segment-1 gate.** The driver now refuses to start without an explicit
   segment-1 stop plan: `chain.Config.stops` must be a `gates.StopPlan`, with `gates.NO_STOPS`
   for a run without StopCPUTime stops, and a missing plan pauses for Peter before anything is
   written. `_transition` runs the write gate (`segment1_gate`, the same check as each later
   save: the next write at its frozen size, every later reserve, the stops' reserve and 20 GB)
   before every segment-1 writer invocation and before every retry, on measured free space, so
   a file still held after a failure counts as used, never as freed. In this driver segment 1 is
   one writer call; the real segment-1 adapter that runs several StopCPUTime chunks is written
   with the run sheet and calls `segment1_gate` before each chunk and each retry, which the run
   sheet will require. Until then the multi-chunk gate is a tested primitive, not a live gate.
   Tests: a missing plan pauses with the writer never called; free space dropped after the
   launch gate passes pauses before the writer opens a file; a first invocation that fails and
   leaves its partial dump held, with free space then dropped, pauses before the retry writes;
   and `segment1_gate` refuses when free space is half a gigabyte short.

Nothing was built, installed or run, and nothing was done on yixin.

## 15. T1 prerequisites from the pinned source (2026-12-19)

1. **Test problems.** `t1/problems.py` writes each T1 problem from the pinned source's own
   problem types and key names: CollapseTest (27; `CollapseTestInitialize.C`, with the units and
   sphere of the shipped `run/Hydro/Hydro-3D/CollapseTestNonCosmological`), driven to
   `MaximumRefinementLevel = 8` with Grackle's nine species, for floor tests 1 to 3, 8 and 9; the
   ramped Kelvin-Helmholtz problem (8; `Grid_KHInitializeGridRamp.C`, inner stream 0.25 < y < 0.75
   by cell centre) for tests 4 to 7 with the floor off and φ = 1 on the inner stream, and with no
   shear for the periodic flow; the Zel'dovich pancake (20) in Enzo's own convention
   (`Grid_ZeldovichPancakeInitializeGrid.C:132-160`: a cell at zone coordinate x has Lagrangian q
   with x = q − A sin(kq)/k, A = (1 + z_c)/(1 + z)); adiabatic expansion (22) with
   `AdiabaticExpansionInitialVelocity` at v_bc(200) for the streaming decay; and the run's own
   cosmology file at 64³ (30), stopped at cycle 0. The floor is applied only on the finest level
   (`Grid_SolveHydroEquations.C:309`), with C = G_code/(4π)/(πγ(γ − 1)) × (1/a) × K × Δx²
   (`Grid_SetMinimumSupport.C:48-51`).
2. **The T1 diagnostic build** (`enzo-patch/stg04-t1-diagnostics.diff`, on top of the floor patch;
   `git apply --check` passes on a clean export of 7409c9a with the floor patch applied; not
   compiled). It adds:
   - the clipping counters of §11 item 3: `euler.F` returns, for the floor scalar, what its zero
     bound adds in each updated cell, and the sweeps sum it times cell volume over active cells
     that no subgrid covers (the cover mask is built in `EvolveLevel` before each grid's hydro
     step from its children, the same cell-centre test `FloorHistoryFlagTracers` uses); the two
     clamps in `Grid_CorrectForRefinedFluxes.C` are counted the same way; the face-state bound in
     `inteuler.F` is summed apart, since it changes fluxes, not stored ρφ. Each rank keeps a
     partial sum; every dump sums them and writes the totals to the parameter file (so a restart
     continues them, on the root rank only) and to `<dump>.t1diag`;
   - a second passive scalar, `T1Colour` (field type 105; `FieldUndefined` becomes 106 in this
     build only), advected, refined and bounded at zero like the floor scalar and just before it
     in the colour list, used as the pulse colour of test 9 (set to 1 where the floor acts, with
     the mass that adds counted) and available as an origin colour;
   - start boxes for a new run: φ = 1 in `T1FloorColourRegion` (its tracers flagged if asked) and
     `T1Colour` = 1 in `T1ColourRegion`;
   - a floor pulse window, `T1FloorPulseStart` ≤ Time < `T1FloorPulseEnd`, outside which the
     floor is not applied.
   Because it changes the binary, T1 first checks that it matches the patched build field for
   field and tracer for tracer on the collapse problem with its additions off
   (`diag_equivalence`); only then do floor tests 4 to 9 on it count.
3. **The IC pipeline** (`inputs/ic_pipeline.py`). MUSIC v2's `camb_file` reader takes CAMB's
   13-column transfer output (`plugins/transfer_camb.cc:73-85`); σ₈ is normalized at z = 0, the
   default `ztarget` (`cosmology_calculator.hh:166`), so none is written. MUSIC has no streaming
   option; the boost is added to its `GridVelocities_x` file in Enzo's velocity unit,
   1.22475 × 10⁷ L √Ω_m √(1 + z_i) cm/s (`CosmologyGetUnits.C:79`), and Enzo then sets the total
   energy from the gas energy and the velocity itself (`Grid_CosmologySimulationInitializeGrid.C:
   561-583`). With `disk_cached` (the default) MUSIC stores the root noise as `wnoise_<level>.bin`
   (`plugins/random_music.cc:378-396`), which the mode-by-mode check reads.
4. **Grackle's cooling test.** Grackle's shipped examples read
   `CloudyData_UVB=HM2012.h5` from the `grackle_data_files` submodule, which was not fetched (§1).
   T1 needs either that download, at the commit Grackle 3.4.0 pins, for Peter's approval, or
   another check named in its place.

Nothing was built, installed or run, and nothing was done on yixin.

## 16. Initial x_H₂ read from Galli & Palla 2013 (2026-12-19)

Peter's choice (19:36 UTC): read the value from a published figure now, and plan a recomputation.

- **Source.** Galli & Palla 2013, "The Dawn of Chemistry", ARA&A 51, 163, arXiv:1211.3319v1,
  Figure 2 (p. 15): fractional abundances per baryon against 1 + z, WMAP7 (h = 0.704,
  Ω_b = 0.0455, Ω_dm = 0.228). Their eq. 18 counts baryons as nuclei, n_b = n_H + n_He.
- **Reading.** H₂ at 1 + z = 201: log₁₀(n_H₂/n_b) = −9.36 and −9.51 in two readings at 4×
  magnification. The minor x ticks at 200, 300, 400 and 500 fall where a log axis puts them. The
  curve rises about 1.7 decades between 1 + z = 300 and 150, so the stated half range is 0.2 dex.
  The same calibration reads 6.2 × 10⁻⁷ at 1 + z = 10; the text gives 6.3 × 10⁻⁷.
- **Value.** ×1.081 to per H nucleus (Y = 0.245): **x_H₂ = 4 × 10⁻¹⁰ (2.5–6.3 × 10⁻¹⁰)**.
- **Not corrected.** WMAP7 against the plan's Planck 2018 values; and the H₂⁺ treatment behind
  the figure, which is not established here. The review's §§4.1–4.2 discuss H₂⁺ out of
  equilibrium with the CMB as suppressing early H₂ (Hirata & Padmanabhan 2006; Coppola et al.
  2011); the nearby caveat about equilibrium (LTE) level populations concerns HeH⁺, not H₂⁺
  (corrected after Dots' review ebd2125, item 7; this line earlier said the figure used an LTE
  treatment of H₂⁺). Both are in the recomputation plan.
- **Code.** `inputs/x_h2_source.py` keeps the readings, the conversion and the citation;
  `inputs/test_x_h2_source.py` checks the conversion, the range, the axis check and that Enzo's
  input conversion accepts the value.

## 17. Revision after Dots' review 739e160 (T1 prerequisites, revise)

1. **Dump verification** (`driver/enzo_verify.py`). A dump passes only with: its exact path in
   OutputLog; every grid's expected datasets from the hierarchy and the parameter file (DataLabel
   fields at the grid's active shape; positions, velocities, mass, index, type and the first
   NumberOfParticleAttributes attributes at the grid's particle count), item sizes as frozen, no
   dataset beyond the frozen extras; every dataset read in full; the selected write check on each
   (Fletcher32 present, or a digest inventory exactly matching the datasets with item size, count
   and digest); file SHA-256s recorded; and Enzo's reload taking no step (StopCycle at the dump's
   cycle and CycleSkipDataDump = 1, so EvolveHierarchy writes its final dump at once,
   EvolveHierarchy.C:176-177, 760-773), compared with the original for cycle, time, grids,
   particle count, IDs by type and flagged tracers, with the original's hashes unchanged. The
   check refuses to start with less than 1.05 times the dump's size free; T3's gate counts that
   copy; a failed check keeps its text files and report. The write check is always passed
   explicitly; read-back needs Peter's separate approval. T1's write check test runs this
   verifier and records the observed schema to freeze.
2. **Endpoints** (`driver/enzo_chunk.py`, `driver/segment1.py`). All dumps at the final redshift
   are reported and verified; their states and dataset bytes are compared; the redshift dump is
   taken when they agree, a data dump only when no redshift dump is there; disagreeing ends fail
   the run and become evidence. The resume dump's files are made read-only and hashed before and
   after a restart; a change raises.
3. **Crash recovery and caps.** inflight.json records the attempt, its start and deadline before
   Enzo starts, the pid once it runs, and is closed after the runner records and charges the
   attempt. `reconcile` refuses a new start while that pid runs this build; otherwise it charges
   the run time and the downtime since and forces a rescan. `scan` lists every dump stem from any
   of its files. Enzo runs in its own process group with the chunk's interval as a wall timeout
   (`execute_enzo`). T1 has one six-hour cap on disk (`t1/run.Cap`), every command within what is
   left of it.
4. **T1 judges** (`t1/evaluate.py`, `t1/stages.py`). The diagnostic build gains a floor event log
   (T1FloorEventLog; diff sha256 57dd8b76…): each FloorHistoryMark that acts appends the grid's
   time and cell width, the acted cells, their mass, phi/rho after marking, and every tracer in an
   acted cell. Floor test 1 and the traced pulse are judged from it, events at time t against
   dumps with time > t; the pressure ratio is kept as a reported candidate count. The pulse
   window comes from the event times. Comparisons need both runs to finish and the same samples,
   at least two. The periodic flow uses each tracer's unwrapped displacement (dumps every 0.25,
   steps under half the box) against the bulk velocity and requires a seam crossing. A second
   equivalence check runs the evolved Kelvin-Helmholtz setup; tests 1 and 4 to 8 count only when
   both pass.
5. **Compiled checks.** The conservation problems use 32 × 24 × 16 cubic cells on a 1 × 0.75 × 0.5
   domain. `two_rank_clamp` plants a one-cell phi slab upstream of a static subgrid, on 1 and 2
   ranks with load balancing; its counters must agree, and a run that clamps nothing leaves it
   unverified. Conservation reports raw drift and the clip-adjusted residual separately.
6. **Open list** (run sheet t1.md): IC check (a) as an independent gate, §4's yt round trip,
   reducer and linking acceptance, and the revised integrity, time and space checks on real
   dumps. T2, T2b and the main run stay refused.

Not compiled here: the container has no MPI or HDF5 headers, so the event log is checked by
reading and by `git apply --check`, and is first compiled in T1.


## 18. Revision after Dots' review ebd2125 (T1 prerequisites and the H₂ code, revise)

1. **Schema bound to the build** (`driver/enzo_verify.py`). The pinned build has 64-bit integers
   (ENZO_INTEGERS=64, LARGE_INTS), so particle_type is an eight-byte big-endian integer; the
   verifier expected four. `freeze_schema` writes, from T1's passing write check on the real
   build, each item size as the build declares it and as the dump shows it (a category the dump
   lacks is marked declared only; a disagreement refuses), the extras, the required fields and
   the least attribute count, bound to the binary's hash and the role. `driver.run` now needs
   `--schema` and refuses one for another build or role. Each dataset's kind (integer or float)
   is checked, a required field missing from DataLabel is required anyway, and digests are taken
   over the data converted to the writer's memory type in native order, tested against digests
   made independently from native 64-bit values (the file's big-endian bytes fail).
2. **Every leg judged at its intended end** (`t1/stages.py`, `t1/evaluate.py`). Each leg must
   exit 0 without a timeout and reach its intended time, cycle or redshift; samples must be
   distinct, advancing and matched in time through that end; seam IDs unique and complete at
   every sample; every floor exposure covered by an event; the event logs complete for every
   rank (CHECK lines, counts, tracer lists); both pulse logs checked for action outside the
   window.
3. **Recovery** (`driver/enzo_chunk.py`, `driver/segment1.py`, `driver/run.py`, `t1/run.py`).
   Every process Enzo starts carries the attempt's marker in its environment; an open attempt
   is live if its pid, its process group or any marked process is; a crash before the pid was
   written refuses a new start unless the processes can all be listed and none is marked.
   Reconcile marks the attempt interrupted in place and keeps the record until the runner has
   saved and charged it; the ledger takes a charge once per attempt id. One absolute deadline
   per attempt (its start plus what is left of the budget) bounds setup, Enzo and every reload
   and retry. T1's in-process work (CAMB, judging) runs under the cap's alarm, and a command
   started inside it is stopped with it.
4. **Endpoints before the resume point** (`driver/segment1.py`, `driver/enzo_verify.py`). Dumps
   on the newest cycle are compared before either becomes the resume point or T3's result; on
   disagreement both are evidence and the earlier resume point stays. State equality includes
   each grid's edges and the hierarchy's tree. The verifier's reload links are read-only.
5. **Clamp counters** (`t1/evaluate.clamp_counters`). Evidence for both reflux sites is
   required; a counter not exercised is unverified; kept apart from the nine tests.
6. **H₂ code** (`inputs/h2_history.py`). No extrapolation of the history or a result; a coupled
   backward-Euler step iterated to 10⁻¹², with residual, finiteness and nonnegativity checks
   (neutral H and H⁺ included; H⁺ capped at the hydrogen not in molecules); each result records
   its background, variant, photo-rates and coverage; validation requires the source's
   cosmology, the LTE variant with the CMB rates, coverage from above z = 200 to 10, the WMAP7
   z = 200 range and the z = 10 value; release needs both validations, and until then results
   are labelled exploratory. The table runs z = 1500 to 10 (1000 points), aligned with the plan.
   On the stand-in the numbers are as before (x_H₂ ≈ 1.9 × 10⁻⁷ at z = 200).
7. **Plan wording** (`docs/drafts/stg04-3d-xh2-recompute-plan.md`). The figure is no longer called
   an LTE result: Galli & Palla 2013 §§4.1–4.2 discuss non-equilibrium H₂⁺, and the nearby LTE
   caveat concerns HeH⁺. §1 no longer ranks the rates above the seed. Step 0 adds the k27 step
   refinement and the k28 check against Grackle's algebraic balance, always a compressed
   history, all three seeds with the rates off and on, prescribed and responding T, cuts reported
   separately, and the frozen 1.5 rule at z = 150, 100, 60, 30 and the compression stages;
   a material or unresolved result goes to Peter before M22 cooling outcomes are relied on.

## 19. Revision after Dots' third review 9e5b697 (T1 prerequisites and the H₂ code, revise)

1. **Samples from OutputLog** (`t1/collect.py`, `t1/problems.py`, `t1/stages.py`). Samples are
   now the dumps Enzo logged as written (Group_WriteAllData.C:995-1000), data dumps and
   redshift outputs alike (RD####/RD####, set explicitly), one per cycle with the redshift output
   kept where both share a cycle; a logged dump that is missing raises and is recorded. The
   cosmological problems get explicit first and last samples: CycleSkipDataDump = 1000000
   writes DD0000 at cycle 0 (InitializeNew.C:894-896) and a final DD at the stop unless that
   cycle wrote an RD (EvolveHierarchy.C:762-773). The restart test resumes from the half's last
   logged sample and records a failure when there is none; the particle-free streaming case
   reads no particles; IC check (c) requires cycle 0 at the initial redshift.
2. **Schema freeze** (`t1/stages.py`). The patched build's mandatory field Floor_Colour and
   attribute minimum go into the freeze; the clean dump is checked against the schema as
   serialized; the reload's timeout counts as a failure; the bit-flip runs on an independent copy
   given owner write (copytree keeps the reload's 0444), tested as an unprivileged user, with
   the source's hashes unchanged; schemas are published only when the source leg and the check
   passed. Only the patched build gets one; the unpatched read-back fallback stays blocked.
3. **Event logs against the samples** (`t1/evaluate.read_floor_events`). Every rank's CHECK
   sequence, empty ranks included, must match the judged samples' cycles and times through the
   last (a coincident second CHECK on one cycle counts nothing and is merged); events after a
   rank's last CHECK raise. Stage B uses it too.
4. **One attempt identity** (`driver/enzo_chunk.py`, `driver/segment1.py`,
   `driver/enzo_verify.py`, `driver/run.py`). Reloads run under the attempt's marker with their
   pids in the in-flight record; any listing error, or an incomplete listing with or without a
   pid, stops. Launch handshake: the child waits on a pipe and execs Enzo only after its pid is
   recorded; if recording fails it exits without running. A journaled final result is
   reconciled before it is returned. The reload's time is taken again just before Enzo starts;
   the checkpoint's time and the deadline are checked after the coincident-dump comparison.
5. **Clamp counters** (`t1/evaluate.clamp_counters`): a pass is reported as rank agreement
   only; the coverage mask is not verified independently.
6. **H₂** (`inputs/h2_history.py`). Histories carry their background (cosmology and
   composition) and source; a table for another background is refused; validation needs a
   converged run on a bound table; records carry evidence (background, table hash, network,
   rate fingerprint, convergence); release refuses bare verdicts and anything while a target's
   cosmology is unset; `start_check` repeats the start comparison on each intended table. The
   seed stays 4 × 10⁻¹⁰ per H, provisional.
7. **Step 0 rule** (plan §2 step 0): strictly above 1.5; rates at fixed seed and seeds at fixed
   rates; undefined ratios or unconverged runs unresolved; trajectories, stages and time window
   named in the step 0 run sheet before any output is opened. §2a keeps non-equilibrium H₂⁺ as
   one possible explanation only.

## 20. Revision after Dots' fourth review 8490345 (revise)

1. **Attempts stay open while anything may run** (`driver/enzo_chunk.py`). After the launch is
   released, any interruption of the driver stops the whole group before passing on; on a
   timeout, or when the leader exits and leaves workers, TERM goes to the group and KILL to
   whatever of it remains after the grace period, even with the leader gone. `close_attempt`
   removes the in-flight record only when no recorded pid, group or marked worker is left, and
   keeps it when that cannot be told, so the next start reconciles and waits. Tested with a
   driver interrupt during the wait, a worker that ignores TERM after its leader exits, and a
   surviving marked worker.
2. **Missing samples** (`t1/stages.py`, `t1/evaluate.py`, `t1/judge.py`). Every judge in both
   stages runs through `judged`: not run when a leg failed, and any error while judging is a
   recorded failure. Each leg also needs the samples its own parameters require
   (`required_samples`, `covers`): the listed output redshifts it passes and cycle 0 where
   asked, independent of OutputLog. Stage B reads its samples inside its handler and needs an
   output after the pulse. The streaming check needs the initial sample and at least two later
   ones; a final row alone fails.
3. **H₂ release** (`inputs/h2_history.py`). Validation needs a CAMB table made by
   `camb_history` (source and binding), convergence records with the tolerance and every check
   redshift, and a passing start check from two distinct starts on that table (a table starting
   at 1200 is refused). Records carry the abundances; `release` judges them again against the
   current targets, refuses pass flags alone, and needs each table's SHA-256 to match the CAMB
   table on record for that paper. The positive test reaches validation through `camb_history`
   with a stand-in CAMB and targets set to the stand-in's own numbers. The seed stays
   4 × 10⁻¹⁰ per H, provisional.
4. **Event logs**: non-finite times rejected; a duplicate zero-count CHECK must have the same
   time as the first before it is merged.

## 21. Revision after Dots' fifth review d6a2856 (revise)

1. **A leg that leaves processes fails at once** (`driver/enzo_chunk.py`). When Enzo's leader
   exits and processes of its group remain, `execute_enzo` stops them and returns STRAY_RC (86),
   never success. After Enzo returns, `invoke` checks the attempt's owners (recorded pids and
   groups, marked workers) and raises before any output is adopted if any may remain or this
   cannot be told; the in-flight record stays open for reconcile. A reload under the same
   conditions returns STRAY_RC, so the verifier fails it. Tested: a zero exit with a surviving
   worker, an apparent endpoint not adopted while a marked worker remains, and the reload case.
2. **The frozen start check** (`inputs/h2_history.py`). `start_check` runs from z = 1500 and
   z = 1200 with 4000 steps, the LTE network with the CMB rates, compares at z = 200, and
   records the evaluation redshift, the starts each run actually began at and the
   configuration; `_start_ok` accepts only that comparison, with a finite nonnegative relative
   difference within 0.1%, on the same table. `release` rechecks each record's z = 200 to 10
   coverage.
3. **Stage B's contract** (`t1/stages.py`). Every leg with a dump interval needs its cycle-0
   baseline (resumed legs excepted); a pulse leg needs that baseline, its own end and an output
   at or after the pulse's end, and its whole evaluation (samples, event log, window, judge) is
   one guarded call that returns a failure record on any error.

## 22. T1's held checks, written (Peter, 2026-12-20 09:59 UTC: "Write the checks")

Repository work only; nothing runs on yixin until Peter approves T1.

1. **IC check (a)** (`inputs/music_check.check_a`). The written CAMB table is read back with
   NumPy alone; its total-matter column gives P(k) = 2π²/k³ · A_s (k/k_p)^(n_s−1) · (k²T)² (CAMB's
   transfer convention, k in 1/Mpc, times h³) and σ₈ at z = 200, compared with CAMB's own σ₈ at
   that redshift and its linear matter power there (`ic_pipeline.camb_outputs` now records both,
   `res.get_sigma8()` and `get_matter_power_interpolator(nonlinear=False)`), to 0.5%. If the
   convention is wrong the check fails on yixin and is reported, not tuned.
2. **IC check (b)** (`inputs/music_check.check_b`, `t1/stages.ic_checks`). MUSIC at e66441e on a
   unigrid box is replicated from its source: the stored noise `wnoise_%04d.bin` (x slowest,
   random_music.cc:365-396), the kernel √pnorm · k^(n_s/2) · T(k) with fftnorm and FFTW's
   unnormalized transforms (convolution_kernel.cc), the k = 0 mode removed, T(k) as the camb_file
   plugin interpolates it (natural cubic spline in log-log, constant below the table, linear in
   log-log above, linear for baryons if any is negative), the spectral Poisson and gradient that
   unigrid uses (main.cc:575-588, poisson.cc), vfact and pnorm from MUSIC's own log, and Enzo's
   output factors (output_enzo.cc:191-263, 551-598: (z, y, x) order, (1 + δ_b) Ω_b/Ω_m, the
   1/(122.5 √(Ω_m/a)) velocity unit). Unigrid sets `setup/no_shift = yes` (main.cc:448); a log
   that reports a shift is refused. Compared mode by mode to 10⁻⁹; gradients leave out the Nyquist
   planes, whose k-space data are not Hermitian. In the 2LPT branch the gas density is the linear
   field (main.cc:1240-1255), so the run's own ICs gate only that; a second MUSIC run of the same
   box and seed with use_2LPT = no, whose noise file must be byte-identical, gates all ten
   fields. The 2LPT term (2LPT fields minus linear ones) is reported per field, not gated. Both
   checks run before the streaming boost changes the gas x-velocity file.
3. **Step 6, compiled tracer cases** (`t1/problems.TRACER_LEAF`, `evaluate.tracer_leaf_static`,
   `tracer_leaf_moving`). A uniform periodic box (ProblemType 8, no shear, equal densities) on a
   16³ root with static levels 1 and 2, the diagnostic build's φ box set by cell centre on every
   grid at the start with its tracers not flagged by it, tracers on a 1/64 lattice at odd
   multiples of 1/128 (never on a cell edge). The box's x edges, 0.41 and 0.6, put covered root
   centres inside the box where their leaf cells are outside and the reverse; below y = 0.25 the
   root is the leaf. Static (no flow, 8 ranks): φ/ρ stays 0 or 1, so after cycle 0 each tracer's
   flag must equal its leaf cell's Floor_Colour ≥ φ_c · Density exactly, with flagged and
   unflagged tracers on every level and some tracers whose covered root cell passes while their
   leaf does not. Moving (bulk velocity 1 along x, on 1, 2 and 8 ranks): no tracer in a passing
   leaf cell is unflagged at any judged dump, flags are kept, some are flagged after the first
   judged dump and some flagged tracers cross x = 0.5; the flags by ID are the same on every rank
   count.
4. **Step 7, the dump model** (`t1/problems.DUMP_MODEL`, `collect.enzo_cycles`,
   `evaluate.dump_model`). Two short runs of the streaming problem's box on one rank with Enzo's
   `-d`, whose CheckForOutput lines give each cycle's CPUTime and LastCycleCPUTime as Enzo used
   them (CheckForOutput.C:130-135). `dumps_written` is replayed on those cycles, with the run's
   redshift dumps as its input, and must predict every data dump after cycle 0 and the stopping
   cycle; a cycle whose margin is within the printed precision is reported, not counted. Each
   redshift dump must be on the first cycle past its target (the redshift before that cycle,
   from EvolveHierarchy.C:463-471, above the target; the dump's own at or below). The slow run
   (CosmologyMaxExpansionRate 10⁻⁴, StopCPUTime 20 s) must show a CPU-time dump before the
   stopping cycle; the other (StopCPUTime 10⁻³ s, a target at z = 199.99) a CPU-time and a
   redshift dump on its stopping cycle. Evtime's per-cycle level, rebuild and loop times are
   recorded for T2's budget, not judged; the driver's verification time is T2's.
   **Found, for Dots:** Enzo takes the CPU-time dump decision on each rank from that rank's own
   clock (EvolveHierarchy.C:562-564; CheckForOutput.C:136-138), while Stop is decided on the root
   and broadcast (594). Group_WriteAllData has barriers (473, 626, 979-991), so on a cycle where
   ranks fall on either side of the threshold the ranks would disagree on writing. This check
   runs on one rank and does not test that.
5. **The yt round trip** (`t1/roundtrip.py`). Enzo's own numbers read without yt (the text
   hierarchy and each grid's HDF5 group, ghost zones cut where present) against yt's, grid by
   grid matched by level and edges: every baryon field's sum, the particle count, the sum of IDs
   and positions, and the dump's leaf mass, to 10⁻¹²; on the pancake the last dump's leaf mass
   also against the first dump's to 10⁻¹⁰. Run on the pancake's last dump and on the static
   tracer case's last dump (three levels).
6. **The reducer and linking tests** (`t1/stages.reducer_tests`) run in the approved venv on yixin
   as they run here. Running the reducer on the pancake needs the Enzo snapshot reader that T2's
   run sheet still lists; until it is written, that part of the plan's T1 reducer test is not
   covered.

## 23. Revision after Dots' review ae4aeae of T1's held checks (revise)

1. **Multi-rank CPU-time dumps** (Dots item 1). Nothing changed: a fix changes Enzo's source
   through the floor patch and needs Peter's approval. Proposed, for Peter and then Dots: in
   CheckForOutput.C the root alone evaluates the CPU-time predicate and broadcasts it
   (CommunicationBroadcastValue, as EvolveHierarchy.C:594 does for Stop) before any rank calls
   Group_WriteAllData, so every rank takes one decision; and a T1 regression on the diagnostic
   build that skews the non-root ranks' CPUTime on purpose (a T1-only parameter adding r × δ
   seconds on rank r) on 8 ranks, judged by a complete dump inventory (every rank's files for
   every logged dump) and a reload of the last one. Until approved, step 7 stays labelled as a
   one-rank replay of the rule's arithmetic, and the multi-rank StopCPUTime checkpoint is not
   relied on.
2. **Step 6 measured motion** (item 2). `tracer_leaf_moving` now measures each ID's motion: the
   positions are unwrapped across the periodic box between adjacent dumps, from the cycle-0
   baseline; every tracer must have moved; some flagged tracers must cross x = 0.5 (mod the box)
   between adjacent dumps while their leaf grid and level change and, on more than one rank, the
   rank that wrote that grid (`collect.grid_task`, from the grid's .cpuNNNN file). Every dump must
   hold the cycle-0 baseline's IDs, in both cases; across rank counts the sample cycles and times
   must match as well as the flags. New failing cases: stationary tracers, a missing ID, no rank
   change on 8 ranks, a sample time off. The compiled ghost-source, removed-child periodic seam
   and right-face cases are not covered by these static geometries and stay open (the model's
   own cases remain in `t1/test_tracer_leaf.py`).
3. **Step 7 witnesses** (item 3). `collect.enzo_cycles` binds the two streams by count (the
   top-of-cycle lines must number the cycles 0 to n − 1, the CheckForOutput lines must be n + 1)
   and reads Enzo's own "CPUtime-based output!" line for each cycle. `dump_model` compares events
   with multiplicity and kind: a CPU-time dump where Enzo printed one and OutputLog lists one DD,
   a final dump only alone on the last cycle; duplicates fail. Every configured target that the
   run passed needs exactly one RD, on the first cycle past it, and no RD may lack a target.
   Margin cycles count for no coverage. Evtime is reported as a profile only; the stopping tail
   and the restart read-back are T2's driver measurements.
4. **IC check (b)** (item 4). MUSIC's 2LPT branch is now replicated and gated on the run's own
   ICs, every field: the unigrid 2LPT source is compute_2LPT_source's finite-difference stencil
   (perturbation_theory.cc:316-410; kspace2LPT is off in unigrid, main.cc:577-582), solved by the
   same spectral Poisson and added to the 1LPT potential times 6/7 for velocities and 3/7 for
   displacements (main.cc:944-1240). MUSIC's gradient zeroes the Nyquist index along its
   direction (poisson.cc:619-624), which leaves the data Hermitian, so no mode but k = 0 is left
   out; the means are checked on their own (the gas density's against Ω_b/Ω_m of the declared
   cosmology, the velocities' and displacements' against zero). Each run's log is compared key by
   key with the configuration written (`check_declared`), its pnorm and vfact with values computed
   here from the declared cosmology (`check_normalization`: (σ₈/σ_raw)² D₊(a_start)², with σ_raw
   over the table and the flat-ΛCDM growth integral, MUSIC's default having no radiation; f a H/h),
   to 10⁻⁵, and its files must be 8-byte floats. The linear run stays as a control. The dark
   matter is checked through its displacement, derived from the CDM density, because MUSIC's
   Enzo output stores no dark matter density. IC check (a) still needs the live table.
5. **Round trip** (item 5). Each grid's particles are compared as IDs and positions sorted by ID;
   every dump must hold the required fields (density, energies, velocities, Floor_Colour) on both
   paths; the round trip runs only on legs judge_stage_a verified, from their cycle-0 baseline to
   their last sample. The pancake reducer, the real adapter and cap evidence, and the Grackle
   data route stay open.

## 24. Revision after Dots' second review 2535004 of T1's held checks (revise)

1. **Stored ownership** (item 2). `collect.stored_owners` reads, grid by grid, which grid's own
   particle records hold each tracer ID and which rank wrote that grid (an ID held by two grids
   raises), and `read_dump` keeps it beside the leaf grid found from the position. A transfer
   witness in `tracer_leaf_moving` must be stored on its leaf grid before and after the crossing,
   with the storing grid, its level and (on more than one rank) its rank changed; how many
   tracers are stored off their leaf grid is reported. New failing case: the same positions and
   flags with every tracer still stored on its first grid.
2. **Round-trip scope** (item 5). The baseline and the last dump of each verified leg both go
   through both readers with the required fields; the pancake's last leaf mass is compared with
   the baseline's as read the same way.
3. Items 1, 3 and 4: the multi-rank fix stays a design for Peter (if approved, the regression
   records each rank's own would-write result and requires a real split, with a root-write and a
   root-no-write boundary case, a bounded clean exit, the expected rank and grid contents and a
   reload); step 7 stays a one-rank replay; the dark matter check stays a density-derived proxy.

## 25. The CPU-time decision fix (Peter, 2026-12-20 11:42 UTC: "Write the fix")

Repository work only; nothing built or run. The floor patch's sha256 changes from `af9793dc…`
(the one named when the installs were approved) to `16c606c1…`, and the diagnostic diff's from
`7b3c62e8…` to `1efa25e9…` (`t1/run.PATCH_SHA256`, `DIAG_SHA256`); Peter approves the patch
with T1.

1. **The fix** (`stg04-floor-history.diff`, CheckForOutput.C). Each rank evaluates the
   CPU-time output predicate from its own CPUTime and LastCycleCPUTime as before, into
   `CPUTimeDump`; the root's value is then broadcast (`CommunicationBroadcastValue`, both
   integer overloads declared as EvolveHierarchy.C declares them) and every rank takes the same
   branch: the same CycleLastDataDump, CPUTime save and restore, Group_WriteAllData and
   WroteData. Every rank reaches the broadcast on every call that gets past the restart branch,
   which returns on every rank alike (Restart is itself broadcast in EvolveHierarchy.C), and
   CheckForOutput is called at the same two points on every rank (EvolveHierarchy.C:258, 621).
   On one rank nothing changes. The fix is unconditional, not tied to FloorHistory; the
   unpatched build of the §6.2 fallback would not carry it.
2. **The regression** (`stg04-t1-diagnostics.diff`, CheckForOutput.C; `t1/problems.CPU_SPLIT`).
   `T1CPUTimeSkew` adds +δ on odd non-root ranks and −δ on even ones to the CPU time their own
   predicate reads; `T1CPUDecisionLog` makes every rank append `CPUDUMP cycle own decided cpu
   last stop` on every call. `cpu_dump_split` runs dump_model_stop's box on 8 ranks with δ = 2 s
   and StopCPUTime 20 s, so odd ranks' own predicates fire about 2 s before the root's and even
   ranks' do not fire at the root's dump cycles. Judged (`evaluate.cpu_dump_split`,
   `stages.judge_cpu_split`): all 8 logs with the same calls and decisions, each the root's own
   predicate; real splits both ways (a call where the root wrote and some rank alone would not,
   and one where the root did not and some rank alone would); exactly one DD per decided call;
   a clean exit on the CPU time limit within 900 s; every logged dump complete, each grid in
   `<dump>.cpu<Task>` holding its group and every rank owning a grid; and a reload of the last
   dump that runs two more cycles and writes its final dump there.
3. **Checked here:** the new floor diff and the diagnostic diff each regenerate from a tree and
   apply cleanly in order on the pinned commit; the changed files (CheckForOutput.C,
   ReadParameterFile.C, WriteParameterFile.C, SetDefaultGlobalValues.C) pass a syntax-only
   compile with Enzo's 64-bit definitions against stub HDF5 headers, with no error in the
   changed files themselves, as the unchanged upstream files do. Not built against MPI or HDF5.

## 26. Dots' review 5f1e92f of the CPU-time fix (revise), answered

Item 1 (the source fix) needed no change. Repository work only; nothing built or run.

1. *The decision logs bound to an independent trace* (`evaluate.cpu_dump_split`).
   `cpu_dump_split` now runs with Enzo's `-d` (root only, InterpretCommandLine.C:94-96), and
   `collect.enzo_cycles` reads the root's CheckForOutput lines and top-of-cycle lines from the
   run's log, bound by count as in step 7. Every rank must log exactly as many calls as that
   trace, numbered 0, 1, ..., with Last 0 at cycle 0 and each clock advancing by its Last
   (EvolveHierarchy.C:562-563; the skew is constant); every row must have results 0 or 1,
   finite times, Last ≥ 0 and the configured StopCPUTime; each own result must be the predicate
   (`evaluate.cpu_predicate`, as the patched source writes it) on that row's logged clock. The
   root's CPUTime and Last must match the trace within its printed precision, and the trace's
   "CPUtime-based output!" must stand exactly at the root's decided calls. The trace must say
   "Stopping on CPU time limit.", the root's CPUTime must be below StopCPUTime on every earlier
   call and at or above it on the last (EvolveHierarchy.C:578), and the last call must decide a
   dump. No logged dump may lie past the stopping cycle. No real split is reported as
   "inconclusive", a failure. New failing cases: one call lost on every rank (with the full
   trace, and with a trace that lost it too), every log truncated alike (with the full trace,
   and with a truncated trace, which then has no stop at its last call), a call after the CPU
   time was spent, no stop line, each malformed field, a clock that jumps, an own result that
   does not follow, a root value or witness off its trace.
2. *Complete dumps* (`roundtrip.dump_inventory`, `grid_datasets`). The schema is calibrated
   from the run's cycle-0 dump (the datasets of its first grid, which must include Density,
   TotalEnergy and the three velocities). Every logged dump must list grids 1 to N once each;
   each grid's file must be exactly `<this dump>.cpu<Task>`; each group must hold every schema
   field, read whole, of the grid's shape, finite; a grid with particles must hold
   particle_index and positions, one per particle; no particle ID may repeat in the dump; and
   every rank must own a grid. New failing cases: an empty group, another dump's file stem, a
   repeated grid number, a repeated particle ID, a wrong shape, a NaN, a short particle list.
3. *The reload*. The reload records the dump it copied; it must be the base leg's last logged
   dump, which passed the inventory, at the cycle it records. The reload must log exactly one
   dump, at exactly that cycle + 2, complete against the same schema, and say "Stopping on top
   grid cycle limit.". New failing cases: a dump one cycle short, an extra later dump, an empty
   group in the final dump, no cycle-limit stop, a reload from the dump before the last.
4. *The patch digest in the run record*. Every stage's record (`t1/run.main`) now holds
   `patch_sha256`, the two diffs' digests as checked at the start.

## 27. Dots' review f71f7ef of §26 (revise), answered

Repository work only; nothing built or run.

1. *Trace stop and terminal cycle.* The root trace's StopCPUTime must be finite and the
   configured one on every call (`evaluate.cpu_dump_split`), and the base leg's RunFinished
   ("Finished on cycle N", written by the root at a clean end, EvolveHierarchy.C:788-792; read
   by `collect.finished_cycle`) must name the stopping cycle.
2. *Output identity on disk* (`stages.judge_cpu_split`, `roundtrip.dump_inventory`). Inventories
   are keyed by the dump's full normalized path, and a path that OutputLog lists twice fails.
   Each base dump's parameter file must carry its OutputLog cycle as InitialCycleNumber. The
   reload's one dump must carry c0 + 2 in its own parameter file as well as in OutputLog, and the
   reload's RunFinished must name c0 + 2. New failing cases: a wrong header cycle on a base dump
   and on the reload's dump, a reload RunFinished one cycle long, a base RunFinished one cycle
   short, a dump listed twice, a trace StopCPUTime off or NaN.
3. *Particle datasets.* The schema now has a particle part, calibrated from the cycle-0 dump's
   first grid with particles, which must include the six position and velocity arrays,
   particle_mass and particle_index, what Grid_Group_ReadGrid.C opens for every grid with
   particles at 7409c9a (lines 86-88, 739, 768); particle_type and the attributes, which depend
   on the settings, enter through the calibration. Each grid with particles must hold every one,
   one-dimensional with one value per particle, floats finite, particle_index of integers. The
   inventory is labelled as the data the pinned reader opens for these settings; that Enzo
   restarts from a dump is the reload's test, on the last dump only. New failing cases: a
   missing velocity, mass or type array, a float particle_index, a two-dimensional array, a
   schema without the core particle arrays, the final reload dump missing particle_mass.

## 28. The φ_c rule in code (Peter, 2026-12-20 17:37 UTC: "Approve with 1%")

Repository work only; nothing run. The rule Dots accepted as a proposal at 17:20 UTC (Request 4,
decision 3) is `t1/evaluate.phi_c_rule`, judged in stage A as
`judged["mixing_leakage"]["phi_c"]`, with `PHI_C_T_CROSS` = 1.0 (L_x/ΔU of test 4's fixture),
`PHI_C_BUDGET` = 0.01 per crossing and `PHI_C_MASS_DRIFT` = 0.01 of the baseline U.

1. *Eligibility first:* the leg verified, its first dump is cycle 0, N = (t_final − t_baseline)/
   t_cross finite and positive, every leaf mass finite and positive and 0 ≤ φ ≤ 1 as read (no
   clipping) on the baseline and the final state, U = Σ m(1 − φ) finite and positive at both,
   test 4's conservation verdict true, and |U_final − U_baseline|/U_baseline ≤ 0.01. Any
   failure returns `stop_for_peter` with the reason and no value.
2. *The table:* for each grid value, the numerator, the raw fraction and the fraction per
   crossing, with U at both ends, both times and N.
3. *The choice:* the smallest grid value at or under the budget; none returns `stop_for_peter`.
4. *Stage B's gate* (`t1/stages.stage_b_gate`, before any run): stage A's record must carry the
   same `binding` (both diffs' digests, every Enzo binary's digest, the repository commit,
   `t1/stages.binding`), a frozen φ_c, and `--phi-c` equal to it; otherwise stage B stops with
   the reason. The stage A tracer diagnostics keep the provisional 10⁻³.
5. *Tests* (`t1/test_phi_c.py`): the chosen value and its table by hand; exactly at the budget
   passes and one ulp under it moves up; a tie goes to the smaller value; no passing value; a
   nonzero baseline time and no elapsed time; each ineligible case (unverified leg, conservation
   not passed, zero U, φ above 1, NaN, a negative baseline φ, drifted U, a zero mass, no cycle-0
   baseline); the gate on a stale commit or binaries, no commit, another or missing φ_c, no
   freeze; and run_stage B stopping before any run.
6. *Revised for Dots' review of 17:46 UTC (attempt binding).* A `build` whose commands all
   succeed and that finds all three Enzo binaries and MUSIC writes `attempt.json`
   (`t1/run.write_attempt`: a fresh attempt id, its time and the binding); a failed command or a
   missing binary writes the build record, no manifest, and exits nonzero (this also closes the
   "exit 0 after a failed build" gap of Request 4). Stages A and B stop without the manifest or
   when the binding now differs from it. Stage A's record carries the attempt id, the manifest's
   digest, its inputs (`--x-h2`, `--camb-path`) and `completed`, set true only after its stage
   finishes. Stage B (`t1/stages.stage_b_gate`) needs `--stage-a-sha256` equal to the record's
   digest, the record's attempt id and manifest digest equal to the current manifest's,
   `completed`, all three Enzo builds in the binding and the same binding now, the same inputs
   given now, a frozen φ_c and `--phi-c` equal to it. An unreadable test 4 is still a stop with
   no value (`t1/stages.freeze_phi_c`). New tests: an identical build from an older attempt, an
   older manifest digest, an incomplete record, another record digest or none, a missing build,
   other inputs, a failed build leaving no manifest and stage A refusing to start, a tie under
   the approved budget, an unreadable test 4. The stage A verdicts that must pass before stage B
   (the stop gates of Request 4) are separate and still to write.
7. *Revised for Dots' review of 17:55 UTC.* `build` retires any current manifest first
   (`t1/run.retire_attempt`, moved to `attempt-<id>.retired.json` and kept), so a failed or
   interrupted rebuild leaves nothing eligible, and publishes the new one atomically (a
   temporary file, fsync, rename). `build` now takes `--x-h2` and `--camb-path` and freezes them
   in the manifest with the CAMB build's file digest (`t1/run.input_identity`,
   `tree_sha256`); stages A and B recompute that identity and stop if it differs, so a CAMB
   build replaced at the same path is caught. The binding now holds MUSIC's digest as well, and
   stage B requires all three Enzo builds and MUSIC. The manifest and the stage A record are
   parsed from the same bytes that are hashed (`t1/run.read_json_bytes`). New tests: a failed
   rebuild after a valid prior attempt, then stage A and stage B both refusing; a build without
   the inputs; the CAMB files changed at the same path; MUSIC or one Enzo build missing; one
   read for the object and its digest.
8. *Revised for Dots' review of 18:03 UTC.* CAMB is imported only through
   `t1/stages.import_camb`: the directory must have a digest (`tree_sha256` now refuses any
   symbolic link in the tree, so the digest covers exactly the files used); a CAMB already
   imported must come from it; and after import `verify_camb_origin` requires the package file,
   resolved, inside the directory and every CAMB native library the process has mapped
   (`/proc/self/maps`, at least one) inside it too, else the stage stops. Every step holds
   an exclusive `attempt.lock` in the output directory for its whole run (released at its end),
   so rebuilds and stages cannot overlap. New tests: the frozen package and library; a package
   or library from elsewhere; no library loaded; a nonempty wrong directory with a fallback
   CAMB on the remaining path, and an earlier import from elsewhere; a symlinked layout; a
   second step while the lock is held. Step 0's CAMB call is to use the same import when it is
   written.

## 29. T1's stop gates (Peter, 2026-12-20 18:19 UTC: "Write the rest")

Repository work only; nothing run. `t1/stages.stage_a_gates` recomputes, from stage A's own
record, every gate by a stable id; stage A also stores the result as `gates`, but stage B's
gate (`stage_b_gate`) recomputes it and never trusts the stored copy. Only a verdict that is
exactly true passes; false, None (unverified) and missing fail.

- *Hard stops (HS-01 to HS-17), checked first; any failure stops T1 for Peter:* the digest
  check, unchanged hydrodynamics (floor test 3), the streaming decay, IC checks (a), (b) and
  (c), the pancake, the periodic flow, the tracer restart, the static and moving tracer leaf
  cases, both dump-model cases, the multi-rank CPU-time checkpoint and reload, the yt round
  trip, the reducer's tests with the linking cases, φ_c frozen by the approved rule, and
  Grackle's table-free cooling check (HS-17, not yet written, so stage B cannot run until it
  is).
- *Qualification (Q-01 to Q-09), only once every hard stop passed; any failure means the patch
  is not qualified, plan §6.2's fallback applies and stage B does not run:* the diagnostic
  build's equivalence, floor tests 1, 2 and 4, test 5's three parts, and tests 6 and 7. Test 3
  is a hard stop, not a fallback, because it is a failed hydrodynamics check.
- *Diagnostic only, never gating:* the two-rank clamp counters, the leakage table beside test 9,
  the sticky check of test 4, the 8-rank conservation beside test 6, and step 0 (its failures
  are reported as not measured; Peter's rule decides any material result).
- *Builds:* already gated by the attempt manifest (§28 items 6 and 7).
- *Tests* (`t1/test_phi_c.py`, Gates): all passing runs stage B; each hard stop false,
  unverified, empty, non-boolean or missing stops for Peter; a hard stop wins over a failed
  qualification; each qualification test alone takes the fallback; stage B's gate refuses both.
- *Revised for Dots' review of 18:28 UTC.* Required witnesses not yet written now have hard-stop
  slots whose missing verdict blocks stage B: HS-19 the reducer on the real pancake (unless
  Peter moves it to T2), HS-20 to HS-22 the compiled ghost-zone source, removed-child periodic
  seam and right-face tracer cases, HS-23 the verifier, chunk adapter and cap on real dumps.
  Floor test 1 is split (`evaluate.floor_acts` now returns `floor_physics` and `marking`): the
  floor's own action on valid finest-level cells is HS-18 (false or unverified stops for
  Peter), and the patch's marking of it is Q-02. `require` now also fails every sub-verdict of
  a judge whose legs failed. Test 4's precedence is stated: the φ_c rule needs Q-04, so a real
  Q-04 failure also fails HS-16 and stops for Peter; tested with both verdicts produced together.
- *Revised for Dots' review of 18:39 UTC.* HS-18 rests on the floor's own action only
  (`evaluate._valid_event`: acted cells, active and uncovered, with finite positive mass; the
  patch's Acted is floored pressure above unfloored); the colour is the marking
  (`evaluate._marked`, Q-02). The diagnostic diff now takes the least phi/rho over finite
  ratios and writes the count of NaN or infinite ratios as a new EVENT field before the tracer
  count; its sha256 changes from `1efa25e9…` to `3465a5b0…` (applies in order on the pinned
  commit after the floor diff; syntax-only compile of `Grid_FloorHistory.C`, no error). New
  unmocked test (`t1/test_evaluate.py`): decoded logs with good action and a non-finite count,
  with a NaN least ratio, with no active cells, and good, each through `floor_acts` and the
  gates (fallback, fallback, stop for Peter, stage B).

## 30. The one-zone Grackle code (Peter, 2026-12-20 18:19 UTC: "Write the rest")

Repository work only; nothing built or run. `t1/onezone/grackle_onezone.c` (with its
CMakeLists, built in T1's build step against the installed Grackle by `find_package`) and
`t1/onezone.py` implement the step 0 run sheet (`runsheets/t1-xh2-step0.md`, accepted at 17:16
UTC) and Grackle's table-free check (HS-17), wired into stage A by `t1/stages.onezone_runs`
(after the runs, before judging; step 0 never stops T1, the check is a hard stop).

1. *Driver.* Reads `grackle.<name>` parameters by Grackle's own names, proper units, the start
   state and driver flags; refuses UV background or metal cooling; sets `grackle_verbose` so
   Grackle prints its own parameter listing; writes every parameter to `OUT.params`; builds the
   start state as the run sheet's bookkeeping (X from `HydrogenFractionByMass`, HI by
   subtraction, He neutral, electrons from charge, refusing a negative or non-neutral start);
   each step scales species, density and energy, sets a_value, k27 and k28 (converted unless
   told not to), prescribes T by iterating the energy against `local_calculate_temperature`,
   calls `local_solve_chemistry`, and writes the state, both cooling times (ih2co 1 and 0) and,
   with the rate check, Grackle's H₂⁺ source S and sink D from its rate tables interpolated as
   `solve_rate_cool_g.F:1208-1227`. Syntax-only compile against the 3.4.0 headers, no warning.
2. *Python.* The mean-history grid (four segments, 58/81/101/136 steps, nested halving, times
   from the background's H(z)); the three M12 fixtures, read from the archive, its sha256
   checked, and each path checked against M12's ramp formula; the fixed z = 30 bath; the arms'
   starts; parsing; the H₂ line-cooling observable with its guard; the labels; convergence; the
   approved rule; controls (a), (b), (c); the table-free check (H₂ forms, the hold's energy
   loss against the trapezoid of e/t_cool to 5% and converged to 1%, H₂ line cooling resolved,
   a cooling-off run at least 10% hotter, no table read, the same parameters as Grackle printed
   on Enzo's root in the ic_64 run's log).
3. *Tests* (`t1/test_onezone.py`, 18): grids and fixtures, the archive's hash, parameters, the
   observable's sign and guard, labels, the rule (exactly 1.5, above it, unresolved values,
   non-convergence, a label change), convergence, each control and its failure modes, the
   listing and table checks, the table-free check and each of its parts failing, a fake driver
   through `run_driver`, and the stage A wiring with and without CAMB.

## 31. The floor log's nonfinite test under the build's own flags (Dots' 19:00 UTC review of 182edc8, item 1)

Dots noted that finite-math optimizations can remove the floating-point idiom `!(r - r == 0)`.
Checked here: a small C++ file with that idiom counts NaN and +inf as 2 at `-O2` and as 0 at
`-O3 -ffast-math` and at `-O2 -ffinite-math-only` (g++ in this container). Enzo's own CMake files
set no finite-math option, but compiler flags can also come from the environment.

1. *Patch.* `Grid_FloorHistory.C` now counts an acted cell as nonfinite by reading the double's
   bits (`__builtin_memcpy` into an unsigned 64-bit integer, exponent all ones), which no
   floating-point optimization can remove; no new include. The diagnostic diff is otherwise
   unchanged, applies after the floor patch on a clean 99a04bf tree, and the file passes the
   syntax-only compile. New SHA-256 `bfa7b27264f6f1b7f564c4287116170be72672e1d05d6e4963e5e40707187604`
   (`t1/run.DIAG_SHA256`, enzo-patch README).
2. *Witness in the build.* The diagnostic build is configured with
   `CMAKE_EXPORT_COMPILE_COMMANDS=ON` (no effect on the binary); right after it builds, T1's build
   step runs `t1/nonfinite_witness.py`, which takes that build's exact compile command for
   `Grid_FloorHistory.C`, compiles and links a witness holding the same two statements with it,
   feeds it a quiet NaN, a signalling NaN, both infinities, 1 and 0.5, and fails the build unless
   it prints `4 0.5`. Its record is `t1/nonfinite-witness/nonfinite_witness.json`.
3. *Impossible counts.* `read_floor_events` refuses an EVENT with no acted cells, more active or
   more nonfinite cells than acted ones, or a negative count.
4. *Tests.* `t1/test_nonfinite_witness.py` (the diff and the witness share the statements, the
   diff's hash, the compile command rewritten in both JSON forms, the witness compiled and run
   here at `-O2`, `-O3 -ffast-math`, `-Ofast` and `-O2 -ffinite-math-only`, a failing witness
   failing, the build order); four impossible-count cases in `test_evaluate.py`.

## 32. The one-zone code revised (Dots' 19:00 UTC review of 182edc8, items 2 to 4)

1. *k28, control (b).* Each arm is now judged absolutely: the final H₂⁺ per H nucleus of the
   k28 = 0 arm must be S/D/(2 n_H), and of the arms planted at k28 = D and 2D S/(D + k28)/(2 n_H),
   to 1%, with S and D from Grackle's tables at the start (driver rate check) and all values
   finite and positive; the k28 the driver actually used (its recorded D after the start less
   D at the start) must be the planted one to 10⁻⁶; the held-state drift check stays. It runs on
   the nested grid (one step of 10⁻⁶ s, two and four), and the planted results must agree to 1%
   across it. The two negatives are now run: k28 left at zero in the table, and k28 in s⁻¹ with
   `driver.rate_conversion 0`; each is judged against the planted values and must be rejected,
   and a negative that passes, or is missing, fails the control. A test shows that outputs all
   off by one factor, which kept the old ratios, now fail.
2. *k27, control (a).* The k27 = 0 and formation runs are on the nested grid too. The electron
   witness bounds the largest x_e of all three k27 runs by the smallest x_e of all three
   formation runs; late formation compares the largest H⁻ any formation run reaches with the
   smallest final H⁻ of the k27 runs; every input must be finite.
3. *Work, control (c).* c1 on all three grids. c2 is now the specified check: the driver's new
   `--temperature` mode rebuilds each recorded row from its own columns (fractions, n_H, the
   specific energy) and returns Grackle's `calculate_temperature`; the recorded T must equal it
   to 10⁻¹⁰ on every row of every grid. The ideal-gas proxy is gone. Both are required.
4. *Step 0.* Off unless T1's stage A is invoked with `--step0` (an explicit skip is recorded
   otherwise; the design approval is not a run approval). Every run's output is checked against
   its table (rows, time, n_H, z, target T; a mismatch stops step 0) and its values before any
   label (finite, positive T and energy, nonnegative species, the prescribed T imposed before
   the solve, hydrogen, helium and charge balance to 10⁻⁶); an invalid output makes its
   comparisons unresolved and is never labelled, and a NaN T now raises in `labels`. Prescribed
   compressions keep the x_H₂ labels (initial occupancy and x_H₂ entry), with no cooled or T
   label. Judged points record T before and after the solve, x_e beside CAMB's, both raw signed
   cooling times in seconds, L_H₂ and t_H₂. The decision uses the quarter step; the rule's result
   at each step size is recorded beside it with every ratio, and a change in the material findings
   between the half and the quarter step is unresolved. Every step-0 run's Grackle parameters must
   equal those Grackle printed on Enzo's root (the work control's apart from
   `with_radiative_cooling`), else step 0 stops. The comparison and convergence record is written
   apart as `record-step0.json`, and stage A keeps a summary with its path and SHA-256.
5. *Driver.* New column `T_pre`, Grackle's temperature just before `solve_chemistry` (after the
   work term and any prescribed T), beside T after it. Optional `init.x_HeII` and `init.x_HeIII`:
   a compression arm inherits its mean run's helium ions too, after an audit of the inherited
   state's hydrogen, helium and charge (a failed audit raises). Syntax-only compile against the
   3.4.0 headers, no warning; not built or run here.
6. *HS-17.* The check now records both signed energy integrals (measured and trapezoid) at the
   half and quarter step, requires finite nonzero cooling samples over the hold and valid outputs,
   and checks the no-table witness and the parameter match on every one of its runs' own logs
   (the no-cooling run's parameters equal Enzo's apart from `with_radiative_cooling`).
7. *Tests.* `t1/test_onezone.py` now 23 (grid and value checks, the audit, prescribed labels,
   NaN labels, judged items, the finest-step decision and its refinement check, prescribed label
   changes, k27's new bounds, k28's absolute check and negatives, c2, HS-17's new parts, the fake
   driver's temperature mode, step 0 off by default and its record's hash).

## 33. The one-zone code, second revision (Dots' 20:16 UTC review of 65f3e56)

1. *Controls audited.* Every control run's output now goes through the same value checks and
   state audit as the comparison arms (finite values, positive T and energy, nonnegative
   species, hydrogen, helium and charge balance to 10⁻⁶ relative, with the absolute charge
   residual recorded beside it); an invalid control output stops step 0 as not measured.
2. *k28 applied, recorded.* The driver writes two new columns, `k27_code` and `k28_code`, the
   photo-rates Grackle held over the step that ended at each row. The k28 check reads the
   applied rate there, not D's change. Each failure is named input, wiring or response, and each
   negative control must fail on wiring or response; a negative that fails only on unusable
   inputs, passes, or is missing fails the control.
3. *Convergence boundary.* A value converges only if it changes by strictly less than 0.1%
   between the half and quarter step (an exact-limit test uses 1000 against 1001). Every recorded
   numeric value is compared: x_H₂, T, T before the solve, x_e, CAMB's x_e and both raw cooling
   times always; L_H₂ and t_H₂ where resolved at all three steps, and by their flag otherwise
   (an unresolved value is undefined). Dots' fixture (half 1.00050 against 1.49985, quarter 1.00000
   against 1.50060, both converged) is a test: material at the quarter step and flagged
   unresolved for the threshold crossing.
4. *What these are.* c2 is an API and serialization consistency check, not an independent
   equation of state; the 10⁻⁶ balance tolerance is an acceptance tolerance, not a precision
   claim; the nonfinite witness compiles an extracted classifier with the build's flags and is
   not a whole Enzo run; the driver's logs and an HS-17 pass need T1's run to exist. Peter's
   step 0 design approval and his T1 approval stay separate.

## 34. HS-23, the real-dump checks of the verifier, chunk adapter and cap (design, revised for Dots' review of c24b518)

Proposed design only; nothing written or run except the promotion fix in item 2. One T1 stage A
step, patched build at 8 ranks, writing `judged.real_dump_checks` with four sub-verdicts; HS-23
passes only if all four are exactly true. Time and space are measurements for the forecast,
never tuned to pass. HS-05 (ic_64 at cycle 0), HS-11 and HS-12 (the CPU-time and coincident
stops) and HS-13 (the multi-rank checkpoint and reload) stay as they are.

**Fixtures.** (i) The clean verifier sources: the ic_64 dump and the unchanged_hydro source
leg's dumps, as written. (ii) A new pinned leg, `chunk_64`: the same ICs, seed, fields, binary,
8-rank layout and gas state as ic_64, integrated from z_init to a pinned `z_chunk_end` (a few
tens of cycles on 64³; the value is fixed in `t1/problems.py` before T1 and recorded), with
tracers, a redshift output at z_chunk_end and no other output. It runs three ways: unbroken; split
in two (the first chunk's StopCPUTime set before launch to half the unbroken run's measured
compute seconds, the second chunk resuming from the first's verified CPU-time dump through the
real `Segment1Enzo` with its physical-redshift endpoint at z_chunk_end); and split with the
planted endpoint fault (item 3). Predeclared checks: the unbroken and split finals are at the
same cycle, time and redshift, equal to z_chunk_end; the split's stop cycle is strictly between
the start and the final cycle, with positive steps in both chunks. A split that lands at the
start or the end is "unverified" and fails, reported as found, with no tuning after the fact and
no retry outside the allocation below. The planted-fault run's first stop is qualified the same
way. The complete input and z_chunk_end are pinned before T1.

| Sub-verdict | Fixture | Passes when | Fails on (signal) | Gate |
|---|---|---|---|---|
| 1 verifier | (i), and nine corrupted writable copies | every clean dump passes with the schema frozen by HS-01 for this build and role, in the mode HS-01 authorized (Fletcher32, or read-back only against an independent pre-mutation manifest; no implicit fallback); its no-step reload shows cycle unchanged, zero elapsed simulation time, and the particle and tracer IDs, each with its own fields and sticky flag, equal to the dump's (compared by ID, not by count); each fault copy first passes through the same paths unmutated, then each corruption, applied alone to that otherwise valid copy whose OutputLog and provenance match, is rejected by its intended check | a clean dump rejected; a corruption accepted, or rejected only by a common check (for example "not in OutputLog"); a payload flip whose target is not shown to be the intended float field or 8-byte particle dataset, or whose container no longer opens; a source hash changed | HS-23 |
| 2 chunk adapter | (ii) unbroken and split | the two finals agree bitwise in every dataset, with the same complete dataset inventory and grid ownership, compared by keys that cannot merge distinct files, grids or repeated IDs; the journal's resume point is the verified first-chunk dump | any difference (reported as found; no tolerance fitted after looking); a split at the start or the end; a missing or repeated grid or ID | HS-23 |
| 3 cap and promotion | (ii) split, and split with the planted fault | the stopping chunk's checkpoint is verified within its limit; each chunk is charged once to T1's one absolute six-hour deadline, verification and reloads included; with the endpoint corrupted after Enzo writes it, the resume point does not move, the bad dump is kept as evidence, and a reopen from the saved journal shows the same resume point and one charge | a resume advance on a rejected or late chunk; a second charge; a deleted suspect file | HS-23 |
| 4 space and time | every operation above | bytes are reserved per filesystem before the step for every source, fault copy (one at a time), checkpoint, reload scratch and quarantine kept at once, plus the rest of T1's estimate, and rechecked before each copy, leg, reload and retry; actual launch-to-first-cycle, launch-to-verified, checkpoint-verification tail and true peak bytes are recorded | an operation the remaining space or time cannot fund (refused before it writes, or stopped safely, evidence and source hashes kept); a verification that ends late; an absent timing recorded as zero; any value nonfinite or missing. Kept as separate records: verify, no-step reload, restart overhead, checkpoint-verification tail and launch-to-verified seconds, and measured free bytes before and after on each filesystem | HS-23, and T1's stop gates |

The nine corruptions and their intended checks: a flipped bit in a float field and in the 8-byte
particle field (the payload check); a truncated grid file (the file's open or size check); a
grid file removed (the hierarchy's expected-files check); an empty grid group (the per-grid
schema); an extra dataset (the schema's extras); a file of another dump stem (the dump-identity
check); the hierarchy naming a missing file (expected files); a duplicate grid ID (grid
inventory). Each corruption records which check rejected it, and that must be its intended one.

**Promotion fix, second revision (Dots' review of cf9a3a0, item 3).** Every comparison, the
distinct endpoint selection included, now comes before the time limit and deadline checks, and
resume, lineage and final are persisted in one journal write after them, before any release, so
all evidence stays until the promotion is committed. New tests: a slow distinct endpoint
selection past the limit pauses with nothing promoted and one charge; a crash right after the
promotion write, for a terminal and for a one-chunk completion, reopens from the journal as
finished, with no new invocation and one charge.

**Promotion fix, first revision** (`driver/segment1.py::_attempt`). The resume point moved before the
failed-dump, coincidence, time and deadline checks, so a verified sibling of a failed endpoint,
or a valid but late checkpoint, could advance it. Now there is one promotion point after all of
them, and the final endpoint is chosen before it; on any failure the last committed resume point
stays and nothing is released. Three earlier tests expected the old advance and now expect the
committed point. New tests: a corrupt terminal dump beside a verified sibling moves nothing (the
sibling held, not promoted, the journal's last state unchanged, one charge); a valid checkpoint
verified after its limit moves nothing.

**Offline tests before T1:** each sub-verdict on fake dumps and the fake Enzo, each corruption
alone reaching its intended check after its unmutated copy passed, reload IDs compared one by
one, the planted endpoint rejected with the prior resume kept and one charge after a reopen, a
late verification failing, an unfunded operation refused before it writes, an absent timing
failing, and HS-23's slot passing only when all four pass.

**Part 1 written (2026-12-22, after Dots' acceptance of the design).** `t1/real_dump.py`:
sub-verdict 1 (`verifier_checks`: each clean dump through T1's verifier with its timings; for
each of the nine corruptions, a fault copy in its own run directory with its own OutputLog line,
verified unmutated, mutated once and required to fail with a problem from its intended check,
`intended`; the copy removed, its record kept; source hashes before and after), the space and
time gate (`Budget`: bytes reserved per filesystem at start against measured free space less the
rest of T1's estimate, rechecked before each verify and copy with the deadline, refusals before
any write; free space recorded at start and end), sub-verdict 4's records for this part
(`space_time`), and `combine` (all four sub-verdicts exactly true). `t1/stages.py` calls it in
stage A as HS-23; the chunk_64 legs (sub-verdicts 2 and 3) are not written, so HS-23 fails and
stage B cannot run. `RESERVE_BYTES` and `REST_OF_T1_BYTES` are set in the frozen T1 request;
unset, the step fails. Verifier changes it needed (`driver/enzo_verify.py`): a hierarchy that
lists a grid twice is refused; every file the hierarchy names must be this dump's own
(`<stem>.cpu*`); the reload comparison now matches every particle dataset's value by particle
ID and refuses a repeated ID; the reload's own seconds are recorded. `t1/run.Cap.deadline_s`.
Tests: `t1/test_real_dump.py`.

**Part 1 revised (Dots' review of e38c714).** (1) After a copy's unmutated verification, whose
reload links the copy's files read-only, only that copy's own files get owner write back
(`_rewritable`); each copied file must be its own inode; a copy that fails unmutated is never
mutated and stays as evidence; every mutation first checks owner write by mode, as a non-root
user needs; the sources' hashes and modes are inventoried before and again in a finally block,
and their modes restored. (2) `Budget` resolves a path to a reserved root by path components and
the device of its nearest existing ancestor (a sibling with a shared prefix and a nested mount
are refused), holds the step's own bytes against its allocation as well as the rest of T1's
need, rechecks space and time before every copy and every verification, checks the clock after
every verification (`Late`), and records peak holdings and free space at start and end. A fault
copy is removed only when its corruption was rejected by its intended check in time; on a
refusal, a late end or an exception it stays. `step` preflights on the existing parent before
creating its directory. Copies are budgeted as their whole directory with the OutputLog. (3)
Each intended rejection must name the mutated file, dataset or grid. The frozen schema must
cover each source's role (`schema_covers`: item sizes equal, extras held) before the source
gets credit. Outcomes are recorded as they happen, also on exceptions.

**Part 1, second revision (Dots' review of 002d5cf).** The budget refuses to start anything at
or after T1's deadline, and `step` gates its own directory (space and time) before creating it.
Every writing operation is gated before it starts and checked against the deadline after it
ends (`op`): the copy, the mode change, the mutation (with room for growth, a tenth of the copy
and at least 64 KiB) and each deletion; each verification holds its reload scratch in the
ledger beside the copy for its whole length (`timed`). Each outcome and its seconds are recorded
before the late check, each copy's path before the copy is made. Fault copies all stay until
every check has passed; only then are they deleted, each deletion confirmed (the directory gone)
before its bytes are released. The scratch directory's bytes on disk are measured after every
operation (`measured_peak_bytes`); the ledger's peak is labelled an estimate; the end record
says whether free space still covers the rest of T1, and `space_time` fails if it does not or if
the measured peak is missing. A mutated copy is rejected before its reload, so only the clean
and unmutated verifications require a reload time.

**Part 1, third revision (Dots' review of 4419f36).** `restart_check` takes a `sample` hook,
called right after Enzo returns from the reload, while its reloaded output and the fault copy
still exist and before any cleanup; `make_verifier` passes it through. HS-23 samples allocated
bytes (`st_blocks`, not file lengths) of its scratch there and after every operation, each
sample with free space and checked against HS-23's allocation and the rest of T1's floor. The
observed maximum is labelled a lower bound (transient writes between samples are not seen) and
no true peak is claimed. Every expected reload (clean and unmutated) must carry its sample, in
bounds; a missing one fails. The budget refuses any operation at zero time left, even an
instant one; a cleanup error is recorded with its path and the copy stays. Source modes are
restored in the finally block, also when the deadline trips.

**Part 2 written (sub-verdicts 2 and 3).** `t1/problems.py`: `Z_CHUNK_END = 150.0` (pinned) and
`chunk64_text`, ic_64's own segment-1 file with its stop placeholder, CosmologyFinalRedshift and
one CosmologyOutputRedshift at z_chunk_end and no StopCycle. `driver/enzo_chunk.Segment1Enzo`
takes `stop_s_for` (invocation index to a pinned StopCPUTime, else the budget's own; used only by
these legs). `t1/real_dump.chunk_checks` runs three legs through the real adapter and runner,
each gated for space and time before it starts, sampled (allocated bytes, inode-aware) and
checked against the deadline after it ends, an observed breach stopping the step with its
evidence: unbroken; split with the first chunk's StopCPUTime pinned to half the unbroken leg's
measured Enzo seconds; and the split with the terminal dump corrupted after Enzo writes it and
before it is verified. Sub-verdict 2: the split's stop is interior (0 < split cycle < final
cycle, two invocations, measured, never retuned), the finals compare equal (`compare_dumps`) at
the same redshift, equal to z_chunk_end, and the journal reopens with that final. Sub-verdict 3:
the fault leg's stop is interior too; its terminal dump is rejected, the resume point stays the
verified first-chunk dump, the bad dump is kept as evidence, a reopen from the journal shows the
same resume and no final; each leg is charged once per invocation; the split's pinned stops lie
within their intervals. The step runs the legs only after sub-verdict 1 passes and only with
their inputs (`CHUNK_PHASES`, `LEG_BYTES`, ic_64's gas state and ICs), set in the frozen T1
request. Restart overhead is read as the split leg's Enzo seconds less the unbroken leg's; a
per-cycle launch-to-first-cycle time is not printed by Enzo with timestamps, so it is not
claimed. Found while wiring: the real HDF5 backend (`H5Backend`) had been lost from the module in
the second revision of part 1 (4419f36), so the accepted bca03a1 would have failed HS-23 on
yixin; it is restored, with a test that it exists.

**Part 2 revised (Dots' review of 68a8e82).** (1) A test drives the step with no backend given
and checks that it constructs `H5Backend` from the step's own h5py module, beside the test that
the class exists. (2) Each leg's runner is wired as the driver wires it: a durable keyed ledger
on disk (`driver/run.Ledger`), the adapter's reconcile, close and current-attempt hooks, the
journal and `keyed_charge`. A fourth leg, interrupted, runs the split with the driver dying right
after the final promotion is journaled and before that attempt is charged (so `write()`'s charge
and close never run in that process); a fresh adapter, ledger and runner then reopen the same
directory. The cap verdict needs the reopen to take the journaled final, start no Enzo run,
reconcile the open attempt once and charge it under its attempt id once (ledger keys unique and
equal in number to the launches), and leave no attempt open. A ledger that does not persist its
keys fails it. The planted-payload case stays a separate failing test. (3) Every invocation is
gated by the runner's own gate (an observed breach, then space for one chunk and the time left);
every chunk verification holds its reload's bytes and is sampled inside the reload; the planted
damage is gated before it writes; a pinned stop at or beyond the time left before T1's deadline
is refused before launch. A breach, refusal or lateness inside a verification, which the runner
would count as a failed check, is kept and raised again before anything else runs. A test
breaches right after the split leg's first checkpoint and shows its second invocation never
starts and its directory stays. Sub-verdict 4 now also reads part 2: each chunk verification's
seconds and reload seconds, its in-reload sample, every launch's Enzo seconds, launch-to-verified
seconds and verification tail, and every chunk sample; the first-cycle time is recorded as
unavailable (Enzo prints no timestamp for it), and its absence of any chunk record fails.
(4) The interior check reads cycle and time from both the first committed dump and the terminal
dump: two launches, the first committed dump written by the first launch and away from
z_chunk_end (the CPU-time stop), and strictly increasing cycle and time from it to the terminal
dump. The fault leg's rejection must come from that dump's own verification records, every one
failing, with a payload problem naming the damaged file and dataset. Tests: a faulty terminal at
the same cycle as the stop fails the interior check, and a rejection that names another dataset
is not counted as the planted one.

**Part 2, second revision (Dots' review of b294eb8).** (1) The interrupted leg is a simulated
process death offline; the native interrupted-process evidence stays a separate open gate. (2)
An out-of-bounds sample inside a reload is latched at once and raised there, so that reload
fails with its directory and report kept, and the latch is raised again by the next check,
before any later invocation, even when the temporary output is gone by then. A refusal or
breach before the planted damage is latched the same way, so the runner cannot retry it. Tests:
a reload whose 8 MiB temporary file is over a 4 MiB allocation only while it runs (removed on a
passing reload's cleanup) stops the split leg before its second invocation; with the latch
removed that test fails. A refused planted write is asked once and ends the step. (3) The
ledger is checked by identity: before the reopen, the persisted keys equal the first process's
own and exclude the open attempt named by the adapter's record; after it, read back from disk,
they are exactly those plus that attempt, its one reconciliation names it, and the ledger grew
by exactly its charge (the attempt's start to the reconciliation). A second reopen over the
completed state finds no open attempt, starts nothing and leaves keys, charge and the journaled
reconciliation unchanged. Tests: a ledger that stores the reconciled charge under another key
(same count) fails, and so does one that charges half the reconciled time.

## 35. HS-20 to HS-22, the compiled tracer leaf cases (design)

Repository design only; nothing built or run. These are the three compiled cases that the
static and moving leaf cases (HS-09, HS-10) do not cover (Dots' reviews at 2129 and 2143 of the
review file: "retain them explicitly as open or obtain a scoped change"). Each runs on the
diagnostic build only, as T1 stage-A problems, and is judged against the patch's own decision,
recorded where it is taken. Sources read at the pinned Enzo commit 7409c9a: `Grid.h:2776-2799`
(`PointInGrid`, half-open), `Grid_CommunicationTransferParticlesOpt.C:84-115` (the wrap is
strict, x > R only; a particle at exactly R goes to the last tile), `EvolveHierarchy.C:482-487`
(`SetEvolveRefineRegion(MetaData.Time)` once per root cycle, before the levels evolve),
`SetEvolveRefineRegion.C:150-212` (a time file row sets the must-refine box and
`MustRefineRegionMinRefinementLevel`), `Grid_SetFlaggingField.C:208-214` and
`Grid_FlagCellsToBeRefinedByMustRefineRegion.C:71` (method 12 flags only below that level),
`Grid_TracerParticleCreateParticles.C:150-190` (creation at Left + Spacing·(i + ½), strictly
inside the grid in x, so no tracer can be created on the right face), and the floor patch's
`FloorHistoryLeaves.C` and `Grid::FloorHistoryAffectedAt` (an active cell only, else −1).

**1. The decision record (diagnostic build, new).** With `T1LeafDecisionLog = 1`,
`FloorHistoryDecideAtLeaves` appends to `t1leaf.<rank>.txt`:
- per call: a CALL line (rebuild level, the level's time, the root cycle) and one GRID line per
  grid at levels at or above it, in the call's own enumeration (index, level, rank, active left
  and right edges, cell width, parent index), so the hierarchy as it stood at the decision is
  recorded, before the rebuild changes it;
- per tracer decided on this rank: a DECIDE line (call, tracer ID, own grid index, raw and
  wrapped position as %.17g, how the leaf was found: own grid, an ancestor or the search of the
  rebuild level, the leaf index, and whether it went out as a query) and, from the rank that owns
  the leaf, an ANSWER line (call, tracer ID, leaf index, the leaf's active cell index (i, j, k),
  phi there and the value `FloorHistoryAffectedAt` returned). For a tracer whose own grid does
  not hold the wrapped position but whose ghost extent does, the asking rank also records the
  own grid's colour and density in that ghost cell, read and never used;
- each tracer's flag before and after the call; a CHECK line at each dump, as the event log
  does, with the counts of lines since the last one, so a missing rank or a cut log fails.
The record changes no field, flag or particle. `t1/collect.read_leaf_log` parses it; malformed,
duplicated or missing lines, a DECIDE without its ANSWER (or the reverse), or a count that
disagrees with its CHECK line fail the case.

**2. The independent check (`t1/evaluate.leaf_decisions`).** For every DECIDE in a judged call:
the wrapped position equals `tracer_leaf.wrap` of the raw one bit for bit; the leaf equals the
model's `tracer_leaf.leaf` on that call's GRID table (climb, search, descent, half-open);
the leaf cell index lies inside the leaf's active dimensions and its cell contains the wrapped
position; the verdict equals phi ≥ FloorHistoryThreshold; the flag after equals the flag
before or the verdict; and the next dump holds the same IDs with those flags (read from the
per-grid particle records, as HS-10 now does). The GRID table must be a valid hierarchy
(same-level active regions disjoint, children inside parents, root tiles covering the box).

**3. HS-20, ghost-zone source** (`tracer_ghost_source`, 2 and 8 ranks). The static three-level
geometry of HS-09 with the bulk flow reversed (`KHBulkVelocity = -1`) and its own colour box,
x in [0.41, 0.484375]. At x = 0.5 the root tiles split (2 and 8 ranks) and so do the level-1
grids. Level-1 tracers right of 0.5 flow left across it into the level-2 grid [0.375, 0.5) of
the other level-1 grid. Their own grid's ghost cells there are copied from that sibling's
active cells, which are covered and hold the projected average of two level-2 cells, one inside
the colour box (centre 0.4765625) and one outside (centre 0.4921875); the leaf cell they land
in is the outside one, upwind of the box under this flow, so it stays clean while the average
stays above the threshold. A decision taken from the own grid's ghost zone would flag them;
the leaf rule does not. Pass: every check of item 2; at least one decision per rank count
where the own grid does not hold the tracer, its recorded ghost cell is affected and the leaf
cell is clean, with the flag left clear; at least one such decision answered by another rank;
no tracer starting right of 0.5 flagged in the next dump. A crossing in a level-1 subcycle is decided at
`RebuildHierarchy(1)`, or, on the last subcycle, which skips it (`EvolveLevel.C:977-978`), at
`RebuildHierarchy(0)`, where the search starts at the root tiles; both are judged. The reverse
case (ghost clean, leaf affected) is recorded and not required. One rank has no split at 0.5 and is not run.

**4. HS-21, removed-child periodic seam** (`tracer_removed_child_seam`, 1 and 8 ranks). The
uniform box with bulk flow +1, no static refinement, `CellFlaggingMethod = 12` only, the
must-refine box x in [0, 0.125) (all y and z) with minimum level 1 as static parameters (so the
child exists from the start) and a time file (`MustRefineRegionTimeType = 0`) keeping it until
t_off = 0.05 and setting the minimum level to 0 (no flags) from just after. The first root
cycle starting after t_off keeps that child through its push and removes it at its level-0
rebuild, whose leaf decision comes first. Tracers are created only in x in [0.875, 1),
y in [0.40625, 0.5625), z in [0.4, 0.6) at spacing 1/256; the uniform state gives a constant
root step whose displacement (about 0.0065 at this sound speed) exceeds that spacing, so tracers
cross x = 1 in every root cycle, the removal cycle included, and land in [0, 0.03125). Colour
box x in [0, 0.03125), y in [0, 0.53125). The level-1 cell they land in is affected for
y < 0.5 and, for y in [0.53125, 0.5625), clean while its y-neighbour is affected, so the root
cell above it holds their average, 0.5, and is affected. A decision taken from the parent, or
from the root tile's own periodic ghost zone (a copy of that root cell), would flag those
tracers; the leaf rule does not. The colour is fed from the clean side by the flow, so the leaf
values only fall; t_off is early enough that the affected cells stay above the threshold, and
the record checks it. Pass: every check of item 2; in the removal call, decisions with raw
x > 1 whose leaf is the level-1 child, at least one with a clean leaf under an affected root
cell (flag clear) and one with an affected leaf (flag set); the child absent from the next
dump; no fatal miss; in the next dump those IDs present, x wrapped into [0, 1) by the transfer,
flags as decided. On 8 ranks at least one such decision goes out as a query (the child's root
tile is on another rank), and on 1 rank none does. A run where no call removes the child, or
the removal call has no crossing tracer of either kind, fails as not tested.

**5. HS-22, right face** (`tracer_right_face`, 1, 2 and 8 ranks). No flow (`KHBulkVelocity = 0`),
a static level-1 box x in [0, 0.125) at the left face, the colour box of item 4, and tracers
placed exactly on the right face by a new diagnostic parameter, `T1TracerPosition[k] = x y z`
(at most 8, created once at initialization on the root tile Enzo's transfer would give them,
the last one for x = R), here (1, 0.25, 0.5) and (1, 0.75, 0.5) beside the ordinary lattice.
Wrapped, the first lies in a level-1 cell inside the colour box (affected), while the root cell
at the right face beside its stored position is clean; the second lies in a clean level-1 cell. A lookup that kept x = 1 finds no grid and fails
at level 0; one that decided at the right face would leave the first clear. Pass: every check of
item 2; for the first tracer, the wrapped x is 0 and the leaf the level-1 child, flag set from
the first decision on; for the second, leaf the child and flag clear; in every dump their stored
x is exactly 1 (the transfer moves only x > R), IDs present and flags as decided; on 2 and 8
ranks the decision goes out as a query.

**6. Wiring and tests.** `t1/problems.py` gains the three problems (diagnostic build, the rank
counts above, the time file written beside the parameter file); `t1/stages.py` runs them in
stage A and fills HS-20 to HS-22, which stay unavailable until then. Offline tests feed
synthetic decision records and dumps: each case passing; a decision from a ghost cell (the
ANSWER's cell index outside the active dimensions, or the flag following the recorded ghost
value), a leaf other than the model's, a wrap other than the model's, a missing ANSWER, a cut
log, an untested case (no discordant ghost decision, no removal call, no query on 8 ranks) and
a dump whose flags or positions differ, each failing. The patch additions (the record and
`T1TracerPosition`) go in the diagnostic diff only; the run builds never carry them.

**Design revised for Dots' review of ec42357.** (1) *The decision itself.* Every value goes in
the record losslessly, as C99 hexadecimal floats (`%a`): positions, edges, cell widths, and for
each cell read the stored Floor_Colour and Density separately, with the build's field size
(`sizeof(float)`) and `FloorHistoryThreshold` in each CALL line. The judge recomputes the
compiled predicate `colour >= threshold * density` in that precision (numpy float32 or float64
by the recorded size), never from a ratio. The same raw pair is recorded, read only, for the own
grid's ghost cell (HS-20) and for the covered parent cell above the leaf cell (HS-21; for a root
tile, also its periodic ghost cell at the raw position). Lines join on (call sequence, tracer
ID): every rank enters `FloorHistoryDecideAtLeaves` in the same order, so a per-rank call
counter names the same call everywhere, and the CALL lines must agree on level, time and cycle
across ranks. DECIDE comes from the rank of the tracer's own grid and ANSWER from the rank of
the leaf grid, both checked against the GRID table's ranks. Each call also writes a ROSTER,
from a separate loop over the rank's grids at levels at or above the call's level: every
eligible tracer ID (normal tracer type, floor attribute on). The judge requires each roster ID
to have exactly one DECIDE or one WAIT line (no leaf above level 0), and no DECIDE outside the
roster; the union of the rosters of the decision made after the level-0 rebuild, before
output, must equal the next dump's tracer IDs. (2) *HS-20.* The discordance (own grid not
holding the point, ghost cell affected by the recomputed predicate, leaf cell clean) and the
answering rank are witnessed per call at each configured rank count; none at a rank count fails
as untested. The local check before transport (`FloorHistoryFlagTracersOnGrid`) may also set
flags, so it writes a FLAGSET line (call interval, ID, grid, the cell's raw pair) whenever it
sets one. A witness tracer's flag must be clear after the witnessed decision, and each dump's
flags must equal the replay of every recorded decision and FLAGSET since the previous dump; no
"still clear" claim is made beyond that. (3) *HS-21.* At the end of each `RebuildHierarchy(level)`
the record writes a POSTGRID table of the rebuilt hierarchy, and, for each tracer whose DECIDE
in that call had a raw position outside the domain, a POST line (ID, stored position and flag
after the transfer, owning grid and rank). The removal call is the one whose GRID table holds
the tracked level-1 child (identified by its edges and level) and whose POSTGRID table lacks
it; that child must be present in every earlier call's POSTGRID, and no other call may remove
it. The crossing witnesses (raw x > R, leaf the child, clean-under-affected and affected kinds)
must be in that same call, and the after-transfer position and flag are read from its POST
lines, not from a later dump. Queries on 8 ranks and their absence on 1 rank are read from the
recorded owners. (4) *HS-22.* `T1TracerPosition` creates tracers through the normal path: the
normal tracer type, the next IDs from Enzo's own particle numbering, the floor attribute set as
for created tracers, then the normal transfer. A PLACED line at initialization records each
one's ID, position and owning grid and rank; the judge requires exactly one PLACED per
configured position, one owner across ranks, IDs unique in every dump, and the stored-right-face
and query predicates read from the records. A repository test checks that neither parameter nor
any record-writing call appears in the floor-history diff, which is all the run builds carry,
and T1 checks that the run binaries' strings contain neither parameter name. New negative
tests: an eligible tracer omitted from DECIDE and WAIT, an ANSWER from a rank other than the
leaf's, a ghost or parent value whose recomputed predicate disagrees with the claim, and a
child that disappears at a rebuild other than the one with the crossings.

**Part 1 written (the record's reader and check, the judges, the problems).** `t1/leaf_record.py`
reads `t1leaf.<rank>.txt` (its docstring is the line format the diagnostic build will write;
hexadecimal floats only, nonfinite values refused, a missing rank, an unknown or short line,
a bad CHECK count or lines after the last CHECK fail) and assembles the calls (every rank's
CALL, GRID and POSTGRID agreeing, lines inside the call they name, FLAGSET after the rank's
last call). `decisions` checks every call by the oracle: a valid table; one roster entry per
eligible tracer, owned by the listing rank; exactly one DECIDE or WAIT per roster ID and none
outside it; a WAIT only where the oracle finds no grid, never at level 0; the wrap bit for bit;
leaf and how; the query flag from the two ranks; one ANSWER, from the leaf's rank; the active
cell index; and the returned value against `affected`, the predicate recomputed in the
operands' own types (float32 or float64 from the recorded sizes). `replay` starts at the
cycle-0 dump's CHECK (calls before it, from the initial rebuilds, are checked but not
replayed) and applies each call's verdicts and each FLAGSET in order, checking every roster
on entry and every later dump at its CHECK (IDs, flags, and that the last call before the dump
is a level-0 decision over every tracer: the patch's existing decision after the level-0
rebuild, before output). The judges: `ghost_source`, `removed_child_seam` and `right_face`, as
items 3 to 5, each failing as not tested without its witnesses. `t1/problems.py` adds the three
problems, `extra_files` (HS-21's time file, written by `stages.run_one` beside the parameter
file) and `T1TracerPosition`; `t1/stages.py` judges them in stage A, a record that is missing
or unreadable failing the leg. Two numbers changed from the design while writing them, both for
the same reason, checked in `test_problems`: the colour box is carried by the flow, so HS-21's
t_off is 0.004 (before any root cycle can end, so the removal comes at the end of cycle 1, with
the box still in the child's first cells) instead of 0.05, and its tracers start only in
x in [0.9375, 1), y in [0.40625, 0.5625), z in [0.48, 0.52); HS-20's tracers start only in
[0.5, 0.75) x [0.375, 0.625)^2 and HS-22's lattice only in x in [0.9375, 1), so the records stay
small. Tests: `t1/test_leaf_record.py` writes records the way the build will and breaks one
thing at a time (a cut record, an omitted tracer, a DECIDE replaced by a WAIT, an ANSWER from
the wrong rank, a cell index outside the active region, a wrong leaf, a wrong wrap, a returned
value the predicate does not give, a bad table, a FLAGSET and dump flags against the replay,
each case's untested and wrong variants); `test_problems` checks the stagings' numbers and that
the floor-history diff carries neither parameter nor the record. Part 2 is the diagnostic
patch that writes the record and places the tracers.

**Part 1 revised (Dots' review of 434cac9).** (1) *Dumps and CHECKs.* `replay` now requires a
bijection between the dumps read and the CHECK lines (one CHECK per dump cycle, no dump without
a CHECK and no CHECK without a dump), the dump's time equal to its CHECK's, cycle 0 first, and
each later CHECK after a fresh decision (its sequence strictly above the previous CHECK's).
The call it follows must be the output-phase level-0 decision over every tracer. A dump with
repeated IDs or unequal ID and flag vectors is refused before any map is built. (2) *Order and
FLAGSET evidence.* Each CALL line now names its phase, "rebuild" (at the start of
`RebuildHierarchy(level)`) or "output" (EvolveHierarchy's decision after the level-0 rebuild,
before output). A rebuild call must carry its POSTGRID table and an output call none. Within a
call's slot, a FLAGSET keeps its place relative to the CHECKs: it applies after the dumps its
rank wrote before it, and before the others. A FLAGSET now records the tracer's position, its
grid's level and active region, the cell and its stored pair, and one COVER line per subgrid
the local check tested. It is checked against the next call at or above that level, the first
that could change the grid or its subgrids: the grid must be in that table with exactly those
subgrids, and the tracer must be in an active cell of it under none of them, in the recorded
cell, whose pair passes the predicate. The tracer must have been clear before. FLAGSETs before
the cycle-0 dump get the same check, and their tracers must be flagged in it. (3) *HS-21's POST
lines.* A POST line now names the POSTGRID grid that stores the tracer. Duplicate POST lines
fail. Each POSTGRID table must be a valid hierarchy, and the POST's grid must be the finest
rebuilt grid holding the stored position, owned by the rank named, which must be the rank that
wrote the line. The child must be present in every rebuild's POSTGRID from its creation to the
removal call, and a missing POSTGRID fails rather than being skipped. The judge records the
removal call's cycle and time and the first root times read from the output calls. t_off =
0.004 is now stated as a pinned staging estimate: below the uniform state's CFL step, but not
a bound on Enzo's step. The witnesses must be observed; nothing is retuned after a run. New
tests: a FLAGSET on each side of a dump, with the dump flipped; a FLAGSET whose covers are
wrong, which lies under a subgrid, or whose cell is clean; an unchecked dump with wrong flags;
repeated IDs and unequal vectors; a dump time off its CHECK; two CHECKs without a decision
between them; a dump after a rebuild decision only; a duplicate POST; a POST that changes only
its rank; and a missing earlier POSTGRID.

**Part 1, second revision (Dots' review of ab55845).** (1) The stage now passes the dumps of each
run as a list (`stages.leaf_dumps`, one entry per dump read, with its cycle, time and path), and
`leaf_record.dumps_by_cycle` keys them only after refusing two dumps at one cycle, so the
CHECK bijection is checked on everything read. A nonfinite dump time fails. Tested through the
stage adapter with a second dump at a cycle. (2) Unchanged: t_off a pinned staging estimate, the
witnesses required. (3) A FLAGSET's grid must be on the rank that wrote the FLAGSET. FLAGSETs
under sequences before the cycle-0 slot (during the initial rebuilds) are now visited: each is
checked against the hierarchy as any other, and its tracer must be flagged in the cycle-0 dump.
Tests: a FLAGSET moved to another rank's record, and FLAGSETs before the cycle-0 dump, valid,
with a clean cell, and with the tracer clear in that dump.

**Part 2 written (the diagnostic diff's record writer and tracer placement).** In
`enzo-patch/stg04-t1-diagnostics.diff` (SHA-256 after each revision below; the current one is
`t1/run.DIAG_SHA256`). Not built.
- `FloorHistoryLeaves.C` gets a writer (`T1LeafWrite`: one file per rank, kept open, every write
  checked, `T1LeafLines` counted) and, inside `FloorHistoryDecideAtLeaves`, the CALL line
  (`T1LeafCalls`, the phase from `T1LeafPhaseOutput`, `T1LeafCycle`, the level's time, ranks,
  `sizeof` of float, of the threshold and of FLOAT, the threshold and the domain), the GRID
  table from the call's own enumeration (parent index or -1), and a ROSTER from a separate loop.
  Per tracer it writes a DECIDE (raw and wrapped positions; how, from an optional out-parameter
  that `FloorHistoryLeaf` sets as it climbs or searches; the leaf; the query flag; the own
  grid's ghost cell at the raw position when the own grid does not hold the wrapped one, read
  by `grid::T1LeafCell` and never used) or a WAIT above level 0. The leaf's owner, local or
  answering a query, writes the ANSWER: the active cell index, its stored pair, the value
  `FloorHistoryAffectedAt` returned, and the parent cell's pair when the parent is on that
  rank. In this build each query carries the tracer's ID as one more double (QLEN 4 + 3); the
  decision itself is unchanged.
- `RebuildHierarchy.C` sets the phase and cycle before the decision and ends with
  `T1LeafPostRebuild`: the POSTGRID table, then the IDs of tracers whose raw position was
  outside the domain, gathered from every rank (`MPI_Allgatherv`), and a POST line from each
  owner (stored position after the transfer, flag, rank, grid index). `EvolveHierarchy.C` marks
  its decision before output as the output phase. `EvolveLevel.C` sets `T1LeafFlagLevel` before
  each local check. `Grid_FloorHistory.C`'s local check writes FLAGSET and COVER lines when it
  sets a clear flag. `Group_WriteAllData.C` writes the CHECK line through `T1LeafCheck`.
- `T1TracerPosition[k] = x y z` (at most 8, read in `ReadParameterFile.C`, refused outside the
  domain or on any number of root tiles but one) is placed by `T1PlaceTracers` in `enzo.C`, on
  a new run only, after `FloorHistoryInitialize` and before the first step. It goes on the one
  root tile that the transfer's index clamp would give it (half-open, with a coordinate equal to
  the domain's right edge going to the last tile), with the next ID after every existing
  particle (global maximum by `MPI_Allreduce`), tracer type, mass 1e-10, zero velocity and
  undefined attributes, as `TracerParticleCreateParticles` makes them (`grid::T1LeafPlaceTracer`
  in the new `Grid_T1Leaf.C`), and a PLACED line from its owner.
- The record starts only once the floor scalar exists (`T1LeafRecordOn`, set in `enzo.C` after
  `FloorHistoryInitialize`), so the initial rebuilds inside InitializeNew, which run before the
  field is added, write nothing. Every float is written with `%a`.
Checked here: the diff applies after the floor patch on a clean 7409c9a export (`git apply
--check`). The eleven changed files pass `g++ -fsyntax-only -Wall` with Enzo's 64-bit
definitions against the system HDF5 1.10 and Open MPI headers, with USE_MPI (and
FloorHistoryLeaves.C without it, and with 32-bit fields), with no error and no warning on any
changed line. `t1/test_leaf_record.NativeWriter` extracts every `T1LeafWrite` format from the diff
and checks each line kind's field count and conversions against `leaf_record.FIELDS`, and that
glibc's `%a` forms parse exactly (with `-nan` and decimals refused). `t1/run.diag_only_check`,
run after the build, fails the build step when a run binary's bytes carry `T1LeafDecisionLog`
or `T1TracerPosition`, or when the diagnostic binary lacks either (tested).

**Part 2 revised (Dots' review of 714c8b6).** The diagnostic diff is now SHA-256
`9f7dcdb765273c6a07594434943a2806f0da89bff0818753d6930e70092dd08b`. (1) *HS-20's witness.*
DECIDE now carries, after the ghost pair, gh (1 when a cell was read), the cell's signed index
from the own grid's first active cell at the raw position (gi, gj, gk) and the ghost width ng.
The reader checks the index against the raw position, and that the cell is allocated (inside
the ng-wide layer) and not active, with the own grid not holding the wrapped position. A pair
claimed for an active cell, or a wrong index, fails. The witness is now only the staged
crossing (`staged_crossing`): the tracer's own grid is the level-1 grid starting at the seam
x = 0.5; its raw position, inside the domain (so raw and wrapped are the same) and just left of
the seam, lies in that grid's first ghost cell to the left (x index -1, y and z inside its
active range); and the leaf is a level-2 grid whose parent is a level-1 grid ending at the
seam. A discordance at another interface does not count. A remote answer is still required on
each of 2 and 8 ranks. Tests: a wrong ghost index, a ghost pair claimed for an active cell, and
the same record judged against another seam. (2) *HS-22's custody.* PLACED now carries its root
tile's edges. `placement_problems` requires level 0, a tile that is a root tile of the first
call's table with those edges on the writing rank, and the only tile the transfer gives the
position (`transfer_tile`: half-open, x = R to the tile ending there). In the cycle-0 dump, read
through `stages.leaf_dumps`, which now passes the dump's grids with the tracers' stored owners,
the tracer must be stored on a level-0 grid with those edges, written by that rank. Tests: the
wrong tile on the same rank and position, and a tracer stored on another grid in the first
dump. The ID maximum before placement now scans every grid on every level the rank owns.
(3) *IDs carried as doubles.* A query's ID and the POST gather's IDs go through
`T1LeafExactID`, which stops the run if an ID does not come back unchanged from a double (past
2^53). The changed file passes the syntax-only compile as before, the diff applies after the
floor patch, and `NativeWriter` checks the new DECIDE and PLACED formats against the reader.

**Part 2, second revision (Dots' review of 0116b5d).** The diagnostic diff is now SHA-256
`a2aed94eb0fd980c42a48bb223a3e3aed5b5a0a1f5e99e01d377f03254d2ec96`. (1) *Every dump reaches the
check.* HS-20 to HS-22 no longer read dumps through `collect.dump_paths`, which keeps one dump per
cycle. `collect.strict_dump_paths` returns one path per OutputLog row, in order, and fails if a
row names a file already listed; `stages.strict_dumps_of` reads each, and `leaf_runs` passes them
all to the record's check, which refuses two dumps at one cycle. Test: an OutputLog naming two
existing files at cycle 1, read through the collector and the stage's own route, reaches
`common` and fails there (the usual route would have kept three). (2) *IDs checked as integers.*
A block marked T1-ID-BEGIN/END holds `T1LeafIDFits` (|v| at most 2^53) and `T1LeafNextIDs` (the
first of `count` new IDs after the largest existing ID and the particle count, or a refusal when
the last would pass the bound, all in integer arithmetic with no overflow). `T1LeafExactID` checks
the integer before any conversion to double, and placement's bound is 2^31 - 1 for a 4-byte PINT
and 2^53 for an 8-byte one. `IDBounds` extracts that block from the diff, compiles it and checks
2^53 (fits), 2^53 + 1 and the 64-bit extremes (refused), the last new ID landing exactly on 2^53
and on 2^31 - 1 (allowed) and one past each (refused), and a particle count of LLONG_MAX
(refused). The changed files pass the 32-bit and 64-bit syntax-only compiles, and the diff
applies after the floor patch.


**Part 2, third revision (Dots' 14:49 UTC review of e60e4ff).** The diagnostic diff is now SHA-256
`ede3fe2b04ac04a5961ed3dcd98f2a8f9465e8d469d1b34a170bc934afe33e38`. `T1LeafNextIDs` takes a second
bound, the largest particle count the PINT counter holds (2^31 - 1 for a 4-byte PINT, LLONG_MAX
for an 8-byte one), and refuses when next + count would pass it, in integer arithmetic, before any
tracer is placed, so `MetaData.NumberOfParticles = PINT(next + T1NumTracerPositions)` cannot wrap.
`IDBounds` now checks the last valid 32-bit counter (IDs 2^31 - 3 and 2^31 - 2, count 2^31 - 1)
allowed, one past it refused with nothing returned, the same through the particle count, and keeps
the 64-bit last ID at 2^53 allowed and 2^53 + 1 refused. The diff applies after the floor patch
and passes the 32-bit and 64-bit syntax-only compiles.

## 36. The CAMB live witness (Dots' note in the review of the attempt manifest)

Dots accepted the CAMB origin check for the pinned Linux layout and asked that the live witness
record the resolved package path, the exact mapped `camblib.so` and the tree digest, without
extending the acceptance to another layout. `t1/stages.camb_witness` runs right after each
`import_camb`, before CAMB computes anything, in both places CAMB is used (`ic_inputs`, whose
record gains `camb_origin`, and `onezone_runs`, whose check and step-0 records gain `camb`). It
records the build directory as resolved, the package file, each mapped CAMB library with its
SHA-256, and the directory's tree digest read after the import, and stops the stage when:
- no mapped library is named `camblib.so` (another layout, not yet checked);
- no attempt manifest names the CAMB digest;
- the digest read now differs from the manifest's (the files changed after the step began, a
  gap the check at the step's start cannot see);
- the package or a library lies outside the directory (as before, `verify_camb_origin`).
In `onezone_runs` a stop reports the check and step 0 as not measured, as any CAMB failure did.
Tests: the witness's fields on the frozen layout; a library changed after the manifest; no
manifest; a library named for another layout only; a library from elsewhere; `ic_inputs`
stopping before CAMB runs when the witness fails; the one-zone wiring carrying the witness.

## 37. The Enzo snapshot reader and HS-19, the reducer on the real pancake (design; Peter, 2026-12-22 08:33 UTC: "Write the reader now")

Peter chose to write T2's Enzo snapshot reader now, so that T1 runs the reducer on a real
pancake dump (HS-19) and the plan stays as approved. Not written yet: this is the design for
Dots' review. All Enzo references are at 7409c9a.

**The reader** (`readers/enzo.py`, `read_snapshot(param_path, h5py, identity)`) turns one native
dump into `readers/hdf5.Snapshot`, the only code the reducer and the reference pass share.
1. *What it reads.* The parameter file (redshift, time, cycle, box, cosmology, `TopGridDimensions`,
   `HydrogenFractionByMass`, `Gamma`, `Mu`, `MultiSpecies`, `DualEnergyFormalism`,
   `MetaDataSimulationUUID` and `MetaDataDatasetUUID`, WriteParameterFile.C:1327-1332), the text
   hierarchy (`t1/roundtrip.read_hierarchy`, moved into the reader so both use one parser), and each
   grid's HDF5 group, ghost zones cut as `roundtrip._active` does. It refuses: a non-comoving run,
   RefineBy other than 2, a missing, extra or repeated grid group, a dataset of another shape,
   a field named twice, a particle type other than 1 (dark matter) or 3 (tracer)
   (macros_and_parameters.h:530-534), and a particle ID seen twice.
2. *Units*, Enzo's own (CosmologyGetUnits.C, its constants verbatim; phys_constants.h's Mpc_cm =
   3.0857e24, mh = 1.67262171e-24, SolarMass = 1.9891e33): positions and widths times the box in
   proper kpc, ComovingBoxSize / h / (1 + z) Mpc; velocities times VelocityUnits (peculiar, km/s);
   cell mass = density x DensityUnits x (width in cm)^3 in Msun; a particle's mass is its
   `particle_mass` (stored as a density) times its own grid's cell volume, the same way; time in Myr
   from TimeUnits.
3. *Gas order*, as `reducer/leaves.Leaves` requires: the root grid first, one C-order array (x
   slowest, as `readers/hdf5.cell_index`) assembled from the root tiles of every rank, each tile's
   start index taken from its left edge and dimensions and checked to be an integer; the tiles must
   cover every root cell exactly once. Then each finer grid's active cells, grid by grid in
   hierarchy order, C order within a grid. Every cell is kept, covered parents included; the reducer
   and the reference each find the active leaves themselves.
4. *Gas fields.* pos, vel, mass, width, level; nH = X rho / m_H with X the run's
   `HydrogenFractionByMass`; xH2 = rho_H2I / (2 X rho) (plan section 1); xe = rho_e / (X rho), Enzo's
   electron field being n_e m_H; the species as mass fractions of rho; phi = Floor_Colour / Density
   (the floor patch's colour, stored as rho phi), required in a patched run and absent otherwise;
   potential = Grav_Potential where the run writes it (`WritePotential`, the main run's setting),
   otherwise named under the snapshot's `unavailable` (a new field), never zero. T is the thermal
   temperature as Enzo computes it (Grid_ComputePressure.C and Grid_ComputeTemperatureField.C):
   pressure from GasEnergy with dual energy, or from TotalEnergy less the kinetic energy without it,
   the H2 gamma correction where MultiSpecies > 1, then TemperatureUnits x p / n, with n from the
   species (or rho / Mu with MultiSpecies 0), with Enzo's 1 K minimum. *Corrected after Dots'
   review:* this is Enzo's written diagnostic exactly, since Grid_ComputeTemperatureField.C:73-76
   passes zero additional support to the pressure; it is the stored thermal energy, which may
   already carry earlier support, so it is not an unmodified thermal history. phi, the sticky
   history and censoring stay separate from it.
5. *Particles.* Dark matter: pos, vel, mass, id and width (its grid's cell width). Tracers: id, pos,
   flag (`creation_time` at least 0.5, `enzo_tracer_flags`), their native mass, and cell: the index
   of the active leaf holding the tracer, found by the reader from the finest grid whose active
   region holds it (half-open, periodic).
6. *Identity.* `snap.run` comes from the dump, never the run manifest: its simulation and dataset
   UUIDs, matched by the caller against the run's own write-time record (`identity`), which maps
   the simulation UUID to the run id, binary and ICs. A dump whose UUID the record does not name is
   refused. `kept` is the caller's (the schedule's), not the reader's.

**Offline tests**: synthetic dumps in Enzo's layout written with h5py (two and eight root tiles,
ghost zones and none, a refined grid, species, dark matter and tracers): assembly and order,
units against hand values, T against a hand computation with and without H2, tracer cells, and
each refusal (overlap, gap, a missing group, a wrong shape, a repeated ID, an unknown type, a
foreign UUID).

**HS-19 on the real pancake** (the 8-rank pancake run T1 already makes, so the root is tiled). On
every logged dump through the strict OutputLog route:
- (a) the reader's leaf mass, field sums and particle IDs against Enzo's own numbers
  (`roundtrip.raw_totals`) to 1e-12;
- (b) the reader's T against Enzo's written Temperature to 1e-6 relative (single-precision
  storage) in every cell, for which the pancake run adds `OutputTemperature = 1`, an output-only
  setting; the pancake has no minimum pressure support, so the two must agree everywhere;
- (c) the reducer (`reducer/pipeline.reduce`) and the reference pass (`reference/record.build`) on
  the same snapshot: both complete, every record holding its fields or naming them unavailable,
  their keys matched in both directions and the matched values within the frozen comparison
  tolerances;
- (d) the reducer's tracer records against the analytic Zel'dovich solution before the caustic
  (z = 10, 5, 3, 2; z_c = 1), each tracer at its Lagrangian coordinate q from the first dump
  (`evaluate.pancake_positions`' convention): nH / mean nH against 1 / (1 - A cos kq), and T /
  (1 + z)^2 against the same ratio to the power gamma - 1, normalized on the first dump. Provisional
  pass: within 5% for both, like HS-06's provisional position pass, to be confirmed or changed from
  T1's numbers before T2.
The floor provenance the reducer requires does not exist in stage A (phi_c is frozen in stage B),
so HS-19 builds the in-memory test provenance the fixtures use from the pancake run's own
`FloorHistoryThreshold`, labelled as a T1 test and never written as a stage B record; likewise
the run identity from the pancake run's own record. The pancake has no dark matter, species or
potential, so hosts, cores and the binding measure are empty or named unavailable: HS-19 tests
the reader, the leaf gas, the tracer path and the two programs on a real dump, not the halo
quantities, which stay with the synthetic halos.

**Questions for Dots.** (i) Is excluding the minimum-support floor from T right for the reducer's
masks, or should T follow Enzo's written Temperature? (ii) Is adding `OutputTemperature` to the
pancake acceptable, or should (b) use a separate run? (iii) Is the in-memory test provenance
acceptable for HS-19? (iv) Are the 5% provisional passes in (d) reasonable for a 32^3 pancake at
z = 2?

**Written (while Dots reviews the design).** `readers/enzo.py` (the reader, with
`readers/hdf5.Snapshot.unavailable`, and `t1/roundtrip` now importing its hierarchy parser and
ghost-zone cut), `t1/reducer_pancake.py` (HS-19) and `stages.reducer_pancake`, wired after the
round trip in stage A on the pancake leg's verdict and the strict OutputLog route; the pancake
run gains `OutputTemperature = 1`. One change from the design, in (d): a tracer's analytic
values are taken at its own leaf cell's centre rather than at its own Lagrangian coordinate,
because a cell's state is what the reducer records, and the temperature test is the cell's
entropy T / (1 + z)^2 / (nH / mean)^(gamma - 1) against the first dump's mean: Enzo starts the
pancake on that adiabat (Grid_ZeldovichPancakeInitializeGrid.C:174-175), so every cell keeps it
before the caustic. Writing HS-19 found that the reducer's and the reference's friends-of-friends
failed with no dark matter at all (the pancake has OmegaCDM = 0): both now return no groups for
no particles. Tests: `readers/test_enzo_reader.py` (15) and `t1/test_reducer_pancake.py` (7): the
analytic pancake in two tiles passing every check; a temperature off the adiabat, a density off
the solution, Enzo's Temperature disagreeing or missing, a dump of another simulation, one dump
only, and an unverified leg each failing. The potential's units are not converted yet (the
pancake writes none); that is open for T2's halos.

**Revised for Dots' 14:49 UTC reviews of 9c5c6e6 (design) and 4fa1679 (code).**
1. *Temperature* (design item 1): the reader's T is Enzo's written diagnostic, the 1 K minimum
   included; the wording above is corrected. *Output* (item 2): `OutputTemperature = 1` was already
   in COMMON (`t1/problems.py`), so the pancake's own copy is removed; HS-19 requires the dump's own
   parameters to say it and the field to be there.
2. *Provenance* (item 3): the in-memory test provenance serves HS-19 alone. A test that its bytes
   cannot pass `floor.from_t1_bytes` or `floor.load` (the production entry, which needs a completed
   stage B record with the patch accepted), and that a production-mode read always needs chemistry.
3. *Identity and the series* (code item 1): the runner writes the pancake leg's output record as soon
   as Enzo exits (`reducer_pancake.output_record`: each OutputLog row's path, cycle, parameter and
   hierarchy digests, dataset and simulation UUIDs, bound to the attempt, the patched build and the
   run's parameter file) into the stage record. HS-19 requires that record to match this attempt,
   build and file, OutputLog and every file to be as recorded, dataset UUIDs present and unique, one
   simulation, cycles strictly increasing and redshifts strictly decreasing, and exactly the
   schedule from the run's own parameters; the reader is given the recorded simulation UUID. Tests:
   a missing intermediate output, a reused dataset UUID, a duplicate cycle in distinct paths, a
   uniformly substituted series, another attempt and no record.
4. *The native data contract* (code item 2): the reader now takes the run's configured `Mode`
   (MultiSpecies, dual energy, floor, production or test) and refuses a dump in another mode, an
   unsupported hydro method or EOS, a data file no grid names, a Grid group the hierarchy does not
   list, particle data under a zero header count, non-integer particle IDs or types, a
   non-floating field, a non-finite active value or particle value, a non-positive density or
   internal energy, a particle outside its grid, two refined grids overlapping on a level, and a
   missing required field (Floor_Colour with the floor on, the species with MultiSpecies 2).
   Production mode needs MultiSpecies 2 and the floor. A written potential stays in code units and
   is always unavailable for physical use. A fixture bug this found: the eight-tile fixture had put
   particles in the wrong tile.
5. *Missing chemistry* (code item 3): both paths now write a `("chemistry", 0)` record; without
   species there are no core or label results, every tracer's e1, label, xH2 and xe and every host
   quantity of H2 or electrons are named unavailable, never NaN or false; a dump that claims species
   must hold finite fractions. HS-19 checks each path against the required schema and the dump's
   tracer IDs before comparing them, including that the dark-matter population is known empty.
   Test (`reducer/test_reducer.NoChemistry`): the synthetic halos without species, a tracer in a cold
   dense cell (E1 with chemistry) unknown on both paths. The collection validator (`rebuild/validate.py`) knows
   the new record and fails P1 for any dump whose chemistry is not available, so two paths
   agreeing that chemistry is missing cannot pass a production collection (test:
   `rebuild/test_collection`, a production dump without chemistry).
6. *Independent references* (code item 4, design items 4 and 5), fixed before any output:
   (a) a separate native read (own hierarchy parse, ghost cut, lattice index and units) matches
   every active cell (mass, velocities, written T) and every particle (ID, type, position); a
   totals-preserving swap of two cells fails. (d) at every scheduled output before the caustic:
   the mean nH against the physical mean from CODATA G and m_p (1e-3); each tracer cell's contrast
   against the analytic cell average from the face Lagrangian coordinates (5%, the verdict), the
   centre-sampled value and the analytic centre-to-average difference reported (1.9% at 16 zones in
   the fixture, about 1.2% at 32 by Dots' estimate); the temperature against the absolute adiabat
   Mu T_init ((1 + z)/(1 + z_i))^(3(gamma - 1)) contrast^(gamma - 1) where that model is at least 2 K,
   the written value exactly 1 K where the model is below 1 K, cells in between excluded and
   counted, and an empty unclamped channel failing; each tracer's position against x(q) within 0.1
   cell. Worst values come with their tracer, cell and redshift. Tests: a 5% global density scale
   error, a 10% temperature scale, a clamped cell written below 1 K, Enzo's Temperature off by
   1e-4 or not asked for.
7. *Scope* (design item 5): HS-19 checks root tiling, the tracer path and the two programs on a
   gas-only root grid. It establishes nothing about AMR refinement, dark matter or chemistry, which
   keep their own native tests.

**Second revision (Dots' 15:40 UTC review of 15c2b7c).** The 5% exploratory gate, the 0.1-cell
position gate and the gas-only scope stay as they are.
1. *Output identity down to the bytes.* The write-time record now pins every file of each dump
   (`reducer_pancake.payload_files`: the parameter file, its hierarchy and every `<dump>.cpu*` data
   file, each with its byte count and SHA-256) at the same post-run boundary, and keeps OutputLog's
   cycle and time beside the dump's own cycle, time, redshift and UUIDs. The judge, before reading
   anything, requires the complete file set to be the bytes recorded, the dump's values to be those
   recorded, OutputLog's cycle and time to be the dump's own (time to 1e-12) and OutputLog to still
   give them, and redshift and time to be finite. Tests: a rank data file changed under unchanged
   parameter and hierarchy files, and a log time that is not the dump's.
2. *Native inventory by file.* Groups are reconciled per data file, both ways: each file must hold
   exactly the groups of the grids the hierarchy places there, so a group copied into a second named
   file is refused (tested). The reader also refuses a tracer flag (`creation_time`) that is not
   finite (+inf, -inf and NaN tested), a particle mass that is not positive, particle IDs outside
   0 to 2^53 or not 4- or 8-byte integers, and a negative species density; the floor colour, like
   every field, must be finite. HS-19's root-only leg says nothing about native AMR: there the
   reducer's complete-parent proof (`reducer/leaves`) is still required.
3. *The scientific values, independently.* `check_native` now also compares each cell's phi with
   the native Floor_Colour / Density, each particle's mass with its native `particle_mass` on its
   storage grid, each tracer's sticky flag with its native `creation_time`, and the snapshot's box
   and time with the physical values from CODATA (1e-4). A tracer's native mass is a transport
   quantity; its represented gas weight is the run's (`readers/floor.Run.weight`) and is not
   compared. Tests: every sticky flag flipped, a valid-looking phi substituted, a tracer mass
   scaled, the box scaled by 1.001. The potential stays unavailable.
4. *Record completeness.* In HS-19's patched gas-only dumps every tracer record must hold its
   measured cell, locator, flag, position, nH, T, phi, level, affected, region, region terms and
   native mass, present and of the right kind (positive nH, T and mass, a finite phi, a flag of 0 or
   1, an integer cell and level, a four-integer locator, a known region); a field both paths name
   unavailable alike fails. Chemistry and its masks stay unavailable, never negatives. Tests:
   tracer masses missing from both paths, and a non-finite T. A path that refuses a dump is
   recorded as a failure of that dump rather than stopping the judge.

**Third revision (Dots' 16:43 UTC review of 15dec4f).**
1. *The sealed set is the read set.* The reader now also refuses a data file the hierarchy names
   that is not `<dump>.cpu<digits>` beside the dump, so the files it opens are exactly those the
   write-time seal hashes (test: a grid whose file is renamed `other.cpu0001` and listed). The
   judge reads OutputLog once more, fails if that read fails, and requires its rows (path, cycle,
   time), in order, to be exactly those captured, and the dumps' own times finite and strictly
   increasing (test: a row removed after the seal).
2. *No non-finite corner in the native check.* Each cell's mass, velocity, written T and phi error,
   each particle's position, mass and flag, and the box and time are each required finite and
   within tolerance separately, never through a max() that a NaN can pass. Tests: NaN phi in a
   cell holding no tracer, a NaN time, a NaN tracer position.
3. *No contradictory unavailable.* A tracer field present in a record and also named unavailable
   there fails, even when both writers agree (two-path test). Chemistry fields stay unavailable
   and absent, as before.

## 38. The frozen inputs of the T1 request (Request 5) and their basis

Dots accepted the reader and HS-19 at 15e6af2 (2026-12-22 19:17 UTC) and said the final T1
request could be prepared. This section records the values that request freezes, what each rests
on, and what is an estimate rather than a measurement. Nothing here has been run on yixin.

**Space (`t1/real_dump.py`, `t1/preflight.py`).** No T1 dump has been written, so every byte
figure is an estimate from the dump layout with a factor 2 margin. The gates measure free space
and allocated bytes themselves and stop on a breach, so a value that is too small fails closed.
- One `chunk_64` dump: 64³ cells × 17 fields × 8 bytes (density, total and gas energy, three
  velocities, the nine species of `primordial_chemistry` 2, `Floor_Colour`, `Grav_Potential`)
  plus 2 × 64³ particles × 76 bytes (dark matter and tracers; six 8-byte coordinates and
  velocities, mass, ID and attribute of 8 bytes and a 4-byte type at the 64-bit build): 75.5 MB.
  No refinement is counted; none is expected above z = 150, and a refined dump is inside the
  margin.
- `LEG_BYTES` = 2 × 5 dumps × 75.5 MB = 0.75 GB (the cycle-0 dump, a CPU-time stop dump, the
  z = 150 output, the final dump and one fault copy: the most a leg keeps at once).
- `RESERVE_BYTES` = 4 legs + 2 × 10 dumps = 4.53 GB (HS-23 keeps every leg's evidence, and the
  verifier holds at most ten fault copies of an `ic_64`-sized dump at once).
- `REST_OF_T1_BYTES` = 2 × 2 × 1.5 GB = 6 GB (stage B's two 16³ pulse runs to level 8 and the
  records).
- The preflight's need on the filesystem holding `/srv/kinet-data/renaissance/stg04-3d`, measured
  free before each step: `camb` 1 GB; `build` 6 GB (a clone and three Enzo worktrees of about
  0.3 GB each, three build trees of about 0.5 GB, Grackle, MUSIC and the one-zone driver, about
  3 GB, doubled); `stageA` `RESERVE_BYTES` + `REST_OF_T1_BYTES` + 2 GB = 12.5 GB (the other
  stage A runs are 16³ to 32³ grids and the 64³ ICs, about 1 GB, doubled); `stageB`
  `REST_OF_T1_BYTES`. Any other filesystem a step writes (the temporary directory) needs 1 GB.
  `build` and `stageA` together need 18.5 GB; T0 and the install record (2026-12-19) saw 22 GB
  available on `/srv/kinet-data`, so the plan fits with about 3.5 GB to spare if nothing else
  writes there meanwhile. That 22 GB is context: the preflight measures again before each step.

**Time.** `CHUNK_PHASES` = startup 60 s, a root cycle 30 s, the rebuild and leaf decision 10 s,
one 75 MB dump 30 s, verification with its restart read-back 120 s, for one 64³ chunk on 8 ranks.
These are estimates, not measurements and not true upper bounds, so they carry the basis
"measured": `stop_budget` scales each by its 1.5 headroom and labels the result an allowance,
never a hard bound. With one redshift dump per cycle they give the unbroken leg a stop of 1275 s
of Enzo CPU time inside `CHUNK_LEG_S` = 1800 s; the split leg's stop stays pinned to half the
unbroken leg's measured seconds. T1 records every measured phase, and T2 uses those. (Changed
from the draft value of this session, which carried the basis "bound" and so would have been
recorded as a hard bound it is not.)

`SEAM_T_OFF` = 0.004 (HS-21) stays a pinned staging estimate, below the uniform state's CFL step
0.3 × (1/16)/(1 + 1.87); it is not a bound on Enzo's step, the judge requires the removal and the
root times as witnesses in the record, and nothing is retuned after a run.

The whole request against the six-hour cap, as an estimate (no T1 step has been timed):

| Part | Estimate | What bounds it in the code |
|---|---|---|
| preflight, each step | under 1 min | the cap |
| `camb`: setuptools wheel, CAMB 2.0.5 and forutils fetched, hash-checked, built | 5 to 30 min | 30 min for both commands together, inside the cap |
| `build`: three sources fetched and verified, Grackle, Enzo three times, MUSIC, the one-zone driver, on 8 cores | 40 to 70 min | 1 h per fetch and 3 h per build command, inside the cap |
| stage A, floor tests 1 to 3 and the diagnostic checks (16³ to level 8, up to 600 cycles, about 6 runs) | 30 to 90 min | 2 h per run, inside the cap |
| stage A, the Kelvin-Helmholtz tests 4 to 7 and the clipping case (32 × 24 × 16, about 11 legs) | 20 to 45 min | the same |
| stage A, the tracer known flows, leaf cases, dump model, CPU-time split, streaming decay (about 20 small legs) | 20 to 40 min | the same |
| stage A, `ic_64` (CAMB, two MUSIC runs, the 64³ load), round trips, reducer tests, HS-19, the Grackle check and step 0 | 25 to 45 min | the cap (in-process work held by its alarm) |
| stage A, HS-23: the verifier's fault copies and four `chunk_64` legs | 30 to 90 min | 30 min per leg, inside the cap |
| stage B: floor tests 8 and 9 and the patch decision | 10 to 30 min | 2 h per run, inside the cap |
| **total** | **about 3.1 to 7.4 hours (185 to 445 min, see the revision below)** | **6 hours, kept on disk from the `camb` step** |

The upper end is close to the cap. If the cap runs out, nothing more starts, the running command's
process group is stopped, its record says `cap_reached`, and T1 stops for Peter with every record
kept; no later step runs on a partial stage, and running again needs his new yes.

**The CAMB build.** No M07 CAMB 2.0.5 build is on record on yixin (the T0 and install records name
none), so the request no longer leaves `--camb-path` open: a new first step,
`t1.run camb --execute`, installs one hash-pinned wheel into the approved venv
(`venv/requirements-camb-build.lock`: setuptools 84.2.1, sha256 `ca140b45…`, PyPI's hash read
2026-12-22, because CAMB's `setup.py make` imports setuptools and a Python 3.14 venv has none),
then runs the pinned M07 script `experiments/m07/build_camb.sh` into
`/srv/kinet-data/renaissance/stg04-3d/opt/camb` with the venv's python first on the path. The
script refuses an existing directory and checks both tarballs' SHA-256 before building. The step
records `camb/camblib.so`'s SHA-256 and the tree digest, and stops if either command fails or the
library is missing. CAMB 2.0.5's own Python dependencies (NumPy, SciPy, SymPy, packaging) are
in the main lock. That the build succeeds on yixin is shown only by running it. Every later step
passes `--camb-path /srv/kinet-data/renaissance/stg04-3d/opt/camb/CAMB-2.0.5`, and stage A's
witness (§36) checks the mapped `camblib.so` against the manifest's digest.

**The preflight (`t1/preflight.py`, run sheet step 0), before every executed step.** The step's
tools are on the path (`camb`: bash, curl, gfortran, make; `build`: git, cmake, make, mpicc,
mpicxx, gfortran; stages A and B: mpirun); the CAMB path has `camb/camblib.so` (every step but
`camb`); the process runs in `/srv/kinet-data/renaissance/stg04-3d/venv` and every package of
`requirements-yixin.lock` is at its locked version; NumPy, SciPy, h5py, yt and
yt_astro_analysis import; h5py writes a 16³ dataset with Fletcher32 and reads it back equal;
and the free space above is measured and recorded for each filesystem. A failure writes
`record-<step>-preflight.json` and stops the step before anything in it starts.

**Tests:** `t1/test_preflight.py`: each check failing alone (a tool, the CAMB layout, no CAMB
path, outside the venv, a package version, an import, the HDF5 read-back, the output filesystem
one byte short and exactly enough, a second filesystem short); the `camb` step's commands and
lock; the frozen byte values; build and stage A fitting in T0's space; the phases giving an
allowance of 1275 s, never a hard bound; and in `t1/test_phi_c.py`, a failed preflight
stopping `camb`, `build` and `stageA` before any command or stage runs, with its record kept.

### Revised for Dots' 20:23 UTC review of da28f08

1. *Time.* The table's own sums are 185 minutes at the low end and 445 minutes at the high end,
   with five preflights and the CAMB step at its full 30 minutes. That is **about 3.1 to 7.4
   hours**, not 3 to 5.5. The earlier figure did not follow from the table. T1 is therefore asked
   for as a six-hour *bounded attempt* that may well stop incomplete, with no extension and no
   retry: a stop at the cap is a stop for Peter, and running again needs his new yes. The two
   `camb` commands now share one 30-minute bound (the second gets what the first left).
   `CHUNK_PHASES` carry a new basis, "estimated": `stop_budget` applies the same 1.5 headroom as
   for "measured" and labels the result "estimated allowance", so the record never calls an
   unmeasured input measured (tests in `driver/test_enzo_output.py` and `t1/test_preflight.py`).
2. *Durable stops.* `t1/run._main_locked` writes `record-<step>.json` atomically (temporary file,
   fsync, rename) when the step starts, after the preflight, after every command, after each
   stage run and judged part (`stages.run_stage`'s new `progress`), and on every exit. A stop by
   the cap, the space floor, a failed command, a refused check or an interrupt keeps the commands
   and runs done so far, with `completed` false, the `outcome` (`cap_reached`, `space_stop`,
   `interrupted`, `preflight_failed`, `camb_failed`, `build_failed` or `stopped`) and the cause.
   An earlier record of the same step is moved aside as `record-<step>.prior-<time>-<pid>.json`,
   never overwritten. The preflight, the source hashing, the CAMB record check and the attempt
   manifest are held to the same cap (`Cap.bounded`). After a cutoff, nothing new starts; the
   running command's process group gets SIGTERM, then SIGKILL after 60 s (`GRACE_S`), then the
   final record is written, so shutdown takes at most about two minutes past the cap.
3. *Stage outcomes.* Stage A's record carries `outcome` from its gates; `t1.run stageA` prints
   the record's path and digest, the outcome and the chosen φ_c, and exits 0 only for
   `stage_b`, 3 for `stop_for_peter` and 4 for `fallback` (a record without an outcome counts as
   a stop). Stage B's gate now also requires the stored stage A `outcome` and `gates.outcome`
   to be `stage_b`, besides recomputing them. In stage B, a pulse leg with missing or
   unjudgeable evidence, or the floor acting outside the pulse window, gives `stop_for_peter`
   with its cause kept (`stop_causes`), never a fallback; only complete evidence that fails
   qualification gives `fallback` (exit 4), and acceptance gives `patch_accepted` (exit 0).
   No outcome authorizes T2 or a CPU-time run with the unpatched binary.
4. *The CAMB build bound to later steps.* `camb` records both lock files' SHA-256, the venv's
   `pip freeze --all` before and after, `pip check`, the installed setuptools version, the
   library's and tree's digests, and the reviewed commit. Before changing anything it refuses an
   existing `opt/camb`, any setuptools other than 84.2.1 already in the venv, and an `opt`
   outside the approved root, and it makes `opt` inside that root. pip runs with
   `--no-cache-dir`. `build` and both stages then require (`run.camb_record_check`) the pinned
   path, a completed `record-camb.json` for the same commit, and the library and tree still
   equal to the recorded bytes; a substituted tree or a missing tree digest stops them.
5. *The reviewed commit.* Every executed step takes `--commit <40 hex>`; the preflight refuses
   a dirty working tree (untracked files included), a commit that is not HEAD or its ancestor,
   and any difference under `experiments/` between the commit and HEAD (`run.repo_check`; tests
   with a real temporary repository). A later commit may change only notes outside the code.
6. *Space.* The `chunk_64` dump has 18 fields, not 17: Enzo writes `Dark_Matter_Density` for a
   self-gravitating grid with particles (`Grid_WriteGrid.C:792–839`); the chunk file sets no
   `OutputTemperature`, `OutputCoolingTime` or `OutputDustTemperature`. One dump is 77.6 MB
   (77,594,624 bytes), `LEG_BYTES` 775,946,240, `RESERVE_BYTES` 4,655,677,440. The preflight now
   budgets each destination where it actually is (the venv, `out`, `opt`, the temporary
   directory): each device needs the sum of what the step writes to the destinations on it plus
   the 2 GB floor, and no two devices are treated as one. In GB of 10⁹ bytes: `camb` writes 1 to
   `opt`, 0.1 to the venv, 0.1 to `out` and 0.5 to the temporary directory; `build` 6 to `opt`,
   0.2 to `out`, 1 to the temporary directory; `stageA` 12.66 to `out` and 1 to the temporary
   directory; `stageB` 6 to `out` and 1 to the temporary directory. Kept on
   `/srv/kinet-data` across `camb`, `build` and stage A: 20.06 GB, plus the 2 GB floor, 22.06 GB.
   T0 and the install record saw `22G` there from `df -h`, which means GiB, rounded (about 21.5
   to 22.5 GiB, 23.1 to 24.2 GB): the plan fits by roughly 1 to 2 GB if nothing else writes
   there. That is a narrow margin; the exact bytes are recorded at each preflight, and the
   Dec 19 figure is not treated as current. The temporary directory is `/` on yixin, another
   device. Space is checked before the HDF5 probe writes; the probe uses a new, uniquely named
   file (`mkstemp`) and removes only that file. Every command, not only HS-23's, now runs under
   a space floor (`run.execute`): it does not start, and a running one is stopped (SIGTERM, then
   SIGKILL), when the free space on any filesystem it may write (its directory, `out`, `opt`)
   is below 2 GB, checked every 5 s; the record says `space_stop`. The factor 2 does not
   establish that the level-8 collapse dumps fit their share; the floor stops a run that would
   not fit, and nothing is cleaned up.
7. *Tests:* `t1/test_launch.py` (20): a cap stop part-way through `build` keeps the commands so
   far and no manifest; a failed fetch is recorded; an interrupted stage keeps its partial runs
   and is not complete; an earlier record is kept; stage A's exit codes 0, 3 and 4 and a missing
   outcome as 3; stage B's missing evidence and floor outside the window as stops, complete
   evidence as fallback or acceptance; the CAMB record check passing and refusing a substituted
   library, another commit, an incomplete step, another path and a missing tree digest; the
   `camb` step refusing an existing directory and another setuptools before any command, and
   sharing one bound; `--no-cache-dir`; the commit check on a real repository; the space floor
   before and during a real command. `t1/test_preflight.py` gains per-device budgets, the probe's
   own file, and the narrow-margin total.

### Second revision, for Dots' 20:46 UTC review of 16aa63f

1. *Stage B's evidence, from the real evaluators.* `stages._pulse_leg` now reads the floor event
   log first (no log is `missing`) and tests events outside the pulse window on **both** legs
   before either evaluator runs (`floor_outside_window`). Every result then carries `evidence`
   from `stages.pulse_evidence`, and only `"complete"` can count: for the traced leg an exact
   True or False verdict, at least one event in the window, at least one exposed tracer and no
   exposed tracer missing at the next output; for the untraced leg an exact verdict, a finite
   positive floored mass and a finite missed fraction and colour recovery. Anything else
   (no log, no event, no exposure, a tracer gone, zero floored mass, a non-finite or absent
   fraction, `verdict` None) is `unevaluable`. `_judge_stage_b` gives `stop_for_peter` with
   `stop_causes` unless both legs are complete; test 9 is read from the measured verdict and
   fraction, with no `bool(None)` and no default of 1. Tests run the real `evaluate.pulse_traced`
   and `evaluate.pulse_untraced` on the existing pulse fixtures: a measured unflagged tracer and a
   measured missed mass above 1% are fallbacks, every unevaluable case and the outside-window case
   on either leg are stops.
2. *Timeouts and shutdown.* `run.execute` fails closed: past its own limit or the cap's, when a
   member of its process group outlives the leader, or below the space floor, the record's
   `returncode` is never 0 (124 stands in for a leader that exited 0; `leader_returncode` keeps
   what it said), so the `camb`, fetch, build and MUSIC checks and `leg_ok` all refuse it. The
   record names `limited_by` ("cap" when what was left of the cap was at most the command's own
   limit, equality included), `own_limit_s` and `cap_left_s`. Stopping a group sends SIGTERM to
   the whole group, then SIGKILL if any live member is left (read from `/proc`, zombies not
   counted), each followed by a bounded wait of `GRACE_S` = 60 s, then a last bounded wait of
   `REAP_S` = 10 s for the leader; there is no unbounded wait. If any member is still alive the
   step stops with `ShutdownStop` (`shutdown_unconfirmed`), so no next command starts. The six-hour
   figure is the **launch cutoff** (nothing new starts after it); the shutdown and record grace
   after it is at most 2 × 60 + 10 s per running command plus writing the record. The in-process
   work that was not yet under the cap now is: the patch digests, `input_identity`,
   `stages.binding`, the binary digests, the diagnostic-name check and the CAMB library and tree
   digests; and no step publishes success, or writes the attempt manifest, once the cap is used
   up. `Cap.bounded` arms the sooner of its own and any enclosing alarm and re-arms what is left
   of the outer one on leaving, so a nested call never removes its enclosing deadline. Tests: an
   exit 0 on SIGTERM after a timeout fails; the cap at exactly the command's own limit counts as
   the cap's; a child that outlives its leader is stopped and fails; a group ignoring SIGTERM
   gets SIGKILL within the bounds; a nested bound keeps the outer deadline.
3. *Space at every destination.* The floor is checked on the same roles the preflight budgets,
   each where it actually is: `out`, `opt`, `src` (the sources and Enzo worktrees, now budgeted
   apart from `opt`: 1.5 GB of the build's 6, with 4.5 in `opt`), the venv, the temporary
   directory, and the command's own directory. It is checked before a command starts, every 5 s
   while it runs, and again when it ends (a fast write can finish between samples), and after
   each stage part for the in-process writes between commands (records, the judging and
   HS-23's own copies, which keep their gates). The record names the role, path, free bytes and
   time. The floor is a stop threshold sampled every 5 s, not a guaranteed minimum. An earlier
   log of the same name is moved aside, never overwritten.
4. *Durable records.* The step's record is written, with the cap's start and deadline (the cap's
   start is the T1 run's identity), before anything else, so a cap already used up at entry and a
   patch digest that does not match both leave a terminal record; the patch check now runs inside
   the step under the cap. The record is kept after each judged part of stage A (the stage A
   judging, the round trip, HS-19) and after each stage B leg. A stage that did not finish has
   `completed` false and an incomplete outcome; a finished scientific stop or fallback has
   `completed` true. Exit codes fail closed: 0 only for `camb_built`, `built`, `stage_b` and
   `patch_accepted`, 4 for `fallback`, 3 for everything else, an unexpected stage outcome being
   recorded as `stop_for_peter`. `camb` requires both package lists to be read in full (no
   truncation, exit 0), stops before any change if the first cannot be read, and fails unless the
   only difference between them is setuptools 84.2.1. The CAMB record check also requires the
   camb step to have run under the same cap, so a CAMB build from another T1 attempt is refused.
   After any stop, nothing is retried without Peter's separate yes.
5. *Tests:* `t1/test_launch.py` now 40 tests, adding the real-evaluator classification, the
   shutdown cases with real processes, the watched destinations, the nested cap, the entry
   records, the deadline, the unknown outcome, the space check between parts, the package-list
   diff and the kept log.

### Third revision, for Dots' 21:05 UTC review of 59b5d6c

1. *An event in the window on both legs.* `_pulse_leg` now requires, on both legs, at least one
   event in the pulse window and every event there a valid floor action by the log's existing
   test (`evaluate._valid_event`: active cells acted on, with finite positive mass; no new
   threshold). A complete but empty series, or an invalid event, beside a positive marked mass is
   `missing` evidence and a stop for Peter, never judged. Exposed tracers are still required only
   on the traced leg. Tests use the real evaluators with parsed-event shapes: the untraced leg
   with an empty series and positive marked mass stops, with an invalid event stops, and with a
   valid event and no tracer is the ordinary measured negative (a fallback); the traced leg with
   an empty series stops.
2. *The cutoff at the launch itself.* `execute` now reads what is left of the cap again
   immediately before `Popen`, after the space checks and the log rotation, refuses to launch
   when nothing is left (`started` false), and counts its wait from the launch with that limit
   (`limited_by` "cap" when the cap left was at most the command's own limit). The stage
   preparations that were outside the cap are under it: `run_stage`'s `binding()`, the restart
   copy (`copytree`, with the space floor checked before and after it; a partial copy left by a
   stop is kept) and the pancake's write-time output record and its binding. A cap reached between
   runs, parts or legs stops the next launch or copy, because each goes through `execute` or
   `Cap.bounded`, which refuse once the cap is used up. The in-process bound is the cap's alarm,
   which Python delivers between bytecodes, so a long native call (an HDF5 read, a NumPy
   reduction, CAMB's Fortran) ends only when it returns; no exact hard bound is claimed for
   native code, and the stop record is written as soon as control returns.
3. *Descendants outside the process group.* Each poll now also records the command's live
   descendants by parent links from `/proc` (with each one's start time, so a reused pid is not
   mistaken for one), whatever their process group: an MPI launcher may put local ranks in
   groups of their own. On a stop, SIGTERM and then SIGKILL go to the group and to every tracked
   descendant still alive; on a normal exit, a tracked descendant or group member still alive is
   stopped and the command fails. A descendant still alive after SIGKILL, in the group or not,
   is `unconfirmed` and stops T1 (`ShutdownStop`). Tracking is sampled every 5 s, so a
   descendant that starts and leaves between samples is not seen; the record lists every
   descendant seen (`descendants_seen`), so T1's own MPI runs on yixin show whether local ranks
   stayed in the group. That is checked on the record, and any descendant whose end was not seen
   is a stop, not a claim that all processes are gone. Test: a child that calls `setsid` and
   outlives its leader is tracked, stopped, and fails the command.
4. *Build destinations.* The Enzo worktrees are made at `OPT/src/enzo-*` (`run.build_commands`),
   not under `UPSTREAM`. The build's 6 GB are now split as written: 1 GB to `src` (the three
   clones, about 0.5 GB, doubled) and 5 GB to `opt` (the worktrees, build trees, Grackle, MUSIC
   and the one-zone driver, about 2.5 GB, doubled). The factor 2 aggregate and the sampled
   threshold stand as stated; no guaranteed minimum is claimed.

## 39. T1's first attempt (2026-12-22) and the fix for a second

**What happened.** Peter started T1 from the 22:18 UTC note. On yixin, `plan` printed the
commands, `camb` built CAMB 2.0.5 (`camb_built`: only setuptools 84.2.1 added to the venv,
`pip check` clean, `camblib.so` `513e49e8…`), and `build` fetched and verified the three sources,
built and installed Grackle, made the patched Enzo worktree and applied the floor patch cleanly,
then stopped at `enzo patched configure` (exit 1, `build_failed`, 22:32:35 UTC): `Could NOT find
Grackle (missing: GRACKLE_LIBRARY GRACKLE_INCLUDE_DIR)`. No Enzo, MUSIC or one-zone binary was
built, no attempt manifest written, and stages A and B did not run. The records came back on
`local/stg04-3d-t1` (`3bb584e`, `experiments/stg04_3d/t1/record-yixin/`); all 31 files match
their `SHA256SUMS` (whose own SHA-256 is `4e375d0a…`, as the reply says), and the build record's
command list and error agree with the log.

**Cause.** Enzo `7409c9a` ships `cmake/FindGrackle.cmake`, and `cmake/FindDependencies.cmake`
puts that directory first on `CMAKE_MODULE_PATH` before `find_package(Grackle REQUIRED)`, so CMake
uses the module and never reads `Grackle_DIR` (the cache lists it `UNINITIALIZED`). The module
searches only `GRACKLE_ROOT` (CMake or environment), `~/local`, `~/grackle`, `~/.local`, `/usr` and
`/usr/local`, with `include` and `lib`/`lib64` suffixes. Request 3 and the build options named
`Grackle_DIR` without my having read that module; the error is mine, and the dry tests could not
show it.

**Fix (one option and one check).** `params/generator.BUILD_CMAKE` gains
`GRACKLE_ROOT=/srv/kinet-data/renaissance/stg04-3d/opt/grackle`, where Grackle installed
`include/grackle.h` and `lib/libgrackle.a` (its install log). `Grackle_DIR` stays for the one-zone
driver, which uses Grackle's CMake package in config mode and is unaffected. The module's imported
target carries only the static library; Grackle's own dependencies (HDF5, libm and the Fortran
runtime, `installation_rules.cmake:22`) are already on Enzo's link line: `enzo_lib` links HDF5,
MPI and then Grackle, ends with `m dl` (`src/enzo/CMakeLists.txt:40–72`), and has Fortran
sources, so CMake adds the Fortran runtime. Whether it links is shown only by the build on yixin;
a link failure is a build stop. After each Enzo configure the build step now reads the cache and
requires `GRACKLE_LIBRARY` to be `opt/grackle/lib/libgrackle.a` and `GRACKLE_INCLUDE_DIR`
`opt/grackle/include` (`run.grackle_found`), so a Grackle found elsewhere on the system stops the
build instead of being linked.

**The `mpirun` warning.** Before `camb`, `mpirun --version` printed an error about a missing help
file (`help-schizo-ompi.txt`) in place of its version. Whether `mpirun` launches ranks is
untested. The preflight of `build`, `stageA` and `stageB` now launches two ranks of `/bin/true`
and stops unless that exits 0 within 120 s (`preflight.mpi_launch`), so a broken launcher stops T1
before an hour of building, not at stage A's first run. A failed launch is a stop for Peter, with
the output kept; fixing an MPI installation is not part of T1.

**What the first attempt left, and what a second attempt needs.** On yixin under
`/srv/kinet-data/renaissance/stg04-3d/`: `t1/` (the records, logs and `cap.json`, whose six hours
started 22:30:43 UTC and end 04:30:43 UTC on Dec 23), `opt/` (the CAMB build, Grackle's build and
install, the Enzo worktree and the configure tree), `src/` (the three verified clones, with the
worktree registered in `enzo-dev`), and `t1-launch/` (the saved outputs). A second attempt at a
new commit needs a fresh cap, a fresh `camb` record for the new commit and cap, a new
`opt/camb`, and a new Enzo worktree path; the runner refuses each of the existing ones, as it
should. The venv stays: it already holds setuptools 84.2.1, which `camb` accepts (it installs
nothing new, and the package lists before and after must then be equal). The proposal is to
**move the first attempt aside, deleting nothing**: `mkdir attempt-1 && mv t1 opt src t1-launch
attempt-1/` inside that directory, one rename each on the same filesystem. It keeps every file,
uses no new space (about 0.2 GB was written: 38,483,693,568 bytes free before, 38,287,400,960
after), and leaves the paths clean for a run from scratch. Deleting instead would free that
0.2 GB, which the run does not need.

### Revised for Dots' 23:03 UTC review of aebebb2

1. *The MPI witness through the guarded path.* The two-rank launch is no longer part of
   `preflight.check`. It runs in `run.mpi_witness`, only after the rest of the preflight has
   passed, for `build`, `stageA` and `stageB`, as `mpirun -np 2 /bin/true` through `run.execute`
   with a 120 s limit and its log `t1/mpi-witness-<step>.log`. So it is held to the cap and the
   space floor, its process group and descendants are tracked, and its shutdown is the bounded
   SIGTERM–SIGKILL path, with no enclosing alarm. Any nonzero result, a timeout (which never
   passes) or an unconfirmed stop ends the step (`preflight_failed`, or the cap, space or
   shutdown outcome) before anything else in it. An exit 0 shows only that `mpirun` launches,
   not the production rank layout; repairing MPI is not part of this request. Tests: the
   witness's command and limit, a failed witness stopping the step with its record, no witness
   after a failed preflight or for `camb`, and a space stop in the witness recorded.
2. *The archive step.* The first attempt's directories are moved by `t1.run archive
   --archive-name attempt-1 --commit <C> --execute` (`run.archive_attempt`), not a shell `mv`.
   Before any rename it checks the reviewed commit and a clean tree, that no other T1 runner
   process is running (from `/proc`; an unreadable table stops it) and the attempt lock is free,
   that `t1`, `opt`, `src` and `t1-launch` are each present, a real directory, no symlink and no
   mount point, on the device of `/srv/kinet-data/renaissance/stg04-3d`, and that `attempt-1` is
   absent. It then makes `attempt-1` (checked on the same device) and renames each directory
   into it with `os.rename`, which on one filesystem is a rename and never a copy (across devices
   it fails), into a path checked absent just before. Each completed rename is recorded at once
   in `archive-attempt-1.json` beside them, outside the moved directories, with the time. Any
   unexpected state or failed rename stops it with the record as it stands; nothing is retried
   or undone, and a second try under the same name is refused. Free space on the root is
   recorded after, and the next steps' preflights measure it again on the actual paths. Tests:
   a full archive, each refusal before any change (another runner, an unreadable process table,
   a held lock, an existing destination, a symlinked directory), a rename failing part-way with
   the completed ones recorded and the rest left in place, and a second try refused.
3. *What comes back.* Request 6 now names every file that may return, including the limited
   launch records the first attempt also returned: the `df -B1` readings before and after, the
   process-table check, each step's output transcript and exit status, the MPI witness logs and
   the archive record.

### Second revision of the archive step, for Dots' 23:18 UTC review of a1e689f

1. *One stable lock.* Every executing step (`camb`, `build`, `stageA`, `stageB`) and the archive
   step now first take `/srv/kinet-data/renaissance/stg04-3d/t1-steps.lock`
   (`run.take_steps_lock`), exclusively and without waiting, before they write anything, and
   hold it to the end. It lies under the root, outside `t1`, `opt`, `src` and `t1-launch`, so no
   move takes it away. A second invocation of either kind stops at once, having written nothing.
   Executing steps still take the earlier `t1/attempt.lock` after it, for the first attempt's
   form. The archive step also takes that old lock, holds it through every rename instead of
   releasing it at once, and stops if it is held.
2. *No start after an unfinished archive.* Before anything else, an executing step looks for
   `archive-attempt-<n>.json` records under the root and stops if one did not complete, so a
   partly failed move cannot be taken for a fresh root; it waits for Peter.
3. *The process check.* A process counts as a T1 runner only when its own argv has `-m
   experiments.stg04_3d.t1.run` (`run.is_t1_runner`), not when it is a shell whose command
   string contains that text, such as the shell that started the archive step itself. An
   unreadable process table still stops the archive.
4. *Tests (`StableLock`, `RunnerMatch` in `t1/test_launch.py`):* with the stable lock held,
   neither the archive step nor an executing step enters, and nothing new is written under the
   root; an unfinished archive record stops every step and a completed one does not; a held old
   lock stops the archive with `t1` left in place; the old lock stays held while each directory
   is renamed; the runner itself matches and its parent shell, a tmux session name and an empty
   argv do not.

## 40. T1's second attempt (2026-12-23) and the fixes for a third

**What happened.** Peter started the second attempt from the 01:10 UTC note. `archive` moved the
first attempt's four directories into `attempt-1/` (complete, four moves, 37,699,502,080 bytes free
after), `plan` printed the commands, `camb` built CAMB again (`camb_built`, the venv unchanged,
`camblib.so` as in attempt 1), and `build` ran from 01:13:48 to 01:27:40 UTC: the three sources
verified, Grackle built and installed, all three Enzo builds compiled (229, 276 and 245 s) with
their caches naming T1's own Grackle, the nonfinite witness passed, MUSIC compiled (42 s), and the
MPI witness launched two ranks in 0.09 s. It stopped at `onezone configure` (exit 1,
`build_failed`). Stages A and B did not run. The records came back on `local/stg04-3d-t1-attempt2`
(`5e99d80`, merged here); all files match their `SHA256SUMS` (`60ce47f6…`, as the reply says).

**The faults, all four confirmed here.**
1. *Grackle's CMake package on CMake 4.* Grackle 3.4.0's installed `GrackleConfig.cmake:85` calls
   `cmake_minimum_required(VERSION 3.3)`; CMake 4.2.3 refuses anything below 3.5. The one-zone
   driver used that package (Enzo does not).
2. *The runner looked for Enzo in the build tree.* Enzo's `CMakeLists.txt:15` sets
   `CMAKE_RUNTIME_OUTPUT_DIRECTORY` to `${CMAKE_SOURCE_DIR}/bin`, so the binaries are in
   `opt/src/enzo-<build>/bin/enzo`; `run.enzo_binary` named `opt/build/enzo-<build>/src/enzo/enzo`
   and the build record listed all three as missing. That would have stopped the build even past
   fault 1.
3. *The next likely fault in the same package.* Grackle's installed static-target file puts
   `toolchain::m` in `Grackle::Grackle`'s link interface; the target exists only inside Grackle's
   own build, and CMake 4 rejects an undefined `::` name there. Not tested on yixin; it is avoided
   by fix 1 below, whatever its outcome.
4. *The archive step's fixed launch directory.* It moved `t1-launch` by name; the second attempt
   kept its outputs in `t1-launch-attempt2`, so archiving it would stop as written.
All four are faults in my code or in how it used Grackle; none is in the scientific design.

**The fixes.**
1. and 3. The one-zone driver no longer uses Grackle's CMake package. Its `CMakeLists.txt`
   (`t1/onezone/`) takes `GRACKLE_ROOT` (the same value as Enzo's), finds `libgrackle.a` and
   `grackle.h` there and nowhere else (`NO_DEFAULT_PATH`, `REQUIRED`), enables Fortran, and links
   the static library, HDF5's C library, the Fortran compiler's own implicit link libraries
   (`gfortran`, `quadmath`, `gcc`) and `m`, the dependencies Grackle's package names for itself.
   Checked here with CMake 4.2.3 (from PyPI, in a scratch venv on this machine), gfortran and
   HDF5, against a stand-in prefix holding an empty `libgrackle.a` and `grackle.h`: the configure
   passes, the cache names only the stand-in, a missing `GRACKLE_ROOT` stops it, and the link line
   is `libgrackle.a`, then HDF5, then `-lgfortran -lquadmath -lm`. That shows the configure and
   the link order, not that it links against the real Grackle; the build on yixin shows that.
   `Grackle_DIR` is dropped from every command (Enzo's module ignored it).
2. `run.enzo_binary` is `opt/src/enzo-<build>/bin/enzo`, where the three binaries of the second
   attempt are (their SHA-256 sums are in its reply). Everything that hashes or runs Enzo goes
   through it.
4. The archive step takes `--launch-dir` (a `t1-launch` or `t1-launch-<name>` directory, which
   must exist and passes the same checks), moves it with `t1`, `opt` and `src`, and records which
   directories it moved. The third attempt keeps its own outputs in a new `t1-launch-attempt3`,
   which the archive leaves in place.
5. *The one-zone driver first, as the yixin session suggested.* The build now configures and
   builds the one-zone driver right after Grackle installs, before the three Enzo builds, so a
   fault in linking T1's Grackle shows within minutes. A separate request just for the driver
   would cost Peter another approval round and save at most the Enzo builds' 15 minutes; the
   reordering gives the same early stop inside the one attempt.
Tests: `ArchiveLaunchDir` in `t1/test_launch.py` (the named launch directory moved and the current
one left, a missing or bad name refused before any change, the Enzo binary path, the one-zone
build's place and option); `params/test_params.py` (no `Grackle_DIR`).

## 41. T1's third attempt (2026-12-23), a local rehearsal, and the fixes for a fourth

**What happened.** Peter started the third attempt from the 01:52 UTC note. `archive` (four
moves), `plan`, `camb` (`camb_built`) and `build` (`built`, 01:56:57 to 02:06:42 UTC) passed:
for the first time the whole build worked, the one-zone driver included. `stageA` ran from
02:06:51 and the six-hour cap stopped it at 07:54:53 UTC (exit 1, `cap_reached`), in the fifth of
about 39 Enzo runs; no gate was judged and `stageB` did not run. The yixin session's launcher
once refused `build` because its own check matched itself; nothing had started, it corrected
the check and started `build` once (its reply says so). The records came back on
`local/stg04-3d-t1-attempt3` (`70a967c`); all 64 files match their `SHA256SUMS` (`b6ce81df…`,
as the reply says).

**The yixin session's three findings, all confirmed here.**
1. *The collapse runs stall in Grackle's solver.* From cycle 24 Grackle's `solve_rate_cool_g.F`
   used all 10,000 subcycles on rows of cells (`MULTI_COOL iter > 10000`, 500,000 to 870,000
   times a run) and each root step took about an hour. The shipped collapse example's units put
   the finest cell (16 root cells, 8 levels) at 50 AU, so the floor first acts near
   n ~ 1e13 cm^-3, where three-body H2 formation makes the network stiff. The main run's finest
   cell is 1 Mpc/h / 256 / 2^8 comoving, about 0.75 pc proper at z = 28, so its floor acts at
   densities some 1e7 times lower. The unpatched build stalls alike.
2. *The runs stop too early to count.* `StopCPUTime = 2400` ended them at cycles 27 to 29 of
   600; a CPU-time stop is not the intended end, so every test on them would have failed.
3. *Repeat runs differ.* Two runs of one binary on 8 ranks differed by 1e-3 at cycle 10.

**A local rehearsal.** Rather than send a fourth attempt on reasoning alone, I built Grackle
3.4.0 and the three Enzo builds here (this cloud machine: 4 cores, Open MPI 4.1.6, HDF5 1.10,
GCC and gfortran; the same pinned sources and patches) and ran stage A's Enzo runs through the
runner's own `stages.run_one` and `stages.judge_stage_a`, with the cap, space and process
handling replaced by plain stand-ins and 8 ranks sharing the 4 cores. `ic_64` (MUSIC and CAMB)
was left out. The rehearsal found six more faults, none of which T1 had reached on yixin; each is
fixed below and was rerun here.

**The fixes.**
1. *Ordered receives (finding 3).* Enzo's `CommunicationReceiveHandler.C` handles receives as
   they complete (`MPI_Waitsome`), and several handlers add into shared cells: particle and
   baryon mass deposits, overlapping mass fields and flux corrections. Here 1-rank and 2-rank
   collapse runs repeated exactly, and 4-rank runs differed by 1e-4 to 1e-2 by cycle 5 to 20, as
   on yixin. `enzo-patch/stg04-ordered-receives.diff` waits for every posted receive
   (`MPI_Waitall`) and then handles them in posted order, a six-line change applied first in
   all three builds, so each comparison has it on both sides. With it, two 4-rank and two
   8-rank runs each repeated exactly, 1-rank runs were unchanged, and the run time was the same.
2. *Collapse units (finding 1).* Density down by S = 1e7 and length and time up by sqrt(S)
   (`problems.COLLAPSE_SCALE`) put the finest cell at 0.77 pc, as in the main run, and leave
   rho L^2 and rho t^2 unchanged, so the Jeans length in cells and G in code units are the same
   and the gravity and hydrodynamics are identical in code units; only the chemistry and
   cooling see densities 1e7 lower. The floor first acts at code time 5.158, in cycle 34, on the
   finest level, and no run logged a `MULTI_COOL` failure.
3. *The intended end (finding 2).* `StopCycle = 40` is the collapse runs' intended end, with a
   dump every 5 cycles, so floor test 1 has the dumps at 35 and 40 after its first events;
   `StopCPUTime = 3600` stays only as a backstop, and a run it stops still fails.
4. *Sheared-flow runs (rehearsal).* Every ProblemType 8 run stopped at its first write:
   `KHInitialize.C` labels only the five fields it sets, so with `DualEnergyFormalism = 1` the
   gas-energy field had no name (`H5Dcreate` with a NULL name). These flows are adiabatic and
   smooth, and `_kh` now sets `DualEnergyFormalism = 0`.
5. *Placed tracers on several ranks (rehearsal).* `T1PlaceTracers` (diagnostic build) raised the
   placed tile's particle count only on its owner, and Enzo sizes a particle transfer's receive
   buffer from the receiving rank's copy of that count, so the first write on 2 or more ranks
   stopped on `MPI_ERR_TRUNCATE` in `CommunicationCombineGrids`. The count now goes up on every
   rank (`Grid_T1Leaf.C`, `FloorHistoryLeaves.C`).
6. *Floor test 1's judge (rehearsal).* The rescaled floor run logs 125,788 floor events with
   49.8 million tracer entries (1.4 GB). `evaluate.read_floor_events` kept every split line and
   a Python set per event and ran out of memory (13.5 GB); it now reads line by line and keeps
   each event's tracers as one int64 array, and `exposed_flagged_after` checks by dump interval
   (the union of the tracers first followed by each dump must be flagged in it and in every later
   dump), with a test that it gives the event-by-event verdicts and counts.
7. *Ghost-only floor events (rehearsal).* 42,043 of those events act only in ghost zones
   (`n_active = 0`, no active mass), which Enzo's hydro solve covers and the next exchange
   overwrites; the judge refused the whole series for them. `evaluate.valid_events` now asks for
   at least one event on active cells and every other event valid or ghost-only, in floor test 1
   and in stage B's pulse evidence; the pulse window starts at the first event on active cells.
8. *Floor_Colour near 1e-35 (rehearsal).* The sweeps keep Floor_Colour >= 0, not at the tiny
   colour minimum, so diffusion carried it down to about 1e-35, where `interp3d.F`'s limiter
   (its 1e-35 regularization) failed and Enzo stopped with an interpolation error in the refining
   sheared-flow runs. The floor patch now sets phi below 1e-20 to 0 on every grid at the start of
   each hydro step (`grid::FloorHistoryFlush`); zeros stay zero and the mass removed is below 1e-20
   of the gas in each cell. The main run's builds carry this change, since the same decay would
   reach it.
9. *The removed-child seam case (rehearsal).* Method 12 sets the flagged count only below its
   minimum level, so when the region was released Enzo stopped with "No valid CellFlaggingMethod
   specified"; HS-21 now uses `CellFlaggingMethod = 12 0` (method 0 flags nothing).

**Rehearsed so far, with every fix above** (8 ranks on 4 cores here; yixin has 8 cores).
| Run | Wall time | End reached | Grackle failures |
|---|---|---|---|
| `floor_acts` diag | 513 s | cycle 40 | 0 |
| `no_floor_control` patched | 988 s | cycle 40 | 0 |
| `unchanged_hydro` patched / unpatched | 445 s / 500 s | cycle 40 | 0 |
| `diag_equivalence` patched / diag | 502 s / 439 s | cycle 40 | 0 |
| `diag_equivalence_kh` patched / diag | 23 s / 28 s | t = 3 | 0 |
| `two_rank_clamp` 1 and 2 ranks, `mixing_leakage` | 5 to 29 s | yes | 0 |

Floor test 1's judge passes on the rehearsed run (125,788 events, 4,535 tracers reached, all
flagged afterwards, 140,541 checks). `unchanged_hydro` patched and unpatched are identical in
every compared field at every dump through cycle 40 on 8 ranks. In an earlier pass, with fixes 4
and 5 but before 8 and 9, the pancake, the periodic flow, the tracer restart (both halves and the
resumed leg), the streaming decay, the static and moving tracer leaf cases, the dump-model cases,
the CPU-time split and its reload, the ghost-source case and the right-face case all exited 0, in
1 to 50 s each. Stage A's full judge has not yet been run over a complete set: on that pass it was
still reading dumps after an hour, which itself needs a look before the time budget is set.

**Floor tests 4 to 7 cannot pass as designed (rehearsal, not fixed).** They run the sheared flow
with phi = 1 on the inner stream and ask, on every leaf cell of every dump, 0 <= phi <= 1 and the
leaf sum of rho phi dV kept to 1e-12, and for test 6 the same phi and flags on 1 and 8 ranks.
Measured here:
- *phi above 1.* Enzo's colour advection lets phi = Floor_Colour / rho exceed 1: by up to 1.3% on
  a quarter of a million cells with the 2:1 density jump, and by 0.04% to 0.4% with equal
  densities. phi stays >= 0 everywhere.
- *Mass drift once refining.* With three levels the gas mass itself drifts by up to 6e-7 and
  phi's by 1e-6; with two levels both hold to 1e-16 until t = 1.25 and then drift by 1e-10. The
  phi drift follows the gas's, so it is Enzo's AMR, not the patch.
- *Refinement.* By slope (method 1, tests 5 to 7) the whole box is at level 2 from the start,
  so nothing refines or derefines and one run takes about 40 minutes here; by shear at the
  default threshold nothing refines with equal densities; at 0.1, with two levels, the layer
  refines and derefines and test 5's derefinement check passes (120 s).
- *1 and 8 ranks.* With dynamic refinement the hierarchies differ from cycle 0 (76,800 and
  33,792 leaf cells), so test 6's leaf-by-leaf comparison cannot hold.
- *A further fault.* On 1 rank, `FloorHistoryDecideAtLeaves` stopped at t = 1.01 on a tracer at
  x = 1.0011 on a level-1 grid ("has no root grid"); not yet traced.
These need a design decision (which properties the tests hold Enzo to, and how), which goes to
Dots before any code changes.

**State.** Code and patches as above, uncommitted parts committed with these notes; the
rehearsal's runs stay on this machine. Nothing has run on yixin since the third attempt.

## 42. Dots' 20:32 UTC review: corrections, controls for floor tests 4 to 7, and stage B's outputs

Peter, 2026-12-24 03:27 UTC: "Keep rehearsing" — on this machine until every test passes, nothing
on yixin, and any change to what floor tests 4 to 7 accept comes back to him before attempt 4.

**Corrections from the review (all built and run here).**
1. *Ordered receives, fail closed.* `MPI_Waitall` runs once per call, when nothing has been
   handled; its return is checked, `MPI_ERR_IN_STATUS` lists each failed request, and either
   stops the run with no failed receive handled. A pass that handles nothing while receives are
   left lists them (index, type, dependency) and stops. The control build is called
   ordered-only. Waiting for all cannot wait on a send a handler would post: the handler sets
   `CommunicationDirection = COMMUNICATION_RECEIVE` for all its processing (line 51; back to
   SEND_RECEIVE only at line 349, after the loop) and posts no send, and in each of the 16
   files that call it, the call follows a post-receive pass and a send pass (read at 7409c9a).
   Collapse, sheared-flow, refinement and particle-transfer runs on 2, 4 and 8 ranks here all
   finished.
2. *KH comparison.* `diag_equivalence_kh` compares the five fields the sheared flow writes
   (no GasEnergy with dual energy off); `compare_fields` fails a grid that lacks a required
   field rather than skipping it.
3. *Flush.* `grid::FloorHistoryFlush` stops the run on density that is not finite or not
   positive and on colour that is not finite; it flushes only 0 < Floor_Colour < 1e-20 rho.
   Negative colour is left to the sweeps' measured zero bound. The diagnostic build writes the
   flushed mass on active uncovered cells as `T1FlushRemoved`, the ninth total, and
   `conservation` reports the residual (M_phi - clip + flush)/M_phi(0) - 1 with both terms.
4. *Floor event judge, streaming.* `floor_event_summary` reads each rank's log once with
   context-managed files and keeps no event: counts (valid, zero-active, invalid, unmarked)
   with bounded examples, CHECK coverage, finite positive dx, finite strictly advancing dump
   times, and a first-exposure map (tracer id -> first exposure time). `floor_acts_from_summary`
   gives the same verdicts and counts as the event-list judge on 60 random logs (test
   `SummaryMatchesEvents`). On the rehearsal's real 8-rank log: read 15 s (9 dumps), scan 22 s,
   judge < 1 s, peak memory 651 MB; verdict pass, 57,116 events (10,780 zero-active), 3,951
   tracers reached. The earlier list-keeping judge ran out of memory at 13.5 GB.
5. *Zero-active events.* Renamed from ghost-only: `T1DiagCountsIndex` counts active uncovered
   cells, so these events have no leaf-active cell, which is not proof of ghost-only. Their
   marking is still checked. Stage B also requires valid finite marking on every in-window
   event, separately from the tracer and marked-mass verdicts.
6. *The tracer at x = 1.0011 on one rank.* With one root grid Enzo never wraps particles
   (`CommunicationTransferParticles` returns at once when there is one grid), so on one rank a
   tracer's stored x passes 2 in a unit box (KHBulkVelocity 0.5). `FloorHistoryWrap` wrapped by
   one period; it now wraps by whole periods (math.h added), so the leaf search finds the root
   grid. Non-finite positions still find no leaf and stop the run. `FloorHistoryInitialize`
   refuses a domain that is not periodic in every dimension. Rerun on one rank to t = 2 in
   288 s (+x) and 295 s (-x, KHBulkVelocity -0.5): the tracer ID set is the same in every dump,
   about 2,000 tracers cross the box edge between dumps (in +x in one run, -x in the other),
   and no flag is lost. The 8-rank runs wrap in the transfer, so stored positions differ by
   whole periods between 1 and 8 ranks; any position comparison across rank counts must wrap.
7. *Stage A judging, one leg at a time.* `judge_stage_a` drops each leg's or pair's samples once
   judged, reads `unchanged_hydro`'s patched leg once for the write check and the comparison,
   and passes each judged part to the record as an incomplete checkpoint (`rec["judging"]`,
   never read by the gates) with per-leg read time, samples, bytes held and peak memory, and
   per-judge wall time. A cap stop while reading raises out of the judge (test
   `JudgingCheckpoints`), so the record keeps the checkpoint and has no `judged` or `gates`.

Patch digests: ordered receives 50a21df9…, floor ad7303ed…, diagnostics 367faadc…; proposed bounded flux 65022315…, single-grid wrap 848b84f1…. The three
local builds match fresh applies of the repository's patch files.
8. *Stage B outputs.* From floor test 1's rehearsal log the pulse window is [5.15824, 5.15890),
   width 6.62e-4 (three median finest-level event gaps). With dtDataDump = width from t = 0, a
   pulse leg writes 7,797 outputs, about 104 GB at the largest floor test 1 dump (13.4 MB).
   Stage B now writes by cycle before the pulse (CycleSkipDataDump = 5, as floor test 1) and
   by time from the pulse's end: `TimeLastDataDump` is set so the first timed output is the
   first step at or after t1 (Enzo's `CheckForOutput`, `Time >= TimeLastDataDump +
   dtDataDump`; `pulse_first_output_base` chooses the base exactly in floating point), then
   one each width to StopTime t0 + 6 width: at most 6 timed outputs, plus about 8 by cycle.
   This is a sampling change for Dots' review; the judge's sample contract is unchanged.
9. *The tracer reader.* `collect.particles` read tracers through yt's `all_data()`, which
   leaves out particles stored outside the domain. On one rank (no wrap) 1,552 of 12,288
   tracers were missing at t = 2 in a sheared run. It now reads each grid's own particle
   records and wraps positions by whole periods on periodic axes (`wrap_periodic`; test
   `WrapPeriodic`); with it every tracer ID is present on 1 and 8 ranks.

**Controls for floor tests 4 to 7 (Dots' order: controls first).** The sheared flow of floor
test 4 (32 × 24 × 16 root, box 1 × 0.75 × 0.5, inner stream y in [0.25, 0.75] with phi = 1,
KHVelocityJump 1, t = 0 to 2, 8 ranks, diagnostic build), measured on native leaves at every
dump. "Over" is the largest Σ m max(phi - 1, 0) / M_phi(0) over the dumps; drifts are the
largest |M/M(0) - 1|.

| Case | Hierarchy | max phi | over | gas drift | M_phi drift | wall |
|---|---|---|---|---|---|---|
| phi = 1 everywhere, 2:1 density | fixed root grid | 1 exactly | 5e-16 | 2e-16 | 2e-16 | 21 s |
| inner stream, equal density | fixed | < 1.0005 | 2.3e-5 | 2e-16 | 2e-16 | 21 s |
| inner stream, 2:1 density | fixed | 1.02 | 3.3e-4 | 2e-16 | 2e-16 | 21 s |
| phi = 1 everywhere, 2:1 | shear 0.1, 3 levels | 1 exactly | 7e-16 | 2.7e-6 | 2.7e-6 | 765 s |
| inner stream, 2:1 | shear 0.1, 3 levels | 1.02 | 9.4e-5 | 2.7e-6 | 6.7e-6 | 668 s |

- On a fixed grid the floor scalar is conserved to round-off and the uniform case stays exactly
  1. The overshoot is the transport: `inteuler.F` reconstructs Floor_Colour and density
  separately, and `flux_twoshock.F` takes the colour flux as `dt*ub*colb` (face velocity times
  colour face state) while the mass flux uses the solved density, so their ratio is not a
  convex combination of neighbouring phi.
- With refinement the gas mass itself drifts by 2.7e-6. The ordered-only build (no floor
  patch) gives the same hydro fields bit for bit at every dump and the same root-level mass
  series, so this drift is Enzo's own, not the patch's. The refined case's 3 levels hold
  126,976 leaves at t = 0 and 82,176 at t = 2 (localized: the root alone is 12,288).

**A bounded transport (proposed, `enzo-patch/proposed/stg04-floor-bounded-flux.diff`, off
unless `FloorHistoryBoundedColour = 1`).** After the Riemann solver in each sweep, the floor
scalar's flux is replaced by the mass flux times an upwind face value of phi with a monotonized
central slope and a (1 - nu) time-centring factor (`FloorHistoryBoundedFlux` in
Grid_FloorHistory.C; Larrouturou 1991's consistent mass-fraction flux). No hydro flux changes.
Built here as a trial and run on the same cases:

| Case | max phi | over | M_phi drift | hydro vs native |
|---|---|---|---|---|
| inner stream, equal density, fixed | 1 | 0 | 2e-16 | bit for bit |
| inner stream, 2:1, fixed | 1 | 0 | 2e-16 | bit for bit |
| inner stream, 2:1, 3 levels | 1.0033 | 6.7e-6 | 7.3e-6 (gas 2.7e-6) | bit for bit |

Mixing, as the leaf mass fraction with 1e-3 < phi < 0.999, at t = 0.5 / 1 / 2 (2:1, fixed):
native 0.128 / 0.223 / 0.438, minmod slope 0.179 / 0.262 / 0.565, monotonized central
0.102 / 0.144 / 0.372; the phi_c-grid leakage per crossing moves the same way (native 0.050 to
0.064 at t = 2, monotonized central 0.045 to 0.047). So the proposed limiter mixes less than
Enzo's own scheme, and the minmod trial was dropped. A Python replica of the one-dimensional
update (`t1/test_bounded_flux.py`) stays within [0, 1] and conserves the scalar on 6,000 random
states whenever no cell sends out more than 0.9 of its mass in a sweep; it is not bounded when
cells send out more than their mass, which the hydro step's own positivity already excludes.

With refinement the overshoot is 1.0033 at most (0.33%), 6.7e-6 of the scalar's mass, against
1.02 and 9.4e-5 natively. What is left comes from prolongation: `Grid_InterpolateFieldValues.C`
interpolates Floor_Colour as its own density field (it is not a field `MakeFieldConservative`
converts), independently of the density, for new fine cells and for fine ghost zones. Options:
(a) a conservative, bounded prolongation of phi for the floor scalar (child phi from a limited
slope about the parent's density-weighted centroid, so Σ rho_k phi_k V_k = rho_P phi_P V_P and
each phi_k lies in the neighbours' range); (b) interpolate phi and multiply by the interpolated
density (bounded, not conservative at prolongation); (c) keep native prolongation and gate test
4 on the fixed-grid and the refined cases separately. Not built; this is the design question.

**Rank test on a fixed refined region (Dots' test 6 design).** `CellFlaggingMethod = 12 0`,
MustRefineRegion y in [0.125, 0.375] at level 1, bounded flux on, 2:1 density, t = 0 to 2:
- 8 ranks twice: every field, phi, tracer ID, flag and position the same bit for bit.
- 1 and 8 ranks with Enzo's default `NumberOfBufferZones = 1`: the hierarchies differ after
  the first rebuild (48,128 and 44,544 leaves; the buffer rows are not flagged across root
  tiles). With `NumberOfBufferZones = 0`: the same 40,960 leaf cells at every dump; Density,
  TotalEnergy and velocities agree to 3e-13, phi to 4e-12 (relative) at t = 2.
- Tracers on 1 rank: with one root grid Enzo never wraps particles (item 6), and a tracer
  outside the domain is moved with velocities read outside its grid: at t = 1, 1,552 tracers
  were outside on 1 rank and their positions differed from 8 ranks' by up to 0.025 (the rest by
  2.4e-5). Proposed `enzo-patch/proposed/stg04-single-grid-wrap.diff` removes the one-grid
  early return in `CommunicationTransferParticles`, so the general path wraps them. Trial
  here: flags agree for every tracer on 1 and 8 ranks at every dump (400 differed at t = 2
  without it), and positions agree to 5e-6 at t = 0.25, growing to 4.7e-4 at t = 2 in the
  sheared flow, against fields at 1e-13; the remaining difference is decomposition-dependent
  tracer motion, not yet traced.

Not yet done: the restart across a refinement change (a timed MustRefineRegion, as HS-21, is
the planned witness), floor test 5's localized refine/derefine with a three-level junction,
and the full stage A and B rehearsal.

**Proposal for floor tests 4 to 7 (for Dots, then Peter; nothing changed in the tests).**
- Test 4 on the fixed root grid with the bounded flux: phi in [0, 1] and the 1e-12 conservation
  hold as written (measured 0 overshoot and 2e-16); the mixing estimate and phi_c freeze as now.
- Test 5 on localized refinement (shear 0.1, root plus two levels, as in the controls), with
  gas conservation, raw M_phi, M_phi/M_gas and M(1 - phi) series reported, and the bound on
  phi as Dots decides between prolongation options (a) to (c). Any tolerance here is new.
- Test 6 on the fixed refined region with `NumberOfBufferZones = 0` and the single-grid wrap:
  the same leaf cells and tracer IDs exactly, flags exactly, fields within a stated tolerance
  (measured 3e-13 at t = 2); the dynamic 1-versus-8 comparison kept separately as a report.
- Test 7 as a restart on 8 ranks of the same dynamic fixture across a timed refinement change,
  compared bit for bit with the uninterrupted run (8-rank runs repeat bit for bit).

**State.** Committed and pushed with these notes; the trial builds and runs stay on this
machine (`/tmp/lopt/src/enzo-bdiag`, `/tmp/lruns`, `/tmp/ctl`). Nothing has run on yixin since
the third attempt.

**Addendum (after the 05:38 UTC request).**
- *Prolongation option (a), built as a trial.* `FloorHistoryBoundedProlong` (now in
  `enzo-patch/proposed/stg04-floor-bounded-flux.diff`, same switch) fills the floor scalar of
  new fine cells and fine ghost zones (`Grid_InterpolateFieldValues.C`,
  `Grid_InterpolateBoundaryFromParent.C`) as child density times phi_P plus a monotonized
  central slope about the density-weighted centre of the parent's children, the deviation
  scaled so each child's phi stays within the parent's and its face neighbours' phi;
  conservative wherever the density interpolation is. On the refined 2:1 case: max phi
  1 + 9.3e-6, over 1.7e-8 (flux alone: 1.0033 and 6.7e-6; native: 1.02 and 9.4e-5); hydro
  fields bit for bit with native at every dump; M_phi drift 6.4e-6 against the gas's 2.7e-6;
  1,561 s wall on a machine shared with the stage A rehearsal. The excursions left are not
  traced (flux correction of coarse cells is the likely source).
- *Restarts are not bit for bit in Enzo itself.* On the fixed root grid with the ordered-only
  build (no floor patch), a run resumed at t = 0.99999764 from a timed output of the first half
  differs from the unbroken run from its second step on (dt 1.523254e-3 against 1.523252e-3 at
  cycle 658): density by 2.8e-5 at t = 1.25 and 1.0e-4 at t = 2; the floor build gives the
  same. T1's restart legs also resume from the half's last dump, written at StopTime after a
  step shortened to land on it, so the resumed run is one cycle off the unbroken one. Across a
  timed refinement change (refined region released at t = 1.1, resumed from t = 1): identical
  through the restart point; afterwards fields differ by up to 4e-4, while tracer IDs and flags
  match at every dump. So test 7 as written (identical phi) cannot pass, and my 05:38 UTC
  proposal of a bit-for-bit restart is withdrawn.

**After Dots' 05:41 and 06:22 UTC reviews (2026-12-24, 07:40 UTC).**
- *Bounded flux by field identity.* The three sweeps now find the floor scalar by its field type
  (`FieldType[colnum[nc]] == FloorColour`), not by `nfloorcol`, so it runs beside the
  diagnostic T1Colour. Two-colour witness (T1ColourOn = 1, 2:1 fixed grid, 8 ranks): Floor_Colour
  and every hydro field identical bit for bit to the one-colour bounded run at every dump;
  T1_Colour keeps Enzo's own transport.
- *Donor budget, fail closed.* Each sweep stops the run when a cell would send out more than its
  own mass, or on density not finite and positive, a non-finite floor scalar or a non-finite
  mass flux. Python replica tests: Dots' counterexample (density 1, phi 1, 0.2 in with phi 0,
  1.1 out) is refused; of 20,000 adversarial states (two-sided outflow, compensated inflow, a
  cell at 1e-6 of its neighbours, exact 0/1 states, both orientations) every one that passes
  the checks stays in [0, 1] and conserves the scalar, and more than 1,000 are refused. No
  native run here has triggered the check.
- *Prolongation guards.* Bounds are the neighbours' range intersected with [0, 1]; the parent's
  phi must lie inside it (to 1e-12), densities finite and positive, else the run stops; the
  boundary path runs it only when AccelerationHack is off; the parent-children mass closure is
  recorded: at most 3.4e-16 relative over the refined case. In the refined case this stop fired,
  correctly, where a parent's phi was already above 1.
- *Where phi first leaves [0, 1] with refinement.* Instrumented trial (`BOUND` lines after
  hydro, flux correction, new-grid fill, ghost fill and projection): the first excursion is
  in the coarse cells' flux correction, at t = 0.6468, grid 3 (dx = 1/64), phi - 1 = 1.0e-12,
  then about 1,050 more there; ghost fill and projection follow from parents already above 1.
  Taking phi flat (no slope) in fine ghost zones changed nothing (same cell, time and size),
  so the slope is not the cause; the likely cause is that fine boundary fluxes use parent states
  interpolated in time across the fine substeps, so the summed fine colour flux is not the
  coarse cell's own phi times the summed mass flux. With it, max phi 1 + 9e-6 and overshoot mass
  2.2e-8 of the scalar at t = 2 (refined 2:1 case; native 1.02 and 9.4e-5).
- *phi_c rule on the controls (`evaluate.phi_c_rule`, t_cross = 1, N = 2, budget 0.01 per
  crossing).* Native: ineligible (phi > 1). Bounded transport, fixed grid, per-crossing
  leakage over the grid 1e-4 .. 1e-2: 2:1 density 0.358 .. 0.286 (U0 = U_end = 0.1322); equal
  density 0.304 .. 0.238 (U 0.125); 2:1 at twice the resolution (64 × 48 × 32) 0.349 .. 0.277;
  2:1 with KHPerturbationAmplitude 1e-3 instead of 1e-2: 0.156 .. 0.138; with no perturbation:
  0 (no flow crosses the interface). So no grid value meets 1% on this fixture, and the
  leakage does not fall with resolution: it is the flow's own mixing of floored and unfloored
  gas, which the marker is meant to follow, not numerical smearing. HS-16 as written stops.
- *Restart.* Two reloads from one checkpoint of the unbroken run repeat bit for bit. A reload
  from the first dump (cycle 0) matches the unbroken run bit for bit through 165 cycles,
  including a mid-run write. A reload from the dump at cycle 164 or 656 differs after one step
  in the last bit of about 40% of cells (TotalEnergy in 5,120 of 12,288), with the same time and
  dt to 17 digits and the same parameters. Writing all times with 17 digits (GOUTSYM .17g)
  changes nothing. So some state the dump does not hold enters the first step after a reload;
  not yet found.

### Restart: the cause (2026-12-24, 08:00 UTC)

The one-step difference after a restart (above) has two causes, both state that a plain dump
does not carry back.

1. `LevelCycleCount`. Enzo writes it to each dump's Metadata group but reads it back only on a
   checkpoint restart (`Group_ReadAllData.C`, inside `if (CheckpointRestart == TRUE)`). On any
   other restart it stays at zero. `SolvePPM_DE` picks the sweep order as
   `CycleNumber % GridRank` from it, so a restart at cycle 164 or 656 (both 2 mod 3) sweeps in
   another order than the unbroken run. A restart from cycle 0 agrees because the counter is
   zero there anyway. This is why reloads from the same dump repeat each other bitwise and
   still differ from the unbroken run.
2. Text precision. `GOUTSYM ".14g"` writes the hierarchy and parameter times with 14
   significant digits. The r7 dump time 0.49999756822120112 comes back as 0.4999975682212.

Runs on Duet's machine (bdiag build, `enzo-patch/proposed/stg04-restart-state.diff`):

| Case | Counter read | 17 digits | Restart vs unbroken |
|---|---|---|---|
| 1 rank, one grid, from cycle 164 | no | yes | 160 / 5,424 / 4,896 cells differ (density / energy / x-velocity) |
| same | yes | yes | bitwise |
| 8 ranks, no refinement, from cycle 164 | yes | yes | bitwise |
| 8 ranks, refinement, from DD0002 written with 14 digits | yes | no | differs from DD0003 on |
| 8 ranks, refinement, from cycle 328 (not a timed dump) | yes | yes | bitwise for two cycles |
| 8 ranks, refinement, from DD0002 written with 17 digits | yes | yes | bitwise, every field and tracer, DD0003 to DD0009 |

Turning tracers off did not change the 1-rank result, so particles are not part of it. The
patch applies in the chain ordered receives, periodic wrap, floor, diagnostics, bounded flux,
restart. It is proposed only; T1's builds do not apply it.

### Draft for Peter's choice: a transport test in place of floor test 4's gate (not approved)

Dots' 07:47 UTC review recommends this ("B"). It changes what floor test 4 accepts, so nothing
here is built or used until Peter approves it and its numbers. The KH test 4 stays, with its
full leakage table, as a stress test that no longer gates.

- **Fixture.** Floor off. Uniform pressure and a uniform velocity with a nonzero component
  normal to two plane interfaces bounding a marked slab (phi = 1 inside, 0 outside), so the
  interfaces translate across cells. Variant: the slab at twice the outside density,
  pressure-balanced. Periodic box, the same top grid and refinement as test 4.
- **Placement.** Interface starts at fractional cell offsets 0.13, 0.37 and 0.71; interfaces
  normal to x, y and z in turn; two resolutions (test 4's, and twice it).
- **Crossing.** One crossing is the time for an interface to traverse the box along its
  normal at the set speed, fixed before any run.
- **Samples.** Every whole period (exact return) and non-integer phases, so that no sample
  lands only on aligned cells.
- **Baseline.** For each sample, the exact cell averages of the translated slab give the
  unflagged-origin mass that the rule would censor with no numerical error. Recorded
  separately: numerical censoring above that baseline, marked mass the numerical field misses,
  tracer-against-label agreement, mass and phi bounds, and the trend with time and resolution.
  A baseline that itself exceeds the budget at some phase is reported, never subtracted away.
- **Budget.** The approved 1% per crossing, applied to the numerical excess over the baseline.
  Whether that excess qualifies phi_c for stage B is Peter's decision, with the exact numbers
  put to him before attempt 4.

A rule for censoring gas that truly mixes ("C") would be a separate scientific decision.

### After Dots' 07:47 UTC review (2026-12-24, 08:35 UTC)

**Tracers and rank count.** With the periodic wrap built (trial `enzo-wrap`: ordered receives,
wrap, floor, diagnostics, restart), the static-region KH control gives, against 8 ranks:

| Pair | Fields (max relative) | Tracer flags differing | Tracer positions (max) |
|---|---|---|---|
| 1 vs 8 ranks, unpatched wrap (r6z) | 2.8e-13 | 400 | 0.25 (unwrapped period) |
| 1 vs 8 ranks, wrap | 2.8e-13 | 0 | 4.7e-4 at t = 2 (5.0e-6 at 0.25) |
| 1 vs 2 ranks, wrap | bitwise | 0 | 2.3e-5 |
| 8-rank restart from DD0004, wrap | bitwise to DD0009 | 0 | bitwise |

With bitwise-equal fields the 1-rank and 2-rank tracers still part, all of them in the refined
band, which is one fine grid at 1 rank and four at 2 or 8. Enzo sets tracer velocities in
`UpdateParticlePositions`, after `SolveHydroEquations` has updated each grid's interior and
before `SetBoundaryConditions` refreshes its ghost zones, so the interpolation near a grid
edge mixes new interior values with old ghost values. Setting the velocities right after the
level's boundary conditions are set, before the hydro update (trial switch, then
`enzo-patch/proposed/stg04-tracer-velocity.diff`): 1 vs 2 ranks 1.1e-16 to 2.8e-16,
1 vs 8 ranks 5.6e-16 at t = 0.25 to 3.6e-14 at t = 2, flags equal throughout.

**Restart.** Cause and fix above (step counter, 17 digits).

**Fail-closed changes.** Proposed wrap: non-finite positions and a bad domain width stop the
run, and the caller checks the return. Proposed prolongation: every parent, face-neighbour and
child density is checked finite and positive and every scalar finite before any division; the
ratios and outputs are checked finite; the 1e-12 tolerance is a named constant, each use is
counted and the worst logged (PROLONG_TOL), and a parent inside the tolerance band gets no
slope. Unsupported cases (not 3D, or the acceleration field attached) stop the run instead of
falling back. Compiled (syntax check with the build's flags); not yet run.

**Repository checks.** An EVENT that lists one tracer twice is refused (the same tracer in two
events is allowed). Checkpoints carry `metadata_inventory` (path, size and mtime, called what
it is), with `complete` and `errors` naming any listing or file that could not be read. The
tracer reader compares yt's particle types and indices with the grid's own HDF5 integers,
refuses a dump whose grids record particles but which has no particle fields, and refuses a
tracer outside the domain on a closed axis.

### After Dots' 08:38 UTC review (2026-12-24, 09:10 UTC)

**Tracer velocity, per substep.** The 08:36 version sampled once before the substep loop
(Dots: wrong for refined levels with several substeps, and it moved the sample ahead of the
velocity kick). Reworked: the call stays where Enzo had it (after the first half kick, just
before the push, on every substep) and reads `OldBaryonField`, which `EvolveLevel` copies with
its ghost zones just before each substep's hydro update; a missing copy stops the run. Trial
switch in the wrap build, KH static-region control: 1 vs 2 ranks 0 to 3.3e-16 with bitwise
fields, 1 vs 8 ranks 4.0e-14 at t = 2, flags equal. Uniform translation (v = 1 along x, the
same refined region, 2 ranks): displacement error 2.8e-13 on the root grid and 1.0e-13 in the
refined band at t = 2, the same as Enzo's own order and as the gas velocity's own departure
from 1 (2.3e-13); no movement across the flow beyond 5e-16. A time-dependent flow, gravity,
comoving and mid-step checkpoint cases are not done.

**Restart.** A restart now stops if the dump has no Metadata group, no `LevelCycleCount`, an
attribute that is not `MAX_DEPTH_OF_HIERARCHY` integers, a failed read or a negative count; it
closes only a valid handle; checkpoint-only reads are unchanged. Syntax-checked; the
bitwise results above were with the earlier version.

**Wrap and prolongation.** Wrap checks the width is finite, takes a wrapped position back to L
only within 4 machine epsilons of the larger edge, and otherwise stops if the result is not
finite and in [L, R). Prolongation requires the fine block to be exactly the parent block
times the refinement, and logs every tolerance use with rank, excess phi and excess scalar
mass.

### After Dots' 09:14 UTC review (2026-12-24, 09:21 UTC)

Trial build `enzo-wrap` is now exactly ordered receives, wrap, floor, diagnostics, restart and
tracer-velocity as proposed, plus one switch (`STG04_TRACER_OLDVEL`) that turns the new
sampling on; checked file by file against a fresh apply.

- **Tracer sampling checks.** With old-field sampling: PPM only; `OldTime == Time` (this
  substep's copy); velocity fields contiguous; cubic cells; every tracer's two-cell stencil
  inside the stored array, unclamped; the interpolation's return checked; every sampled
  velocity finite; a grid with particles and no gas fields stops the run. None tripped: the
  8-rank KH static-region run is bitwise equal to the run before these checks.
- **Restart counters.** Exactly a rank-1 array of `MAX_DEPTH_OF_HIERARCHY` integers of
  `HDF5_INT`'s size and sign; type and space handles closed. Seven broken copies of a 1-rank
  dump (no Metadata group, no attribute, float64, 5 values, a negative count, int32, uint64)
  all stop the restart with their own message.
- **Matched restarts with the new sampling, 8 ranks.** KH static region from DD0004: every
  field and tracer bitwise equal to the unbroken run, DD0005 to DD0009. Dynamic refinement
  (r7) from DD0002: bitwise, DD0003 to DD0009.

Not done: a time-dependent analytic flow, gravity or comoving runs, a true mid-level
checkpoint (`CheckpointRestart`, which T1 does not use), and a compiled `SAB` build.

### After Dots' 09:23 UTC review (2026-12-24, 09:55 UTC)

The sampler now checks the velocity fields' indices before reading them, and its stencil check
uses `InterpolateTracerValues`' own arithmetic (`half = 0.50001`, `Dimension - half`,
single `fact`), so it refuses exactly the positions that the interpolation would clamp.

T1's own gravity and expanding-box problems with the integrated trial build (sampler on unless
marked):

| Run | Result |
|---|---|
| Pancake, 8 ranks, sampler on vs off | ran clean; tracer positions differ up to 9.3e-4 of the box by z = 3 (the time-centring change); flags equal |
| Pancake, 1 vs 8 ranks | ran clean; tracer positions 7.4e-6, flags equal; but the gas itself differs from z = 10 on (density 9e-5 to 7e-4 relative, x-velocity 1.6e-4 of its maximum), with identical initial conditions |
| Tracer restart, 8 ranks, reload of the unbroken run's own z = 5 output | bitwise equal at z = 3, every field and particle |
| Tracer restart from the shortened half (final redshift 5) | differs, because the half ends at z = 5 exactly and the unbroken run's z = 5 output falls at 4.9999996 |
| Collapse (floor test 1's setup), 8 ranks, 8 levels, sampler on vs off | ran clean to cycle 40; the gas differs, 4e-14 at the first dump growing to 1e-11, then the hierarchies part (66 vs 65 grids at the end) and the final times differ |

The collapse result means the tracers are not massless in Enzo:
`Grid_TracerParticleCreateParticles.C` gives each tracer a mass of 1e-10 ("BWO: particle
mass set to nonzero!"), and nothing excludes tracers when particle mass is deposited for
gravity. A change in tracer paths therefore changes the gas in a self-gravitating run, and the
collapse amplifies it until refinement decisions differ.

### Passive tracers trial (2026-12-24, 10:54 UTC)

Dots' 09:57 UTC review recommends that Peter approve excluding tracers from the physical mass
and source paths. `enzo-patch/proposed/stg04-tracer-passive.diff` does that for the two
deposit routines and the particle time-step limit, keeping the 1e-10 bookkeeping mass. Trial
(switch in the wrap build, floor test 1's collapse, 8 ranks, 8 levels, 40 cycles):

| Pair | Gas |
|---|---|
| New vs old tracer sampling, tracers passive | bitwise at all 8 dumps, same end time (t = 5.5664426379459755) |
| New vs old tracer sampling, Enzo's tracers | 4e-14 at the first dump, then the hierarchies part |
| Passive tracers vs no tracers | density 4e-13 to 7e-13 relative after one cycle on every grid, 2e-11 at the first dump, 5e-10 by the sixth; end time 5.5664 vs 5.5611 |

`Dark_Matter_Density` is written only on grids that hold particles, so it appears on different
grids when tracers sit elsewhere; its values agree where both runs write it.

So passive tracers make the gas independent of where the tracers go, but not yet the same as
with no tracers: some path that runs only when a grid holds particles still changes the gas
at 1e-12. Not found yet; candidates are the particle branches of the gravity preparation and
the acceleration routines.

### Passive tracers: the residual found (2026-12-24, 11:00 UTC)

The "no tracers" run in the trial above was not one: `TracerParticleOn = 0` stops tracers
moving but still creates them from the `TracerParticleCreation*` parameters, and they are
deposited. A run with those parameters removed has no particles at all (`q_none0`). Floor
test 1's collapse, 8 ranks, a dump every cycle to cycle 5, against it (density, max relative):

| Run | Cycle 1 | Cycle 5 | Times |
|---|---|---|---|
| Enzo's tracers | 7e-13 | 2e-11 | differ from cycle 2 |
| Tracer velocities out of the time step only | 7e-13 | 2e-11 | differ |
| Tracer mass out of the deposits only | bitwise | bitwise | equal |
| Both | bitwise | bitwise | equal |

So the mass filter alone makes tracers exactly passive here, and the time-step limit is not
involved in this run. A control that only switched on a temporary mass array without zeroing
tracers was bitwise equal to Enzo's own run, so the array itself changes nothing. The proposed
patch now filters by type alone, whatever `TracerParticleOn` says, and leaves the time step
as Enzo has it.

### Transport control, first results (2026-12-24, 13:25 UTC)

Peter chose the transport test (13:10 UTC) and weightless tracers (13:11 UTC). First runs, on
the wrap trial build with the transport start-up, tracer sampling and weightless tracers on,
floor off (no floor acts at these densities), 8 ranks, slab a quarter of the box along x,
offset 0.13 cells, velocity 1 along x, dumps every 0.05, three transits. Test 4's refinement
criterion (shear) never refines a uniform flow, so all runs stay on the root grid. At t = 0
the numerical phi equals the exact one in every cell; mass is conserved to 7e-16.

Over-censoring per crossing (exact unmarked mass in cells the numerical phi censors and the
exact phi keeps, over the unmarked total, over N); missed marked mass is 0 in every row:

| Case | N | c = 1e-4 | c = 1e-3 | c = 1e-2 | Exact baseline (not per crossing) |
|---|---|---|---|---|---|
| Equal density, 32 cells | 1 | 0.417 | 0.333 | 0.167 | 0.042 |
| Equal density, 32 cells | 3 | 0.167 | 0.125 | 0.083 | 0.042 |
| 2:1, 32 cells | 1 | 0.417 | 0.333 | 0.250 | 0.042 |
| 2:1, 32 cells | 3 | 0.167 | 0.125 | 0.097 | 0.042 |
| 2:1, 64 cells | 1 | 0.229 | 0.188 | 0.125 | 0.021 |
| 2:1, 64 cells | 3 | 0.097 | 0.076 | 0.056 | 0.021 |

So plain translation, with no physical mixing, already spreads the marker so that 6% to 42% of
the unmarked gas per crossing lies in cells at or above every grid value c, against the 1%
budget. It roughly halves when the resolution doubles, so it is numerical spreading of the
two interfaces, not mixing. Per crossing it falls with time only because the spread grows
more slowly than the elapsed crossings. Under the approved budget and grid of c, the transport
test fails as the swirl test does. y, z, other offsets, and Enzo's bounded-flux trial not yet
run.

### Transport control: bounded scheme and other cases (2026-12-24, 13:41 UTC)

One trial build, `enzo-trb`, with every proposed change applied as written and no trial
switches (ordered receives, wrap, floor, diagnostics with the transport start-up, bounded flux,
restart, tracer velocity, weightless tracers). With `FloorHistoryBoundedColour = 0` its 2:1 x
run is bitwise equal at t = 3 to the earlier switch-build run.

Over-censoring per crossing at c = 1e-4 / 1e-3 / 1e-2 (missed marked mass 0 throughout):

| Case | N = 1 (or 0.8) | N = 3 | Baseline |
|---|---|---|---|
| 2:1, x, 0.13, 32 cells, Enzo's scheme | 0.417 / 0.333 / 0.250 | 0.167 / 0.125 / 0.097 | 0.042 |
| same, bounded scheme | 0.500 / 0.375 / 0.292 | 0.194 / 0.153 / 0.139 | 0.042 |
| 2:1, x, 0.13, 64 cells, Enzo's scheme | 0.229 / 0.188 / 0.125 | 0.097 / 0.076 / 0.056 | 0.021 |
| same, bounded scheme | 0.250 / 0.229 / 0.167 | 0.118 / 0.097 / 0.083 | 0.021 |
| 2:1, x, offset 0.37 | 0.521 / 0.417 / 0.313 (N = 0.8) | 0.167 / 0.139 / 0.097 | 0.042 |
| 2:1, x, offset 0.71 | 0.521 / 0.417 / 0.313 (N = 0.8) | 0.181 / 0.139 / 0.097 | 0.042 |
| 2:1, y (24 cells), 0.13 | 0.694 / 0.556 / 0.347 (N = 0.8) | 0.222 / 0.167 / 0.130 | 0.056 |
| 2:1, z (16 cells), 0.13 | 0.938 / 0.729 / 0.521 (N = 0.8) | 0.306 / 0.306 / 0.167 | 0.083 |

The bounded scheme spreads more than Enzo's PPM colour transport (its MC slope is more
diffusive than PPM's contact steepening), at both resolutions. Every case is far above the 1%
budget; the fewer cells across the flow, the worse.

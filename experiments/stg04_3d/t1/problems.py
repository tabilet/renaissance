"""T1's test problems as complete Enzo parameter files (plan section 4, T1; run sheet t1.md
step 4). Each problem type, and every key's name, is from the pinned source (enzo-dev 7409c9a):

- CollapseTest, ProblemType 27 (CollapseTestInitialize.C; the shipped run/Hydro/Hydro-3D/
  CollapseTestNonCosmological example's units and sphere): floor tests 1 to 3, 8 and 9, and the
  diagnostic build's equivalence check. The floor acts only on the finest level
  (Grid_SolveHydroEquations.C:309), so the sphere collapses to MaximumRefinementLevel = 8 as in
  the run, with Grackle's nine-species chemistry so the H2 gamma correction is in play.
- Kelvin-Helmholtz with the ramp, ProblemType 8 (KHInitialize.C, Grid_KHInitializeGridRamp.C:
  inner stream 0.25 < y < 0.75 by cell centre): floor tests 4 to 7 with the floor off and phi set
  to 1 on the inner stream, and, with no shear, the uniform periodic flow.
- Zel'dovich pancake, ProblemType 20 (Grid_ZeldovichPancakeInitializeGrid.C): the tracer
  pancake and tracer restart tests.
- Adiabatic expansion, ProblemType 22 (AdiabaticExpansionInitialize.C: a uniform box with
  AdiabaticExpansionInitialVelocity along x, km/s): the streaming decay test.
- Cosmology simulation, ProblemType 30, with MUSIC's 64^3 ICs: IC check (c).

Dots 739e160 items 4 and 5: the conservation problems (tests 4 to 6) use deliberately unequal
grid dimensions, 32 x 24 x 16 cubic cells on a 1 x 0.75 x 0.5 domain, so a permuted sweep index
cannot pass; the inner stream then meets the periodic seam at y = 0.75 = 0, a second sharp
interface, which the conservation tests only need to be well defined. Floor test 1 and the
traced pulse run on the diagnostic build with its floor event log (T1FloorEventLog), counted
only after the equivalence checks pass: on the collapse test and on the evolved Kelvin-Helmholtz
setup of tests 4 to 7 (`diag_equivalence_kh`). `two_rank_clamp` plants a clamping case at a
static coarse-fine boundary that the two-rank root tiling splits, on 1 and 2 ranks.

Builds: "patched" and "unpatched" are the run builds; "diag" is the patched build with
stg04-t1-diagnostics.diff on top (the phi and colour start boxes, the floor pulse window and the
clipping counters), used for tests 4 to 9 only after `diag_equivalence` shows it matches the
patched build where its additions are off. Problems run as written here; nothing is filled at
run time but the threshold phi_c (stage B) and the pulse window (from stage A's record)."""
import math

from experiments.stg04_3d.params import generator as g

# The cosmological problems' explicit first and last samples (Dots ebd2125 third review, item 1):
# with a cycle interval no run reaches, Enzo writes DD0000 at cycle 0 (CycleLastDataDump starts
# at cycle - skip, InitializeNew.C:894-896; the cycle check in CheckForOutput.C) and a final DD
# at the stop unless that cycle already wrote a redshift output (EvolveHierarchy.C:762-773), in
# which case that RD is the end. The listed redshifts write RD0000, RD0001, ... in between.
FIRST_AND_LAST = {"CycleSkipDataDump": "1000000"}

# The collapse test's units. The shipped example (run/Hydro/Hydro-3D/CollapseTestNonCosmological
# at 7409c9a) has 1e4 x 1.673e-24 g/cm^3, 1 pc and 1e4 yr; with 16 root cells and 8 levels its
# finest cell is 50 AU and the floor first acts near n ~ 1e13 cm^-3, where Grackle's solver
# exhausts its 10,000 subcycles and each root step takes about an hour (T1 attempt 3, source
# notes §41). The main run's finest cell is 1 Mpc/h / 256 / 2^8 comoving, about 0.75 pc proper
# at z = 28. Density down by S = 1e7 and length and time up by sqrt(S) give that finest cell
# (0.77 pc) and leave rho L^2 and rho t^2, so the Jeans length in cells and G in code units, as
# they were: the gravity and hydrodynamics are the same in code units, and only the chemistry
# and cooling, which set no code-unit scale, see densities S times lower.
COLLAPSE_SCALE = 1e7
COLLAPSE_UNITS = {"DensityUnits": f"{1.673e-20 / COLLAPSE_SCALE:.6g}",
                  "LengthUnits": f"{3.0857e+18 * COLLAPSE_SCALE ** 0.5:.6g}",
                  "TimeUnits": f"{3.1557e+11 * COLLAPSE_SCALE ** 0.5:.6g}",
                  "GravitationalConstant": "1.39698e-3"}

COMMON = {"TopGridRank": "3", "LeftFaceBoundaryCondition": "3 3 3",
          "RightFaceBoundaryCondition": "3 3 3", "HydroMethod": "0", "DualEnergyFormalism": "1",
          "CourantSafetyNumber": "0.3", "PPMDiffusionParameter": "0", "RefineBy": "2",
          "DataDumpName": "DD", "DataDumpDir": "DD", "RedshiftDumpName": "RD",
          "RedshiftDumpDir": "RD", "FileDirectedOutput": "0",
          "NumberOfParticleAttributes": "1", "TracerParticleOn": "1", "OutputTemperature": "1"}

BUILDS = ("patched", "unpatched", "diag")
PHI_C_PROVISIONAL = "1e-3"


def build_keys(build, phi_c=None):
    if build not in BUILDS:
        raise ValueError(build)
    if build == "unpatched":
        return {}
    return {"FloorHistory": "1",
            "FloorHistoryThreshold": PHI_C_PROVISIONAL if phi_c is None else f"{float(phi_c):.6g}",
            "FloorHistoryTracerAttribute": "0", "WriteFletcher32": "1"}


# The collapse runs' intended end is StopCycle. Rescaled, the floor first acts in cycle 34
# (code time 5.158, the local rehearsal) and the finest level then sets the pace: cycles 0 to
# 30 took 12 s there, 30 to 35 about a minute and 35 to 40 six minutes, on 8 ranks sharing 4
# cores. A dump every 5 cycles gives floor test 1 the dumps at 35 and 40 after its first
# events. StopCPUTime is only a backstop: a run it stops has not reached its intended end and
# fails (stages.intended_end), as in T1 attempt 3.
COLLAPSE_STOP_CYCLE = 40
COLLAPSE_DUMP_CYCLES = 5
COLLAPSE_CPU_S = 3600


def _collapse(floor, tracer_box=((0.3, 0.3, 0.3), (0.7, 0.7, 0.7)), stop_cycle=COLLAPSE_STOP_CYCLE,
              dump_cycles=COLLAPSE_DUMP_CYCLES, cpu_s=COLLAPSE_CPU_S):
    lo, hi = tracer_box
    p = {"ProblemType": "27", "TopGridDimensions": "16 16 16", "SelfGravity": "1",
         "TopGridGravityBoundary": "0", "ComovingCoordinates": "0", **COLLAPSE_UNITS,
         "CollapseTestRefineAtStart": "1", "CollapseTestNumberOfSpheres": "1",
         "CollapseTestUseParticles": "0", "CollapseTestInitialTemperature": "500",
         "CollapseTestSpherePosition[0]": "0.5 0.5 0.5",
         "CollapseTestSphereVelocity[0]": "0.0 0.0 0.0", "CollapseTestSphereRadius[0]": "0.15",
         "CollapseTestSphereCoreRadius[0]": "0.05", "CollapseTestSphereDensity[0]": "100",
         "CollapseTestSphereTemperature[0]": "5", "CollapseTestSphereType[0]": "1",
         "CollapseTestInitialFractionH2I": "1e-3",
         "Gamma": "1.6667", "StaticHierarchy": "0", "MaximumRefinementLevel": "8",
         "CellFlaggingMethod": "2 6", "MinimumOverDensityForRefinement": "8",
         "RefineByJeansLengthSafetyFactor": "4", "MinimumMassForRefinementLevelExponent": "-0.3",
         "use_grackle": "1", "MultiSpecies": "2", "RadiativeCooling": "1",
         "with_radiative_cooling": "1", "HydrogenFractionByMass": "0.755",
         "UseMinimumPressureSupport": "1" if floor else "0",
         "MinimumPressureSupportParameter": "16",
         "TracerParticleCreationSpacing": "0.015625",
         "TracerParticleCreationLeftEdge": " ".join(f"{x:g}" for x in lo),
         "TracerParticleCreationRightEdge": " ".join(f"{x:g}" for x in hi),
         "StopTime": "1000", "StopCycle": str(stop_cycle), "StopCPUTime": str(cpu_s),
         "CycleSkipDataDump": str(dump_cycles)}
    return p


UNEQUAL = {"TopGridDimensions": "32 24 16", "DomainLeftEdge": "0 0 0",
           "DomainRightEdge": "1 0.75 0.5", "TracerParticleCreationRightEdge": "1 0.75 0.5"}


def pulse_first_output_base(t1, w):
    """TimeLastDataDump for a pulse leg: the largest base whose next timed output, at base + w
    (Enzo's CheckForOutput), is not before the pulse's end t1."""
    base = t1 - w
    while base + w < t1:
        base = math.nextafter(base, math.inf)
    while math.nextafter(base, -math.inf) + w >= t1:
        base = math.nextafter(base, -math.inf)
    return base


def _kh(shear=True, max_level=2, stop_time="3.0", dump_dt="0.25", refine="9"):
    # DualEnergyFormalism off: KHInitialize.C (7409c9a) labels only the five fields it sets, so
    # with COMMON's dual energy the gas-energy field has no name and Enzo stops at its first
    # write (H5Dcreate with a NULL name; the local rehearsal, source notes §41). These flows
    # are adiabatic and smooth, so the dual-energy switch has nothing to do in them.
    p = {"ProblemType": "8", "TopGridDimensions": "32 32 32", "Gamma": "1.4",
         "DualEnergyFormalism": "0",
         "SelfGravity": "0", "KHRamp": "1", "KHRampWidth": "0.05",
         "KHPerturbationAmplitude": "0.01" if shear else "0",
         "KHVelocityJump": "1.0" if shear else "0", "KHBulkVelocity": "0" if shear else "1.0",
         "KHInnerDensity": "2.0" if shear else "1.0", "KHOuterDensity": "1.0",
         "KHInnerPressure": "2.5", "KHOuterPressure": "2.5", "KHRandomSeed": "20261217",
         "StaticHierarchy": "0" if max_level else "1", "MaximumRefinementLevel": str(max_level),
         "UseMinimumPressureSupport": "0",
         "TracerParticleCreationSpacing": "0.03125",
         "TracerParticleCreationLeftEdge": "0 0 0", "TracerParticleCreationRightEdge": "1 1 1",
         "StopTime": stop_time, "dtDataDump": dump_dt}
    if max_level:
        p.update({"CellFlaggingMethod": refine, "MinimumShearForRefinement": "0.3",
                  "MinimumSlopeForRefinement": "0.2"})
    return p


INNER_STREAM = {"T1FloorColourRegionOn": "1", "T1FloorColourRegionLeft": "0 0.25 0",
                "T1FloorColourRegionRight": "1 0.75 1", "T1FloorColourRegionFlagTracers": "1"}

PANCAKE_Z_COLLAPSE = 1.0
PANCAKE_Z_INIT = 20.0


def _pancake(final_z="2"):
    return {"ProblemType": "20", "TopGridDimensions": "32 32 32", "SelfGravity": "1",
            "TopGridGravityBoundary": "0", "ComovingCoordinates": "1",
            "ZeldovichPancakeDirection": "0", "ZeldovichPancakeCentralOffset": "0",
            "ZeldovichPancakeCollapseRedshift": f"{PANCAKE_Z_COLLAPSE:g}",
            "ZeldovichPancakeOmegaBaryonNow": "1", "ZeldovichPancakeOmegaCDMNow": "0",
            "ZeldovichPancakeInitialTemperature": "100",
            "CosmologyHubbleConstantNow": "0.5", "CosmologyComovingBoxSize": "64.0",
            "CosmologyMaxExpansionRate": "0.01", "CosmologyInitialRedshift": f"{PANCAKE_Z_INIT:g}",
            "CosmologyFinalRedshift": final_z, "CosmologyOmegaMatterNow": "1",
            "CosmologyOmegaLambdaNow": "0", "GravitationalConstant": "1", "Gamma": "1.6667",
            "StaticHierarchy": "1", "MaximumRefinementLevel": "0",
            "UseMinimumPressureSupport": "0",
            "CosmologyOutputRedshift[0]": "10", "CosmologyOutputRedshift[1]": "5",
            "CosmologyOutputRedshift[2]": "3", **FIRST_AND_LAST,
            "TracerParticleCreationSpacing": "0.03125",
            "TracerParticleCreationLeftEdge": "0 0 0", "TracerParticleCreationRightEdge": "1 1 1"}


def _streaming():
    from experiments.stg04_3d.common import clock
    from experiments.stg04_3d.inputs import streaming
    c = clock.PLAN
    h = c.H0 / 100.0
    om = (c.ombh2 + c.omch2) / h ** 2
    ob = c.ombh2 / h ** 2
    return {"ProblemType": "22", "TopGridDimensions": "16 16 16", "SelfGravity": "1",
            "TopGridGravityBoundary": "0", "ComovingCoordinates": "1",
            "AdiabaticExpansionOmegaBaryonNow": f"{ob:.5f}", "AdiabaticExpansionOmegaCDMNow": "0",
            "AdiabaticExpansionInitialTemperature": "300",
            "AdiabaticExpansionInitialVelocity": f"{streaming.v_bc(200.0):.6f}",
            "CosmologyHubbleConstantNow": f"{h:.4f}", "CosmologyComovingBoxSize": "1.0",
            "CosmologyOmegaMatterNow": f"{om:.5f}", "CosmologyOmegaLambdaNow": f"{1 - om:.5f}",
            "CosmologyMaxExpansionRate": "0.01", "CosmologyInitialRedshift": "200",
            "CosmologyFinalRedshift": "100", "GravitationalConstant": "1", "Gamma": "1.6667",
            "StaticHierarchy": "1", "MaximumRefinementLevel": "0", "UseMinimumPressureSupport": "0",
            "CosmologyOutputRedshift[0]": "175", "CosmologyOutputRedshift[1]": "150",
            "CosmologyOutputRedshift[2]": "125", **FIRST_AND_LAST,
            "TracerParticleOn": "0"}


def ic64_config():
    from dataclasses import replace
    return replace(g.VARIANTS["T2"], name="ic64", root_grid=64)


def _cosmology_64(gas_state):
    """The run's own file at 64^3 (generator.enzo_file), with the initial gas state, loaded and
    stopped at cycle 0: Enzo writes its initial dump (CycleSkipDataDump), which IC check (c)
    reads. Segment 1's StopCPUTime stop is left out."""
    if gas_state is None:
        raise ValueError("ic_64 needs the initial gas state (T and x_e from CAMB, x_H2 sourced)")
    cfg = ic64_config()
    params = g.segment1(cfg)
    text = g.enzo_file(params, cfg, build="patched", gas_state=gas_state)
    out = {}
    for line in text.splitlines():
        if line.startswith("#") or "=" not in line:
            continue
        k, v = (s.strip() for s in line.split("=", 1))
        out[k] = v
    out.pop("StopCPUTime", None)
    out.pop("InitialCPUTime", None)
    out.update({"StopCycle": "0", "CosmologyFinalRedshift": "199"})
    return out, cfg


# HS-23's chunk_64 legs (source notes §34): ic_64's own ICs, seed, fields, binary, rank layout
# and gas state, integrated from z_init to this pinned redshift with tracers, one redshift output
# there and no other, through the real segment-1 adapter (driver/enzo_chunk.Segment1Enzo) with
# its physical-redshift endpoint. Pinned before T1; the cycle count it gives is measured.
Z_CHUNK_END = 150.0


def chunk64_text(gas_state):
    """The segment-1 parameter file for chunk_64, with the adapter's stop placeholder kept."""
    if gas_state is None:
        raise ValueError("chunk_64 needs the initial gas state (as ic_64)")
    cfg = ic64_config()
    text = g.enzo_file(g.segment1(cfg), cfg, build="patched", gas_state=gas_state)
    out = []
    for line in text.splitlines():
        k = line.split("=", 1)[0].strip()
        if k.startswith("CosmologyOutputRedshift[") or k in ("CosmologyFinalRedshift", "StopCycle"):
            continue
        out.append(line)
    out += [f"CosmologyFinalRedshift = {Z_CHUNK_END!r}", f"CosmologyOutputRedshift[0] = {Z_CHUNK_END!r}"]
    return "\n".join(out) + "\n"


# name -> (plan test, build(s), ranks, stage). Stage A runs first and freezes phi_c (test 4);
# stage B (the pulse tests) needs that phi_c and the pulse window measured in stage A.
REGISTRY = {
    "floor_acts":        ("floor test 1", ("diag",), 8, "A"),
    "no_floor_control":  ("floor test 2", ("patched",), 8, "A"),
    "unchanged_hydro":   ("floor test 3", ("patched", "unpatched"), 8, "A"),
    "diag_equivalence":  ("diagnostic build check", ("patched", "diag"), 8, "A"),
    "diag_equivalence_kh": ("diagnostic build check", ("patched", "diag"), 8, "A"),
    "two_rank_clamp":    ("clipping counters, two ranks", ("diag",), (1, 2), "A"),
    "mixing_leakage":    ("floor test 4", ("diag",), 8, "A"),
    "refine_derefine":   ("floor test 5", ("diag",), 8, "A"),
    "mpi_1_and_8":       ("floor test 6", ("diag",), (1, 8), "A"),
    "restart":           ("floor test 7", ("diag",), 8, "A"),
    "pulse_traced":      ("floor test 8", ("diag",), 8, "B"),
    "pulse_untraced":    ("floor test 9", ("diag",), 8, "B"),
    "pancake":           ("tracer known flow", ("patched",), 8, "A"),
    "periodic_flow":     ("tracer known flow", ("patched",), 8, "A"),
    "tracer_restart":    ("tracer known flow", ("patched",), 8, "A"),
    "ic_64":             ("IC check (c)", ("patched",), 8, "A"),
    "streaming_decay":   ("streaming decay", ("patched",), 1, "A"),
    "tracer_leaf_static": ("compiled tracer cases (step 6)", ("diag",), 8, "A"),
    "tracer_leaf_moving": ("compiled tracer cases (step 6)", ("diag",), (1, 2, 8), "A"),
    "dump_model_stop":   ("dump model (step 7)", ("patched",), 1, "A"),
    "dump_model_coincident": ("dump model (step 7)", ("patched",), 1, "A"),
    "cpu_dump_split":    ("CPU-time decision across ranks", ("diag",), 8, "A"),
    "tracer_ghost_source": ("compiled tracer cases (HS-20)", ("diag",), (2, 8), "A"),
    "tracer_removed_child_seam": ("compiled tracer cases (HS-21)", ("diag",), (1, 8), "A"),
    "tracer_right_face": ("compiled tracer cases (HS-22)", ("diag",), (1, 2, 8), "A"),
}

EXTRA_PROBLEMS = {"diag_equivalence", "diag_equivalence_kh", "two_rank_clamp",
                  "tracer_leaf_static", "tracer_leaf_moving", "dump_model_stop",
                  "dump_model_coincident", "cpu_dump_split", "tracer_ghost_source",
                  "tracer_removed_child_seam", "tracer_right_face"}
assert set(REGISTRY) == set(g.T1_PROBLEMS) | EXTRA_PROBLEMS
EVENT_LOG = {"T1FloorEventLog": "1"}
# the restart tests' first halves (run.plan_runs), and each half's intended end
HALF = {"restart": {"StopTime": "1.0"}, "tracer_restart": {"CosmologyFinalRedshift": "5"}}
TWO_RANK_CLAMP = {"StaticHierarchy": "1", "MaximumRefinementLevel": "1",
                  "StaticRefineRegionLevel[0]": "0",
                  "StaticRefineRegionLeftEdge[0]": "0.25 0.25 0.125",
                  "StaticRefineRegionRightEdge[0]": "0.75 0.5 0.375",
                  "LoadBalancing": "1",
                  # a one-coarse-cell slab of phi = 1 just upstream of the subgrid, moved across
                  # its faces by the bulk flow, so flux correction meets a sharp step
                  "T1FloorColourRegionOn": "1",
                  "T1FloorColourRegionLeft": "0.1875 0 0",
                  "T1FloorColourRegionRight": "0.21875 0.75 0.5",
                  "T1FloorColourRegionFlagTracers": "1"}


# Step 6, the compiled tracer cases (Peter, 2026-12-20 09:59 UTC: "Write the checks"): a
# uniform periodic box on a 16^3 root with two static levels, a phi box set by cell centre at
# the start on every grid (T1FloorColourRegion, its tracers not flagged by it), and tracers on a
# 1/64 lattice, at odd multiples of 1/128, so no tracer sits on a cell edge at any level. The
# box's x edges put a covered root cell's centre inside the box where its leaf cells lie
# outside (x = 0.6: root centre 0.59375 in, level-1 centre 0.609375 out) and the reverse
# (x = 0.41: root centre 0.40625 out, level-2 centres 0.4140625 and 0.4296875 in); below
# y = 0.25 the root is the leaf. The static case has no flow, so phi / rho stays 0 or 1 and each
# tracer's flag must equal its leaf cell's verdict exactly. The moving case carries everything
# along x at the bulk velocity across the level-2, level-1 and rank boundaries at x = 0.5 and
# 0.75 and the periodic seam, on 1, 2 and 8 ranks.
TRACER_LEAF = {"StaticHierarchy": "1", "MaximumRefinementLevel": "2",
               "StaticRefineRegionLevel[0]": "0",
               "StaticRefineRegionLeftEdge[0]": "0.25 0.25 0.25",
               "StaticRefineRegionRightEdge[0]": "0.75 0.75 0.75",
               "StaticRefineRegionLevel[1]": "1",
               "StaticRefineRegionLeftEdge[1]": "0.375 0.375 0.375",
               "StaticRefineRegionRightEdge[1]": "0.5 0.625 0.625",
               "TopGridDimensions": "16 16 16",
               "TracerParticleCreationSpacing": "0.015625",
               "TracerParticleCreationLeftEdge": "0 0 0",
               "TracerParticleCreationRightEdge": "1 1 1",
               "T1FloorColourRegionOn": "1", "T1FloorColourRegionLeft": "0.41 0 0",
               "T1FloorColourRegionRight": "0.6 1 1", "T1FloorColourRegionFlagTracers": "0"}


# HS-20 to HS-22, the compiled tracer leaf cases (source notes §35), on the diagnostic build
# with its decision record (T1LeafDecisionLog, t1/leaf_record.py).
LEAF_LOG = {"T1LeafDecisionLog": "1"}
# HS-20: HS-09's static three levels with the flow reversed, so level-1 tracers right of the
# tile seam at x = 0.5 cross it into the other level-1 grid's level-2 child; the colour box
# ends at the level-2 face 0.484375 (31/64), so the cell they land in (centre 0.4921875) is
# clean and upwind of the box while the covered level-1 cell their own grid's ghost zone copies
# averages it with an affected one (centre 0.4765625).
# Tracers only around the crossing (4096), so the record stays small.
GHOST_SOURCE = dict(TRACER_LEAF, T1FloorColourRegionLeft="0.41 0 0",
                    T1FloorColourRegionRight="0.484375 1 1",
                    TracerParticleCreationLeftEdge="0.5 0.375 0.375",
                    TracerParticleCreationRightEdge="0.75 0.625 0.625")
# HS-21: a must-refine level-1 child at the left face, kept until T_OFF and then released
# (minimum level 0), so the first root cycle starting after T_OFF removes it at its level-0
# rebuild, after that rebuild's leaf decision. T_OFF is a pinned staging estimate, below the
# uniform state's CFL step 0.3 * (1/16) / (1 + 1.87), so the removal should come at the end of
# cycle 1, before the flow (+1) has carried the colour box out of the child's first cells; it
# is not a bound on Enzo's step. The judge reads the removal call and the root times from the
# record and requires the witnesses there; nothing is retuned after a run.
# Tracers only near the right face, at 1/256, below a root cycle's displacement, so tracers
# cross x = 1 in the removal cycle.
SEAM_T_OFF = 0.004
SEAM_TIME_FILE = "t1_mustrefine.txt"
SEAM_CHILD = {"level": 1, "left": (0.0, 0.0, 0.0), "right": (0.125, 1.0, 1.0)}
COLOUR_AT_LEFT_FACE = {"T1FloorColourRegionOn": "1", "T1FloorColourRegionLeft": "0 0 0",
                       "T1FloorColourRegionRight": "0.03125 0.53125 1",
                       "T1FloorColourRegionFlagTracers": "0"}
# CellFlaggingMethod 12 then 0: method 12 sets the flagged count only below its minimum level,
# so once the region is released (minimum level 0) Enzo stopped with "No valid
# CellFlaggingMethod specified" (Grid_SetFlaggingField.C:331; the local rehearsal, source notes
# §41); method 0 flags nothing and gives the count.
SEAM = dict(COLOUR_AT_LEFT_FACE, TopGridDimensions="16 16 16", MaximumRefinementLevel="1",
            StaticHierarchy="0", CellFlaggingMethod="12 0",
            MustRefineRegionLeftEdge="0 0 0", MustRefineRegionRightEdge="0.125 1 1",
            MustRefineRegionMinRefinementLevel="1", MustRefineRegionTimeType="0",
            MustRefineRegionFile=SEAM_TIME_FILE,
            TracerParticleCreationSpacing="0.00390625",
            TracerParticleCreationLeftEdge="0.9375 0.40625 0.48",
            TracerParticleCreationRightEdge="1 0.5625 0.52")
# HS-22: no flow, a static level-1 child at the left face, and two tracers placed on the right
# face (T1TracerPosition, diagnostic build only): the first wraps into an affected child cell,
# the second into a clean one.
RIGHT_FACE_TRACERS = ((1.0, 0.25, 0.5), (1.0, 0.75, 0.5))
RIGHT_FACE_EXPECT = (True, False)
RIGHT_FACE = dict(COLOUR_AT_LEFT_FACE, TopGridDimensions="16 16 16", StaticHierarchy="1",
                  MaximumRefinementLevel="1", StaticRefineRegionLevel__0="0",
                  TracerParticleCreationLeftEdge="0.9375 0 0", TracerParticleCreationRightEdge="1 1 1",
                  StaticRefineRegionLeftEdge__0="0 0 0", StaticRefineRegionRightEdge__0="0.125 1 1",
                  **{f"T1TracerPosition__{k}": " ".join(repr(x) for x in p)
                     for k, p in enumerate(RIGHT_FACE_TRACERS)})


def _indexed(p):
    """Keys written Name__k stand for Name[k]."""
    return {(k.replace("__", "[") + "]" if "__" in k else k): v for k, v in p.items()}


def extra_files(problem):
    """Files a problem's run directory needs beside its parameter file: HS-21's must-refine time
    file, rows (time, edges, minimum level), constant edges, so the region holds until
    SEAM_T_OFF and then stops flagging."""
    if problem != "tracer_removed_child_seam":
        return {}
    rows = [(0.0, 1), (SEAM_T_OFF, 1), (SEAM_T_OFF * (1 + 1e-6), 0), (100.0, 0)]
    edges = "0 0 0 0.125 1 1"
    return {SEAM_TIME_FILE: "".join(f"{t!r} {edges} {lev}\n" for t, lev in rows)}


# Step 7, the StopCPUTime dump model (driver/enzo_output.dumps_written) against the real build:
# the streaming problem's cheap cosmological box, run with Enzo's -d so that CheckForOutput
# prints each cycle's CPUTime and LastCycleCPUTime (CheckForOutput.C:130-135). dump_model_stop
# expands slowly enough (CosmologyMaxExpansionRate 1e-4) to stop on CPU time after many cycles,
# which brings near-limit CPU-time dumps before the stopping cycle; dump_model_coincident stops
# on its first cycle with a target redshift that cycle reaches (199.99, below z = 200 after one
# step of at most 1% in a), so the stopping cycle's CPU-time dump and a redshift dump coincide.
# One rank: this check is of the rule's arithmetic. Unpatched Enzo takes the CPU-time decision on
# each rank from that rank's own clock (EvolveHierarchy.C:562-564, CheckForOutput.C:136-138); the
# floor patch now broadcasts the root's (source notes §25), which cpu_dump_split tests on 8 ranks.
ENZO_DEBUG = {"dump_model_stop", "dump_model_coincident", "cpu_dump_split"}

# The multi-rank CPU-time regression (Peter, 2026-12-20 11:42 UTC: "Write the fix"; source notes
# §25): dump_model_stop's box on 8 ranks on the diagnostic build, whose non-root ranks read a CPU
# time skewed by +-2 s (T1CPUTimeSkew, + on odd ranks, - on even), so their own predicates fire
# about 2 s early or not at the root's dump cycles: without the broadcast they would split. Every
# rank logs its own predicate and the decision it applied (T1CPUDecisionLog). A second leg reloads
# the last dump and runs two more cycles. Each leg is held to TIMEOUT_S, a bounded exit.
CPU_SPLIT = {"StopCPUTime": "20", "CosmologyMaxExpansionRate": "1e-4",
             "CosmologyFinalRedshift": "10", "T1CPUTimeSkew": "2", "T1CPUDecisionLog": "1"}
RELOAD = {"StopCPUTime": "3600"}          # with StopCycle two cycles past the reloaded dump
TIMEOUT_S = {"cpu_dump_split": 900}
DUMP_MODEL = {
    "dump_model_stop": {"StopCPUTime": "20", "CosmologyMaxExpansionRate": "1e-4",
                        "CosmologyFinalRedshift": "10"},
    "dump_model_coincident": {"StopCPUTime": "1e-3", "CosmologyFinalRedshift": "10",
                              "CosmologyOutputRedshift[0]": "199.99"},
}


def enzo_params(problem, build, phi_c=None, pulse=None, stop=None, gas_state=None):
    """The complete parameter set for one run of `problem` on `build`. `pulse` is the
    (start, end) code-time window for the pulse tests, from stage A; `stop` overrides the stop
    (the restart tests' first half). Placeholders are refused."""
    if problem not in REGISTRY:
        raise ValueError(problem)
    if build not in REGISTRY[problem][1]:
        raise ValueError(f"{problem} does not run on the {build} build")
    stage = REGISTRY[problem][3]
    if stage == "B" and (pulse is None or phi_c is None):
        raise ValueError(f"{problem} needs the frozen phi_c and the pulse window from stage A")
    p = dict(COMMON)
    if problem in ("floor_acts", "unchanged_hydro", "diag_equivalence"):
        p.update(_collapse(floor=True))
        if problem == "floor_acts":
            p.update(EVENT_LOG)
    elif problem == "diag_equivalence_kh":
        p.update(_kh(shear=True, refine="9"))
        p.update(UNEQUAL)
    elif problem == "two_rank_clamp":
        # long enough for the slab to enter and leave the subgrid: both reflux sites
        p.update(_kh(shear=False, max_level=0, stop_time="0.75", dump_dt="0.125"))
        p.update(UNEQUAL)
        p.update(TWO_RANK_CLAMP)
    elif problem in ("tracer_leaf_static", "tracer_leaf_moving"):
        moving = problem == "tracer_leaf_moving"
        p.update(_kh(shear=False, max_level=0, stop_time="0.5" if moving else "0.25",
                     dump_dt="0.0625"))
        p.update(TRACER_LEAF)
        p["KHBulkVelocity"] = "1.0" if moving else "0"
    elif problem == "tracer_ghost_source":
        p.update(_kh(shear=False, max_level=0, stop_time="0.0625", dump_dt="0.015625"))
        p.update(GHOST_SOURCE)
        p["KHBulkVelocity"] = "-1.0"
        p.update(LEAF_LOG)
    elif problem == "tracer_removed_child_seam":
        p.update(_kh(shear=False, max_level=1, refine="12", stop_time="0.05", dump_dt="0.0125"))
        for k in ("MinimumShearForRefinement", "MinimumSlopeForRefinement"):
            p.pop(k, None)
        p.update(SEAM)
        p.update(LEAF_LOG)
    elif problem == "tracer_right_face":
        p.update(_kh(shear=False, max_level=0, stop_time="0.05", dump_dt="0.0125"))
        p.update(_indexed(RIGHT_FACE))
        p["KHBulkVelocity"] = "0"
        p.update(LEAF_LOG)
    elif problem == "no_floor_control":
        p.update(_collapse(floor=False))
    elif problem in ("mixing_leakage",):
        p.update(_kh(shear=True, refine="9"))
        p.update(UNEQUAL)
        p.update(INNER_STREAM if build == "diag" else {})
    elif problem in ("refine_derefine", "mpi_1_and_8", "restart"):
        p.update(_kh(shear=True, refine="1", stop_time="2.0"))
        p["KHBulkVelocity"] = "0.5"
        p.update(UNEQUAL)
        p.update(INNER_STREAM if build == "diag" else {})
    elif problem in ("pulse_traced", "pulse_untraced"):
        box = ((0.3, 0.3, 0.3), (0.7, 0.7, 0.7)) if problem == "pulse_traced" else \
            ((0.0, 0.0, 0.0), (0.25, 1.0, 1.0))
        p.update(_collapse(floor=True, tracer_box=box))
        p.update(EVENT_LOG)
        t0, t1 = pulse
        if not (float(t1) > float(t0)):
            raise ValueError("the pulse window must have positive length")
        w = float(t1) - float(t0)
        p.update({"T1ColourOn": "1", "T1ColourMarkFloored": "1",
                  "T1FloorPulseStart": f"{float(t0):.17g}", "T1FloorPulseEnd": f"{float(t1):.17g}",
                  # Sparse before the pulse, by cycle, as in floor test 1; then by time from the
                  # pulse's end: the first timed output is the first step at or after t1, then
                  # one each pulse width as the gas mixes. From t = 0 by time, a pulse 6.6e-4
                  # wide took 7,797 outputs per leg in the rehearsal (source notes §42).
                  "CycleSkipDataDump": str(COLLAPSE_DUMP_CYCLES), "dtDataDump": f"{w:.17g}",
                  "TimeLastDataDump": f"{pulse_first_output_base(float(t1), w):.17g}",
                  "StopTime": f"{float(t0) + 6 * w:.17g}"})
        p.pop("StopCycle")
    elif problem == "pancake":
        p.update(_pancake())
    elif problem == "tracer_restart":
        p.update(_pancake(final_z="3"))
    elif problem == "periodic_flow":
        p.update(_kh(shear=False, max_level=0, stop_time="1.5", dump_dt="0.25"))
    elif problem == "streaming_decay":
        p.update(_streaming())
    elif problem in DUMP_MODEL or problem == "cpu_dump_split":
        q = _streaming()
        for k in [k for k in q if k.startswith("CosmologyOutputRedshift[")]:
            del q[k]
        p.update(q)
        p.update(DUMP_MODEL.get(problem) or CPU_SPLIT)
    elif problem == "ic_64":
        q, _ = _cosmology_64(gas_state)
        p.update(q)
    p.update(build_keys(build, phi_c))
    if stop:
        p.update(stop)
    g.render(p, require_complete=True)
    return p


def render(params):
    return g.render(params, require_complete=True)


def ranks(problem):
    r = REGISTRY[problem][2]
    return r if isinstance(r, tuple) else (r,)

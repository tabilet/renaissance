"""Enzo parameter files from one configuration (prep plan §3.3), with variants for T2, T2b, T3
and the main run under each combination and option, segment 1 and segment 2's chunks.

Names that cannot be known until the pinned source is read (phase B) and confirmed in T1 are
named placeholders, @NAME@, never guessed values: tracer parameters, the meaning of the floor
parameter, the Jeans convention, restart-and-stop, and any pause mechanism. A file with a
placeholder left in it is refused by `render(..., require_complete=True)`, which every run
sheet uses.
"""
import math
import re
from collections.abc import Mapping
from dataclasses import dataclass, replace

from experiments.stg04_3d.common import clock, grid
from experiments.stg04_3d.inputs import gas_state as gas

S_MAIN = 20261217
PLACEHOLDERS = ("TRACER_PARAMETERS", "FLOOR_PARAMETER_MEANING", "JEANS_CONVENTION",
                "RESTART_AND_STOP", "PAUSE_MECHANISM", "IC_FILES", "REMAINING_CPU_S",
                "IC_GENERATOR", "IC_SIGMA8_FROM_CAMB", "T1_PROBLEM")
SEVEN_DAYS_S = 7 * 86400
T2B_DT_MYR = 0.275               # a quarter of 1.1 Myr, on a grid containing T2's points
T2B_SPAN_MYR = 10.0              # about 10 Myr past T2's first sampled E1 event
T2B_WALL_S = 8 * 3600
T3_WALL_S = 2 * 3600
# Build settings and parameter names to confirm against the pinned source in phase B (Dots,
# 0054989 item 10): precision, periodicity, chemistry and every name used below.
BUILD = {"precision": "64", "particles": "64", "integers": "64", "grackle": "yes", "opt": "high"}
SOURCE_CHECKS = ("ProblemType", "TopGridGravityBoundary", "LeftFaceBoundaryCondition",
                 "RightFaceBoundaryCondition", "MinimumMassForRefinementLevelExponent",
                 "CellFlaggingMethod", "RefineByJeansLengthSafetyFactor", "use_grackle",
                 "primordial_chemistry", "MinimumPressureSupportParameter", "StopCPUTime",
                 "StaticHierarchy",
                 "CosmologyOutputRedshift", "WritePotential", "TimingCycleSkip")
_PH = re.compile(r"@([A-Z0-9_]+)@")


@dataclass(frozen=True)
class RunConfig:
    name: str
    box_mpc_h: float = 1.0
    root_grid: int = 256
    seed: int = S_MAIN
    option: str = "A"
    combination: str = "i"
    max_level: int = 8
    z_init: float = 200.0


MAIN = RunConfig("main")
VARIANTS = {
    "main": MAIN,
    "T2": replace(MAIN, name="T2", box_mpc_h=0.5, root_grid=128, seed=S_MAIN + 1),
    "T2b": replace(MAIN, name="T2b", box_mpc_h=0.5, root_grid=128, seed=S_MAIN + 1),
    "T3": replace(MAIN, name="T3", seed=S_MAIN + 2),
}
# The only keys in which a variant may differ from the main run (prep plan §3.3)
VARIANT_KEYS = {"CosmologyComovingBoxSize", "TopGridDimensions", "RandomSeed", "CosmologyFinalRedshift",
                "CosmologyOutputRedshift", "ChunkStopAgeMyr", "Segment", "ChunkStopRedshift", "StopCPUTime"}


def base(cfg, cosmo=clock.PLAN):
    h = cosmo.H0 / 100.0
    om = (cosmo.ombh2 + cosmo.omch2) / h ** 2
    ob = cosmo.ombh2 / h ** 2
    return {
        "ProblemType": "30",
        "ComovingCoordinates": "1",
        "TopGridRank": "3",
        "TopGridDimensions": f"{cfg.root_grid} {cfg.root_grid} {cfg.root_grid}",
        "CosmologyComovingBoxSize": f"{cfg.box_mpc_h:g}",
        "CosmologyHubbleConstantNow": f"{h:.4f}",
        "CosmologyOmegaMatterNow": f"{om:.5f}",
        "CosmologyOmegaLambdaNow": f"{1 - om:.5f}",
        "CosmologyOmegaBaryonNow": f"{ob:.5f}",
        "CosmologyInitialRedshift": f"{cfg.z_init:g}",
        "RandomSeed": str(cfg.seed),
        "HydroMethod": "0",                       # PPM
        "DualEnergyFormalism": "1",
        "use_grackle": "1",
        "primordial_chemistry": "2",
        "with_radiative_cooling": "1",
        "cmb_temperature_floor": "1",
        "Compton_xray_heating": "0",
        "StaticHierarchy": "0",                   # Enzo's default (TRUE) never refines
        "MaximumRefinementLevel": str(cfg.max_level),
        "CellFlaggingMethod": "2 4 6",            # baryon and DM overdensity, Jeans length
        "MinimumMassForRefinementLevelExponent": "-0.2",   # super-Lagrangian (plan section 1)
        "LeftFaceBoundaryCondition": "3 3 3",     # periodic
        "RightFaceBoundaryCondition": "3 3 3",
        "TopGridGravityBoundary": "0",            # periodic gravity
        "RefineByJeansLengthSafetyFactor": "4",
        "JeansConvention": "@JEANS_CONVENTION@",
        "UseMinimumPressureSupport": "1",
        "MinimumPressureSupportParameter": "16",
        "FloorParameterMeaning": "@FLOOR_PARAMETER_MEANING@",
        "WritePotential": "1",
        "Tracers": "@TRACER_PARAMETERS@",
        "TimingCycleSkip": "1",
        "RestartAndStop": "@RESTART_AND_STOP@",
        "PauseMechanism": "@PAUSE_MECHANISM@",
        "InitialConditions": "@IC_FILES@",
    }


def segment1(cfg):
    p = base(cfg)
    p.update({"Segment": "1", "CosmologyFinalRedshift": "30", "RestartDumpEveryWallHours": "24"})
    if cfg.name == "T3":
        # T3 keeps timing only: 2 hours of the start segment from z = 200 (plan section 4)
        p["StopCPUTime"] = str(T3_WALL_S)
    return p


def chunk(cfg, start_save, stop_save, cpu_budget_s=None):
    """Segment 2, one chunk: from the last verified dump to the next grid time or kept redshift.
    StopCPUTime is the budget remaining when the chunk starts; None leaves it for the driver to
    fill at that moment (@REMAINING_CPU_S@)."""
    p = base(cfg)
    p.update({"Segment": "2", "ChunkStopAgeMyr": f"{stop_save.t_myr:.6f}",
              "ChunkStopRedshift": f"{clock.redshift_at_age(stop_save.t_myr):.6f}",
              "StopCPUTime": "@REMAINING_CPU_S@" if cpu_budget_s is None else f"{int(cpu_budget_s)}"})
    return p


def remaining_budgets(chunk_forecast_s, budget_s):
    """Decreasing budgets: each chunk's StopCPUTime is the budget less every earlier chunk's
    forecast time. Refuses a forecast that runs out of budget or is not finite."""
    out, left = [], float(budget_s)
    for x in chunk_forecast_s:
        if not (x >= 0 and x == x and x != float("inf")):
            raise ValueError("chunk forecasts must be finite and non-negative")
        if left <= 0:
            raise ValueError("the forecast exhausts the budget before the last chunk")
        out.append(left)
        left -= x
    return out


def chunks(cfg, chunk_forecast_s=None, budget_s=SEVEN_DAYS_S, segment1_s=0.0):
    """Every segment-2 chunk. With a forecast, StopCPUTime decreases chunk by chunk from the
    budget left after segment 1; without one, each chunk carries @REMAINING_CPU_S@ for the
    driver, which sets it from its persistent clock."""
    for name, x in (("budget", budget_s), ("segment 1", segment1_s)):
        if not (x == x and x != float("inf") and x >= 0):
            raise ValueError(f"the {name} time must be finite and non-negative")
    if budget_s - segment1_s <= 0:
        raise ValueError("segment 1 leaves no budget for segment 2")
    sv = grid.schedule(cfg.option, cfg.combination)
    pairs = list(zip(sv[:-1], sv[1:]))
    if chunk_forecast_s is None:
        return [chunk(cfg, a, b) for a, b in pairs]
    if len(chunk_forecast_s) != len(pairs):
        raise ValueError("one forecast per chunk")
    budgets = remaining_budgets(chunk_forecast_s, budget_s - segment1_s)
    return [chunk(cfg, a, b, x) for (a, b), x in zip(pairs, budgets)]


def t2b_plan(t2_saves, first_e1_t, t2_e1_by_z16):
    """T2b (plan section 4): None when T2 has no E1 event by z = 16 (T2b not run, miss rate
    "not measured"). Otherwise the conditional restart from T2's last kept or transition dump
    before its first sampled E1 event, and dumps every 0.275 Myr on a grid that contains T2's
    1.1 Myr points, to about 10 Myr past the event, under an 8-hour wall cap from launch to a
    verified finish."""
    if not t2_e1_by_z16:
        return None
    starts = [s for s in t2_saves if s.kind in ("transition", "kept") and s.t_myr < first_e1_t]
    if not starts:
        raise ValueError("no kept or transition dump before the first E1 event")
    start = max(starts, key=lambda s: s.t_myr)
    t0 = next(s.t_myr for s in t2_saves if s.kind == "transition")
    k0 = math.ceil((start.t_myr - t0) / T2B_DT_MYR - 1e-9)
    end = first_e1_t + T2B_SPAN_MYR
    times = []
    k = max(k0, 0)
    while t0 + k * T2B_DT_MYR <= end + 1e-9:
        t = t0 + k * T2B_DT_MYR
        if t > start.t_myr + 1e-9:
            times.append(t)
        k += 1
    # the 0.275 Myr grid is t0 + k x 0.275, so it holds every 1.1 Myr point (k divisible by 4)
    # the 8-hour cap is the wall limit from launch to a verified finish, so StopCPUTime is set
    # below it by driver/enzo_output.stop_budget(..., limit_s=WallCapS), and the CPU-time dumps
    # its stop can write are reserved as a one-stop gates.StopPlan (run-sheet review item 4)
    return {"restart_from": start, "times": times, "WallCapS": T2B_WALL_S}


def ic_settings(cfg):
    """The IC generator's settings (plan section 1), the generator itself and its sigma_8 entry
    left as placeholders until it is chosen and CAMB's value is read."""
    return {"generator": "@IC_GENERATOR@", "seed": str(cfg.seed), "box_mpc_h": f"{cfg.box_mpc_h:g}",
            "levelmin": str(int(round(math.log2(cfg.root_grid)))), "z_init": f"{cfg.z_init:g}",
            "transfer": "CAMB 2.0.5 table at z = 200, separate CDM, baryon and total columns",
            "k_max_h_per_mpc": "1200", "sigma8": "@IC_SIGMA8_FROM_CAMB@", "baryons": "yes",
            "vbc_kms_at_z_init": "5.9", "vbc_direction": "+x", "velocity_fields": "gas and DM separately"}


T1_PROBLEMS = ("floor_acts", "no_floor_control", "unchanged_hydro", "mixing_leakage",
               "refine_derefine", "mpi_1_and_8", "restart", "pulse_traced", "pulse_untraced",
               "pancake", "periodic_flow", "tracer_restart", "ic_64", "streaming_decay")


def t1_variant(problem, patched=True, floor=True, ranks=1):
    """A T1 test problem: problem types and sizes come from the pinned source (phase B)."""
    if problem not in T1_PROBLEMS:
        raise ValueError(problem)
    p = {"ProblemType": "@T1_PROBLEM@", "T1Problem": problem, "Build": "patched" if patched else "unpatched",
         "FloorOn": "1" if floor else "0", "MPIRanks": str(ranks), "WritePotential": "1",
         "Tracers": "@TRACER_PARAMETERS@", "FloorParameterMeaning": "@FLOOR_PARAMETER_MEANING@"}
    if problem == "streaming_decay":
        p.update({"CosmologyInitialRedshift": "200", "CosmologyFinalRedshift": "100", "UniformBox": "1"})
    if problem == "ic_64":
        p["TopGridDimensions"] = "64 64 64"
    return p


def render(params, require_complete=False):
    text = "".join(f"{k:<36} = {v}\n" for k, v in params.items())
    if require_complete:
        left = sorted(set(_PH.findall(text)))
        if left:
            raise ValueError(f"placeholders not filled: {left}")
    return text


def fill(params, values):
    out = {}
    for k, v in params.items():
        out[k] = _PH.sub(lambda m: values.get(m.group(1), m.group(0)), v)
    return out



# ---------------------------------------------------------------------------------------------
# Phase B (docs/drafts/stg04-3d-source-notes.md): the Enzo names that the pinned source
# (enzo-dev 7409c9a, Grackle 3.4.0, MUSIC v2 e66441e) gives for each placeholder and each
# template key. Read from source, not compiled or run; every value is confirmed in T1. The
# templates above stay as they are; `enzo_file` turns a template into the file Enzo reads.
# Revised after Dots' review b3ca2cb (items 4, 6 and 7).

ENZO_COMMIT = "7409c9a3ee0a8f53e3ada7a053098e2c559df71e"
OPT = "/srv/kinet-data/renaissance/stg04-3d/opt"
# Enzo at 7409c9a, each build in its own clean tree (cmake/EnzoOptions.cmake): 64-bit fields,
# particles, integers and output (ENZO_IO_PRECISION defaults to 32); Grackle and MPI on;
# radiative transfer off (ENZO_TRANSFER defaults to ON, and the plan has no radiation); Grackle
# found through its installed CMake package; HDF5 is REQUIRED by FindDependencies.cmake.
BUILD_CMAKE = {"ENZO_PRECISION": "64", "ENZO_PARTICLES": "64", "ENZO_INTEGERS": "64",
               "ENZO_IO_PRECISION": "64", "ENZO_USE_GRACKLE": "ON", "ENZO_USE_MPI": "ON",
               "ENZO_TRANSFER": "OFF", "CMAKE_BUILD_TYPE": "Release",
               # Enzo 7409c9a finds Grackle with its own cmake/FindGrackle.cmake (put first on
               # CMAKE_MODULE_PATH by cmake/FindDependencies.cmake), which reads only GRACKLE_ROOT
               # and never Grackle_DIR: T1's first attempt (2026-12-22 22:32 UTC) stopped there.
               # The module links the static libgrackle.a alone; its own dependencies (HDF5, libm,
               # the Fortran runtime) are already on Enzo's link line (src/enzo/CMakeLists.txt).
               "GRACKLE_ROOT": f"{OPT}/grackle"}
# (Grackle_DIR, Grackle's own CMake package, is no longer passed: Enzo's module ignores it, and the
# one-zone driver links T1's Grackle from GRACKLE_ROOT, since that package fails on CMake 4.)
# Grackle 3.4.0: double precision (its default), installed with its CMake package into OPT
GRACKLE_CMAKE = {"GRACKLE_USE_DOUBLE": "ON", "GRACKLE_USE_OPENMP": "OFF",
                 "CMAKE_BUILD_TYPE": "Release", "CMAKE_INSTALL_PREFIX": f"{OPT}/grackle"}
# MUSIC v2 at e66441e: serial FFTW (no FFTW MPI libraries are installed), both generators off
MUSIC_CMAKE = {"ENABLE_PANPHASIA": "OFF", "ENABLE_CLASS": "OFF", "ENABLE_MPI": "OFF",
               "CMAKE_BUILD_TYPE": "Release"}


def cmake_args(options):
    """The -D arguments for one of the option sets above, in a fixed order."""
    return [f"-D{k}={v}" for k, v in options.items()]
# Template keys whose Enzo name differs: Grackle's names that Enzo maps from its own after its
# defaults (GrackleReadParameters.C:165-193), and the cosmology initializer's baryon density.
ENZO_NAMES = {"primordial_chemistry": "MultiSpecies", "cmb_temperature_floor": "CMBTemperatureFloor",
              "CosmologyOmegaBaryonNow": "CosmologySimulationOmegaBaryonNow"}
# Keys that only the driver reads: written as comments, so Enzo sees none of them.
DRIVER_KEYS = ("Segment", "ChunkStopAgeMyr", "RandomSeed")
# Settings the plan fixes that the templates did not yet carry.
ADDED = {"RadiativeCooling": "1",           # Enzo calls the chemistry and cooling only with it
         "HydrogenFractionByMass": "0.755",  # Y_He = 0.245 (plan section 1); Enzo's default is 0.76
         "SelfGravity": "1", "GravitationalConstant": "1",
         # Segment 1 ends at CosmologyFinalRedshift on StopTime with no output redshift there;
         # Enzo then writes its final dump only if periodic dumps are enabled
         # (EvolveHierarchy.C:764-773), and one every 10^9 cycles enables it without more.
         # A StopCPUTime stop needs no such help: its stopping cycle meets the CPU-time rule
         # (CheckForOutput.C:136) and writes there (driver/enzo_output)
         "CycleSkipDataDump": "1000000000"}
# CellFlaggingMethod 2 4 6 takes one exponent per method, in order (ReadParameterFile.C:863-871):
# baryon mass and DM mass super-Lagrangian at -0.2; the Jeans method does not use one. A single
# value would leave DM at the default 0 (Dots b3ca2cb item 4).
MASS_EXPONENTS = {"2": "-0.2", "4": "-0.2", "6": "0"}
BUILDS = ("patched", "unpatched")
WRITE_CHECKS = {"fletcher32": {"WriteFletcher32": "1"}, "digest": {"WriteDatasetDigests": "1"}}


def mass_exponents(methods):
    return " ".join(MASS_EXPONENTS[m] for m in methods.split())


def source_values(cfg, build="patched"):
    """What each placeholder expands to, from the pinned source. IC_FILES are MUSIC v2's Enzo
    writer's names (output_enzo.cc); REMAINING_CPU_S stays for the driver; IC_SIGMA8_FROM_CAMB
    and T1_PROBLEM wait for CAMB's value and the T1 run sheet.

    Both builds carry one particle attribute, so that the hydro controls compare like with
    like; only the patched build carries the patch's keys, which vanilla Enzo does not read.
    The tracer lattice is made by its spacing and edges alone: `TracerParticleCreation = N`
    would set the initial cycle number to N (TracerParticleCreation.C:72)."""
    if build not in BUILDS:
        raise ValueError(build)
    floor = {"NumberOfParticleAttributes": "1"}
    if build == "patched":
        floor.update({"FloorHistory": "1", "FloorHistoryThreshold": "1e-3",
                      "FloorHistoryTracerAttribute": "0"})
    return {
        "TRACER_PARAMETERS": {"TracerParticleOn": "1",
                              "TracerParticleCreationSpacing": f"{1.0 / cfg.root_grid:.12g}",
                              "TracerParticleCreationLeftEdge": "0 0 0",
                              "TracerParticleCreationRightEdge": "1 1 1"},
        # K = MinimumPressureSupportParameter keeps lambda_J at sqrt(K) cells on the finest level
        "FLOOR_PARAMETER_MEANING": floor,
        # lambda_J from the gas's own T (no cold floor); Enzo forces Mu = 0.6 in cosmology runs
        "JEANS_CONVENTION": {"JeansRefinementColdTemperature": "-1"},
        # Load and stop: StopCycle at the dump's cycle; the run sheets set it per use
        "RESTART_AND_STOP": {},
        # stopNow and outputNow can write from EvolveLevel before flux correction and through the
        # interpolating writer (Dots 5521021 item 1); until T1 shows such dumps safe as restart
        # points, file-directed output is off and chunks stop only on StopCPUTime and redshift
        "PAUSE_MECHANISM": {"FileDirectedOutput": "0"},
        "IC_FILES": {"CosmologySimulationDensityName": "GridDensity",
                     "CosmologySimulationVelocity1Name": "GridVelocities_x",
                     "CosmologySimulationVelocity2Name": "GridVelocities_y",
                     "CosmologySimulationVelocity3Name": "GridVelocities_z",
                     "CosmologySimulationCalculatePositions": "1",
                     "CosmologySimulationParticleVelocity1Name": "ParticleVelocities_x",
                     "CosmologySimulationParticleVelocity2Name": "ParticleVelocities_y",
                     "CosmologySimulationParticleVelocity3Name": "ParticleVelocities_z",
                     "CosmologySimulationParticleDisplacement1Name": "ParticleDisplacements_x",
                     "CosmologySimulationParticleDisplacement2Name": "ParticleDisplacements_y",
                     "CosmologySimulationParticleDisplacement3Name": "ParticleDisplacements_z",
                     "CosmologySimulationNumberOfInitialGrids": "1",
                     "ParallelRootGridIO": "1", "ParallelParticleIO": "1"},
        "IC_GENERATOR": "MUSIC v2 at e66441e6266df62af7dc29eecb848463fddf0e46",
    }


GAS_KEYS = ("T", "x_e", "x_h2")


def gas_settings(gas_state, cosmo=clock.PLAN):
    """Enzo's three initial-gas inputs from sourced T, x_e and x_H2, with the run's cosmology."""
    if not isinstance(gas_state, Mapping) or set(gas_state) != set(GAS_KEYS):
        raise ValueError(f"the initial gas state needs exactly {GAS_KEYS}")
    # the values Enzo reads, as base() writes them (Dots 2acd7d6 item 3)
    h0 = cosmo.H0 / 100.0
    h = float(f"{h0:.4f}")
    om = float(f"{(cosmo.ombh2 + cosmo.omch2) / h0 ** 2:.5f}")
    ob = float(f"{cosmo.ombh2 / h0 ** 2:.5f}")
    return gas.enzo_settings(gas_state["T"], gas_state["x_e"], gas_state["x_h2"], om, ob, h)


def enzo_file(params, cfg, build="patched", gas_state=None, write_check="fletcher32",
              cosmo=clock.PLAN, slot=None):
    """The parameter file Enzo reads: each key that holds a placeholder alone is replaced by the
    settings it stands for, renamed keys take their Enzo names, the plan's added settings are
    present, the mass exponents follow CellFlaggingMethod, segment 1's 24-hour restart dumps
    are StopCPUTime stops, and driver-only keys become comments. Anything still unknown stays a
    placeholder, so render(..., require_complete=True) still refuses it.

    The initial gas state is given as {"T": K, "x_e": n_e/n_H, "x_h2": n_H2/n_H}, exactly those
    three keys with finite values, and converted here by `inputs.gas_state.enzo_settings`; any
    other mapping is refused. Until it is given the file carries @INITIAL_GAS_STATE@ and stays
    incomplete (Dots b3ca2cb item 6, 5521021 item 2).

    A chunk's file lists the values the driver sets in the restart dump's own parameter file
    before `enzo -r`; Enzo ignores the initialization keys on a restart. Its stop redshift is
    both its final and its output redshift, and it carries InitialCPUTime = 0: Enzo adds the
    dump's stored CPU time to StopCPUTime's clock (ReadParameterFile.C:103, EvolveHierarchy.C:563,
    578), so with the driver's decreasing remaining budgets one time origin per chunk is what
    stops each chunk at its own budget (Dots b3ca2cb item 7).

    The patched build's files require one write check, Fletcher32 by default (Dots' preference)
    or the buffer digest; T1 chooses."""
    if build == "patched" and write_check not in WRITE_CHECKS:
        raise ValueError("a patched run file needs a write check: fletcher32 or digest")
    vals = source_values(cfg, build)
    h = cosmo.H0 / 100.0
    out, notes = {}, {}
    is_chunk = "ChunkStopRedshift" in params
    for k, v in params.items():
        m = _PH.fullmatch(v)
        if m and isinstance(vals.get(m.group(1)), dict):
            out.update(vals[m.group(1)])
            continue
        if k in DRIVER_KEYS:
            notes[k] = v
            continue
        if k == "RestartDumpEveryWallHours":
            # Enzo's wall-time restart dumps skip the level-0 rebuild, and the patch refuses
            # them (Dots 5521021, 2acd7d6): segment 1 stops on StopCPUTime instead, which
            # always writes a CPU-time dump on its stopping cycle, and the driver restarts it.
            # The driver fills the stop from a phase-by-phase budget to a verified checkpoint
            # within the wall cap of launch (driver/enzo_output.stop_budget, Dots' fifth review):
            # 24 hours, or a smaller fixed cap such as T3's two hours, which is then the budget's
            # limit and not StopCPUTime itself (run-sheet review item 4). The cap is written as
            # a comment for the driver.
            cap = params.get("StopCPUTime")
            notes["WallCapS"] = cap if cap is not None else str(int(float(v) * 3600))
            out["InitialCPUTime"] = "0"
            out["StopCPUTime"] = "@SEGMENT1_STOP_S@"
            continue
        if k == "StopCPUTime" and "RestartDumpEveryWallHours" in params:
            continue
        if k == "ChunkStopRedshift":
            # the sample of save i is written by output slot i, so it is RD{i:04d} and never
            # collides with the staged source RD{i-1:04d} (Dots' 13:20 UTC review; the staging
            # guard refuses a pending slot equal to the staged RD number)
            if not isinstance(slot, int) or isinstance(slot, bool) or not 1 <= slot < 500:
                raise ValueError(f"a segment-2 chunk needs its save's output slot 1..499, not {slot!r}")
            out["CosmologyFinalRedshift"] = v
            out[f"CosmologyOutputRedshift[{slot}]"] = v
            continue
        if k == "CosmologyFinalRedshift" and is_chunk:
            continue
        if k == "MinimumMassForRefinementLevelExponent":
            v = mass_exponents(params["CellFlaggingMethod"])
        if k == "StopCPUTime" and is_chunk:
            out["InitialCPUTime"] = "0"
        out[ENZO_NAMES.get(k, k)] = v
    out["CosmologySimulationOmegaCDMNow"] = f"{cosmo.omch2 / h ** 2:.5f}"
    out.update(ADDED)
    if gas_state is None:
        out["InitialGasState"] = "@INITIAL_GAS_STATE@"
    else:
        out.update(gas_settings(gas_state, cosmo))
    if build == "patched":
        out.update(WRITE_CHECKS[write_check])
    text = "".join(f"# {k} = {v}\n" for k, v in notes.items())
    text += "".join(f"{k:<44} = {v}\n" for k, v in out.items())
    return text

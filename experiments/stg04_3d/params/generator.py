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
from dataclasses import dataclass, replace

from experiments.stg04_3d.common import clock, grid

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
    1.1 Myr points, to about 10 Myr past the event, under an 8-hour wall cap."""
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
    return {"restart_from": start, "times": times, "StopCPUTime": T2B_WALL_S}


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

"""Enzo parameter files from one configuration (prep plan §3.3), with variants for T2, T2b, T3
and the main run under each combination and option, segment 1 and segment 2's chunks.

Names that cannot be known until the pinned source is read (phase B) and confirmed in T1 are
named placeholders, @NAME@, never guessed values: tracer parameters, the meaning of the floor
parameter, the Jeans convention, restart-and-stop, and any pause mechanism. A file with a
placeholder left in it is refused by `render(..., require_complete=True)`, which every run
sheet uses.
"""
import re
from dataclasses import dataclass, replace

from experiments.stg04_3d.common import clock, grid

S_MAIN = 20261217
PLACEHOLDERS = ("TRACER_PARAMETERS", "FLOOR_PARAMETER_MEANING", "JEANS_CONVENTION",
                "RESTART_AND_STOP", "PAUSE_MECHANISM", "IC_FILES")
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
    return p


def chunk(cfg, start_save, stop_save, cpu_budget_s):
    """Segment 2, one chunk: from the last verified dump to the next grid time or kept redshift."""
    p = base(cfg)
    p.update({"Segment": "2", "ChunkStopAgeMyr": f"{stop_save.t_myr:.6f}",
              "ChunkStopRedshift": f"{clock.redshift_at_age(stop_save.t_myr):.6f}",
              "StopCPUTime": f"{int(cpu_budget_s)}"})
    return p


def chunks(cfg, cpu_budget_s=7 * 86400):
    sv = grid.schedule(cfg.option, cfg.combination)
    return [chunk(cfg, a, b, cpu_budget_s) for a, b in zip(sv[:-1], sv[1:])]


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

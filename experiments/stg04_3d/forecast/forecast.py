"""The forecast (plan section 4, "Forecast"): each term scaled on its own and then summed, for
one start and cadence combination and one option, at a volume scenario V (8, or 16 as the
stress case) and a point in the s range (x0.5 to x2 where s is extrapolated). Inputs are T2's
and T3's measured records; nothing here is an estimate of its own."""
import math
from dataclasses import dataclass, field

import numpy as np

from experiments.stg04_3d.common import grid

SECONDS_PER_DAY = 86400.0
S_RANGE = (0.5, 2.0)


@dataclass
class T2Record:
    zone_updates: dict          # level -> zone updates over segment 2 (per combination: scaled by its share)
    compute_s: dict             # level -> compute seconds
    mpi_wait_s: dict            # level -> MPI wait seconds
    bytes_per_dump: float
    bandwidth: float            # bytes per second
    chunk_overhead_s: float
    verify_s_per_dump: float
    reducer_s: dict             # component -> seconds per dump (fof, tracers, apertures, clumps, fluxes)
    reference_s: dict           # same components
    enzo_s_per_chunk: float
    hosts_elements: tuple = ()  # (mass, element count) for the mass-to-element rule
    self_energy_s_per_nlogn: float = 0.0
    mock_s: float = 0.0
    pilot_pair_s: float = 0.0
    memory_gb: dict = field(default_factory=dict)   # "per_level", "particles", "reducer", "reference"


@dataclass
class T3Record:
    compute_per_zone: dict      # level -> seconds per zone update
    mpi_fraction: dict          # level -> wait / compute
    baseline_memory_gb: float


def s_factors(t2, t3, scale=1.0):
    """Per-level s: T3 over T2 compute cost per zone update on levels active in both; above the
    highest overlapping level, that level's s, times `scale` (the x0.5 to x2 range applies to
    extrapolated levels only)."""
    t2pz = {l: t2.compute_s[l] / t2.zone_updates[l] for l in t2.zone_updates if t2.zone_updates[l] > 0}
    common = sorted(set(t2pz) & set(t3.compute_per_zone))
    if not common:
        raise ValueError("T2 and T3 share no active level")
    s = {l: t3.compute_per_zone[l] / t2pz[l] for l in common}
    top = common[-1]
    for l in t2pz:
        if l not in s:
            s[l] = s[top] * scale
    return s, t2pz


def mass_to_element(hosts):
    """Power law N = A M^alpha fitted in log space on T2's hosts and frozen."""
    m, n = np.log(np.asarray(hosts, float)).T
    alpha, logA = np.polyfit(m, n, 1)
    return math.exp(logA), alpha


def counts(option, combination):
    sv = grid.schedule(option, combination)
    transient = sum(1 for s in sv if s.kind == "transient")
    kept = sum(1 for s in sv if s.kind == "kept")
    return {"transient": transient, "kept": kept, "chunks": len(sv) - 1, "dumps": len(sv)}


def forecast(t2, t3, option, combination, V, s_scale=1.0, largest_host_mass=None,
             zone_share=1.0, stress_host=False):
    """Seconds per term and the total in days. zone_share: the fraction of T2's segment-2 zone
    updates in this combination's span (1 for a z = 30 start)."""
    n = counts(option, combination)
    s, t2pz = s_factors(t2, t3, s_scale)
    terms = {}
    hydro = {l: t2.zone_updates[l] * zone_share * V * t2pz[l] * s[l] for l in t2pz}
    terms["hydro"] = sum(hydro.values())
    sync = 0.0
    for l, h in hydro.items():
        f2 = t2.mpi_wait_s.get(l, 0.0) / t2.compute_s[l]
        f = max(f2, t3.mpi_fraction[l]) if l in t3.mpi_fraction else f2
        sync += f * h
    terms["sync"] = sync
    terms["io"] = t2.bytes_per_dump * V / t2.bandwidth * n["dumps"]
    terms["chunks"] = t2.chunk_overhead_s * V * n["chunks"]
    terms["verification"] = t2.verify_s_per_dump * V * n["dumps"]
    per_dump = sum(t2.reducer_s.values()) * V + sum(t2.reference_s.values()) * V
    if largest_host_mass is not None and t2.hosts_elements:
        A, alpha = mass_to_element(t2.hosts_elements)
        M = largest_host_mass * (2 if stress_host else 1)
        N = A * M ** alpha
        per_dump += 2 * t2.self_energy_s_per_nlogn * N * math.log(N)     # reducer and reference
    enzo_chunk = t2.enzo_s_per_chunk * V
    terms["stall"] = max(0.0, per_dump - enzo_chunk) * n["dumps"]
    terms["drain"] = per_dump
    total = sum(terms.values())
    return {"terms": terms, "seconds": total, "days": total / SECONDS_PER_DAY, "counts": n,
            "mock_study_s": t2.mock_s, "pilot_s": t2.pilot_pair_s}


def mock_study_seconds(t2, n_mocks, n_pairs):
    return t2.mock_s * n_mocks + t2.pilot_pair_s * n_pairs


def memory(t2, t3, V, largest_host_gb=0.0):
    """Enzo: T3's baseline plus V x T2's per-level and particle parts; reducer and reference:
    their measured parts x V plus the largest host's. Counted together."""
    mem = t2.memory_gb
    enzo = t3.baseline_memory_gb + V * (mem.get("per_level", 0) + mem.get("particles", 0))
    red = V * (mem.get("reducer", 0) + mem.get("reference", 0)) + largest_host_gb
    return enzo + red

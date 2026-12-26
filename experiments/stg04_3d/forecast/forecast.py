"""The forecast (plan section 4, "Forecast"): each term scaled on its own and then summed, for
one start and cadence combination and one option, at a volume scenario V (8, or 16 as the
stress case) and a point in the s range (x0.5 to x2 where s is extrapolated). Inputs are T1's,
T2's and T3's measured records; nothing here is an estimate of its own.

The timeline is the driver's (common/timeline.py; Dots, 0054989 item 9): the two passes run
concurrently, so a dump's processing is the slower pass; each chunk overlaps the processing
of the dump before it; the final drain is the endpoint's processing, once. Segment 1 is its
own term, and a z = 22 sampling start still evolves from z = 30 at full cost, so the hydro
terms never shrink with the combination: only the dumps, chunks and passes change.
"""
import math
from dataclasses import dataclass, field

import numpy as np

from experiments.stg04_3d.common import grid, timeline

SECONDS_PER_DAY = 86400.0
TREE_LIMIT = 20_000      # the one tree limit of both paths (reducer/binding.py, reference/energy.py)
S_RANGE = (0.5, 2.0)
KINDS = ("transition", "transient", "kept")


@dataclass
class T2Record:
    zone_updates: dict          # endpoint option ("A": z = 15, "B": z = 16) -> level -> zone
                                # updates over segment 2 from z = 30 to that endpoint, for each
                                # endpoint T2 reached
    compute_s: dict             # level -> compute seconds over segment 2 to T2's last endpoint
    mpi_wait_s: dict            # level -> MPI wait seconds over segment 2
    seg1_zone_updates: dict     # level -> zone updates over segment 1 (z = 200 to 30)
    bytes_per_dump: dict        # kind -> bytes per dump (transition, transient, kept)
    bandwidth: float            # bytes per second
    chunk_overhead_s: float     # per chunk at T2's dump size
    verify_s_per_dump: dict     # kind -> full read, digest check and restart load
    reducer_s: dict             # component -> seconds per dump, without self-energies
    reference_s: dict           # same components
    hosts_elements: tuple = ()  # (mass, element count) for the mass-to-element rule
    tree_limit: int = TREE_LIMIT  # elements: direct summation below, tree above (plan 6.1)
    direct_s_per_pair: float = 0.0
    tree_s_per_nlogn: float = 0.0
    mock_s: float = 0.0
    pilot_pair_s: float = 0.0
    memory_gb: dict = field(default_factory=dict)   # "per_level", "particles", "reducer", "reference"
    gb_per_element: float = 0.0  # a pass's memory per element of its largest host
    reached: str = "A"          # the furthest endpoint T2 reached: "A" (z = 15) or "B" (z = 16)


@dataclass
class T3Record:
    compute_per_zone: dict      # level -> seconds per zone update
    mpi_fraction: dict          # level -> wait / compute
    baseline_memory_gb: float


def _finite(name, *values):
    for v in values:
        if isinstance(v, dict):
            _finite(name, *v.values())
        elif v is None or not math.isfinite(float(v)) or float(v) < 0:
            raise ValueError(f"{name}: missing, negative or non-finite value {v!r}")


def _validate(t2, t3, V, s_scale, option=None):
    if t2.reached not in ("A", "B") or t2.reached not in t2.zone_updates:
        raise ValueError("T2 record needs zone updates to the furthest endpoint it reached")
    if option == "A" and t2.reached != "A":
        raise ValueError("A is forecast only if T2 reached z = 15 (plan section 4)")
    if option is not None and option not in t2.zone_updates:
        raise ValueError(f"T2 record has no segment-2 zone updates to option {option}'s endpoint")
    for o, zu in t2.zone_updates.items():
        if not isinstance(zu, dict):
            raise ValueError("zone updates must be given per endpoint option, then per level")
        if set(zu) != set(t2.compute_s):
            raise ValueError(f"every T2 level needs zone updates to option {o}'s endpoint")
    if t2.tree_limit != TREE_LIMIT:
        raise ValueError(f"the tree limit must be the paths' shared {TREE_LIMIT}, not {t2.tree_limit}")
    for k in ("zone_updates", "compute_s", "mpi_wait_s", "seg1_zone_updates", "reducer_s",
              "reference_s", "bytes_per_dump", "verify_s_per_dump"):
        _finite(k, getattr(t2, k))
    for k in KINDS:
        if k not in t2.bytes_per_dump or k not in t2.verify_s_per_dump:
            raise ValueError(f"T2 record has no {k} dump size or verification time")
    if set(t2.reducer_s) != set(t2.reference_s):
        raise ValueError("the two passes must be priced on the same components")
    if set(t2.mpi_wait_s) != set(t2.compute_s):
        raise ValueError("every T2 level needs compute and MPI wait")
    _finite("bandwidth", t2.bandwidth)
    if t2.bandwidth <= 0:
        raise ValueError("bandwidth must be positive")
    _finite("T3", t3.compute_per_zone, t3.mpi_fraction, t3.baseline_memory_gb)
    _finite("V and s", V, s_scale)


def s_factors(t2, t3, scale=1.0):
    """Per-level s: T3 over T2 compute cost per zone update on levels active in both; above the
    highest overlapping level, that level's s, times `scale` (the x0.5 to x2 range applies to
    extrapolated levels only)."""
    zu = t2.zone_updates[t2.reached]           # compute normalized to its own measured span
    t2pz = {l: t2.compute_s[l] / zu[l] for l in zu if zu[l] > 0}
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


def self_energy_s(t2, n_elements):
    """One pass's self-energy for a host of n elements: direct pairs below the tree limit, the
    tree's N log N above it (plan 6.1)."""
    n = float(n_elements)
    if n <= t2.tree_limit:
        return t2.direct_s_per_pair * n * (n - 1) / 2
    return t2.tree_s_per_nlogn * n * math.log(n)


def counts(option, combination):
    sv = grid.schedule(option, combination)
    by = {k: sum(1 for s in sv if s.kind == k) for k in KINDS}
    return {"transient": by["transient"], "kept": by["kept"], "transition": by["transition"],
            "chunks": len(sv) - 1, "dumps": len(sv)}


def _hydro(t2, t3, zone_updates, V, s, t2pz):
    out = {}
    for l, z in zone_updates.items():
        if z <= 0:
            continue
        if l not in t2pz:
            raise ValueError(f"no segment-2 cost per zone update at level {l}")
        out[l] = z * V * t2pz[l] * s[l]
    return out


def _sync(t2, t3, hydro):
    sync = 0.0
    for l, h in hydro.items():
        f2 = t2.mpi_wait_s.get(l, 0.0) / t2.compute_s[l]
        f = max(f2, t3.mpi_fraction[l]) if l in t3.mpi_fraction else f2
        sync += f * h
    return sync


def ready_for_selection(t2):
    """Dots, b31a858 item 6: a forecast used to choose needs the measured host cost and
    memory inputs, not defaults."""
    missing = [n for n, ok in (("hosts_elements", len(t2.hosts_elements) >= 2),
                               ("direct_s_per_pair", t2.direct_s_per_pair > 0),
                               ("tree_s_per_nlogn", t2.tree_s_per_nlogn > 0),
                               ("gb_per_element", t2.gb_per_element > 0),
                               ("memory_gb", all(k in t2.memory_gb for k in
                                                 ("per_level", "particles", "reducer", "reference"))))
               if not ok]
    if missing:
        raise ValueError(f"a forecast for selection needs measured {', '.join(missing)}")


def forecast(t2, t3, option, combination, V, s_scale=1.0, largest_host_mass=None,
             stress_host=False, t1_patch_ratio=None):
    """Seconds per term and the total in days, on the driver's timeline. The segment-2 zone
    updates are the chosen option's own, z = 30 to its endpoint, whatever the sampling start."""
    _validate(t2, t3, V, s_scale, option)
    ready_for_selection(t2)
    if largest_host_mass is None or not math.isfinite(largest_host_mass) or largest_host_mass <= 0:
        raise ValueError("the largest host's mass is required: its self-energies are priced")
    if t1_patch_ratio is None or not math.isfinite(t1_patch_ratio) or t1_patch_ratio <= 0:
        raise ValueError("T1's patched-to-unpatched cost ratio is required and reported")
    sv = grid.schedule(option, combination)
    n = counts(option, combination)
    s, t2pz = s_factors(t2, t3, s_scale)
    terms = {}
    # segment 1, z = 200 to 30, at full cost under every combination
    h1 = _hydro(t2, t3, t2.seg1_zone_updates, V, s, t2pz)
    terms["segment1"] = sum(h1.values()) + _sync(t2, t3, h1)
    # segment 2: Enzo's compute from z = 30 to the endpoint, whatever the sampling start
    h2 = _hydro(t2, t3, t2.zone_updates[option], V, s, t2pz)
    terms["hydro"] = sum(h2.values())
    terms["sync"] = _sync(t2, t3, h2)
    io = {k: t2.bytes_per_dump[k] * V / t2.bandwidth for k in KINDS}
    terms["io"] = sum(io[k] * n[k] for k in KINDS)
    # chunk restarts and verification scale with dump size (x V); every chunk, every dump
    terms["chunks"] = t2.chunk_overhead_s * V * n["chunks"]
    verify = {k: t2.verify_s_per_dump[k] * V for k in KINDS}
    terms["verification"] = sum(verify[k] * n[k] for k in KINDS)
    # each pass per dump: its components x V, plus its own self-energy of the largest host
    red = sum(t2.reducer_s.values()) * V
    ref = sum(t2.reference_s.values()) * V
    if True:
        A, alpha = mass_to_element(t2.hosts_elements)
        N = A * (largest_host_mass * (2 if stress_host else 1)) ** alpha
        red += self_energy_s(t2, N)
        ref += self_energy_s(t2, N)
    proc = timeline.processing_hours(red, ref)          # seconds here; the policy is unit-free
    # per-chunk Enzo time: segment-2 compute shared by each chunk's span, plus its restart
    # overhead and the I/O of the dump it writes (the transition dump is segment 1's write)
    span = sv[-1].t_myr - sv[0].t_myr
    enzo_total = terms["hydro"] + terms["sync"]
    chunk_s = [enzo_total * (b.t_myr - a.t_myr) / span + t2.chunk_overhead_s * V + io[b.kind]
               for a, b in zip(sv[:-1], sv[1:])]
    total2, stall, drain = timeline.segment2_hours(chunk_s, [proc] * len(sv))
    terms["stall"] = stall
    terms["drain"] = drain
    total = (terms["segment1"] + terms["hydro"] + terms["sync"] + terms["io"] + terms["chunks"] +
             terms["verification"] + stall + drain)
    # the same total by the driver's step rule, as a check on the bookkeeping
    by_steps = terms["segment1"] + io["transition"] * n["transition"] + total2 + terms["verification"]
    if not math.isclose(total, by_steps, rel_tol=1e-9):
        raise AssertionError("forecast terms and the driver's timeline disagree")
    return {"terms": terms, "seconds": total, "days": total / SECONDS_PER_DAY, "counts": n,
            "processing_s_per_dump": {"reducer": red, "reference": ref, "driver": proc},
            "patch_ratio_t1": t1_patch_ratio, "mock_study_s": t2.mock_s, "pilot_s": t2.pilot_pair_s}


def mock_study_seconds(t2, n_mocks, n_pairs):
    return t2.mock_s * n_mocks + t2.pilot_pair_s * n_pairs


def memory(t2, t3, V, largest_host_elements=0.0):
    """Enzo: T3's baseline plus V x T2's per-level and particle parts. Reducer and reference:
    each pass's measured part x V plus its own copy of the largest host (they run at once, so
    both peaks count). All counted together."""
    mem = t2.memory_gb
    for k in ("per_level", "particles", "reducer", "reference"):
        if k not in mem:
            raise ValueError(f"T2 record has no {k} memory")
    _finite("memory", mem, t3.baseline_memory_gb, V, largest_host_elements)
    if largest_host_elements <= 0 or t2.gb_per_element <= 0:
        raise ValueError("memory needs the largest host's measured element count and memory per element")
    enzo = t3.baseline_memory_gb + V * (mem["per_level"] + mem["particles"])
    host = t2.gb_per_element * largest_host_elements
    passes = (V * mem["reducer"] + host) + (V * mem["reference"] + host)
    return enzo + passes

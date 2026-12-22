"""The Enzo snapshot reader: one native dump of the pinned Enzo (7409c9a) into readers/hdf5.Snapshot,
the only code the reducer and the reference pass share (plan section 2). Design: source notes §37
(Peter, 2026-12-22 08:33 UTC: "Write the reader now").

It reads the parameter file, the text hierarchy (`<dump>.hierarchy`, one block per grid,
New_Grid_WriteGrid.C:165-240) and each grid's HDF5 group /Grid%08d, with ghost zones cut where a
dataset holds them. Units are Enzo's own (CosmologyGetUnits.C, phys_constants.h). The gas holds
the root grid first, as one C-order array (x slowest) assembled from every rank's root tiles, then
each finer grid's cells in hierarchy order; every cell is kept, covered parents included, as
reducer/leaves.Leaves requires. Anything it cannot place exactly is refused (ValueError)."""
import math
import os
import re
from dataclasses import dataclass

import numpy as np

from experiments.stg04_3d.readers.hdf5 import Snapshot, enzo_tracer_flags

# phys_constants.h at 7409c9a
MPC_CM = 3.0857e24
MH = 1.67262171e-24
MSUN = 1.9891e33
KPC_CM = MPC_CM / 1000.0
MYR_S = 3.15576e13                    # a Julian megayear
# macros_and_parameters.h:530-534
DM_TYPE, TRACER_TYPE = 1, 3
GRID_KEYS = ("GridDimension", "GridStartIndex", "GridEndIndex", "GridLeftEdge", "GridRightEdge",
             "BaryonFileName", "NumberOfParticles", "Task")
SPECIES = {"HI": "HI_Density", "HII": "HII_Density", "HeI": "HeI_Density", "HeII": "HeII_Density",
           "HeIII": "HeIII_Density", "HM": "HM_Density", "H2I": "H2I_Density",
           "H2II": "H2II_Density", "De": "Electron_Density"}
TINY = 1e-20                          # Enzo's tiny_number
MINIMUM_TEMPERATURE = 1.0
# the modes this reader supports: PPM (HydroMethod 0), the ideal-gas EOS (EOSType 0)
SUPPORTED_HYDRO, SUPPORTED_EOS = (0,), (0,)
PARTICLE_FIELDS = tuple(f"particle_position_{a}" for a in "xyz") + \
    tuple(f"particle_velocity_{a}" for a in "xyz") + ("particle_mass", "particle_index", "particle_type")
POTENTIAL_UNCONVERTED = "the stored potential is not converted to physical units; not for physical use"


@dataclass(frozen=True)
class Mode:
    """The configuration a dump must have been written in. production: the main run's contract
    (nine species and the floor colour required); a test mode (production False) may lack
    species, which every reduction then carries as unavailable, never as zeros or NaN masks."""
    multispecies: int
    dual_energy: int
    floor: bool
    production: bool = True

    def check(self):
        if self.production and (self.multispecies != 2 or not self.floor):
            raise ValueError("a production dump needs MultiSpecies 2 and the floor colour")
        if self.multispecies not in (0, 2):
            raise ValueError(f"MultiSpecies {self.multispecies} is not supported")
        return self


def read_params(param_path):
    """The parameter file as {name: text}; a name written twice is refused."""
    out = {}
    with open(param_path) as f:
        for line in f:
            if "=" not in line or line.lstrip().startswith("#"):
                continue
            k, v = (s.strip() for s in line.split("=", 1))
            if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_\[\]]*", k):
                continue
            if k in out:
                raise ValueError(f"{param_path}: {k} is written twice")
            out[k] = v
    return out


def _num(p, key, kind=float):
    if key not in p:
        raise ValueError(f"the parameter file has no {key}")
    return kind(p[key].split()[0])


def _nums(p, key, kind=float):
    if key not in p:
        raise ValueError(f"the parameter file has no {key}")
    return [kind(x) for x in p[key].split()]


def read_hierarchy(param_path):
    """The grids of `<param_path>.hierarchy`, in file order, each a dict of GRID_KEYS and id."""
    grids, cur = [], None
    with open(param_path + ".hierarchy") as f:
        for line in f:
            m = re.match(r"\s*Grid\s*=\s*(\d+)\s*$", line)
            if m:
                cur = {"id": int(m.group(1))}
                grids.append(cur)
                continue
            if cur is None or "=" not in line or line.startswith("Pointer"):
                continue
            k, v = (s.strip() for s in line.split("=", 1))
            if k in GRID_KEYS:
                cur[k] = v
    for g in grids:
        missing = [k for k in GRID_KEYS if k not in g and k not in ("BaryonFileName", "Task")]
        if missing:
            raise ValueError(f"grid {g['id']} lacks {missing}")
        for k in ("GridDimension", "GridStartIndex", "GridEndIndex"):
            g[k] = [int(x) for x in g[k].split()]
        for k in ("GridLeftEdge", "GridRightEdge"):
            g[k] = [float(x) for x in g[k].split()]
        g["NumberOfParticles"] = int(g["NumberOfParticles"])
        g["Task"] = int(g["Task"]) if "Task" in g else -1
    if not grids:
        raise ValueError(f"{param_path}.hierarchy lists no grid")
    ids = [g["id"] for g in grids]
    if len(set(ids)) != len(ids):
        raise ValueError("the hierarchy lists a grid twice")
    return grids


def active(a, g):
    """A grid dataset (z, y, x) as its active cells, (x, y, z). A dataset holding the whole grid
    with its ghost zones is cut to the active region; one holding the active region is used as
    it is; any other shape is an error."""
    a = np.asarray(a)
    full = tuple(reversed(g["GridDimension"]))
    act = tuple(e - s + 1 for s, e in zip(reversed(g["GridStartIndex"]), reversed(g["GridEndIndex"])))
    if a.shape == full and full != act:
        s = [slice(i, j + 1) for i, j in zip(reversed(g["GridStartIndex"]), reversed(g["GridEndIndex"]))]
        a = a[tuple(s)]
    elif a.shape != act:
        raise ValueError(f"grid {g['id']}: dataset shape {a.shape}, expected {full} or {act}")
    return np.asarray(a, float).transpose(2, 1, 0)


def units(p):
    """Enzo's cosmological units at the dump's redshift (CosmologyGetUnits.C, verbatim)."""
    if _num(p, "ComovingCoordinates", int) != 1:
        raise ValueError("not a comoving run")
    z = _num(p, "CosmologyCurrentRedshift")
    zi = _num(p, "CosmologyInitialRedshift")
    om = _num(p, "CosmologyOmegaMatterNow")
    h = _num(p, "CosmologyHubbleConstantNow")
    box = _num(p, "CosmologyComovingBoxSize")
    return {"z": z, "a": 1.0 / (1.0 + z),
            "density": 1.8788e-29 * om * h ** 2 * (1 + z) ** 3,
            "length": MPC_CM * box / h / (1 + z),
            "temperature": 1.81723e6 * box ** 2 * om * (1 + zi),
            "time": 2.519445e17 / math.sqrt(om) / h / (1 + zi) ** 1.5,
            "velocity": 1.22475e7 * box * math.sqrt(om) * math.sqrt(1 + zi)}


def _layout(grids, top):
    """Each grid's level, active dimensions, cell width (box units) and integer start on its level's
    lattice; the root tiles must cover the root exactly once."""
    top = np.asarray(top, int)
    w0 = 1.0 / top
    if not np.allclose(w0, w0[0], rtol=0, atol=0):
        raise ValueError("the root cells are not cubes")
    out = []
    for g in grids:
        left, right = np.array(g["GridLeftEdge"]), np.array(g["GridRightEdge"])
        dims = np.array([e - s + 1 for s, e in zip(g["GridStartIndex"], g["GridEndIndex"])])
        if (dims <= 0).any():
            raise ValueError(f"grid {g['id']} has no active cells")
        w = (right - left) / dims
        ratio = w0[0] / w
        level = int(round(math.log2(ratio[0])))
        if level < 0 or not np.allclose(ratio, 2.0 ** level, rtol=1e-9, atol=0):
            raise ValueError(f"grid {g['id']}: its cell width is not the root's over a power of two")
        n_at = top * 2 ** level
        start = left * n_at
        si = np.rint(start).astype(np.int64)
        if not np.allclose(start, si, rtol=0, atol=1e-6) or (si < 0).any() or (si + dims > n_at).any():
            raise ValueError(f"grid {g['id']} is not on its level's lattice inside the domain")
        out.append({"g": g, "level": level, "dims": dims, "width": w0[0] / 2 ** level, "start": si})
    by_level = {}
    for x in out:
        by_level.setdefault(x["level"], []).append(x)
    for lv, xs in by_level.items():
        if lv == 0:
            continue
        for i in range(len(xs)):
            for j in range(i + 1, len(xs)):
                a, b = xs[i], xs[j]
                if (np.maximum(a["start"], b["start"]) < np.minimum(a["start"] + a["dims"], b["start"] + b["dims"])).all():
                    raise ValueError(f"grids {a['g']['id']} and {b['g']['id']} overlap on level {lv}")
    roots = [x for x in out if x["level"] == 0]
    seen = np.zeros(tuple(top), int)
    for x in roots:
        s, d = x["start"], x["dims"]
        seen[s[0]:s[0] + d[0], s[1]:s[1] + d[1], s[2]:s[2] + d[2]] += 1
    if (seen != 1).any():
        raise ValueError("the root tiles do not cover every root cell exactly once "
                         f"({int((seen == 0).sum())} uncovered, {int((seen > 1).sum())} twice)")
    return out


def _pressure(e, rho, gamma, sp, multispecies, tunits):
    """Enzo's thermal pressure (Grid_ComputePressure.C:149-152 and 246-305), with the H2 gamma
    correction where MultiSpecies > 1. The minimum-support floor (lines 154-158) is left out:
    phi marks where it acts."""
    p = (gamma - 1.0) * rho * e
    p = np.where(p < TINY, TINY, p)
    if multispecies > 1:
        n = 0.25 * (sp["HeI"] + sp["HeII"] + sp["HeIII"]) + sp["HI"] + sp["HII"] + sp["De"]
        n = np.where(n == 0, TINY, n)
        nh2 = 0.5 * (sp["H2I"] + sp["H2II"])
        temp = np.maximum(tunits * p / (n + nh2), 1.0)
        g2 = np.full(p.shape, 2.5)
        x = 6100.0 / temp
        use = (nh2 / n > 1e-3) & (x < 10.0)
        xu = x[use]
        g2[use] = 0.5 * (5 + 2.0 * xu * xu * np.exp(xu) / (np.exp(xu) - 1.0) ** 2)
        gamma1 = 1.0 + (nh2 + n) / (nh2 * g2 + n / (gamma - 1.0))
        p = p * (gamma1 - 1.0) / (gamma - 1.0)
    return p


def temperature(p_code, rho, sp, multispecies, mu, tunits):
    """TemperatureUnits x p / n (Grid_ComputeTemperatureField.C), n from the species, or rho / Mu."""
    if not multispecies:
        return np.maximum(tunits * p_code * mu / np.maximum(rho, TINY), MINIMUM_TEMPERATURE)
    n = 0.25 * (sp["HeI"] + sp["HeII"] + sp["HeIII"]) + sp["HI"] + sp["HII"] + sp["De"]
    if multispecies > 1:
        n = n + sp["HM"] + 0.5 * (sp["H2I"] + sp["H2II"])
    return np.maximum(p_code * tunits / np.maximum(n, TINY), MINIMUM_TEMPERATURE)


def _open(base, g, cache, h5py):
    if "BaryonFileName" not in g:
        raise ValueError(f"grid {g['id']} names no data file")
    path = os.path.join(base, os.path.basename(g["BaryonFileName"]))
    if path not in cache:
        cache[path] = h5py.File(path, "r")
    f = cache[path]
    name = f"Grid{g['id']:08d}"
    if name not in f:
        raise ValueError(f"{os.path.basename(path)} has no group {name}")
    return f[name]


def read_snapshot(param_path, h5py, identity, mode):
    """One dump as a Snapshot. identity: the run's write-time record, {"simulation_uuid": ...,
    "run_id", "build_sha256", "ic_sha256"} (readers/floor.RUN_FIELDS); a dump of another simulation
    is refused. mode: the Mode the run was configured in; a dump in any other mode is refused."""
    mode.check()
    p = read_params(param_path)
    if _num(p, "HydroMethod", int) not in SUPPORTED_HYDRO or _num(p, "EOSType", int) not in SUPPORTED_EOS:
        raise ValueError("an unsupported hydro method or equation of state")
    if _num(p, "RefineBy", int) != 2:
        raise ValueError("RefineBy is not 2")
    if any(abs(x) > 0 for x in _nums(p, "DomainLeftEdge")) or any(abs(x - 1) > 0 for x in _nums(p, "DomainRightEdge")):
        raise ValueError("the domain is not the unit box")
    for side in ("LeftFaceBoundaryCondition", "RightFaceBoundaryCondition"):
        if _nums(p, side, int) != [3, 3, 3]:
            raise ValueError(f"{side} is not periodic")
    sim = p.get("MetaDataSimulationUUID")
    if not sim or not identity or sim != identity.get("simulation_uuid"):
        raise ValueError("the dump's simulation UUID is not the run's")
    u = units(p)
    top = _nums(p, "TopGridDimensions", int)
    gamma = _num(p, "Gamma")
    mu = _num(p, "Mu")
    X = _num(p, "HydrogenFractionByMass")
    ms = _num(p, "MultiSpecies", int)
    dual = _num(p, "DualEnergyFormalism", int)
    floor_on = int(p.get("FloorHistory", "0").split()[0]) == 1
    if (ms, dual, floor_on) != (mode.multispecies, mode.dual_energy, mode.floor):
        raise ValueError(f"the dump's MultiSpecies, DualEnergyFormalism and FloorHistory "
                         f"{(ms, dual, int(floor_on))} are not the run's "
                         f"{(mode.multispecies, mode.dual_energy, int(mode.floor))}")
    grids = read_hierarchy(param_path)
    lay = _layout(grids, top)
    base = os.path.dirname(param_path)
    _files_match(param_path, grids, h5py)
    box_kpc = u["length"] / KPC_CM
    vkm = u["velocity"] / 1e5
    cache = {}
    try:
        root = {}
        fine = []
        particles = []
        seen_fields = None
        for x in lay:
            g = x["g"]
            grp = _open(base, g, cache, h5py)
            names = sorted(k for k in grp.keys() if not k.startswith("particle_") and k != "creation_time"
                           and hasattr(grp[k], "shape") and len(grp[k].shape) == 3)
            if seen_fields is None:
                seen_fields = names
            elif names != seen_fields:
                raise ValueError(f"grid {g['id']} holds fields {names}, others {seen_fields}")
            _required(names, ms, dual, mode, g)
            f = {k: _finite(active(_floating(np.asarray(grp[k][...]), k, g), g), k, g) for k in names}
            cell = _cells(x, f, u, X, gamma, mu, ms, dual, box_kpc, vkm)
            if x["level"] == 0:
                root[tuple(x["start"])] = (x, cell)
            else:
                fine.append((x, cell))
            ps = _particle_sets(grp, g, x, u, box_kpc, vkm)
            if ps is not None:
                particles.append((x, ps))
    finally:
        for f in cache.values():
            f.close()
    gas = _assemble(root, fine, top)
    order = sorted(fine, key=lambda t: (t[0]["level"]))     # stable: hierarchy order within a level
    if [id(t) for t in order] != [id(t) for t in fine]:
        raise ValueError("a finer grid comes before a coarser one in the hierarchy")
    dm, tr = _particles(particles, lay, top, gas)
    unavailable = {"potential": POTENTIAL_UNCONVERTED if "Grav_Potential" in (seen_fields or [])
                   else "the dump has no Grav_Potential (WritePotential off)"}
    if not mode.floor:
        unavailable["phi"] = "the run has no floor colour (an unpatched build)"
    if not ms:
        unavailable["species"] = "MultiSpecies is 0: no chemistry in this test dump"
    snap = Snapshot(z=u["z"], t_myr=_num(p, "InitialTime") * u["time"] / MYR_S, box=box_kpc,
                    dm=dm, gas=gas, tracers=tr, grid_shape=tuple(top),
                    cycle=_num(p, "InitialCycleNumber", int),
                    run={"simulation_uuid": sim, "dataset_uuid": p.get("MetaDataDatasetUUID"),
                         **{k: identity.get(k) for k in ("run_id", "build_sha256", "ic_sha256")}},
                    unavailable=unavailable)
    return snap


def _files_match(param_path, grids, h5py):
    """Groups and files reconciled both ways: every listed grid's group exists (checked when it is
    opened), every Grid group in every data file of this dump is listed, and every data file of
    the dump (`<dump>.cpu*` beside it) is named by some grid."""
    base, stem = os.path.dirname(param_path), os.path.basename(param_path)
    named = {os.path.join(base, os.path.basename(g["BaryonFileName"])) for g in grids if "BaryonFileName" in g}
    on_disk = {os.path.join(base, n) for n in os.listdir(base) if re.fullmatch(re.escape(stem) + r"\.cpu\d+", n)}
    if on_disk - named:
        raise ValueError(f"data files no grid names: {sorted(os.path.basename(x) for x in on_disk - named)}")
    if named - on_disk:
        # the pinned layout: every data file a grid names is `<dump>.cpu<digits>` beside the dump,
        # the same set the write-time seal hashes (t1/reducer_pancake.payload_files)
        raise ValueError(f"the hierarchy names data files outside the pinned layout: "
                         f"{sorted(os.path.basename(x) for x in named - on_disk)}")
    # per file, both ways: exactly the groups of the grids that name that file
    want = {}
    for g in grids:
        if "BaryonFileName" in g:
            want.setdefault(os.path.join(base, os.path.basename(g["BaryonFileName"])), set()).add(f"Grid{g['id']:08d}")
    for path in sorted(named):
        f = h5py.File(path, "r")
        try:
            have = {k for k in f.keys() if k.startswith("Grid")}
        finally:
            f.close()
        if have != want[path]:
            raise ValueError(f"{os.path.basename(path)} holds groups {sorted(have - want[path])} the hierarchy "
                             f"does not place there and lacks {sorted(want[path] - have)}")


def _required(names, ms, dual, mode, g):
    need = {"Density", "x-velocity", "y-velocity", "z-velocity", "TotalEnergy"}
    if dual:
        need.add("GasEnergy")
    if ms:
        need |= set(SPECIES.values()) if ms > 1 else set(SPECIES.values()) - {"HM_Density", "H2I_Density", "H2II_Density"}
    if mode.floor:
        need.add("Floor_Colour")
    missing = sorted(need - set(names))
    if missing:
        raise ValueError(f"grid {g['id']} lacks {missing}")


def _floating(a, name, g):
    if not np.issubdtype(a.dtype, np.floating):
        raise ValueError(f"grid {g['id']}: {name} is not a floating-point dataset")
    return a


def _finite(a, name, g):
    """Every active cell finite (ghost zones, where written, are cut first)."""
    if not np.isfinite(a).all():
        raise ValueError(f"grid {g['id']}: {name} holds a value that is not finite")
    return a


def _cells(x, f, u, X, gamma, mu, ms, dual, box_kpc, vkm):
    """One grid's active cells as gas entries (arrays shaped like the grid)."""
    if "Density" not in f:
        raise ValueError(f"grid {x['g']['id']} has no Density")
    rho = f["Density"]
    vel = np.stack([f[f"{a}-velocity"] for a in "xyz"], axis=-1) if all(f"{a}-velocity" in f for a in "xyz") \
        else None
    if vel is None:
        raise ValueError(f"grid {x['g']['id']} lacks a velocity component")
    if (rho <= 0).any():
        raise ValueError(f"grid {x['g']['id']} has a density that is not positive")
    if dual:
        e = f["GasEnergy"]
    else:
        e = f["TotalEnergy"] - 0.5 * (vel ** 2).sum(-1)
    if (e <= 0).any():
        raise ValueError(f"grid {x['g']['id']} has an internal energy that is not positive")
    sp = {k: f[v] for k, v in SPECIES.items() if v in f}
    if ms and len(sp) < (9 if ms > 1 else 6):
        raise ValueError(f"MultiSpecies {ms} but species fields {sorted(sp)}")
    if any((v < 0).any() for v in sp.values()):
        raise ValueError(f"grid {x['g']['id']} has a negative species density")
    pc = _pressure(e, rho, gamma, sp, ms, u["temperature"])
    T = temperature(pc, rho, sp, ms, mu, u["temperature"])
    w = x["width"]
    idx = np.indices(tuple(x["dims"])).transpose(1, 2, 3, 0)
    pos = (x["start"][None, None, None, :] + idx + 0.5) * w
    out = {"pos": pos * box_kpc, "vel": vel * vkm,
           "mass": rho * u["density"] * (w * u["length"]) ** 3 / MSUN,
           "width": np.full(rho.shape, w * box_kpc), "level": np.full(rho.shape, x["level"]),
           "T": T, "nH": X * rho * u["density"] / MH}
    if ms:
        out["xH2"] = sp["H2I"] / (2 * X * rho) if "H2I" in sp else np.zeros(rho.shape)
        out["xe"] = sp["De"] / (X * rho)
        out["species"] = {k: v / rho for k, v in sp.items()}
    else:
        out["xH2"] = np.full(rho.shape, np.nan)
        out["xe"] = np.full(rho.shape, np.nan)
    out["phi"] = f["Floor_Colour"] / rho if "Floor_Colour" in f else np.full(rho.shape, np.nan)
    # the stored potential stays in code units and is never used physically (unavailable)
    out["potential"] = np.full(rho.shape, np.nan)
    # Enzo's own written temperature (OutputTemperature), kept beside the reader's for HS-19 (b)
    out["T_written"] = f["Temperature"] if "Temperature" in f else np.full(rho.shape, np.nan)
    return out


def _flat(a):
    a = np.asarray(a)
    return a.reshape(-1, a.shape[-1]) if a.ndim == 4 else a.reshape(-1)


def _assemble(root, fine, top):
    """Root tiles into one C-order root array, then each finer grid's cells."""
    keys = ("pos", "vel", "mass", "width", "level", "T", "nH", "xH2", "xe", "phi", "potential", "T_written")
    full = {}
    first = next(iter(root.values()))[1]
    for k in keys:
        a = np.asarray(first[k])
        full[k] = np.empty(tuple(top) + a.shape[3:], a.dtype if k != "level" else int)
    sp_keys = sorted(first.get("species", {}))
    sp_full = {k: np.empty(tuple(top)) for k in sp_keys}
    for (s0, s1, s2), (x, cell) in root.items():
        d = x["dims"]
        sl = (slice(s0, s0 + d[0]), slice(s1, s1 + d[1]), slice(s2, s2 + d[2]))
        for k in keys:
            full[k][sl] = cell[k]
        for k in sp_keys:
            sp_full[k][sl] = cell["species"][k]
    parts = {k: [_flat(full[k])] for k in keys}
    sp_parts = {k: [sp_full[k].reshape(-1)] for k in sp_keys}
    offsets = []
    n = int(np.prod(top))
    for x, cell in fine:
        offsets.append(n)
        for k in keys:
            parts[k].append(_flat(cell[k]))
        for k in sp_keys:
            sp_parts[k].append(np.asarray(cell["species"][k]).reshape(-1))
        n += int(np.prod(x["dims"]))
        x["offset"] = offsets[-1]
    gas = {k: np.concatenate(v) for k, v in parts.items()}
    gas["level"] = gas["level"].astype(int)
    if sp_keys:
        gas["species"] = {k: np.concatenate(v) for k, v in sp_parts.items()}
    return gas


def _particle_sets(grp, g, x, u, box_kpc, vkm):
    """A grid's particles, or None when it has none. The header count must match every particle
    dataset, a zero count included (a payload under a zero count is refused); integer datasets
    must be integers; positions and velocities finite, positions inside the grid."""
    n = g["NumberOfParticles"]
    present = [k for k in PARTICLE_FIELDS + ("creation_time",) if k in grp]
    if n == 0:
        if any(grp[k].shape != (0,) for k in present):
            raise ValueError(f"grid {g['id']} says no particles but holds particle data")
        return None
    for k in PARTICLE_FIELDS:
        if k not in grp:
            raise ValueError(f"grid {g['id']} has particles but no {k}")
    for k in present:
        if grp[k].shape != (n,):
            raise ValueError(f"grid {g['id']}: {k} holds {grp[k].shape}, the hierarchy says {n}")
    for k in ("particle_index", "particle_type"):
        if not np.issubdtype(np.asarray(grp[k][...]).dtype, np.integer):
            raise ValueError(f"grid {g['id']}: {k} is not an integer dataset")
    w = x["width"]
    pos = np.stack([np.asarray(grp[f"particle_position_{a}"][...], float) for a in "xyz"], 1)
    vel = np.stack([np.asarray(grp[f"particle_velocity_{a}"][...], float) for a in "xyz"], 1)
    mass = np.asarray(grp["particle_mass"][...], float)
    ct = np.asarray(grp["creation_time"][...], float) if "creation_time" in grp else None
    if not (np.isfinite(pos).all() and np.isfinite(vel).all() and np.isfinite(mass).all()
            and (ct is None or np.isfinite(ct).all())):
        raise ValueError(f"grid {g['id']} holds a particle value that is not finite")
    if (mass <= 0).any():
        raise ValueError(f"grid {g['id']} holds a particle mass that is not positive")
    ids = np.asarray(grp["particle_index"][...])
    if ids.dtype.itemsize not in (4, 8) or (ids < 0).any() or (ids > 2 ** 53).any():
        raise ValueError(f"grid {g['id']}: particle IDs outside the native range")
    left, right = np.array(g["GridLeftEdge"]), np.array(g["GridRightEdge"])
    if ((pos < left) | (pos > right)).any():
        raise ValueError(f"grid {g['id']} holds a particle outside its edges")
    out = {"pos_box": pos, "vel": vel * vkm,
           "mass": mass * u["density"] * (w * u["length"]) ** 3 / MSUN,
           "id": np.asarray(grp["particle_index"][...], np.int64),
           "type": np.asarray(grp["particle_type"][...], np.int64),
           "width": np.full(n, w * box_kpc)}
    out["creation_time"] = ct
    out["pos"] = out["pos_box"] * box_kpc
    return out


def leaf_of(pos_box, lay, top):
    """The gas index of the active leaf holding each position (box units, wrapped into [0, 1)): the
    finest grid whose active region holds it, half-open."""
    q = np.mod(np.asarray(pos_box, float), 1.0)
    out = np.full(len(q), -1, np.int64)
    best = np.full(len(q), -1)
    top = np.asarray(top, int)
    for x in lay:
        lv, s, d = x["level"], x["start"], x["dims"]
        n_at = top * 2 ** lv
        ijk = np.floor(q * n_at).astype(np.int64) - s
        inside = ((ijk >= 0) & (ijk < d)).all(1) & (lv > best)
        if not inside.any():
            continue
        loc = ijk[inside]
        if lv == 0:
            g = loc + s
            flat = (g[:, 0] * top[1] + g[:, 1]) * top[2] + g[:, 2]
        else:
            flat = x["offset"] + (loc[:, 0] * d[1] + loc[:, 1]) * d[2] + loc[:, 2]
        out[inside] = flat
        best[inside] = lv
    if (out < 0).any():
        raise ValueError("a particle lies in no grid")
    return out


def _particles(sets, lay, top, gas):
    cat = {}
    for _, s in sets:
        for k, v in s.items():
            if k == "creation_time":
                continue
            cat.setdefault(k, []).append(v)
    if not cat:
        empty = {"pos": np.zeros((0, 3)), "vel": np.zeros((0, 3)), "mass": np.zeros(0),
                 "id": np.zeros(0, np.int64), "width": np.zeros(0)}
        return empty, {}
    a = {k: np.concatenate(v) for k, v in cat.items()}
    ct = [s["creation_time"] if s["creation_time"] is not None else np.full(len(s["id"]), np.nan)
          for _, s in sets]
    a["creation_time"] = np.concatenate(ct)
    if len(np.unique(a["id"])) != len(a["id"]):
        raise ValueError("a particle ID appears twice")
    bad = ~np.isin(a["type"], (DM_TYPE, TRACER_TYPE))
    if bad.any():
        raise ValueError(f"particle type {int(a['type'][bad][0])} is neither dark matter nor tracer")
    dm_sel, tr_sel = a["type"] == DM_TYPE, a["type"] == TRACER_TYPE
    dm = {k: a[k][dm_sel] for k in ("pos", "vel", "mass", "id", "width")}
    tr = {}
    if tr_sel.any():
        if np.isnan(a["creation_time"][tr_sel]).any():
            raise ValueError("tracers without the sticky flag attribute")
        ids, flags = enzo_tracer_flags(a["type"], a["id"], a["creation_time"])
        tr = {"id": ids, "flag": flags.astype(int), "pos": a["pos"][tr_sel],
              "mass": a["mass"][tr_sel], "cell": leaf_of(a["pos_box"][tr_sel], lay, top)}
    return dm, tr

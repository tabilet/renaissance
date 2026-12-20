"""The yt round trip (plan section 4, T1: "read a test dump with yt; totals match Enzo's own to
round-off"; Peter, 2026-12-20 09:59 UTC: "Write the checks"). Enzo's own numbers are read here
straight from what it wrote, without yt: the text hierarchy file (`<dump>.hierarchy`, one block
per grid: Grid = n, GridDimension, GridStartIndex, GridEndIndex, GridLeftEdge, GridRightEdge,
BaryonFileName, NumberOfParticles; New_Grid_WriteGrid.C:165-240 and the Pointer lines of the
hierarchy writer at 7409c9a) and each grid's group /Grid%08d in its HDF5 file
(New_Grid_WriteGrid.C:114, 148-150, 252), with h5py. Per grid: the level (from the cell width,
RefineBy 2), edges, every baryon field's sum over the active cells, and its particles' IDs and
positions, sorted by ID; and the leaf-cell mass of the whole dump, each cell weighed by
its volume and left out where a grid one level finer holds its centre. The same numbers through
yt (`collect.grids`, yt's per-grid particle fields, `collect.leaf_cells`) must match to
round-off. On the pancake (a periodic uniform grid) the last dump's leaf mass must also equal the
first dump's, read the same way, to 1e-10: what Enzo started with, conserved.

A dataset holding the whole grid with its ghost zones is cut to the active region; one holding
the active region is used as it is; any other shape is an error."""
import math
import os
import re

import numpy as np

GRID_KEYS = ("GridDimension", "GridStartIndex", "GridEndIndex", "GridLeftEdge", "GridRightEdge",
             "BaryonFileName", "NumberOfParticles", "Task")
RTOL = 1e-12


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
    return grids


def _active(a, g):
    """A grid dataset (z, y, x) as its active cells, (x, y, z)."""
    a = np.asarray(a)
    full = tuple(reversed(g["GridDimension"]))
    act = tuple(e - s + 1 for s, e in zip(reversed(g["GridStartIndex"]), reversed(g["GridEndIndex"])))
    if a.shape == full:
        s = [slice(i, j + 1) for i, j in zip(reversed(g["GridStartIndex"]), reversed(g["GridEndIndex"]))]
        a = a[tuple(s)]
    elif a.shape != act:
        raise ValueError(f"grid {g['id']}: dataset shape {a.shape}, expected {full} or {act}")
    return np.asarray(a, float).transpose(2, 1, 0)


def _particles(ids, pos):
    """A grid's particles as (IDs, positions) sorted by ID, for an exact comparison."""
    ids = np.asarray(ids, np.int64)
    pos = np.stack([np.asarray(p, float) for p in pos], axis=1)
    order = np.argsort(ids, kind="stable")
    return ids[order], pos[order]


def raw_totals(param_path, h5py, fields):
    """Enzo's own per-grid numbers and the leaf mass, read without yt."""
    base = os.path.dirname(param_path)
    grids = read_hierarchy(param_path)
    root_dx = None
    out, arrays = {}, {}
    for g in grids:
        left, right = np.array(g["GridLeftEdge"]), np.array(g["GridRightEdge"])
        n = np.array([e - s + 1 for s, e in zip(g["GridStartIndex"], g["GridEndIndex"])])
        dx = (right - left) / n
        root_dx = dx[0] if root_dx is None else root_dx
        rec = {"left": left, "right": right, "dims": n, "dx": dx,
               "level": int(round(math.log2(root_dx / dx[0]))), "fields": {},
               "n_particles": g["NumberOfParticles"]}
        if "BaryonFileName" in g:
            path = os.path.join(base, os.path.basename(g["BaryonFileName"]))
            with h5py.File(path, "r") as f:
                grp = f[f"Grid{g['id']:08d}"]
                for name in fields:
                    if name in grp:
                        a = _active(grp[name][...], g)
                        arrays[(g["id"], name)] = a
                        rec["fields"][name] = float(a.sum())
                if rec["n_particles"]:
                    rec["particles"] = _particles(
                        grp["particle_index"][...],
                        [grp[f"particle_position_{a}"][...] for a in "xyz"])
        out[g["id"]] = rec
    out_leaf = 0.0
    for gid, rec in out.items():
        rho = arrays.get((gid, "Density"))
        if rho is None:
            continue
        c = [rec["left"][d] + (np.arange(rec["dims"][d]) + 0.5) * rec["dx"][d] for d in range(3)]
        X, Y, Z = np.meshgrid(*c, indexing="ij")
        covered = np.zeros(rho.shape, bool)
        for other in out.values():
            if other["level"] == rec["level"] + 1:
                covered |= ((X >= other["left"][0]) & (X < other["right"][0]) & (Y >= other["left"][1])
                            & (Y < other["right"][1]) & (Z >= other["left"][2]) & (Z < other["right"][2]))
        out_leaf += float((rho[~covered] * np.prod(rec["dx"])).sum())
    return {"grids": out, "leaf_mass": out_leaf}


def yt_totals(ds, fields):
    """The same numbers through yt."""
    from experiments.stg04_3d.t1 import collect
    gl = collect.grids(ds, fields)
    out = {}
    for g, yg in zip(gl, ds.index.grids):
        rec = {"left": g["left"], "right": g["right"], "level": g["level"],
               "fields": {k: float(np.asarray(v).sum()) for k, v in g["fields"].items()},
               "n_particles": int(yg.NumberOfParticles)}
        if rec["n_particles"]:
            rec["particles"] = _particles(
                yg[("all", "particle_index")].d,
                [yg[("all", f"particle_position_{a}")].in_units("code_length").d for a in "xyz"])
        out[g["id"]] = rec
    lv = collect.leaf_cells(gl)
    return {"grids": out, "leaf_mass": float(lv["mass"].sum()) if "mass" in lv else 0.0}


def _close(a, b, rtol):
    return abs(a - b) <= rtol * max(1.0, abs(a), abs(b))


def _by_box(grids):
    """Grids keyed by level and edges, so that the two readers' grid numbering need not agree."""
    return {(r["level"], tuple(np.round(r["left"], 12)), tuple(np.round(r["right"], 12))): r
            for r in grids.values()}


def compare(raw, through_yt, expected_mass=None, rtol=RTOL, required=()):
    """Every grid's numbers equal to round-off, the same grids, each grid's particles the same
    IDs at the same positions, every required field on both paths, and the leaf mass; with
    expected_mass, the leaf mass against it too."""
    a, b = _by_box(raw["grids"]), _by_box(through_yt["grids"])
    if len(a) != len(raw["grids"]) or len(b) != len(through_yt["grids"]):
        return {"verdict": False, "why": "two grids share a level and edges"}
    if set(a) != set(b):
        return {"verdict": False, "why": "yt and the hierarchy file list different grids",
                "only_raw": sorted(set(a) - set(b))[:20], "only_yt": sorted(set(b) - set(a))[:20]}
    worst = 0.0
    for gid in sorted(a):
        x, y = a[gid], b[gid]
        if x["n_particles"] != y["n_particles"]:
            return {"verdict": False, "why": f"grid {gid}'s particle count differs"}
        if set(x["fields"]) != set(y["fields"]):
            return {"verdict": False, "why": f"grid {gid} has other fields through yt",
                    "raw": sorted(x["fields"]), "yt": sorted(y["fields"])}
        missing = [k for k in required if k not in x["fields"]]
        if missing:
            return {"verdict": False, "why": f"grid {gid} lacks required fields", "missing": missing}
        for k in x["fields"]:
            if not _close(x["fields"][k], y["fields"][k], rtol):
                return {"verdict": False, "why": f"grid {gid}'s {k} differs", "raw": x["fields"][k],
                        "yt": y["fields"][k]}
            worst = max(worst, abs(x["fields"][k] - y["fields"][k]) / max(1.0, abs(x["fields"][k])))
        if x["n_particles"]:
            (ia, pa), (ib, pb) = x["particles"], y["particles"]
            if not (np.array_equal(ia, ib) and pa.shape == pb.shape
                    and np.all(np.abs(pa - pb) <= rtol * np.maximum(1.0, np.abs(pa)))):
                return {"verdict": False, "why": f"grid {gid}'s particles differ in ID or position"}
    if not _close(raw["leaf_mass"], through_yt["leaf_mass"], rtol):
        return {"verdict": False, "why": "the leaf mass differs", "raw": raw["leaf_mass"],
                "yt": through_yt["leaf_mass"]}
    rec = {"verdict": True, "why": "yt's numbers equal Enzo's own to round-off", "worst": worst,
           "n_grids": len(a), "leaf_mass": raw["leaf_mass"]}
    if expected_mass is not None and not _close(raw["leaf_mass"], expected_mass, 1e-10):
        rec.update(verdict=False, why="the dump's leaf mass is not the mass the run started with",
                   expected=expected_mass)
    return rec


CORE_FIELDS = ("Density", "TotalEnergy", "x-velocity", "y-velocity", "z-velocity")
# What Grid_Group_ReadGrid.C opens for every grid with particles at 7409c9a (lines 86-88, 739,
# 768); particle_type and the attributes (790-880) depend on the run's settings, so they enter
# the schema through the calibration dump.
CORE_PARTICLES = tuple(f"particle_position_{a}" for a in "xyz") + tuple(
    f"particle_velocity_{a}" for a in "xyz") + ("particle_mass", "particle_index")


def grid_datasets(param_path, h5py):
    """The schema dump_inventory requires, calibrated from the run's cycle-0 dump: the gas
    datasets of its first grid, and the particle datasets of its first grid with particles (the
    readers' own set, CORE_PARTICLES, when no grid there has any)."""
    base = os.path.dirname(param_path)
    grids = read_hierarchy(param_path)

    def names(g):
        with h5py.File(os.path.join(base, os.path.basename(g["BaryonFileName"])), "r") as f:
            return tuple(f[f"Grid{g['id']:08d}"].keys())
    gas = tuple(sorted(k for k in names(grids[0]) if not k.startswith("particle_")))
    with_p = next((g for g in grids if g["NumberOfParticles"]), None)
    part = (tuple(sorted(k for k in names(with_p) if k.startswith("particle_")))
            if with_p else CORE_PARTICLES)
    return {"fields": gas, "particles": part}


def dump_inventory(param_path, h5py, ranks, required, cycle=None):
    """Every rank's part of one dump, against `required` (grid_datasets, from the run's cycle-0
    dump). The parameter file's InitialCycleNumber must be `cycle` when given. The hierarchy
    must list grids 1 to N, each once, each naming its Task; each grid's data file must be
    exactly `<dump>.cpu<Task>` for this dump's own name, and hold the grid's group /Grid%08d with
    every gas field (which must include CORE_FIELDS), each read whole, of the grid's shape (with
    or without ghost zones) and finite; a grid with particles must hold every particle dataset
    (which must include CORE_PARTICLES), each one-dimensional with one value per particle,
    finite, particle_index of integers; no particle ID may appear twice in the dump; and every
    rank 0 to ranks - 1 must have written at least one grid. This is the data the pinned reader
    opens for these settings; that Enzo restarts from it is the reload's test."""
    fields, part = tuple(required["fields"]), tuple(required["particles"])

    def fail(why, bad=()):
        return {"verdict": False, "why": why, "bad": list(bad)[:20], "ranks_missing": [],
                "n_grids": 0}
    if not set(CORE_FIELDS) <= set(fields) or not set(CORE_PARTICLES) <= set(part):
        return fail("the calibrated schema lacks a core dataset",
                    sorted((set(CORE_FIELDS) - set(fields)) | (set(CORE_PARTICLES) - set(part))))
    base, stem = os.path.dirname(param_path), os.path.basename(param_path)
    try:
        grids = read_hierarchy(param_path)
        header = None
        with open(param_path) as f:
            for line in f:
                m = re.match(r"\s*InitialCycleNumber\s*=\s*(\S+)", line)
                if m:
                    header = int(m.group(1))
    except (OSError, ValueError) as e:
        return fail(f"the hierarchy or parameter file: {e}")
    if cycle is not None and header != cycle:
        return fail(f"the parameter file says cycle {header}, OutputLog {cycle}")
    tasks, bad, ids = set(), [], []
    gids = [g["id"] for g in grids]
    if sorted(gids) != list(range(1, len(gids) + 1)):
        bad.append(f"grid numbers {sorted(gids)[:10]} are not 1 to {len(gids)}, each once")
    for g in grids:
        t = g["Task"]
        tasks.add(t)
        name = os.path.basename(g.get("BaryonFileName", ""))
        if not (0 <= t < ranks) or name != f"{stem}.cpu{t:04d}":
            bad.append(f"grid {g['id']}: Task {t}, file {name or 'none'}")
            continue
        try:
            with h5py.File(os.path.join(base, name), "r") as f:
                grp = f[f"Grid{g['id']:08d}"]
                for field in fields:
                    a = _active(grp[field][...], g)
                    if not np.all(np.isfinite(a)):
                        raise ValueError(f"{field} is not finite")
                n = g["NumberOfParticles"]
                if n:
                    for k in part:
                        a = np.asarray(grp[k][...])
                        if a.shape != (n,):
                            raise ValueError(f"{k} has shape {a.shape} for {n} particles")
                        if k == "particle_index":
                            if not np.issubdtype(a.dtype, np.integer):
                                raise ValueError(f"particle_index is {a.dtype}")
                            ids.append(a.astype(np.int64))
                        elif np.issubdtype(a.dtype, np.floating) and not np.all(np.isfinite(a)):
                            raise ValueError(f"{k} is not finite")
        except Exception as e:
            bad.append(f"grid {g['id']}: {type(e).__name__}: {e} in {name}")
    if ids:
        allids = np.concatenate(ids)
        if len(np.unique(allids)) != len(allids):
            bad.append(f"{len(allids) - len(np.unique(allids))} particle IDs appear twice")
    missing = sorted(set(range(ranks)) - tasks)
    ok = not bad and not missing
    return {"verdict": ok, "why": "every rank's grids are complete in its own file" if ok else
            "a grid or a rank's part of the dump is missing or incomplete", "bad": bad[:20],
            "ranks_missing": missing, "n_grids": len(grids), "cycle": header}


def round_trip(param_path, h5py, ds=None, fields=None, expected_mass=None, required=()):
    from experiments.stg04_3d.t1 import collect
    fields = fields or collect.FIELDS
    ds = ds if ds is not None else collect.load(param_path)
    return compare(raw_totals(param_path, h5py, fields), yt_totals(ds, fields),
                   expected_mass=expected_mass, required=required)

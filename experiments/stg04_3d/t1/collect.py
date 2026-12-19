"""Reads what T1's judges need from Enzo dumps (prep plan §5 item 1: yt and h5py are tested on
yixin in T1, inside the approved venv). Everything returned is a plain dict of NumPy arrays in
Enzo's code units, so `t1/evaluate.py` and the judges are tested here on synthetic dicts; this
module's yt calls are exercised only on yixin, on T1's real dumps.

Leaf cells are the cells no finer grid covers (each grid's child mask), which is what the
conservation sums use (`judge.shared_face_conservation`). Tracers are particles of type 3; the
patch's flag is attribute 0, written as creation_time (readers/hdf5.py). Each tracer is placed
in the leaf cell that holds it, found from the finest grid containing it."""
import os

import numpy as np

from experiments.stg04_3d.readers import hdf5

FIELDS = ("Density", "GasEnergy", "TotalEnergy", "x-velocity", "y-velocity", "z-velocity",
          "Floor_Colour", "T1_Colour")


def load(path):
    import yt  # the approved venv on yixin
    return yt.load(path)


def _grid_arrays(g, names):
    out = {}
    for n in names:
        if ("enzo", n) in g.ds.field_list:
            out[n] = np.asarray(g[("enzo", n)].d, float)
    return out


def grids(ds, names=FIELDS):
    """Every grid's active cells, raw, with its level, edges, cell width and child mask."""
    out = []
    for g in ds.index.grids:
        out.append({"id": int(g.id), "level": int(g.Level),
                    "left": np.asarray(g.LeftEdge.in_units("code_length").d, float),
                    "right": np.asarray(g.RightEdge.in_units("code_length").d, float),
                    "dx": np.asarray(g.dds.in_units("code_length").d, float),
                    "leaf": np.asarray(g.child_mask, bool), "fields": _grid_arrays(g, names)})
    return out


def leaf_cells(grid_list):
    """The leaf cells of all grids as flat arrays, with cell mass rho dV and phi = rho phi / rho."""
    parts = {k: [] for k in ("level", "volume", "x", "y", "z", "grid", "index")}
    fields = {}
    for g in grid_list:
        m = g["leaf"]
        n = m.shape
        vol = float(np.prod(g["dx"]))
        idx = np.nonzero(m.ravel())[0]
        i, j, k = np.unravel_index(idx, n)
        parts["level"].append(np.full(idx.size, g["level"]))
        parts["volume"].append(np.full(idx.size, vol))
        parts["x"].append(g["left"][0] + (i + 0.5) * g["dx"][0])
        parts["y"].append(g["left"][1] + (j + 0.5) * g["dx"][1])
        parts["z"].append(g["left"][2] + (k + 0.5) * g["dx"][2])
        parts["grid"].append(np.full(idx.size, g["id"]))
        parts["index"].append(idx)
        for name, a in g["fields"].items():
            fields.setdefault(name, []).append(np.asarray(a).ravel()[idx])
    out = {k: (np.concatenate(v) if v else np.zeros(0)) for k, v in parts.items()}
    for name, v in fields.items():
        out[name] = np.concatenate(v)
    if "Density" in out:
        out["mass"] = out["Density"] * out["volume"]
        for col, key in (("Floor_Colour", "phi"), ("T1_Colour", "colour")):
            if col in out:
                out[key] = out[col] / out["Density"]
    return out


def tracer_cells(grid_list, pos):
    """For each position, the (grid id, flat index) of the leaf cell holding it: the finest
    grid whose active region contains it, at that grid's own cell. -1 where none holds it."""
    pos = np.asarray(pos, float).reshape(-1, 3)
    gid = np.full(len(pos), -1)
    cell = np.full(len(pos), -1)
    lev = np.full(len(pos), -1)
    for g in sorted(grid_list, key=lambda g: g["level"]):
        inside = np.all((pos >= g["left"]) & (pos < g["right"]), axis=1) & (g["level"] > lev)
        if not inside.any():
            continue
        ijk = np.floor((pos[inside] - g["left"]) / g["dx"]).astype(int)
        n = np.asarray(g["leaf"].shape)
        ijk = np.clip(ijk, 0, n - 1)
        flat = np.ravel_multi_index(ijk.T, tuple(n))
        w = np.nonzero(inside)[0]
        gid[w], cell[w], lev[w] = g["id"], flat, g["level"]
    return gid, cell


def particles(ds):
    ad = ds.all_data()
    t = np.asarray(ad[("all", "particle_type")].d, int)
    ids = np.asarray(ad[("all", "particle_index")].d, np.int64)
    ct = np.asarray(ad[("all", hdf5.ENZO_FLAG_DATASET)].d, float)
    pos = np.stack([np.asarray(ad[("all", f"particle_position_{a}")].in_units("code_length").d)
                    for a in "xyz"], axis=1)
    sel = t == hdf5.ENZO_TRACER_TYPE
    order = np.argsort(ids[sel], kind="stable")
    return {"id": ids[sel][order], "flag": (ct[sel] >= hdf5.FLAG_AT_LEAST)[order],
            "pos": pos[sel][order]}


def read_t1diag(param_path):
    """The diagnostic build's running totals written with a dump (<parameter file>.t1diag)."""
    out = {}
    with open(param_path + ".t1diag") as f:
        for line in f:
            if "=" in line:
                k, v = (s.strip() for s in line.split("=", 1))
                out[k] = int(v) if k == "CycleNumber" else float(v)
    need = {"CycleNumber", "Time", "T1ClipEuler", "T1ClipFluxCorrection", "T1ClipFaceStates",
            "T1ColourMarkedMass", "T1ClipFluxLeft", "T1ClipFluxRight", "T1ClipFluxCounted",
            "T1ClipFluxExcluded"}
    if not need <= set(out):
        raise ValueError(f"{param_path}.t1diag lacks {sorted(need - set(out))}")
    return out


def dump_paths(run_dir, name="DD"):
    """The parameter files of a run's dumps, in cycle order (DataDumpDir DD, DataDumpName DD)."""
    out = []
    for d in sorted(os.listdir(run_dir)):
        p = os.path.join(run_dir, d, d)
        if d.startswith(name) and os.path.isfile(p):
            out.append(p)
    return out


def read_dump(param_path, names=FIELDS, diag=False):
    """One dump as plain arrays: grids, leaf cells, tracers with their leaf cells, the time and
    cycle, and for the diagnostic build its running totals."""
    ds = load(param_path)
    gl = grids(ds, names)
    tr = particles(ds)
    gid, cell = tracer_cells(gl, tr["pos"])
    tr.update(grid=gid, cell=cell)
    out = {"path": param_path, "time": float(ds.current_time.in_units("code_time").d),
           "cycle": int(ds.parameters.get("InitialCycleNumber", -1)), "grids": gl,
           "leaf": leaf_cells(gl), "tracers": tr,
           "redshift": float(getattr(ds, "current_redshift", float("nan")))}
    if diag:
        out["t1diag"] = read_t1diag(param_path)
    return out

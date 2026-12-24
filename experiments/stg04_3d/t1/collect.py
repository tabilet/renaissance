"""Reads what T1's judges need from Enzo dumps (prep plan §5 item 1: yt and h5py are tested on
yixin in T1, inside the approved venv). Everything returned is a plain dict of NumPy arrays in
Enzo's code units, so `t1/evaluate.py` and the judges are tested here on synthetic dicts; this
module's yt calls are exercised only on yixin, on T1's real dumps.

Leaf cells are the cells no finer grid covers (each grid's child mask), which is what the
conservation sums use (`judge.shared_face_conservation`). Tracers are particles of type 3; the
patch's flag is attribute 0, written as creation_time (readers/hdf5.py). Each tracer is placed
in the leaf cell that holds it, found from the finest grid containing it, and its stored grid
and rank are read separately from each grid's own particle records."""
import os
import re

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


def grid_task(g):
    """The rank that wrote a grid, from its data file's name (<dump>.cpuNNNN, New_Grid_WriteGrid.C:
    140-146), or -1 where the name does not show it."""
    m = re.search(r"\.cpu(\d+)$", str(getattr(g, "filename", "") or ""))
    return int(m.group(1)) if m else -1


def grids(ds, names=FIELDS):
    """Every grid's active cells, raw, with its level, edges, cell width, child mask and the rank
    that wrote it."""
    out = []
    for g in ds.index.grids:
        out.append({"id": int(g.id), "level": int(g.Level), "task": grid_task(g),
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


def wrap_periodic(pos, left, right, periodic):
    """Positions wrapped by whole periods into [left, right) on each periodic axis (the floor
    patch's FloorHistoryWrap, source notes §42). A run with one root grid never wraps its
    particles, so on one rank a tracer's stored position can be several periods outside."""
    pos = np.array(pos, float, copy=True).reshape(-1, 3)
    for a in range(3):
        if not periodic[a]:
            continue
        lo, hi = float(left[a]), float(right[a])
        w = hi - lo
        x = pos[:, a]
        out = (x >= hi) | (x < lo)
        x[out] -= w * np.floor((x[out] - lo) / w)
        x[x >= hi] = lo
        x[x < lo] = lo
    return pos


def _native_particle_ids(g):
    """The grid's particle types and indices straight from its own HDF5 group, as integers,
    before yt converts anything (Dots' 07:47 UTC review); None where the grid names no file
    (a test's stand-in grid). A file or group that is named but cannot be read raises."""
    fn = getattr(g, "filename", None)
    if not fn:
        return None
    import h5py
    with h5py.File(fn, "r") as h:
        grp = h[f"Grid{int(g.id):08d}"]
        out = []
        for name in ("particle_type", "particle_index"):
            d = grp[name]
            if d.dtype.kind not in "iu":
                raise ValueError(f"grid {int(g.id)}: {name} is stored as {d.dtype}, not integers")
            out.append(np.asarray(d[()], np.int64))
    return out


def particles(ds):
    """Tracers by ID; empty where the dump holds no particles (the streaming problem has none).
    Read grid by grid from each grid's own particle records, not through a region: a region
    leaves out particles stored outside the domain, and on one rank Enzo never wraps them
    (source notes §42), so 1,552 of 12,288 tracers went missing by t = 2 in the rehearsal.
    Positions are wrapped into the domain on periodic axes."""
    if ("all", "particle_type") not in ds.field_list:
        held = sum(int(getattr(g, "NumberOfParticles", 0)) for g in ds.index.grids)
        if held:
            # Dots' 07:47 UTC review: no particle fields while the grids record particles is a
            # broken read, not an empty one
            raise ValueError(f"the dump records {held} particles but no particle_type field")
        e = np.zeros(0)
        return {"id": e.astype(np.int64), "flag": e.astype(bool), "pos": np.zeros((0, 3)),
                "pos_raw": np.zeros((0, 3)), "out_of_domain": 0}
    t, ids, ct, pos = [], [], [], []
    for g in ds.index.grids:
        n = int(getattr(g, "NumberOfParticles", 0))
        if not n:
            continue
        native = _native_particle_ids(g)
        gt = np.asarray(g[("all", "particle_type")].d)
        gi = np.asarray(g[("all", "particle_index")].d)
        # in code units: yt gives creation_time in seconds (the collapse's TimeUnits is 1e15)
        gc = np.asarray(g[("all", hdf5.ENZO_FLAG_DATASET)].in_units("code_time").d, float)
        gp = np.stack([np.asarray(g[("all", f"particle_position_{a}")].in_units("code_length").d,
                                  float) for a in "xyz"], axis=1)
        # the grid's own records, checked before anything is converted (Dots' 05:41 UTC
        # review, item 5)
        if not (len(gt) == len(gi) == len(gc) == len(gp) == n):
            raise ValueError(f"grid {int(g.id)}: particle datasets of lengths "
                             f"{len(gt)}, {len(gi)}, {len(gc)}, {len(gp)}; it records {n}")
        for name, a in (("type", gt), ("index", gi)):
            if not (np.all(np.isfinite(a)) and np.all(a == np.round(a)) and np.all(np.abs(a) < 2 ** 53)):
                raise ValueError(f"grid {int(g.id)}: a particle {name} is not an exact integer")
        if not np.all(np.isfinite(gp)):
            raise ValueError(f"grid {int(g.id)}: a particle position is not finite")
        if native is not None:
            nt, ni = native
            if not (np.array_equal(nt, gt) and np.array_equal(ni, gi)):
                raise ValueError(f"grid {int(g.id)}: the particle types or indices yt read differ "
                                 f"from the grid's own HDF5 records")
        tr = gt == hdf5.ENZO_TRACER_TYPE
        code = np.isclose(gc, hdf5.ENZO_UNFLAGGED, rtol=1e-12, atol=0) | \
            np.isclose(gc, hdf5.ENZO_FLAGGED, rtol=1e-12, atol=0)
        bad = tr & ~code
        if bad.any():
            raise ValueError(f"grid {int(g.id)}: a tracer's flag is {gc[bad][0]!r}, neither "
                             f"{hdf5.ENZO_UNFLAGGED} nor {hdf5.ENZO_FLAGGED}")
        t.append(gt.astype(int))
        ids.append(gi.astype(np.int64))
        ct.append(gc)
        pos.append(gp)
    if not t:
        e = np.zeros(0)
        return {"id": e.astype(np.int64), "flag": e.astype(bool), "pos": np.zeros((0, 3)),
                "pos_raw": np.zeros((0, 3)), "out_of_domain": 0}
    t, ids, ct, raw = (np.concatenate(t), np.concatenate(ids), np.concatenate(ct),
                       np.concatenate(pos))
    lo = ds.domain_left_edge.in_units("code_length").d
    hi = ds.domain_right_edge.in_units("code_length").d
    pos = wrap_periodic(raw, lo, hi, ds.periodicity)
    sel = t == hdf5.ENZO_TRACER_TYPE
    tid = ids[sel]
    uniq, counts = np.unique(tid, return_counts=True)
    if np.any(counts > 1):
        raise ValueError(f"tracer {int(uniq[counts > 1][0])} is stored {int(counts.max())} times")
    order = np.argsort(tid, kind="stable")
    out = np.any((raw[sel] < lo) | (raw[sel] >= hi), axis=1)
    fixed = ~np.asarray(ds.periodicity, bool)
    if fixed.any() and np.any(((pos[sel] < lo) | (pos[sel] >= hi))[:, fixed]):
        raise ValueError("a tracer lies outside the domain on an axis that is not periodic")
    return {"id": tid[order], "flag": (ct[sel] >= hdf5.FLAG_AT_LEAST)[order],
            "pos": pos[sel][order], "pos_raw": raw[sel][order], "out_of_domain": int(out.sum())}


def stored_owners(ds, ids):
    """For each tracer ID (sorted, as `particles` returns them): the grid whose own particle
    records hold it, and the rank that wrote that grid, read grid by grid (not placed by
    position). -1 where no grid holds it; an ID held by two grids raises."""
    ids = np.asarray(ids, np.int64)
    grid = np.full(len(ids), -1)
    task = np.full(len(ids), -1)
    seen = np.zeros(len(ids), bool)
    for g in ds.index.grids:
        if not int(getattr(g, "NumberOfParticles", 0)):
            continue
        t = np.asarray(g[("all", "particle_type")].d, int)
        gi = np.asarray(g[("all", "particle_index")].d, np.int64)[t == hdf5.ENZO_TRACER_TYPE]
        k = np.searchsorted(ids, gi)
        ok = (k < len(ids)) & (ids[np.minimum(k, len(ids) - 1)] == gi)
        k = k[ok]
        if seen[k].any():
            raise ValueError(f"a tracer ID is stored on two grids (grid {int(g.id)})")
        seen[k] = True
        grid[k], task[k] = int(g.id), grid_task(g)
    return grid, task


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
            "T1ClipFluxExcluded", "T1FlushRemoved"}
    if not need <= set(out):
        raise ValueError(f"{param_path}.t1diag lacks {sorted(need - set(out))}")
    return out


def output_log(run_dir):
    """Every dump Enzo logged as written, in the order written: (path, cycle, time). Enzo appends
    "DATASET WRITTEN <name> <cycle> <time> ..." to OutputLog for each data, CPU-time and redshift
    output (Group_WriteAllData.C:995-1000), so redshift outputs (RD, file RD) are found as well as
    data dumps (DD); a run's final data dump is written only if its last cycle wrote nothing
    (EvolveHierarchy.C:762-773). A logged dump whose parameter file is missing raises."""
    log = os.path.join(run_dir, "OutputLog")
    if not os.path.exists(log):
        return []
    out = []
    with open(log) as f:
        for line in f:
            w = line.split()
            if len(w) < 5 or w[:2] != ["DATASET", "WRITTEN"]:
                continue
            p = os.path.normpath(os.path.join(run_dir, w[2]))
            if not os.path.isfile(p):
                raise ValueError(f"OutputLog names {w[2]}, which is not in {run_dir}")
            out.append((p, int(w[3]), float(w[4])))
    return out


def dump_paths(run_dir, redshift_prefix="RD"):
    """The parameter files of a run's samples, one per cycle, in the order written: from
    OutputLog. Where a data dump and a redshift output share a cycle (the same state), the
    redshift output is kept."""
    by_cycle = {}
    order = []
    for p, cycle, _ in output_log(run_dir):
        if cycle not in by_cycle:
            order.append(cycle)
            by_cycle[cycle] = p
        elif os.path.basename(p).startswith(redshift_prefix):
            by_cycle[cycle] = p
    return [by_cycle[c] for c in order]


def strict_dump_paths(run_dir):
    """Every parameter file OutputLog lists, one entry per logged row, in the order written, with
    nothing merged: for HS-20 to HS-22, whose check refuses two dumps at one cycle itself
    (t1/leaf_record.dumps_by_cycle). A row naming a file already listed fails here."""
    out = []
    for p, cycle, _ in output_log(run_dir):
        if p in out:
            raise ValueError(f"OutputLog lists {p} twice")
        out.append(p)
    return out


def read_dump(param_path, names=FIELDS, diag=False):
    """One dump as plain arrays: grids, leaf cells, tracers with their leaf cells, the time and
    cycle, and for the diagnostic build its running totals."""
    ds = load(param_path)
    gl = grids(ds, names)
    tr = particles(ds)
    gid, cell = tracer_cells(gl, tr["pos"])
    sg, st = stored_owners(ds, tr["id"])
    tr.update(grid=gid, cell=cell, stored_grid=sg, stored_task=st)
    out = {"path": param_path, "time": float(ds.current_time.in_units("code_time").d),
           "cycle": int(ds.parameters.get("InitialCycleNumber", -1)), "grids": gl,
           "leaf": leaf_cells(gl), "tracers": tr,
           "redshift": float(getattr(ds, "current_redshift", float("nan")))}
    if diag:
        out["t1diag"] = read_t1diag(param_path)
    return out


# ------------------------------------------------------------------ step 7: the dump model's inputs

_CPU_LINE = re.compile(r"CPUTime-output: Frac = (\S+), Current = (\S+) \((\S+)\), "
                       r"Stop = (\S+), Last = (\S+)")
_TOPGRID = re.compile(r"TopGrid dt = (\S+)\s+time = (\S+)\s+cycle = (\d+)(?:\s+z = (\S+))?")


def enzo_cycles(log_path):
    """Each root cycle's CPUTime and LastCycleCPUTime as CheckForOutput used them, from the -d
    lines it prints after the cycle's sample (CheckForOutput.C:130-135, stdout), the first being
    the call before the loop (cycle 0, EvolveHierarchy.C:258), and whether that call wrote a
    CPU-time dump (its "CPUtime-based output!" line, 139, next on the same stream); and each
    cycle's redshift before its step, from EvolveHierarchy's line at the top of the cycle
    (463-471, stderr). Each stream is in order on its own, so the two are not interleaved but
    bound by count: the top-of-cycle lines must number the cycles 0, 1, ..., n - 1 with none
    missing, and the CheckForOutput lines must be exactly n + 1, line k being cycle k. A log
    that breaks this is refused. Also whether Enzo said it stopped on the CPU time limit (580)."""
    cpu, tops, stopped_cpu = [], [], False
    with open(log_path, errors="replace") as f:
        for line in f:
            m = _CPU_LINE.search(line)
            if m:
                cpu.append({"cpu": float(m.group(3)), "last": float(m.group(5)),
                            "stop": float(m.group(4)), "fired": False})
            elif "CPUtime-based output!" in line:
                if not cpu or cpu[-1]["fired"]:
                    raise ValueError(f"{log_path}: a CPU-time output line with no cycle line before it")
                cpu[-1]["fired"] = True
            m = _TOPGRID.search(line)
            if m:
                tops.append((int(m.group(3)), None if m.group(4) is None else float(m.group(4))))
            if "Stopping on CPU time limit." in line:
                stopped_cpu = True
    if not cpu:
        raise ValueError(f"{log_path}: no CheckForOutput lines (was Enzo run with -d?)")
    if [c for c, _ in tops] != list(range(len(tops))):
        raise ValueError(f"{log_path}: the top-of-cycle lines do not number the cycles 0, 1, ...")
    if len(cpu) != len(tops) + 1:
        raise ValueError(f"{log_path}: {len(cpu)} CheckForOutput lines for {len(tops)} cycles")
    cycles = [dict(c, cycle=k) for k, c in enumerate(cpu)]
    z_before = {c + 1: z for c, z in tops if z is not None}
    return {"cycles": cycles, "z_before": z_before, "stopped_on_cpu": stopped_cpu}


def cpu_decisions(run_dir, ranks):
    """The diagnostic build's T1CPUDecisionLog (CheckForOutput.C): for each rank 0 to ranks - 1,
    its lines "CPUDUMP cycle own decided cpu last stop", in order. A rank with no file raises."""
    out = {}
    for r in range(ranks):
        path = os.path.join(run_dir, f"t1cpu.{r:04d}.txt")
        rows = []
        with open(path) as f:
            for line in f:
                w = line.split()
                if len(w) != 7 or w[0] != "CPUDUMP":
                    raise ValueError(f"{path}: malformed line {line.strip()!r}")
                rows.append({"cycle": int(w[1]), "own": int(w[2]), "decided": int(w[3]),
                             "cpu": float(w[4]), "last": float(w[5]), "stop": float(w[6])})
        out[r] = rows
    return out


def finished_cycle(run_dir):
    """The cycle Enzo's root wrote to RunFinished at a clean end ("Finished on cycle N",
    EvolveHierarchy.C:788-792); None when the file is missing or says something else."""
    try:
        with open(os.path.join(run_dir, "RunFinished")) as f:
            m = re.match(r"\s*Finished on cycle (\d+)\s*$", f.read())
    except OSError:
        return None
    return int(m.group(1)) if m else None


def log_says(log_path, text):
    with open(log_path, errors="replace") as f:
        return any(text in line for line in f)


def param_value(param_path, key):
    """One key's value from an Enzo parameter file, as text (the last line that sets it)."""
    out = None
    with open(param_path) as f:
        for line in f:
            if "=" in line and line.split("=", 1)[0].strip() == key:
                out = line.split("=", 1)[1].strip()
    if out is None:
        raise ValueError(f"{param_path} does not set {key}")
    return out


def evtime(run_dir):
    """Enzo's Evtime file (EvolveHierarchy.C:696-702): per root cycle the time in EvolveLevel,
    in the rebuild and in the whole loop iteration (output included), seconds."""
    out = []
    path = os.path.join(run_dir, "Evtime")
    if not os.path.exists(path):
        return out
    with open(path) as f:
        for line in f:
            w = line.split()
            if len(w) == 4:
                out.append({"cycle": int(w[0]), "level_s": float(w[1]), "rebuild_s": float(w[2]),
                            "loop_s": float(w[3])})
    return out

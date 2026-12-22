"""HS-19, the reducer on the real pancake (plan section 4, T1; source notes §37; Peter, 2026-12-22
08:33 UTC: "Write the reader now"; revised for Dots' 14:49 UTC reviews of 9c5c6e6 and 4fa1679).

The 8-rank pancake, every dump OutputLog lists (the strict route), each read by the Enzo snapshot
reader (readers/enzo.py) in the run's own configured mode (a test mode: no chemistry). Fixed
before any native output is seen:

(i)   Identity and the series. The runner writes a record of the leg's outputs as soon as Enzo
      exits (output_record: each OutputLog row's path and cycle, its parameter and hierarchy files'
      SHA-256, its dataset and simulation UUIDs), bound to the attempt, the patched build and the
      run's parameter file. The judge requires that record to name this attempt, build and file;
      OutputLog and every file to be as recorded; dataset UUIDs present and unique, one
      simulation, cycles strictly increasing and redshifts strictly decreasing; and exactly the
      intended schedule from the run's own parameters (the cycle-0 dump, one dump within one
      expansion step after each listed redshift, the last at the final redshift, nothing else).
      The reader is given the recorded simulation UUID, never one taken from the dumps judged.
(a)   Native data, read independently of the reader (native_grids: its own hierarchy parse, ghost
      cut, lattice indices and units): every active cell of every grid against the snapshot's
      cell at the same level and lattice index (mass, the three velocities, Enzo's written
      Temperature), each snapshot cell matched exactly once; every particle by ID, type and
      position.
(b)   The reader's temperature against Enzo's written Temperature (OutputTemperature = 1, in
      COMMON) to 1e-6 relative in every cell, the 1 K minimum included on both; the dump's own
      parameters must say OutputTemperature = 1.
(c)   The reducer and the reference pass: each checked against the required schema and the
      dump's tracer IDs before they are compared as the driver compares them; chemistry must be
      reported unavailable on both (this dump has none), with no core or label results and no
      non-finite tracer value, and the dark-matter population known empty.
(d)   The analytic Zel'dovich pancake at every scheduled output before the caustic (z > z_c),
      at each tracer's leaf cell, with normalizations independent of the dumps:
      - the volume-weighted mean nH against the physical mean X Omega_b rho_crit (1 + z)^3 / m_p
        (CODATA G and m_p, not Enzo's units) within 1e-3;
      - the cell's density contrast nH / that physical mean against the analytic cell average,
        (q(x + dx/2) - q(x - dx/2)) / dx from x = q - A sin(kq) / k, within 5% (the verdict);
        the centre-sampled contrast 1 / (1 - A cos kq(x)) is reported beside it, with the
        analytic difference between the two (about 1.2% at z = 2 for 32 zones);
      - the cell's temperature against the adiabat Enzo starts the pancake on
        (Grid_ZeldovichPancakeInitializeGrid.C:174-175): Mu x T_init x ((1 + z) / (1 + z_i))^(3
        (gamma - 1)) x contrast^(gamma - 1), within 5% where that model is at least 2 K (the
        unclamped channel); where the model is below 1 K the written value must be exactly
        Enzo's 1 K minimum; between 1 and 2 K the cell is excluded; the counts are reported, and
        the unclamped channel must not be empty;
      - each tracer's position against x(q) at its q from the first dump, within 0.1 cell
        (HS-06's provisional pass).
      Provisional pass: 5%, fixed here before T1. Worst errors are reported with their tracer,
      cell and redshift.

The reducer needs a floor provenance and a run identity that stage A has not frozen; HS-19 builds
an in-memory test provenance (TEST_PROVENANCE) from the run's own threshold and the attempt's
binding. It cannot pass the production entry (readers/floor.from_t1_bytes and load require a
completed stage B record with the patch accepted). HS-19 checks root tiling, the tracer path and
the two programs on a gas-only root grid; AMR refinement, dark matter and chemistry keep their
own native tests."""
import hashlib
import json
import math
import os
import re

import numpy as np

TOL_T = 1e-6
TOL_NATIVE = 1e-12
TOL_MEAN = 1e-3
TOL_ANALYTIC = 0.05            # provisional, fixed before T1 (source notes §37)
TOL_POSITION = 0.1             # cells, HS-06's provisional position pass
T_UNCLAMPED = 2.0              # K: the model's lower bound for the adiabat test
T_MIN = 1.0                    # K: Enzo's minimum (Grid_ComputeTemperatureField.C:141)
STEP = 0.0101                  # one expansion step (CosmologyMaxExpansionRate 0.01), as stages.covers
TEST_PROVENANCE = "HS-19 test provenance, in memory only; not a T1 stage B record"
# CODATA 2018, independent of Enzo's units
G_CGS = 6.67430e-8
MPC_CM = 3.0856775814913673e24
M_P = 1.67262192369e-24
MSUN_ENZO = 1.9891e33          # the unit the snapshot's masses are in (phys_constants.h)

TRACER_REQUIRED = ("cell", "leaf", "flag", "pos", "nH", "T", "phi", "level", "affected", "region",
                   "region_terms", "mass")
CHEM_FIELDS = ("e1", "label", "xH2", "xe")
SINGLE_KEYS = ("inventory", "floor", "run", "weight", "region", "chemistry", "p2")


def sha_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def _params(path):
    out = {}
    with open(path) as f:
        for line in f:
            if "=" in line:
                k, v = (s.strip() for s in line.split("=", 1))
                out.setdefault(k, v)
    return out


def output_record(run_dir, attempt, build_sha256, param_path):
    """The leg's outputs as the runner sees them when Enzo exits, written into the stage record
    before any judging."""
    from experiments.stg04_3d.t1 import collect
    manifest, manifest_sha = attempt
    rows = []
    for p, cycle, _ in collect.output_log(run_dir):
        pp = _params(p)
        rows.append({"path": os.path.normpath(p), "cycle": int(cycle), "param_sha256": sha_file(p),
                     "hierarchy_sha256": sha_file(p + ".hierarchy"),
                     "dataset_uuid": pp.get("MetaDataDatasetUUID"),
                     "simulation_uuid": pp.get("MetaDataSimulationUUID"),
                     "redshift": float(pp["CosmologyCurrentRedshift"])})
    return {"attempt_id": manifest["attempt_id"], "attempt_sha256": manifest_sha,
            "build_sha256": build_sha256, "param_sha256": sha_file(param_path), "outputs": rows}


def schedule(params):
    """The outputs the run's own parameters ask for."""
    listed = sorted((float(v) for k, v in params.items() if k.startswith("CosmologyOutputRedshift[")),
                    reverse=True)
    return {"z_init": float(params["CosmologyInitialRedshift"]), "listed": listed,
            "z_final": float(params["CosmologyFinalRedshift"])}


def _after(z, x):
    return z - STEP * (1 + z) <= x <= z * (1 + 1e-9) + 1e-9


def check_series(record, paths, attempt, build_sha256, param_path, sched):
    """(i): the dumps against the write-time record and the intended schedule."""
    if not record:
        return {"verdict": False, "why": "no write-time output record"}
    why = []
    manifest, manifest_sha = attempt
    if (record.get("attempt_id"), record.get("attempt_sha256")) != (manifest["attempt_id"], manifest_sha):
        why.append("the output record names another attempt")
    if record.get("build_sha256") != build_sha256:
        why.append("the output record names another build")
    if record.get("param_sha256") != sha_file(param_path):
        why.append("the run's parameter file is not the one recorded")
    rows = record.get("outputs", [])
    if [r["path"] for r in rows] != [os.path.normpath(p) for p in paths]:
        why.append("OutputLog does not list the recorded outputs")
    for r in rows:
        if not (os.path.exists(r["path"]) and os.path.exists(r["path"] + ".hierarchy")) \
                or sha_file(r["path"]) != r["param_sha256"] \
                or sha_file(r["path"] + ".hierarchy") != r["hierarchy_sha256"]:
            why.append(f"{r['path']} is not the file recorded")
    ds = [r["dataset_uuid"] for r in rows]
    if any(not d for d in ds) or len(set(ds)) != len(ds):
        why.append("a dataset UUID is missing or reused")
    sims = {r["simulation_uuid"] for r in rows}
    if len(sims) != 1 or not all(sims):
        why.append("the outputs are not of one simulation")
    cyc = [r["cycle"] for r in rows]
    if any(b <= a for a, b in zip(cyc, cyc[1:])):
        why.append("cycles are not strictly increasing")
    zs = [r["redshift"] for r in rows]
    if any(b >= a for a, b in zip(zs, zs[1:])):
        why.append("redshifts are not strictly decreasing")
    want = len(sched["listed"]) + 2
    if len(rows) != want:
        why.append(f"{len(rows)} outputs, the schedule asks for {want}")
    elif rows:
        if rows[0]["cycle"] != 0 or abs(zs[0] - sched["z_init"]) > 1e-6 * (1 + sched["z_init"]):
            why.append("the first output is not the cycle-0 dump at the initial redshift")
        for z, x in zip(sched["listed"], zs[1:-1]):
            if not _after(z, x):
                why.append(f"no output within one step after z = {z:g}")
        if not _after(sched["z_final"], zs[-1]):
            why.append("the last output is not at the final redshift")
    return {"verdict": not why, "why": "; ".join(why) or "as recorded and as scheduled",
            "n_outputs": len(rows), "simulation_uuid": rows[0]["simulation_uuid"] if rows else None}


def provenance(phi_c, attempt, param_path, uuid):
    """The in-memory floor provenance and reader identity HS-19 runs under (test only)."""
    from experiments.stg04_3d.readers import floor as F
    manifest, manifest_sha = attempt
    build = manifest["binding"]["binaries"]["patched"]
    test = {"kind": TEST_PROVENANCE, "phi_c": float(phi_c), "attempt_id": manifest["attempt_id"],
            "attempt_sha256": manifest_sha}
    raw = json.dumps(test, sort_keys=True).encode()
    floor = F.Floor(F.PATCHED, float(phi_c), hashlib.sha256(raw).hexdigest(), manifest["attempt_id"],
                    manifest_sha, F.digest(manifest["inputs"]), F.digest(manifest["binding"]), build).check()
    ident = {"simulation_uuid": uuid, "run_id": "t1-hs19-pancake", "build_sha256": build,
             "ic_sha256": sha_file(param_path)}
    return floor, ident, test, raw


# ---- (a): the native data, read without the reader -------------------------------------------

def native_grids(param_path, h5py):
    """Each grid's active cells and particles as Enzo wrote them: own hierarchy parse, own ghost
    cut, own units."""
    p = _params(param_path)
    z = float(p["CosmologyCurrentRedshift"])
    om, h = float(p["CosmologyOmegaMatterNow"]), float(p["CosmologyHubbleConstantNow"])
    box_mpc = float(p["CosmologyComovingBoxSize"])
    zi = float(p["CosmologyInitialRedshift"])
    units = {"d": 1.8788e-29 * om * h * h * (1 + z) ** 3, "l": 3.0857e24 * box_mpc / h / (1 + z),
             "v": 1.22475e7 * box_mpc * math.sqrt(om) * math.sqrt(1 + zi)}
    with open(param_path + ".hierarchy") as f:
        text = f.read()
    grids = []
    for b in re.split(r"\n\s*Grid\s*=\s*", "\n" + text)[1:]:
        gid = int(b.split()[0])

        def vals(key, kind=float):
            m = re.search(rf"^\s*{key}\s*=\s*(.+)$", b, re.M)
            return [kind(x) for x in m.group(1).split()]
        dims, si, ei = vals("GridDimension", int), vals("GridStartIndex", int), vals("GridEndIndex", int)
        le, rt = np.array(vals("GridLeftEdge")), np.array(vals("GridRightEdge"))
        npart = vals("NumberOfParticles", int)[0]
        fname = re.search(r"^\s*BaryonFileName\s*=\s*(\S+)", b, re.M).group(1)
        f = h5py.File(os.path.join(os.path.dirname(param_path), os.path.basename(fname)), "r")
        try:
            grp = f[f"Grid{gid:08d}"]
            n = np.array([e - s + 1 for s, e in zip(si, ei)])
            g = {"id": gid, "left": le, "dx": (rt - le) / n}
            for k in ("Density", "x-velocity", "y-velocity", "z-velocity", "Temperature"):
                a = np.asarray(grp[k][...], float)
                if a.shape == tuple(reversed(dims)) and tuple(dims) != tuple(n):
                    a = a[si[2]:ei[2] + 1, si[1]:ei[1] + 1, si[0]:ei[0] + 1]
                g[k] = a                                 # (z, y, x) as stored
            if npart:
                g["particles"] = {"id": np.asarray(grp["particle_index"][...], np.int64),
                                  "type": np.asarray(grp["particle_type"][...], np.int64),
                                  "pos": np.stack([np.asarray(grp[f"particle_position_{a}"][...], float)
                                                   for a in "xyz"], 1)}
            grids.append(g)
        finally:
            f.close()
    return grids, units


def check_native(param_path, h5py, snap):
    """(a): every native cell and particle against the snapshot."""
    grids, u = native_grids(param_path, h5py)
    root_w = max(g["dx"][0] for g in grids)
    pos = np.asarray(snap.gas["pos"], float) / snap.box
    width = np.asarray(snap.gas["width"], float) / snap.box
    depth = np.rint(np.log2(root_w / width)).astype(int)
    ijk = np.rint(pos / width[:, None] - 0.5).astype(np.int64)
    where = {key: i for i, key in enumerate(zip(depth.tolist(), *ijk.T.tolist()))}
    seen = np.zeros(len(depth), bool)
    worst, bad = 0.0, []
    for g in grids:
        d = int(round(math.log2(root_w / g["dx"][0])))
        start = np.rint(g["left"] / g["dx"]).astype(np.int64)
        for (kz, jy, ix), r in np.ndenumerate(g["Density"]):
            key = (d, int(start[0] + ix), int(start[1] + jy), int(start[2] + kz))
            c = where.get(key)
            if c is None or seen[c]:
                bad.append(f"grid {g['id']} cell {key} {'missing' if c is None else 'matched twice'}")
                continue
            seen[c] = True
            m = r * u["d"] * (g["dx"][0] * u["l"]) ** 3 / MSUN_ENZO
            v = np.array([g[f"{a}-velocity"][kz, jy, ix] for a in "xyz"]) * u["v"] / 1e5
            e = max(abs(float(snap.gas["mass"][c]) / m - 1),
                    float(np.max(np.abs(np.asarray(snap.gas["vel"][c]) - v))) / max(float(np.max(np.abs(v))), 1e-30),
                    abs(float(snap.gas["T_written"][c]) / g["Temperature"][kz, jy, ix] - 1))
            worst = max(worst, e)
            if e > TOL_NATIVE:
                bad.append(f"grid {g['id']} cell {key} differs by {e:.3g}")
    if not seen.all():
        bad.append(f"{int((~seen).sum())} snapshot cells match no native cell")
    snap_p = {}
    for kind, s in (("dm", snap.dm), ("tracer", snap.tracers)):
        for i, pid in enumerate(np.asarray(s.get("id", []), np.int64).tolist()):
            snap_p[pid] = (kind, np.asarray(s["pos"][i], float) / snap.box)
    native_p = {}
    for g in grids:
        if "particles" in g:
            pp = g["particles"]
            for pid, t, xyz in zip(pp["id"].tolist(), pp["type"].tolist(), pp["pos"]):
                if pid in native_p:
                    bad.append(f"particle {pid} twice in the native data")
                native_p[pid] = ({1: "dm", 3: "tracer"}.get(t, "other"), xyz)
    if set(native_p) != set(snap_p):
        bad.append("the particle IDs differ")
    else:
        for pid, (kind, xyz) in native_p.items():
            k2, x2 = snap_p[pid]
            if kind != k2 or float(np.max(np.abs(np.asarray(xyz) - x2))) > TOL_NATIVE:
                bad.append(f"particle {pid} differs in type or position")
    return {"verdict": not bad, "worst_rel": worst, "n_cells": int(seen.sum()), "n_particles": len(native_p),
            "problems": bad[:10], "n_problems": len(bad)}


# ---- (b), (c) ---------------------------------------------------------------------------------

def check_temperature(snap, param_path):
    """(b): the reader's T against Enzo's written Temperature, every cell."""
    if _params(param_path).get("OutputTemperature", "0").split()[0] != "1":
        return {"verdict": False, "why": "the dump's parameters do not say OutputTemperature = 1"}
    tw = np.asarray(snap.gas.get("T_written"), float)
    if tw.size == 0 or not np.isfinite(tw).all():
        return {"verdict": False, "why": "the dump has no written Temperature"}
    worst = float((np.abs(np.asarray(snap.gas["T"], float) - tw) / np.abs(tw)).max())
    return {"verdict": worst <= TOL_T, "worst_rel": worst}


def schema_problems(out, snap, name):
    """One path's records against the required schema and the dump's own tracer IDs."""
    bad = []
    for k in SINGLE_KEYS:
        if (k, 0) not in out:
            bad.append(f"{name}: no {k} record")
    ids = sorted(int(t) for t in snap.tracers.get("id", []))
    got = sorted(k[1] for k in out if k[0] == "tracer")
    if got != ids:
        bad.append(f"{name}: tracer records {len(got)} for {len(ids)} tracers, or other IDs")
    no_chem = "species" in snap.unavailable
    if no_chem and out.get(("chemistry", 0), {}).get("available") is not False:
        bad.append(f"{name}: chemistry not reported unavailable")
    if no_chem and any(k[0] in ("core", "labelled") for k in out):
        bad.append(f"{name}: core or label results without chemistry")
    if len(snap.dm["id"]) == 0 and (any(k[0] == "host" for k in out)
                                    or out.get(("inventory", 0), {}).get("n_dm") != 0):
        bad.append(f"{name}: the dark-matter population is not known empty")
    for t in ids:
        r = out.get(("tracer", t), {})
        un = r.get("unavailable", {})
        for f in TRACER_REQUIRED:
            if f not in r and f not in un:
                bad.append(f"{name}: tracer {t} lacks {f}")
        for f in CHEM_FIELDS:
            if no_chem and (f in r or f not in un):
                bad.append(f"{name}: tracer {t} {f} not unavailable")
            elif not no_chem and f not in r:
                bad.append(f"{name}: tracer {t} lacks {f}")
        for f, v in r.items():
            if isinstance(v, float) and not math.isfinite(v):
                bad.append(f"{name}: tracer {t} {f} is not finite")
    return bad


def check_paths(snap, floor, run):
    """(c): each path's schema, then the comparison the driver makes."""
    from experiments.stg04_3d.common.compare import compare
    from experiments.stg04_3d.reducer import pipeline
    from experiments.stg04_3d.reference import record
    red = pipeline.reduce(snap, pipeline.Config(floor=floor, run=run))
    ref = record.build(snap, floor=floor, run=run)
    bad = schema_problems(red, snap, "reducer") + schema_problems(ref, snap, "reference")
    c = compare(red, ref)
    if not c.agree:
        bad.append(f"the paths differ: {len(c.only_left)} only in the reducer, {len(c.only_right)} only "
                   f"in the reference, {len(c.differ)} values")
    return red, {"verdict": not bad, "problems": bad[:10], "n_problems": len(bad),
                 "chemistry": red.get(("chemistry", 0))}


# ---- (d) --------------------------------------------------------------------------------------

def lagrangian(x_zone, a, n_zones, iters=100):
    """q from x = q - A sin(kq) / k (zones from the box centre)."""
    k = 2 * math.pi / n_zones
    x_zone = np.asarray(x_zone, float)
    q = x_zone.copy()
    for _ in range(iters):
        f = q - a * np.sin(k * q) / k - x_zone
        q -= f / (1 - a * np.cos(k * q))
    return q


def physical_mean_nH(z, h, omega_b, X):
    """X Omega_b rho_crit (1 + z)^3 / m_p, with CODATA constants."""
    rho_crit = 3 * (100.0 * h * 1e5 / MPC_CM) ** 2 / (8 * math.pi * G_CGS)
    return X * omega_b * rho_crit * (1 + z) ** 3 / M_P


def check_analytic(records, run_params, z_collapse, gamma, mu, X, tol=TOL_ANALYTIC):
    """(d) over every scheduled output before the caustic. records: [(snap, reducer records)],
    the first at the start."""
    n_zones = int(run_params["TopGridDimensions"].split()[0])
    h = float(run_params["CosmologyHubbleConstantNow"])
    ob = float(run_params["ZeldovichPancakeOmegaBaryonNow"])
    t_init = float(run_params["ZeldovichPancakeInitialTemperature"])
    zi = float(run_params["CosmologyInitialRedshift"])
    k = 2 * math.pi / n_zones
    first, first_red = records[0]
    ids = sorted(int(t) for t in first.tracers["id"])

    def zone(x):
        return n_zones * np.asarray(x, float) - 0.5 * n_zones

    a0 = (1 + z_collapse) / (1 + first.z)
    q_t = lagrangian(zone([first_red[("tracer", i)]["pos"][0] / first.box for i in ids]), a0, n_zones)
    worst = {n: (0.0, None) for n in ("mean", "density", "centre", "sampling", "temperature", "position")}
    counts = {"cells": 0, "unclamped": 0, "clamped": 0, "excluded": 0}
    clamp_bad, per = [], []

    def keep(name, v, where):
        if not math.isfinite(v) or v > worst[name][0]:
            worst[name] = (v if math.isfinite(v) else math.inf, where)

    for snap, red in records:
        if snap.z <= z_collapse:
            continue
        if sorted(int(t) for t in snap.tracers["id"]) != ids:
            return {"verdict": False, "why": f"tracer IDs changed at cycle {snap.cycle}"}
        a = (1 + z_collapse) / (1 + snap.z)
        nbar = physical_mean_nH(snap.z, h, ob, X)
        w = np.asarray(snap.gas["width"], float) ** 3
        measured = float((np.asarray(snap.gas["nH"]) * w).sum() / w.sum())
        keep("mean", abs(measured / nbar - 1), {"z": snap.z})
        rec_t = [red[("tracer", i)] for i in ids]
        cells = np.array([r["cell"] for r in rec_t])
        xc = zone(np.asarray(snap.gas["pos"])[cells, 0] / snap.box)
        dx = (np.asarray(snap.gas["width"])[cells] / snap.box) * n_zones
        avg = (lagrangian(xc + dx / 2, a, n_zones) - lagrangian(xc - dx / 2, a, n_zones)) / dx
        centre = 1.0 / (1 - a * np.cos(k * lagrangian(xc, a, n_zones)))
        contrast = np.array([r["nH"] for r in rec_t]) / nbar
        T = np.array([r["T"] for r in rec_t])
        model = mu * t_init * ((1 + snap.z) / (1 + zi)) ** (3 * (gamma - 1)) * contrast ** (gamma - 1)
        xt = zone(np.array([r["pos"][0] for r in rec_t]) / snap.box)
        dpos = np.abs((xt - (q_t - a * np.sin(k * q_t) / k) + 0.5 * n_zones) % n_zones - 0.5 * n_zones) / dx
        for j, t in enumerate(ids):
            where = {"tracer": t, "cell": int(cells[j]), "z": snap.z}
            keep("density", abs(contrast[j] / avg[j] - 1), where)
            keep("centre", abs(contrast[j] / centre[j] - 1), where)
            keep("sampling", abs(centre[j] / avg[j] - 1), where)
            keep("position", float(dpos[j]), where)
            counts["cells"] += 1
            if model[j] >= T_UNCLAMPED:
                counts["unclamped"] += 1
                keep("temperature", abs(T[j] / model[j] - 1), where)
            elif model[j] < T_MIN:
                counts["clamped"] += 1
                if T[j] != T_MIN:
                    clamp_bad.append(where)
            else:
                counts["excluded"] += 1
        per.append({"cycle": snap.cycle, "z": snap.z, "mean_rel": abs(measured / nbar - 1)})
    if len(per) < 2:
        return {"verdict": False, "why": "fewer than two scheduled outputs before the caustic"}
    verdict = (worst["mean"][0] <= TOL_MEAN and worst["density"][0] <= tol and worst["temperature"][0] <= tol
               and worst["position"][0] <= TOL_POSITION and not clamp_bad and counts["unclamped"] > 0)
    return {"verdict": bool(verdict), "provisional": True, "tolerance": tol,
            "worst": {n: {"value": v, "at": w} for n, (v, w) in worst.items()}, "counts": counts,
            "clamped_not_at_minimum": clamp_bad[:5], "per_dump": per,
            "centre_within_tolerance": bool(worst["centre"][0] <= tol)}


def judge(paths, h5py, phi_c, attempt, param_path, record, mode, run_params, z_collapse):
    """HS-19 over every logged dump (paths, in OutputLog order). record: the write-time output
    record from the stage's own run record; mode: the run's configured readers/enzo.Mode;
    run_params: the run's own parameters (its parameter file)."""
    from experiments.stg04_3d.readers import enzo as E, floor as F
    manifest, _ = attempt
    build = manifest["binding"]["binaries"]["patched"]
    series = check_series(record, paths, attempt, build, param_path, schedule(run_params))
    out = {"series": series}
    if not series["verdict"]:
        return dict(out, verdict=False, why=f"the dump series: {series['why']}")
    floor, ident, test, _ = provenance(phi_c, attempt, param_path, series["simulation_uuid"])
    snaps = [E.read_snapshot(p, h5py, ident, mode) for p in paths]
    m0 = float(np.asarray(snaps[0].gas["mass"]).sum())
    run = F.Run(ident["run_id"], ident["build_sha256"], ident["ic_sha256"], floor.t1_record_sha256,
                floor.t1_attempt_id, m0, len(snaps[0].tracers.get("id", []))).check(floor)
    out.update(provenance=test, dumps=[])
    records, ok = [], True
    for p, s in zip(paths, snaps):
        a = check_native(p, h5py, s)
        b = check_temperature(s, p)
        red, c = check_paths(s, floor, run)
        records.append((s, red))
        out["dumps"].append({"dump": p, "cycle": s.cycle, "z": s.z, "native": a, "temperature": b, "paths": c})
        ok = ok and a["verdict"] and b["verdict"] and c["verdict"]
    pp = _params(paths[0])
    out["analytic"] = check_analytic(records, run_params, z_collapse, float(pp["Gamma"]), float(pp["Mu"]),
                                     float(pp["HydrogenFractionByMass"]))
    out["verdict"] = bool(ok and out["analytic"]["verdict"])
    out["why"] = ("every dump as recorded and scheduled, read, checked and reduced, and the tracers' cells "
                  "follow the analytic pancake") if out["verdict"] else "a check failed (see the records)"
    return out

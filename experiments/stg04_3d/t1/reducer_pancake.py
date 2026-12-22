"""HS-19, the reducer on the real pancake (plan section 4, T1; source notes §37; Peter, 2026-12-22
08:33 UTC: "Write the reader now"). On every dump OutputLog lists for the 8-rank pancake (the
strict route, none merged by cycle), read by the Enzo snapshot reader (readers/enzo.py):

(a) the reader against Enzo's own numbers read without it (t1/roundtrip.raw_totals): the leaf gas
    mass to 1e-12 and the particle IDs exactly;
(b) the reader's temperature against the Temperature Enzo wrote (OutputTemperature = 1) to 1e-6
    relative in every cell; the pancake has no minimum pressure support, so the two must agree
    everywhere;
(c) the reducer and the reference pass on the same snapshot: both complete, compared as the
    driver compares them (common/compare.compare with its defaults), keys in both directions;
(d) before the caustic, the reducer's tracer records against the analytic Zel'dovich solution, at
    each tracer's own leaf cell (Enzo's convention, Grid_ZeldovichPancakeInitializeGrid.C:132-175;
    evaluate.pancake_positions): nH / mean nH against 1 / (1 - A cos kq) at the cell's centre, and
    the cell's entropy T / (1 + z)^2 / (nH / mean)^(gamma - 1) against the first dump's mean, the
    adiabat Enzo starts the pancake on. Provisional pass: within 5% for both.

The reducer needs a floor provenance and a run identity, which stage A has not frozen; HS-19
builds an in-memory test provenance from the pancake run's own threshold and the attempt's
binding, labelled as such and never written as a stage B record, and the run identity from the
pancake's own simulation UUID and parameter file."""
import hashlib
import json
import math

import numpy as np

TOL_TOTALS = 1e-12
TOL_T = 1e-6
TOL_ANALYTIC = 0.05            # provisional, like HS-06's position pass
TEST_PROVENANCE = "HS-19 test provenance, in memory only; not a T1 stage B record"


def _sha_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def provenance(phi_c, attempt, ic_path, uuid):
    """The in-memory floor provenance, run and reader identity HS-19 runs under. attempt: (the
    attempt manifest, its SHA-256)."""
    from experiments.stg04_3d.readers import floor as F
    manifest, manifest_sha = attempt
    build = manifest["binding"]["binaries"]["patched"]
    test = {"kind": TEST_PROVENANCE, "phi_c": float(phi_c), "attempt_id": manifest["attempt_id"],
            "attempt_sha256": manifest_sha}
    test_sha = hashlib.sha256(json.dumps(test, sort_keys=True).encode()).hexdigest()
    floor = F.Floor(F.PATCHED, float(phi_c), test_sha, manifest["attempt_id"], manifest_sha,
                    F.digest(manifest["inputs"]), F.digest(manifest["binding"]), build).check()
    ident = {"simulation_uuid": uuid, "run_id": "t1-hs19-pancake", "build_sha256": build,
             "ic_sha256": _sha_file(ic_path)}
    return floor, ident, test


def _leaf_mass(snap):
    from experiments.stg04_3d.reference import amr
    leaf = amr.Hierarchy(snap.gas, snap.box, snap.grid_shape).leaf
    return float(np.asarray(snap.gas["mass"])[leaf].sum()), leaf


def check_totals(path, snap, h5py):
    """(a): the reader's leaf mass and particle IDs against Enzo's own, read without the reader."""
    from experiments.stg04_3d.readers import enzo as E
    from experiments.stg04_3d.t1 import roundtrip
    raw = roundtrip.raw_totals(path, h5py, ("Density",))
    u = E.units(E.read_params(path))
    enzo_mass = raw["leaf_mass"] * u["density"] * u["length"] ** 3 / E.MSUN
    mine, _ = _leaf_mass(snap)
    ids_raw = sorted(int(i) for g in raw["grids"].values() if "particles" in g for i in g["particles"][0])
    ids_mine = sorted([int(i) for i in snap.dm["id"]] + [int(i) for i in snap.tracers.get("id", [])])
    rel = abs(mine - enzo_mass) / enzo_mass if enzo_mass else math.inf
    ok = rel <= TOL_TOTALS and ids_raw == ids_mine
    return {"verdict": ok, "leaf_mass_rel": rel, "ids_equal": ids_raw == ids_mine, "n_ids": len(ids_mine)}


def check_temperature(snap):
    """(b): the reader's T against Enzo's written Temperature, every cell."""
    tw = np.asarray(snap.gas.get("T_written"), float)
    if tw.size == 0 or not np.isfinite(tw).all():
        return {"verdict": False, "why": "the dump has no written Temperature (OutputTemperature off)"}
    rel = np.abs(np.asarray(snap.gas["T"], float) - tw) / np.abs(tw)
    worst = float(rel.max())
    return {"verdict": worst <= TOL_T, "worst_rel": worst}


def check_paths(snap, floor, run):
    """(c): the reducer and the reference pass, compared as the driver compares them."""
    from experiments.stg04_3d.common.compare import compare
    from experiments.stg04_3d.reducer import pipeline
    from experiments.stg04_3d.reference import record
    red = pipeline.reduce(snap, pipeline.Config(floor=floor, run=run))
    ref = record.build(snap, floor=floor, run=run)
    c = compare(red, ref)
    n_tr = len(snap.tracers.get("id", []))
    have = sum(1 for k in red if k[0] == "tracer")
    ok = c.agree and have == n_tr
    return red, {"verdict": ok, "n_tracer_records": have, "n_tracers": n_tr,
                 "only_reducer": [str(k) for k in c.only_left[:5]],
                 "only_reference": [str(k) for k in c.only_right[:5]],
                 "differ": [str(d[:2]) for d in c.differ[:5]], "n_differ": len(c.differ)}


def lagrangian(x_zone, a, n_zones, iters=100):
    """q from x = q - A sin(kq) / k (zones from the box centre)."""
    k = 2 * math.pi / n_zones
    q = np.asarray(x_zone, float).copy()
    for _ in range(iters):
        f = q - a * np.sin(k * q) / k - x_zone
        q -= f / (1 - a * np.cos(k * q))
    return q


def check_analytic(records, z_collapse, n_zones, gamma, tol=TOL_ANALYTIC):
    """(d): records: [(snap, reducer records)], in dump order, the first at the start. For each
    tracer, its own leaf cell as the reducer recorded it: the cell's nH over the mean against the
    analytic 1 / (1 - A cos kq) at the cell's centre (q from x = q - A sin(kq) / k), and the cell's
    entropy, T / (1 + z)^2 / (nH / mean)^(gamma - 1), against the first dump's mean. Enzo starts
    the pancake on that adiabat (Grid_ZeldovichPancakeInitializeGrid.C:174-175), so before the
    caustic every cell keeps it."""
    first_snap, first_red = records[0]
    ids = sorted(int(t) for t in first_snap.tracers["id"])
    k = 2 * math.pi / n_zones

    def state(snap, red):
        _, leaf = _leaf_mass(snap)
        w3 = np.asarray(snap.gas["width"])[leaf] ** 3
        nH_mean = float((np.asarray(snap.gas["nH"])[leaf] * w3).sum() / w3.sum())
        recs = [red[("tracer", i)] for i in ids]
        cells = np.array([r["cell"] for r in recs])
        xc = n_zones * np.asarray(snap.gas["pos"])[cells, 0] / snap.box - 0.5 * n_zones
        ratio = np.array([r["nH"] for r in recs]) / nH_mean
        T = np.array([r["T"] for r in recs])
        return xc, ratio, T / (1 + snap.z) ** 2 / ratio ** (gamma - 1)

    _, _, s0 = state(first_snap, first_red)
    c0 = float(np.mean(s0))
    per, worst_n, worst_t = [], 0.0, float(np.max(np.abs(s0 / c0 - 1)))
    for snap, red in records[1:]:
        if snap.z <= z_collapse:
            continue
        if sorted(int(t) for t in snap.tracers["id"]) != ids:
            return {"verdict": False, "why": f"tracer IDs changed at cycle {snap.cycle}"}
        a = (1 + z_collapse) / (1 + snap.z)
        xc, ratio, ent = state(snap, red)
        delta = 1.0 / (1 - a * np.cos(k * lagrangian(xc, a, n_zones)))
        en = float(np.max(np.abs(ratio / delta - 1)))
        et = float(np.max(np.abs(ent / c0 - 1)))
        worst_n, worst_t = max(worst_n, en), max(worst_t, et)
        per.append({"cycle": snap.cycle, "z": snap.z, "nH_worst": en, "entropy_worst": et})
    if not per:
        return {"verdict": False, "why": "no dump before the caustic after the first"}
    return {"verdict": worst_n <= tol and worst_t <= tol, "nH_worst": worst_n, "entropy_worst": worst_t,
            "tolerance": tol, "provisional": True, "per_dump": per}


def judge(paths, h5py, phi_c, attempt, ic_path, z_collapse, n_zones, gamma):
    """HS-19 over every logged dump (paths, in OutputLog order)."""
    from experiments.stg04_3d.readers import enzo as E, floor as F
    if len(paths) < 2:
        return {"verdict": False, "why": "fewer than two logged dumps"}
    uuid = E.read_params(paths[0]).get("MetaDataSimulationUUID")
    floor, ident, test = provenance(phi_c, attempt, ic_path, uuid)
    snaps = [E.read_snapshot(p, h5py, ident) for p in paths]
    m0, _ = _leaf_mass(snaps[0])
    run = F.Run(ident["run_id"], ident["build_sha256"], ident["ic_sha256"], floor.t1_record_sha256,
                floor.t1_attempt_id, m0, len(snaps[0].tracers.get("id", []))).check(floor)
    out = {"provenance": test, "dumps": []}
    records = []
    ok = True
    for p, s in zip(paths, snaps):
        a = check_totals(p, s, h5py)
        b = check_temperature(s)
        red, c = check_paths(s, floor, run)
        records.append((s, red))
        out["dumps"].append({"dump": p, "cycle": s.cycle, "z": s.z, "totals": a, "temperature": b,
                             "paths": c})
        ok = ok and a["verdict"] and b["verdict"] and c["verdict"]
    out["analytic"] = check_analytic(records, z_collapse, n_zones, gamma)
    out["verdict"] = bool(ok and out["analytic"]["verdict"])
    out["why"] = "every dump read, checked and reduced, and the tracers follow the analytic pancake" \
        if out["verdict"] else "a check failed (see the per-dump and analytic records)"
    return out

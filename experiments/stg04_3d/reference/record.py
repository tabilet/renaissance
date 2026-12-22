"""The reference record for one snapshot: the same keys and fields as the reducer's (plan
section 2, items 1 to 8), built only from the native fields with the reference's own code.
A field it cannot compute is named under "unavailable" with a reason, never dropped.
prev: the previous sampled dump's reference records ("_t" its time), for backward
differences; a host's previous state is its main progenitor by DM share."""
import numpy as np

from experiments.stg04_3d.readers import floor as floor_mod
from experiments.stg04_3d.readers.hdf5 import Snapshot
from experiments.stg04_3d.reference import const, energy, extra as X, groups, regions, surf

R_A = 0.020
NO_R5 = "R5 needs S4's detectors, which need SciPy (approved environment)"
NO_P2 = "P2's candidates and scores need S4's detectors, which need SciPy (approved environment)"
NO_PREV = "first detection or no main progenitor holding more than half"
NO_CV = "no backward centre velocity (S-F3)"
NO_AC = "aperture centre failed: unknown coverage"
EMPTY = "aperture empty"
APQ = ("mass", "n_cells", "bulk_v", "vr_mean", "a", "J", "inertia", "inertia_singular", "a_peculiar", "mr2",
       "K_res", "K_bulk_frame", "K_proper_frame", "radial_span", "E_thermal", "W_gas", "nH_mw", "nH_peak",
       "T_mw", "T_peak", "xH2_mw", "xH2_peak", "xe_mw", "xe_peak", "finest", "floor", "centre_v", "E_external")
CHK = ("K_model_bulk", "K_model_spin", "sigma2", "K_model", "resid_K", "sigma2_closing", "resid_thermal",
       "resid_thermal_peak", "resid_W", "edge_speed", "edge_check", "flag_overcost", "flag_zero_span",
       "flag_singular_inertia")
INQ = ("mass", "n_cells", "bulk_v", "vr_mean", "a", "J", "K_res", "K_bulk_frame", "K_proper_frame",
       "E_thermal", "W_gas", "nH_mw", "nH_peak", "T_mw", "T_peak", "xH2_mw", "xH2_peak", "xe_mw", "xe_peak",
       "finest", "floor")
CORE_RA = 0.020
# plan section 6.6's regional coverage, stated again here: 3 R_200 of a group, the 20 pc aperture
# or DM-peak sphere of a host, 20 pc of a core's density peak; an unconverged or uncomputed
# aperture is unknown within 21 aperture radii of the DM centre (20 iterates, each moving at
# most one aperture radius, plus the sphere); no clumps are recorded here (open)
COV_X, COV_UNKNOWN = 3.0, 21 * R_A


def coverage(tp, rec, box):
    """One tracer's coverage and the terms it meets, host by host. With the clump term not
    recorded, a tracer meeting no recorded term is "outside_partial": the full union's "out"
    is not established."""
    met, unk = set(), False
    for k, v in rec.items():
        if k[0] == "host":
            d = float(np.linalg.norm(X.nearest(tp - np.asarray(v["centre"], float), box)))
            if np.isfinite(v["R200"]) and d <= COV_X * v["R200"]:
                met.add("r200")
            if d <= R_A:
                met.add("dm_sphere")
            if v.get("ap_converged"):
                if np.linalg.norm(X.nearest(tp - np.asarray(v["ap_centre"], float), box)) <= R_A:
                    met.add("aperture")
            elif d <= COV_UNKNOWN:
                unk = True
        elif k[0] in ("core", "labelled"):
            if np.linalg.norm(X.nearest(tp - np.asarray(v["peak"], float), box)) <= CORE_RA:
                met.add("core")
    return ("in" if met else "unknown" if unk else "outside_partial"), sorted(met)


def _all_ap(sp):
    return list(APQ) + ["check_" + k for k in CHK] + surf.names(sp) + ["shell", "empty"]


def _progenitor(ids, prev):
    best, top = None, 0.0
    if not prev:
        return None
    s = set(ids)
    for k in sorted(k for k in prev if isinstance(k, tuple) and k[0] == "host"):
        share = len(s & set(prev[k]["dm_ids"])) / len(s)
        if share > top:
            best, top = k, share
    return prev[best] if best is not None and top > 0.5 else None


def _r4(d, m, mg, R, da, ma, out):
    vol = 4.0 * np.pi * R ** 3 / 3.0
    S = np.einsum("i,ij,ik->jk", m, d, d)
    ev = sorted(np.linalg.eigvalsh(S), reverse=True)
    r = np.linalg.norm(da, axis=1)
    s = out & (r > R) & (r <= 3 * R)
    tide = 0.0
    if s.any():
        Tt = np.zeros((3, 3))
        for x, mk, rk in zip(da[s], ma[s], r[s]):
            Tt += const.GRAV * mk * (3 * np.outer(x, x) - rk * rk * np.eye(3)) / rk ** 5
        tide = float(max(np.linalg.eigvalsh(Tt)))
    return {"rho_dm_local": float(np.sum(m)) / vol, "rho_gas_local": float(np.sum(mg)) / vol,
            "shape_ba": float(np.sqrt(ev[1] / ev[0])), "shape_ca": float(np.sqrt(ev[2] / ev[0])),
            "tide": tide}


def _host(snap, members, radii, dr, phi_c, prev):
    dm, gas, box = snap.dm, snap.gas, snap.box
    ids = sorted(int(i) for i in dm["id"][members])
    ref0 = dm["pos"][members][0]
    c = np.mod(groups.peak(X.image_around(dm["pos"][members], ref0, box), dm["mass"][members]), box)
    dpos, gpos = X.image_around(dm["pos"], c, box), X.image_around(gas["pos"], c, box)
    allp = np.concatenate([dpos, gpos])
    allm = np.concatenate([dm["mass"], gas["mass"]])
    R, M = groups.r200_bisect(c, allp, allm, const.mean_matter_density(snap.z))
    h = {"n_dm": len(ids), "dm_ids": ids, "M_dm_fof": float(np.sum(dm["mass"][members])), "centre": c.tolist(),
         "R200": R, "M200": M,
         "unavailable": {"R5": NO_R5}}
    un = h["unavailable"]
    if not np.isfinite(R):
        un.update({f: "no R_200" for f in ("W", "K", "E", "proxy", "surface", "offset", "rho_dm_local",
                                           "rho_gas_local", "shape_ba", "shape_ca", "tide")})
        return h
    sd = np.linalg.norm(dpos - c, axis=1) <= R
    sg = np.linalg.norm(gpos - c, axis=1) <= R
    P = np.concatenate([dpos[sd], gpos[sg]])
    V = np.concatenate([dm["vel"][sd], gas["vel"][sg]])
    Mm = np.concatenate([dm["mass"][sd], gas["mass"][sg]])
    Wd = np.concatenate([dm["width"][sd], gas["width"][sg]])
    cell = np.concatenate([np.zeros(sd.sum(), bool), np.ones(sg.sum(), bool)])
    T = np.concatenate([np.zeros(sd.sum()), gas["T"][sg]])
    W = energy.self_energy(P, Mm, Wd, cell)
    K = energy.kinetic_thermal(V, Mm, T, cell)
    h.update({"W": W, "K": K, "proxy": 2 * K / abs(W), "E": K + W})
    h.update(_r4(dpos[sd] - c, dm["mass"][sd], gas["mass"][sg], R, allp - c, allm,
                 np.concatenate([~sd, ~sg])))
    vframe = (V * Mm[:, None]).sum(0) / Mm.sum()
    allv = np.concatenate([dm["vel"], gas["vel"]])
    allT = np.concatenate([np.zeros(len(dm["mass"])), gas["T"]])
    allc = np.concatenate([np.zeros(len(dm["mass"]), bool), np.ones(len(gas["mass"]), bool)])
    h["surface"] = X.whole_shell_surface(allp, allv, allm, allT, allc, c, R, vframe)
    h["offset"] = (float(np.linalg.norm((gpos[sg] * gas["mass"][sg, None]).sum(0) / gas["mass"][sg].sum() - c))
                   if sg.any() else float("nan"))
    vc = (dm["vel"][members] * dm["mass"][members, None]).sum(0) / dm["mass"][members].sum()
    rmax = max(radii)
    phi = X.phi_of(c, allp, allm, rmax)
    sp = gas.get("species", {})
    gd, dd = gpos - c, dpos - c
    gr = np.linalg.norm(gd, axis=1)
    phig = phi(gr)
    prof = surf.binned(gd, gas["mass"], dd, dm["mass"])
    h["profile"] = prof
    pr = _progenitor(ids, prev)
    dt = snap.t_myr - prev["_t"] if pr is not None else None
    for r in radii:
        t = f"r{r:g}"
        q = surf.record(gd, gas["vel"], gas["mass"], gas["T"], sp, dd, dm["vel"], dm["mass"], vc, r, dr,
                        snap.z, 0.0, phig)
        h.update({t + "_" + k: v for k, v in q.items()})
        h[t + "_phi"] = float(phi(r)[0])
        h[t + "_shell"] = {"dr": dr, "v_frame": vc.tolist(),
                           "gas": surf.contents(gd, gas["vel"], gas["mass"], gas["T"], sp, r, dr),
                           "dm": surf.contents(dd, dm["vel"], dm["mass"], None, None, r, dr)}
        h[t + "_M_gas_enc"] = surf.mass_within(gd, gas["mass"], r)
        h[t + "_M_dm_enc"] = surf.mass_within(dd, dm["mass"], r)
        if pr is not None and "profile" in pr:
            h[t + "_work"] = surf.interior_work(gr, gas["mass"], prof, pr["profile"], r, dt)
        else:
            un[t + "_work"] = NO_PREV
    h["R200_M_gas_enc"] = surf.mass_within(gd, gas["mass"], R)
    h["R200_M_dm_enc"] = surf.mass_within(dd, dm["mass"], R)
    h["R200_shell"] = {"dr": dr, "v_frame": vc.tolist(),
                       "gas": surf.contents(gd, gas["vel"], gas["mass"], gas["T"], sp, R, dr),
                       "dm": surf.contents(dd, dm["vel"], dm["mass"], None, None, R, dr)}
    if pr is not None and np.isfinite(pr.get("R200", np.nan)):
        h["v_s"] = (R - pr["R200"]) / dt / const.KMS_IN_KPC_PER_MYR
        q = surf.record(gd, gas["vel"], gas["mass"], gas["T"], sp, dd, dm["vel"], dm["mass"], vc, R, dr,
                        snap.z, h["v_s"], phig)
        h.update({"R200_" + k: v for k, v in q.items()})
    else:
        un["v_s"] = NO_PREV
        un.update({"R200_" + f: NO_PREV for f in surf.names(sp)})
    g = dict(gas, pos=gpos)
    for r in radii:
        q = X.aperture_full(g, c, snap.z, r, None, None, phi_c)
        if q.get("empty"):
            h[f"r{r:g}_in_mass"], h[f"r{r:g}_in_n_cells"] = 0.0, 0
            un.update({f"r{r:g}_in_{f}": EMPTY for f in INQ if f not in ("mass", "n_cells")})
        else:
            h.update({f"r{r:g}_in_{f}": q[f] for f in INQ})
    pdc = X.image_around(np.asarray(pr["centre"], float)[None], c, box)[0] if pr is not None else None
    _ap(h, "apdm", g, dpos, dm, c, snap.z, pdc, dt, phi_c, sp, phig, dr, un)
    ac, ok, it = gasflow_centre(gpos, gas["mass"], c)
    h["ap_converged"], h["ap_iterations"] = bool(ok), int(it)
    h["ap_centre"] = np.mod(ac, box).tolist()
    if not ok:
        un.update({"ap_" + f: NO_AC for f in _all_ap(sp)})
        return h
    pac = None
    if pr is not None and pr.get("ap_converged") and "ap_centre" in pr:
        pac = X.image_around(np.asarray(pr["ap_centre"], float)[None], ac, box)[0]
    _ap(h, "ap", g, dpos, dm, ac, snap.z, pac, dt, phi_c, sp, phig, dr, un)
    return h


def _ap(h, tag, g, dpos, dm, ac, z, pac, dt, phi_c, sp, phig, dr, un):
    q = X.aperture_full(g, ac, z, R_A, pac, dt, phi_c)
    h[tag + "_mass"], h[tag + "_n_cells"] = q["mass"], q["n_cells"]
    h[tag + "_empty"] = bool(q.get("empty", False))
    if h[tag + "_empty"]:
        un.update({tag + "_" + f: EMPTY for f in _all_ap(sp) if f not in ("mass", "n_cells", "empty")})
        return
    # the aperture gas in the softened field of every other element, gas and DM
    gp = np.asarray(g["pos"], float)
    sel = np.linalg.norm(gp - ac, axis=1) <= R_A
    op = np.concatenate([dpos, gp[~sel]])
    om = np.concatenate([dm["mass"], np.asarray(g["mass"], float)[~sel]])
    ow = np.concatenate([dm["width"], np.asarray(g["width"], float)[~sel]])
    ext = 0.0
    for x, mi, wi in zip(gp[sel], np.asarray(g["mass"], float)[sel], np.asarray(g["width"], float)[sel]):
        soft = np.maximum(ow, wi)
        ext -= const.GRAV * mi * float(np.sum(om / np.sqrt(np.sum((op - x) ** 2, axis=1) + soft * soft)))
    q["E_external"] = ext
    h.update({tag + "_" + k: v for k, v in q.items() if k != "empty"})
    h.update({tag + "_check_" + k: v for k, v in X.m13_check(q, R_A).items()})
    gd, dd = gp - ac, dpos - ac
    h[tag + "_shell"] = {"dr": dr / 4, "centre": [float(x) for x in ac],
                         "gas": surf.contents(gd, g["vel"], g["mass"], g["T"], sp, R_A, dr / 4),
                         "dm": surf.contents(dd, dm["vel"], dm["mass"], None, None, R_A, dr / 4)}
    if q["centre_v"] is not None:
        f = surf.record(gd, g["vel"], g["mass"], g["T"], sp, dd, dm["vel"], dm["mass"], np.asarray(q["centre_v"]),
                        R_A, dr / 4, z, 0.0, phig)
        h.update({tag + "_" + k: v for k, v in f.items()})
    else:
        del h[tag + "_centre_v"]
        un[tag + "_centre_v"] = NO_CV
        un.update({tag + "_" + f: NO_CV for f in surf.names(sp)})


def gasflow_centre(gpos, gm, start):
    from experiments.stg04_3d.reference import gasflow
    return gasflow.ap_centre(gpos, gm, start, ra=R_A)


def build(snap: Snapshot, floor=None, run=None, radii=(0.05, 0.1, 0.2), dr=0.02, min_members=32,
          decision_z=(22.0, 18.0), prev=None):
    """floor: the run's floor provenance (readers/floor.Floor), required: T1's frozen threshold,
    never a default (Paper II collection specification, §2 and test 2). run: the production
    run (readers/floor.Run), required; the dump must be one of its own."""
    from experiments.stg04_3d.readers import floor as floor_mod
    phi_c = floor_mod.require(floor).phi_c
    floor_mod.require_run(snap.run, run, floor)
    if snap.grid_shape is None:
        raise ValueError("the dump has no root grid")
    import dataclasses
    from experiments.stg04_3d.reference import amr
    hier = amr.Hierarchy(snap.gas, snap.box, snap.grid_shape)
    leaf = hier.leaf
    full = snap.gas
    # every quantity over the active leaves alone: covered parents are dropped here
    gas = {k: ({n: np.asarray(a)[leaf] for n, a in v.items()} if k == "species" else np.asarray(v)[leaf])
           for k, v in full.items()}
    orig = np.flatnonzero(leaf)                 # active index -> the dump's cell index
    dm = snap.dm
    snap_l = dataclasses.replace(snap, gas=gas)
    rec = {}
    for members in groups.fof_bfs(dm["pos"], snap.box, min_members=min_members):
        members = np.array(members)
        rec[("host", int(np.min(dm["id"][members])))] = _host(snap_l, members, radii, dr, phi_c, prev)
    tr = snap.tracers
    inv = {"tracer_ids": sorted(int(t) for t in tr.get("id", [])), "species": sorted(full.get("species", {})),
           "n_dm": int(len(dm["mass"])), "n_grid": snap.n_grid, "n_fine": int(len(full["mass"]) - snap.n_grid),
           "n_hosts": len(rec), "z": float(snap.z), "kept": bool(snap.kept)}
    rec[("inventory", 0)] = inv
    rec[("floor", 0)] = floor.record()
    rec[("run", 0)] = {"run_id": snap.run["run_id"], "build_sha256": snap.run["build_sha256"],
                       "ic_sha256": snap.run["ic_sha256"]}
    # section 6.3's count x mean tracer mass: the run's initial gas over the tracers seeded
    rec[("weight", 0)] = {"initial_gas_mass": float(run.initial_gas_mass), "n_seeded": int(run.n_seeded),
                          "weight": float(run.initial_gas_mass) / int(run.n_seeded), "units": "Msun"}
    nH, T, xh2, xe = (np.asarray(full[k], float) for k in ("nH", "T", "xH2", "xe"))
    phi = np.asarray(full["phi"], float)
    lev = np.asarray(full["level"])
    # whether the dump carries chemistry: without species there are no masks (unknown, not false)
    why = (snap.unavailable or {}).get("species")
    chem_fields = ["xH2", "xe", "e1", "label"]
    if why:
        rec[("chemistry", 0)] = {"available": False, "reason": why, "unavailable": chem_fields + ["core", "labelled"]}
    else:
        if not (np.isfinite(xh2[leaf]).all() and np.isfinite(xe[leaf]).all()):
            raise ValueError("species are claimed but a fraction on an active leaf is not finite")
        rec[("chemistry", 0)] = {"available": True}
    # plan 5.1, all cuts inclusive: E1 T <= 500 K, label T <= 400 K, on active leaves only
    e1 = (nH >= const.N_MIN) & (T <= const.T_E1) & (xh2 >= const.X_MIN) & leaf
    cooled = (nH >= const.N_MIN) & (T <= const.T_LABEL) & (xh2 >= const.X_MIN) & leaf
    lab_cooled = hier.regions(cooled)[0]
    tid = [int(t) for t in tr.get("id", [])]
    if len(set(tid)) != len(tid):
        raise ValueError("a tracer ID appears twice in the dump")
    # each tracer's leaf, found from its position by descent from the root (never the
    # adapter's cell index)
    tcell = [hier.find(p) for p in np.asarray(tr.get("pos", np.zeros((0, 3))), float)]
    tflag = dict(zip(tid, (int(f) for f in tr.get("flag", []))))
    for kind, mask in ((("core", e1), ("labelled", cooled)) if not why else ()):
        lab, n = hier.regions(mask)
        for k in range(1, n + 1):
            sel_full = lab == k
            sel = sel_full[leaf]
            mem = sorted(t for t, cidx in zip(tid, tcell) if lab[cidx] == k)
            q, _ = X.core_full(sel, gas, gas["nH"], gas["T"], gas["xH2"], gas["xe"], snap.z,
                               any(tflag[t] for t in mem), snap.box, phi_c)
            q["labelled"] = bool(kind == "core" and (lab_cooled[sel_full] > 0).any())
            q["members"] = mem
            # the cell membership: each active cell's locator, from its own width and centre
            fw, fp = np.asarray(full["width"], float), np.asarray(full["pos"], float)
            q["cells"] = floor_mod.cells_digest(
                [int(round(np.log2(hier.w0 / fw[c])))] + [int(round(x / fw[c] - 0.5)) for x in fp[c]]
                for c in np.flatnonzero(sel_full))
            q["E_external"] = X.external_term(sel, gas, dm, snap.box)
            q["e2"] = bool(q["E_thermal"] + q["E_kinetic"] + q["W_gas"] < 0 and q["contraction"] < 0)
            idx = np.flatnonzero(sel)
            pk = np.asarray(gas["pos"], float)[idx[int(np.argmax(gas["nH"][idx]))]]
            q["peak"] = [float(x) for x in np.mod(pk, snap.box)]
            cq = X.aperture_full(dict(gas, pos=X.image_around(gas["pos"], pk, snap.box)), pk, snap.z, CORE_RA,
                                 None, None, phi_c)
            q["unavailable"] = {}
            if cq.get("empty"):
                q["cap_mass"], q["cap_n_cells"] = cq["mass"], cq["n_cells"]
                q["unavailable"].update({"cap_" + f: EMPTY for f in INQ if f not in ("mass", "n_cells")})
            else:
                q.update({"cap_" + f: cq[f] for f in INQ})
            rec[(kind, int(orig[idx[0]]))] = q
    masses = tr.get("mass")
    counts = {"in": 0, "unknown": 0, "outside_partial": 0, "out": 0}
    for i, (t, cidx) in enumerate(zip(tid, tcell)):
        w = float(np.asarray(full["width"], float)[cidx])
        r = {"cell": int(cidx), "flag": tflag[t],
             "pos": [float(x) for x in np.mod(np.asarray(tr["pos"][i], float), snap.box)],
             "nH": float(nH[cidx]), "T": float(T[cidx]), "phi": float(phi[cidx]), "level": int(lev[cidx])}
        miss = {}
        if why:
            miss.update({k: why for k in chem_fields})
        else:
            r.update(e1=bool(e1[cidx]), label=bool(cooled[cidx]), xH2=float(xh2[cidx]), xe=float(xe[cidx]))
        # the leaf's locator: its depth below the root and its index on that depth's lattice
        depth = int(round(np.log2(hier.w0 / w)))
        r["leaf"] = [depth] + [int(round(x / w - 0.5)) for x in np.asarray(full["pos"], float)[cidx]]
        # floor-affected: the sticky flag, or phi at or above the frozen threshold
        r["affected"] = bool(tflag[t] != 0 or (np.isfinite(r["phi"]) and r["phi"] >= phi_c))
        r["region"], r["region_terms"] = coverage(np.asarray(r["pos"], float), rec, snap.box)
        counts[r["region"]] += 1
        if masses is None:
            miss["mass"] = "the snapshot carries no tracer masses"
        else:
            r["mass"] = float(masses[i])
        if miss:
            r["unavailable"] = miss
        rec[("tracer", t)] = r
    rec[("region", 0)] = {"x_r200": COV_X, "r_a": R_A, "core_r": CORE_RA, "unknown_r": COV_UNKNOWN,
                          "terms": ["aperture", "core", "dm_sphere", "r200"], "not_recorded": ["clump"],
                          "union": "partial", "provisional": ["core", "dm_sphere"],
                          **{"n_" + r: n for r, n in counts.items()}}
    if snap.z in decision_z and tr:
        hosts = [(k, v) for k, v in rec.items() if k[0] == "host" and np.isfinite(v["R200"])]
        for t, tp in zip(tr["id"], np.asarray(tr["pos"], float)):
            best, bx = -1, np.inf
            for k, v in hosts:
                x = np.linalg.norm(X.nearest(tp - np.asarray(v["centre"]), snap.box)) / v["R200"]
                if x <= 1.0 and x < bx:
                    best, bx = k[1], x
            rec[("unit", int(t))] = {"unit": best}
    rec[("p2", 0)] = {"unavailable": {"inputs": NO_P2}}
    if why:
        # H2 and electron quantities of every host are unknown without chemistry
        import re as _re
        for k, v in rec.items():
            if k[0] == "host":
                for f in [f for f in v if _re.search(r"(^|_)(xH2|xe)(_|$)", f)]:
                    v.pop(f)
                    v.setdefault("unavailable", {})[f] = why
    return rec

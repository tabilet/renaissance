"""The reference record for one snapshot: the same keys and fields as the reducer's (plan
section 2, items 1 to 8), built only from the native fields with the reference's own code.
A field it cannot compute is named under "unavailable" with a reason, never dropped.
prev: the previous sampled dump's reference records ("_t" its time), for backward
differences; a host's previous state is its main progenitor by DM share."""
import numpy as np

from experiments.stg04_3d.readers.hdf5 import Snapshot
from experiments.stg04_3d.reference import const, energy, extra as X, groups, regions

R_A = 0.020
NO_R5 = "R5 needs S4's detectors, which need SciPy (approved environment)"
NO_P2 = "P2's candidates and scores need S4's detectors, which need SciPy (approved environment)"
NO_PREV = "first detection or no main progenitor holding more than half"
NO_CV = "no backward centre velocity (S-F3)"
FLUX = ("gas_in", "gas_out", "gas_net", "dm_in", "dm_out", "dm_net", "dm_n", "support", "eta",
        "residual", "vt_gas")
AP = ("bulk_v", "vr_mean", "a", "J", "inertia", "inertia_singular", "a_peculiar", "mr2", "K_res",
      "K_bulk_frame", "K_proper_frame", "radial_span", "E_thermal", "W_gas", "nH_mw", "nH_peak",
      "T_mw", "T_peak", "xH2_mw", "xH2_peak", "xe_mw", "xe_peak", "finest", "floor", "centre_v",
      "check_K_model_bulk", "check_K_model_spin", "check_sigma2_closing", "check_resid_K_bulk_spin",
      "check_resid_thermal", "check_resid_W", "check_flag_overcost", "check_flag_zero_span",
      "check_flag_singular_inertia", "gas_in", "gas_out", "gas_net")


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
    h = {"n_dm": len(ids), "dm_ids": ids, "centre": c.tolist(), "R200": R, "M200": M,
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
    g = dict(gas, pos=gpos)
    d = {"pos": dpos, "vel": dm["vel"], "mass": dm["mass"]}
    pr = _progenitor(ids, prev)
    dt = snap.t_myr - prev["_t"] if pr is not None else None
    for r in radii:
        t = f"r{r:g}"
        X.both_fluxes(h, t, g, d, c, vc, r, dr, snap.z)
        h[t + "_phi"] = float(phi(r)[0])
        h.update({t + "_" + k: v for k, v in X.incoming_full(g, c, vc, r, dr, snap.z, phi).items()})
        if pr is not None and t + "_phi" in pr:
            ring = np.abs(np.linalg.norm(gpos - c, axis=1) - r) < dr / 2
            h[t + "_work"] = float(gas["mass"][ring].sum()) * (h[t + "_phi"] - pr[t + "_phi"]) / dt
        else:
            un[t + "_work"] = NO_PREV
    sh_g = X.shell(gpos, gas["vel"], gas["mass"], c, vc, R, dr, snap.z)
    sh_d = X.shell(dpos, dm["vel"], dm["mass"], c, vc, R, dr, snap.z)
    h["R200_shell_gas"] = [sh_g["vr"], sh_g["m"]]
    h["R200_shell_dm"] = [sh_d["vr"], sh_d["m"]]
    if pr is not None and np.isfinite(pr.get("R200", np.nan)):
        h["v_s"] = (R - pr["R200"]) / dt / const.KMS_IN_KPC_PER_MYR
        X.both_fluxes(h, "R200", g, d, c, vc, R, dr, snap.z, h["v_s"])
    else:
        un["v_s"] = NO_PREV
        un.update({"R200_" + f: NO_PREV for f in FLUX})
    ac, ok, it = gasflow_centre(gpos, gas["mass"], c)
    h["ap_converged"], h["ap_iterations"] = bool(ok), int(it)
    pac = None
    if pr is not None and "ap_centre" in pr:
        pac = X.image_around(np.asarray(pr["ap_centre"], float)[None], ac, box)[0]
    q = X.aperture_full(g, ac, snap.z, R_A, pac, dt, phi_c)
    h.update({"ap_" + k: v for k, v in q.items()})
    h["ap_empty"] = bool(q.get("empty", False))
    h["ap_centre"] = np.mod(ac, box).tolist()
    if h["ap_empty"]:
        un.update({"ap_" + f: "aperture empty" for f in AP})
        return h
    h.update({"ap_check_" + k: v for k, v in X.m13_check(q, R_A).items()})
    if q["centre_v"] is not None:
        f = X.shell(gpos, gas["vel"], gas["mass"], ac, np.asarray(q["centre_v"]), R_A, dr / 4, snap.z, 0.0)
        h["ap_gas_in"], h["ap_gas_out"], h["ap_gas_net"] = f["in"], f["out"], f["net"]
    else:
        del h["ap_centre_v"]
        un.update({"ap_centre_v": NO_CV, "ap_gas_in": NO_CV, "ap_gas_out": NO_CV, "ap_gas_net": NO_CV})
    return h


def gasflow_centre(gpos, gm, start):
    from experiments.stg04_3d.reference import gasflow
    return gasflow.ap_centre(gpos, gm, start, ra=R_A)


def build(snap: Snapshot, radii=(0.05, 0.1, 0.2), dr=0.02, phi_c=0.5, min_members=32,
          decision_z=(22.0, 18.0), prev=None):
    dm, gas = snap.dm, snap.gas
    rec = {}
    for members in groups.fof_bfs(dm["pos"], snap.box, min_members=min_members):
        members = np.array(members)
        rec[("host", int(np.min(dm["id"][members])))] = _host(snap, members, radii, dr, phi_c, prev)
    tr = snap.tracers
    if snap.grid_shape is not None:
        shape = snap.grid_shape
        nH = np.asarray(gas["nH"]).reshape(-1)
        T = np.asarray(gas["T"]).reshape(-1)
        xh2 = np.asarray(gas["xH2"]).reshape(-1)
        xe = np.asarray(gas["xe"]).reshape(-1)
        # plan 5.1, all cuts inclusive: E1 T <= 500 K, label T <= 400 K
        e1 = (nH >= const.N_MIN) & (T <= const.T_E1) & (xh2 >= const.X_MIN)
        cooled = (nH >= const.N_MIN) & (T <= const.T_LABEL) & (xh2 >= const.X_MIN)
        lab_cooled = regions.flood(cooled.reshape(shape))[0].reshape(-1)
        tid = [int(t) for t in tr.get("id", [])]
        tcell = [int(x) for x in tr.get("cell", [])]
        tflag = dict(zip(tid, (int(f) for f in tr.get("flag", []))))
        for kind, mask in (("core", e1), ("labelled", cooled)):
            lab, n = regions.flood(mask.reshape(shape))
            flat = lab.reshape(-1)
            for k in range(1, n + 1):
                sel = flat == k
                mem = sorted(t for t, cidx in zip(tid, tcell) if flat[cidx] == k)
                q, _ = X.core_full(sel, gas, nH, T, xh2, xe, snap.z, any(tflag[t] for t in mem), snap.box, phi_c)
                q["labelled"] = bool(kind == "core" and (lab_cooled[sel] > 0).any())
                q["members"] = mem
                q["E_external"] = X.external_term(sel, gas, dm, snap.box)
                q["e2"] = bool(q["E_thermal"] + q["E_kinetic"] + q["W_gas"] < 0 and q["contraction"] < 0)
                rec[(kind, int(np.flatnonzero(sel)[0]))] = q
        masses = tr.get("mass")
        for i, (t, cidx) in enumerate(zip(tid, tcell)):
            r = {"cell": cidx, "e1": bool(e1[cidx]), "label": bool(cooled[cidx]), "flag": tflag[t]}
            if masses is None:
                r["unavailable"] = {"mass": "the snapshot carries no tracer masses"}
            else:
                r["mass"] = float(masses[i])
            rec[("tracer", t)] = r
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
    return rec

"""The reference record for one snapshot: the same keys and fields as the reducer's, built
only from the native fields with the reference's own code."""
import numpy as np

from experiments.stg04_3d.readers.hdf5 import Snapshot
from experiments.stg04_3d.reference import const, energy, gasflow, groups, regions


def build(snap: Snapshot, radii=(0.05, 0.1, 0.2), dr=0.02, phi_c=0.5,
          min_members=32, decision_z=(22.0, 18.0), prev_hosts=None):
    dm, gas = snap.dm, snap.gas
    allp = np.concatenate([dm["pos"], gas["pos"]])
    allm = np.concatenate([dm["mass"], gas["mass"]])
    rec = {}
    for members in groups.fof_bfs(dm["pos"], snap.box, min_members=min_members):
        members = np.array(members)
        key = ("host", int(np.min(dm["id"][members])))
        c = groups.peak(dm["pos"][members], dm["mass"][members])
        R, M = groups.r200_bisect(c, allp, allm, const.mean_matter_density(snap.z))
        h = {"n_dm": len(members), "centre": c.tolist(), "R200": R, "M200": M}
        rec[key] = h
        if not np.isfinite(R):
            continue
        sd = np.linalg.norm(dm["pos"] - c, axis=1) <= R
        sg = np.linalg.norm(gas["pos"] - c, axis=1) <= R
        P = np.concatenate([dm["pos"][sd], gas["pos"][sg]])
        V = np.concatenate([dm["vel"][sd], gas["vel"][sg]])
        Mm = np.concatenate([dm["mass"][sd], gas["mass"][sg]])
        Wd = np.concatenate([dm["width"][sd], gas["width"][sg]])
        cell = np.concatenate([np.zeros(sd.sum(), bool), np.ones(sg.sum(), bool)])
        T = np.concatenate([np.zeros(sd.sum()), gas["T"][sg]])
        W = energy.self_energy(P, Mm, Wd, cell)
        K = energy.kinetic_thermal(V, Mm, T, cell)
        h.update({"W": W, "K": K, "proxy": 2 * K / abs(W), "E": K + W,
                  "surface": energy.surface(P, V, Mm, T, cell, c, R)})
        vc = (dm["vel"][members] * dm["mass"][members, None]).sum(0) / dm["mass"][members].sum()
        rmax = max(radii)

        def phi_fn(x, c=c):
            return gasflow.phi_at(c, allp, allm, x, rmax)
        for r in radii:
            t = f"r{r:g}"
            h[t + "_gas_in"], h[t + "_gas_out"], _ = gasflow.fluxes(gas["pos"], gas["vel"], gas["mass"], c, vc, r, dr, snap.z)
            h[t + "_dm_in"], h[t + "_dm_out"], _ = gasflow.fluxes(dm["pos"], dm["vel"], dm["mass"], c, vc, r, dr, snap.z)
            h[t + "_phi"] = float(gasflow.phi_at(c, allp, allm, r, rmax))
            h[t + "_inc_T"], h[t + "_inc_epot"] = gasflow.incoming(gas["pos"], gas["vel"], gas["mass"],
                                                                   gas["T"], c, vc, r, dr, snap.z, phi_fn)
        ac, ok, it = gasflow.ap_centre(gas["pos"], gas["mass"], c)
        h["ap_converged"], h["ap_iterations"] = ok, it
        for k, v in gasflow.ap_quantities(gas, ac, snap.z).items():
            h["ap_" + k] = v
        prev = (prev_hosts or {}).get(key)
        h["v_s"] = (None if prev is None or prev.get("R200") is None else
                    (R - prev["R200"]) / (snap.t_myr - prev["t_myr"]) / const.KMS_IN_KPC_PER_MYR)
    if snap.grid_shape is not None:
        shape = snap.grid_shape
        nH = np.asarray(gas["nH"]).reshape(-1)
        T = np.asarray(gas["T"]).reshape(-1)
        xh2 = np.asarray(gas["xH2"]).reshape(-1)
        # plan 5.1, all cuts inclusive: E1 T <= 500 K, label T <= 400 K
        e1 = (nH >= const.N_MIN) & (T <= const.T_E1) & (xh2 >= const.X_MIN)
        cooled = (nH >= const.N_MIN) & (T <= const.T_LABEL) & (xh2 >= const.X_MIN)
        tr = snap.tracers
        lab_cooled = regions.flood(cooled.reshape(shape))[0].reshape(-1)
        for kind, mask in (("core", e1), ("labelled", cooled)):
            lab, n = regions.flood(mask.reshape(shape))
            flat = lab.reshape(-1)
            for k in range(1, n + 1):
                sel = flat == k
                key = (kind, int(np.flatnonzero(sel)[0]))
                mem = sorted(int(t) for t, cidx in zip(tr.get("id", []), tr.get("cell", [])) if flat[cidx] == k)
                flagged = any(int(t) in set(mem) and f for t, f in zip(tr.get("id", []), tr.get("flag", [])))
                q = regions.region_quantities(sel, gas, nH, T, snap.z, flagged, phi_c)
                q["labelled"] = bool(kind == "core" and (lab_cooled[sel] > 0).any())
                q["members"] = mem
                rec[key] = q
    if snap.z in decision_z and snap.tracers:
        hosts = [(k, v) for k, v in rec.items() if k[0] == "host" and np.isfinite(v["R200"])]
        for tid, tp in zip(snap.tracers["id"], snap.tracers["pos"]):
            best, bx = -1, np.inf
            for k, v in hosts:
                x = np.linalg.norm(np.asarray(tp) - v["centre"]) / v["R200"]
                if x <= 1.0 and x < bx:
                    best, bx = k[1], x
            rec[("unit", int(tid))] = {"unit": best}
    return rec

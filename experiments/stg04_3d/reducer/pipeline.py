"""The reducer on one snapshot: every record the reference pass recomputes (plan section 2's
list, items 1 to 8), keyed outcome-blind so the two can be matched in both directions:
hosts by their smallest DM particle ID, cores by their smallest cell index, tracers by ID."""
from dataclasses import dataclass, field

import numpy as np

from experiments.stg04_3d.readers.hdf5 import Snapshot
from experiments.stg04_3d.reducer import aperture, binding, constants as c, cores, flows, halos, links


@dataclass
class Config:
    fixed_radii: tuple = (0.05, 0.1, 0.2)      # proper kpc, frozen from T2
    shell_dr: float = 0.02
    n_min_e1: float = 1e2                      # E1 cuts, frozen from T2 (provisional)
    x_min_e1: float = 1e-4
    phi_c: float = 0.5
    min_members: int = 32
    decision_z: tuple = (22.0, 18.0)


def _host(snap, members, cfg, prev):
    dm = snap.dm
    p, m = dm["pos"][members], dm["mass"][members]
    cen = halos.shrinking_sphere(p, m)
    allp = np.vstack([dm["pos"], snap.gas["pos"]])
    allm = np.concatenate([dm["mass"], snap.gas["mass"]])
    R, M = halos.r200(cen, allp, allm, c.rho_mean_matter(snap.z))
    rec = {"n_dm": int(len(members)), "centre": cen.tolist(), "R200": R, "M200": M}
    if not np.isfinite(R):
        return rec
    inside_dm = ((dm["pos"] - cen) ** 2).sum(1) <= R * R
    inside_g = ((snap.gas["pos"] - cen) ** 2).sum(1) <= R * R
    pos = np.vstack([dm["pos"][inside_dm], snap.gas["pos"][inside_g]])
    vel = np.vstack([dm["vel"][inside_dm], snap.gas["vel"][inside_g]])
    mass = np.concatenate([dm["mass"][inside_dm], snap.gas["mass"][inside_g]])
    width = np.concatenate([dm["width"][inside_dm], snap.gas["width"][inside_g]])
    cell = np.concatenate([np.zeros(inside_dm.sum(), bool), np.ones(inside_g.sum(), bool)])
    T = np.concatenate([np.zeros(inside_dm.sum()), snap.gas["T"][inside_g]])
    b = binding.binding(pos, vel, mass, width, cell, T)
    rec.update({"W": b["W"], "K": b["K"], "proxy": b["proxy"], "E": b["E"],
                "surface": binding.surface_term(pos, vel, mass, T, cell, cen, R)})
    vc = np.average(dm["vel"][members], axis=0, weights=m)
    rmax = max(cfg.fixed_radii)
    phi = flows.potential_profile(cen, allp, allm, cfg.fixed_radii, rmax)
    gas = {"pos": snap.gas["pos"], "vel": snap.gas["vel"], "mass": snap.gas["mass"], "T": snap.gas["T"],
           "species": {"xH2": snap.gas["xH2"], "xe": snap.gas["xe"]}}
    dmd = {"pos": dm["pos"], "vel": dm["vel"], "mass": dm["mass"]}
    phif = flows.potential_function(cen, allp, allm, rmax)
    for r, ph in zip(cfg.fixed_radii, phi):
        f = flows.surface_fluxes(gas, dmd, cen, vc, r, cfg.shell_dr, snap.z)
        tag = f"r{r:g}"
        rec[tag + "_gas_in"], rec[tag + "_gas_out"] = f["gas"]["in"], f["gas"]["out"]
        rec[tag + "_dm_in"], rec[tag + "_dm_out"] = f["dm"]["in"], f["dm"]["out"]
        rec[tag + "_phi"] = float(ph)
        inc = flows.incoming_state(gas, cen, vc, r, cfg.shell_dr, snap.z, phi=phif)
        rec[tag + "_inc_T"] = inc.get("T", float("nan"))
        rec[tag + "_inc_epot"] = inc.get("e_potential", float("nan"))
    # aperture (S-F1) from the DM peak
    g = snap.gas
    ac, ok, it = aperture.iterate_centre(g["pos"], g["mass"], cen)
    rec["ap_converged"], rec["ap_iterations"] = ok, it
    ar = aperture.record(g, ac, snap.z, phi_c=cfg.phi_c)
    for k in ("mass", "a", "vr_mean", "K_res", "E_thermal", "W_gas"):
        if k in ar:
            rec["ap_" + k] = ar[k]
    if prev is not None and prev.get("R200") is not None:
        rec["v_s"] = flows.surface_speed(R, prev["R200"], snap.t_myr - prev["t_myr"])
    else:
        rec["v_s"] = None                         # first detection: R_200 flux not reported
    return rec


def reduce(snap: Snapshot, cfg=None, prev_hosts=None):
    cfg = cfg or Config()
    labels = halos.fof(snap.dm["pos"], snap.box, min_members=cfg.min_members)
    out = {}
    for g in range(labels.max() + 1):
        mem = np.flatnonzero(labels == g)
        key = ("host", int(snap.dm["id"][mem].min()))
        prev = (prev_hosts or {}).get(key)
        out[key] = _host(snap, mem, cfg, prev)
    if snap.grid_shape is not None:
        g = snap.gas
        shape = snap.grid_shape
        nH, T, xh2 = (np.asarray(g[k]).reshape(shape) for k in ("nH", "T", "xH2"))
        core_lab, n_core, lab_lab, n_lab = cores.cores_and_labels(nH, T, xh2, cfg.n_min_e1, cfg.x_min_e1)
        tr = snap.tracers
        for kind, lab, n in (("core", core_lab, n_core), ("labelled", lab_lab, n_lab)):
            mem = cores.members(lab, tr.get("cell", []), tr.get("id", []))
            for k in range(1, n + 1):
                region = lab == k
                key = (kind, int(np.flatnonzero(region.reshape(-1)).min()))
                flagged = any(f for t, f in zip(tr.get("id", []), tr.get("flag", []))
                              if t in set(mem.get(k, [])))
                st = cores.core_state(region, g["pos"], g["vel"], g["mass"], g["width"], nH, T, xh2,
                                      g["xe"], g["level"], g["phi"], snap.z,
                                      labelled=lab_lab if kind == "core" else None,
                                      flagged_members=flagged, phi_c=cfg.phi_c)
                st = {f: st[f] for f in ("mass", "n_cells", "r_half", "contraction", "E_thermal",
                                          "W_gas", "floor", "finest", "labelled", "centre")}
                st["members"] = mem.get(k, [])
                out[key] = st
    if snap.z in cfg.decision_z and snap.tracers:
        hosts = [(k, v) for k, v in out.items() if k[0] == "host" and np.isfinite(v["R200"])]
        units = links.assign_units(snap.tracers["pos"], [v["centre"] for _, v in hosts],
                                   [v["R200"] for _, v in hosts])
        for tid, u in zip(snap.tracers["id"], units):
            out[("unit", int(tid))] = {"unit": hosts[u][0][1] if u >= 0 else -1}
    return out

"""The reducer on one snapshot: every record of plan section 2's list, items 1 to 8, keyed
outcome-blind so the two paths can be matched in both directions: hosts by their smallest DM
particle ID, cores by their smallest cell index, tracers by ID (Dots, 0054989 item 2).

Each record holds every required field, or names it under "unavailable" with a reason (a first
detection has no backward difference; R5 and P2's inputs need S4, which needs SciPy). Fields
are never dropped. Geometry is periodic: positions relative to a centre are minimum images,
and centres are found on unwrapped members and wrapped back into the box (item 8).

prev: the previous sampled dump's reducer records, for backward differences. A host's
previous state is its main progenitor by DM share, never the record under the same key.
"""
from dataclasses import dataclass

import numpy as np

from experiments.stg04_3d.readers.hdf5 import Snapshot
from experiments.stg04_3d.reducer import aperture, binding, constants as c, cores, flows, halos, links

R5_REASON = "R5 needs S4's detectors, which need SciPy (approved environment)"
P2_REASON = "P2's candidates and scores need S4's detectors, which need SciPy (approved environment)"
FIRST = "first detection or no main progenitor holding more than half"
AP_FIELDS = ("bulk_v", "vr_mean", "a", "J", "inertia", "inertia_singular", "a_peculiar", "mr2", "K_res",
             "K_bulk_frame", "K_proper_frame", "radial_span", "E_thermal", "W_gas", "nH_mw", "nH_peak",
             "T_mw", "T_peak", "xH2_mw", "xH2_peak", "xe_mw", "xe_peak", "finest", "floor", "centre_v",
             "check_K_model_bulk", "check_K_model_spin", "check_sigma2_closing", "check_resid_K_bulk_spin",
             "check_resid_thermal", "check_resid_W", "check_flag_overcost", "check_flag_zero_span",
             "check_flag_singular_inertia", "gas_in", "gas_out", "gas_net")


@dataclass
class Config:
    fixed_radii: tuple = (0.05, 0.1, 0.2)      # proper kpc, frozen from T2
    shell_dr: float = 0.02
    phi_c: float = 0.5
    min_members: int = 32
    decision_z: tuple = (22.0, 18.0)


def minimum_image(d, box):
    """Nearest image, ties at exactly half a box going to -box/2 (the convention both paths
    state, so a pair at exactly half a box apart is placed the same way)."""
    d = np.asarray(d, float)
    return d - box * np.floor(d / box + 0.5)


def around(pos, centre, box):
    """Positions as the nearest periodic images around centre."""
    return np.asarray(centre, float) + minimum_image(np.asarray(pos, float) - centre, box)


def _centre(pos, mass, box):
    ref = np.asarray(pos, float)[0]
    un = around(pos, ref, box)
    return np.mod(halos.shrinking_sphere(un, mass), box)


def _main_progenitor(ids, prev):
    """The previous host holding the largest share of these particles, with its share."""
    if not prev:
        return None, 0.0
    ids = set(ids)
    best, share = None, 0.0
    for k, v in sorted((k, v) for k, v in prev.items() if isinstance(k, tuple) and k[0] == "host"):
        s = len(ids & set(v["dm_ids"])) / len(ids)
        if s > share:
            best, share = k, s
    return best, share


def _fluxes_at(rec, tag, gas, dmd, cen, vc, radius, cfg, z, v_s=0.0):
    f = flows.surface_fluxes(gas, dmd, cen, vc, radius, cfg.shell_dr, z, v_s)
    rec[tag + "_gas_in"], rec[tag + "_gas_out"], rec[tag + "_gas_net"] = f["gas"]["in"], f["gas"]["out"], f["gas"]["net"]
    rec[tag + "_dm_in"], rec[tag + "_dm_out"], rec[tag + "_dm_net"] = f["dm"]["in"], f["dm"]["out"], f["dm"]["net"]
    rec[tag + "_dm_n"] = f["dm"]["n"]
    rec[tag + "_support"] = f["dm"]["n"] >= flows.MIN_DM_SUPPORT
    rec[tag + "_eta"] = f["eta"]
    rec[tag + "_residual"] = f["residual"]
    rec[tag + "_vt_gas"] = f["gas"]["vt"]


def _incoming(rec, tag, gas, cen, vc, radius, cfg, z, phif):
    inc = flows.incoming_state(gas, cen, vc, radius, cfg.shell_dr, z, phi=phif)
    for f, k in (("T", "inc_T"), ("xH2", "inc_xH2"), ("xe", "inc_xe"), ("p_radial", "inc_p_radial"),
                 ("p_tangential", "inc_p_tangential"), ("e_kinetic", "inc_e_kinetic"),
                 ("e_enthalpy", "inc_e_enthalpy"), ("e_potential", "inc_epot")):
        rec[tag + "_" + k] = inc.get(f, float("nan"))


def _shell_arrays(pos, vel, mass, cen, vc, R, dr, z):
    r, vr, _ = flows.radial(pos, vel, cen, vc, z)
    sel = np.abs(r - R) < dr / 2
    return [vr[sel].tolist(), np.asarray(mass, float)[sel].tolist()]


def _host(snap, members, cfg, prev):
    box = snap.box
    dm, g = snap.dm, snap.gas
    ids = sorted(int(x) for x in dm["id"][members])
    cen = _centre(dm["pos"][members], dm["mass"][members], box)
    allp = around(np.vstack([dm["pos"], g["pos"]]), cen, box)
    allm = np.concatenate([dm["mass"], g["mass"]])
    dmp, gp = around(dm["pos"], cen, box), around(g["pos"], cen, box)
    R, M = halos.r200(cen, allp, allm, c.rho_mean_matter(snap.z))
    rec = {"n_dm": len(ids), "dm_ids": ids, "centre": cen.tolist(), "R200": R, "M200": M,
           "unavailable": {"R5": R5_REASON}}
    un = rec["unavailable"]
    if not np.isfinite(R):
        for f in ("W", "K", "E", "proxy", "surface", "offset", "rho_dm_local", "rho_gas_local",
                  "shape_ba", "shape_ca", "tide"):
            un[f] = "no R_200"
        return rec
    ind = ((dmp - cen) ** 2).sum(1) <= R * R
    ing = ((gp - cen) ** 2).sum(1) <= R * R
    pos = np.vstack([dmp[ind], gp[ing]])
    vel = np.vstack([dm["vel"][ind], g["vel"][ing]])
    mass = np.concatenate([dm["mass"][ind], g["mass"][ing]])
    width = np.concatenate([dm["width"][ind], g["width"][ing]])
    cell = np.concatenate([np.zeros(ind.sum(), bool), np.ones(ing.sum(), bool)])
    T = np.concatenate([np.zeros(ind.sum()), g["T"][ing]])
    b = binding.binding(pos, vel, mass, width, cell, T)
    rec.update({"W": b["W"], "K": b["K"], "proxy": b["proxy"], "E": b["E"]})
    rec.update(_r4_inputs(dmp[ind] - cen, dm["mass"][ind], g["mass"][ing], R,
                          allp - cen, allm, ~np.concatenate([ind, ing])))
    # the surface term from the whole shell about R_200 (inside and outside), in the frame of
    # the mass within R_200, normalized for the shell's full width (item 8)
    v_cm = np.average(vel, axis=0, weights=mass)
    allv = np.vstack([dm["vel"], g["vel"]]) - v_cm
    allT = np.concatenate([np.zeros(len(dm["mass"])), g["T"]])
    allcell = np.concatenate([np.zeros(len(dm["mass"]), bool), np.ones(len(g["mass"]), bool)])
    rec["surface"] = binding.surface_term(allp, allv, allm, allT, allcell, cen, R)
    rec["offset"] = float(np.sqrt(((np.average(gp[ing], axis=0, weights=g["mass"][ing]) - cen) ** 2).sum())) \
        if ing.any() else float("nan")
    vc = np.average(dm["vel"][members], axis=0, weights=dm["mass"][members])
    rmax = max(cfg.fixed_radii)
    phi = flows.potential_profile(cen, allp, allm, cfg.fixed_radii, rmax)
    phif = flows.potential_function(cen, allp, allm, rmax)
    gas = {"pos": gp, "vel": g["vel"], "mass": g["mass"], "T": g["T"],
           "species": {"xH2": g["xH2"], "xe": g["xe"]}}
    dmd = {"pos": dmp, "vel": dm["vel"], "mass": dm["mass"]}
    pk, share = _main_progenitor(ids, prev)
    pr = prev[pk] if pk is not None and share > 0.5 else None
    dt = snap.t_myr - prev["_t"] if pr is not None else None
    for r, ph in zip(cfg.fixed_radii, phi):
        tag = f"r{r:g}"
        _fluxes_at(rec, tag, gas, dmd, cen, vc, r, cfg, snap.z)
        rec[tag + "_phi"] = float(ph)
        _incoming(rec, tag, gas, cen, vc, r, cfg, snap.z, phif)
        if pr is not None and tag + "_phi" in pr:
            shell = np.abs(np.sqrt(((gp - cen) ** 2).sum(1)) - r) < cfg.shell_dr / 2
            rec[tag + "_work"] = float(g["mass"][shell].sum()) * (float(ph) - pr[tag + "_phi"]) / dt
        else:
            un[tag + "_work"] = FIRST
    # R_200: the moving surface, v_s by a backward difference over the main progenitor
    rec["R200_shell_gas"] = _shell_arrays(gp, g["vel"], g["mass"], cen, vc, R, cfg.shell_dr, snap.z)
    rec["R200_shell_dm"] = _shell_arrays(dmp, dm["vel"], dm["mass"], cen, vc, R, cfg.shell_dr, snap.z)
    if pr is not None and np.isfinite(pr.get("R200", np.nan)):
        rec["v_s"] = flows.surface_speed(R, pr["R200"], dt)
        _fluxes_at(rec, "R200", gas, dmd, cen, vc, R, cfg, snap.z, rec["v_s"])
    else:
        un["v_s"] = FIRST
        for f in ("gas_in", "gas_out", "gas_net", "dm_in", "dm_out", "dm_net", "dm_n", "support",
                  "eta", "residual", "vt_gas"):
            un["R200_" + f] = FIRST
    # the aperture (S-F1 to S-F5), centred by iteration from the DM peak
    ac, ok, it = aperture.iterate_centre(gp, g["mass"], cen)
    rec["ap_converged"], rec["ap_iterations"] = bool(ok), int(it)
    pac = None
    if pr is not None and "ap_centre" in pr:
        pac = np.asarray(pr["ap_centre"], float)
        pac = ac + minimum_image(pac - ac, box)
    gl = dict(g, pos=gp)
    ar = aperture.record(gl, ac, snap.z, prev_centre=pac, dt_myr=dt, phi_c=cfg.phi_c)
    for k, v in ar.items():
        rec["ap_" + k] = v
    rec["ap_empty"] = bool(ar.get("empty", False))
    rec["ap_centre"] = np.mod(ac, box).tolist()
    if rec["ap_empty"]:
        for f in AP_FIELDS:
            un["ap_" + f] = "aperture empty"
        return rec
    if not ar.get("empty"):
        for k, v in aperture.energy_check(ar).items():
            rec["ap_check_" + k] = v
    if ar.get("centre_v") is not None:
        # S-F3: the surface moves with the aperture's centre, so velocities are taken relative
        # to that centre's backward-difference velocity and v_s = 0 in that frame
        vcen = np.asarray(ar["centre_v"], float)
        f = flows.shell_flux(gp, g["vel"], g["mass"], ac, vcen, aperture.R_A_KPC, cfg.shell_dr / 4, snap.z, 0.0)
        rec["ap_gas_in"], rec["ap_gas_out"], rec["ap_gas_net"] = f["in"], f["out"], f["net"]
    else:
        for f in ("gas_in", "gas_out", "gas_net"):
            un["ap_" + f] = "no backward centre velocity (S-F3)"
    if "ap_centre_v" in rec and rec["ap_centre_v"] is None:
        del rec["ap_centre_v"]
        un["ap_centre_v"] = "no backward centre velocity (S-F3)"
    return rec


def _r4_inputs(d_dm, m_dm, m_gas, R, d_all, m_all, outside):
    """Baseline H's R4 inputs (plan section 5.1): mean DM and gas density within R_200, the
    DM shape as axis ratios b/a and c/a of the mass tensor, and the tide, the largest
    eigenvalue of the tidal tensor at the centre from the mass between R_200 and 3 R_200,
    in (km/s / kpc)^2."""
    vol = 4 / 3 * np.pi * R ** 3
    S = (m_dm[:, None, None] * d_dm[:, :, None] * d_dm[:, None, :]).sum(0)
    lam = np.sort(np.linalg.eigvalsh(S))[::-1]
    r = np.sqrt((d_all ** 2).sum(1))
    sel = outside & (r > R) & (r <= 3 * R)
    dd, mm, rr = d_all[sel], m_all[sel], r[sel]
    Tt = c.G * (mm[:, None, None] * (3 * dd[:, :, None] * dd[:, None, :] -
                                     (rr ** 2)[:, None, None] * np.eye(3)) / (rr ** 5)[:, None, None]).sum(0)
    return {"rho_dm_local": float(m_dm.sum()) / vol, "rho_gas_local": float(m_gas.sum()) / vol,
            "shape_ba": float(np.sqrt(lam[1] / lam[0])), "shape_ca": float(np.sqrt(lam[2] / lam[0])),
            "tide": float(np.linalg.eigvalsh(Tt).max()) if sel.any() else 0.0}


def _external(region, g, dm, box):
    """Each core's external term: its gas in the softened potential of all other mass."""
    sel = np.asarray(region, bool).reshape(-1)
    cpos = g["pos"][sel]
    cen = cpos[0]
    p = around(cpos, cen, box)
    others = np.vstack([around(dm["pos"], cen, box), around(g["pos"][~sel], cen, box)])
    om = np.concatenate([dm["mass"], g["mass"][~sel]])
    ow = np.concatenate([dm["width"], g["width"][~sel]])
    cw = g["width"][sel]
    tot = 0.0
    for x, m, w in zip(p, g["mass"][sel], cw):
        r2 = ((others - x) ** 2).sum(1) + np.maximum(ow, w) ** 2
        tot += -c.G * m * float((om / np.sqrt(r2)).sum())
    return tot


def reduce(snap: Snapshot, cfg=None, prev=None):
    """prev: the previous sampled dump's reducer records (with "_t", its time), or None."""
    cfg = cfg or Config()
    labels = halos.fof(snap.dm["pos"], snap.box, min_members=cfg.min_members)
    out = {}
    for gi in range(labels.max() + 1):
        mem = np.flatnonzero(labels == gi)
        key = ("host", int(snap.dm["id"][mem].min()))
        out[key] = _host(snap, mem, cfg, prev)
    g, tr = snap.gas, snap.tracers
    if snap.grid_shape is not None:
        shape = snap.grid_shape
        nH, T, xh2 = (np.asarray(g[k]).reshape(shape) for k in ("nH", "T", "xH2"))
        core_lab, n_core, lab_lab, n_lab = cores.cores_and_labels(nH, T, xh2)   # plan 5.1's frozen cuts
        e1 = core_lab.reshape(-1) > 0
        lab = lab_lab.reshape(-1) > 0
        for kind, lb, n in (("core", core_lab, n_core), ("labelled", lab_lab, n_lab)):
            mem = cores.members(lb, tr.get("cell", []), tr.get("id", []))
            for k in range(1, n + 1):
                region = lb == k
                key = (kind, int(np.flatnonzero(region.reshape(-1)).min()))
                ms = set(mem.get(k, []))
                flagged = any(f for t, f in zip(tr.get("id", []), tr.get("flag", [])) if t in ms)
                flat = region.reshape(-1)
                peak = np.flatnonzero(flat)[int(np.argmax(nH.reshape(-1)[flat]))]
                cpos = around(g["pos"], g["pos"][peak], snap.box)
                st = cores.core_state(region, cpos, g["vel"], g["mass"], g["width"], nH, T, xh2,
                                      g["xe"], g["level"], g["phi"], snap.z,
                                      labelled=lab_lab if kind == "core" else None,
                                      flagged_members=flagged, phi_c=cfg.phi_c)
                st.pop("bulk_v", None)
                st["centre"] = np.mod(st["centre"], snap.box).tolist()
                st["members"] = mem.get(k, [])
                st["E_external"] = _external(region, g, snap.dm, snap.box)
                st["e2"] = bool(st["E_thermal"] + st["E_kinetic"] + st["W_gas"] < 0 and st["contraction"] < 0)
                out[key] = st
        for tid, cell, fl, tm in zip(tr.get("id", []), tr.get("cell", []), tr.get("flag", []),
                                     tr.get("mass", [None] * len(tr.get("id", [])))):
            rec = {"cell": int(cell), "e1": bool(e1[cell]), "label": bool(lab[cell]), "flag": int(fl)}
            if tm is None:
                rec["unavailable"] = {"mass": "the snapshot carries no tracer masses"}
            else:
                rec["mass"] = float(tm)
            out[("tracer", int(tid))] = rec
    if snap.z in cfg.decision_z and tr:
        hosts = [(k, v) for k, v in out.items() if k[0] == "host" and np.isfinite(v["R200"])]
        cs = [v["centre"] for _, v in hosts]
        tp = np.asarray(tr["pos"], float)
        # minimum-image distances to each centre, then the smallest r / R_200
        units = np.full(len(tp), -1)
        if hosts:
            d = np.stack([np.sqrt((minimum_image(tp - np.asarray(ct), snap.box) ** 2).sum(1)) for ct in cs], 1)
            x = d / np.asarray([v["R200"] for _, v in hosts])[None]
            best = np.argmin(x, axis=1)
            units = np.where(x[np.arange(len(tp)), best] <= 1.0, best, -1)
        for tid, u in zip(tr["id"], units):
            out[("unit", int(tid))] = {"unit": hosts[u][0][1] if u >= 0 else -1}
    out[("p2", 0)] = {"unavailable": {"inputs": P2_REASON}}
    return out

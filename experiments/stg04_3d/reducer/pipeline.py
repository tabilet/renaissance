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

from experiments.stg04_3d.readers import floor as floor_mod
from experiments.stg04_3d.readers.hdf5 import Snapshot
from experiments.stg04_3d.reducer import aperture, binding, constants as c, cores, flows, halos, links
from experiments.stg04_3d.reducer import surfaces
from experiments.stg04_3d.reducer.surfaces import surface_fields

R5_REASON = "R5 needs S4's detectors, which need SciPy (approved environment)"
P2_REASON = "P2's candidates and scores need S4's detectors, which need SciPy (approved environment)"
FIRST = "first detection or no main progenitor holding more than half"
NO_CENTRE = "aperture centre failed: unknown coverage"
NO_SPECIES = "the snapshot carries no species fields"
HOST_NEEDS_R200 = ("W", "K", "E", "proxy", "surface", "offset", "rho_dm_local", "rho_gas_local",
                   "shape_ba", "shape_ca", "tide")
AP_RECORD = ("mass", "n_cells", "bulk_v", "vr_mean", "a", "J", "inertia", "inertia_singular", "a_peculiar",
             "mr2", "K_res", "K_bulk_frame", "K_proper_frame", "radial_span", "E_thermal", "W_gas",
             "nH_mw", "nH_peak", "T_mw", "T_peak", "xH2_mw", "xH2_peak", "xe_mw", "xe_peak", "finest",
             "floor", "centre_v")
CHECKS = ("K_model_bulk", "K_model_spin", "sigma2", "K_model", "resid_K", "sigma2_closing",
          "resid_thermal", "resid_thermal_peak", "resid_W", "edge_speed", "edge_check", "flag_overcost",
          "flag_zero_span", "flag_singular_inertia")
AP_FIELDS = AP_RECORD + ("E_external",) + tuple("check_" + k for k in CHECKS)
# the aperture quantities recorded within each fixed radius and in each core's common aperture
IN_FIELDS = ("mass", "n_cells", "bulk_v", "vr_mean", "a", "J", "K_res", "K_bulk_frame", "K_proper_frame",
             "E_thermal", "W_gas", "nH_mw", "nH_peak", "T_mw", "T_peak", "xH2_mw", "xH2_peak", "xe_mw",
             "xe_peak", "finest", "floor")
CORE_AP_KPC = 0.020           # the common core aperture, 20 pc around each core's density peak
TRACER_STATE = ("nH", "T", "xH2", "xe", "phi")       # read from the tracer's cell
# Plan section 6.6's regional coverage, its union counted once per tracer: within 3 R_200 of a
# recorded group, within a host's aperture or its DM-peak sphere, or within 20 pc of a core's
# density peak. A host whose aperture centre did not converge (or was not computed) leaves its
# aperture unknown; every centre iterate moves at most r_a, so that aperture lies within
# (MAX_ITER + 1) r_a of the DM centre, and a tracer there and in no other term is "unknown".
# The stand-in records no section 6.4 clumps, so the clump term is not recorded (open) and the
# result is a partial union: missing every recorded term is "outside_partial", never "out",
# which needs every term recorded (Dots' review of 727a583, item 1). The core term's 20 pc
# sphere about the density peak is provisional until the core-neighbourhood convention is
# frozen, and the DM-peak sphere uses the stand-in's group centre in place of the native DM
# density peak.
COVERAGE = {"x_r200": 3.0, "r_a": aperture.R_A_KPC, "core_r": CORE_AP_KPC,
            "unknown_r": (aperture.MAX_ITER + 1) * aperture.R_A_KPC,
            "terms": ["aperture", "core", "dm_sphere", "r200"], "not_recorded": ["clump"],
            "union": "partial", "provisional": ["core", "dm_sphere"]}
REGIONS = ("in", "unknown", "outside_partial", "out")


@dataclass
class Config:
    fixed_radii: tuple = (0.05, 0.1, 0.2)      # proper kpc, frozen from T2
    shell_dr: float = 0.02
    floor: floor_mod.Floor = None     # T1's frozen threshold and its provenance; no default
    run: floor_mod.Run = None         # the production run: identity, T1 link, tracer weight
    min_members: int = 32
    decision_z: tuple = (22.0, 18.0)

    @property
    def phi_c(self):
        return floor_mod.require(self.floor).phi_c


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


def _prefixed(rec, tag, d):
    for k, v in d.items():
        rec[f"{tag}_{k}"] = v


def _phi_other(pos_sel, m_sel, w_sel, pos_o, m_o, w_o):
    """The softened potential energy of selected gas in the field of all other mass."""
    tot = 0.0
    for x, m, w in zip(pos_sel, m_sel, w_sel):
        r2 = ((pos_o - x) ** 2).sum(1) + np.maximum(w_o, w) ** 2
        tot += -c.G * m * float((m_o / np.sqrt(r2)).sum())
    return tot


def _aperture_external(gl, dm, centre, r_a):
    """The aperture gas's potential energy in the field of all other mass (gas and DM)."""
    r = np.sqrt(((gl["pos"] - centre) ** 2).sum(1))
    sel = r <= r_a
    others_p = np.vstack([dm["pos"], gl["pos"][~sel]])
    others_m = np.concatenate([dm["mass"], gl["mass"][~sel]])
    others_w = np.concatenate([dm["width"], gl["width"][~sel]])
    return _phi_other(gl["pos"][sel], gl["mass"][sel], gl["width"][sel], others_p, others_m, others_w)


def _host(snap, members, cfg, prev):
    box = snap.box
    dm, g = snap.dm, snap.gas
    ids = sorted(int(x) for x in dm["id"][members])
    cen = _centre(dm["pos"][members], dm["mass"][members], box)
    allp = around(np.vstack([dm["pos"], g["pos"]]), cen, box)
    allm = np.concatenate([dm["mass"], g["mass"]])
    dmp, gp = around(dm["pos"], cen, box), around(g["pos"], cen, box)
    R, M = halos.r200(cen, allp, allm, c.rho_mean_matter(snap.z))
    rec = {"n_dm": len(ids), "dm_ids": ids, "M_dm_fof": float(dm["mass"][members].sum()),
           "centre": cen.tolist(), "R200": R, "M200": M, "unavailable": {"R5": R5_REASON}}
    un = rec["unavailable"]
    if not np.isfinite(R):
        un.update({f: "no R_200" for f in HOST_NEEDS_R200})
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
    # the mass within R_200, normalized for the shell's full width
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
    species = g.get("species", {})
    G = {"d": gp - cen, "v": g["vel"], "m": g["mass"], "T": g["T"], "species": species}
    D = {"d": dmp - cen, "v": dm["vel"], "m": dm["mass"]}
    prof = surfaces.profile(G["d"], G["m"], D["d"], D["m"])
    phig = phif(np.sqrt((G["d"] ** 2).sum(1)))
    rec["profile"] = prof
    gas_r = np.sqrt((G["d"] ** 2).sum(1))
    pk, share = _main_progenitor(ids, prev)
    pr = prev[pk] if pk is not None and share > 0.5 else None
    dt = snap.t_myr - prev["_t"] if pr is not None else None
    for r, ph in zip(cfg.fixed_radii, phi):
        tag = f"r{r:g}"
        _prefixed(rec, tag, surfaces.surface(G, D, vc, r, cfg.shell_dr, snap.z, 0.0, phig))
        rec[tag + "_phi"] = float(ph)
        rec[tag + "_shell"] = {"dr": cfg.shell_dr, "v_frame": vc.tolist(),
                               "gas": surfaces.shell_contents(G["d"], G["v"], G["m"], G["T"], species, r, cfg.shell_dr),
                               "dm": surfaces.shell_contents(D["d"], D["v"], D["m"], None, None, r, cfg.shell_dr)}
        rec[tag + "_M_gas_enc"] = surfaces.enclosed(G["d"], G["m"], r)
        rec[tag + "_M_dm_enc"] = surfaces.enclosed(D["d"], D["m"], r)
        if pr is not None and "profile" in pr:
            rec[tag + "_work"] = surfaces.work(gas_r, G["m"], prof, pr["profile"], r, dt)
        else:
            un[tag + "_work"] = FIRST
    rec["R200_M_gas_enc"] = surfaces.enclosed(G["d"], G["m"], R)
    rec["R200_M_dm_enc"] = surfaces.enclosed(D["d"], D["m"], R)
    rec["R200_shell"] = {"dr": cfg.shell_dr, "v_frame": vc.tolist(),
                         "gas": surfaces.shell_contents(G["d"], G["v"], G["m"], G["T"], species, R, cfg.shell_dr),
                         "dm": surfaces.shell_contents(D["d"], D["v"], D["m"], None, None, R, cfg.shell_dr)}
    if pr is not None and np.isfinite(pr.get("R200", np.nan)):
        rec["v_s"] = flows.surface_speed(R, pr["R200"], dt)
        _prefixed(rec, "R200", surfaces.surface(G, D, vc, R, cfg.shell_dr, snap.z, rec["v_s"], phig))
    else:
        un["v_s"] = FIRST
        un.update({"R200_" + f: FIRST for f in surface_fields(species)})
    gl = dict(g, pos=gp)
    # the aperture quantities within each fixed radius, about the host's DM centre
    for r in cfg.fixed_radii:
        q = aperture.record(gl, cen, snap.z, r_a=r, phi_c=cfg.phi_c)
        if q.get("empty"):
            rec[f"r{r:g}_in_mass"], rec[f"r{r:g}_in_n_cells"] = 0.0, 0
            un.update({f"r{r:g}_in_{f}": "aperture empty" for f in IN_FIELDS if f not in ("mass", "n_cells")})
            continue
        q.pop("empty", None)
        q.pop("centre_v", None)
        for f in IN_FIELDS:
            rec[f"r{r:g}_in_{f}"] = q[f]
    # the aperture around the DM density peak, as the sensitivity case, always recorded, its
    # surface moving with the DM centre's backward velocity from the main progenitor
    pdc = cen + minimum_image(np.asarray(pr["centre"], float) - cen, box) if pr is not None else None
    _aperture_fields(rec, "apdm", gl, dm | {"pos": dmp}, cen, snap.z, cfg, pdc, dt, species, phig, un)
    # the aperture (S-F1 to S-F5), centred by iteration from the DM peak
    ac, ok, it = aperture.iterate_centre(gp, g["mass"], cen)
    rec["ap_converged"], rec["ap_iterations"] = bool(ok), int(it)
    rec["ap_centre"] = np.mod(ac, box).tolist()
    if not ok:
        un.update({"ap_" + f: NO_CENTRE for f in AP_FIELDS + tuple(surface_fields(species)) + ("shell", "empty")})
        return rec
    pac = None
    if pr is not None and pr.get("ap_converged") and "ap_centre" in pr:
        pac = ac + minimum_image(np.asarray(pr["ap_centre"], float) - ac, box)
    _aperture_fields(rec, "ap", gl, dm | {"pos": dmp}, ac, snap.z, cfg, pac, dt, species, phig, un)
    return rec


def _aperture_fields(rec, tag, gl, dm, centre, z, cfg, prev_centre, dt, species, phig, un):
    """The aperture record, its energy check and its moving flux surface, under one prefix."""
    ar = aperture.record(gl, centre, z, prev_centre=prev_centre, dt_myr=dt, phi_c=cfg.phi_c)
    rec[tag + "_mass"], rec[tag + "_n_cells"] = ar["mass"], ar["n_cells"]
    rec[tag + "_empty"] = bool(ar.get("empty", False))
    if rec[tag + "_empty"]:
        un.update({f"{tag}_{f}": "aperture empty" for f in AP_FIELDS + tuple(surface_fields(species)) + ("shell",)
                   if f not in ("mass", "n_cells")})
        return
    ar.pop("empty", None)
    ar["E_external"] = _aperture_external(gl, dm, centre, aperture.R_A_KPC)
    for k, v in ar.items():
        rec[f"{tag}_{k}"] = v
    for k, v in aperture.energy_check(ar).items():
        rec[f"{tag}_check_{k}"] = v
    G = {"d": gl["pos"] - centre, "v": gl["vel"], "m": gl["mass"], "T": gl["T"], "species": species}
    Dc = {"d": dm["pos"] - centre, "v": dm["vel"], "m": dm["mass"]}
    dr = cfg.shell_dr / 4
    rec[tag + "_shell"] = {"dr": dr, "centre": list(map(float, centre)),
                           "gas": surfaces.shell_contents(G["d"], G["v"], G["m"], G["T"], species, aperture.R_A_KPC, dr),
                           "dm": surfaces.shell_contents(Dc["d"], Dc["v"], Dc["m"], None, None, aperture.R_A_KPC, dr)}
    if ar.get("centre_v") is not None:
        # S-F3: the surface moves with the aperture's centre: velocities relative to the
        # centre's backward-difference velocity, v_s = 0 in that frame
        _prefixed(rec, tag, surfaces.surface(G, Dc, np.asarray(ar["centre_v"], float), aperture.R_A_KPC, dr,
                                             z, 0.0, phig))
    else:
        del rec[tag + "_centre_v"]
        un[tag + "_centre_v"] = "no backward centre velocity (S-F3)"
        un.update({f"{tag}_{f}": "no backward centre velocity (S-F3)" for f in surface_fields(species)})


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


def _coverage(out, tp, box):
    """Each tracer's section 6.6 coverage (REGIONS) and the terms it meets."""
    n = len(tp)
    hit = {t: np.zeros(n, bool) for t in COVERAGE["terms"]}
    unknown = np.zeros(n, bool)

    def dist(c):
        return np.sqrt((minimum_image(tp - np.asarray(c, float), box) ** 2).sum(1))
    for k, v in out.items():
        if k[0] == "host":
            d = dist(v["centre"])
            if np.isfinite(v["R200"]):
                hit["r200"] |= d <= COVERAGE["x_r200"] * v["R200"]
            hit["dm_sphere"] |= d <= COVERAGE["r_a"]
            if v.get("ap_converged"):
                hit["aperture"] |= dist(v["ap_centre"]) <= COVERAGE["r_a"]
            else:
                unknown |= d <= COVERAGE["unknown_r"]
        elif k[0] in ("core", "labelled"):
            hit["core"] |= dist(v["peak"]) <= COVERAGE["core_r"]
    anyhit = np.zeros(n, bool)
    for h in hit.values():
        anyhit |= h
    miss = "outside_partial" if COVERAGE["not_recorded"] else "out"
    region = np.where(anyhit, "in", np.where(unknown, "unknown", miss))
    terms = [[t for t in COVERAGE["terms"] if hit[t][i]] for i in range(n)]
    return region, terms


def _inventory(snap, out):
    """The dump's explicit populations, zeros included, so an empty record set cannot pass for
    a complete one (Dots, b31a858 item 1)."""
    inv = snap.inventory()
    inv.update({"n_hosts": sum(1 for k in out if k[0] == "host"), "z": float(snap.z), "kept": bool(snap.kept)})
    return inv


CHEM_FIELDS = ("xH2", "xe", "e1", "label")


def chemistry(snap, act):
    """Whether the dump carries chemistry. A dump without species (a test dump, which the reader
    allows only outside production) has no E1 or label masks: every quantity resting on them is
    unavailable, never false. A dump that claims species must hold finite fractions."""
    reason = (snap.unavailable or {}).get("species")
    if reason:
        return {"available": False, "reason": reason, "unavailable": list(CHEM_FIELDS) + ["core", "labelled"]}
    for k in ("xH2", "xe"):
        if not np.isfinite(np.asarray(snap.gas[k], float)[act]).all():
            raise ValueError(f"the dump claims chemistry but {k} is not finite on an active leaf")
    return {"available": True}


def _active_gas(g, act):
    """The gas of the active leaves only, species included: covered parents removed."""
    return {k: ({n: np.asarray(a)[act] for n, a in v.items()} if k == "species" else np.asarray(v)[act])
            for k, v in g.items()}


def reduce(snap: Snapshot, cfg=None, prev=None):
    """prev: the previous sampled dump's reducer records (with "_t", its time), or None.

    Every gas quantity, masks, components, tracer states and gravity inputs included, is taken
    over the active AMR leaves (reducer/leaves.py), never over a covered parent (Paper II
    collection specification, test 1)."""
    import dataclasses
    from experiments.stg04_3d.reducer import leaves
    cfg = cfg or Config()
    floor_mod.require(cfg.floor)       # a missing or incomplete provenance stops the reduction
    floor_mod.require_run(snap.run, cfg.run, cfg.floor)   # and so does a dump of another run
    if snap.grid_shape is None:
        raise ValueError("the dump has no root grid")
    lv = leaves.Leaves(snap.gas, snap.box, snap.grid_shape)
    act = lv.active
    g, tr = snap.gas, snap.tracers
    ga = _active_gas(g, act)
    snap_a = dataclasses.replace(snap, gas=ga)
    labels = halos.fof(snap.dm["pos"], snap.box, min_members=cfg.min_members)
    out = {}
    for gi in range(int(labels.max()) + 1 if len(labels) else 0):
        mem = np.flatnonzero(labels == gi)
        key = ("host", int(snap.dm["id"][mem].min()))
        out[key] = _host(snap_a, mem, cfg, prev)
    out[("inventory", 0)] = _inventory(snap, out)
    out[("floor", 0)] = cfg.floor.record()
    out[("run", 0)] = {k: snap.run[k] for k in floor_mod.RUN_FIELDS}
    out[("weight", 0)] = cfg.run.weight()
    nH, T, xh2 = (np.asarray(g[k], float) for k in ("nH", "T", "xH2"))
    chem = chemistry(snap, act)
    out[("chemistry", 0)] = chem
    if chem["available"]:
        e1 = cores.e1_mask(nH, T, xh2) & act          # plan 5.1's frozen cuts, on active leaves
        lab = cores.label_mask(nH, T, xh2) & act
        core_lab, n_core = lv.components(e1)
        lab_lab, n_lab = lv.components(lab)
        masks = (("core", core_lab, n_core), ("labelled", lab_lab, n_lab))
    else:
        e1 = lab = None                               # unknown, never false: no cores, no labels
        masks = ()
    act_idx = np.flatnonzero(act)
    for kind, lb, n in masks:
        mem = cores.members(lb, tr.get("cell", []), tr.get("id", []))
        for k in range(1, n + 1):
            region = lb == k
            key = (kind, int(np.flatnonzero(region).min()))
            ms = set(mem.get(k, []))
            flagged = any(f for t, f in zip(tr.get("id", []), tr.get("flag", [])) if t in ms)
            ra = region[act]                           # the region over the active leaves
            peak = act_idx[np.flatnonzero(ra)[int(np.argmax(ga["nH"][ra]))]]
            cpos = around(ga["pos"], g["pos"][peak], snap.box)
            st = cores.core_state(ra, cpos, ga["vel"], ga["mass"], ga["width"], ga["nH"], ga["T"], ga["xH2"],
                                  ga["xe"], ga["level"], ga["phi"], snap.z,
                                  labelled=(lab_lab[act] > 0) if kind == "core" else None,
                                  flagged_members=flagged, phi_c=cfg.phi_c)
            st.pop("bulk_v", None)
            st["centre"] = np.mod(st["centre"], snap.box).tolist()
            st["members"] = mem.get(k, [])
            st["cells"] = floor_mod.cells_digest(lv.locator(i) for i in np.flatnonzero(region))
            st["E_external"] = _external(ra, ga, snap.dm, snap.box)
            st["e2"] = bool(st["E_thermal"] + st["E_kinetic"] + st["W_gas"] < 0 and st["contraction"] < 0)
            # the common core aperture around the peak, over the active leaves
            pk = g["pos"][peak]
            st["peak"] = np.mod(pk, snap.box).tolist()
            q = aperture.record(dict(ga, pos=around(ga["pos"], pk, snap.box)), pk, snap.z,
                                r_a=CORE_AP_KPC, phi_c=cfg.phi_c)
            st["unavailable"] = {}
            if q.get("empty"):
                st["unavailable"].update({"cap_" + f: "aperture empty" for f in IN_FIELDS if f not in ("mass", "n_cells")})
                st["cap_mass"], st["cap_n_cells"] = q["mass"], q["n_cells"]
            else:
                st.update({"cap_" + f: q[f] for f in IN_FIELDS})
            out[key] = st
    ids = [int(t) for t in tr.get("id", [])]
    if len(set(ids)) != len(ids):
        raise ValueError("the dump repeats a tracer ID")
    region, terms = _coverage(out, np.asarray(tr.get("pos", np.zeros((0, 3))), float).reshape(-1, 3), snap.box)
    out[("region", 0)] = dict(COVERAGE, **{"n_" + r: int((region == r).sum()) for r in REGIONS})
    for i, tid in enumerate(tr.get("id", [])):
        # the adapter's leaf index for this tracer; the reference finds its own from position
        cell = int(tr["cell"][i])
        rec = {"cell": cell, "leaf": list(lv.locator(cell)),
               "flag": int(tr["flag"][i]), "pos": np.mod(np.asarray(tr["pos"][i], float), snap.box).tolist()}
        miss = {}
        if chem["available"]:
            rec["e1"], rec["label"] = bool(e1[cell]), bool(lab[cell])
        else:
            miss.update({k: chem["reason"] for k in CHEM_FIELDS})
        for f in TRACER_STATE:
            if f in CHEM_FIELDS and not chem["available"]:
                continue
            rec[f] = float(np.asarray(g[f])[cell])
        rec["level"] = int(np.asarray(g["level"])[cell])
        rec["affected"] = floor_mod.affected(rec["phi"], rec["flag"], cfg.phi_c)
        rec["region"], rec["region_terms"] = str(region[i]), terms[i]
        if "mass" in tr:
            rec["mass"] = float(tr["mass"][i])
        else:
            miss["mass"] = "the snapshot carries no tracer masses"
        if miss:
            rec["unavailable"] = miss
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
    if not chem["available"]:
        # every host quantity of H2 or electrons is unknown without chemistry, never NaN
        import re
        pat = re.compile(r"(^|_)(xH2|xe)(_|$)")
        for k, v in out.items():
            if k[0] == "host":
                for f in [f for f in v if pat.search(f)]:
                    v.pop(f)
                    v.setdefault("unavailable", {})[f] = chem["reason"]
    return out

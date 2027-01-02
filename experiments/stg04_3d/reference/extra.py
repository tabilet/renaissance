"""The reference pass's own code for the rest of plan section 2's list (Dots, 0054989 items 2
and 8), written apart from the reducer: periodic images, the whole-shell surface term, full
shell fluxes and incoming state, the moving R_200 and aperture surfaces, the aperture's full
record with M13's energy check, core quantities and external terms."""
import numpy as np

from experiments.stg04_3d.reference import const, energy

OB_OC = const.OB / (const.OM - const.OB)
DM_SUPPORT = 20


def nearest(x, box):
    return x - box * np.floor(x / box + 0.5)


def image_around(pos, c, box):
    return np.asarray(c, float) + nearest(np.asarray(pos, float) - np.asarray(c, float), box)


def whole_shell_surface(pos, vel, m, T, cell, c, R, v_frame, frac=0.1):
    """4 pi R^3 (thermal + radial kinetic pressure) from every element in the centred shell
    |r - R| < frac R / 2, in the given frame, over the shell's full volume."""
    d = np.asarray(pos, float) - c
    r = np.linalg.norm(d, axis=1)
    s = np.abs(r - R) < 0.5 * frac * R
    if not s.any():
        return 0.0
    u = np.asarray(vel, float)[s] - v_frame
    vr = np.einsum("ij,ij->i", u, d[s]) / r[s]
    vol = 4 * np.pi * R * R * frac * R
    mm = np.asarray(m, float)[s]
    pk = float(np.sum(mm * vr * vr)) / vol
    pt = float(np.sum(np.where(np.asarray(cell)[s], mm * (2 / 3) * const.u_thermal(np.asarray(T, float)[s]), 0.0))) / vol
    return 4 * np.pi * R ** 3 * (pk + pt)


def _radial(pos, vel, c, vc, z):
    d = np.asarray(pos, float) - c
    r = np.linalg.norm(d, axis=1)
    safe = np.where(r == 0, 1.0, r)
    u = np.asarray(vel, float) - vc
    vp = np.einsum("ij,ij->i", u, d) / safe
    vt = np.sqrt(np.clip(np.einsum("ij,ij->i", u, u) - vp * vp, 0, None))
    return r, vp + const.h_of_z(z) * r, vt


def shell(pos, vel, m, c, vc, R, dr, z, vs=0.0):
    r, vr, vt = _radial(pos, vel, c, vc, z)
    s = (r > R - dr / 2) & (r < R + dr / 2)
    rel, mm = vr[s] - vs, np.asarray(m, float)[s]
    k = const.KMS_IN_KPC_PER_MYR / dr
    fin = k * float(np.sum(np.where(rel < 0, -rel * mm, 0.0)))
    fout = k * float(np.sum(np.where(rel > 0, rel * mm, 0.0)))
    vtm = float(np.sum(vt[s] * mm) / mm.sum()) if s.any() else float("nan")
    return {"in": fin, "out": fout, "net": fin - fout, "n": int(s.sum()), "vt": vtm,
            "vr": vr[s].tolist(), "m": mm.tolist()}


def both_fluxes(rec, tag, g, d, c, vc, R, dr, z, vs=0.0):
    fg = shell(g["pos"], g["vel"], g["mass"], c, vc, R, dr, z, vs)
    fd = shell(d["pos"], d["vel"], d["mass"], c, vc, R, dr, z, vs)
    rec[tag + "_gas_in"], rec[tag + "_gas_out"], rec[tag + "_gas_net"] = fg["in"], fg["out"], fg["net"]
    rec[tag + "_dm_in"], rec[tag + "_dm_out"], rec[tag + "_dm_net"] = fd["in"], fd["out"], fd["net"]
    rec[tag + "_dm_n"] = fd["n"]
    rec[tag + "_support"] = fd["n"] >= DM_SUPPORT
    rec[tag + "_eta"] = fg["net"] / (OB_OC * fd["net"]) if fd["net"] > 0 else float("nan")
    rec[tag + "_residual"] = fg["net"] - OB_OC * fd["net"]
    rec[tag + "_vt_gas"] = fg["vt"]
    return fg, fd


def phi_of(c, pos, m, rmax):
    r = np.linalg.norm(np.asarray(pos, float) - c, axis=1)
    keep = r <= rmax
    rk, mk = r[keep], np.asarray(m, float)[keep]

    def phi(x):
        x = np.atleast_1d(np.asarray(x, float))
        out = np.empty(len(x))
        for i, R in enumerate(x):
            out[i] = -const.GRAV * (mk[rk <= R].sum() / max(R, 1e-30) + np.sum(mk[rk > R] / rk[rk > R]))
        return out
    return phi


def incoming_full(g, c, vc, R, dr, z, phi):
    r, vr, vt = _radial(g["pos"], g["vel"], c, vc, z)
    s = (np.abs(r - R) < dr / 2) & (vr < 0)
    w = np.asarray(g["mass"], float)[s] * (-vr[s]) * const.KMS_IN_KPC_PER_MYR / dr
    keys = ("inc_T", "inc_xH2", "inc_xe", "inc_p_radial", "inc_p_tangential", "inc_e_kinetic",
            "inc_e_enthalpy", "inc_epot")
    if w.sum() == 0:
        return {k: float("nan") for k in keys}
    W = w.sum()
    T = np.asarray(g["T"], float)[s]
    return {"inc_T": float(np.dot(w, T) / W),
            "inc_xH2": float(np.dot(w, np.asarray(g["xH2"], float)[s]) / W),
            "inc_xe": float(np.dot(w, np.asarray(g["xe"], float)[s]) / W),
            "inc_p_radial": float(np.dot(w, vr[s])),
            "inc_p_tangential": float(np.dot(w, vt[s])),
            "inc_e_kinetic": float(np.dot(w, 0.5 * (vr[s] ** 2 + vt[s] ** 2))),
            "inc_e_enthalpy": float(np.dot(w, (5 / 3) * const.u_thermal(T))),
            "inc_epot": float(np.dot(w, phi(r[s])))}


def aperture_full(g, c, z, ra, prev_c=None, dt=None, phi_c=None, finest=8):
    if phi_c is None:
        raise ValueError("phi_c comes from T1's frozen record; there is no default")
    p = np.asarray(g["pos"], float)
    d = p - c
    r = np.linalg.norm(d, axis=1)
    s = r <= ra
    out = {"mass": float(np.asarray(g["mass"], float)[s].sum()), "n_cells": int(s.sum())}
    if not s.any():
        out["empty"] = True
        return out
    d, r = d[s], r[s]
    v, m = np.asarray(g["vel"], float)[s], np.asarray(g["mass"], float)[s]
    vb = (v * m[:, None]).sum(0) / m.sum()
    u = v - vb
    H = const.h_of_z(z)
    vr = np.einsum("ij,ij->i", u, d) / np.where(r == 0, 1, r) + H * r
    a = float(np.sum(m * vr * r) / np.sum(m * r * r))
    J = np.einsum("i,ij->j", m, np.cross(d, u))
    I = sum(mk * (np.dot(dk, dk) * np.eye(3) - np.outer(dk, dk)) for mk, dk in zip(m, d))
    om = np.linalg.solve(I, J) if np.linalg.matrix_rank(I) == 3 else np.zeros(3)
    res = u - (a - H) * d - np.cross(om, d)
    up = u + H * d
    nH = np.asarray(g["nH"], float)[s]
    out.update({"bulk_v": vb.tolist(), "vr_mean": float(np.sum(m * vr) / m.sum()), "a": a,
                "J": J.tolist(), "inertia": I.tolist(),
                "inertia_singular": bool(abs(np.linalg.det(I)) <= 1e-12 * max(np.trace(I), 1e-300) ** 3),
                "a_peculiar": a - H, "mr2": float(np.sum(m * r * r)),
                "K_res": 0.5 * float(np.sum(m * np.einsum("ij,ij->i", res, res))),
                "K_bulk_frame": 0.5 * float(np.sum(m * np.einsum("ij,ij->i", u, u))),
                "K_proper_frame": 0.5 * float(np.sum(m * np.einsum("ij,ij->i", up, up))),
                "radial_span": float(r.max() - r.min()),
                "E_thermal": float(np.sum(m * const.u_thermal(np.asarray(g["T"], float)[s]))),
                "W_gas": energy.direct(d, m, np.asarray(g["width"], float)[s], np.ones(len(m), bool))})
    for k in ("nH", "T", "xH2", "xe"):
        vals = np.asarray(g[k], float)[s]
        out[k + "_mw"] = float(np.sum(m * vals) / m.sum())
        out[k + "_peak"] = float(vals[int(np.argmax(nH))])
    out["finest"] = bool(np.any(np.asarray(g["level"])[s] >= finest))
    out["floor"] = bool(np.any(np.asarray(g["phi"], float)[s] >= phi_c))
    out["centre_v"] = (((np.asarray(c) - np.asarray(prev_c)) / dt / const.KMS_IN_KPC_PER_MYR).tolist()
                       if prev_c is not None and dt else None)
    return out


def m13_check(q, ra):
    """M13's uniform-sphere energies against the measured ones (count design e0f3414 2.3), in the
    bulk frame with the Hubble flow. Primary kinetic residual: K - (bulk + spin + K_res), with
    (3/2) M sigma^2 = K_res; thermal at the mass-weighted T (peak T a sensitivity); the closing
    sigma^2 kept apart as a sensitivity."""
    M = q["mass"]
    K = q["K_proper_frame"]
    Jv = np.asarray(q["J"], float)
    bulk = 0.3 * M * (q["a"] * ra) ** 2
    spin = float(np.dot(Jv, Jv)) / (0.8 * M * ra * ra) if not q["inertia_singular"] else float("nan")
    s2 = 2.0 * q["K_res"] / (3.0 * M)
    model = bulk + spin + q["K_res"]
    close = (K - bulk - spin) / (1.5 * M)
    Et = q["E_thermal"]
    return {"K_model_bulk": bulk, "K_model_spin": spin, "sigma2": s2, "K_model": model,
            "resid_K": (K - model) / K if K > 0 else float("nan"), "sigma2_closing": close,
            "resid_thermal": (Et - M * const.u_thermal(q["T_mw"])) / Et,
            "resid_thermal_peak": (Et - M * const.u_thermal(q["T_peak"])) / Et,
            "resid_W": (q["W_gas"] + 0.6 * const.GRAV * M * M / ra) / abs(q["W_gas"]),
            "edge_speed": q["a"] * ra, "edge_check": 4.0 * q["vr_mean"] / 3.0,
            "flag_overcost": bool(close < 0), "flag_zero_span": bool(q["radial_span"] <= 1e-9 * ra),
            "flag_singular_inertia": bool(q["inertia_singular"])}


def core_full(sel, g, nH, T, xh2, xe, z, flagged, box, phi_c=None, finest=8):
    if phi_c is None:
        raise ValueError("phi_c comes from T1's frozen record; there is no default")
    idx = np.flatnonzero(sel)
    pk = idx[int(np.argmax(nH[idx]))]
    p = image_around(np.asarray(g["pos"], float)[idx], np.asarray(g["pos"], float)[pk], box)
    v = np.asarray(g["vel"], float)[idx]
    m = np.asarray(g["mass"], float)[idx]
    w = np.asarray(g["width"], float)[idx]
    c = np.asarray(g["pos"], float)[pk]
    vb = (v * m[:, None]).sum(0) / m.sum()
    d = p - c
    r = np.linalg.norm(d, axis=1)
    vr = np.einsum("ij,ij->i", v - vb, d) / np.where(r == 0, 1, r) + const.h_of_z(z) * r
    o = np.argsort(r)
    cum = np.cumsum(m[o])
    q = {"mass": float(m.sum()), "n_cells": int(len(idx)), "centre": np.mod(c, box).tolist(),
         "r_mw": float(np.sum(m * r) / m.sum()), "r_half": float(r[o][int(np.argmax(cum >= 0.5 * m.sum()))]),
         "contraction": float(np.sum(m * vr) / m.sum()),
         "E_thermal": float(np.sum(m * const.u_thermal(T[idx]))),
         "E_kinetic": 0.5 * float(np.sum(m * np.einsum("ij,ij->i", v - vb, v - vb))),
         "W_gas": energy.direct(p, m, w, np.ones(len(m), bool)),
         "finest": bool(np.any(np.asarray(g["level"])[idx] >= finest)),
         "floor": bool(flagged or np.any(np.asarray(g["phi"], float)[idx] >= phi_c))}
    for k, arr in (("nH", nH), ("T", T), ("xH2", xh2), ("xe", xe)):
        a = np.asarray(arr, float)[idx]
        q[k + "_mw"] = float(np.sum(m * a) / m.sum())
        q[k + "_peak"] = float(a[int(np.argmax(nH[idx]))])
    return q, p


def external_term(sel, g, dm, box):
    idx = np.flatnonzero(sel)
    rest = np.setdiff1d(np.arange(len(g["mass"])), idx)
    c0 = np.asarray(g["pos"], float)[idx[0]]
    cp = image_around(np.asarray(g["pos"], float)[idx], c0, box)
    op = np.vstack([image_around(dm["pos"], c0, box), image_around(np.asarray(g["pos"], float)[rest], c0, box)])
    om = np.concatenate([np.asarray(dm["mass"], float), np.asarray(g["mass"], float)[rest]])
    ow = np.concatenate([np.asarray(dm["width"], float), np.asarray(g["width"], float)[rest]])
    total = 0.0
    for x, mi, wi in zip(cp, np.asarray(g["mass"], float)[idx], np.asarray(g["width"], float)[idx]):
        soft = np.maximum(ow, wi)
        total -= const.GRAV * mi * float(np.sum(om / np.sqrt(np.sum((op - x) ** 2, axis=1) + soft * soft)))
    return total

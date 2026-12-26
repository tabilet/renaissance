"""The reference's own surfaces, profiles and interior work (plan section 6.6 items 2 to 4;
Dots, b31a858 item 5), written apart from the reducer. Same definitions: each surface's gas and
DM fluxes, the incoming state weighted by inward mass flux (T, every species, momenta,
energies), the raw shell contents, a binned mass profile and the work within R as the sum over
the interior gas of m [Phi_now - Phi_prev] / dt, each potential the isolated spherical one of
its profile."""
import numpy as np

from experiments.stg04_3d.reference import const

BINS = np.unique(np.concatenate([[0.0], np.geomspace(1e-3, 0.2, 64), [0.05, 0.1, 0.2]]))
SUPPORT_N = 20
RATIO = const.OB / (const.OM - const.OB)


def _frame(d, v, vf, z):
    d = np.asarray(d, float)
    r = np.linalg.norm(d, axis=1)
    u = np.asarray(v, float) - np.asarray(vf, float)
    safe = np.where(r == 0, 1.0, r)
    vp = np.einsum("ij,ij->i", u, d) / safe
    vt = np.sqrt(np.clip(np.einsum("ij,ij->i", u, u) - vp * vp, 0, None))
    return r, vp + const.h_of_z(z) * r, vt


def names(species):
    return (["gas_in", "gas_out", "gas_net", "dm_in", "dm_out", "dm_net", "dm_n", "support", "eta",
             "residual", "vt_gas", "inc_T"] + ["inc_sp_" + k for k in sorted(species)] +
            ["inc_p_radial", "inc_p_tangential", "inc_e_kinetic", "inc_e_enthalpy", "inc_epot"])


def record(gd, gv, gm, gT, gsp, dd, dv, dmm, vf, R, dr, z, vs, phi_gas):
    q = {}
    rg, vg, tg = _frame(gd, gv, vf, z)
    rd, vd, _ = _frame(dd, dv, vf, z)
    gm, dmm = np.asarray(gm, float), np.asarray(dmm, float)
    k = const.KMS_IN_KPC_PER_MYR / dr
    for tag, r, vr, m in (("gas", rg, vg, gm), ("dm", rd, vd, dmm)):
        s = (r > R - dr / 2) & (r < R + dr / 2)
        rel = vr[s] - vs
        q[tag + "_in"] = k * float(np.sum(np.where(rel < 0, -rel * m[s], 0.0)))
        q[tag + "_out"] = k * float(np.sum(np.where(rel > 0, rel * m[s], 0.0)))
        q[tag + "_net"] = q[tag + "_in"] - q[tag + "_out"]
        if tag == "dm":
            q["dm_n"] = int(s.sum())
    q["support"] = q["dm_n"] >= SUPPORT_N
    q["eta"] = q["gas_net"] / (RATIO * q["dm_net"]) if q["dm_net"] > 0 else float("nan")
    q["residual"] = q["gas_net"] - RATIO * q["dm_net"]
    sg = (rg > R - dr / 2) & (rg < R + dr / 2)
    q["vt_gas"] = float(np.sum(tg[sg] * gm[sg]) / gm[sg].sum()) if sg.any() else float("nan")
    rel = vg - vs
    inw = sg & (rel < 0)
    wt = gm[inw] * (-rel[inw]) * k
    keys = ["inc_T"] + ["inc_sp_" + n for n in sorted(gsp)] + ["inc_p_radial", "inc_p_tangential",
                                                              "inc_e_kinetic", "inc_e_enthalpy", "inc_epot"]
    if wt.sum() == 0:
        q.update(dict.fromkeys(keys, float("nan")))
        return q
    W = wt.sum()
    T = np.asarray(gT, float)[inw]
    q["inc_T"] = float(np.dot(wt, T) / W)
    for n in sorted(gsp):
        q["inc_sp_" + n] = float(np.dot(wt, np.asarray(gsp[n], float)[inw]) / W)
    q["inc_p_radial"] = float(np.dot(wt, rel[inw]))
    q["inc_p_tangential"] = float(np.dot(wt, tg[inw]))
    q["inc_e_kinetic"] = float(np.dot(wt, 0.5 * (rel[inw] ** 2 + tg[inw] ** 2)))
    q["inc_e_enthalpy"] = float(np.dot(wt, (5 / 3) * const.u_thermal(T)))
    q["inc_epot"] = float(np.dot(wt, np.asarray(phi_gas, float)[inw]))
    return q


def contents(d, v, m, T, sp, R, dr):
    d = np.asarray(d, float)
    r = np.linalg.norm(d, axis=1)
    s = (r > R - dr / 2) & (r < R + dr / 2)
    c = {"d": d[s].tolist(), "v": np.asarray(v, float)[s].tolist(), "m": np.asarray(m, float)[s].tolist()}
    if T is not None:
        c["T"] = np.asarray(T, float)[s].tolist()
        c["species"] = {n: np.asarray(sp[n], float)[s].tolist() for n in sorted(sp)}
    return c


def binned(gd, gm, dd, dmm):
    out = {"edges": [float(e) for e in BINS]}
    for tag, d, m in (("gas", gd, gm), ("dm", dd, dmm)):
        r = np.linalg.norm(np.asarray(d, float), axis=1)
        m = np.asarray(m, float)
        mb, rb = np.zeros(len(BINS) - 1), np.zeros(len(BINS) - 1)
        for i in range(len(BINS) - 1):
            # (lower, upper], the first bin closed at zero
            s = ((r > BINS[i]) | ((i == 0) & (r == 0))) & (r <= BINS[i + 1])
            mb[i] = m[s].sum()
            rb[i] = float(np.sum(m[s] * r[s]) / mb[i]) if mb[i] > 0 else 0.0
        out[tag + "_m"], out[tag + "_r"] = mb.tolist(), rb.tolist()
    return out


def phi(prof, x):
    m = np.array(prof["gas_m"] + prof["dm_m"], float)
    r = np.array(prof["gas_r"] + prof["dm_r"], float)
    m, r = m[m > 0], r[m > 0]
    res = []
    for xi in np.atleast_1d(np.asarray(x, float)):
        res.append(-const.GRAV * (m[r <= xi].sum() / max(xi, 1e-30) + np.sum(m[r > xi] / r[r > xi])))
    return np.array(res)


def interior_work(gr, gm, now, before, R, dt):
    gr, gm = np.asarray(gr, float), np.asarray(gm, float)
    s = gr <= R
    if not s.any():
        return 0.0
    return float(np.dot(gm[s], phi(now, gr[s]) - phi(before, gr[s]))) / dt


def mass_within(d, m, R):
    return float(np.asarray(m, float)[np.linalg.norm(np.asarray(d, float), axis=1) <= R].sum())

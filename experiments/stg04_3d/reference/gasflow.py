"""The reference's own fluxes, incoming state, potential profile and aperture quantities."""
import numpy as np

from experiments.stg04_3d.reference import const, energy


def _frame(pos, vel, centre, vcen, z):
    d = np.asarray(pos, float) - np.asarray(centre, float)
    r = np.linalg.norm(d, axis=1)
    safe = np.where(r == 0, 1.0, r)
    u = np.asarray(vel, float) - np.asarray(vcen, float)
    vpec = np.einsum("ij,ij->i", u, d) / safe
    vr = vpec + const.h_of_z(z) * r
    vt = np.sqrt(np.clip(np.einsum("ij,ij->i", u, u) - vpec * vpec, 0, None))
    return d, r, vr, vt


def fluxes(pos, vel, m, centre, vcen, R, dr, z, vs=0.0):
    _, r, vr, vt = _frame(pos, vel, centre, vcen, z)
    shell = (r > R - dr / 2) & (r < R + dr / 2)
    rel = vr[shell] - vs
    mm = np.asarray(m, float)[shell]
    scale = const.KMS_IN_KPC_PER_MYR / dr
    fin = scale * float(np.sum(np.where(rel < 0, -rel * mm, 0)))
    fout = scale * float(np.sum(np.where(rel > 0, rel * mm, 0)))
    return fin, fout, int(shell.sum())


def phi_at(centre, pos, m, R, rmax):
    r = np.linalg.norm(np.asarray(pos, float) - centre, axis=1)
    m = np.asarray(m, float)
    inside = r <= rmax
    r, m = r[inside], m[inside]
    enclosed = m[r <= R].sum() / R
    beyond = np.sum(m[r > R] / r[r > R])
    return -const.GRAV * (enclosed + beyond)


def incoming(gpos, gvel, gm, gT, centre, vcen, R, dr, z, phi_fn=None, vs=0.0):
    _, r, vr, vt = _frame(gpos, gvel, centre, vcen, z)
    rel = vr - vs
    s = (np.abs(r - R) < dr / 2) & (rel < 0)
    wt = np.asarray(gm, float)[s] * (-rel[s]) * const.KMS_IN_KPC_PER_MYR / dr
    if wt.sum() == 0:
        return float("nan"), float("nan")
    T = float((wt * np.asarray(gT, float)[s]).sum() / wt.sum())
    ep = float((wt * np.array([phi_fn(x) for x in r[s]])).sum()) if phi_fn else float("nan")
    return T, ep


def ap_centre(gpos, gm, start, ra=0.020, n_max=20, tol=0.01):
    p, m = np.asarray(gpos, float), np.asarray(gm, float)
    c = np.array(start, float)
    for n in range(1, n_max + 1):
        s = np.linalg.norm(p - c, axis=1) <= ra
        if not s.any():
            return c, False, n
        c_new = (p[s] * m[s, None]).sum(0) / m[s].sum()
        step = np.linalg.norm(c_new - c)
        c = c_new
        if step < tol * ra:
            return c, True, n
    return c, False, n_max


def ap_quantities(gas, c, z, ra=0.020):
    p, v, m = (np.asarray(gas[k], float) for k in ("pos", "vel", "mass"))
    d = p - c
    r = np.linalg.norm(d, axis=1)
    s = r <= ra
    if not s.any():
        return {"mass": 0.0}
    d, v, m, r = d[s], v[s], m[s], r[s]
    vb = (v * m[:, None]).sum(0) / m.sum()
    u = v - vb
    vr = np.einsum("ij,ij->i", u, d) / np.where(r == 0, 1, r) + const.h_of_z(z) * r
    a = float(np.sum(m * vr * r) / np.sum(m * r * r))
    J = np.einsum("i,ij->j", m, np.cross(d, u))
    I = np.zeros((3, 3))
    for k in range(len(m)):
        I += m[k] * (np.dot(d[k], d[k]) * np.eye(3) - np.outer(d[k], d[k]))
    om = np.linalg.solve(I, J) if np.linalg.matrix_rank(I) == 3 else np.zeros(3)
    res = u - (a - const.h_of_z(z)) * d - np.cross(om, d)
    return {"mass": float(m.sum()), "a": a, "vr_mean": float(np.sum(m * vr) / m.sum()),
            "K_res": 0.5 * float(np.sum(m * np.einsum("ij,ij->i", res, res))),
            "E_thermal": float(np.sum(m * const.u_thermal(np.asarray(gas["T"], float)[s]))),
            "W_gas": energy.direct(d, m, np.asarray(gas["width"], float)[s], np.ones(len(m), bool))}

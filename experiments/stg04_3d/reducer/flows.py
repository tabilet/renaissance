"""Fluxes, gas against DM inflow, the incoming state, and the host potential and work terms
(plan section 6.1 items 3 and 4; section 6.6 items 2 to 4).

Sign convention, frozen: the proper radial velocity v_r, including the Hubble term, is
positive outward. Rates in Msun/Myr: inflow M_in = sum over inward-moving mass of
m |v_r - v_s| / dr, outflow likewise, net = in - out (positive when mass enters).
"""
import numpy as np

from experiments.stg04_3d.reducer import constants as c

MIN_DM_SUPPORT = 20


def radial(pos, vel, centre, v_centre, z):
    d = np.asarray(pos, float) - centre
    r = np.sqrt((d ** 2).sum(1))
    rhat = d / np.where(r > 0, r, 1)[:, None]
    v = np.asarray(vel, float) - v_centre
    vr = (v * rhat).sum(1) + c.hubble(z) * r
    vt = np.sqrt(np.maximum((v ** 2).sum(1) - ((v * rhat).sum(1)) ** 2, 0.0))
    return r, vr, vt


def shell_flux(pos, vel, mass, centre, v_centre, radius, dr, z, v_s=0.0):
    """(M_in, M_out, M_net, n_in_shell, mean tangential speed) through the shell
    |r - radius| < dr/2 moving at v_s (km/s)."""
    r, vr, vt = radial(pos, vel, centre, v_centre, z)
    sel = np.abs(r - radius) < dr / 2
    m, rel = np.asarray(mass, float)[sel], vr[sel] - v_s
    k = c.KMS_TO_KPC_PER_MYR / dr
    m_in = float((m[rel < 0] * -rel[rel < 0]).sum()) * k
    m_out = float((m[rel > 0] * rel[rel > 0]).sum()) * k
    vt_mean = float(np.average(vt[sel], weights=m)) if sel.any() else float("nan")
    return {"in": m_in, "out": m_out, "net": m_in - m_out, "n": int(sel.sum()), "vt": vt_mean}


def surface_speed(R_now, R_prev, dt_myr):
    """v_s = dR_200/dt by a backward difference, km/s; None where no valid difference."""
    if R_prev is None or not np.isfinite(R_prev):
        return None
    return (R_now - R_prev) / dt_myr / c.KMS_TO_KPC_PER_MYR


def surface_fluxes(gas, dm, centre, v_centre, radius, dr, z, v_s=0.0):
    """Gas and DM through the same surface, with V2's eta, residual and flags."""
    fg = shell_flux(gas["pos"], gas["vel"], gas["mass"], centre, v_centre, radius, dr, z, v_s)
    fd = shell_flux(dm["pos"], dm["vel"], dm["mass"], centre, v_centre, radius, dr, z, v_s)
    ratio = c.OMEGA_B / c.OMEGA_C
    flags = []
    if fd["n"] < MIN_DM_SUPPORT:
        flags.append("below DM support")
    if fd["net"] <= 0:
        flags.append("DM flux near zero or outward")
    eta = fg["net"] / (ratio * fd["net"]) if fd["net"] > 0 else float("nan")
    return {"gas": fg, "dm": fd, "eta": eta, "residual": fg["net"] - ratio * fd["net"], "flags": flags}


def stock_ratio(gas_mass, dm_mass):
    """q = f_g / (1 - f_g) and q / (Omega_b / Omega_c)."""
    fg = gas_mass / (gas_mass + dm_mass)
    q = fg / (1 - fg)
    return q, q / (c.OMEGA_B / c.OMEGA_C)


def incoming_state(gas, centre, v_centre, radius, dr, z, v_s=0.0, phi=None):
    """At one surface, weighted by the inward mass flux in the surface's frame: T, species,
    radial and tangential momentum flux, kinetic, enthalpy and potential energy flux.
    phi: callable phi(r) in (km/s)^2 with item 2's reference, for the potential flux."""
    r, vr, vt = radial(gas["pos"], gas["vel"], centre, v_centre, z)
    rel = vr - v_s
    sel = (np.abs(r - radius) < dr / 2) & (rel < 0)
    m = np.asarray(gas["mass"], float)[sel]
    w = m * -rel[sel] * c.KMS_TO_KPC_PER_MYR / dr          # Msun / Myr per element
    out = {"inflow": float(w.sum())}
    if w.sum() == 0:
        return out
    T = np.asarray(gas["T"], float)[sel]
    out["T"] = float(np.average(T, weights=w))
    for name, frac in gas.get("species", {}).items():
        out[name] = float(np.average(np.asarray(frac, float)[sel], weights=w))
    out["p_radial"] = float((w * rel[sel]).sum())              # Msun km/s / Myr, negative inward
    out["p_tangential"] = float((w * vt[sel]).sum())
    out["e_kinetic"] = float((w * 0.5 * (rel[sel] ** 2 + vt[sel] ** 2)).sum())
    out["e_enthalpy"] = float((w * (5 / 3) * c.thermal_specific_energy(T)).sum())
    if phi is not None:
        out["e_potential"] = float((w * phi(r[sel])).sum())
    return out


def potential_profile(centre, pos, mass, radii, r_max):
    """Phi(r) of the mass within r_max, isolated, zero at infinity (spherical shells):
    -G [M(<r)/r + sum over r < r_i <= r_max of m_i / r_i], in (km/s)^2."""
    rr = np.sqrt(((np.asarray(pos, float) - centre) ** 2).sum(1))
    m = np.asarray(mass, float)
    keep = rr <= r_max
    rr, m = rr[keep], m[keep]
    out = []
    for R in np.atleast_1d(radii):
        inner = m[rr <= R].sum()
        outer = (m[rr > R] / rr[rr > R]).sum()
        out.append(-c.G * (inner / R + outer))
    return np.array(out)


def potential_function(centre, pos, mass, r_max):
    rr = np.sqrt(((np.asarray(pos, float) - centre) ** 2).sum(1))
    m = np.asarray(mass, float)
    keep = rr <= r_max
    rr, m = rr[keep], m[keep]
    o = np.argsort(rr)
    rs, ms = rr[o], m[o]
    cum = np.cumsum(ms)
    tail = np.cumsum((ms / np.maximum(rs, 1e-30))[::-1])[::-1]

    def phi(r):
        r = np.atleast_1d(np.asarray(r, float))
        i = np.searchsorted(rs, r, side="right")
        inner = np.where(i > 0, cum[np.maximum(i - 1, 0)], 0.0)
        outer = np.where(i < len(rs), tail[np.minimum(i, len(rs) - 1)], 0.0)
        return -c.G * (inner / np.maximum(r, 1e-30) + outer)
    return phi


def work_term(gas_pos, gas_mass, centre, phi_now, phi_prev, radius, dt_myr):
    """The gas-weighted potential change within a radius between consecutive dumps,
    sum m [Phi_now(r) - Phi_prev(r)] / dt, same gas and same reference (Msun (km/s)^2 / Myr)."""
    r = np.sqrt(((np.asarray(gas_pos, float) - centre) ** 2).sum(1))
    sel = r <= radius
    m = np.asarray(gas_mass, float)[sel]
    return float((m * (phi_now(r[sel]) - phi_prev(r[sel]))).sum()) / dt_myr

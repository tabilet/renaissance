"""The reducer's flux surfaces, host profiles and work terms (plan section 6.6 items 2 to 4;
Dots, b31a858 item 5). Every surface (the fixed radii, R_200 and the aperture) gets the same
record: gas and DM fluxes with support, eta and residual, and the incoming state weighted by
the inward mass flux in the surface's frame (T, every species, radial and tangential momentum,
kinetic, enthalpy and potential energy). The raw shell contents and the shell width are kept,
so a rebuild can recompute a moving surface's fluxes after subsampling.

Host profile: gas and DM mass and mass-weighted radius in frozen radial bins out to the
largest fixed radius. The potential from a profile is the isolated spherical one, zero at
infinity: Phi(x) = -G [sum over bins with r_b <= x of m_b / x + sum over r_b > x of m_b / r_b].
The work within radius R is the interior integral sum over the gas inside R of
m [Phi_now(r) - Phi_prev(r)] / dt, the same gas in both potentials (plan 6.6 item 2)."""
import numpy as np

from experiments.stg04_3d.reducer import constants as c

MIN_DM_SUPPORT = 20
EDGES = np.unique(np.concatenate([[0.0], np.geomspace(1e-3, 0.2, 64), [0.05, 0.1, 0.2]]))   # proper kpc, frozen; the fixed radii are edges


def _radial(d, v, v_frame, z):
    d = np.asarray(d, float)
    r = np.sqrt((d ** 2).sum(1))
    rhat = d / np.where(r > 0, r, 1)[:, None]
    u = np.asarray(v, float) - v_frame
    vpec = (u * rhat).sum(1)
    vt = np.sqrt(np.maximum((u ** 2).sum(1) - vpec ** 2, 0.0))
    return r, vpec + c.hubble(z) * r, vt


def flux(m, rel, dr):
    k = c.KMS_TO_KPC_PER_MYR / dr
    fin = float((m[rel < 0] * -rel[rel < 0]).sum()) * k
    fout = float((m[rel > 0] * rel[rel > 0]).sum()) * k
    return fin, fout


def shell_contents(d, v, m, T, species, R, dr):
    """The raw contents of the shell |r - R| < dr/2: relative positions, velocities, masses,
    temperatures and species, for rebuilding a moving surface."""
    d = np.asarray(d, float)
    r = np.sqrt((d ** 2).sum(1))
    s = np.abs(r - R) < dr / 2
    out = {"d": d[s].tolist(), "v": np.asarray(v, float)[s].tolist(), "m": np.asarray(m, float)[s].tolist()}
    if T is not None:
        out["T"] = np.asarray(T, float)[s].tolist()
        out["species"] = {k: np.asarray(a, float)[s].tolist() for k, a in sorted(species.items())}
    return out


def surface_fields(species):
    """Every field of one surface's record, for availability and for the schema."""
    return (["gas_in", "gas_out", "gas_net", "dm_in", "dm_out", "dm_net", "dm_n", "support", "eta",
             "residual", "vt_gas", "inc_T"] + ["inc_sp_" + n for n in sorted(species)] +
            ["inc_p_radial", "inc_p_tangential", "inc_e_kinetic", "inc_e_enthalpy", "inc_epot"])


def surface(gas, dm, v_frame, R, dr, z, v_s, phi_gas):
    """One surface's record. gas, dm: dicts with d (positions relative to the surface's centre),
    v, m (gas also T and species). v_frame: the surface frame's velocity; v_s: the surface's own
    radial speed. phi_gas: the host's potential at each gas element, (km/s)^2, so a surface
    around another centre (the aperture) uses the same potential at the same gas."""
    out = {}
    rg, vrg, vtg = _radial(gas["d"], gas["v"], v_frame, z)
    rd, vrd, _ = _radial(dm["d"], dm["v"], v_frame, z)
    sg, sd = np.abs(rg - R) < dr / 2, np.abs(rd - R) < dr / 2
    mg, md = np.asarray(gas["m"], float), np.asarray(dm["m"], float)
    relg, reld = vrg - v_s, vrd - v_s
    out["gas_in"], out["gas_out"] = flux(mg[sg], relg[sg], dr)
    out["dm_in"], out["dm_out"] = flux(md[sd], reld[sd], dr)
    out["gas_net"], out["dm_net"] = out["gas_in"] - out["gas_out"], out["dm_in"] - out["dm_out"]
    out["dm_n"] = int(sd.sum())
    out["support"] = out["dm_n"] >= MIN_DM_SUPPORT
    ratio = c.OMEGA_B / c.OMEGA_C
    out["eta"] = out["gas_net"] / (ratio * out["dm_net"]) if out["dm_net"] > 0 else float("nan")
    out["residual"] = out["gas_net"] - ratio * out["dm_net"]
    out["vt_gas"] = float(np.average(vtg[sg], weights=mg[sg])) if sg.any() else float("nan")
    inw = sg & (relg < 0)
    w = mg[inw] * -relg[inw] * c.KMS_TO_KPC_PER_MYR / dr
    names = sorted(gas["species"])
    keys = ["inc_T"] + ["inc_sp_" + n for n in names] + ["inc_p_radial", "inc_p_tangential",
                                                          "inc_e_kinetic", "inc_e_enthalpy", "inc_epot"]
    if w.sum() == 0:
        out.update({k: float("nan") for k in keys})
        return out
    T = np.asarray(gas["T"], float)[inw]
    out["inc_T"] = float(np.average(T, weights=w))
    for n in names:
        out["inc_sp_" + n] = float(np.average(np.asarray(gas["species"][n], float)[inw], weights=w))
    out["inc_p_radial"] = float((w * relg[inw]).sum())
    out["inc_p_tangential"] = float((w * vtg[inw]).sum())
    out["inc_e_kinetic"] = float((w * 0.5 * (relg[inw] ** 2 + vtg[inw] ** 2)).sum())
    out["inc_e_enthalpy"] = float((w * (5 / 3) * c.thermal_specific_energy(T)).sum())
    out["inc_epot"] = float((w * np.asarray(phi_gas, float)[inw]).sum())
    return out


def profile(d_gas, m_gas, d_dm, m_dm, edges=EDGES):
    """Gas and DM mass and mass-weighted mean radius per frozen radial bin."""
    out = {"edges": list(map(float, edges))}
    for name, d, m in (("gas", d_gas, m_gas), ("dm", d_dm, m_dm)):
        r = np.sqrt((np.asarray(d, float) ** 2).sum(1))
        m = np.asarray(m, float)
        # bins (e_i, e_i+1], the first from r = 0: an element exactly at a fixed radius is
        # inside it, and one at the outer edge is kept (Dots, acf95f1 item 7)
        b = np.maximum(np.digitize(r, edges, right=True) - 1, 0)
        keep = r <= edges[-1]
        mb = np.bincount(b[keep], weights=m[keep], minlength=len(edges) - 1)
        rb = np.bincount(b[keep], weights=(m * r)[keep], minlength=len(edges) - 1)
        out[name + "_m"] = mb.tolist()
        out[name + "_r"] = np.where(mb > 0, rb / np.where(mb > 0, mb, 1), 0.0).tolist()
    return out


def phi_from_profile(prof, x):
    """The isolated spherical potential of a profile, zero at infinity, in (km/s)^2."""
    m = np.concatenate([prof["gas_m"], prof["dm_m"]])
    r = np.concatenate([prof["gas_r"], prof["dm_r"]])
    keep = m > 0
    m, r = m[keep], r[keep]
    x = np.atleast_1d(np.asarray(x, float))
    inner = np.array([m[r <= xi].sum() for xi in x])
    outer = np.array([(m[r > xi] / r[r > xi]).sum() for xi in x])
    return -c.G * (inner / np.maximum(x, 1e-30) + outer)


def work(gas_r, gas_m, prof_now, prof_prev, R, dt_myr):
    """sum over gas with r <= R of m [Phi_now(r) - Phi_prev(r)] / dt, Msun (km/s)^2 / Myr."""
    r, m = np.asarray(gas_r, float), np.asarray(gas_m, float)
    s = r <= R
    if not s.any():
        return 0.0
    return float((m[s] * (phi_from_profile(prof_now, r[s]) - phi_from_profile(prof_prev, r[s]))).sum()) / dt_myr


def enclosed(d, m, R):
    r = np.sqrt((np.asarray(d, float) ** 2).sum(1))
    return float(np.asarray(m, float)[r <= R].sum())

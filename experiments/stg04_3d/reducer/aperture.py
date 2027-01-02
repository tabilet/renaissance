"""Aperture records and their mapping (plan section 6.6 item 5; count design S-F1 to S-F5).

The aperture is a sphere of fixed proper radius r_a = 20 pc. S-F1: its centre is the gas
centre of mass within r_a, iterated from the DM density peak until it moves less than 1% of
r_a, at most 20 times. S-F2: the bulk velocity is removed once, and the homologous slope, the
spin and the residual motions are measured in that frame. S-F3: the boundary flux is taken
relative to the moving centre, whose velocity is a backward difference.
"""
import numpy as np

from experiments.stg04_3d.reducer import binding, constants as c

R_A_KPC = 0.020
MAX_ITER = 20
TOL = 0.01


def iterate_centre(gas_pos, gas_mass, start, r_a=R_A_KPC):
    """(centre, converged, iterations). A centre with no gas inside is a failure."""
    p, m = np.asarray(gas_pos, float), np.asarray(gas_mass, float)
    cen = np.asarray(start, float)
    for it in range(1, MAX_ITER + 1):
        inside = ((p - cen) ** 2).sum(1) <= r_a ** 2
        if not inside.any():
            return cen, False, it
        new = np.average(p[inside], axis=0, weights=m[inside])
        moved = np.sqrt(((new - cen) ** 2).sum())
        cen = new
        if moved < TOL * r_a:
            return cen, True, it
    return cen, False, MAX_ITER


def record(gas, centre, z, r_a=R_A_KPC, phi_other=None, prev_centre=None, dt_myr=None,
           level_max=8, phi_c=None):
    """The aperture quantities around a given centre. gas: dict with pos, vel, mass, width, T,
    nH, xH2, xe, level, phi (floor scalar). phi_other: callable potential of all other mass,
    (km/s)^2, for the external term."""
    if phi_c is None:
        raise ValueError("phi_c comes from T1's frozen record; there is no default")
    p, v, m = (np.asarray(gas[k], float) for k in ("pos", "vel", "mass"))
    d = p - centre
    r = np.sqrt((d ** 2).sum(1))
    sel = r <= r_a
    out = {"mass": float(m[sel].sum()), "n_cells": int(sel.sum())}
    if not sel.any():
        out["empty"] = True
        return out
    ds, vs, ms, rs = d[sel], v[sel], m[sel], r[sel]
    vbulk = np.average(vs, axis=0, weights=ms)
    u = vs - vbulk
    rhat = ds / np.where(rs > 0, rs, 1)[:, None]
    vr = (u * rhat).sum(1) + c.hubble(z) * rs
    out["bulk_v"] = vbulk.tolist()
    out["vr_mean"] = float(np.average(vr, weights=ms))
    # homologous slope a of v_r = a r, mass-weighted least squares through the origin
    out["a"] = float((ms * vr * rs).sum() / (ms * rs ** 2).sum())
    J = (ms[:, None] * np.cross(ds, u)).sum(0)
    I = (ms[:, None, None] * ((rs ** 2)[:, None, None] * np.eye(3) - ds[:, :, None] * ds[:, None, :])).sum(0)
    out["J"] = J.tolist()
    out["inertia"] = I.tolist()
    out["inertia_singular"] = bool(abs(np.linalg.det(I)) <= 1e-12 * max(np.trace(I), 1e-300) ** 3)
    omega = np.linalg.solve(I, J) if np.linalg.matrix_rank(I) == 3 else np.zeros(3)
    # the homologous model's peculiar part is (a - H) r; residual after bulk, homologous and
    # solid-body motion
    out["a_peculiar"] = out["a"] - c.hubble(z)
    out["mr2"] = float((ms * rs ** 2).sum())
    resid = u - out["a_peculiar"] * ds - np.cross(omega, ds)
    out["K_res"] = 0.5 * float((ms * (resid ** 2).sum(1)).sum())
    out["K_bulk_frame"] = 0.5 * float((ms * (u ** 2).sum(1)).sum())
    # the same frame as the fitted proper slope a: bulk removed, Hubble flow included
    up = u + c.hubble(z) * ds
    out["K_proper_frame"] = 0.5 * float((ms * (up ** 2).sum(1)).sum())
    out["radial_span"] = float(rs.max() - rs.min())
    T = np.asarray(gas["T"], float)[sel]
    out["E_thermal"] = float((ms * c.thermal_specific_energy(T)).sum())
    out["W_gas"] = binding.self_energy_direct(ds, ms, np.asarray(gas["width"], float)[sel],
                                              np.ones(len(ms), bool))
    if phi_other is not None:
        out["E_external"] = float((ms * phi_other(p[sel])).sum())
    for k in ("nH", "T", "xH2", "xe"):
        vals = np.asarray(gas[k], float)[sel]
        out[k + "_mw"] = float(np.average(vals, weights=ms))
        out[k + "_peak"] = float(vals[np.argmax(np.asarray(gas["nH"], float)[sel])])
    out["finest"] = bool((np.asarray(gas["level"])[sel] >= level_max).any())
    out["floor"] = bool((np.asarray(gas["phi"], float)[sel] >= phi_c).any())
    if prev_centre is not None and dt_myr:
        out["centre_v"] = ((np.asarray(centre) - np.asarray(prev_centre)) / dt_myr
                           / c.KMS_TO_KPC_PER_MYR).tolist()
    else:
        out["centre_v"] = None                  # S-F3: no backward centre velocity
    return out


def mapping(rec, r_a=R_A_KPC):
    """S-F4: edge speed a r_a with (4/3) <v_r> as a check, sigma^2 = 2 K_res / (3 M), energy
    closure, and the infeasible flag when the model's radial plus rotational energy exceeds
    the measured kinetic energy in the bulk frame."""
    M = rec["mass"]
    edge = rec["a"] * r_a
    sigma2 = 2 * rec["K_res"] / (3 * M)
    # model kinetic parts, peculiar: homologous (1/2) (a - H)^2 sum m r^2 and rotation
    # (1/2) J . omega
    I, J = np.array(rec["inertia"]), np.array(rec["J"])
    omega = np.linalg.solve(I, J)
    model = 0.5 * rec["a_peculiar"] ** 2 * rec["mr2"] + 0.5 * float(J @ omega)
    return {"edge_speed": edge, "edge_check": 4 / 3 * rec["vr_mean"], "sigma2": sigma2,
            "closure": rec["K_bulk_frame"] - (model + rec["K_res"]),
            "infeasible": bool(model > rec["K_bulk_frame"] * (1 + 1e-9))}


def flags(first_save, left_censored, centre_failed, prev_centre):
    """S-F5's separate flags."""
    return {"present_at_first_save": bool(first_save), "left_censored_E1": bool(left_censored.get("E1")),
            "left_censored_cooled": bool(left_censored.get("cooled")),
            "left_censored_E2": bool(left_censored.get("E2")), "centre_failed": bool(centre_failed),
            "no_backward_centre_velocity": prev_centre is None}


def energy_check(rec, r_a=R_A_KPC):
    """Count design section 2.3 (e0f3414; Dots, b31a858 item 5): S-F4's energy closure. In the
    gas bulk frame (bulk removed once, proper velocities with the Hubble term), the measured
    kinetic energy is compared with M13's (3/10) M v^2 + J^2 / (0.8 M r_a^2) + (3/2) M sigma^2,
    with v = a r_a and sigma^2 = 2 K_res / (3 M), so the primary residual subtracts K_res too;
    the thermal energy with the uniform sphere at the mass-weighted T (the peak T as a
    sensitivity); the self-energy with -(3/5) G M^2 / r_a. The closing sigma^2, which makes the
    kinetic energy close, is a separate sensitivity, infeasible (flagged) when the radial and
    rotational terms alone exceed the measured kinetic energy."""
    if rec.get("empty"):
        return {"flag_empty": True}
    M, a = rec["mass"], rec["a"]
    J = np.asarray(rec["J"], float)
    K = rec["K_proper_frame"]
    bulk = 0.3 * M * (a * r_a) ** 2
    spin = float(J @ J) / (0.8 * M * r_a ** 2) if not rec.get("inertia_singular") else float("nan")
    sigma2 = 2 * rec["K_res"] / (3 * M)
    model = bulk + spin + 1.5 * M * sigma2
    closing = (K - bulk - spin) / (1.5 * M)
    W_model = -0.6 * c.G * M * M / r_a
    return {"K_model_bulk": bulk, "K_model_spin": spin, "sigma2": sigma2, "K_model": model,
            "resid_K": (K - model) / K if K > 0 else float("nan"),
            "sigma2_closing": closing,
            "resid_thermal": (rec["E_thermal"] - M * c.thermal_specific_energy(rec["T_mw"])) / rec["E_thermal"],
            "resid_thermal_peak": (rec["E_thermal"] - M * c.thermal_specific_energy(rec["T_peak"])) / rec["E_thermal"],
            "resid_W": (rec["W_gas"] - W_model) / abs(rec["W_gas"]),
            "edge_speed": a * r_a, "edge_check": 4 / 3 * rec["vr_mean"],
            "flag_overcost": bool(closing < 0),
            "flag_zero_span": bool(rec["radial_span"] <= 1e-9 * r_a),
            "flag_singular_inertia": bool(rec["inertia_singular"])}

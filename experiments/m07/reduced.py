"""Metric-free post-drag comparison for the M07 Boltzmann baseline.

Both species gravitate. Mean H, gas temperature and ionization are supplied by
the baseline, while photon drag and metric perturbations are dropped. A second
comparison restores tabulated photon/electron thermal forcing. State order: delta_b, delta_c, Theta_b, Theta_c,
delta_T; Theta=-theta/(aH), with theta the physical peculiar velocity divergence
in comoving coordinates. Natural log of scale factor is the ODE time.
"""

import numpy as np
from scipy.constants import Boltzmann, c, m_p, m_e, physical_constants, parsec, sigma
from scipy.integrate import solve_ivp
from scipy.interpolate import PchipInterpolator

MPC = 1e6 * parsec
SIGMA_T = physical_constants["Thomson cross section"][0]
RADIATION = 4 * sigma / c
FIELDS = ("delta_b", "delta_c", "Theta_b", "Theta_c", "delta_T")


def integrate(data, *, k_idx, start, stops, omega_b, omega_c, YHe, Tcmb=2.7255,
              rtol=2e-8, driven=False):
    """Take cosmology from the baseline; omega_i denotes physical Ω_i h².

    Use exact table k and z coordinates for initial state / comparison. Returns
    (field, redshift, k) with caller's stops order. Restrict to post-drag epochs
    and subhorizon modes; this approximation is not the production baseline.
    """
    z = np.asarray(data["z"])
    k = np.asarray(data["k_mpc"])[k_idx]
    if not (0 <= z[0] <= min(stops) <= max(stops) < start <= min(z[-1], 200)):
        raise ValueError("require tabulated post-drag domain, stops < start <= 200")
    y0_idx = np.flatnonzero(z == start)
    stop_idx = np.searchsorted(z, stops)
    if len(y0_idx) != 1 or not np.array_equal(z[stop_idx], stops):
        raise ValueError("matching and stopping redshifts must be exact table entries")
    rev = slice(None, None, -1)
    ln_a = -np.log1p(z[rev])
    log_H = PchipInterpolator(ln_a, np.log(data["H_mpc"][rev]), extrapolate=False)
    log_T = PchipInterpolator(ln_a, np.log(data["T_b"][rev]), extrapolate=False)
    log_x = PchipInterpolator(ln_a, np.log(data["x_e"][rev]), extrapolate=False)
    dlogH = log_H.derivative()
    if driven:
        def forcing(field):
            return PchipInterpolator(ln_a, data[field][rev][:, k_idx],
                                    extrapolate=False)
        photon, electron = forcing("delta_gamma"), forcing("delta_xe")
    x0 = -np.log1p(start)
    if np.min(k / (np.exp(x0) * np.exp(log_H(x0)))) < 30:
        raise ValueError("initial modes must be well inside the horizon")
    fHe = YHe / (4 * (1 - YHe))
    mu_neutral = (1 + 4 * fHe) / (1 + fHe)
    H100_mpc = 1e5 / c
    count = len(k)

    def rhs(x, flat):
        db, dc, vb, vc, dT = flat.reshape(5, count)
        a = np.exp(x)
        H_mpc = np.exp(log_H(x))
        T_g = np.exp(log_T(x))
        T_gamma = Tcmb / a
        xe = np.exp(log_x(x))
        grav = 1.5 * (H100_mpc / H_mpc)**2 / a**3 * (omega_b*db + omega_c*dc)
        pressure = (k / (a*H_mpc*c))**2 * Boltzmann*T_g/(mu_neutral*m_p) * (db + dT)
        friction = 2 + dlogH(x)
        G_over_H = (8*SIGMA_T*RADIATION*T_gamma**4 / (3*m_e*c)
                    * xe / (1 + fHe + xe) / (H_mpc*c/MPC))
        R = T_gamma / T_g
        source = 0.
        if driven:
            dg, dxe = photon(x), electron(x)
            source = R*dg/4 + (R-1)*(dg + dxe*(1+fHe)/(1+fHe+xe))
        return np.asarray((vb, vc, grav - friction*vb - pressure, grav - friction*vc,
                           (2/3)*vb + G_over_H*(source - R*dT))).ravel()

    start_idx = y0_idx[0]
    y0 = np.asarray([data[f][start_idx][k_idx] for f in FIELDS])
    # Normalize absolute tolerances by initial field amplitude so even small
    # primordial-normalized modes aren't obscured by an arbitrary unit floor.
    atol = np.broadcast_to(1e-11*np.maximum(np.abs(y0).max(axis=0), 1e-9), y0.shape)
    stop_x = -np.log1p(stops)
    order = np.argsort(stop_x)
    ivp = solve_ivp(rhs, (x0, max(stop_x)), y0.ravel(), rtol=rtol,
                    atol=atol.ravel(), t_eval=stop_x[order], method="DOP853")
    if not ivp.success:
        raise RuntimeError(ivp.message)
    return ivp.y.reshape(5, count, len(stops))[:, :, np.argsort(order)].transpose(0, 2, 1)


def compare(data, *, omega_b, omega_c, YHe, Tcmb=2.7255):
    """Compare different matching epochs at fixed baseline epochs and modes."""
    k = data["k_mpc"]
    targets = [1, 30, 100, 300]
    k_idx = np.asarray([int(np.argmin(np.abs(np.log(k / t)))) for t in targets])
    stops = [100, 20, 10]
    idx = np.searchsorted(data["z"], stops)
    ref = np.asarray([data[f][idx][:, k_idx] for f in FIELDS])
    out = {"matched_k_mpc": k[k_idx].tolist(), "z": stops, "fields": list(FIELDS),
           "metric": "(reduced-reference)/abs(reference); null at |reference|<1e-10",
           "comparisons": {}}
    for z_match in (200, 150):
        arg = dict(k_idx=k_idx, start=z_match, stops=stops,
                   omega_b=omega_b, omega_c=omega_c, YHe=YHe, Tcmb=Tcmb)
        reduced = integrate(data, **arg)
        fine = integrate(data, rtol=2e-10, **arg)
        ratios = np.divide(reduced-ref, np.abs(ref), out=np.full(ref.shape, np.nan),
                           where=np.abs(ref) >= 1e-10)
        serial = np.where(np.isfinite(ratios), ratios, None)
        out["comparisons"][str(z_match)] = {
            "signed_fractional_deviation": serial.tolist(),
            "tolerance_repeat_max_by_field": np.max(np.abs(reduced-fine)
                / np.maximum(np.abs(ref), 1e-10), axis=(1, 2)).tolist(),
        }
        if {"delta_gamma", "delta_xe"}.issubset(data):
            forced = integrate(data, driven=True, **arg)
            ratios = np.divide(forced-ref, np.abs(ref), out=np.full(ref.shape, np.nan),
                               where=np.abs(ref) >= 1e-10)
            out["comparisons"][str(z_match)]["driven_signed_fractional_deviation"] = (
                np.where(np.isfinite(ratios), ratios, None).tolist())
    return out


def main():
    import argparse
    import json
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--omega-b-h2", type=float, required=True)
    parser.add_argument("--omega-c-h2", type=float, required=True)
    parser.add_argument("--helium-fraction", type=float, required=True)
    parser.add_argument("--T-cmb", type=float, default=2.7255)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    with np.load(args.archive, allow_pickle=False) as data:
        result = compare(data, omega_b=args.omega_b_h2, omega_c=args.omega_c_h2,
                         YHe=args.helium_fraction, Tcmb=args.T_cmb)
    payload = json.dumps(result, indent=2, allow_nan=False) + "\n"
    if args.output:
        args.output.write_text(payload)
    else:
        print(payload, end="")


if __name__ == "__main__":
    main()

"""Checks on the transfer table (prep plan §3.2; T1's IC check (a)): sigma_8 from the table's
power spectrum, P(k) against CAMB's input spectrum to 0.5%, and the k range. The table itself
is written by running CAMB 2.0.5 on yixin (the M07 build) after approval; these functions read
any table with k in h/Mpc and P(k) in (Mpc/h)^3."""
import numpy as np

K_MAX_MIN = 1200.0          # h/Mpc
PK_RTOL = 0.005


def tophat(x):
    x = np.asarray(x, float)
    out = np.ones_like(x)
    s = x > 1e-4
    out[s] = 3 * (np.sin(x[s]) - x[s] * np.cos(x[s])) / x[s] ** 3
    return out


def sigma_r(k, pk, R=8.0):
    """sigma(R)^2 = 1/(2 pi^2) int P(k) W(kR)^2 k^2 dk, by the trapezoid rule in ln k."""
    k, pk = np.asarray(k, float), np.asarray(pk, float)
    lnk = np.log(k)
    integrand = pk * tophat(k * R) ** 2 * k ** 3 / (2 * np.pi ** 2)
    return float(np.sqrt(np.trapezoid(integrand, lnk)))


def check_table(k, pk_table, pk_camb, sigma8_target=None, rtol=PK_RTOL):
    """Returns (ok, reasons)."""
    reasons = []
    if np.max(k) < K_MAX_MIN:
        reasons.append(f"k_max {np.max(k):g} below {K_MAX_MIN:g} h/Mpc")
    rel = np.abs(np.asarray(pk_table) / np.asarray(pk_camb) - 1)
    if np.max(rel) > rtol:
        reasons.append(f"P(k) differs from CAMB's by {np.max(rel):.4f}")
    if sigma8_target is not None:
        s8 = sigma_r(k, pk_table)
        if abs(s8 / sigma8_target - 1) > rtol:
            reasons.append(f"sigma_8 {s8:.5f} against {sigma8_target:.5f}")
    return not reasons, reasons

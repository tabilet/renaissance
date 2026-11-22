"""3D adiabatic density-to-flow null on a periodic, real Fourier grid.

Every retained mode is generated from one primordial curvature amplitude.
This is an exact linear null for that model, not an empirical predictor
or an assumption that a local density value determines the nearby flow.
"""
import argparse
import json
from pathlib import Path

import numpy as np

K_MIN, K_MAX = 1., 800.  # M07 common support, Mpc^-1
C_KMS = 299792.458


def grid(n, box_mpc):
    """Return comoving Cartesian mode frequencies and the realizable mode mask."""
    if n < 4 or box_mpc <= 0 or not np.isfinite(box_mpc):
        raise ValueError("need n>=4 and positive finite box side in Mpc")
    axis = 2 * np.pi * np.fft.fftfreq(n, d=box_mpc / n)
    kvec = np.meshgrid(axis, axis, axis, indexing="ij", sparse=True)
    k2 = sum(ki ** 2 for ki in kvec)
    k = np.sqrt(k2)
    support = (k >= K_MIN) & (k <= K_MAX)
    if n % 2 == 0:
        # Exclude entire Cartesian Nyquist sheets. The first derivative of
        # an even-grid Nyquist mode has no unique, real spectral value.
        support[n // 2, :, :] = False
        support[:, n // 2, :] = False
        support[:, :, n // 2] = False
    if not support.any():
        raise ValueError("no supported mode on this box and grid")
    return kvec, k2, support


def signed_transfer(k_table, samples, k, support):
    """Linearly interpolate signed transfers in ln k; no endpoint extension."""
    k0 = np.asarray(k_table, dtype=float)
    v = np.asarray(samples, dtype=float)
    if (k0.ndim != 1 or k0.size < 2 or k0.shape != v.shape or k0[0] <= 0
            or not np.all(np.diff(k0) > 0) or not np.isfinite(v).all()
            or not np.isfinite(k0).all()):
        raise ValueError("invalid transfer table")
    if min(k[support]) < k0[0] or max(k[support]) > k0[-1]:
        raise ValueError("FFT modes must fall within tabulated k support")
    mapped = np.zeros_like(k)
    mapped[support] = np.interp(np.log(k[support]), np.log(k0), v)
    return mapped


def curvature_fft(k, support, box_mpc, *, seed, A_s, n_s, pivot_mpc=.05):
    """Draw Hermitian modes with dimensionless power A_s (k/pivot)^(n_s-1).

    For a discrete Fourier *series* in a volume V, E|R_k|^2=P_R(k)/V.
    A unit-variance real white grid gives E|FFT(white)|^2=N_cells; NumPy's
    inverse DFT divides by N_cells. Hence sqrt(P_R N_cells / V) here.
    """
    if not np.isfinite([A_s, n_s, pivot_mpc]).all() or A_s <= 0 or pivot_mpc <= 0:
        raise ValueError("invalid scalar spectrum")
    p = np.zeros_like(k)
    kk = k[support]
    p[support] = 2 * np.pi**2 * A_s * (kk / pivot_mpc) ** (n_s - 1) / kk**3
    rng = np.random.default_rng(seed)
    return np.fft.fftn(rng.normal(size=k.shape)) * np.sqrt(p * k.size / box_mpc**3)


def predict_convergence(delta_m_fft, delta_m_transfer, theta_transfer, support):
    """Recover the sole primordial source where the density transfer is supported.

    A denominator with unresolved |T_m| is excluded; if T_theta is finite
    there, the excluded flow mode is unidentifiable from density. The
    relative floor protects this check without pretending to add power.
    """
    floor_m = 1e-12 * np.max(np.abs(delta_m_transfer[support]))
    floor_theta = 1e-12 * np.max(np.abs(theta_transfer[support]))
    accepted = support & (np.abs(delta_m_transfer) > floor_m)
    unreliable = support & ~accepted
    cannot_recover = unreliable & (np.abs(theta_transfer) > floor_theta)
    ratio = np.divide(theta_transfer, delta_m_transfer, out=np.zeros_like(theta_transfer),
                      where=accepted)
    return ratio * delta_m_fft, ratio, {
        "reconstruction_modes": int(np.count_nonzero(accepted)),
        "density_transfer_floor": float(floor_m),
        "flow_transfer_floor": float(floor_theta),
        "density_null_flow_nonnull_modes": int(np.count_nonzero(cannot_recover)),
        "density_null_flow_null_modes": int(np.count_nonzero(unreliable & ~cannot_recover)),
    }


def _real_inverse(mode):
    x = np.fft.ifftn(mode)
    limit = 2e-13 * max(np.max(np.abs(x.real)), 1e-30)
    if np.max(np.abs(x.imag)) > limit:
        raise ValueError("non-Hermitian FFT input")
    return x.real


def hydro_fields(theta_fft, kvec, k2, *, a, H_kms_mpc):
    """velocity v [km/s]; proper tensor G=H I+sym grad_x(v)/a [km/s/Mpc]."""
    safe_k2 = np.where(k2 > 0, k2, 1.)
    if a <= 0 or H_kms_mpc <= 0:
        raise ValueError("positive scale factor and expansion rate required")
    vfft = [1j * a * H_kms_mpc * ki * theta_fft / safe_k2 for ki in kvec]
    velocity = np.stack([_real_inverse(vj) for vj in vfft], axis=-1)
    grad = np.empty(theta_fft.shape + (3, 3), dtype=float)
    for i in range(3):
        for j in range(3):
            grad[..., i, j] = _real_inverse(1j * kvec[j] * vfft[i]) / a
    sym = .5 * (grad + np.swapaxes(grad, -1, -2))
    proper = sym + H_kms_mpc * np.eye(3)
    return velocity, proper, sym


def _residual(recovered, truth):
    reference = np.sqrt(np.mean(np.abs(truth) ** 2))
    d = recovered - truth
    rms = np.sqrt(np.mean(np.abs(d)**2))
    ranges = {"signed_min": float(np.min(d.real)), "signed_max": float(np.max(d.real))}
    if np.iscomplexobj(d):
        ranges |= {"signed_imaginary_min": float(np.min(d.imag)),
                   "signed_imaginary_max": float(np.max(d.imag))}
    return {**ranges, "rms": float(rms), "rms_reference": float(reference),
            "rms_over_reference": float(rms / reference) if reference else None,
            "max_abs": float(np.max(np.abs(d)))}


def spatial_controls(density, theta, los_convergence, density_transfer_ratio, predicted):
    """Demonstrate two inequivalent controls: local scalars and mask-before-FFT."""
    denom = np.sum(density ** 2)
    scalar = {}
    for label, y in (("Theta_b", theta), ("LOS_zz_convergence", los_convergence)):
        slope = np.sum(density * y) / denom if denom else 0.
        scalar[label] = {"slope": float(slope), **_residual(slope * density, y)}

    n = density.shape[0]
    ii, jj, kk = np.indices(density.shape)
    # Deterministic, nonperiodic selection geometry within the periodic box.
    keep = (((ii - .45 * n) / (.29 * n)) ** 2 + ((jj - .52 * n) / (.32 * n)) ** 2
            + ((kk - .52 * n) / (.34 * n)) ** 2) < 1.
    first_mask = _real_inverse(np.fft.fftn(np.where(keep, density, 0)) * density_transfer_ratio)
    return {"local_scalar": scalar, "mask_first_inside_retained_cells": {
        "volume_fraction": float(np.mean(keep)), **_residual(first_mask[keep], theta[keep]),
    }, "predict_first_inside_retained_cells": _residual(predicted[keep], theta[keep])}


def run_one(archive, *, redshift, n=48, box_mpc=1., seeds=(171, 367),
            omega_b_h2=.0224, omega_c_h2=.12, A_s=2.1e-9, n_s=.965, pivot_mpc=.05):
    z = np.asarray(archive["z"])
    exact = np.flatnonzero(z == redshift)
    if exact.size != 1:
        raise ValueError("the M07 snapshot must have the exact requested redshift")
    i = exact.item()
    kvec, k2, support = grid(n, box_mpc)
    k = np.sqrt(k2)
    k_table = archive["k_mpc"]
    def transfer(name):
        return signed_transfer(k_table, archive[name][i], k, support)

    w = omega_b_h2 / (omega_b_h2 + omega_c_h2)
    Td = w * transfer("delta_b") + (1 - w) * transfer("delta_c")
    Tt = transfer("Theta_b")
    a = 1 / (1 + redshift)
    H = float(archive["H_mpc"][i] * C_KMS)
    cases = []
    for seed in seeds:
        R = curvature_fft(k, support, box_mpc, seed=seed, A_s=A_s, n_s=n_s, pivot_mpc=pivot_mpc)
        density = _real_inverse(Td * R)
        truth_theta_fft = Tt * R
        truth_theta = _real_inverse(truth_theta_fft)
        pred_fft, ratio, counts = predict_convergence(np.fft.fftn(density), Td, Tt, support)
        prediction = _real_inverse(pred_fft)
        v, G, pert = hydro_fields(truth_theta_fft, kvec, k2, a=a, H_kms_mpc=H)
        v_pred, G_pred, pert_pred = hydro_fields(pred_fft, kvec, k2, a=a, H_kms_mpc=H)
        los = -pert[..., 2, 2] / H
        controls = spatial_controls(density, truth_theta, los, ratio, prediction)
        cases.append({
            "seed": int(seed), "density_rms": float(np.sqrt(np.mean(density ** 2))),
            "theta_b_rms": float(np.sqrt(np.mean(truth_theta ** 2))),
            "physical_speed_rms_km_s": float(np.sqrt(np.mean(np.sum(v ** 2, axis=-1)))),
            "mode_accounting": counts,
            "full_volume": {
                "Theta_b_fourier": _residual(pred_fft[support], truth_theta_fft[support]),
                "Theta_b_real": _residual(prediction, truth_theta),
                "velocity_km_s": _residual(v_pred, v),
                "proper_strain_km_s_mpc": _residual(G_pred, G),
                "peculiar_strain_over_H": _residual(pert_pred / H, pert / H),
                "trace_identity": _residual(np.trace(G, axis1=-2, axis2=-1) / H,
                                             3 - truth_theta),
            },
            "weaker_controls": controls,
        })
    return {
        "z": float(redshift), "a": a, "H_km_s_mpc": H,
        "n": n, "box_mpc": box_mpc, "configured_k_support_mpc": [K_MIN, K_MAX],
        "fft_k_support_mpc": [float(k[support].min()), float(k[support].max())],
        "accepted_signed_vector_modes": int(support.sum()),
        "k_zero_and_even_cartesian_nyquists": "excluded",
        "regime": ("Linear transfer-generated synthetic control only. This fixture "
                   "does not determine validity of real evolved perturbations or identify patches."),
        "phase": "One shared curvature realization per seed; across z reuse each seed.",
        "matter": {"omega_b_h2": omega_b_h2, "omega_c_h2": omega_c_h2},
        "primordial": {"A_s": A_s, "n_s": n_s, "pivot_mpc": pivot_mpc},
        "runs": cases,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--n", default=48, type=int)
    parser.add_argument("--box-mpc", default=1., type=float)
    parser.add_argument("--z", default=[10., 20., 100.], type=float, nargs="+")
    parser.add_argument("--seeds", default=[171, 367], type=int, nargs="+")
    args = parser.parse_args()
    manifest = json.loads(args.baseline.with_suffix(".json").read_text())
    if manifest["gauge"] != "Newtonian" or not manifest["thermal"] or manifest["nonlinear"]:
        raise ValueError("M09 null requires the linear thermal M07 baseline in Newtonian gauge")
    cosmo = manifest["cosmology"]
    with np.load(args.baseline, allow_pickle=False) as archive:
        # Cache the handful of arrays reused across redshifts.
        cache = {k: archive[k] for k in ("z", "k_mpc", "H_mpc", "delta_b", "delta_c", "Theta_b")}
    result = {str(float(z)): run_one(cache, redshift=z, n=args.n, box_mpc=args.box_mpc,
              seeds=args.seeds, omega_b_h2=cosmo["ombh2"], omega_c_h2=cosmo["omch2"],
              A_s=manifest["A_s"], n_s=manifest["n_s"], pivot_mpc=manifest["pivot_mpc_inv"])
              for z in args.z}
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

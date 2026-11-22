"""M07 transfer checks on the shared support of two baseline archives."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline


def normalized_peak(error, scale):
    """Maximum absolute error per row, normalized by that row's L∞ scale."""
    return np.max(np.max(np.abs(error), axis=1) / np.maximum(np.max(np.abs(scale), axis=1), 1e-30)).item()


FIELDS = ["delta_b", "delta_c", "Theta_b", "Theta_c", "delta_T", "delta_xe"]


def compare(d, other):
    """Compare an alternative numerical run on exact common k and z."""
    zs, ia_z, ib_z = np.intersect1d(d["z"], other["z"], return_indices=True)
    ks, ia_k, ib_k = np.intersect1d(d["k_mpc"], other["k_mpc"], return_indices=True)
    use_k = ks >= 1.
    if not np.any(use_k) or not len(zs):
        raise ValueError("No shared subhorizon k/z grid")
    base = np.ix_(ia_z, ia_k[use_k])
    alternative = np.ix_(ib_z, ib_k[use_k])
    cdm_by_row = np.max(np.abs(d["delta_c"][base]), axis=1)
    report = {}
    fields = [key for key in FIELDS if key in d and key in other]
    for zmax in (200., 500., 1100.):
        rez = zs <= zmax
        if not np.any(rez):
            continue
        report[str(int(zmax))] = {}
        for key in fields:
            high, low = d[key][base][rez], other[key][alternative][rez]
            errors = np.abs(high - low)
            row_scales = np.maximum(np.max(np.abs(high), axis=1), 1e-30)
            i, j = np.unravel_index(np.argmax(errors / row_scales[:, None]), errors.shape)
            report[str(int(zmax))][key] = {
                "peak_error_over_channel_row_peak": float(errors[i, j] / row_scales[i]),
                "at_z": float(zs[rez][i]),
                "at_k_mpc": float(ks[use_k][j]),
                "absolute_error_at_peak": float(errors[i, j]),
                "peak_error_over_cdm_density_row_peak":
                    float(np.max(errors / np.maximum(cdm_by_row[rez], 1e-30)[:, None])),
            }
    return {
        "k_mpc": [float(ks[use_k][0]), float(ks[use_k][-1]), int(np.sum(use_k))],
        "redshift_count": int(zs.size),
        "z_min": float(zs.min()),
        "by_z_max": report,
    }


def cadence_interpolation(d, coarse):
    """Interpolate independent coarse time samples on the held-out fine nodes."""
    k, ia, ib = np.intersect1d(d["k_mpc"], coarse["k_mpc"], return_indices=True)
    ia, ib = ia[k >= 1.], ib[k >= 1.]
    nz = -np.log1p(d["z"])[::-1]
    coarse_nz = -np.log1p(coarse["z"])[::-1]
    held_out = ~np.isin(d["z"], coarse["z"])
    report = {"held_out_z_count": int(np.sum(held_out)), "k_count": int(len(ia)),
              "by_z_max": {}}
    for zmax in (200., 500., 1100.):
        use_z = held_out & (d["z"] <= zmax)
        peaks = {}
        for key in FIELDS:
            predicted = CubicSpline(coarse_nz, coarse[key][::-1, ib])(nz)[::-1]
            fine = d[key][:, ia]
            peaks[key] = normalized_peak((predicted - fine)[use_z], fine[use_z])
        report["by_z_max"][str(int(zmax))] = peaks
    return report


def checks(d, other=None):
    z, k = d["z"], d["k_mpc"]
    aH = d["H_mpc"] / (1 + z)
    aH_over_k = aH[:, None] / k[None, :]
    dt_b = d["Theta_b"]
    dt_c = d["Theta_c"]
    expected_rel = -(dt_b - dt_c) * aH_over_k
    # Normalize to the largest velocity across the row to avoid singular
    # fractional errors where a velocity or density transfer crosses zero.
    info = {
        "relative_velocity_identity_row_scaled_peak": normalized_peak(
            expected_rel - d["vrel_over_c"], d["vrel_over_c"]),
        "newtonian_density_gauge_transform_abs_max": np.max(np.abs(
            d["delta_c"] - d["delta_c_sync"] - 3*aH_over_k**2*dt_c)).item(),
    }
    N = -np.log1p(z)[::-1]
    rel_delta = d["delta_b"] - d["delta_c"]
    valid = np.ix_((z >= 15) & (z <= 500), k >= 1.)
    for species in "bc":
        delta = d[f"delta_{species}"]
        d_var = delta - 3*d["phi"]
        slope = CubicSpline(N, d_var[::-1])(N, 1)[::-1]
        info[f"newtonian_continuity_{species}_row_scaled_peak_postdrag"] = normalized_peak(
            (slope - d[f"Theta_{species}"])[valid], d[f"Theta_{species}"][valid])
    rel_slope = CubicSpline(N, rel_delta[::-1])(N, 1)[::-1]
    info["relative_continuity_row_scaled_peak_postdrag"] = normalized_peak(
        (rel_slope - (dt_b - dt_c))[valid], (dt_b - dt_c)[valid])
    info["samples"] = int(z.size * k.size)
    info["signed_gas_channels_cross_zero"] = {
        key: bool(d[key].min() < 0 < d[key].max()) for key in ["delta_b", "Theta_b", "delta_T"]
    }
    if other is not None:
        info["nominal_vs_baseline"] = compare(d, other)
    return info


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("baseline", type=Path)
    p.add_argument("--other", type=Path)
    p.add_argument("--stock", type=Path, help="Unpatched CAMB, baseline precision and redshifts")
    p.add_argument("--cadence", type=Path, help="Coarser time samples at unchanged precision")
    p.add_argument("--tighter", type=Path, help="Smaller independent mode set with tighter precision")
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    d = np.load(a.baseline)
    results = checks(d, np.load(a.other) if a.other else None)
    for name, key in [("stock", "stock_vs_patched"), ("cadence", "coarser_redshift_cadence"),
                      ("tighter", "tighter_accuracy")]:
        path = getattr(a, name)
        if path is not None:
            with np.load(path) as alternative:
                results[key] = compare(d, alternative)
                if name == "cadence":
                    results["coarse_cadence_held_out_z_interpolation"] = cadence_interpolation(d, alternative)
    report = json.dumps(results, indent=2)
    if a.out:
        a.out.write_text(report + "\n")
    else:
        print(report)

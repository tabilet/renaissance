"""Spherical-aperture moments for signed scalar transfer functions.

The Fourier input is k in Mpc^-1 and transfer T_X = X/R for the same
primordial curvature perturbation R, at one redshift in one gauge. We
integrate only the supplied k support; missing modes are never extrapolated.
"""

import math

import numpy as np

DEFAULT_MASSES = (1e5, 1e6, 1e7)
RHO_CRIT_H2 = 2.77536627e11  # M_sun Mpc^-3, i.e. rho_crit,0 / h^2
FIELDS = ("delta_b", "delta_c", "Theta_b", "Theta_c")


def top_hat(x):
    """Fourier transform of a normalized real-space spherical top hat."""
    x = np.asarray(x, dtype=float)
    out = np.empty_like(x)
    tiny = np.abs(x) < 0.05
    y = x[tiny] ** 2
    out[tiny] = 1 - y / 10 + y**2 / 280 - y**3 / 15120
    xx = x[~tiny]
    out[~tiny] = 3 * (np.sin(xx) - xx * np.cos(xx)) / xx**3
    return out


def mass_radius_mpc(mass_msun, omega_m_h2):
    """Total-matter Lagrangian aperture radius, independent of redshift."""
    if not math.isfinite(mass_msun) or not math.isfinite(omega_m_h2):
        raise ValueError("mass and physical matter density must be finite")
    if mass_msun <= 0 or omega_m_h2 <= 0:
        raise ValueError("mass and physical matter density must be positive")
    return (3 * mass_msun / (4 * math.pi * RHO_CRIT_H2 * omega_m_h2)) ** (1 / 3)


def _integrate(y, logk):
    # NumPy 1.x/2.x compatible trapezoidal integration on a nonuniform grid.
    return float(np.dot((y[1:] + y[:-1]) * 0.5, np.diff(logk)))


def summarize(k_mpc, transfers, *, omega_m_h2, A_s, n_s, pivot_mpc=0.05,
              masses_msun=DEFAULT_MASSES):
    """Return band-limited linear moments, with endpoint variance diagnostics.

    The variance/covariance is integral d ln(k) W(kR)^2 A_s
    (k/k_pivot)^(n_s-1) T_X T_Y. Correlations here compare smoothed fields,
    rather than individual Fourier modes, which are phase-coherent by
    construction. Endpoint diagnostics quantify the first/last octave in
    the supplied support; they do not bound missing tails or quadrature error.
    R(k) and mass selection do not imply any physical clump scale.
    """
    k = np.asarray(k_mpc, dtype=float)
    if (k.ndim != 1 or k.size < 2 or not np.isfinite(k).all()
            or k[0] <= 0 or not (np.diff(k) > 0).all()):
        raise ValueError("k must be a finite, positive, strictly increasing 1D grid")
    if not all(map(math.isfinite, (A_s, n_s, pivot_mpc))) or A_s <= 0 or pivot_mpc <= 0:
        raise ValueError("finite primordial spectrum with positive amplitude and pivot required")
    values = {name: np.asarray(transfers[name], dtype=float) for name in FIELDS}
    if any(x.shape != k.shape or not np.isfinite(x).all() for x in values.values()):
        raise ValueError("all signed transfers must be finite and share the k grid")
    values["Theta_b_minus_Theta_c"] = values["Theta_b"] - values["Theta_c"]
    logk = np.log(k)
    low_edge = min(logk[0] + math.log(2), logk[-1])
    high_edge = max(logk[-1] - math.log(2), logk[0])
    prim = A_s * (k / pivot_mpc) ** (n_s - 1)
    blocks = []
    for mass in masses_msun:
        radius = mass_radius_mpc(mass, omega_m_h2)
        weight = np.sqrt(prim) * top_hat(k * radius)
        effective = {field: x * weight for field, x in values.items()}
        sigmas, tails = {}, {}
        for field, x in effective.items():
            y = x * x
            variance = _integrate(y, logk)
            sigmas[field] = math.sqrt(variance)
            low = logk < low_edge
            low_grid = np.r_[logk[low], low_edge]
            low_y = np.r_[y[low], np.interp(low_edge, logk, y)]
            high = logk > high_edge
            high_grid = np.r_[high_edge, logk[high]]
            high_y = np.r_[np.interp(high_edge, logk, y), y[high]]
            tails[field] = {
                "low_octave": _integrate(low_y, low_grid) / variance if variance else None,
                "high_octave": _integrate(high_y, high_grid) / variance if variance else None,
            }
        correlations = {}
        for left, right in (("delta_b", "delta_c"), ("Theta_b", "Theta_c"),
                            ("delta_b", "Theta_b"), ("delta_c", "Theta_c")):
            cov = _integrate(effective[left] * effective[right], logk)
            den = sigmas[left] * sigmas[right]
            correlations[f"{left}__{right}"] = float(np.clip(cov / den, -1, 1)) if den else None
        blocks.append({"mass_msun": float(mass), "radius_mpc": radius, "sigma": sigmas,
                       "correlation": correlations, "endpoint_variance_fraction": tails})
    return {"k_support_mpc": [float(k[0]), float(k[-1])], "samples": int(k.size),
            "scales": blocks}


def _load_transfers(path):
    with np.load(path, allow_pickle=False) as archive:
        k = archive["k_mpc"]
        z_grid = archive["z"]
        if (z_grid.ndim != 1 or z_grid.size == 0 or not np.all(np.isfinite(z_grid))
                or not np.all(np.diff(z_grid) > 0)):
            raise ValueError("archive z must be finite, nonempty and strictly increasing")
        if (k.ndim != 1 or k.size < 2 or not np.all(np.isfinite(k)) or k[0] <= 0
                or not np.all(np.diff(k) > 0)):
            raise ValueError("archive k must be a finite, positive, increasing 1D grid")
        transfers = {name: archive[name] for name in FIELDS}
        if any(x.shape != (z_grid.size, k.size) for x in transfers.values()):
            raise ValueError("archive transfers must use axes (z, k)")
    return k, z_grid, transfers


def _restrict(k, transfers, low, high):
    if not k[0] <= low < high <= k[-1]:
        raise ValueError("comparison requires a nonempty overlapping k range")
    keep = (k > low) & (k < high)
    logk = np.log(k)
    lk = np.log([low, high])
    def clip(row):
        xlo, xhi = np.interp(lk, logk, row)
        return np.r_[xlo, row[keep], xhi]
    return (np.r_[low, k[keep], high],
            {name: np.stack([clip(row) for row in rows]) for name, rows in transfers.items()})


def _compare_moments(full, other):
    output = []
    for reference, comparison in zip(full["scales"], other["scales"]):
        orig = reference["sigma"]
        test = comparison["sigma"]
        output.append({
            "mass_msun": reference["mass_msun"],
            "fractional_sigma_change": {
                field: test[field] / orig[field] - 1 if orig[field] else None
                for field in orig
            },
        })
    return output


def compare_archives(reference, comparison, *, omega_m_h2, A_s, n_s, pivot_mpc=0.05,
                     minimum_k_mpc=None):
    """Compare the intersection of k support and exact redshifts of two runs.

    Each archive is integrated on its own native k samples, interpolating
    signed transfers linearly in ln(k) at common support endpoints only.
    The second run is compared as test / reference - 1. The caller must
    ensure matching gauge, transfer normalization, and physical settings.
    """
    args = dict(omega_m_h2=omega_m_h2, A_s=A_s, n_s=n_s, pivot_mpc=pivot_mpc)
    a, a_z, a_transfers = _load_transfers(reference)
    b, b_z, b_transfers = _load_transfers(comparison)
    low = max(a[0], b[0])
    if minimum_k_mpc is not None:
        if not math.isfinite(minimum_k_mpc) or minimum_k_mpc <= 0:
            raise ValueError("positive finite minimum k required")
        low = max(low, minimum_k_mpc)
    high = min(a[-1], b[-1])
    a, a_transfers = _restrict(a, a_transfers, low, high)
    b, b_transfers = _restrict(b, b_transfers, low, high)
    common, a_indices, b_indices = np.intersect1d(a_z, b_z, return_indices=True)
    if not common.size:
        raise ValueError("no exact common redshifts")
    rows = []
    for z, i, j in zip(common, a_indices, b_indices):
        a_report = summarize(a, {name: rows[i] for name, rows in a_transfers.items()}, **args)
        b_report = summarize(b, {name: rows[j] for name, rows in b_transfers.items()}, **args)
        rows.append({"z": float(z), "scales": _compare_moments(a_report, b_report)})
    return {"k_support_mpc": [float(low), float(high)], "reference_samples": int(a.size),
            "comparison_samples": int(b.size), "redshifts": rows}


def archive_summary(path, *, omega_m_h2, A_s, n_s, pivot_mpc=0.05, minimum_k_mpc=None):
    """Evaluate a canonical M07 archive and test thinning and support changes.

    The sampled k range is split with an explicit fixed factor of two at
    either endpoint. Thinning is a diagnostic of the exported grid and
    cannot replace reruns of the solver at improved integration tolerance.
    Optionally limit the interpretation to common well-subhorizon k support.
    """
    args = dict(omega_m_h2=omega_m_h2, A_s=A_s, n_s=n_s, pivot_mpc=pivot_mpc)
    k, z_grid, transfers = _load_transfers(path)
    original_k, original_transfers = k, transfers
    if minimum_k_mpc is not None:
        if not math.isfinite(minimum_k_mpc) or minimum_k_mpc <= 0:
            raise ValueError("positive finite minimum k required")
        if minimum_k_mpc > k[0]:
            k, transfers = _restrict(k, transfers, minimum_k_mpc, k[-1])

    full_mask = np.arange(k.size)
    masks = {
        "half_grid": np.unique(np.r_[full_mask[::2], full_mask[-1]]),
        "without_low_octave": np.flatnonzero(k >= k[0] * 2),
        "without_high_octave": np.flatnonzero(k <= k[-1] / 2),
    }
    rows = []
    cut_differences = {}
    for i, z in enumerate(z_grid):
        at_z = {name: sample[i] for name, sample in transfers.items()}
        full = summarize(k, at_z, **args)
        uncut_diagnostic = {}
        if k[0] > original_k[0]:
            original = summarize(
                original_k, {name: sample[i] for name, sample in original_transfers.items()},
                **args)
            uncut_diagnostic = {"without_lower_support_cut": {
                "k_support_mpc": original["k_support_mpc"],
                "scales": [{"mass_msun": scale["mass_msun"], "sigma": scale["sigma"]}
                           for scale in original["scales"]],
            }}
            for scale in _compare_moments(original, full):
                for field, change in scale["fractional_sigma_change"].items():
                    if change is not None:
                        cut_differences[field] = max(abs(change), cut_differences.get(field, 0.))
        diagnostics = {}
        for label, mask in masks.items():
            if mask.size < 2:
                continue
            subset = summarize(k[mask], {name: sample[mask] for name, sample in at_z.items()},
                               **args)
            diagnostics[label] = {"k_support_mpc": subset["k_support_mpc"],
                                  "samples": subset["samples"],
                                  "scales": _compare_moments(full, subset)}
        rows.append({"z": float(z), **full, **uncut_diagnostic,
                     "quadrature_and_support": diagnostics})
    return {"primordial_and_density_inputs": args, "redshifts": rows,
            "lower_support_cut": {
                "original_k_min_mpc": float(original_k[0]), "aperture_k_min_mpc": float(k[0]),
                "max_abs_fractional_sigma_change": cut_differences}}


def main():
    import argparse
    import json

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", help="M07 transfer .npz archive")
    parser.add_argument("--omega-m-h2", required=True, type=float)
    parser.add_argument("--A-s", required=True, type=float)
    parser.add_argument("--n-s", required=True, type=float)
    parser.add_argument("--pivot-mpc", default=0.05, type=float)
    parser.add_argument("--minimum-k-mpc", type=float,
                        help="optional common lower support cut; no extrapolation")
    parser.add_argument("--comparison", help="optional second archive for convergence checks")
    parser.add_argument("--output", default="-", help="JSON output path, or - for stdout")
    options = parser.parse_args()
    report = archive_summary(options.archive, omega_m_h2=options.omega_m_h2,
                             A_s=options.A_s, n_s=options.n_s, pivot_mpc=options.pivot_mpc,
                             minimum_k_mpc=options.minimum_k_mpc)
    if options.comparison:
        report["comparison"] = compare_archives(
            options.archive, options.comparison, omega_m_h2=options.omega_m_h2,
            A_s=options.A_s, n_s=options.n_s, pivot_mpc=options.pivot_mpc,
            minimum_k_mpc=options.minimum_k_mpc)
    output = json.dumps(report, indent=2, allow_nan=False) + "\n"
    if options.output == "-":
        print(output, end="")
    else:
        with open(options.output, "w", encoding="utf-8") as handle:
            handle.write(output)


if __name__ == "__main__":
    main()

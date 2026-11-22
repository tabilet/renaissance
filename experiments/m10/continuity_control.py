"""Exact local affine continuity controls, not a self-gravitating collapse."""
import argparse
import json
from pathlib import Path
import numpy as np

SCENARIOS = {
    "single_axis": (1.5, 0., 0.),
    "additional_cross_filament_contraction": (1.5, 1.25, 0.),
    "additional_along_spine_contraction": (1.5, 1.25, 1.10),
    "single_axis_matched_trace": (3.85, 0., 0.),
    "throughflow_in_expanding_background": (0., 0., 0.),
}


def evolve(eigen_compression, delta_N, initial_contrast=0.):
    """dN=d ln(a); constant b_i are eigenvalues of -sym(grad v)/(aH).

    This Lagrangian parcel has no mass flux; shapes and densities follow
    continuity exactly under an imposed deformation. No Euler/energy closure.
    """
    b = np.asarray(eigen_compression, float)
    if b.shape != (3,) or not np.isfinite(b).all():
        raise ValueError("expected three finite principal rates")
    if delta_N < 0 or initial_contrast <= -1:
        raise ValueError("expected forward evolution and positive density")
    g = 1-b  # eigenvalues of proper strain in H units
    axes = np.exp(g*delta_N)
    vol = np.prod(axes)
    rho = 1/vol
    background_fraction = np.exp(-3*delta_N)
    ratio = (1+initial_contrast)*rho/background_fraction
    return {"proper_strain_over_H": g.tolist(),
            "proper_axes_over_initial": axes.tolist(),
            "proper_volume_over_initial": float(vol),
            "rho_over_initial": float(rho),
            "relative_density_contrast": float(ratio-1),
            "contracting_axes": int(np.sum(g<0)),
            "mass_over_initial": float(vol*rho)}


def report():
    elapsed = .25
    return {"scope": "homogeneous Lagrangian parcel in imposed affine flow",
            "delta_ln_a": elapsed, "initial_contrast": 0.,
            "scenarios": {key:{"peculiar_compression_over_H":list(b),
                               **evolve(b, elapsed)} for key,b in SCENARIOS.items()}}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    a.out.write_text(json.dumps(report(),indent=2,allow_nan=False)+"\n")

"""Geometric limits of a fixed Jeans sphere versus a thin finite sheet.

Dimensionless example at fixed c_s and slab density. Outside the slab has
zero modeled mass. Approximate finite coherence by allowed axial wavelengths
L/n, as in a periodic strip; this is not the eigenproblem of a free edge.
No claims about cooling, collapse, gas retention, or number of structures.
"""
import argparse
import json
from math import ceil, pi, sqrt
from pathlib import Path


def benchmark(halfthickness_over_lambda_J, coherence_over_lambda_J):
    h, L = halfthickness_over_lambda_J, coherence_over_lambda_J
    if not (0 < h <= .25 and L > 0):
        raise ValueError("expected a positive slab width not exceeding half the Jeans radius")
    # Uniform slab through the center of a sphere of radius lambda_J/2.
    y = 2*h
    fraction = 1.5*y-.5*y**3
    # M_ap scales as averaged density, and M_J as rho^(-1/2) at fixed T.
    M_ratio = fraction**1.5
    # Thin sheet dispersion: gamma^2/(4*pi*G*rho) = (2*pi*h/q) - (1/q)^2,
    # where q = wavelength/lambda_J and h is halfthickness/lambda_J:
    # using Sigma=2*rho*h_phys.
    critical = 1/(2*pi*h)
    fastest = 2*critical
    unstable = []
    for n in range(1,ceil(L/critical)+1):
        wave = L/n
        growth2 = (2*pi*h/wave)-(1/wave**2)
        if growth2 > 0:
            unstable.append((growth2,n,wave))
    best = max(unstable) if unstable else None
    # t_ff sqrt(4*pi*G*rho) = pi sqrt(3/8).
    return {"halfthickness_over_lambda_J":h,
            "coherence_span_over_lambda_J":L,
            "mean_density_over_slab_density_in_fixed_Jeans_sphere":fraction,
            "gas_mass_to_Jeans_mass_at_spherical_mean_density":M_ratio,
            "thin_sheet_min_unstable_wavelength_over_lambda_J":critical,
            "thin_sheet_infinite_fastest_wavelength_over_lambda_J":fastest,
            "allowed_unstable_mode_count":len(unstable),
            "best_allowed_mode_n":None if not best else best[1],
            "best_allowed_wavelength_over_lambda_J":None if not best else best[2],
            "best_allowed_k_times_halfthickness":None if not best else 2*pi*h/best[2],
            "best_allowed_efold_time_over_slab_freefall_time":None if not best else
                  1/(sqrt(best[0])*pi*sqrt(3/8))}


def report():
    return {"scope":"diagnostic thin-slab/Jeans aperture comparison at fixed gas density and sound speed",
            "spans": [benchmark(h,L) for h in (.025,.05,.1) for L in (2.,4.,8.,16.)]}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    a=parser.parse_args()
    a.out.write_text(json.dumps(report(),indent=2,allow_nan=False)+"\n")

"""Compute the coupled M07 baseline with diagnostic-enhanced CAMB 2.0.5."""
from argparse import ArgumentParser
import json
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline

PARAMETERS = dict(H0=67.4, ombh2=.0224, omch2=.120, mnu=0,
                  num_massive_neutrinos=0, nnu=3.044, YHe=.245, TCMB=2.7255)
A_S, N_S, PIVOT = 2.1e-9, .965, .05
C_KMS = 299792.458
EXACT_Z = [10., 15., 20., 30., 50., 70., 100., 120., 150., 200.,
           250., 300., 400., 500., 600., 800., 900., 1000., 1050., 1100.]
THERMAL_NAMES = ["delta_Tmat_synchronous", "delta_xe_synchronous"]


def compute(k, z, *, boost=1.0, tol_boost=1.0, hierarchy_boost=1.0,
            thermal=True, diagnostic_columns=True):
    import camb

    if camb.__version__ != "2.0.5":
        raise RuntimeError("M07 expects CAMB 2.0.5")
    if diagnostic_columns and not set(THERMAL_NAMES) <= set(camb.model.evolve_names):
        raise RuntimeError("Run extend_camb.py on CAMB 2.0.5 and rebuild")
    p = camb.CAMBparams()
    p.set_cosmology(**PARAMETERS)
    p.Reion.Reionization = False
    p.InitPower.set_params(As=A_S, ns=N_S, pivot_scalar=PIVOT)
    p.WantCls = False
    p.NonLinear = camb.model.NonLinear_none
    p.Evolve_baryon_cs = thermal
    p.Evolve_delta_xe = thermal
    p.set_accuracy(AccuracyBoost=boost, lAccuracyBoost=hierarchy_boost)
    p.Accuracy.IntTolBoost = tol_boost
    r = camb.get_background(p)
    names = ["delta_baryon", "delta_cdm", "v_newtonian_baryon", "v_newtonian_cdm",
             "delta_photon", "v_baryon_cdm", "a", "H", "etak"]
    if diagnostic_columns:
        names += THERMAL_NAMES
    eta = r.conformal_time(z)
    mode = r.get_time_evolution(k, eta, names, lAccuracyBoost=hierarchy_boost)
    ds_b, ds_c, theta_b, theta_c, ds_g, vc_rel, a, aH_k, etak = mode[:, :, :9].T
    a_exact = 1 / (1 + z)
    H_mpc = np.array(r.hubble_parameter(z)) / C_KMS
    aH = a_exact * H_mpc
    if not np.allclose(a, a_exact[:, None], rtol=1e-5, atol=0.0):
        raise ValueError("CAMB evolved scale factors disagree with the requested grid")
    if not np.allclose(aH_k, aH[:, None], rtol=1e-5, atol=0.0):
        raise ValueError("CAMB's evolution H must be aH/c, checked against background")
    thermal_bg = r.get_background_redshift_evolution(z, vars=["T_b", "x_e"])
    if not np.all((thermal_bg["x_e"] > 0) & (thermal_bg["T_b"] > 0)):
        raise ValueError("Missing or invalid CAMB thermodynamics history")
    # CAMB native adiabatic curvature amplitude has historically been called
    # chi=-1. Preserve its common native phase (all columns); A_s sets power.
    # Newtonian velocities are returned already as -theta/(aH).
    # sigma/k = -Theta_c * aH/k^2, using the CDM-rest time shift.
    alpha = -theta_c * aH[:, None] / k[None, :]**2  # conformal Mpc
    gauge_weight = alpha * aH[:, None]
    potential = etak / k[None, :] - gauge_weight
    out = dict(k_mpc=k, z=z, delta_b=ds_b - 3*gauge_weight, delta_c=ds_c - 3*gauge_weight,
               Theta_b=theta_b, Theta_c=theta_c, delta_gamma=ds_g - 4*gauge_weight,
               phi=potential, delta_b_sync=ds_b, delta_c_sync=ds_c,
               delta_gamma_sync=ds_g, vrel_over_c=vc_rel, H_mpc=H_mpc,
               conformal_mpc=eta, T_b=thermal_bg["T_b"], x_e=thermal_bg["x_e"])
    if diagnostic_columns:
        # Populate thermal gradients on an independent, dense background-only
        # grid so changing the perturbation output cadence leaves these fixed.
        N = -np.log1p(z)
        N_bg = np.linspace(N.min() - .02, N.max() + .02, 4001)
        bg = r.get_background_redshift_evolution(np.expm1(-N_bg), vars=["T_b", "x_e"])
        for key, source_idx, bg_key in [("delta_T", 9, "T_b"), ("delta_xe", 10, "x_e")]:
            sync = mode[:, :, source_idx].T
            dln = CubicSpline(N_bg, np.log(bg[bg_key]))(N, 1)
            out[key + "_sync"] = sync
            out[key] = sync + dln[:, None] * gauge_weight
    if any(not np.isfinite(x).all() for x in out.values()):
        raise ValueError("Nonfinite CAMB output")
    return out


def grid(kmax, nperdec, nz):
    # Keep exact decade nodes, independent of high-k extension.
    e_min, e_max = -3, np.log10(kmax)
    i = np.arange(e_min*nperdec, int(np.floor(e_max*nperdec))+1)
    k = np.unique(np.r_[10.0**(i/nperdec), kmax])
    z = np.unique(np.r_[np.expm1(np.linspace(np.log(11), np.log(1101), nz))[1:-1], EXACT_Z])
    return k, z


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--kmax", type=float, default=1000.0)
    parser.add_argument("--samples-per-decade", type=int, default=36)
    parser.add_argument("--nz", type=int, default=144)
    parser.add_argument("--boost", type=float, default=1.0)
    parser.add_argument("--tol-boost", type=float, default=1.0)
    parser.add_argument("--hierarchy-boost", type=float, default=1.0)
    parser.add_argument("--without-thermal-perturbations", action="store_true")
    parser.add_argument("--stock", action="store_true", help="Use upstream CAMB without diagnostic arrays")
    args = parser.parse_args()
    k, z = grid(args.kmax, args.samples_per_decade, args.nz)
    kwargs = dict(boost=args.boost, tol_boost=args.tol_boost, hierarchy_boost=args.hierarchy_boost,
                  thermal=not args.without_thermal_perturbations, diagnostic_columns=not args.stock)
    result = compute(k, z, **kwargs)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(args.out, **result)
    manifest = dict(camb="2.0.5", cosmology=PARAMETERS, gauge="Newtonian", A_s=A_S, n_s=N_S,
                    pivot_mpc_inv=PIVOT, camb_adiabatic_normalization="native chi=-1; same common sign",
                    recombination="Recfast", reionization=False, nonlinear=False,
                    k_mpc=[float(k[0]), float(k[-1]), len(k)], z=[float(z[0]), float(z[-1]), len(z)],
                    samples_per_decade=args.samples_per_decade, logarithmic_z_count=args.nz, **kwargs)
    args.out.with_suffix(".json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()

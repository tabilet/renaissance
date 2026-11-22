"""Validate the M07 signed curvature-transfer normalization with stock CAMB.

This compares a top-hat integral of native CAMB transfers with CAMB's
separate matter-power sigma8 path. It is an amplitude-and-units check, not
an independent solver or a check of the thermal perturbation export.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from experiments.m07.reference_camb import COSMOLOGY, calculate
from experiments.m07.stats import _integrate, top_hat

OMEGA_M_H2 = COSMOLOGY["ombh2"] + COSMOLOGY["omch2"]
A_S = 2.1e-9
N_S = 0.965
PIVOT_MPC = 0.05


def normalization_check():
    """Check signed native curvature-transfer amplitude against CAMB sigma8."""
    import camb

    k = np.geomspace(1e-4, 10, 201)
    data, version, _ = calculate(k, [0.])
    if version != "2.0.5":
        raise ValueError(f"expected CAMB 2.0.5, received {version}")
    total_delta = (COSMOLOGY["ombh2"] * data["delta_b"][0] +
                   COSMOLOGY["omch2"] * data["delta_c"][0]) / OMEGA_M_H2
    radius = 8 / (COSMOLOGY["H0"] / 100)
    variance = _integrate((total_delta * top_hat(k * radius)) ** 2 *
                          A_S * (k / PIVOT_MPC) ** (N_S - 1), np.log(k))
    params = camb.CAMBparams()
    params.set_cosmology(**COSMOLOGY)
    params.InitPower.set_params(As=A_S, ns=N_S, pivot_scalar=PIVOT_MPC)
    params.Reion.Reionization = False
    params.Evolve_baryon_cs = params.Evolve_delta_xe = True
    params.WantCls = params.Want_CMB = False
    params.set_matter_power(redshifts=[0], kmax=8.0)
    standard = float(camb.get_results(params).get_sigma8()[0])
    ours = float(np.sqrt(variance))
    return {"newtonian_native_transfer_integral": ours, "camb_sigma8": standard,
            "fractional_difference": ours / standard - 1,
            "k_support_mpc": [float(k[0]), float(k[-1])], "samples": int(k.size),
            "z": 0, "R_mpc": radius}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--normalization-only", action="store_true",
                        help="save only the sigma8 normalization control (default)")
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    result = {"solver": "CAMB 2.0.5", "recombination": "Recfast",
              "cosmology": COSMOLOGY, "A_s": A_S, "n_s": N_S, "pivot_mpc": PIVOT_MPC,
              **normalization_check()}
    (args.output_dir / "camb_normalization.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

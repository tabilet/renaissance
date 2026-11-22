"""Paired, post-drag M08 gravity and thermal-closure integrations.

A branch changes exactly one parameter. The gravity variant suppresses only
the baryon perturbation source in both species' Euler equations. All branches
use the same background, matching fields and (unless testing closure) the
same prescribed photon and fractional electron perturbations from M07.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.constants import Boltzmann, c, m_p, m_e
from scipy.integrate import solve_ivp
from scipy.interpolate import PchipInterpolator

from experiments.m07.reduced import FIELDS, MPC, RADIATION, SIGMA_T

MATCH_Z = (150., 200.)
BASE_RTOL = 2e-8
TIGHT_RTOL = 2e-10
CASES = {
    "full": (1., True),
    "no_baryon": (0., True),
    "closure_only": (1., False),
}


def derivative(y, *, friction, gravity_coeff, weight_b, weight_c,
               baryon_multiplier, pressure_coeff, heat_coeff, heat_ratio, forcing):
    """Derivative in ln(a); y has shape (5, n_modes) in FIELDS order."""
    db, dc, vb, vc, dt = y
    source = gravity_coeff * (baryon_multiplier * weight_b * db + weight_c * dc)
    return np.stack((vb, vc, source - friction*vb - pressure_coeff*(db+dt),
                     source - friction*vc, (2/3)*vb + heat_coeff*(forcing - heat_ratio*dt)))


class Model:
    """Shared background and fixed external forcing on one M07 k band."""

    def __init__(self, archive, cosmology):
        all_k = np.asarray(archive["k_mpc"])
        all_z = np.asarray(archive["z"])
        if not (np.all(np.diff(all_k) > 0) and np.all(np.diff(all_z) > 0)):
            raise ValueError("M07 k and z grids must be strictly increasing")
        modes = all_k >= 1.
        times = all_z <= max(MATCH_Z)
        self.k = all_k[modes]
        self.z = all_z[times]
        if self.k.size == 0 or not set(MATCH_Z).issubset(self.z):
            raise ValueError("M08 requires the M07 k band and exact matching epochs")
        self.ln_a = -np.log1p(self.z[::-1])
        self.reference = np.stack([archive[f][np.ix_(times, modes)] for f in FIELDS])
        self.wb = cosmology["ombh2"]
        self.wc = cosmology["omch2"]
        self.tcmb = cosmology["TCMB"]
        YHe = cosmology["YHe"]
        self.fHe = YHe/(4*(1-YHe))
        self.mu = (1+4*self.fHe)/(1+self.fHe)
        self.log_H, self.log_T, self.log_xe = (
            PchipInterpolator(self.ln_a, np.log(archive[f][times][::-1]), extrapolate=False)
            for f in ("H_mpc", "T_b", "x_e")
        )
        self.dlogH = self.log_H.derivative()
        self.photons, self.electrons = (
            PchipInterpolator(self.ln_a, archive[f][np.ix_(times, modes)][::-1],
                              extrapolate=False)
            for f in ("delta_gamma", "delta_xe")
        )

    def rhs(self, x, y, *, gravity, driven):
        a = np.exp(x)
        H = np.exp(self.log_H(x))  # H/c in Mpc^-1
        T = np.exp(self.log_T(x))
        xe = np.exp(self.log_xe(x))
        radiation_T = self.tcmb/a
        ratio = radiation_T/T
        mu_ratio = xe/(1+self.fHe+xe)
        compton = (8*SIGMA_T*RADIATION*radiation_T**4 / (3*m_e*c)
                   * mu_ratio / (H*c/MPC))
        pressure = (self.k/(a*H*c))**2 * Boltzmann*T/(self.mu*m_p)
        external = 0.
        if driven:
            dg = self.photons(x)
            dxe = self.electrons(x)
            external = ratio*dg/4 + (ratio-1)*(dg + dxe*(1-mu_ratio))
        return derivative(
            y, friction=2+self.dlogH(x), gravity_coeff=1.5*(1e5/(c*H))**2/a**3,
            weight_b=self.wb, weight_c=self.wc, baryon_multiplier=gravity,
            pressure_coeff=pressure, heat_coeff=compton, heat_ratio=ratio, forcing=external,
        )

    def integrate(self, match, *, gravity=1., driven=True, rtol=BASE_RTOL):
        if match not in MATCH_Z:
            raise ValueError("unknown matching epoch")
        n = np.flatnonzero(self.z == match).item() + 1
        stops = -np.log1p(self.z[:n][::-1])
        if np.min(self.k/(np.exp(stops[0]+self.log_H(stops[0])))) < 30:
            raise ValueError("initial modes are outside the declared subhorizon range")
        initial = self.reference[:, n-1].copy()
        # Scale the near-zero absolute tolerance separately by initial mode;
        # tightly integrated relative and absolute tolerances both vary.
        atol = rtol * 5e-4 * np.maximum(np.abs(initial).max(axis=0), 1e-9)
        ode = solve_ivp(lambda x, y: self.rhs(x, y.reshape(initial.shape),
                                            gravity=gravity, driven=driven).ravel(),
                        (stops[0], stops[-1]), initial.ravel(), t_eval=stops,
                        method="DOP853", rtol=rtol,
                        atol=np.broadcast_to(atol, initial.shape).ravel())
        if not ode.success:
            raise RuntimeError(ode.message)
        out = np.full_like(self.reference, np.nan)
        out[:, :n] = ode.y.reshape(*initial.shape, n).transpose(0, 2, 1)[:, ::-1]
        if not np.isfinite(out[:, :n]).all() or not np.array_equal(out[:, n-1], initial):
            raise ValueError("M08 branch failed the finite-value or exact matching check")
        return out


def run(model):
    out = dict(k_mpc=model.k, z=model.z, z_match=np.array(MATCH_Z))
    control = dict(out)
    diagnostics = {}
    for match in MATCH_Z:
        valid = model.z <= match
        reference = model.reference.copy()
        reference[:, ~valid] = np.nan
        branches = {"reference": reference}
        control_branches = dict(branches)
        diagnostics[str(int(match))] = rows = {}
        for case, (gravity, driven) in CASES.items():
            default = model.integrate(match, gravity=gravity, driven=driven)
            fine = model.integrate(match, gravity=gravity, driven=driven, rtol=TIGHT_RTOL)
            scale = np.max(np.abs(fine[:, valid]), axis=2, keepdims=True)
            num = np.abs(default[:, valid]-fine[:, valid])
            rows[case] = dict(zip(FIELDS, np.max(num/np.maximum(scale, 1e-30), axis=(1, 2)).tolist()))
            branches[case] = fine
            control_branches[case] = default
        for store, family in [(out, branches), (control, control_branches)]:
            for case, data in family.items():
                for name, vals in zip(FIELDS, data):
                    store.setdefault(f"{case}_{name}", []).append(vals)
    return ({k: np.asarray(v) for k, v in out.items()},
            {k: np.asarray(v) for k, v in control.items()}, diagnostics)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("--manifest", type=Path, help="Default: baseline path with .json suffix")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--control-out", type=Path, help="Optional looser-tolerance transfer archive")
    args = parser.parse_args()
    input_manifest = json.loads((args.manifest or args.baseline.with_suffix(".json")).read_text())
    if not input_manifest["thermal"] or input_manifest["gauge"] != "Newtonian":
        raise ValueError("M08 requires the M07 thermal-on Newtonian-gauge archive")
    with np.load(args.baseline, allow_pickle=False) as data:
        model = Model(data, input_manifest["cosmology"])
        outputs, control, diagnostics = run(model)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(args.out, **outputs)
    if args.control_out:
        args.control_out.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(args.control_out, **control)
    result = {"baseline_sha256": hashlib.sha256(args.baseline.read_bytes()).hexdigest(),
              "baseline_manifest": input_manifest,
              "rtol_dop853_control": BASE_RTOL, "rtol_dop853_export": TIGHT_RTOL,
              "tolerance_repeat_peak_error_over_tight_channel_row_peak": diagnostics,
              "scales_k_mpc": [float(model.k[0]), float(model.k[-1]), len(model.k)],
              "z": [float(model.z[0]), float(model.z[-1]), len(model.z)],
              "match_z": list(MATCH_Z), "closure_only": "drop external photon/electron perturbation forcing",
              "array_order": ["matching redshift", "snapshot redshift", "k"],
              "above_match": "NaN (not evolved)"}
    args.out.with_suffix(".json").write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    main()

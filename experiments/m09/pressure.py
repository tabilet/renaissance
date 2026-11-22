"""Neutral-gas Jeans and matched post-drag pressure response diagnostics."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.constants import Boltzmann, G, m_p, c

from experiments.m07.reduced import MPC
from experiments.m08.gravity import BASE_RTOL, Model, TIGHT_RTOL

Z_REPORT = (200., 100., 20., 10.)
K_TARGET = (1., 10., 30., 100., 300., 800.)
FIT_BANDS = ((5., 20.), (10., 30.))


def jeans(T_b, z, omega_m, YHe, gamma=5/3):
    """Instantaneous sheet-independent Jeans balance at mean total matter density."""
    a = 1 / (1 + z)
    mu = 1/(1-.75*YHe)  # neutral atomic H + He, no molecules
    cs_si = np.sqrt(gamma*Boltzmann*T_b/(mu*m_p))
    rho_m = (3*(1e5/MPC)**2/(8*np.pi*G)) * omega_m/a**3
    k_J = a*MPC*np.sqrt(4*np.pi*G*rho_m)/cs_si
    wavelength_ckpc = 2*np.pi*1e3/k_J
    return dict(k_J_mpc=float(k_J), lambda_J_ckpc=float(wavelength_ckpc),
                lambda_J_proper_pc=float(1e3*a*wavelength_ckpc),
                sound_speed_km_s=float(cs_si/1e3))


class PressureFree(Model):
    """Remove only baryon pressure acceleration; retain both gravity sources."""

    def rhs(self, x, y, *, gravity, driven):
        out = super().rhs(x, y, gravity=gravity, driven=driven)
        # Same neutral-composition coefficient as the full M08 RHS.
        pressure = (self.k / (c*np.exp(x+self.log_H(x))))**2
        pressure *= Boltzmann*np.exp(self.log_T(x))/(self.mu*m_p)
        out[2] += pressure*(y[0]+y[4])
        return out


def fit_effective_suppression(k, retained_fraction, bands=FIT_BANDS):
    """Fit the empirical low-k k² coefficient to 1−δ_b(full)/δ_b(no pressure).

    Both branches retain the same nonzero baryon-initial-condition lag. This
    coefficient measures the effect of pressure *after* matching only. Equal
    weights per log-k sample; no intercept since the pressure term is O(k²).
    """
    out = []
    for k_min, k_max in bands:
        sel = (k >= k_min) & (k <= k_max)
        if np.count_nonzero(sel) < 3:
            raise ValueError("insufficient modes in low-k band")
        x, attenuation = k[sel]**2, 1-retained_fraction[sel]
        alpha = float(np.dot(x, attenuation)/np.dot(x, x))
        out.append(dict(k_band_mpc=[k_min, k_max], sample_count=int(sel.sum()),
                        coefficient_mpc2=alpha,
                        k_pressure_since_match_mpc=float(alpha**-.5) if alpha > 0 else None,
                        rms_absolute_fit_residual=float(np.sqrt(np.mean((attenuation-alpha*x)**2))),
                        max_absolute_attenuation=float(np.max(np.abs(attenuation)))))
    return out


def ratios(y):
    """All nearest-k snapshot denominators must be nonzero and comparable."""
    db, dc, theta_b, theta_c = y[:4]
    if np.min(np.abs(dc)) < 1e-12 or np.min(np.abs(theta_c)) < 1e-12:
        raise ValueError("zero CDM denominator in reporting band")
    return db/dc, theta_b/theta_c


def report(data, cosmology):
    omega_m = cosmology["ombh2"] + cosmology["omch2"]
    YHe = cosmology["YHe"]
    original = Model(data, cosmology)
    pressureless = PressureFree(data, cosmology)
    idx = np.array([np.argmin(np.abs(np.log(original.k/k))) for k in K_TARGET])
    rows = {}
    for z in Z_REPORT:
        j = np.flatnonzero(data["z"] == z).item()
        jj = np.flatnonzero(original.z == z).item()
        T = float(data["T_b"][j])
        db_dc, theta_b_c = ratios(original.reference[:, jj, idx])
        rows[str(int(z))] = dict(T_b_K=T, x_e=float(data["x_e"][j]),
                                  jeans_adiabatic=jeans(T, z, omega_m, YHe),
                                  jeans_isothermal=jeans(T, z, omega_m, YHe, gamma=1.),
                                  CAMB_delta_b_over_delta_c=db_dc.tolist(),
                                  CAMB_Theta_b_over_Theta_c=theta_b_c.tolist())
    stability = {}
    for match in (200., 150.):
        p = original.integrate(match, rtol=TIGHT_RTOL)
        n = pressureless.integrate(match, rtol=TIGHT_RTOL)
        valid = original.z <= match
        loose = pressureless.integrate(match, rtol=BASE_RTOL)[:, valid]
        fine = n[:, valid]
        scale = np.max(np.abs(fine), axis=2, keepdims=True)
        stability[str(int(match))] = float(np.max(np.abs(loose-fine)/np.maximum(scale, 1e-30)))
        for z in Z_REPORT:
            if z > match:
                continue
            j = np.flatnonzero(original.z == z).item()
            if not np.isfinite(n[:, j]).all() or np.min(np.abs(n[0, j])) < 1e-12:
                raise ValueError("invalid pressureless control at reported epoch")
            f = p[0, j] / n[0, j]
            rp = p[2, j, idx] / n[2, j, idx]
            row = rows[str(int(z))]
            row[f"post_match_{int(match)}"] = dict(
                pressure_on_over_off_delta_b=f[idx].tolist(),
                pressure_on_over_off_Theta_b=rp.tolist(),
                pressure_off_delta_b_over_delta_c=ratios(n[:,j,idx])[0].tolist(),
                low_k_fit=fit_effective_suppression(original.k, f))
    return dict(
        definition="Instantaneous balance in neutral homogeneous gas vs matched pressure response; "
                   "neither is a sheet thickness, fragment spacing or clump size.",
        neutral_mu=1/(1-.75*YHe), rho_m_definition="physical mean baryon + CDM mass density",
        jeans_definition="k_J (comoving) = a sqrt(4 pi G rho_m)/c_s; wavelength = 2 pi/k_J",
        post_match_definition="Baryon pressure acceleration disabled after fixed matching epoch; "
                              "both gravity sources, expansion, thermal forcing, and all five initial fields unchanged. "
                              "k_pressure_since_match fits only accumulated post-match pressure; it excludes pre-match memory.",
        history_references=[
            "https://adsabs.harvard.edu/pdf/1998MNRAS.296...44G",
            "https://doi.org/10.1111/j.1365-2966.2007.11636.x"],
        max_pressure_off_control_vs_tight_error_over_tight_channel_row_peak=stability,
        k_mpc=original.k[idx].tolist(), rtol=TIGHT_RTOL, snapshots=rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("baseline", type=Path)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    cosmology = json.loads(a.baseline.with_suffix(".json").read_text())["cosmology"]
    with np.load(a.baseline, allow_pickle=False) as data:
        answer = report(data, cosmology)
    answer["M07_archive_sha256"] = hashlib.sha256(a.baseline.read_bytes()).hexdigest()
    a.out.write_text(json.dumps(answer, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()

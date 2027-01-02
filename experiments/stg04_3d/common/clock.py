"""Cosmic clock t(z) for the accepted plan's cosmology (plan section 1).

Flat LCDM with photons and massless neutrinos (N_eff = 3.046). The plan lists
H0 = 67.4, Omega_b h^2 = 0.0224, Omega_c h^2 = 0.120, T_CMB = 2.7255 K.
Times are proper cosmic ages in Myr. Pure NumPy; no installs.
"""
from dataclasses import dataclass

import numpy as np

MPC_KM = 3.0856775814913673e19
MYR_S = 3.15576e13  # Julian year
N_EFF = 3.046
# Photon density today: Omega_gamma h^2 = 2.4728e-5 (T / 2.7255 K)^4
OMEGA_GAMMA_H2_AT_27255 = 2.4728e-5


@dataclass(frozen=True)
class Cosmology:
    H0: float = 67.4
    ombh2: float = 0.0224
    omch2: float = 0.120
    T_cmb: float = 2.7255
    radiation: bool = True

    @property
    def h(self):
        return self.H0 / 100.0

    @property
    def omega_m(self):
        return (self.ombh2 + self.omch2) / self.h ** 2

    @property
    def omega_r(self):
        if not self.radiation:
            return 0.0
        og = OMEGA_GAMMA_H2_AT_27255 * (self.T_cmb / 2.7255) ** 4 / self.h ** 2
        return og * (1.0 + 0.22710731766 * N_EFF)

    @property
    def omega_l(self):
        return 1.0 - self.omega_m - self.omega_r

    @property
    def hubble_time_myr(self):
        return MPC_KM / self.H0 / MYR_S


PLAN = Cosmology()

# Gauss-Legendre nodes for the age integral in x = a^(1/2), which removes the
# radiation-era singularity of da/(a H) at a -> 0.
_GL_X, _GL_W = np.polynomial.legendre.leggauss(200)


def age_myr(z, cosmo=PLAN, panels=64):
    """Cosmic age at redshift z, in Myr. t = int_0^a da / (a H(a))."""
    z = np.asarray(z, dtype=float)
    a = 1.0 / (1.0 + z)
    om, orad, ol = cosmo.omega_m, cosmo.omega_r, cosmo.omega_l
    out = np.empty(a.shape)
    for idx, ai in np.ndenumerate(a):
        # with a = s^2: da/(a H) = 2 s ds / (s^2 E) where E = sqrt(or s^-8 + om s^-6 + ol)
        # = 2 s^3 ds / sqrt(or + om s^2 + ol s^8)
        edges = np.linspace(0.0, np.sqrt(ai), panels + 1)
        total = 0.0
        for lo, hi in zip(edges[:-1], edges[1:]):
            s = 0.5 * (hi - lo) * _GL_X + 0.5 * (hi + lo)
            f = 2.0 * s ** 3 / np.sqrt(orad + om * s ** 2 + ol * s ** 8)
            total += 0.5 * (hi - lo) * np.dot(_GL_W, f)
        out[idx] = total
    return out * cosmo.hubble_time_myr if out.ndim else float(out) * cosmo.hubble_time_myr


def age_myr_matter_lambda(z, cosmo):
    """Closed form for Omega_r = 0 (used only to check the integrator)."""
    a = 1.0 / (1.0 + np.asarray(z, dtype=float))
    om, ol = cosmo.omega_m, 1.0 - cosmo.omega_m
    return (2.0 / (3.0 * np.sqrt(ol)) * np.arcsinh(np.sqrt(ol / om) * a ** 1.5)
            * cosmo.hubble_time_myr)


def redshift_at_age(t_myr, cosmo=PLAN, tol=1e-12):
    """Invert age_myr by bisection in ln(1+z)."""
    lo, hi = np.log(1.0), np.log(1.0 + 1.0e4)  # ln(1+z) bounds
    t_lo, t_hi = age_myr(0.0, cosmo), age_myr(1.0e4, cosmo)
    if not (t_hi <= t_myr <= t_lo):
        raise ValueError(f"age {t_myr} Myr outside the table range")
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if age_myr(np.expm1(mid), cosmo) > t_myr:
            lo = mid
        else:
            hi = mid
        if hi - lo < tol:
            break
    return float(np.expm1(0.5 * (lo + hi)))

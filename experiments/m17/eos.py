"""Equation of state for primordial gas: H, H2, H+, H-, e- and neutral He.

Per-H-nucleus abundances (M14's convention): x2 = H2 molecules, xp = H+,
xm = H-, atomic xa = 1 - 2 x2 - xp - xm, electrons xe = xp - xm.
Energies are relative to neutral atomic H at rest. The H2 binding
(-4.48 eV per molecule, M14's value), the H ionization (+13.598 eV per H+)
and the H- affinity (-0.7542 eV per H-) each enter once. H2 internal
levels come from M14's toy partition sum, unchanged.

Statistical weights include nuclear spin, matching M14's equilibrium
constant (atomic g = 4 and ortho/para weights in the H2 sum): H 4, H+ 2,
e- 2, H- 2, He 1.
"""
from math import exp, log, pi, sqrt

import numpy as np
from scipy.constants import electron_volt, h, m_e
from scipy.optimize import brentq

from experiments.m14 import thermo as m14

KB = m14.KB
M_H = m14.M_H_CGS
HE_PER_H = m14.HE_PER_H
MASS_PER_H = m14.MASS_PER_H
H_MASS_FRACTION = 1/(1+4*HE_PER_H)
E_DISS = m14.E_DISS_ERG
CHI_H = 13.598434*electron_volt*1e7
CHI_HM = .754195*electron_volt*1e7
M_E = m_e*1e3
PLANCK = h*1e7
T_HE_IONIZATION_LIMIT = 2e4  # plan: helium kept neutral; hotter gas is model-limited


def rho_of(n_H):
    return n_H*MASS_PER_H


def n_of(rho):
    return rho/MASS_PER_H


def _quantum_density(mass, T):
    return (2*pi*mass*KB*T/PLANCK**2)**1.5


def saha_constants(T):
    """Return (ln S_H, ln S_m) with n_p n_e / n_a = S_H and n_m / (n_a n_e) = S_m."""
    ln_nq = log(_quantum_density(M_E, T))
    return ln_nq-CHI_H/(KB*T), -ln_nq+log(.25)+CHI_HM/(KB*T)


def composition(n_H, T):
    """Chemical (LTE) equilibrium abundances per H nucleus at (n_H, T).

    Unknown atomic fraction a solves a + 2 q a^2 + xp + xm = 1 with
    x2 = q a^2 (M14's q = n K), xe^2 (1 + a m) = a s, xp = sqrt(a s (1 + a m)),
    xm = a m xe, where s = S_H / n_H and m = n_H S_m. Every term rises with a,
    so the root is unique.
    """
    q = n_H*m14.equilibrium_constant(T)
    ln_sh, ln_sm = saha_constants(T)
    s = exp(min(ln_sh-log(n_H), 700.))
    m = exp(min(ln_sm+log(n_H), 700.))

    def parts(a):
        xp = sqrt(a*s*(1+a*m))
        xe = sqrt(a*s/(1+a*m))
        return q*a*a, xp, a*m*xe, xe

    def f(ln_a):
        a = exp(ln_a)
        x2, xp, xm, _ = parts(a)
        return a+2*x2+xp+xm-1

    lo = -745.
    while f(lo) > 0:  # cannot happen for finite inputs; guard only
        lo -= 10.
    a = exp(brentq(f, lo, 0., xtol=1e-14, rtol=1e-15, maxiter=500))
    x2, xp, xm, xe = parts(a)
    if x2 > .25:  # restore exact closure on the molecular side, as M14 does
        x2 = .5*(1-a-xp-xm)
    return dict(xa=a, x2=x2, xp=xp, xm=xm, xe=xe)


def _normalize(c):
    x2, xp, xm = c["x2"], c["xp"], c["xm"]
    xa = c.get("xa", 1-2*x2-xp-xm)
    return xa, x2, xp, xm, xp-xm


def particles_per_H(c):
    xa, x2, xp, xm, xe = _normalize(c)
    return xa+x2+xp+xm+xe+HE_PER_H


def pressure(n_H, T, c):
    return particles_per_H(c)*n_H*KB*T


def _h2_internal(T):
    _, mean, cv = m14.partition(T)
    return mean, cv  # in K-equivalent per molecule, and Cv/kB


def thermal_energy_per_H(T, c):
    """Translational + H2 internal energy per H nucleus (erg); no binding."""
    mean, _ = _h2_internal(T)
    return KB*(1.5*particles_per_H(c)*T+_normalize(c)[1]*mean)


def chemical_energy_per_H(c):
    _, x2, xp, xm, _ = _normalize(c)
    return -x2*E_DISS+xp*CHI_H-xm*CHI_HM


def energy_per_gram(T, c):
    return (thermal_energy_per_H(T, c)+chemical_energy_per_H(c))/MASS_PER_H


def cv_frozen_per_H(T, c):
    _, cv = _h2_internal(T)
    return KB*(1.5*particles_per_H(c)+_normalize(c)[1]*cv)


def gamma_frozen(T, c):
    """c_p / c_v at fixed composition (ideal gas: 1 + N k / C_v)."""
    return 1+particles_per_H(c)*KB/cv_frozen_per_H(T, c)


def temperature_from_energy(e_per_gram, n_H, c, lo=10., hi=1e6):
    """Invert energy_per_gram at fixed composition (monotone in T)."""
    target = e_per_gram*MASS_PER_H-chemical_energy_per_H(c)
    return brentq(lambda T: thermal_energy_per_H(T, c)-target, lo, hi, xtol=1e-12, rtol=1e-13)


def equilibrium_energy_per_gram(n_H, T):
    return energy_per_gram(T, composition(n_H, T))


def gamma_equilibrium(n_H, T, eps=1e-4):
    """(d ln P / d ln rho) along an adiabat with composition in equilibrium.

    For a reversible change, de = (P / rho^2) d rho per gram, with e the
    total (thermal + chemical) energy. Central difference in ln rho; the
    temperature at each side solves the energy balance by bisection.
    """
    rho = rho_of(n_H)
    p0 = pressure(n_H, T, composition(n_H, T))
    e0 = equilibrium_energy_per_gram(n_H, T)
    out = []
    for sign in (1, -1):
        n1 = n_H*exp(sign*eps)
        # Trapezoid in rho of P/rho^2 is second-order; iterate on P1.
        p1 = p0
        for _ in range(4):
            rho1 = rho_of(n1)
            work = .5*(p0/rho**2+p1/rho1**2)*(rho1-rho)
            T1 = brentq(lambda t: equilibrium_energy_per_gram(n1, t)-(e0+work), .5*T, 2*T,
                        xtol=1e-12*T, rtol=1e-13)
            p1 = pressure(n1, T1, composition(n1, T1))
        out.append(log(p1))
    return (out[0]-out[1])/(2*eps)


# Entropy and chemical potentials. Each species i: n_i = x_i n_H,
# mu_i / kT = ln(n_i / (g_i nQ_i)) + E_i / kT (+ internal term for H2).
_SPECIES = dict(xa=(M_H, 4.), xp=(M_H, 2.), xm=(M_H, 2.), xe=(M_E, 2.), he=(4*M_H, 1.))


def _rest_energy(name):
    # Energies relative to H atoms and free electrons at rest.
    return {"xa": 0., "xp": CHI_H, "xm": -CHI_HM, "xe": 0., "he": 0.}[name]


def chemical_potentials(n_H, T, c):
    """mu_i / kT for H, H+, H-, e-, He and H2 (H2 including binding and levels)."""
    xa, x2, xp, xm, xe = _normalize(c)
    x = dict(xa=xa, xp=xp, xm=xm, xe=xe, he=HE_PER_H)
    out = {}
    for name, (mass, g) in _SPECIES.items():
        n = x[name]*n_H
        out[name] = log(n/(g*_quantum_density(mass, T)))+_rest_energy(name)/(KB*T) if n > 0 else float("-inf")
    Q, _, _ = m14.partition(T)
    n2 = x2*n_H
    out["x2"] = (log(n2/(Q*_quantum_density(2*M_H, T)))-E_DISS/(KB*T)) if n2 > 0 else float("-inf")
    return out


def entropy_per_gram_over_R(n_H, T, c):
    """Specific entropy s / (k_B / m_H) per gram of gas (Sackur-Tetrode + H2 levels).

    Includes nuclear-spin weights, so the zero point is not OP03's; only
    contrasts are compared with S01 (plan.json scoring.B2).
    """
    xa, x2, xp, xm, xe = _normalize(c)
    x = dict(xa=xa, xp=xp, xm=xm, xe=xe, he=HE_PER_H)
    s = 0.
    for name, (mass, g) in _SPECIES.items():
        if x[name] > 0:
            s += x[name]*(log(g*_quantum_density(mass, T)/(x[name]*n_H))+2.5)
    if x2 > 0:
        Q, mean, _ = m14.partition(T)
        s += x2*(log(Q*_quantum_density(2*M_H, T)/(x2*n_H))+2.5+mean/T)
    return s*M_H/MASS_PER_H


def helium_limited(T):
    return np.asarray(T) > T_HE_IONIZATION_LIMIT

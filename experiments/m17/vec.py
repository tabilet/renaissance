"""Vectorized ports used by the collapse code, each tested against its scalar original.

The scalar sources (eos.py, opacity.py, M12 cooling.reaction_coefficients,
M02 onezone.h2_power_per_molecule, M14 thermo) evaluate one state per call,
which is too slow for 1,024 shells over many steps. These ports take NumPy
arrays and reproduce them (test_vec.py):

- the H2 partition sum is tabulated on a fine grid in ln T and
  interpolated linearly (relative error below 1e-6);
- the equilibrium composition solves the same closure as eos.composition
  by a bracketed Newton iteration in ln a;
- the Planck mean is exact in composition: every true-absorption term is
  linear in one species product, so its mean per unit product depends on
  T alone and is tabulated in ln T; the gray CIA term is analytic;
- the Rosseland mean is tabulated on (log n_H, log T) at chemical (LTE)
  composition and interpolated in log. It enters only the diffusion
  coefficient, which the flux limiter makes independent of kappa_R where
  the gas is optically thin; where it is thick the gas is in LTE.
"""
from math import log, pi

import numpy as np

from experiments.m14 import thermo as m14
from experiments.m17 import eos, opacity as op

KB = eos.KB
M_H = eos.M_H
HE = eos.HE_PER_H
MASS_PER_H = eos.MASS_PER_H
E_DISS = eos.E_DISS
DISS_K = m14.DISS_K
A_RAD = 4*op.SIGMA_SB/op.C

# --- H2 partition table -----------------------------------------------------
_LNT = np.linspace(0., log(1e7), 40001)


def _partition_exact(T):
    T = np.asarray(T, dtype=float)
    out = np.empty((3, T.size))
    for i in range(0, T.size, 2000):
        t = T[i:i+2000, None]
        pop = m14.LEVEL_WEIGHT*np.exp(-m14.LEVEL_K/t)
        Q = pop.sum(1)
        mean = (pop*m14.LEVEL_K).sum(1)/Q
        cv = (pop*(m14.LEVEL_K-mean[:, None])**2).sum(1)/Q/t[:, 0]**2
        out[:, i:i+2000] = np.log(Q), mean, cv
    return out


_LNQ, _MEAN, _CV = _partition_exact(np.exp(_LNT))


def partition(T):
    """(ln Q, mean E/kB in K, Cv/kB) per H2 molecule, interpolated in ln T."""
    x = np.log(T)
    return np.interp(x, _LNT, _LNQ), np.interp(x, _LNT, _MEAN), np.interp(x, _LNT, _CV)


_DMEAN = np.diff(_MEAN)/np.diff(_LNT)


def mean_and_slope(T):
    """Interpolated mean level energy (K) and its exact derivative d mean / dT."""
    x = np.log(T)
    i = np.clip(np.searchsorted(_LNT, x)-1, 0, _LNT.size-2)
    return np.interp(x, _LNT, _MEAN), _DMEAN[i]/T


def ln_equilibrium_constant(T):
    lnQ, _, _ = partition(T)
    translational = 1.5*np.log(pi*M_H*KB*T)-3*np.log(m14.PLANCK_CGS)
    return lnQ+DISS_K/T-log(16.)-translational


def saha(T):
    ln_nq = 1.5*np.log(2*pi*eos.M_E*KB*T/eos.PLANCK**2)
    return ln_nq-eos.CHI_H/(KB*T), -ln_nq+log(.25)+eos.CHI_HM/(KB*T)


# --- equilibrium composition ------------------------------------------------
def composition(n, T, *, ionization=True, y0=None, tol=1e-13):
    """Equilibrium x2, xp, xm, xe, xa per H nucleus and the solved y = ln a.

    Same closure as eos.composition. With ionization False, H+ and H- are
    absent (M14's neutral gas).
    """
    n = np.asarray(n, dtype=float)
    T = np.asarray(T, dtype=float)
    lnq = np.log(n)+ln_equilibrium_constant(T)
    if ionization:
        lsh, lsm = saha(T)
        s = np.exp(np.minimum(lsh-np.log(n), 700.))
        m = np.exp(np.minimum(lsm+np.log(n), 700.))
    else:
        s = np.zeros_like(n)
        m = np.zeros_like(n)

    def parts(y):
        a = np.exp(y)
        x2 = np.exp(np.minimum(lnq+2*y, 700.))
        am = a*m
        xp = np.sqrt(a*s*(1+am))
        xe = np.sqrt(a*s/(1+am))
        xm = am*xe
        return a, x2, xp, xm, xe, am/(1+am)

    guess = np.minimum(0., -.5*(lnq+log(2.)))
    with np.errstate(divide="ignore"):
        guess = np.minimum(guess, np.where(s > 0, -np.log(np.maximum(s, 1e-300)), 0.))
    # The root lies at or below the guess (each term alone reaches 1 at or
    # above the root) and above guess - 5 (there a, 2qa^2 and xp are each
    # below e^-2.5, and xm < xp).
    lo = guess-5.
    hi = guess.copy()
    y = guess if y0 is None else np.clip(np.asarray(y0, dtype=float), lo, hi)
    for _ in range(200):
        a, x2, xp, xm, xe, phi = parts(y)
        f = a+2*x2+xp+xm-1
        df = a+4*x2+.5*xp*(1+phi)+xm*(1.5-.5*phi)
        lo = np.where(f < 0, y, lo)
        hi = np.where(f > 0, y, hi)
        step = f/df
        new = y-step
        bad = ~((new >= lo) & (new <= hi)) | ~np.isfinite(new)
        new = np.where(bad, .5*(lo+hi), new)
        done = (np.abs(new-y) <= tol*(1+np.abs(y))) | (hi-lo <= tol*(1+np.abs(y)))
        y = new
        if done.all():
            break
    else:
        raise ArithmeticError("composition did not converge")
    a, x2, xp, xm, xe, _ = parts(y)
    x2 = np.where(x2 > .25, .5*(1-a-xp-xm), x2)
    return dict(xa=a, x2=x2, xp=xp, xm=xm, xe=xe), y


# --- energy -----------------------------------------------------------------
def particles(c):
    return c["xa"]+c["x2"]+c["xp"]+c["xm"]+c["xe"]+HE


def thermal_per_H(T, c):
    _, mean, _ = partition(T)
    return KB*(1.5*particles(c)*T+c["x2"]*mean)


def chemical_per_H(c):
    return -c["x2"]*E_DISS+c["xp"]*eos.CHI_H-c["xm"]*eos.CHI_HM


def energy_per_gram(T, c):
    return (thermal_per_H(T, c)+chemical_per_H(c))/MASS_PER_H


def cv_per_gram(T, c):
    _, _, cv = partition(T)
    return KB*(1.5*particles(c)+c["x2"]*cv)/MASS_PER_H


def gamma_frozen(T, c):
    return 1+particles(c)*KB/(cv_per_gram(T, c)*MASS_PER_H)


def pressure(rho, T, c):
    return particles(c)*rho/MASS_PER_H*KB*T


def temperature_frozen(u, c, T0, tol=1e-13):
    """Invert energy_per_gram at fixed composition (Newton from T0, bracketed)."""
    target = u*MASS_PER_H-chemical_per_H(c)
    T = np.asarray(T0, dtype=float).copy()
    lo = np.full(T.shape, 1.)
    hi = np.full(T.shape, 1e7)
    N = particles(c)
    x2 = c["x2"]
    for _ in range(100):
        mean, slope = mean_and_slope(T)
        f = KB*(1.5*N*T+x2*mean)-target
        df = KB*(1.5*N+x2*slope)
        lo = np.where(f < 0, T, lo)
        hi = np.where(f > 0, T, hi)
        new = T-f/df
        bad = ~((new >= lo) & (new <= hi))
        new = np.where(bad, np.sqrt(lo*hi), new)
        done = np.abs(new-T) <= tol*T
        T = new
        if done.all():
            return T
    raise ArithmeticError("frozen temperature inversion did not converge")


def temperature_equilibrium(u, n, T0, y0=None, *, ionization=True, tol=1e-12):
    """Solve energy_per_gram(T, composition(n, T)) = u for T; returns (T, c, y)."""
    T = np.asarray(T0, dtype=float).copy()
    lo = np.full(T.shape, log(2.))
    hi = np.full(T.shape, log(1e7))
    x = np.log(T)
    y = y0
    h = 1e-7
    for _ in range(100):
        c, y = composition(n, np.exp(x), ionization=ionization, y0=y)
        f = energy_per_gram(np.exp(x), c)-u
        c1, _ = composition(n, np.exp(x+h), ionization=ionization, y0=y)
        df = (energy_per_gram(np.exp(x+h), c1)-u-f)/h
        lo = np.where(f < 0, x, lo)
        hi = np.where(f > 0, x, hi)
        with np.errstate(divide="ignore", invalid="ignore"):
            new = x-f/df
        bad = ~((new >= lo) & (new <= hi)) | ~np.isfinite(new)
        new = np.where(bad, .5*(lo+hi), new)
        done = np.abs(new-x) <= tol
        x = new
        if done.all():
            c, y = composition(n, np.exp(x), ionization=ionization, y0=y)
            return np.exp(x), c, y
    raise ArithmeticError("equilibrium temperature inversion did not converge")


def cv_equilibrium(n, T, c, y, *, ionization=True, h=1e-5):
    """du/dT per gram along equilibrium composition at fixed density (latent heat included)."""
    c1, _ = composition(n, T*(1+h), ionization=ionization, y0=y)
    return (energy_per_gram(T*(1+h), c1)-energy_per_gram(T, c))/(T*h)


# --- M12, M14 and M02 rates -------------------------------------------------
def m12_coefficients(T):
    """Vectorized experiments.m12.cooling.reaction_coefficients (same formulas)."""
    attach = 1.4e-18*T**.928*np.exp(-T/16200)
    associate = np.where(T <= 300, 1.5e-9, 4.e-9*T**(-.17))
    neutralize = 5.7e-6*T**(-.5)+6.3e-8-9.2e-11*np.sqrt(T)+4.4e-13*T
    lam = 315614./T
    recombine = 2.753e-14*lam**1.5/(1+(lam/2.740)**.407)**2.242
    return attach, associate, neutralize, recombine


def h2_power_per_molecule(T, n_hi):
    """Vectorized experiments.m02.onezone.h2_power_per_molecule (same formulas)."""
    l = np.log10(T)
    low = 10**(-103+l*(97.59+l*(-48.05+l*(10.80-.9032*l))))
    t3 = T/1e3
    rot = 9.5e-22*t3**3.76/(1+.12*t3**2.1)*np.exp(-(.13/t3)**3)+3e-24*np.exp(-.51/t3)
    vib = 6.7e-19*np.exp(-5.86/t3)+1.6e-18*np.exp(-11.7/t3)
    return n_hi*low/(1+n_hi*low/(rot+vib))


def line_lte_power_per_molecule(T):
    """Vectorized M14 line_lte_power_per_molecule."""
    y = T/1000
    return (9.5e-22*y**3.76/(1+.12*y**2.1)*np.exp(-(.13/y)**3)
            +3e-24*np.exp(-.51/y)+6.7e-19*np.exp(-5.86/y)+1.6e-18*np.exp(-11.7/y))


def three_body_rates(n, T, x2, atom, ratio=1/8):
    """Vectorized M14 chemical_rates: formation (per H per s) and the dissociation
    coefficient D (per s) with dissociation = D x2, by detailed balance."""
    kr = m14.forward_coefficient(T)
    with np.errstate(over="ignore"):
        kd = kr*np.exp(-ln_equilibrium_constant(T))
    collider = atom+ratio*x2
    return kr*n*n*collider*atom*atom, kd*n*collider


def relaxation_per_log_density(n, T, tcomp, *, ratio=1/8, ionization=False):
    """M14 _relaxation_per_log_density with tcomp given (M14: its compression time)."""
    c, _ = composition(n, T, ionization=ionization)
    lnq = np.log(n)+ln_equilibrium_constant(T)
    kr = m14.forward_coefficient(T)
    with np.errstate(over="ignore"):
        inv_q = np.exp(-lnq)
    return tcomp*kr*n*n*(c["xa"]+ratio*c["x2"])*(4*c["xa"]+inv_q), c["x2"]


# --- opacity ---------------------------------------------------------------
_PLANCK_LNT = np.linspace(log(10.), log(1e6), 2001)


def _planck_terms(T):
    """Planck-mean numerators per unit species product: hm_bf per n_m,
    hm_ff per n_a n_e, h_bf per n_a, h_ff per n_e n_p (cm^-1 per unit)."""
    xg = op.frequency_grid(T)
    nu = xg*KB*T/op.HP
    w = xg**3/np.expm1(xg)
    norm = op._trapz(w, xg)
    stim = -np.expm1(-xg)
    lam = op.C/nu*1e4
    hm_bf = op.hm_bf_cross_section(lam)*stim
    hm_ff = op.hm_ff_coefficient(lam, T)*KB*T
    levels = sum(l**2*np.exp(-op.CHI_H*(1-1/l**2)/(KB*T))*op.h_bf_cross_section(nu, l)
                 for l in range(1, op.H_LEVELS+1))
    h_bf = levels*stim
    h_ff = op.KRAMERS_FF*T**-.5*nu**-3*stim
    return [op._trapz(t*w, xg)/norm for t in (hm_bf, hm_ff, h_bf, h_ff)]


_PLANCK_TABLE = np.log(np.maximum(np.array([_planck_terms(t) for t in np.exp(_PLANCK_LNT)]).T, 1e-300))


def planck_mean(n, T, c, xm=None):
    """Planck mean (cm^2/g) with the shell's own composition; xm overrides c['xm'] (opacity only)."""
    x = np.log(np.clip(T, 10., 1e6))
    p = [np.exp(np.interp(x, _PLANCK_LNT, row)) for row in _PLANCK_TABLE]
    xm = c["xm"] if xm is None else xm
    rho = n*MASS_PER_H
    alpha = (xm*n*p[0]+c["xa"]*c["xe"]*n*n*p[1]+c["xa"]*n*p[2]+c["xe"]*c["xp"]*n*n*p[3])
    return alpha/rho+op.cia_planck_per_gram(rho, c["x2"])


_ROSS_LOGN = np.arange(0., 26.0001, .1)
_ROSS_LOGT = np.arange(1., 5.30001, .005)
_ROSS_CACHE = {}


def _rosseland_column(T, logn, scale):
    n = 10**logn
    c, _ = composition(n, np.full_like(n, T))
    xg = op.frequency_grid(T)
    nu = xg*KB*T/op.HP
    w = xg**4*np.exp(-xg)/np.expm1(-xg)**2
    norm = op._trapz(w, xg)
    stim = -np.expm1(-xg)
    lam = op.C/nu*1e4
    levels = sum(l**2*np.exp(-op.CHI_H*(1-1/l**2)/(KB*T))*op.h_bf_cross_section(nu, l)
                 for l in range(1, op.H_LEVELS+1))
    na, ne, nm, npr = (c[k][:, None]*n[:, None] for k in ("xa", "xe", "xm", "xp"))
    rho = n*MASS_PER_H
    total = (nm*op.hm_bf_cross_section(lam)*stim+op.hm_ff_coefficient(lam, T)*na*ne*KB*T
             +na*levels*stim+op.KRAMERS_FF*T**-.5*ne*npr*nu**-3*stim
             +scale*(op.cia_planck_per_gram(rho, c["x2"])*rho)[:, None]
             +na*op.rayleigh_h_cross_section(nu)+ne*op.SIGMA_T)
    f = w/total
    inv = np.sum(.5*(f[:, 1:]+f[:, :-1])*np.diff(xg), axis=1)/norm
    return np.log(1/inv/rho)


def rosseland_table(scale=1.):
    if scale not in _ROSS_CACHE:
        _ROSS_CACHE[scale] = np.array([_rosseland_column(T, _ROSS_LOGN, scale) for T in 10**_ROSS_LOGT]).T
    return _ROSS_CACHE[scale]


def rosseland_mean(n, T, scale=1.):
    """Rosseland mean (cm^2/g) at LTE composition, bilinear in (log n, log T) of ln kappa."""
    tab = rosseland_table(scale)
    ln = np.clip(np.log10(n), _ROSS_LOGN[0], _ROSS_LOGN[-1])
    lt = np.clip(np.log10(T), _ROSS_LOGT[0], _ROSS_LOGT[-1])
    fi = (ln-_ROSS_LOGN[0])/(_ROSS_LOGN[1]-_ROSS_LOGN[0])
    fj = (lt-_ROSS_LOGT[0])/(_ROSS_LOGT[1]-_ROSS_LOGT[0])
    i = np.minimum(fi.astype(int), len(_ROSS_LOGN)-2)
    j = np.minimum(fj.astype(int), len(_ROSS_LOGT)-2)
    a, b = fi-i, fj-j
    v = ((1-a)*(1-b)*tab[i, j]+a*(1-b)*tab[i+1, j]+(1-a)*b*tab[i, j+1]+a*b*tab[i+1, j+1])
    return np.exp(v)

"""Vectorized helium EOS for the collapse code, tested against eos.py (test_vec.py).

The composition dict carries xa, x2, xp, xm, xe, y1 and y2 (He+ and He++
per H nucleus), and from composition() also y0, neutral He per H. Kinetic shells carry no y1, y2 and are read as helium
neutral. Unlike M17's vec.py, xe is the stored electron abundance, including
helium's electrons; every function here reads it from the dict.

Equilibrium composition: for a trial ln xe the H fractions follow from
M17's closure solved as a quadratic in the atomic fraction, and the helium
fractions from the two Saha ratios, all in logarithms so that no term
overflows or underflows at any (n, T) of the tables. The charge-balance
residual ln(xp + y1 + 2 y2) - ln(xe + xm) falls strictly with ln xe, so a
bracketed Newton iteration finds its unique root. The bracket starts at
M17's own electron abundance (helium only adds electrons) and ends at that
value plus 2 He/H.
"""
from math import log

import numpy as np

from experiments.m14 import thermo as m14
from experiments.m17 import vec as v17
from experiments.m19 import eos

KB = eos.KB
HE = eos.HE_PER_H
MASS_PER_H = eos.MASS_PER_H
E_DISS = eos.E_DISS
LN_HE = log(HE)
LN2 = log(2.)


def saha_helium(T):
    ln_nq = 1.5*np.log(2*np.pi*eos.M_E*KB*T/eos.PLANCK**2)
    return log(4.)+ln_nq-eos.CHI_HE1/(KB*T), ln_nq-eos.CHI_HE2/(KB*T)


def _lse(*terms):
    top = np.maximum.reduce([np.asarray(t, dtype=float) for t in terms])
    top = np.where(np.isfinite(top), top, 0.)
    return top+np.log(sum(np.exp(t-top) for t in terms))


class _Logs:
    """Per-state logarithmic constants of the closure."""

    def __init__(self, n, T):
        self.lnn = np.log(n)
        self.lnq = self.lnn+v17.ln_equilibrium_constant(T)
        lsh, lsm = v17.saha(T)
        self.lns = lsh-self.lnn
        self.lnm = lsm+self.lnn
        l1, l2 = saha_helium(T)
        self.l1 = l1-self.lnn
        self.l2 = l2-self.lnn

    def fractions(self, le):
        """ln of xa, x2, xp, xm, y1, y2 at ln xe = le."""
        t = self.lns-le                      # ln(s / xe)
        w = self.lnm+le                      # ln(m xe)
        lnB = _lse(np.zeros_like(t), t, w)
        z = LN2+log(4.)+self.lnq-2*lnB       # ln(8 q / B^2)
        lna = LN2-lnB-np.logaddexp(0., .5*np.logaddexp(0., z))
        L1 = self.l1-le
        L2 = L1+self.l2-le
        norm = _lse(np.zeros_like(L1), L1, L2)
        return lna, self.lnq+2*lna, lna+t, lna+w, LN_HE+L1-norm, LN_HE+L2-norm, LN_HE-norm

    def residual(self, le):
        lna, ln2, lnp, lnm, ly1, ly2, _ = self.fractions(le)
        return _lse(lnp, ly1, LN2+ly2)-np.logaddexp(le, lnm)


def composition(n, T, *, helium=True, y0=None, tol=1e-13):
    """Equilibrium composition with helium Saha and the solved ln xe.

    With helium False this is M17's vec.composition with y1 = y2 = 0 and its
    own solved variable (ln a) returned unchanged.
    """
    n = np.asarray(n, dtype=float)
    T = np.asarray(T, dtype=float)
    if not helium:
        c, y = v17.composition(n, T, y0=y0)
        return dict(c, y1=np.zeros_like(n), y2=np.zeros_like(n), y0=np.full_like(n, HE)), y
    L = _Logs(n, T)
    c17, ya = v17.composition(n, T)
    # M17's ln xe, in logs so that it never underflows: xe^2 (1 + a m) = a s.
    le17 = .5*(ya+L.lns-np.logaddexp(0., ya+L.lnm))
    lo = le17.copy()
    hi = np.logaddexp(le17, log(2*HE))
    f_lo = L.residual(lo)
    for i in range(60):   # rounding at the lower end only
        bad = f_lo < 0
        if not bad.any():
            break
        lo = np.where(bad, lo-1e-12*(1+np.abs(lo))*2.**i, lo)
        f_lo = L.residual(lo)
    le = lo.copy() if y0 is None else np.clip(np.asarray(y0, dtype=float), lo, hi)
    h = 1e-7
    for _ in range(200):
        f = L.residual(le)
        df = (L.residual(le+h)-f)/h
        lo = np.where(f > 0, le, lo)
        hi = np.where(f < 0, le, hi)
        with np.errstate(divide="ignore", invalid="ignore"):
            new = le-f/df
        bad = ~((new >= lo) & (new <= hi)) | ~np.isfinite(new)
        new = np.where(bad, .5*(lo+hi), new)
        done = (np.abs(new-le) <= tol*(1+np.abs(le))) | (hi-lo <= tol*(1+np.abs(le))) | (f == 0)
        le = new
        if done.all():
            break
    else:
        raise ArithmeticError("helium composition did not converge")
    lna, lnx2, lnp, lnm, ly1, ly2, ly0 = L.fractions(le)
    a, x2, xp, xm = np.exp(lna), np.exp(lnx2), np.exp(lnp), np.exp(lnm)
    x2 = np.where(x2 > .25, .5*(1-a-xp-xm), x2)
    return dict(xa=a, x2=x2, xp=xp, xm=xm, xe=np.exp(le), y1=np.exp(ly1), y2=np.exp(ly2), y0=np.exp(ly0)), le


def _y(c):
    y1 = c.get("y1")
    y2 = c.get("y2")
    z = np.zeros_like(np.asarray(c["x2"], dtype=float))
    return (z if y1 is None else y1), (z if y2 is None else y2)


# --- energy -----------------------------------------------------------------
def particles(c):
    return c["xa"]+c["x2"]+c["xp"]+c["xm"]+c["xe"]+HE


def thermal_per_H(T, c):
    _, mean, _ = v17.partition(T)
    return KB*(1.5*particles(c)*T+c["x2"]*mean)


def chemical_per_H(c):
    y1, y2 = _y(c)
    return (-c["x2"]*E_DISS+c["xp"]*eos.CHI_H-c["xm"]*eos.CHI_HM
            +y1*eos.CHI_HE1+y2*(eos.CHI_HE1+eos.CHI_HE2))


def energy_per_gram(T, c):
    return (thermal_per_H(T, c)+chemical_per_H(c))/MASS_PER_H


def cv_per_gram(T, c):
    _, _, cv = v17.partition(T)
    return KB*(1.5*particles(c)+c["x2"]*cv)/MASS_PER_H


def gamma_frozen(T, c):
    return 1+particles(c)*KB/(cv_per_gram(T, c)*MASS_PER_H)


def pressure(rho, T, c):
    return particles(c)*rho/MASS_PER_H*KB*T


def temperature_frozen(u, c, T0, tol=1e-13):
    """Invert energy_per_gram at fixed composition (M17's bracketed Newton, helium's energy included)."""
    target = u*MASS_PER_H-chemical_per_H(c)
    T = np.asarray(T0, dtype=float).copy()
    lo = np.full(T.shape, 1.)
    hi = np.full(T.shape, 1e7)
    N = particles(c)
    x2 = c["x2"]
    for _ in range(100):
        mean, slope = v17.mean_and_slope(T)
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


def temperature_equilibrium(u, n, T0, y0=None, *, helium=True, tol=1e-12):
    """Solve energy_per_gram(T, composition(n, T)) = u for T; returns (T, c, y), y the solved variable."""
    T = np.asarray(T0, dtype=float).copy()
    lo = np.full(T.shape, log(2.))
    hi = np.full(T.shape, log(1e7))
    x = np.log(T)
    y = y0
    h = 1e-7
    for _ in range(100):
        c, y = composition(n, np.exp(x), helium=helium, y0=y)
        f = energy_per_gram(np.exp(x), c)-u
        c1, _ = composition(n, np.exp(x+h), helium=helium, y0=y)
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
            c, y = composition(n, np.exp(x), helium=helium, y0=y)
            return np.exp(x), c, y
    raise ArithmeticError("equilibrium temperature inversion did not converge")


def cv_equilibrium(n, T, c, y, *, helium=True, h=1e-5):
    """du/dT per gram along equilibrium composition at fixed density (latent heats included)."""
    c1, _ = composition(n, T*(1+h), helium=helium, y0=y)
    return (energy_per_gram(T*(1+h), c1)-energy_per_gram(T, c))/(T*h)


def electron_degeneracy(n, T, c):
    lam3 = (2*np.pi*eos.M_E*KB*T/eos.PLANCK**2)**-1.5
    return c["xe"]*n*lam3/2


def electron_coupling(n, T, c):
    ne = np.maximum(c["xe"]*n, 1e-300)
    a = (3/(4*np.pi*ne))**(1/3)
    return eos.E_CHARGE**2/(a*KB*T)


def ideal_gas_limited(n, T, c):
    """Plan model_limited (a)-(c), vectorized."""
    return (T > eos.T_MAX) | (electron_degeneracy(n, T, c) >= 1) | (electron_coupling(n, T, c) >= 1)


relaxation_per_log_density = v17.relaxation_per_log_density
m12_coefficients = v17.m12_coefficients
three_body_rates = v17.three_body_rates
m14_partition = m14.partition

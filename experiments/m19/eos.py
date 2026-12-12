"""Scalar equation of state of primordial gas with helium ionization (plan.json physics).

Species per H nucleus: H2 molecules x2, H+ xp, H- xm, atomic H xa, He+ y1,
He++ y2, neutral He y0 = 0.083 - y1 - y2 (returned by composition() from the
Saha weights themselves, so that it keeps full precision when tiny), and electrons
xe = xp - xm + y1 + 2 y2. M17's eos.py keeps helium neutral and derives
xe = xp - xm; this module carries xe explicitly and adds helium's two
ionization stages, each by Saha equilibrium with M17's conventions
(statistical weights He 1, He+ 2, He++ 1, e- 2). Energies are relative to
neutral atoms at rest, so He+ carries chi_1 and He++ chi_1 + chi_2, counted
once inside the internal energy, as M17 counts H ionization and H2 binding.

This scalar module is the reference: vec.py is tested against it, and the
equilibrium solve here (brentq on the charge balance) is written separately
from vec.py's log-space Newton solve.
"""
from math import exp, log, pi, sqrt

from scipy.constants import electron_volt
from scipy.optimize import brentq

from experiments.m14 import thermo as m14
from experiments.m17 import eos as m17

KB = m17.KB
M_H = m17.M_H
M_E = m17.M_E
PLANCK = m17.PLANCK
HE_PER_H = m17.HE_PER_H
MASS_PER_H = m17.MASS_PER_H
E_DISS = m17.E_DISS
CHI_H = m17.CHI_H
CHI_HM = m17.CHI_HM
CHI_HE1 = 24.587389*electron_volt*1e7   # plan: He I -> He II
CHI_HE2 = 54.417763*electron_volt*1e7   # plan: He II -> He III
E_CHARGE = 4.80320471e-10               # statcoulomb (CODATA e x c / 10)
T_MAX = 1e6                             # plan model_limited (a)

rho_of = m17.rho_of
n_of = m17.n_of


def ln_quantum_density(mass, T):
    return 1.5*log(2*pi*mass*KB*T/PLANCK**2)


def saha_helium(T):
    """(ln S1, ln S2): n(He+) n_e / n(He) = S1 and n(He++) n_e / n(He+) = S2."""
    ln_nq = ln_quantum_density(M_E, T)
    return log(4.)+ln_nq-CHI_HE1/(KB*T), ln_nq-CHI_HE2/(KB*T)


def _hydrogen_at(n_H, T, xe, K=m14.equilibrium_constant):
    """H fractions for a given electron abundance: atomic a from
    a (1 + s/xe + m xe) + 2 q a^2 = 1, then xp = a s / xe, xm = a m xe, x2 = q a^2."""
    q = n_H*K(T)
    ln_sh, ln_sm = m17.saha_constants(T)
    s_over = exp(min(ln_sh-log(n_H)-log(xe), 700.))   # s / xe
    m_xe = exp(min(ln_sm+log(n_H)+log(xe), 700.))     # m xe
    B = 1+s_over+m_xe
    a = 2/(B+sqrt(B*B+8*q))
    return a, q*a*a, a*s_over, a*m_xe


def _helium_at(n_H, T, xe):
    l1, l2 = saha_helium(T)
    L1 = l1-log(n_H*xe)
    L2 = L1+l2-log(n_H*xe)
    top = max(0., L1, L2)
    w0, w1, w2 = exp(-top), exp(L1-top), exp(L2-top)
    tot = w0+w1+w2
    return HE_PER_H*w1/tot, HE_PER_H*w2/tot, HE_PER_H*w0/tot


def composition(n_H, T, *, helium=True, K=m14.equilibrium_constant):
    """Equilibrium abundances per H nucleus: M17's closure plus helium Saha.

    The charge balance xe = xp - xm + y1 + 2 y2 is strictly monotone in xe
    (plan physics.helium_ionization.solve), so brentq in ln xe finds its
    unique root. With helium False this is M17's eos.composition, with y1 =
    y2 = 0. K is the H2 equilibrium constant, M14's by default; test_vec.py
    passes the tabulated one that vec.py uses, so that the two solves are
    compared at the same constants.
    """
    c17 = m17.composition(n_H, T)
    if not helium:
        return dict(c17, y1=0., y2=0., y0=HE_PER_H)

    def f(ln_xe):
        xe = exp(ln_xe)
        _, _, xp, xm = _hydrogen_at(n_H, T, xe, K)
        y1, y2, _ = _helium_at(n_H, T, xe)
        return log(xp+y1+2*y2)-log(xe+xm)

    # Root at or above M17's xe (helium only adds electrons) and below
    # xe17 + 2 He/H (see the plan's monotonicity argument and the README).
    xe17 = c17["xe"]
    if xe17 <= 0:   # M17's electrons underflow: far colder than any helium ionization
        return dict(c17, y1=0., y2=0., y0=HE_PER_H)
    lo = log(xe17)
    hi = log(xe17+2*HE_PER_H)
    step = 1e-12*(1+abs(lo))
    while f(lo) < 0:   # guard against rounding at the lower end
        lo -= step
        step *= 2
    # Fully ionized gas puts the root at hi itself, where rounding can leave f(hi) >= 0.
    ln_xe = hi if f(hi) >= 0 else brentq(f, lo, hi, xtol=1e-15, rtol=1e-15, maxiter=500)
    xe = exp(ln_xe)
    a, x2, xp, xm = _hydrogen_at(n_H, T, xe, K)
    if x2 > .25:   # M17's molecular-side closure
        x2 = .5*(1-a-xp-xm)
    y1, y2, y0 = _helium_at(n_H, T, xe)
    return dict(xa=a, x2=x2, xp=xp, xm=xm, xe=xe, y1=y1, y2=y2, y0=y0)


def _get(c):
    y1, y2 = c.get("y1", 0.), c.get("y2", 0.)
    xe = c.get("xe", c["xp"]-c["xm"]+y1+2*y2)
    xa = c.get("xa", 1-2*c["x2"]-c["xp"]-c["xm"])
    return xa, c["x2"], c["xp"], c["xm"], xe, y1, y2


def particles_per_H(c):
    xa, x2, xp, xm, xe, _, _ = _get(c)
    return xa+x2+xp+xm+xe+HE_PER_H


def pressure(n_H, T, c):
    return particles_per_H(c)*n_H*KB*T


def thermal_energy_per_H(T, c):
    _, mean, _ = m14.partition(T)
    return KB*(1.5*particles_per_H(c)*T+_get(c)[1]*mean)


def chemical_energy_per_H(c):
    _, x2, xp, xm, _, y1, y2 = _get(c)
    return -x2*E_DISS+xp*CHI_H-xm*CHI_HM+y1*CHI_HE1+y2*(CHI_HE1+CHI_HE2)


def energy_per_gram(T, c):
    return (thermal_energy_per_H(T, c)+chemical_energy_per_H(c))/MASS_PER_H


def equilibrium_energy_per_gram(n_H, T, *, helium=True):
    return energy_per_gram(T, composition(n_H, T, helium=helium))


def temperature_from_energy(e_per_gram, c, lo=2., hi=1e7):
    target = e_per_gram*MASS_PER_H-chemical_energy_per_H(c)
    return brentq(lambda T: thermal_energy_per_H(T, c)-target, lo, hi, xtol=1e-12, rtol=1e-13)


# Entropy: each species i with n_i = x_i n_H contributes x_i (ln(g_i nQ_i / n_i) + 5/2);
# H2 adds its levels, as M17's eos.entropy_per_gram_over_R.
_SPECIES = dict(xa=(M_H, 4.), xp=(M_H, 2.), xm=(M_H, 2.), xe=(M_E, 2.),
                he0=(4*M_H, 1.), he1=(4*M_H, 2.), he2=(4*M_H, 1.))


def entropy_per_gram_over_R(n_H, T, c):
    """Specific entropy s / (k_B / m_H) per gram with helium's three stages (M17's zero point)."""
    xa, x2, xp, xm, xe, y1, y2 = _get(c)
    x = dict(xa=xa, xp=xp, xm=xm, xe=xe, he0=c.get("y0", HE_PER_H-y1-y2), he1=y1, he2=y2)
    s = 0.
    for name, (mass, g) in _SPECIES.items():
        if x[name] > 0:
            s += x[name]*(log(g)+ln_quantum_density(mass, T)-log(x[name]*n_H)+2.5)
    if x2 > 0:
        Q, mean, _ = m14.partition(T)
        s += x2*(log(Q)+ln_quantum_density(2*M_H, T)-log(x2*n_H)+2.5+mean/T)
    return s*M_H/MASS_PER_H


def electron_degeneracy(n_H, T, c):
    """n_e lambda_e^3 / 2 (plan model_limited (b))."""
    lam3 = exp(-ln_quantum_density(M_E, T))
    return _get(c)[4]*n_H*lam3/2


def electron_coupling(n_H, T, c):
    """Gamma_e = e^2 / (a_e k T), a_e = (3 / (4 pi n_e))^(1/3) (plan model_limited (c))."""
    ne = _get(c)[4]*n_H
    if ne <= 0:
        return 0.
    a = (3/(4*pi*ne))**(1/3)
    return E_CHARGE**2/(a*KB*T)


def ideal_gas_limited(n_H, T, c):
    """Plan model_limited (a)-(c): hotter than the tables, or degenerate or strongly coupled electrons."""
    return T > T_MAX or electron_degeneracy(n_H, T, c) >= 1 or electron_coupling(n_H, T, c) >= 1

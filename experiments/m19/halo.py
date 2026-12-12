"""Static host-halo potentials for M19 (plan.json physics.host_halo).

NFW:     rho = rho_s / (x (1 + x)^2),            x = r / r_s, r_s = r_200 / c
Burkert: rho = rho_0 / ((1 + x)(1 + x^2)),        x = r / r_0, r_0 = r_200 / c

Both are normalized by M(< r_200) = M_200, with r_200 the radius inside which
the mean density is 200 times the critical density at redshift z on M13's
clock (experiments/m13/clock.py H(z)); neither is truncated.

The collapse code needs the potential relative to the centre,
psi(r) = Phi(r) - Phi(0), not Phi itself: at seed scales (r ~ 1e-9 r_s) the
change of Phi across a step is far below Phi's rounding, so forces and the
energy ledger use psi, which is evaluated by its Taylor series near the
centre and by the closed form elsewhere. Dropping the constant Phi(0) shifts
the ledger's halo term by Phi(0) x (moving mass), a constant.

Code checks are in test_halo.py; they are not physical evidence.
"""
from dataclasses import dataclass
from math import atan, log, log1p, pi

import numpy as np

from experiments.m13.clock import MPC_METERS, CosmicClock
from experiments.m17 import collapse as cl

G = cl.G
MSUN = cl.MSUN
PC = cl.PC
SERIES_X = .05      # below this x the series are used (40 terms: x^40 ~ 1e-52)
_TERMS = 40


def _coefficients():
    """Power-series coefficients (index = power of x) of the profile functions."""
    n = _TERMS+2
    mu, g, f, b = (np.zeros(n) for _ in range(4))
    for k in range(1, n):
        s = (-1)**(k+1)
        g[k] = s/(k+1)                    # NFW g(x) = 1 - ln(1 + x) / x
        if k >= 2:
            mu[k] = -s*(k-1)/k            # NFW mu(x) = ln(1 + x) - x / (1 + x)
        f[k] = 2*s/k                      # Burkert f(x) = 2 ln(1 + x) + ln(1 + x^2) - 2 atan(x)
        if k % 2 == 0:
            j = k//2
            f[k] += (-1)**(j+1)/j
            b[k] = 2*(-1)**(j+1)/j        # b(x) = 2 ln(1 + x^2) - f(x) - f(x) / x
        else:
            f[k] -= 2*(-1)**((k-1)//2)/k
    b -= f
    b[:-1] -= f[1:]
    return mu, g, f, b


_MU, _G, _F, _B = _coefficients()


def _series(coef, x):
    out = np.zeros_like(x)
    for a in coef[::-1]:
        out = out*x+a
    return out


def _branch(x, series, closed):
    x = np.asarray(x, dtype=float)
    small = x < SERIES_X
    out = np.empty_like(x)
    out[small] = _series(series, x[small])
    if (~small).any():
        out[~small] = closed(x[~small])
    return out


def nfw_mu(x):
    return _branch(x, _MU, lambda y: np.log1p(y)-y/(1+y))


def nfw_g(x):
    return _branch(x, _G, lambda y: 1-np.log1p(y)/y)


def burkert_f(x):
    return _branch(x, _F, lambda y: 2*np.log1p(y)+np.log1p(y*y)-2*np.arctan(y))


def burkert_b(x):
    def closed(y):
        f = 2*np.log1p(y)+np.log1p(y*y)-2*np.arctan(y)
        return 2*np.log1p(y*y)-f-f/y
    return _branch(x, _B, closed)


def critical_density(z, clock=CosmicClock()):
    """3 H(z)^2 / (8 pi G) in g cm^-3, H from M13's clock."""
    H = clock.H_km_s_mpc(z)*1e5/(MPC_METERS*100)
    return 3*H*H/(8*pi*G)


@dataclass(frozen=True)
class Halo:
    """A static halo: profile "nfw" or "burkert", M_200 (g), r_200 (cm), concentration c."""
    profile: str
    m200: float
    r200: float
    concentration: float

    def __post_init__(self):
        if self.profile not in ("nfw", "burkert"):
            raise ValueError(self.profile)

    @classmethod
    def at_redshift(cls, profile, m200_msun, concentration, z, clock=CosmicClock()):
        m200 = m200_msun*MSUN
        r200 = (m200/(4*pi/3*200*critical_density(z, clock)))**(1/3)
        return cls(profile, m200, r200, concentration)

    @property
    def r_scale(self):
        return self.r200/self.concentration

    @property
    def rho_scale(self):
        """rho_s (NFW) or rho_0 (Burkert)."""
        c, rs = self.concentration, self.r_scale
        if self.profile == "nfw":
            return self.m200/(4*pi*rs**3*float(nfw_mu(np.array([c]))[0]))
        return self.m200/(pi*rs**3*float(burkert_f(np.array([c]))[0]))

    def density(self, r):
        x = np.asarray(r, dtype=float)/self.r_scale
        if self.profile == "nfw":
            return self.rho_scale/(x*(1+x)**2)
        return self.rho_scale/((1+x)*(1+x*x))

    def mass(self, r):
        """M(< r) in g."""
        x = np.asarray(r, dtype=float)/self.r_scale
        rs3 = self.rho_scale*self.r_scale**3
        if self.profile == "nfw":
            return 4*pi*rs3*nfw_mu(x)
        return pi*rs3*burkert_f(x)

    def gravity(self, r):
        """-dPhi/dr toward the centre, as a positive number: G M(< r) / r^2."""
        r = np.asarray(r, dtype=float)
        return G*self.mass(r)/(r*r)

    def psi(self, r):
        """Phi(r) - Phi(0), stable at small r."""
        x = np.asarray(r, dtype=float)/self.r_scale
        a = G*self.rho_scale*self.r_scale**2
        if self.profile == "nfw":
            return 4*pi*a*nfw_g(x)
        return pi*a*burkert_b(x)

    def phi0(self):
        """Phi(0)."""
        a = G*self.rho_scale*self.r_scale**2
        return -4*pi*a if self.profile == "nfw" else -pi*pi*a

    def phi(self, r):
        """Closed-form Phi(r) (for tests; the collapse code uses psi)."""
        x = float(r)/self.r_scale
        a = G*self.rho_scale*self.r_scale**2
        if self.profile == "nfw":
            return -4*pi*a*log1p(x)/x
        f = 2*log1p(x)+log1p(x*x)-2*atan(x)
        return -pi*a*(f/x+pi+2*log1p(x)-log1p(x*x)-2*atan(x))

    def acceleration(self, r0, r1, coincide=1e-6):
        """Edge acceleration over a step from r0 to r1: -(psi(r1) - psi(r0)) / (r1 - r0),
        so that its work is the change of psi exactly; -G M / r^2 at the midpoint where
        the two positions coincide to `coincide` of r (plan force_and_energy)."""
        r0 = np.asarray(r0, dtype=float)
        r1 = np.asarray(r1, dtype=float)
        rm = .5*(r0+r1)
        d = r1-r0
        near = np.abs(d) <= coincide*rm
        out = -self.gravity(rm)
        far = ~near
        if far.any():
            out[far] = -(self.psi(r1[far])-self.psi(r0[far]))/d[far]
        return out

    def to_dict(self):
        return dict(profile=self.profile, m200=self.m200, r200=self.r200, concentration=self.concentration)


def pilot(profile="nfw"):
    """The plan's pilot halo: M_200 = 1e6 Msun, c = 2, at the pilot cloud's redshift."""
    return Halo.at_redshift(profile, 1e6, 2., 23.794245570062)

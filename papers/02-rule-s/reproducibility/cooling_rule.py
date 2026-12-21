"""Paper II draft. A parcel ledger and a conditional transfer, not a collapse solver.

Use proper n_H in cm^-3, T in K, x_H2 in molecules per H nucleus.
Rates and dt use the same time unit. Supply signed thermal integrals from
the thermal solver. This module never assigns a binding time or a stellar lag.
"""
from dataclasses import dataclass
from math import exp, expm1, isfinite


def _nonnegative(*values):
    if not all(isfinite(v) and v >= 0 for v in values):
        raise ValueError("expected finite nonnegative inputs")


@dataclass(frozen=True)
class Parcel:
    n0: float
    T0: float
    f0: float
    survival: float = 1.0
    formed: float = 0.0
    heat: float = 0.0
    loss: float = 0.0

    def __post_init__(self):
        _nonnegative(self.n0, self.T0, self.f0, self.survival, self.formed)
        if not (self.n0 and self.T0 and self.survival <= 1 and self.f0 <= 0.5
                and self.f <= 0.5 and isfinite(self.heat) and isfinite(self.loss)):
            raise ValueError("invalid parcel")

    @property
    def f(self):
        return self.survival * self.f0 + self.formed

    def step(self, dt, production, destruction, heat_K, loss_K):
        """Exact for constant b*x and d over dt. heat_K and loss_K are
        increments of integral w Q dt (including jumps) and integral w f L dt.
        Keep w referenced to n0 throughout. Split steps at discontinuities.
        """
        _nonnegative(dt, production, destruction)
        tau = destruction * dt
        g = exp(-tau)
        new = production * dt * (-expm1(-tau) / tau if tau else 1.0)
        return Parcel(self.n0, self.T0, self.f0, self.survival * g,
                      self.formed * g + new, self.heat + heat_K, self.loss + loss_K)

    def state(self, n):
        """Return (T, f, instantaneous cold cut). Resolve crossings externally."""
        _nonnegative(n)
        T = (self.T0 + self.heat - self.loss) * (n / self.n0)**(2 / 3)
        if not (isfinite(T) and T > 0):
            raise ValueError("invalid temperature or density")
        return T, self.f, n >= 100 and T <= 500 and self.f >= 1e-4


def transfer(cold_u, ready_u, end_u, rate, q):
    """Single persistent episode, continuous release times, constant exit rate.

    ready_u is imposed mechanical readiness. q is the conditional probability
    of a first birth by the horizon given survival to this release and a
    successful release test (assumed here). None means insufficient coverage.
    """
    _nonnegative(ready_u, end_u, rate, q)
    if q > 1:
        raise ValueError("invalid conversion probability")
    if cold_u is None:
        return None
    _nonnegative(cold_u)
    release = max(cold_u, ready_u)
    if release > end_u:
        return None
    return q * exp(-rate * release)

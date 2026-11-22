"""Proper-time/redshift map for the Stage-2 flat matter+radiation+Λ model.

Use omega_i = Ω_i h² and H(a) = H100 sqrt(omega_r/a⁴ + omega_m/a³ +
omega_Lambda). Radiation is photons plus a constant massless-neutrino
component. Integration begins at a=0 in this background approximation.
No density, contraction, chemistry or halo model enters the clock.
"""

from dataclasses import dataclass
from math import exp, expm1, isfinite, pi, sqrt

from scipy.constants import G, c, parsec, sigma
from scipy.integrate import quad
from scipy.optimize import brentq

MYR_SECONDS = 365.25*86400*1e6
MPC_METERS = 1e6*parsec
H100_S = 100e3/MPC_METERS
H100_INV_MYR = 1/(H100_S*MYR_SECONDS)
STAGE2_H0 = 67.4
STAGE2_OMEGA_M_H2 = .1424
STAGE2_TCMB = 2.7255
STAGE2_NEFF = 3.044


def radiation_omega_h2(Tcmb=STAGE2_TCMB, neff=STAGE2_NEFF):
    """Present photon + massless-neutrino physical density parameter."""
    if not (isfinite(Tcmb) and Tcmb > 0 and isfinite(neff) and neff >= 0):
        raise ValueError("require positive CMB temperature and nonnegative N_eff")
    rho_gamma = 4*sigma*Tcmb**4/c**3
    rho_crit_h2 = 3*H100_S**2/(8*pi*G)
    return rho_gamma/rho_crit_h2 * (1 + neff * (7/8)*(4/11)**(4/3))


STAGE2_OMEGA_R_H2 = radiation_omega_h2()


@dataclass(frozen=True)
class CosmicClock:
    H0_km_s_mpc: float = STAGE2_H0
    omega_m_h2: float = STAGE2_OMEGA_M_H2
    omega_r_h2: float = STAGE2_OMEGA_R_H2

    def __post_init__(self):
        if not all(isfinite(x) for x in (self.H0_km_s_mpc, self.omega_m_h2, self.omega_r_h2)):
            raise ValueError("finite background parameters required")
        if (self.H0_km_s_mpc <= 0 or self.omega_m_h2 < 0 or self.omega_r_h2 < 0
                or self.omega_m_h2+self.omega_r_h2 <= 0 or self.omega_lambda_h2 < -1e-14):
            raise ValueError("clock requires expanding nonnegative flat densities")

    @property
    def omega_lambda_h2(self):
        return (self.H0_km_s_mpc/100)**2 - self.omega_m_h2 - self.omega_r_h2

    def _factor(self, a):
        return sqrt(self.omega_r_h2 + self.omega_m_h2*a + max(0., self.omega_lambda_h2)*a**4)

    @staticmethod
    def scale_factor(z):
        if not isfinite(z) or z < 0:
            raise ValueError("the research clock is limited to finite z >= 0")
        return 1/(1+z)

    def _elapsed_scale_factors(self, low, high):
        """Integrate with a scaled parameter, including early radiation era."""
        d = high-low
        if not d:
            return 0.
        def interval(u):
            a = low + d*u
            return a/self._factor(a) if a else 0.
        integral, _ = quad(interval, 0., 1., epsabs=1e-14, epsrel=2e-13)
        return H100_INV_MYR*d*integral

    def H_km_s_mpc(self, z):
        a = self.scale_factor(z)
        return 100*self._factor(a)/a**2

    def age_myr(self, z):
        """Age since the Big Bang in proper Myr, for z >= 0."""
        return self._elapsed_scale_factors(0., self.scale_factor(z))

    def elapsed_myr(self, z_initial, z_final):
        """Proper time along the expansion from z_initial down to z_final."""
        a, b = self.scale_factor(z_initial), self.scale_factor(z_final)
        if z_final > z_initial:
            raise ValueError("final redshift must be no higher than initial redshift")
        return self._elapsed_scale_factors(a, b)

    def redshift_at_age_myr(self, age):
        """Inverse proper age at positive age through today, solved in ln(a)."""
        today = self.age_myr(0.)
        if not isfinite(age) or not 0 < age <= today:
            raise ValueError("proper age must be positive and no later than today")
        if age == today:
            return 0.
        def residual(ln_a):
            return self._elapsed_scale_factors(0., exp(ln_a))/age-1
        lo = -1.
        while residual(lo) > 0.:
            lo *= 2.
        ln_a = brentq(residual, lo, 0., xtol=4e-15, rtol=1e-15)
        return expm1(-ln_a)

    def elapsed_to_redshift(self, z_initial, elapsed_myr):
        """Redshift after a nonnegative elapsed proper time from z_initial."""
        z = float(z_initial)
        initial = self.age_myr(z)
        if not isfinite(elapsed_myr) or elapsed_myr < 0.:
            raise ValueError("elapsed proper time must be nonnegative")
        if elapsed_myr == 0.:
            return z
        max_elapsed = self.elapsed_myr(z, 0.)
        if elapsed_myr == max_elapsed:
            return 0.
        if elapsed_myr > max_elapsed:
            raise ValueError("elapsed proper time runs past today")
        # age(z) and elapsed(z, 0) are separate quadratures; their sum may
        # exceed today's age by rounding even for an admissible elapsed time.
        return self.redshift_at_age_myr(min(initial+elapsed_myr, self.age_myr(0.)))

    def deadline(self, z_initial, z_deadline, *, elapsed_myr=None):
        """Annotate, but do not classify, a parcel history against a clock."""
        available = self.elapsed_myr(z_initial, z_deadline)
        result = {"z_initial": float(z_initial), "z_deadline": float(z_deadline),
                  "age_at_initial_myr": self.age_myr(z_initial),
                  "age_at_deadline_myr": self.age_myr(z_deadline),
                  "available_elapsed_myr": available}
        if elapsed_myr is not None:
            if not isfinite(elapsed_myr) or elapsed_myr < 0.:
                raise ValueError("elapsed proper time must be nonnegative")
            max_elapsed = self.elapsed_myr(z_initial, 0.)
            result.update(elapsed_endpoint_myr=float(elapsed_myr),
                          z_at_endpoint=self.elapsed_to_redshift(z_initial, elapsed_myr)
                            if elapsed_myr <= max_elapsed else None,
                          margin_to_deadline_myr=available-elapsed_myr,
                          endpoint_by_deadline=elapsed_myr <= available)
        return result


DEFAULT_CLOCK = CosmicClock()


def age_myr(z):
    return DEFAULT_CLOCK.age_myr(z)


def redshift_at_age_myr(age):
    return DEFAULT_CLOCK.redshift_at_age_myr(age)


def elapsed_myr(z_initial, z_final):
    return DEFAULT_CLOCK.elapsed_myr(z_initial, z_final)


def elapsed_to_redshift(z_initial, elapsed_myr):
    return DEFAULT_CLOCK.elapsed_to_redshift(z_initial, elapsed_myr)

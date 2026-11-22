"""Analytic checks for S01's nonqualifying seed and cold shock fixtures."""
import unittest
from math import pi, sqrt

from scipy.constants import G
from scipy.integrate import quad

from experiments.s01.structure import (MDOT_MSUN_YR, MSUN_KG, SIGMA_T_M2, X, Y, YEAR_S, m_p,
                                        assess_engine, cold_strong_shock, ideal_seed, lane_emden)


class StructureTest(unittest.TestCase):
    def test_regular_lane_emden_analytic_zeros(self):
        uniform=lane_emden(0)
        self.assertAlmostEqual(uniform["xi_surface"],sqrt(6),places=9)
        self.assertAlmostEqual(uniform["mass_coefficient"],2*sqrt(6),places=9)
        sinc=lane_emden(1)
        self.assertAlmostEqual(sinc["xi_surface"],pi,places=9)
        self.assertAlmostEqual(sinc["mass_coefficient"],pi,places=8)

    def test_virial_and_endmembers(self):
        le=lane_emden()
        self.assertLess(le["virial_relative_residual"],1e-8)
        a,b=ideal_seed(),ideal_seed(ionized=False)
        mu_ratio=b["mu_m_H"]/a["mu_m_H"]
        self.assertAlmostEqual(b["R_m"]/a["R_m"],mu_ratio,places=12)
        self.assertAlmostEqual(a["central_density_g_cm3"]/b["central_density_g_cm3"],
                               mu_ratio**3,places=12)
        self.assertFalse(a["match_qualified"] or b["match_qualified"])
        self.assertAlmostEqual(a["entropy_contrast_over_R_model"],0.)
        self.assertGreater(a["entropy_contrast_over_R_reference"],0.)

    def test_matched_fluxes_and_infall_integral(self):
        a=ideal_seed()
        b=cold_strong_shock(a)
        self.assertAlmostEqual(b["compression_ratio"],4.,places=13)
        self.assertAlmostEqual(b["t_acc_yr"],a["mass_msun"]/MDOT_MSUN_YR,places=13)
        for k in ("mass_flux_relative_error","momentum_flux_relative_error","specific_energy_relative_error"):
            self.assertLess(b[k],1e-13)
        # Independent integral with r/R as the coordinate and an infinite
        # outer steady free-fall zone, conditional on constant opacity.
        R=a["R_m"]
        M=a["mass_msun"]*MSUN_KG
        mdot=MDOT_MSUN_YR*MSUN_KG/YEAR_S
        kappa=SIGMA_T_M2*(X+Y/2)/m_p
        def integrand(x):
            r=R*x
            return kappa*mdot*R/(4*pi*r**2*sqrt(2*G*M/r))
        tau,_=quad(integrand,1.,float("inf"))
        self.assertAlmostEqual(tau/b["hypothetical_constant_electron_scattering_tau_exterior"],
                               1.,places=11)

    def test_engine_presence_is_not_benchmark_qualification(self):
        a=assess_engine()
        self.assertFalse(a["independent_evolution_qualified"])
        self.assertGreater(len(a["missing_qualification"]),3)


if __name__=="__main__":
    unittest.main()

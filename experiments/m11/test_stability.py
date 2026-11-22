import unittest
from math import pi, sqrt

import numpy as np
from scipy.integrate import quad

from stability import G, KMS_PC_TO_MYR_INV, build_report, clock, cylinder_reference, ostriker_rho, sheet_modes, sheet_omega2


class StabilityTests(unittest.TestCase):
    def test_razor_thin_recovery(self):
        sigma, cs = 100.,2.
        kfast = pi*G*sigma/cs**2
        growth = pi*G*sigma/cs*KMS_PC_TO_MYR_INV
        wavelength = 2*pi/kfast
        self.assertAlmostEqual(sheet_omega2(kfast,sigma,cs), -growth**2)
        self.assertAlmostEqual(sheet_omega2(2*kfast,sigma,cs),0.)
        self.assertAlmostEqual(sheet_omega2(kfast,sigma,cs,kappa_myr_inv=growth),0.)
        matched = sheet_modes(sigma,cs,4*wavelength,.5)
        self.assertEqual(matched["fastest_mode_n"],4)
        self.assertAlmostEqual(matched["fastest_growth_myr_inv"],growth)

    def test_finite_thickness_kernel(self):
        x = .73
        f = quad(lambda u: 0.5*(1+u)*np.exp(-(1+x)*u),0,np.inf)[0]
        k, sigma, cs = .2,100.,2.
        got = sheet_omega2(k,sigma,cs,scale_height_pc=x/k)
        self.assertAlmostEqual(got, KMS_PC_TO_MYR_INV**2*((cs*k)**2-2*pi*G*sigma*k*f))
        self.assertGreater(got,sheet_omega2(k,sigma,cs))

    def test_period_and_rotation(self):
        thin, short, rotating, thick = (build_report()["sheet"][name] for name in
                                        ("thin","too_short","kappa_0p75","scale_height_2pc"))
        self.assertEqual(thin["fastest_wavelength_pc"],20.)
        self.assertEqual(short["growing_periodic_modes"],0)
        self.assertEqual(rotating["growing_periodic_modes"],0)
        self.assertGreater(thick["fastest_wavelength_pc"], thin["fastest_wavelength_pc"])
        self.assertNotEqual(thin["clock_status"],thick["clock_status"])

    def test_ostriker_line_mass(self):
        rho, cs = 10.,2.
        mu = quad(lambda r: 2*pi*r*ostriker_rho(r,rho,cs),0,np.inf)[0]
        self.assertAlmostEqual(mu,2*cs**2/G)
        refs = build_report()["cylinder"]
        self.assertIsNone(refs["supercritical"]["upper_bound_e_folds_at_infinite_peak"])
        self.assertIsNone(refs["subcritical"]["growing_periodic_wavelengths_approx"])
        self.assertEqual(refs["critical_short"]["growing_periodic_wavelengths_approx"],0)
        self.assertEqual(refs["critical"]["growing_periodic_wavelengths_approx"],3)
        self.assertIsNone(refs["critical"]["fastest_growth_myr_inv"])
        self.assertEqual(refs["critical_long_residence"]["clock_status"],
                         "not_ruled_out_by_ideal_peak_bound")

    def test_clock_validation(self):
        self.assertAlmostEqual(clock(2.,3.,.01)["e_folds_available"],6.)
        self.assertIsNone(clock(0.,3.,.01)["linear_extrapolation_to_unit_myr"])
        with self.assertRaises(ValueError):
            clock(2.,3.,1.)
        with self.assertRaises(ValueError):
            cylinder_reference(1.,10.,-2.,100.,.5)


if __name__ == "__main__":
    unittest.main()

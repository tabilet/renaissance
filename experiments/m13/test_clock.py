"""Independent limiting solutions and inverse tests for the M13 clock."""

import math
import unittest

from experiments.m13.clock import (CosmicClock, DEFAULT_CLOCK, H100_INV_MYR,
                                   STAGE2_OMEGA_R_H2, age_myr, elapsed_myr,
                                   elapsed_to_redshift, redshift_at_age_myr)


class CosmicClockTests(unittest.TestCase):
    def test_radiation_and_matter_limits_analytic(self):
        h = .674
        for z in (0., 9., 1000.):
            a = 1/(1+z)
            matter = CosmicClock(100*h,h*h,0.)
            radiation = CosmicClock(100*h,0.,h*h)
            self.assertAlmostEqual(matter.age_myr(z)/(2*H100_INV_MYR*a**1.5/(3*h)),1.,places=12)
            self.assertAlmostEqual(radiation.age_myr(z)/(H100_INV_MYR*a*a/(2*h)),1.,places=12)

    def test_reference_study_ages_and_inverse(self):
        self.assertAlmostEqual(STAGE2_OMEGA_R_H2,4.18258e-5,places=10)
        for z,t in ((1100,.36605257),(30,98.8788876),(20,178.0013214),(10,471.2352313),(0,13809.637373)):
            self.assertAlmostEqual(age_myr(z),t,places=5)
            self.assertAlmostEqual(redshift_at_age_myr(age_myr(z)),z,places=10)

    def test_elapsed_and_deadline(self):
        available = elapsed_myr(20,15)
        self.assertAlmostEqual(available,age_myr(15)-age_myr(20),places=10)
        self.assertAlmostEqual(elapsed_to_redshift(20,available),15)
        d=DEFAULT_CLOCK.deadline(20,15,elapsed_myr=4.5)
        self.assertTrue(d["endpoint_by_deadline"])
        self.assertAlmostEqual(d["margin_to_deadline_myr"],85.65023989)
        self.assertAlmostEqual(d["z_at_endpoint"],19.6551339359)
        self.assertEqual(elapsed_to_redshift(20,elapsed_myr(20,0)),0.)

    def test_admissible_elapsed_just_below_today_does_not_overrun(self):
        # Separate quadratures put age(z)+elapsed(z,0) a few ulps past today.
        for z in (20., 30., 1000.):
            available = elapsed_myr(z,0)
            below = math.nextafter(available,0.)
            self.assertLess(abs(elapsed_to_redshift(z,below)),1e-12)
            self.assertLess(abs(DEFAULT_CLOCK.deadline(z,0.,elapsed_myr=below)["z_at_endpoint"]),1e-12)
            with self.assertRaises(ValueError):
                elapsed_to_redshift(z,math.nextafter(available,math.inf))

    def test_age_derivative_H_consistency(self):
        z=25.
        h = DEFAULT_CLOCK.H_km_s_mpc(z)/100
        # dt/dz = -1 / ((1+z) H).
        numer=(age_myr(z+.001)-age_myr(z-.001))/.002
        self.assertAlmostEqual(numer/(-H100_INV_MYR/(1+z)/h),1.,places=8)

    def test_invalid_inputs_and_not_false_deadline_success(self):
        for bad in (-1., float("nan"),float("inf")):
            with self.assertRaises(ValueError): age_myr(bad)
            with self.assertRaises(ValueError): redshift_at_age_myr(bad)
            with self.assertRaises(ValueError): elapsed_to_redshift(20,bad)
        with self.assertRaises(ValueError): elapsed_myr(15,20)
        self.assertFalse(DEFAULT_CLOCK.deadline(20,15,elapsed_myr=100)["endpoint_by_deadline"])
        self.assertIsNone(DEFAULT_CLOCK.deadline(20,15,elapsed_myr=1e6)["z_at_endpoint"])


if __name__ == "__main__":
    unittest.main()

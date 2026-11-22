import math
import unittest
from experiments.m11.aperture_limits import benchmark


class ApertureLimits(unittest.TestCase):
    def test_same_jeans_sphere_but_different_mode_availability(self):
        short,long = benchmark(.05,2.), benchmark(.05,8.)
        self.assertAlmostEqual(short["gas_mass_to_Jeans_mass_at_spherical_mean_density"],
                               long["gas_mass_to_Jeans_mass_at_spherical_mean_density"])
        self.assertLess(short["gas_mass_to_Jeans_mass_at_spherical_mean_density"],.06)
        self.assertEqual(short["allowed_unstable_mode_count"],0)
        self.assertEqual(long["allowed_unstable_mode_count"],2)
        self.assertLess(long["best_allowed_k_times_halfthickness"],.1)

    def test_fastest_can_be_an_allowed_mode(self):
        b = benchmark(.05,1/(math.pi*.05))
        self.assertEqual(b["best_allowed_mode_n"],1)
        self.assertAlmostEqual(b["best_allowed_wavelength_over_lambda_J"],
                               b["thin_sheet_infinite_fastest_wavelength_over_lambda_J"])

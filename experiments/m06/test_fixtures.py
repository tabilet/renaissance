import unittest

from fixtures import eds_ode_residuals, pancake, sightline


class EdSFixtures(unittest.TestCase):
    def test_eds_modes(self):
        for name, values in eds_ode_residuals().items():
            self.assertLess(values["continuity_residual"], 5e-8, name)
            self.assertLess(values["euler_residual"], 5e-8, name)
            if name.startswith("compensated"):
                self.assertAlmostEqual(values["weighted_total_delta"], 0)

    def test_pancake_turnarounds(self):
        for z, axial in ((20, 17/19), (3, 0), (2,-1), (5/3,-2), (1.5,-3)):
            v = pancake(z)
            self.assertAlmostEqual(v["proper_axial_over_H"], axial, places=8)
            self.assertAlmostEqual(v["proper_divergence_over_H"], axial+2, places=8)
            self.assertLess(v["peculiar_axial_over_H"], 0)
        with self.assertRaises(ValueError):
            pancake(1)

    def test_sightline(self):
        results = sightline()
        self.assertAlmostEqual(results["projected_slope"], 5/8)
        self.assertAlmostEqual(results["projected_correlation"], 5/34**0.5)
        self.assertAlmostEqual(results["projected_residual_variance"], 9/32)
        self.assertLess(results["full_volume_fft_max_error"], 1e-12)


if __name__ == "__main__":
    unittest.main()

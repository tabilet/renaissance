import unittest

from experiments.m10.continuity_control import evolve, report


class ContinuityControlTest(unittest.TestCase):
    def test_matched_trace(self):
        cases = report()["scenarios"]
        one, three = (cases[key] for key in ("single_axis_matched_trace",
                                            "additional_along_spine_contraction"))
        self.assertEqual(one["contracting_axes"],1)
        self.assertEqual(three["contracting_axes"],3)
        self.assertAlmostEqual(one["relative_density_contrast"],three["relative_density_contrast"])
        self.assertAlmostEqual(one["proper_volume_over_initial"],three["proper_volume_over_initial"])
        self.assertAlmostEqual(one["mass_over_initial"],1.)

    def test_one_axis_and_expanding_volume(self):
        case=evolve([1.5,0,0],.25)
        self.assertLess(case["proper_axes_over_initial"][0],1.)
        self.assertGreater(case["proper_volume_over_initial"],1.)
        self.assertGreater(case["relative_density_contrast"],0.)

    def test_uncompressed_expanding_background(self):
        self.assertAlmostEqual(evolve([0,0,0],.25)["relative_density_contrast"],0.)

"""Fast archive checks that do not require CAMB at test time."""
from pathlib import Path
import unittest

import numpy as np

from experiments.m07.check_baseline import checks
from experiments.m07.run_baseline import EXACT_Z, grid

ARCHIVE = Path(__file__).with_name("baseline.npz")


class BaselineTest(unittest.TestCase):
    def test_reproducible_grid(self):
        k, z = grid(800, 36, 144)
        self.assertEqual(k[0], .001)
        self.assertEqual(k[-1], 800)
        self.assertTrue(set(EXACT_Z) <= set(z))
        self.assertTrue((np.diff(k) > 0).all())
        self.assertTrue((np.diff(z) > 0).all())

    @unittest.skipUnless(ARCHIVE.is_file(), "generated M07 archive absent")
    def test_transfer_signs_and_continuity(self):
        with np.load(ARCHIVE) as d:
            required = ["delta_b", "delta_c", "Theta_b", "Theta_c",
                        "delta_T", "delta_xe", "delta_gamma"]
            for col in required:
                self.assertEqual(d[col].shape, (d["z"].size, d["k_mpc"].size))
                self.assertTrue(np.isfinite(d[col]).all(), msg=col)
            self.assertTrue((d["T_b"] > 0).all())
            self.assertTrue((d["x_e"] > 0).all())
            self.assertTrue((d["H_mpc"] > 0).all())
            report = checks(d)
            self.assertLess(report["newtonian_density_gauge_transform_abs_max"], 1e-8)
            self.assertLess(report["relative_velocity_identity_row_scaled_peak"], 1e-4)
            for col in ("b", "c"):
                self.assertLess(report[f"newtonian_continuity_{col}_row_scaled_peak_postdrag"], .01)
            self.assertLess(report["relative_continuity_row_scaled_peak_postdrag"], .03)

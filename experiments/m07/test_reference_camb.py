import unittest

import numpy as np

from reference_camb import compare, compare_absolute, sync_density_to_newtonian


class CAMBReferenceTests(unittest.TestCase):
    def test_density_gauge_shift(self):
        actual = sync_density_to_newtonian(np.array([1., 2.]), 4., .01, np.array([.1, 1.]))
        np.testing.assert_allclose(actual, [1.12, 2.0012])

    def test_phase_and_ratios(self):
        a = dict(k_mpc=np.array([.1, 1.]), z=np.array([20.]),
                 delta_c=np.array([[2., 4.]]), delta_b=np.array([[1., 3.]]),
                 Theta_b=np.array([[1.5, 3.8]]), Theta_c=np.array([[1.9, 3.9]]))
        b = {k: v if k in ("k_mpc", "z") else -v for k,v in a.items()}
        for metric in compare(a,b).values():
            self.assertEqual(metric["20.0"]["max_abs"], 0)
        for metric in compare_absolute(a,b).values():
            self.assertEqual(metric["20.0"], 0)
        b["k_mpc"] = np.array([.11, 1.])
        with self.assertRaises(ValueError):
            compare(a,b)

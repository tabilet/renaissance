"""Unit tests for M07 band-limited, mass-aperture moments."""

import math
from pathlib import Path
import tempfile
import unittest

import numpy as np

from experiments.m07.stats import (FIELDS, archive_summary, compare_archives, mass_radius_mpc,
                                   summarize, top_hat)


class TestMoments(unittest.TestCase):
    def test_top_hat_stable_at_origin_and_even(self):
        self.assertEqual(float(top_hat(0)), 1.0)
        self.assertAlmostEqual(float(top_hat(1e-4)), 1 - 1e-9, places=14)
        self.assertAlmostEqual(float(top_hat(math.pi)), 3 / math.pi**2, places=14)
        np.testing.assert_array_equal(top_hat([-1, -0.001]), top_hat([1, 0.001]))

    def test_total_mass_aperture_units(self):
        radius = mass_radius_mpc(1e6, 0.1424)
        self.assertAlmostEqual(radius * 1000, 18.21211, delta=0.001)
        self.assertAlmostEqual(mass_radius_mpc(1e7, 0.1424) / radius, 10**(1 / 3))

    def test_flat_primordial_log_integral_signed_and_zero_modes(self):
        k = np.geomspace(1e-6, 1e-4, 301)
        ones = np.ones_like(k)
        result = summarize(k, dict(zip(FIELDS, (2 * ones, -ones, ones, ones))),
                           omega_m_h2=0.1424, A_s=2e-9, n_s=1)
        row = result["scales"][0]
        unit_sigma = math.sqrt(2e-9 * math.log(100))
        self.assertAlmostEqual(row["sigma"]["delta_b"] / unit_sigma, 2, places=10)
        self.assertEqual(row["correlation"]["delta_b__delta_c"], -1)
        self.assertEqual(row["sigma"]["Theta_b_minus_Theta_c"], 0)
        self.assertIsNone(row["endpoint_variance_fraction"]["Theta_b_minus_Theta_c"]["high_octave"])
        self.assertAlmostEqual(row["endpoint_variance_fraction"]["delta_b"]["low_octave"],
                               math.log(2) / math.log(100), places=10)

    def test_refined_grid_resolves_nontrivial_spectrum(self):
        def fixture(n):
            k = np.geomspace(1e-3, 1000, n)
            shape = k / (1 + k / 100) ** 2
            return summarize(k, {name: shape for name in FIELDS},
                             omega_m_h2=0.1424, A_s=2e-9, n_s=.965)
        coarse = fixture(801)
        fine = fixture(3201)
        for lo, hi in zip(coarse["scales"], fine["scales"]):
            self.assertAlmostEqual(lo["sigma"]["delta_b"] / hi["sigma"]["delta_b"],
                                   1, delta=2e-6)

    def test_archive_canonical_layout_and_cut_diagnostics(self):
        k = np.geomspace(1e-4, 1e4, 401)
        z = np.array([10., 100.])
        fields = {name: np.stack((np.ones_like(k), 2 * np.ones_like(k))) for name in FIELDS}
        args = dict(omega_m_h2=0.1424, A_s=2e-9, n_s=1)
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "signed.npz"
            np.savez(source, k_mpc=k, z=z, **fields)
            report = archive_summary(source, **args)
            lo, hi = report["redshifts"]
            self.assertEqual([lo["z"], hi["z"]], [10, 100])
            self.assertAlmostEqual(hi["scales"][0]["sigma"]["delta_b"]
                                   / lo["scales"][0]["sigma"]["delta_b"], 2)
            checks = lo["quadrature_and_support"]
            self.assertEqual(checks["half_grid"]["samples"], 201)
            self.assertEqual(checks["half_grid"]["k_support_mpc"], lo["k_support_mpc"])
            self.assertGreaterEqual(checks["without_low_octave"]["k_support_mpc"][0], k[0] * 2)
            self.assertLessEqual(checks["without_high_octave"]["k_support_mpc"][1], k[-1] / 2)
            self.assertIsNone(checks["half_grid"]["scales"][0]["fractional_sigma_change"][
                "Theta_b_minus_Theta_c"])
            cut = archive_summary(source, minimum_k_mpc=1., **args)
            cut_row = cut["redshifts"][0]
            self.assertEqual(cut_row["k_support_mpc"][0], 1.)
            self.assertEqual(cut_row["without_lower_support_cut"]["scales"][0]["sigma"],
                             lo["scales"][0]["sigma"])
            self.assertGreater(
                cut["lower_support_cut"]["max_abs_fractional_sigma_change"]["delta_b"], 0)
            wrong_shape = {**fields, "delta_b": fields["delta_b"].T}
            np.savez(source, k_mpc=k, z=z, **wrong_shape)
            with self.assertRaisesRegex(ValueError, "axes"):
                archive_summary(source, **args)

    def test_two_archives_common_support_and_exact_redshifts(self):
        a = np.geomspace(1e-4, 1e3, 1001)
        b = np.geomspace(1e-3, 1e4, 1601)
        args = dict(omega_m_h2=0.1424, A_s=2e-9, n_s=1)
        with tempfile.TemporaryDirectory() as directory:
            ref = Path(directory) / "ref.npz"
            cmp = Path(directory) / "cmp.npz"
            x = {name: np.ones((2, a.size)) for name in FIELDS}
            y = {name: np.full((2, b.size), 1.05) for name in FIELDS}
            np.savez(ref, k_mpc=a, z=[10, 100], **x)
            np.savez(cmp, k_mpc=b, z=[100, 1000], **y)
            report = compare_archives(ref, cmp, minimum_k_mpc=0.13, **args)
            self.assertEqual(report["k_support_mpc"], [0.13, 1000.0])
            self.assertEqual([row["z"] for row in report["redshifts"]], [100.])
            change = report["redshifts"][0]["scales"][0]["fractional_sigma_change"]
            self.assertAlmostEqual(change["delta_b"], 0.05, delta=2e-6)
            self.assertIsNone(change["Theta_b_minus_Theta_c"])

    def test_validation(self):
        for k in ([1, 1], [2, 1], [-1, 1], [1, np.nan]):
            with self.assertRaises(ValueError):
                summarize(k, {name: [1, 1] for name in FIELDS}, omega_m_h2=0.1424,
                          A_s=2e-9, n_s=1)
        with self.assertRaises(ValueError):
            summarize([1, 2], {name: [1, 1, 1] for name in FIELDS},
                      omega_m_h2=0.1424, A_s=2e-9, n_s=1)


if __name__ == "__main__":
    unittest.main()

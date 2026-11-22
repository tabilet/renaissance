"""Deterministic FFT, sign, and identifiability checks of the M09 null."""

import json
import unittest

import numpy as np

from experiments.m09.null import (curvature_fft, grid, hydro_fields,
                                 predict_convergence, run_one, signed_transfer)


class TestDensityToFlow(unittest.TestCase):
    def test_grid_support_dc_and_all_even_nyquist_sheets(self):
        _, k2, keep = grid(8, .04)
        self.assertFalse(keep[0, 0, 0])
        self.assertFalse(keep[4, :, :].any())
        self.assertFalse(keep[:, 4, :].any())
        self.assertFalse(keep[:, :, 4].any())
        self.assertGreaterEqual(np.sqrt(k2[keep]).min(), 1.)
        self.assertLessEqual(np.sqrt(k2[keep]).max(), 800)
        self.assertTrue(np.any((k2 > 800**2) & ~keep))

    def test_plane_wave_velocity_and_proper_strain_sign_units(self):
        n, L = 9, .93
        a, H, amplitude = .05, 3700, .4
        modes, k2, keep = grid(n, L)
        phase = 2 * np.pi * np.arange(n) / n
        shape = (n, n, n)
        theta = np.broadcast_to(amplitude * np.cos(phase)[:, None, None], shape)
        expected_vx = np.broadcast_to(-a * H * amplitude * np.sin(phase)[:, None, None]
                                      * L / (2 * np.pi), shape)
        v, proper, pec = hydro_fields(np.fft.fftn(theta) * keep, modes, k2,
                                      a=a, H_kms_mpc=H)
        np.testing.assert_allclose(v[..., 0], expected_vx, atol=2e-14)
        np.testing.assert_allclose(v[..., 1:], 0., atol=2e-14)
        np.testing.assert_allclose(proper[..., 0, 0] / H, 1-theta, atol=3e-15)
        np.testing.assert_allclose(proper[..., 1, 1], H, atol=1e-12)
        np.testing.assert_allclose(proper[..., 2, 2], H, atol=1e-12)
        np.testing.assert_allclose(pec[..., 0, 1], 0., atol=1e-12)

    def test_density_null_is_not_interpreted_as_known_velocity(self):
        td = np.array([2., 0., 3., 0.])
        tt = np.array([-4., 1., 0., 0.])
        support = np.array([True, True, False, True])
        d = np.array([1j, 0., 3., 0.])
        out, coeff, counts = predict_convergence(d, td, tt, support)
        np.testing.assert_array_equal(out, [-2j, 0., 0., 0.])
        np.testing.assert_array_equal(coeff, [-2., 0., 0., 0.])
        self.assertEqual(counts["reconstruction_modes"], 1)
        self.assertEqual(counts["density_null_flow_nonnull_modes"], 1)
        self.assertEqual(counts["density_null_flow_null_modes"], 1)

    def test_log_interpolate_signed_and_retain_hermitian_seed(self):
        _, k2, keep = grid(7, 1.)
        k = np.sqrt(k2)
        t = signed_transfer([1., 800.], [-3., 4.], k, keep)
        np.testing.assert_allclose(t[keep], 7 * np.log(k[keep]) / np.log(800.) - 3)
        R1 = curvature_fft(k, keep, 1, seed=15, A_s=2e-9, n_s=.965)
        R2 = curvature_fft(k, keep, 1, seed=15, A_s=8e-9, n_s=.965)
        np.testing.assert_allclose(R2, 2 * R1, rtol=1e-14, atol=0.)
        self.assertLess(np.max(np.abs(np.fft.ifftn(R1).imag)), 1e-18)
        self.assertTrue(np.all(R1[~keep] == 0.))

    def test_full_volume_null_and_masking_order(self):
        archive = {"z": [10.], "k_mpc": np.array([1., 40., 800.]),
                   "H_mpc": [1/300],
                   "delta_b": [[-30., -50., -90.]], "delta_c": [[-32., -55., -150.]],
                   "Theta_b": [[-15., -37., -119.]]}
        r = run_one(archive, redshift=10., n=11, seeds=(42,))
        out = r["runs"][0]
        self.assertLess(out["full_volume"]["Theta_b_real"]["rms_over_reference"], 3e-15)
        self.assertLess(out["full_volume"]["proper_strain_km_s_mpc"]["rms_over_reference"],
                        3e-15)
        weak = out["weaker_controls"]
        self.assertLess(weak["predict_first_inside_retained_cells"]["rms_over_reference"], 3e-15)
        self.assertGreater(weak["mask_first_inside_retained_cells"]["rms_over_reference"], 1e-3)
        self.assertGreater(weak["local_scalar"]["LOS_zz_convergence"]["rms_over_reference"], .1)
        json.dumps(r, allow_nan=False)


if __name__ == "__main__":
    unittest.main()

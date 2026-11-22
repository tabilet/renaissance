from unittest import TestCase

import numpy as np

from experiments.m07.reduced import integrate


class ReducedLimitTests(TestCase):
    def test_common_dust_growing_mode(self):
        z = np.array([10., 20., 50., 100., 150., 200.])
        a = 1 / (1 + z)
        k = np.array([1.])
        d = a[:, None]
        frac = 0.16
        # Cold EdS, zero Compton coupling to very high approximation.
        ds = dict(z=z, k_mpc=k, H_mpc=(1e5 / 299792458.) * a**(-1.5),
                  T_b=np.full(len(z), 1e-12), x_e=np.full(len(z), 1e-38),
                  delta_b=d, delta_c=d, Theta_b=d, Theta_c=d, delta_T=(2/3)*d)
        result = integrate(ds, k_idx=np.array([0]), start=150, stops=[10, 100, 20],
                           omega_b=frac, omega_c=1-frac, YHe=.24)
        want = np.repeat(d[[0, 3, 1]][None, :, :], 5, axis=0)
        want[-1] *= 2/3
        np.testing.assert_allclose(result, want, rtol=1e-7)

    def test_guard_on_horizon(self):
        ds = dict(z=np.array([10., 200.]), k_mpc=np.array([1e-5]),
                  H_mpc=np.array([.01, .1]), T_b=[3, 500], x_e=[1e-4, 2e-4])
        with self.assertRaisesRegex(ValueError, "horizon"):
            integrate(ds, k_idx=np.array([0]), start=200, stops=[10],
                      omega_b=.02, omega_c=.12, YHe=.24)

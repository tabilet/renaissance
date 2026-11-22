"""Unit and matched-branch fixtures for M09 pressure diagnostics."""
import json
from pathlib import Path
import unittest

import numpy as np
from scipy.constants import Boltzmann, c, m_p

from experiments.m08.gravity import Model
from experiments.m09.pressure import PressureFree, fit_effective_suppression, jeans

BASELINE = Path(__file__).resolve().parent.parent / "m07" / "baseline.npz"


class PressureTest(unittest.TestCase):
    def test_jeans_comoving_to_proper_and_scaling(self):
        control = jeans(100., 20., .1424, .245)
        hotter = jeans(400., 20., .1424, .245)
        self.assertAlmostEqual(control["lambda_J_proper_pc"] / control["lambda_J_ckpc"], 1e3/21)
        self.assertAlmostEqual(control["k_J_mpc"]*control["lambda_J_ckpc"], 2e3*np.pi)
        self.assertAlmostEqual(hotter["k_J_mpc"]/control["k_J_mpc"], .5)

    def test_lsq_fit_of_known_pressure_response(self):
        k = np.geomspace(1., 800., 116)
        a = 2e-6
        fits = fit_effective_suppression(k, 1.-a*k**2)
        self.assertAlmostEqual(fits[0]["coefficient_mpc2"], a, places=16)
        self.assertAlmostEqual(fits[1]["k_pressure_since_match_mpc"], 1./np.sqrt(a), places=8)
        zero = fit_effective_suppression(k, np.ones_like(k))
        self.assertIsNone(zero[0]["k_pressure_since_match_mpc"])

    @unittest.skipUnless(BASELINE.is_file(), "M07 baseline absent")
    def test_removing_pressure_changes_only_baryon_convergence_derivative(self):
        p = json.loads(BASELINE.with_suffix(".json").read_text())["cosmology"]
        with np.load(BASELINE, allow_pickle=False) as data:
            yes, no = Model(data, p), PressureFree(data, p)
        x = -np.log1p(200.)
        i = np.flatnonzero(yes.z == 200.).item()
        y = yes.reference[:, i]
        difference = no.rhs(x, y, gravity=1., driven=True)-yes.rhs(x, y, gravity=1., driven=True)
        expected = (yes.k/(c*np.exp(x+yes.log_H(x))))**2
        expected *= Boltzmann*np.exp(yes.log_T(x))/(yes.mu*m_p)*(y[0]+y[4])
        np.testing.assert_array_equal(difference[[0, 1, 3, 4]], 0.)
        np.testing.assert_allclose(difference[2], expected, rtol=1e-9, atol=1e-10)
        off = no.integrate(200.)
        np.testing.assert_array_equal(off[:, i], y)


if __name__ == "__main__":
    unittest.main()

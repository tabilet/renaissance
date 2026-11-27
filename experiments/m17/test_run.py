"""The phase 1 driver: starting states, resume and B3 scoring. Code checks only."""
import json
import os
import tempfile
import unittest

import numpy as np

from experiments.m17 import collapse as cl, eos, run as R


class StartingState(unittest.TestCase):
    def test_runs_match_the_plan(self):
        self.assertEqual(set(R.RUNS), {"base_256", "base_512", "base_1024", "be_512", "cia_lo_512", "cia_hi_512"})
        with open("experiments/m14/envelopes.json") as fh:
            b = json.load(fh)["boundary_reported"]
        for name, profile in (("base_256", "uniform"), ("be_512", "bonnor_ebert_like")):
            model, e = R.build(name)
            N = R.RUNS[name]["N"]
            self.assertEqual(model.dm.size, N)
            self.assertAlmostEqual(np.sum(model.dm)/(b["mass_msun"]*cl.MSUN), 1., delta=1e-12)
            self.assertAlmostEqual(model.r[-1]/(b["radius_pc"]*cl.PC), 1., delta=1e-12)
            self.assertAlmostEqual(model.v[-1]/(b["radial_velocity_kms"]*1e5), 1., delta=1e-12)
            self.assertTrue(np.allclose(model.v[1:]/model.r[1:], model.v[-1]/model.r[-1], rtol=1e-12))
            self.assertAlmostEqual(model.dm[0]/(2e-5*cl.MSUN*256/N), 1., delta=1e-12)
            self.assertTrue(np.allclose(model.T, b["T_K"]))
            self.assertTrue(np.allclose(model.x2, b["x_H2"]) and np.allclose(model.xe, b["x_e"]))
            self.assertEqual(model.p_out, 0.)
            rho = model.density()
            if profile == "uniform":
                self.assertTrue(np.allclose(rho/eos.MASS_PER_H, b["n_H_cm3"], rtol=1e-9))
            else:
                self.assertGreater(rho[0]/rho[-1], 10.)   # xi_max 6.451: contrast about 14
        self.assertEqual(R.build("cia_hi_512")[0].ph.cia_rosseland_scale, 10.)
        self.assertEqual(R.build("cia_lo_512")[0].ph.cia_rosseland_scale, .1)

    def test_angular_momentum_of_rigid_rotation(self):
        _, e = R.build("base_256")
        j = R.angular_momentum(e)
        self.assertTrue(np.all(j[0.] == 0.))
        omega = 4e5/e["radius"]
        # Mass average of (2/3) Omega r^2 over the outer shell, by quadrature (uniform density).
        r = np.linspace(e["r"][-2], e["r"][-1], 20001)
        w = r**2
        expect = np.sum((2/3)*omega*r**2*w)/np.sum(w)
        self.assertAlmostEqual(j[4.][-1]/expect, 1., delta=1e-6)
        self.assertTrue(np.allclose(j[4.], 4*j[1.]))


class Resume(unittest.TestCase):
    def test_interrupted_run_resumes_bit_identically(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = os.path.join(d, "a"), os.path.join(d, "b")
            whole = R.run("base_256", a, max_steps=40, log=open(os.devnull, "w"))
            first = R.run("base_256", b, max_steps=20, log=open(os.devnull, "w"))
            self.assertEqual(first["reason"], "deadline_steps")
            again = R.run("base_256", b, resume=True, max_steps=40, log=open(os.devnull, "w"))
            self.assertEqual(again["resumes"], 1)
            za, zb = np.load(os.path.join(a, "final_state.npz")), np.load(os.path.join(b, "final_state.npz"))
            for key in ("r", "v", "u", "T", "x2", "xe", "eps"):
                self.assertTrue(np.array_equal(za[key], zb[key]), key)
            self.assertEqual(whole["energy"], again["energy"])
            self.assertEqual(whole["code"], again["code"])
            self.assertIsNone(whole["seed"])
            self.assertTrue(os.path.exists(os.path.join(a, "initial.npz")))


class Scoring(unittest.TestCase):
    @staticmethod
    def _result(name, mass, radius):
        return dict(run=name, seed=None if mass is None else dict(mass_msun=mass, radius_cm=radius))

    def test_b3_seed_terms(self):
        s = R.score([self._result("base_256", .02, 3e12), self._result("base_512", .011, 2e12),
                     self._result("base_1024", .01, 2.4e12)])
        self.assertAlmostEqual(s["mass_msun"]["relative_difference_512_1024"], .1)
        self.assertTrue(s["mass_msun"]["within_tolerance"])
        self.assertAlmostEqual(s["radius_cm"]["relative_difference_512_1024"], 1/6)
        self.assertFalse(s["seed_resolution_limited"])
        self.assertAlmostEqual(s["mass_msun"]["relative_difference_256_512"], .009/.011)
        s = R.score([self._result("base_512", .013, 2e12), self._result("base_1024", .01, 2e12)])
        self.assertFalse(s["mass_msun"]["within_tolerance"])      # 30% > 20%
        self.assertTrue(s["seed_resolution_limited"])
        s = R.score([self._result("base_512", .01, 2e12), self._result("base_1024", None, None)])
        self.assertIsNone(s["mass_msun"]["relative_difference_512_1024"])
        self.assertTrue(s["seed_resolution_limited"])             # missing counts as not converged


if __name__ == "__main__":
    unittest.main()

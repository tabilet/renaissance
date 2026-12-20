"""The H2 recomputation's code on a stand-in recombination history (CAMB is not run here): rates
against hand values of Galli & Palla 1998 Table 1, the hydrogen density, convergence by step
doubling, steady state against full integration of H- and H2+, conservation of hydrogen nuclei,
the bracketing variants, and the validation and CAMB guards. The stand-in history only exercises
the integrator; no value from it is a result."""
import math
import types
import unittest

import numpy as np

from experiments.stg04_3d.inputs import h2_history as H


def stand_in():
    z = np.expm1(np.linspace(math.log1p(1500), math.log1p(10), 400))
    xe = np.clip(2e-4 + 0.5 * (1 + np.tanh((z - 1100) / 80)), 0, 1)
    tr = 2.7255 * (1 + z)
    tg = np.where(z > 150, tr, 2.7255 * 151 * ((1 + z) / 151) ** 2)
    return H.History(z, xe, tg)


class Rates(unittest.TestCase):
    def test_hand_values(self):
        for T in (100.0, 550.0, 3000.0):
            self.assertAlmostEqual(H.k3(T) / (1.4e-18 * T ** 0.928 * math.exp(-T / 16200)), 1, 12)
            self.assertAlmostEqual(H.k4(T) / (0.11 * T ** 2.13 * math.exp(-8823 / T)), 1, 12)
            lg = math.log10(T)
            k8 = 10 ** (-19.38 - 1.523 * lg + 1.118 * lg ** 2 - 0.1269 * lg ** 3)
            self.assertAlmostEqual(float(H.k8(T)) / k8, 1, 12)
            self.assertAlmostEqual(H.k7(T) / (5.7e-6 / math.sqrt(T) + 6.3e-8 - 9.2e-11 * math.sqrt(T)
                                              + 4.4e-13 * T), 1, 12)
        self.assertEqual(float(H.k5(300.0)), 1.5e-9)
        self.assertAlmostEqual(float(H.k5(1000.0)), 4.0e-9 * 1000 ** -0.17)
        self.assertAlmostEqual(float(H.k6(8000.0)), 6.9e-9 * 8000 ** -0.35)
        self.assertAlmostEqual(float(H.k6(9000.0)), 9.6e-7 * 9000 ** -0.9)
        self.assertAlmostEqual(H.k9(3000.0) / (1.63e7 * math.exp(-32400 / 3000)), 1, 12)
        self.assertAlmostEqual(H.k9(3000.0, "v0") / (20 * 3000 ** 1.59 * math.exp(-82000 / 3000)), 1, 12)
        self.assertAlmostEqual(float(H.k15(5000.0)), 3.0e-10 * math.exp(-21050 / 5000))
        with self.assertRaises(ValueError):
            H.k9(3000.0, "v9")

    def test_hydrogen_density(self):
        b = H.Background()
        self.assertAlmostEqual(float(b.n_H(0.0)), 0.755 * 1.87847e-29 * 0.0224 / 1.6735575e-24)
        self.assertAlmostEqual(float(b.n_H(200.0) / b.n_H(0.0)), 201 ** 3)
        w = H.Background.from_paper(**H.TARGETS["galli_palla_2013"]["cosmology"])
        self.assertAlmostEqual(w.ombh2, 0.0455 * 0.704 ** 2)


class Integrate(unittest.TestCase):
    def setUp(self):
        self.h = stand_in()

    def test_converges_and_conserves(self):
        r, steps, change = H.converged(self.h)
        self.assertLess(change, 1e-3)
        self.assertTrue(np.allclose(r["hydrogen"], 1.0, rtol=0, atol=1e-12))
        self.assertTrue(np.all(np.diff(r["x_h2"]) >= -1e-30))   # H2 only grows here

    def test_steady_state_matches_full(self):
        a = H.integrate(self.h, steps=4000)
        b = H.integrate(self.h, steps=4000, full=True)
        for z in (200.0, 30.0, 10.0):
            self.assertLess(abs(H.x_h2_at(b, z) / H.x_h2_at(a, z) - 1), 0.01)

    def test_brackets(self):
        lte = H.integrate(self.h, steps=4000)
        v0 = H.integrate(self.h, steps=4000, variant="v0")
        none = H.integrate(self.h, steps=4000, cmb_photo=False)
        # less H2+ photodissociation (v = 0), or none with no H- photodetachment, gives more H2
        self.assertGreater(H.x_h2_at(v0, 200.0), H.x_h2_at(lte, 200.0))
        self.assertGreater(H.x_h2_at(none, 30.0), H.x_h2_at(lte, 30.0))

    def _bound(self, background):
        h = self.h
        return H.History(h.z, h.x_e, h.T_gas, background=background, source="stand-in, tests")

    def _converged_meta(self, r):
        r["meta"]["converged"] = {"steps": 1000, "rtol": 1e-3, "change": 0.0, "check_z": []}
        return r

    def test_validation_guards(self):
        r = H.integrate(self.h, steps=1000)
        out = H.validate(r, "galli_palla_2013")                 # the plan's cosmology: refused
        self.assertFalse(out["verdict"])
        self.assertTrue(any("cosmology" in p for p in out["problems"]))
        w = H.Background.from_paper(**H.TARGETS["galli_palla_2013"]["cosmology"])
        unbound = H.validate(self._converged_meta(H.integrate(self.h, w, steps=1000)),
                             "galli_palla_2013")
        self.assertTrue(any("stand-in" in p for p in unbound["problems"]))
        rw = H.integrate(self._bound(w), w, steps=1000)
        self.assertTrue(any("converged" in p for p in H.validate(rw, "galli_palla_2013")["problems"]))
        out = H.validate(self._converged_meta(rw), "galli_palla_2013")
        self.assertEqual(out["problems"], [])
        self.assertEqual(out["expected"], 6.3e-7)
        self.assertIn("z200_ok", out)                           # the figure range is checked
        self.assertFalse(out["z200_ok"])                        # this network overshoots it
        self.assertFalse(out["verdict"])
        with self.assertRaises(ValueError):                     # a table for another cosmology
            H.integrate(self._bound(w), H.Background(), steps=100)
        v0 = H.validate(H.integrate(self._bound(w), w, steps=1000, variant="v0"), "galli_palla_2013")
        self.assertTrue(any("variant" in p for p in v0["problems"]))
        short = H.validate(H.integrate(self._bound(w), w, z_end=50.0, steps=500), "galli_palla_2013")
        self.assertTrue(any("covers" in p for p in short["problems"]))
        with self.assertRaises(ValueError):
            H.validate(r, "coppola_2011")             # its cosmology is not transcribed yet
        with self.assertRaises(ValueError):
            H.validate({"z": r["z"], "x_h2": r["x_h2"]}, "galli_palla_2013")   # no record

    def test_release_refuses_bare_verdicts_and_an_unset_target(self):
        from unittest import mock
        good = {"verdict": True}
        self.assertFalse(H.release(None))
        # while Coppola's cosmology is unset nothing is released, whatever is passed
        self.assertFalse(H.release([dict(good, target=k) for k in H.TARGETS]))
        coppola = {"h": 0.72, "omega_b": 0.044, "omega_dm": 0.214}      # a test value only
        targets = dict(H.TARGETS, coppola_2011={"x_h2_z10": 5.76e-7, "cosmology": coppola})
        with mock.patch.object(H, "TARGETS", targets):
            self.assertFalse(H.release([dict(good, target=k) for k in targets]))   # bare
            recs = []
            for k, cos in (("galli_palla_2013", targets["galli_palla_2013"]["cosmology"]),
                           ("coppola_2011", coppola)):
                b = H.Background.from_paper(**cos)
                v = H.validate(self._converged_meta(H.integrate(self._bound(b), b, steps=500)), k)
                v.update(verdict=True, z10_ok=True, z200_ok=True)   # as if the values matched
                recs.append(v)
            self.assertTrue(H.release(recs))
            forged = [dict(recs[0], evidence=dict(recs[0]["evidence"], rates_sha256="x")), recs[1]]
            self.assertFalse(H.release(forged))                    # other rates
            other = [dict(recs[0], evidence=dict(recs[0]["evidence"], history_bound=False)), recs[1]]
            self.assertFalse(H.release(other))                      # a stand-in history
        rec = H.recompute(lambda b: self.h)
        self.assertTrue(rec["status"].startswith("exploratory"))
        self.assertIn("start_check", rec)

    def test_no_extrapolation(self):
        with self.assertRaises(ValueError):
            self.h.at(2000.0)
        with self.assertRaises(ValueError):
            self.h.at(5.0)
        with self.assertRaises(ValueError):
            H.integrate(self.h, z_start=3000.0, steps=100)
        r = H.integrate(self.h, z_end=100.0, steps=500)
        with self.assertRaises(ValueError):
            H.x_h2_at(r, 30.0)

    def test_start_does_not_reach_z200(self):
        a = H.integrate(self.h, steps=4000)
        b = H.integrate(self.h, z_start=1200.0, steps=4000)
        self.assertLess(abs(H.x_h2_at(a, 200.0) / H.x_h2_at(b, 200.0) - 1), 1e-3)
        c = H.integrate(self.h, steps=4000, x_h2_start=1e-20)
        self.assertLess(abs(H.x_h2_at(a, 200.0) / H.x_h2_at(c, 200.0) - 1), 1e-3)

    def test_coupled_step_and_its_checks(self):
        r = H.integrate(self.h, steps=2000, full=True)
        m = r["meta"]
        self.assertLessEqual(m["max_residual"], H.RESIDUAL_TOL)
        self.assertGreaterEqual(m["max_sweeps"], 2)            # iterated, not one lagged pass
        self.assertEqual((m["variant"], m["cmb_photo"], m["full"]), ("LTE", True, True))
        for k in ("x_h2", "x_hm", "x_h2p", "x_h"):
            self.assertTrue(np.all(np.isfinite(r[k])) and np.all(r[k] >= 0))
        # x_e above 1 (helium's electrons near the start): H+ capped, neutral H never negative
        z = self.h.z
        hi = H.History(z, np.where(z > 1300, 1.05, self.h.x_e), self.h.T_gas)
        r2 = H.integrate(hi, steps=1000)
        self.assertTrue(np.all(r2["x_h"] >= 0))
        self.assertTrue(np.allclose(r2["hydrogen"], 1.0, rtol=0, atol=1e-12))
        with self.assertRaises(ValueError):
            H._step((0.0, 0.0, 0.0), 1.0, 100.0, 0.5, float("nan"), 500.0, "LTE", True, False)

    def test_history_checks(self):
        with self.assertRaises(ValueError):
            H.History(np.array([10.0, 20.0]), np.ones(2), np.ones(2))
        with self.assertRaises(ValueError):
            H.History(np.array([20.0, 10.0]), np.array([1.0, -1.0]), np.ones(2))

    def test_camb_version_guard(self):
        with self.assertRaises(ValueError):
            H.camb_history(types.SimpleNamespace(__version__="1.5.0"))


if __name__ == "__main__":
    unittest.main()

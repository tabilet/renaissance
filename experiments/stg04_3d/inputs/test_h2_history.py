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

    def _camb(self):
        """A stand-in for CAMB 2.0.5 that serves the stand-in history through camb_history, so
        tables reach validation by the real path (CAMB itself is not run here)."""
        h = self.h

        class Params:
            def __init__(self):
                self.Reion = types.SimpleNamespace(Reionization=True)

            def set_cosmology(self, **kw):
                self.kw = kw

        class Res:
            def get_background_redshift_evolution(self, z, names, format):
                lz, q = np.log1p(np.asarray(h.z))[::-1], np.log1p(z)
                f = lambda a: np.exp(np.interp(q, lz, np.log(np.asarray(a))[::-1]))
                return {"x_e": f(h.x_e), "T_b": f(h.T_gas)}
        return types.SimpleNamespace(__version__="2.0.5", CAMBparams=Params,
                                     get_background=lambda p: Res())

    def test_validation_guards(self):
        r = H.integrate(self.h, steps=1000)
        out = H.validate(r, "galli_palla_2013")                 # the plan's cosmology: refused
        self.assertFalse(out["verdict"])
        self.assertTrue(any("cosmology" in p for p in out["problems"]))
        w = H.Background.from_paper(**H.TARGETS["galli_palla_2013"]["cosmology"])
        tw = H.camb_history(self._camb(), w, n=300)
        self.assertEqual((tw.background, tw.source), (w, H.CAMB_SOURCE))
        with self.assertRaises(ValueError):                     # a table for another cosmology
            H.integrate(tw, H.Background(), steps=100)
        rw = H.integrate(tw, w, steps=1000)
        probs = H.validate(rw, "galli_palla_2013")["problems"]
        self.assertTrue(any("converged" in p for p in probs))
        self.assertTrue(any("start check" in p for p in probs))
        unbound = H.validate(H.integrate(self.h, w, steps=1000), "galli_palla_2013")
        self.assertTrue(any("CAMB table" in p for p in unbound["problems"]))
        v0 = H.validate(H.integrate(tw, w, steps=1000, variant="v0"), "galli_palla_2013")
        self.assertTrue(any("variant" in p for p in v0["problems"]))
        short = H.validate(H.integrate(tw, w, z_end=50.0, steps=500), "galli_palla_2013")
        self.assertTrue(any("covers" in p for p in short["problems"]))
        late = H.History(tw.z[tw.z <= 1200.0], tw.x_e[tw.z <= 1200.0], tw.T_gas[tw.z <= 1200.0],
                         background=w, source=H.CAMB_SOURCE)
        self.assertFalse(H.start_check(late, w)["ok"])          # would compare with itself
        with self.assertRaises(ValueError):
            H.validate(r, "coppola_2011")             # its cosmology is not transcribed yet
        with self.assertRaises(ValueError):
            H.validate({"z": r["z"], "x_h2": r["x_h2"]}, "galli_palla_2013")   # no record

    def test_release_judged_from_the_recorded_abundances(self):
        from unittest import mock
        from experiments.stg04_3d.inputs import x_h2_source
        self.assertFalse(H.release(None))
        self.assertFalse(H.release([{"target": k, "verdict": True} for k in H.TARGETS]))
        coppola = {"h": 0.72, "omega_b": 0.044, "omega_dm": 0.214}      # a test value only
        runs = {}
        for k, cos in (("galli_palla_2013", H.TARGETS["galli_palla_2013"]["cosmology"]),
                       ("coppola_2011", coppola)):
            b = H.Background.from_paper(**cos)
            tab = H.camb_history(self._camb(), b, n=300)
            res, _, _ = H.converged(tab, b, steps=4000)
            runs[k] = (res, H.start_check(tab, b), tab.table_sha256())
        # targets set to what this network gives on the stand-in, so acceptance follows from
        # the recorded numbers (test values, not the papers')
        targets = {"galli_palla_2013": dict(H.TARGETS["galli_palla_2013"],
                                            x_h2_z10=H.x_h2_at(runs["galli_palla_2013"][0], 10.0)),
                   "coppola_2011": {"x_h2_z10": H.x_h2_at(runs["coppola_2011"][0], 10.0),
                                    "cosmology": coppola}}
        z200 = H.x_h2_at(runs["galli_palla_2013"][0], 200.0)
        rec = dict(x_h2_source.record(), x_h2_low=z200 / 2, x_h2_high=z200 * 2)
        with mock.patch.object(H, "TARGETS", targets), \
                mock.patch.object(x_h2_source, "record", lambda: rec):
            vals = [H.validate(res, k, start=st) for k, (res, st, _) in runs.items()]
            tables = {k: sha for k, (_, _, sha) in runs.items()}
            self.assertTrue(all(v["verdict"] for v in vals), [v["problems"] for v in vals])
            self.assertTrue(H.release(vals, tables))
            self.assertFalse(H.release(vals))                        # no tables on record
            self.assertFalse(H.release(vals, dict(tables, coppola_2011="other")))
            forged = [dict(vals[0], verdict=True, evidence=dict(vals[0]["evidence"],
                                                                x_h2_z10=1.0)), vals[1]]
            self.assertFalse(H.release(forged, tables))              # numbers, not the flag
            other = [dict(vals[0], evidence=dict(vals[0]["evidence"], rates_sha256="x")), vals[1]]
            self.assertFalse(H.release(other, tables))
            unconv = [dict(vals[0], evidence=dict(vals[0]["evidence"],
                                                  converged={"rtol": 1e-3, "change": 0.0,
                                                             "check_z": []})), vals[1]]
            self.assertFalse(H.release(unconv, tables))              # no checkpoints
            st = vals[0]["evidence"]["start_check"]
            self.assertEqual((st["z_eval"], tuple(st["effective_starts"])), (200.0, (1500.0, 1200.0)))
            for bad in (dict(st, z_eval=100.0), dict(st, effective_starts=(1500.0, 1499.0)),
                        dict(st, rel=float("nan")), dict(st, rel=-1e-6),
                        dict(st, config=dict(st["config"], steps=100))):
                forged = [dict(vals[0], evidence=dict(vals[0]["evidence"], start_check=bad)),
                          vals[1]]
                self.assertFalse(H.release(forged, tables))          # not the frozen comparison
            short = [dict(vals[0], evidence=dict(vals[0]["evidence"], z_end=50.0)), vals[1]]
            self.assertFalse(H.release(short, tables))               # coverage rechecked
        # at the real targets the same records fail: the stand-in overshoots
        self.assertFalse(H.release(vals, tables))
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

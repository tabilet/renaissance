"""Pilot driver checks (plan.json pilot and scoring). Code checks only; they are not
physical evidence, and they score synthetic records, never a pilot run.
"""
import json
import os
import tempfile
import unittest

import numpy as np

from experiments.m19 import collapse as cl, run as rn

STEPS = 40


class Setup(unittest.TestCase):
    def test_runs_and_limits(self):
        self.assertEqual(sorted(rn.RUNS), sorted(json.loads(cl.PLAN.read_text())["pilot"]["runs"]))
        self.assertEqual((rn.MAX_STEPS, rn.WALL_SECONDS, rn.DEADLINE_FREE_FALL), (10_000_000, 48*3600, 3.))
        self.assertLessEqual(rn.CHECKPOINT_SECONDS, 3600)
        self.assertAlmostEqual(rn.free_fall_time()/rn.MYR, .4459670172734779, delta=1e-12)

    def test_hosts(self):
        for name, spec in rn.RUNS.items():
            h = rn.host(spec["setting"])
            self.assertEqual(h.setting, spec["setting"])
            if spec["setting"] != "none":
                self.assertEqual(h.halo, cl.hl.pilot("nfw"))
        model, start = rn.build("acting_512")
        self.assertEqual(model.dm.size, 512)
        self.assertTrue(model.host.acting)
        self.assertTrue(np.all(start["v"] <= 0))

    def test_code_hashes(self):
        h = rn.code_hashes()
        plan = json.loads(cl.PLAN.read_text())["inputs"]["reused_code_sha256"]
        for name in ("collapse.py", "eos.py", "vec.py", "opacity.py"):
            self.assertEqual(h["m17/"+name], plan["experiments/m17/"+name])


def synthetic(name, mass, radius, fraction=0., qualifies=True, seed=True):
    s = dict(mass_msun=mass, radius_cm=radius, T_c=1e5, support_time_s=1e13,
             model_limited_mass_fraction=fraction) if seed else None
    return dict(run=name, qualifies=qualifies, seed=s, reason="confirmed_support" if seed else "deadline_time",
                steps=10, t_s=1., central={}, )


class Scoring(unittest.TestCase):
    def records(self, **over):
        out = []
        for s in rn.SETTINGS:
            for n in rn.RESOLUTIONS:
                name = f"{s}_{n}"
                out.append(over.get(name, synthetic(name, .06, 4e11)))
        return out

    def test_fit_and_identity(self):
        sc = rn.score(self.records())
        for s in rn.SETTINGS:
            self.assertTrue(sc[s]["fit_for_m20"], sc[s]["failed_conditions"])
        self.assertTrue(all(sc["control_identity"].values()))
        self.assertEqual(sc["halo_effect"][1024]["mass_msun"]["ratio"], 1.)

    def test_conditions(self):
        sc = rn.score(self.records(
            none_2048=synthetic("none_2048", .06, 6e11),                   # radius 33% off
            acting_1024=synthetic("acting_1024", .06, 4e11, fraction=.11),  # model-limited
            control_2048=synthetic("control_2048", .06, 4e11, qualifies=False)))
        self.assertTrue(sc["none"]["resolution_limited"])
        self.assertIn("seed not converged", sc["none"]["failed_conditions"])
        self.assertTrue(sc["acting"]["model_limited"][1024]["model_limited"])
        self.assertFalse(sc["acting"]["fit_for_m20"])
        self.assertIn("control_2048 does not qualify", sc["control"]["failed_conditions"])
        self.assertIsNone(sc["control"]["convergence"]["mass_msun"]["values"][2048])
        self.assertFalse(sc["control_identity"][2048])
        sc = rn.score(self.records(acting_1024=synthetic("acting_1024", .06, 4e11, fraction=.1)))
        self.assertFalse(sc["acting"]["model_limited"][1024]["model_limited"])   # "exceeds 0.1"
        sc = rn.score(self.records(none_1024=synthetic("none_1024", .06, 4e11, seed=False)))
        self.assertIn("none_1024 reached no confirmed support", sc["none"]["failed_conditions"])


class ShortRuns(unittest.TestCase):
    """A few steps of three N = 512 pilots: control equals none, and a resumed run
    continues identically."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.res = {}
        with open(os.devnull, "w") as quiet:
            for name in ("none_512", "control_512", "acting_512"):
                cls.res[name] = rn.run(name, os.path.join(cls.tmp.name, name), max_steps=STEPS, log=quiet)
            half = os.path.join(cls.tmp.name, "half")
            rn.run("acting_512", half, max_steps=STEPS//2, log=quiet)
            cls.resumed = rn.run("acting_512", half, resume=True, max_steps=STEPS, log=quiet)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_records(self):
        for r in self.res.values():
            self.assertEqual(r["reason"], "deadline_steps")
            self.assertTrue(r["qualifies"])
            self.assertIsNone(r["seed"])
            self.assertEqual(r["code"], rn.code_hashes())

    def test_control_is_none(self):
        a, b = self.res["none_512"], self.res["control_512"]
        self.assertEqual(json.dumps(a["central"]), json.dumps(b["central"]))
        self.assertEqual(a["t_s"], b["t_s"])
        self.assertNotEqual(a["energy"]["halo"], b["energy"]["halo"])
        x = np.load(os.path.join(self.tmp.name, "none_512", "final_state.npz"))
        y = np.load(os.path.join(self.tmp.name, "control_512", "final_state.npz"))
        z = np.load(os.path.join(self.tmp.name, "acting_512", "final_state.npz"))
        np.testing.assert_array_equal(x["v"], y["v"])
        self.assertFalse(np.array_equal(x["v"], z["v"]))   # the acting halo does move the gas

    def test_resume(self):
        a, b = self.res["acting_512"], self.resumed
        self.assertEqual(b["resumes"], 1)
        self.assertEqual(json.dumps(a["central"]), json.dumps(b["central"]))
        self.assertEqual(a["t_s"], b["t_s"])
        x = np.load(os.path.join(self.tmp.name, "acting_512", "final_state.npz"))
        y = np.load(os.path.join(self.tmp.name, "half", "final_state.npz"))
        for k in ("r", "v", "T", "y1"):
            np.testing.assert_array_equal(x[k], y[k])


if __name__ == "__main__":
    unittest.main()

"""The time-step replay driver (plan amendment 5, R1): with the default limit its loop is
run.run's bit for bit; with the strict limit it records the limit and each accepted step's
temperature change, passes the pre-resume and record checks, and resumes identically.
Code checks only, on 40-step runs; they are not physical evidence."""
import json
import os
import tempfile
import unittest

import numpy as np

from experiments.m19 import checks as ck, replay as rp, run as rn

STEPS = 40


class Replay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = lambda tag: os.path.join(cls.tmp.name, tag)
        with open(os.devnull, "w") as q:
            cls.base = rn.run("none_512", d("run"), max_steps=STEPS, log=q)
            cls.same = rp.replay(d("same"), limit=.1, name="none_512", max_steps=STEPS, log=q)
            cls.strict = rp.replay(d("strict"), max_steps=STEPS, log=q)
            rp.replay(d("half"), max_steps=STEPS//2, log=q)
            cls.resumed = rp.replay(d("half"), resume=True, max_steps=STEPS, log=q)
        cls.root = cls.tmp.name

    def d(self, tag):
        return os.path.join(self.root, tag)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def state(self, tag):
        return np.load(os.path.join(self.d(tag), "final_state.npz"))

    def test_default_limit_is_run_run(self):
        a, b = self.base, self.same
        self.assertEqual(json.dumps(a["central"]), json.dumps(b["central"]))
        self.assertEqual((a["t_s"], a["steps"], a["reason"]), (b["t_s"], b["steps"], b["reason"]))
        x, y = self.state("run"), self.state("same")
        for k in ("r", "v", "T", "x2", "xe", "y1", "y2"):
            np.testing.assert_array_equal(x[k], y[k])

    def test_strict_limit(self):
        r = self.strict
        self.assertEqual(r["run"], rp.NAME)
        self.assertEqual(r["numerics"]["max_fractional_T_change"], .01)
        self.assertEqual(r["spec"], dict(setting="none", N=512, base="none_512", max_fractional_T_change=.01))
        st = r["step_temperature"]
        self.assertEqual(st["accepted_steps"], STEPS)
        self.assertTrue(np.isfinite(st["max"]) and st["max"] >= 0)
        self.assertLessEqual(st["steps_above_0_1"], st["steps_above_0_01"])
        self.assertEqual(ck.check_record(r, self.d("strict")), [])
        self.assertEqual(ck.check_resume(rp.NAME, self.d("strict")), [])
        self.assertTrue(any("temperature limit" in x for x in ck.check_resume("none_512", self.d("strict"))))

    def test_resume(self):
        a, b = self.strict, self.resumed
        self.assertEqual(b["resumes"], 1)
        self.assertEqual(json.dumps(a["central"]), json.dumps(b["central"]))
        self.assertEqual(a["step_temperature"], b["step_temperature"])
        x, y = self.state("strict"), self.state("half")
        for k in ("r", "v", "T", "y1"):
            np.testing.assert_array_equal(x[k], y[k])


if __name__ == "__main__":
    unittest.main()

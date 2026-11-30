"""The time-step fallback driver (plan amendment 6): with none_512 as the base its loop is
replay.replay's bit for bit, with the default limit it is run.run's, and its none_1024_dt
record passes the pre-resume and record checks and resumes identically. Code checks only,
on 40-step runs; they are not physical evidence."""
import json
import os
import tempfile
import unittest

import numpy as np

from experiments.m19 import checks as ck, fallback as fb, replay as rp, run as rn

STEPS = 40


class Fallback(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = lambda tag: os.path.join(cls.tmp.name, tag)
        with open(os.devnull, "w") as q:
            cls.replay = rp.replay(d("replay"), max_steps=STEPS, log=q)
            cls.as_replay = fb.fallback(d("as_replay"), base="none_512", name=rp.NAME, max_steps=STEPS, log=q)
            cls.run1024 = rn.run("none_1024", d("run1024"), max_steps=STEPS, log=q)
            cls.as_run = fb.fallback(d("as_run"), limit=.1, name="none_1024", max_steps=STEPS, log=q)
            cls.strict = fb.fallback(d("strict"), max_steps=STEPS, log=q)
            fb.fallback(d("half"), max_steps=STEPS//2, log=q)
            cls.resumed = fb.fallback(d("half"), resume=True, max_steps=STEPS, log=q)
        cls.root = cls.tmp.name

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def d(self, tag):
        return os.path.join(self.root, tag)

    def same(self, a, b, ta, tb, keys=("r", "v", "T", "x2", "xe", "y1", "y2")):
        self.assertEqual(json.dumps(a["central"]), json.dumps(b["central"]))
        self.assertEqual((a["t_s"], a["steps"], a["reason"]), (b["t_s"], b["steps"], b["reason"]))
        x, y = (np.load(os.path.join(self.d(t), "final_state.npz")) for t in (ta, tb))
        for k in keys:
            np.testing.assert_array_equal(x[k], y[k])

    def test_is_replay_at_512(self):
        self.same(self.replay, self.as_replay, "replay", "as_replay")
        self.assertEqual(self.replay["step_temperature"], self.as_replay["step_temperature"])
        self.assertEqual(self.replay["spec"], self.as_replay["spec"])

    def test_default_limit_is_run_run(self):
        self.same(self.run1024, self.as_run, "run1024", "as_run")

    def test_strict_limit(self):
        r = self.strict
        self.assertEqual(r["run"], fb.NAME)
        self.assertEqual(r["numerics"]["max_fractional_T_change"], .01)
        self.assertEqual(r["spec"], dict(setting="none", N=1024, base="none_1024", max_fractional_T_change=.01))
        self.assertEqual(r["step_temperature"]["accepted_steps"], STEPS)
        self.assertEqual(ck.check_record(r, self.d("strict")), [])
        self.assertEqual(ck.check_resume(fb.NAME, self.d("strict")), [])
        self.assertTrue(any("temperature limit" in x for x in ck.check_resume("none_1024", self.d("strict"))))
        self.assertTrue(any("shells" in x for x in ck.check_resume(rp.NAME, self.d("strict"))))

    def test_resume(self):
        a, b = self.strict, self.resumed
        self.assertEqual(b["resumes"], 1)
        self.same(a, b, "strict", "half", keys=("r", "v", "T", "y1"))
        self.assertEqual(a["step_temperature"], b["step_temperature"])


if __name__ == "__main__":
    unittest.main()

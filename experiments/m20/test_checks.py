"""Draft recheck amendment 1: the pre-score validation refuses the malformed and inconsistent
records the Dots review of 2026-12-02 named, and passes good ones. Code checks on a 40-step run
and on M19's saved acting_2048; they are not physical evidence."""
import copy
import hashlib
import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

from experiments.m19 import run as rn
from experiments.m20 import checks as ck, recheck as rc

NAME = "acting_2048_x10"
SPEC = dict(setting="acting", N=512, hm_ff_scale=10., wall_hours=48)


def sums(root):
    with open(os.path.join(root, "SHA256SUMS"), "w") as out:
        for d in sorted(os.listdir(root)):
            if os.path.isdir(os.path.join(root, d)):
                for f in ck.FILES:
                    with open(os.path.join(root, d, f), "rb") as fh:
                        out.write(f"{hashlib.sha256(fh.read()).hexdigest()}  {d}/{f}\n")


class Recheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.patch = mock.patch.dict(rc.RUNS, {NAME: SPEC})
        cls.patch.start()
        with open(os.devnull, "w") as q:
            rc.run(NAME, os.path.join(cls.tmp.name, "good", NAME), max_steps=40, log=q)
        sums(os.path.join(cls.tmp.name, "good"))

    @classmethod
    def tearDownClass(cls):
        cls.patch.stop()
        cls.tmp.cleanup()

    def edited(self, change):
        root = tempfile.mkdtemp(dir=self.tmp.name)
        shutil.copytree(os.path.join(self.tmp.name, "good", NAME), os.path.join(root, NAME))
        p = os.path.join(root, NAME, "result.json")
        with open(p) as fh:
            r = json.load(fh)
        change(r)
        with open(p, "w") as fh:
            json.dump(r, fh)
        sums(root)
        return ck.check_recheck(NAME, os.path.join(root, NAME))

    def test_good_record_passes(self):
        self.assertEqual(ck.check_recheck(NAME, os.path.join(self.tmp.name, "good", NAME)), [])

    def test_dots_cases_refused(self):
        for key, value, words in (("qualifies", "false", "Boolean"), ("qualifies", 0.5, "Boolean"),
                                  ("finite", False, "does not match"), ("ledger_worst", 1.0, "does not match"),
                                  ("ledger_worst", float("nan"), "finite number"), ("reason", "failed", "does not match"),
                                  ("reason", "whatever", "unknown reason"), ("plan_sha256", "0"*64, "plan hash"),
                                  ("code", {}, "code hashes"), ("spec", dict(SPEC, N=1024), "spec")):
            with self.subTest(key=key, value=value):
                p = self.edited(lambda r: r.__setitem__(key, value))
                self.assertTrue(any(words in x for x in p), p)

    def test_seed_without_support_refused(self):
        p = self.edited(lambda r: r.__setitem__("seed", dict(mass_msun=.04, radius_cm=2e11)))
        self.assertTrue(any("if and only if" in x for x in p), p)

    def test_changed_artifact_refused(self):
        root = tempfile.mkdtemp(dir=self.tmp.name)
        shutil.copytree(os.path.join(self.tmp.name, "good", NAME), os.path.join(root, NAME))
        sums(root)
        with open(os.path.join(root, NAME, "history.json"), "a") as fh:
            fh.write(" ")
        self.assertTrue(any("history.json does not match" in x for x in ck.check_recheck(NAME, os.path.join(root, NAME))))

    def test_missing_runs_stop_scoring(self):
        out = ck.score(os.path.join(self.tmp.name, "good"))
        self.assertFalse(out["valid"])
        self.assertNotIn("score", out)


class Central(unittest.TestCase):
    """M19's acting_2048 under M19's rule only; the M20 rule's fraction is computed at scoring."""
    out = os.path.join(rn.HERE, "runs", "acting_2048")

    def seed(self):
        with open(os.path.join(self.out, "result.json")) as fh:
            return json.load(fh)["seed"]

    def test_central_passes(self):
        self.assertEqual(ck.check_central(), [])

    def test_recompute_catches_edits(self):
        for edit in (lambda s: s.__setitem__("mass_msun", s["mass_msun"]*1.01),
                     lambda s: s.__setitem__("model_limited_mass_fraction", .5),
                     lambda s: s["model_limited_reasons"].pop(next(iter(s["model_limited_reasons"])))):
            s = copy.deepcopy(self.seed())
            edit(s)
            p = []
            ck._recompute("central", self.out, s, p, m20=False)
            self.assertTrue(p)

    def test_unqualified_central_refused(self):
        with open(os.path.join(self.out, "result.json")) as fh:
            r = json.load(fh)
        p = []
        self.assertIs(ck._qualification("central", dict(r, qualifies=0.0), p), False)
        self.assertTrue(p)


if __name__ == "__main__":
    unittest.main()

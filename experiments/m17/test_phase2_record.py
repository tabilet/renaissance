"""The committed phase 2 record against a fresh summary of the copied runs, and the copy
check against runs/SHA256SUMS-phase2 (class O: it reads the recorded runs, steps none)."""
import json
import os
import shutil
import tempfile
import unittest

from experiments.m17 import phase2 as P2, phase2_record as rec


class CommittedRecord(unittest.TestCase):
    def test_matches_a_fresh_summary(self):
        with open(rec.RESULTS) as fh:
            committed = json.load(fh)
        fresh = json.loads(json.dumps(rec.summarize(), sort_keys=True, default=float))
        self.assertEqual(committed, fresh)

    def test_record_facts(self):
        with open(rec.RESULTS) as fh:
            d = json.load(fh)
        self.assertEqual(d["files"]["ok"], 16)
        self.assertEqual(sorted(d["runs"]), sorted(P2.RUNS))
        for name, r in d["runs"].items():
            self.assertTrue(r["qualification"]["qualifies"], name)
            self.assertTrue(r["collapse_sha256"].startswith(P2.AMENDED_COLLAPSE), name)
        self.assertEqual(d["runs"]["be_512"]["role"], d["runs"]["base_256"]["role"])
        self.assertTrue(d["score"]["b1"]["passes"])
        self.assertTrue(d["score"]["sink_rate_resolution_limited"])
        self.assertFalse(d["b2"]["passes"])
        self.assertEqual(set(d["b2"]["rotation"]), set(P2.SCORED))


class AfterCreation(unittest.TestCase):
    def test_leaves_out_the_mass_taken_at_creation(self):
        yr, ms = rec.P2.cl.YEAR, rec.P2.cl.MSUN
        jump = [(i, 0., (.5+.25*i)*ms) for i in range(7)]                 # 0.5 to 2 Msun at creation
        later = [(7+i, (i+1)*yr, (2+.01*(i+1))*ms) for i in range(1000)]  # then 0.01 Msun/yr
        absorbed = jump+later
        self.assertGreater(rec.P2.window_rates(absorbed)["1-10"], .01)     # the scored rule counts the jump
        self.assertAlmostEqual(rec.after_creation(absorbed, 0.)["1-10"], .01, delta=1e-12)


class Verify(unittest.TestCase):
    def test_a_changed_copy_raises(self):
        with tempfile.TemporaryDirectory() as d:
            runs = os.path.join(d, "runs")
            os.makedirs(runs)
            shutil.copy(os.path.join(rec.HERE, rec.SUMS), runs)
            src = os.path.join(rec.HERE, "runs", "base_512_phase2", "result.json")
            dst = os.path.join(runs, "base_512_phase2")
            os.makedirs(dst)
            shutil.copy(src, dst)
            out = rec.verify(d)
            self.assertEqual(out["runs/base_512_phase2/result.json"], "ok")
            self.assertEqual(out["runs/base_256_phase2/result.json"], "not copied")
            with open(os.path.join(dst, "result.json"), "a") as fh:
                fh.write(" ")
            with self.assertRaises(ValueError):
                rec.verify(d)


if __name__ == "__main__":
    unittest.main()

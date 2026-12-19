"""Rebuild and two-way comparison on a synthetic run (prep plan §3.8): rebuilt both ways and
compared, then each kind of planted disagreement detected; subsampling to a combination."""
import copy
import unittest

from experiments.stg04_3d.fixtures import runs
from experiments.stg04_3d.rebuild import rebuild as rb
from experiments.stg04_3d.reducer import pipeline
from experiments.stg04_3d.reference import record

TOL = {"W": (1e-9, 0), "proxy": (1e-9, 0), "E": (1e-9, 0), "K": (1e-9, 0)}


class FullCadence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        snaps = runs.sequence()
        cls.red = runs.reduce_run(snaps, pipeline.reduce)
        cls.ref = runs.reduce_run(snaps, record.build)

    def test_both_ways_agree(self):
        per, rbc, ok = rb.full_cadence_check(self.red, self.ref, TOL)
        self.assertTrue(ok, (rbc.only_left, rbc.only_right, rbc.differ[:3]))

    def test_rebuild_content(self):
        out = rb.rebuild(self.red)
        host = next(k for k in out if k[0] == "bracket" and k[2] == "E1")
        e1 = out[host]
        self.assertEqual((e1["lower_t"], e1["upper_t"]), (130.0 + 1.1 * 2, 130.0 + 1.1 * 3))
        lab = out[(host[0], host[1], "cooled")]
        self.assertEqual(lab["upper_t"], 130.0 + 1.1 * 5)
        self.assertTrue(any(k[0] == "feature" for k in out))
        self.assertTrue(any(k[0] == "outcome" for k in out))

    def test_planted_missing_key(self):
        ref = copy.deepcopy(self.ref)
        k = next(k for k in ref[6]["records"] if k[0] == "labelled")
        del ref[6]["records"][k]
        per, rbc, ok = rb.full_cadence_check(self.red, ref, TOL)
        self.assertFalse(ok)
        self.assertEqual(per[6].only_left, [k])

    def test_planted_drifted_value(self):
        ref = copy.deepcopy(self.ref)
        h = next(k for k in ref[4]["records"] if k[0] == "host")
        ref[4]["records"][h]["W"] *= 1.001
        per, rbc, ok = rb.full_cadence_check(self.red, ref, TOL)
        self.assertFalse(ok)
        self.assertTrue(any(f == "W" for _, f, _, _ in per[4].differ))

    def test_planted_transition_on_one_side_only(self):
        # the cold regions vanish from the reference at dump 5: its first labelled dump moves
        ref = copy.deepcopy(self.ref)
        for k in [k for k in ref[5]["records"] if k[0] == "labelled"]:
            del ref[5]["records"][k]
        per, rbc, ok = rb.full_cadence_check(self.red, ref, TOL)
        self.assertFalse(ok)
        self.assertTrue(any(k[2] == "cooled" for k, *_ in rbc.differ))

    def test_rebuild_from_reference_alone_needs_no_reducer_records(self):
        out = rb.rebuild(self.ref)
        self.assertTrue(out)

    def test_subsampled_combination_sees_a_wider_bracket(self):
        sub = rb.subsample(self.red, [0, 2, 4, 6, 7])
        e1 = next(v for k, v in rb.rebuild(sub).items() if k[0] == "bracket" and k[2] == "E1")
        self.assertEqual((e1["lower_t"], e1["upper_t"]), (130.0 + 1.1 * 2, 130.0 + 1.1 * 4))


if __name__ == "__main__":
    unittest.main()

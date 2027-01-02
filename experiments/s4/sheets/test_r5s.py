import pickle
import unittest
from pathlib import Path

import numpy as np

from experiments.s4 import methods as me
from experiments.s4.sheets import r5s

FIT = r5s.frozen_fit()


def small():
    return [me.process(k, s, FIT.standard) for k, s in me.scene_seeds("tuning", 4, 1)]


class R5sTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.recs = small()

    def test_zero_weights_equal_R4(self):
        for name in ("V1", "V2"):
            p = r5s.fit_params(self.recs, name, FIT)
            self.assertTrue(r5s.zero_weight_identity(self.recs, p, FIT))

    def test_V1_divides_flux_only(self):
        r = next(r for r in self.recs if len(r["keys"]))
        v = r5s.transformed(r, "V1")
        raw = np.asarray(r["velocity"], float)
        np.testing.assert_array_equal(v[:, 1:], raw[:, 1:])
        np.testing.assert_allclose(v[:, 0], raw[:, 0]/np.asarray(r["axis_counts"]))

    def test_V2_falls_back_for_empty_groups(self):
        p = r5s.fit_params(self.recs, "V2", FIT)
        for ac in ("1", "2", "3"):
            self.assertTrue(np.isfinite(p.mu[ac]).all() and (np.asarray(p.sd[ac]) > 0).all())

    def test_missing_feature_is_flagged_and_neutral(self):
        r = dict(next(r for r in self.recs if len(r["keys"])))
        v = np.array(r["velocity"], float)
        v[0, 0] = np.nan
        r["velocity"] = v
        p = r5s.fit_params(self.recs, "V1", FIT)
        s, flagged = r5s.score(r, p, FIT)
        self.assertTrue(flagged[0])
        z = dict(p.weights, flux_net=0.)
        s0, _ = r5s.score(r, p, FIT, z)
        self.assertAlmostEqual(s[0], s0[0])

    def test_stop_on_bad_pooled_moments(self):
        recs = [dict(r, velocity=np.full_like(np.asarray(r["velocity"], float), np.nan)) for r in self.recs]
        with self.assertRaises(r5s.Stop):
            r5s.fit_params(recs, "V1", FIT)

    def test_qualifies_uses_worst_ties(self):
        ref = dict(R4=dict(total=[10, 10], sheet_only=[5, 6]), R5=dict(total=[12, 13], sheet_only=[2, 3]))
        ok, _ = r5s.qualifies(dict(total=[13, 13], sheet_only=[4, 4]), ref)
        self.assertTrue(ok)
        ok, c = r5s.qualifies(dict(total=[12, 14], sheet_only=[4, 4]), ref)
        self.assertFalse(ok)
        self.assertFalse(c["total_at_least_R5"])
        ok, c = r5s.qualifies(dict(total=[13, 13], sheet_only=[3, 5]), ref)
        self.assertFalse(c["sheet_above_R5"] and c["sheet_within_margin_of_R4"])


if __name__ == "__main__":
    unittest.main()

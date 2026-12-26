"""P1's prefix interface and the sealed top-K record on the 30-dump fixture (Dots, 0054989)."""
import copy
import unittest
import warnings

import numpy as np

from experiments.stg04_3d.analysis import p1
from experiments.stg04_3d.rebuild import prefix
from experiments.stg04_3d.rebuild.test_rebuild import A_KEY, B_KEY, FLOOR, fixture


def models(u):
    def fb(n):
        return p1.ArmModel("fallback", signs=np.ones(n))
    return {"H": fb(u.H.shape[1]), "HF": fb(u.H.shape[1] + u.F.shape[1]),
            "HFB": fb(u.H.shape[1] + u.F.shape[1] + u.B.shape[1])}


class Sealed(unittest.TestCase):
    def build(self, run):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            u, ex = prefix.universe(run, 18.0)
            return u, ex, prefix.seal(u, models(u), 1, 18.0)

    def test_universe_from_the_prefix_and_seal_unchanged_by_later_dumps(self):
        red, _ = fixture()
        u, ex, rec = self.build(red)
        self.assertEqual(sorted(u.ids.tolist()), [A_KEY, B_KEY])
        self.assertTrue(np.all(u.outcome == p1.UNKNOWN))
        later = copy.deepcopy(red)
        for d in later[20:]:
            for k, v in d["records"].items():
                if k[0] == "host":
                    v["M200"] *= 10
                    v["r0.1_gas_net"] = -1e9
            d["records"] = {k: v for k, v in d["records"].items() if k[0] != "labelled"}
        self.assertEqual(self.build(later)[2], rec)          # byte for byte

    def test_outcomes_open_only_on_a_verified_seal(self):
        red, _ = fixture()
        _, _, rec = self.build(red)
        self.assertTrue(prefix.verify(rec))
        out = prefix.open_outcomes(rec, red, 16.0, FLOOR)
        self.assertEqual(out, {A_KEY: p1.POSITIVE, B_KEY: p1.NEGATIVE})
        bad = copy.deepcopy(rec)
        bad["body"]["top_k"]["HF"] = [999]                  # any change to the locked list
        with self.assertRaises(ValueError):
            prefix.open_outcomes(bad, red, 16.0, FLOOR)

    def test_a_universe_with_outcomes_cannot_be_sealed(self):
        red, _ = fixture()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            u, _ = prefix.universe(red, 18.0)
        u.outcome[:] = p1.POSITIVE
        with self.assertRaises(ValueError):
            prefix.seal(u, models(u), 1, 18.0)

    def test_p1b_inputs_are_missing_not_zero(self):
        red, _ = fixture()
        u, _, _ = self.build(red)
        self.assertTrue(np.all(np.isnan(u.B[:, prefix.B_FIELDS.index("R5")])))


if __name__ == "__main__":
    unittest.main()

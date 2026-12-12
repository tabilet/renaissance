"""The row 6 comparison: windows, the clock anchor, and the committed record and plot
against a fresh summary (class O: reads recorded runs, steps none)."""
import json
import unittest

from experiments.m13 import clock
from experiments.m17 import compare as C, run


class Pieces(unittest.TestCase):
    def test_windows_are_factor_3_and_1_dex(self):
        L = C.LITERATURE
        self.assertAlmostEqual(L["seed_mass_msun"]["window"][0], .005/3)
        self.assertAlmostEqual(L["seed_mass_msun"]["window"][1], .03)
        self.assertEqual(L["seed_radius_cm"]["window"], [5e11/3, 1.5e12])
        self.assertEqual(L["central_density_at_support_g_cm3"]["window"], [1e-3, 1e-1])
        self.assertEqual(L["continuum_trapping_n_cm3"]["window"], [1e17, 1e19])
        self.assertTrue(C.within(.03, [.01, .03]))
        self.assertFalse(C.within(.0301, [.01, .03]))
        self.assertIsNone(C.within(None, [0, 1]))

    def test_clock_anchor(self):
        self.assertAlmostEqual(clock.age_myr(C.ENVELOPE_Z), C.ENVELOPE_AGE_MYR, delta=1e-8)
        a = C.ages(0.)
        self.assertEqual(a["cosmic_age_myr"], C.ENVELOPE_AGE_MYR)
        self.assertAlmostEqual(a["z"], C.ENVELOPE_Z, delta=1e-9)
        b = C.ages(run.MYR)
        self.assertAlmostEqual(clock.elapsed_myr(C.ENVELOPE_Z, b["z"]), 1., delta=1e-9)


class CommittedRecord(unittest.TestCase):
    def test_matches_a_fresh_summary(self):
        with open(C.RESULTS) as fh:
            committed = json.load(fh)
        self.assertEqual(committed, json.loads(json.dumps(C.summarize(), sort_keys=True, default=float)))
        with open(C.TRACK) as fh:
            self.assertEqual(fh.read(), C.svg())


if __name__ == "__main__":
    unittest.main()

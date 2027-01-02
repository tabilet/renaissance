"""P2's Jeans control and union cost, the S4 wiring where SciPy is present, and V1's replay
harness with a toy rule."""
import importlib.util
import math
import unittest

from experiments.stg04_3d.analysis import p2, replay

HAVE_SCIPY = importlib.util.find_spec("scipy") is not None


class Jeans(unittest.TestCase):
    def test_jeans_mass_formula(self):
        # hand value: T = 200 K, rho = 1e8 Msun/kpc^3
        cs2 = 1.380649e-16 * 200 / (1.22 * 1.67262192e-24) * 1e-10
        exp = (5 * cs2 / 4.300917270e-6) ** 1.5 * (3 / (4 * math.pi * 1e8)) ** 0.5
        self.assertAlmostEqual(p2.jeans_mass(200.0, 1e8), exp)

    def test_control_candidates_and_scores(self):
        patches = [{"id": "a", "gas_mass": 1e5, "radius": 0.01, "T": 200.0},
                   {"id": "b", "gas_mass": 1.0, "radius": 0.5, "T": 1e4}]
        cands, scores = p2.jeans_control(patches)
        self.assertEqual([c for c, _ in cands], ["a"])
        self.assertLess(scores["b"], 1)

    def test_union_charged_for_distinct_candidates(self):
        self.assertEqual(p2.union_cost(["x", "y", "z"], ["y", "w"]), 4)
        r4 = [("1", 9.0), ("2", 8.0), ("3", 7.0), ("4", 1.0)]
        r5 = [("3", 0.2), ("5", 0.9), ("6", 0.5)]
        a, b, cost = p2.equal_cost_lists(r4, r5, 3)
        self.assertEqual(([i for i, _ in a], [i for i, _ in b], cost), (["1", "2", "3"], ["5", "6", "3"], 5))

    def test_deduplication_by_identity_when_scores_differ(self):
        # Dots, 0054989 item 10: the same patch scored differently by two lists is one candidate
        self.assertEqual(p2.union_cost([("p", 3.0), ("q", 1.0)], [("p", 0.4)], [{"id": "q", "score": 9.0}]), 2)
        self.assertEqual(p2.ranked([("p", 1.0), ("p", 5.0), ("r", 2.0)]), [("p", 5.0), ("r", 2.0)])
        with self.assertRaises(ValueError):
            p2.ranked([("p", float("nan"))])

    def test_jeans_control_output_through_the_union(self):
        patches = [{"id": f"p{i}", "gas_mass": 10 ** (3 + i), "radius": 0.01, "T": 200.0} for i in range(4)]
        cands, scores = p2.jeans_control(patches)
        self.assertEqual([c for c, _ in cands], sorted([c for c, _ in cands], key=lambda c: -scores[c]))
        r4 = [(c, scores[c] * 0.5) for c, _ in cands]        # another list, other scores
        self.assertEqual(p2.union_cost(cands, r4), len(cands))

    @unittest.skipUnless(HAVE_SCIPY, "S4's detectors need SciPy, named for the yixin venv")
    def test_s4_detectors_import_unchanged(self):
        pl = p2.s4_detectors()
        self.assertTrue(hasattr(pl, "shared") and hasattr(pl, "velocity_block"))

    @unittest.skipIf(HAVE_SCIPY, "SciPy is present")
    def test_s4_import_fails_cleanly_without_scipy(self):
        with self.assertRaises(ImportError):
            p2.s4_detectors()


class Replay(unittest.TestCase):
    def unit(self, **kw):
        base = dict(uid="u", times=[0, 1, 2, 3, 4, 5], aperture0={"mass": 0.0},
                    supply=[1, 1, 1, 1, 1], measured={"E1": (2, 3), "E2": (None, None)})
        base.update(kw)
        return replay.Unit(**base)

    def test_replay_uses_measured_supply_to_the_end(self):
        out = replay.run(self.unit(), replay.toy_rule(3, 10), "replay")
        self.assertEqual(out, {"E1": 3, "E2": None})
        self.assertEqual(replay.compare_to_brackets(self.unit(), out),
                         {"E1": "inside", "E2": "no event observed"})

    def test_forecast_switches_to_the_prediction_at_the_decision_date(self):
        # measured supply 1 per Myr until t = 2, then the predictor says 5 per Myr
        out = replay.run(self.unit(), replay.toy_rule(3, 10), "forecast", decision_t=2,
                         predict=lambda st, t: 5.0)
        self.assertEqual(out["E1"], 3)
        self.assertEqual(out["E2"], 4)                 # 2 + 5 + 5 = 12 by t = 4
        self.assertEqual(replay.compare_to_brackets(self.unit(), out)["E2"], "spurious")

    def test_left_censored_unit_is_counted_without_timing(self):
        u = self.unit(left_censored={"E1": True})
        out = replay.run(u, replay.toy_rule(3, 10), "replay")
        self.assertEqual(out["E1"], "left-censored")
        self.assertEqual(replay.compare_to_brackets(u, out)["E1"], "left-censored")

    def test_noncooler_enters_with_no_event(self):
        u = self.unit(supply=[0, 0, 0, 0, 0], measured={})
        out = replay.run(u, replay.toy_rule(3, 10), "replay")
        self.assertEqual(replay.compare_to_brackets(u, out), {"E1": "no event observed",
                                                             "E2": "no event observed"})

    def test_missed_early_late(self):
        u = self.unit(measured={"E1": (0, 1), "E2": (4, 5)})
        out = replay.run(u, replay.toy_rule(3, 4), "replay")
        self.assertEqual(replay.compare_to_brackets(u, out), {"E1": "late", "E2": "early"})
        self.assertEqual(replay.compare_to_brackets(u, {"E1": None, "E2": None})["E1"], "missed")

    def test_modes_are_named(self):
        with self.assertRaises(ValueError):
            replay.run(self.unit(), replay.toy_rule(3, 10), "forecast")
        with self.assertRaises(ValueError):
            replay.run(self.unit(), replay.toy_rule(3, 10), "both")


if __name__ == "__main__":
    unittest.main()

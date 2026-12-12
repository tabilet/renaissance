import itertools
import unittest

import numpy as np

from experiments.s4 import scoring as sc


def scene(scores, cand_truth, kind="k", axis=None, flagged=None, cc=None):
    ct = np.asarray(cand_truth, dtype=float).reshape(len(scores), -1) if len(scores) else np.zeros((0, 1))
    n = len(scores)
    return sc.Scene(kind=kind, scores=np.asarray(scores, float), axis_counts=axis or [1]*n,
                    cand_truth_iou=ct, cand_cand_iou=np.eye(n) if cc is None else np.asarray(cc),
                    n_truth=ct.shape[1], flagged=flagged)


class OneSlot(unittest.TestCase):
    """Plan §5.1 regression: one slot, two tied proposals, one matchable truth."""

    def setUp(self):
        self.s = scene([1., 1.], [[.5], [.0]])

    def test_each_copy_bounds(self):
        sel = sc.select([self.s], 1)
        self.assertEqual((sel.free, len(sel.tied[0])), (1, 2))
        self.assertEqual(sc.bounds([self.s], sel), (0, 1))

    def test_independent_extrema_and_coupled_identity(self):
        d = sc.paired_draw([self.s], [self.s], 1, [0])
        self.assertEqual((d["L"], d["U"]), (-1, 1))
        # Coupled: the same tie choice for both copies gives zero every time.
        sel = sc.select([self.s], 1)
        for choice in itertools.combinations(sel.tied[0], sel.free):
            a = self.s.matched(list(sel.fixed[0]) + list(choice))
            b = self.s.matched(list(sel.fixed[0]) + list(choice))
            self.assertEqual(a - b, 0)


class Budget(unittest.TestCase):
    def test_global_budget_reaches_a_scene_r4_skips(self):
        # Scene 1: R4 scores its truth-matching candidate low; R5 high.
        s0 = scene([5., 4.], [[.6], [.0]])
        r4_s1 = scene([1.], [[.7]])
        r5_s1 = scene([9.], [[.7]])
        r4 = [s0, r4_s1]
        r5 = [s0, r5_s1]
        sel4 = sc.select(r4, 2)
        self.assertEqual([len(f) for f in sel4.fixed], [2, 0])
        self.assertEqual(sc.bounds(r4, sel4), (1, 1))
        sel5 = sc.select(r5, 2)
        self.assertEqual(sc.bounds(r5, sel5), (2, 2))

    def test_unspent_slots_stay_unspent(self):
        sel = sc.select([scene([1.], [[.5]])], 5)
        self.assertEqual(sel.spend, 1)

    def test_bootstrap_copies_are_distinct(self):
        s = scene([1.], [[.5]])
        d = sc.paired_draw([s], [s], 2, [0, 0])
        self.assertEqual(d["r4"], (2, 2))

    def test_competing_tied_detections(self):
        # Two tied candidates both overlap one truth; two slots: recovery 1 at most.
        s = scene([1., 1., 0.5], [[.5, 0.], [.5, 0.], [0., .5]])
        sel = sc.select([s], 2)
        self.assertEqual(sc.bounds([s], sel), (1, 1))

    def test_evaluator_duplicate_rule(self):
        cc = [[1, .7], [.7, 1]]
        s = scene([2., 1.], [[.5, 0.], [0., .3]], axis=[2, 2], cc=cc)
        self.assertEqual(s.matched([0, 1]), 1)


class Exactness(unittest.TestCase):
    def test_knapsack_matches_brute_force(self):
        rng = np.random.default_rng(0)
        for _ in range(40):
            copies = []
            for k in range(3):
                n = int(rng.integers(1, 5))
                scores = rng.choice([1., 2., 3.], size=n)
                ct = (rng.random((n, 2)) > .5)*.6
                copies.append(scene(scores, ct, kind=str(k)))
            budget = int(rng.integers(1, 6))
            sel = sc.select(copies, budget)
            lo, hi = sc.bounds(copies, sel)
            pool = [(c, i) for c, t in enumerate(sel.tied) for i in t]
            vals = []
            for pick in itertools.combinations(pool, sel.free):
                tot = 0
                for c, s in enumerate(copies):
                    chosen = list(sel.fixed[c]) + [i for cc, i in pick if cc == c]
                    tot += s.matched(chosen)
                vals.append(tot)
            self.assertEqual((lo, hi), (min(vals), max(vals)))


class Flags(unittest.TestCase):
    def test_worst_tie_flag_share(self):
        s = scene([2., 1., 1.], [[0.], [0.], [0.]], flagged=[False, True, False])
        sel = sc.select([s], 2)
        self.assertEqual(sc.flagged_share([s], sel), .5)


class Verdicts(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(sc.verdict(1, 3, 5)[0], 4)
        self.assertIn("below target", sc.verdict(1, 3, 5)[1])
        self.assertEqual(sc.verdict(-4, -1, 5)[0], 2)
        self.assertEqual(sc.verdict(-2, 4, 5)[0], 5)
        self.assertEqual(sc.verdict(-1, 7, 5)[0], 6)
        self.assertEqual(sc.verdict(5, 9, 5)[0], 3)
        self.assertEqual(sc.verdict(-5, 1, 5)[0], 6)

    def test_rows_zero_and_one_never_null(self):
        self.assertEqual(sc.verdict(-1, 1, 5, benchmark_only=True)[0], 0)
        self.assertEqual(sc.verdict(-1, 1, 5, failed_checks=True)[0], 1)

    def test_every_interval_one_row(self):
        for L in range(-8, 9):
            for U in range(L, 10):
                self.assertIn(sc.verdict(L, U, 5)[0], range(2, 7))

    def test_spend_nothing_is_failed_checks(self):
        empty = scene([], np.zeros((0, 1)))
        d = sc.paired_draw([empty], [empty], 3, [0])
        self.assertEqual(d["spend"], (0, 0))
        self.assertIsNone(d["flagged"])

    def test_target(self):
        self.assertEqual(sc.target(48), 5)
        self.assertEqual(sc.target(96), 10)
        self.assertEqual(sc.target(12), 3)

    def test_holm(self):
        self.assertEqual(sc.holm({"S1": .01, "S2": .02}), {"S1": True, "S2": True})
        self.assertEqual(sc.holm({"S1": .02, "S2": .03}), {"S1": False, "S2": False})


class Contrast(unittest.TestCase):
    """Dots finding 7: equal rates with different denominators give exactly zero."""

    def test_equal_rates_zero_contrast(self):
        # S: one scene, 3 truths; complement: one scene, 6 truths (same kind label
        # differs so subsets split them). Both methods identical except R5 finds
        # one more in S and two more in C: rates 1/3 and 2/6.
        def mk(kind, n, found):
            ct = np.zeros((n, n))
            for i in range(found):
                ct[i, i] = 1.
            return scene([1.]*n, ct, kind=kind, cc=np.eye(n))
        r4 = [mk("s", 3, 0), mk("c", 6, 0)]
        r5 = [mk("s", 3, 1), mk("c", 6, 2)]
        d = sc.paired_draw(r4, r5, 9, [0, 1], {"S": ("s",)})
        self.assertEqual(d["S"]["min_delta"], 0.)
        self.assertEqual(d["S"]["min_gS"], 1/3)


class FinalVerdict(unittest.TestCase):
    def args(self, **over):
        a = dict(spend=(5, 5), flagged_share=0., calibration_passed=True, precision_meets=True,
                 checks_passed=True)
        a.update(over)
        return a

    def test_zero_spend_is_row_one(self):
        empty = scene([], np.zeros((0, 1)))
        obs = sc.observed_checks([empty], [empty], 3)
        row, _, why = sc.final_verdict(-1, 1, 5, **self.args(spend=obs["spend"],
                                                             flagged_share=obs["flagged_share"]))
        self.assertEqual(row, 1)
        self.assertTrue(any("spent nothing" in w for w in why))

    def test_flag_share_is_row_one(self):
        self.assertEqual(sc.final_verdict(-1, 1, 5, **self.args(flagged_share=.11))[0], 1)
        self.assertEqual(sc.final_verdict(-1, 1, 5, **self.args(flagged_share=.10))[0], 5)

    def test_fallbacks_are_row_zero(self):
        self.assertEqual(sc.final_verdict(6, 9, 5, **self.args(calibration_passed=False))[0], 0)
        self.assertEqual(sc.final_verdict(6, 9, 5, **self.args(precision_meets=False))[0], 0)
        # Benchmark-only takes precedence over failed checks.
        self.assertEqual(sc.final_verdict(6, 9, 5, **self.args(precision_meets=False,
                                                                spend=(0, 3)))[0], 0)
        self.assertEqual(sc.final_verdict(-2, 4, 5, **self.args())[0], 5)

    def test_subset_precedence(self):
        b = dict(S1=dict(L_S=2, U_S=6, U_C=1.), S2=dict(L_S=2, U_S=6, U_C=9.))
        T = dict(S1=3, S2=3)
        rep = sc.subset_report(5, b, dict(S1=True, S2=True), T_C=T, T_S=T, calibrated=True,
                               precise=dict(S1=True, S2=True))
        self.assertEqual(rep["S1"]["status"], "confined to S")
        self.assertEqual(rep["S2"]["status"], "larger gain in S")
        rep = sc.subset_report(5, b, dict(S1=True, S2=True), T_C=T, T_S=T, calibrated=True,
                               precise=dict(S1=False, S2=True))
        self.assertEqual(rep["S1"]["status"], "exploratory")
        rep = sc.subset_report(5, b, dict(S1=True), T_C=T, T_S=T, calibrated=False,
                               precise=dict(S1=True, S2=True))
        self.assertTrue(all(v["status"] == "exploratory" for v in rep.values()))
        rep = sc.subset_report(3, b, dict(S1=True, S2=True), T_C=T, T_S=T, calibrated=True,
                               precise=dict(S1=True, S2=True))
        self.assertEqual(rep["S1"]["status"], "larger gain in S")
        rep = sc.subset_report(1, b, dict(S1=True, S2=True), T_C=T, T_S=T, calibrated=True,
                               precise=dict(S1=True, S2=True))
        self.assertEqual(rep["S1"]["status"], "exploratory")


if __name__ == "__main__":
    unittest.main()

"""P1 pipeline (plan section 5.1, Outcome to Imprecision) on hand-built fixtures."""
import unittest
from unittest import mock

import numpy as np

from experiments.stg04_3d.analysis import p1
from experiments.stg04_3d.analysis.p1 import NEGATIVE as N, POSITIVE as P, UNKNOWN as U


def core(units, recovery=1.0, unresolved=False, desc=()):
    return p1.LabelledCore(tuple(units), recovery, unresolved, tuple(desc))


class CoreStatus(unittest.TestCase):
    def test_strict_majority(self):
        self.assertEqual(p1.core_status(core(["a"] * 6 + ["b"] * 4)), ("assessable", "a"))

    def test_exactly_half_is_ambiguous(self):
        self.assertEqual(p1.core_status(core(["a"] * 5 + ["b"] * 5))[0], "ambiguous")

    def test_unassigned_tracers_count_in_the_denominator(self):
        # 5 of 10 from a, 5 outside every R_200: no strict majority
        self.assertEqual(p1.core_status(core(["a"] * 5 + [None] * 5))[0], "ambiguous")

    def test_three_units_no_majority(self):
        """T1 linking case (b): three units, no strict majority."""
        self.assertEqual(p1.core_status(core(["a"] * 4 + ["b"] * 3 + ["c"] * 3))[0], "ambiguous")

    def test_fewer_than_ten(self):
        self.assertEqual(p1.core_status(core(["a"] * 9))[0], "unassessable")

    def test_recovery_factor_two(self):
        self.assertEqual(p1.core_status(core(["a"] * 10, recovery=2.0))[0], "assessable")
        self.assertEqual(p1.core_status(core(["a"] * 10, recovery=2.01))[0], "unassessable")
        self.assertEqual(p1.core_status(core(["a"] * 10, recovery=0.5))[0], "assessable")
        self.assertEqual(p1.core_status(core(["a"] * 10, recovery=0.49))[0], "unassessable")

    def test_unresolved_crossing(self):
        self.assertEqual(p1.core_status(core(["a"] * 20, unresolved=True))[0], "unresolved")


class Outcome(unittest.TestCase):
    def test_order(self):
        units = ["a", "b", "c", "d", "e", "f"]
        cores = [core(["a"] * 8 + ["b"] * 2),                 # a positive; b untouched by it
                 core(["a"] * 4 + ["c"] * 3 + ["b"] * 3),     # ambiguous: a stays positive, b, c unknown
                 core([], desc=["d"]),                         # no tracers, in d's descendant: unknown
                 core(["f"] * 20, unresolved=True)]            # unresolved crossing: f unknown
        out = p1.unit_outcomes(units, cores, lost_before_outcome=["e", "a"])
        self.assertEqual(out, {"a": P, "b": U, "c": U, "d": U, "e": U, "f": U})

    def test_lost_is_unknown_never_negative(self):
        self.assertEqual(p1.unit_outcomes(["x", "y"], [], ["x"]), {"x": U, "y": N})

    def test_positive_outranks_unknown(self):
        cores = [core(["a"] * 10), core(["a"] * 3)]
        self.assertEqual(p1.unit_outcomes(["a"], cores)["a"], P)


class EligibilityRule(unittest.TestCase):
    def test_each_condition(self):
        ok = p1.Eligibility(False, False, 3, True)
        self.assertTrue(p1.eligible(ok))
        self.assertFalse(p1.eligible(p1.Eligibility(True, False, 3, True)))
        self.assertFalse(p1.eligible(p1.Eligibility(False, True, 3, True)))
        self.assertFalse(p1.eligible(p1.Eligibility(False, False, 2, True)))
        self.assertFalse(p1.eligible(p1.Eligibility(False, False, 3, False)))
        self.assertEqual(p1.exclusion_reasons(p1.Eligibility(True, True, 0, False)),
                         ["already cooled", "left-censored", "too few samples", "invalid features"])


def universe(outcome, H=None, F=None, B=None, family=None, logmass=None):
    n = len(outcome)
    rng = np.random.default_rng(0)
    return p1.Universe(np.arange(n), np.arange(n) if family is None else np.asarray(family),
                       rng.normal(6, 0.3, n) if logmass is None else np.asarray(logmass, float),
                       rng.normal(size=(n, 1)) if H is None else np.asarray(H, float).reshape(n, -1),
                       rng.normal(size=(n, 1)) if F is None else np.asarray(F, float).reshape(n, -1),
                       rng.normal(size=(n, 1)) if B is None else np.asarray(B, float).reshape(n, -1),
                       np.asarray(outcome))


class Gains(unittest.TestCase):
    def test_bounds_and_cancellation(self):
        out = np.array([P, P, U, U, N, U, N])
        rich = np.array([0, 1, 2, 5])     # 2 positives, unknowns 2 and 5
        base = np.array([0, 2, 3, 4])     # 1 positive, unknowns 2 and 3
        g0, gl, gu = p1.gains(out, rich, base)
        self.assertEqual(g0, 1)
        self.assertEqual(gl, 1 - 1)       # unknown 3 is in base only; 2 cancels
        self.assertEqual(gu, 1 + 1)       # unknown 5 is in rich only


class Ranking(unittest.TestCase):
    def test_ties_by_hash_and_unknowns_stay(self):
        u = universe([U, P, N, N], H=[1, 1, 1, 0])
        m = p1.fallback_model(1)
        t1 = p1.top_k(u, m, "H", 2)
        t2 = p1.top_k(u, m, "H", 2)
        self.assertTrue(np.array_equal(t1, t2))
        self.assertNotIn(3, t1)            # the lowest score is never in the top 2

    def test_fallback_below_ten_positives(self):
        u = universe([P] * 9 + [N] * 20)
        self.assertEqual(p1.fit_arm(u, "HF").kind, "fallback")
        u = universe([P] * 10 + [N] * 20)
        self.assertEqual(p1.fit_arm(u, "HF").kind, "fitted")


class KRule(unittest.TestCase):
    def test_hand_case(self):
        # 10 units, 2 positives ranked last by the baseline: hits stay 0 at small K.
        u = universe([N] * 8 + [P] * 2, H=list(range(10, 0, -1)))
        k = p1.choose_k(u, p1.fallback_model(1))
        # holdout 80 units, 16 expected positives, baseline hits 0 at K/N <= 0.8: K = 3
        self.assertEqual((k.K, k.feasible, k.expected_positives), (3, True, 16.0))

    def test_no_feasible_k(self):
        u = universe([P] + [N] * 99, H=list(range(100, 0, -1)))   # positive ranked first
        k = p1.choose_k(u, p1.fallback_model(1))
        self.assertFalse(k.feasible)


class Families(unittest.TestCase):
    def test_union(self):
        f = p1.families_from_links([1, 2, 3, 4, 5], [(1, 2), (2, 3), (9, 4)])
        self.assertEqual(f[0], f[1])
        self.assertEqual(f[1], f[2])
        self.assertEqual(len(set(f.tolist())), 3)

    def test_strata_merge_small(self):
        cuts = p1.stratum_cuts(np.arange(40.0))
        self.assertEqual(len(cuts), 3)
        cuts = p1.stratum_cuts(np.r_[np.zeros(3), np.arange(10.0, 20.0)])
        counts = np.bincount(p1.strata(np.r_[np.zeros(3), np.arange(10.0, 20.0)], cuts))
        self.assertTrue(all(c >= 5 for c in counts))

    def test_distinct_permutations(self):
        u = universe([N] * 6, family=[0, 1, 2, 3, 4, 5], logmass=[1, 1, 1, 1, 1, 1])
        sig = p1.signatures(u, np.array([]))
        self.assertEqual(p1.n_distinct_permutations(sig), 720)


class Test(unittest.TestCase):
    def test_unevaluable_below_1000(self):
        u = universe([P] * 3 + [N] * 3)
        fm = p1.FrozenModel({a: p1.fallback_model(u.features(a).shape[1]) for a in ("H", "HF", "HFB")},
                            {"P1a": p1.fit_residualizer(u, "P1a")}, np.array([]), p1.KChoice(2, True, 3, 0))
        r = p1.permutation_test(u, "P1a", fm.models, fm.residualizers["P1a"], 2, fm.cuts,
                                np.random.default_rng(0), n_draws=50)
        self.assertTrue(r.unevaluable)

    def test_ties_counted_in_p(self):
        # F identical for every unit: every draw reproduces the observed G_L, so p = 1.
        n = 12
        u = universe([P] * 4 + [N] * 8, F=np.ones(n), logmass=np.ones(n))
        models = {a: p1.fallback_model(u.features(a).shape[1]) for a in ("H", "HF")}
        r = p1.permutation_test(u, "P1a", models, p1.fit_residualizer(u, "P1a"), 3, np.array([]),
                                np.random.default_rng(0), n_draws=99, min_distinct=10)
        self.assertEqual(r.p, 1.0)
        self.assertFalse(r.found)

    def test_found_needs_gl_3_and_p(self):
        n = 40
        rng = np.random.default_rng(3)
        F = np.r_[np.full(8, 5.0), rng.normal(0, 0.1, n - 8)]
        u = universe([P] * 8 + [N] * (n - 8), H=rng.normal(size=n), F=F, logmass=np.ones(n))
        models = {"H": p1.fallback_model(1), "HF": p1.ArmModel("fitted", np.zeros(2), np.ones(2),
                                                                np.array([0.0, 1.0]))}
        r = p1.permutation_test(u, "P1a", models, p1.fit_residualizer(u, "P1a"), 8, np.array([]),
                                rng, n_draws=500, min_distinct=10)
        self.assertGreaterEqual(r.gl, 3)
        self.assertLessEqual(r.p, 0.05)
        self.assertTrue(r.found)


class Holdout(unittest.TestCase):
    def fm(self, K):
        m = {a: p1.fallback_model(k) for a, k in (("H", 1), ("HF", 2), ("HFB", 3))}
        dummy = p1.Residualizer(np.zeros((2, 1)))
        return p1.FrozenModel(m, {"P1a": dummy, "P1b": p1.Residualizer(np.zeros((3, 1)))},
                              np.array([]), p1.KChoice(K, True, 0, 0))

    def test_statuses_in_order(self):
        rng = np.random.default_rng(0)
        self.assertEqual(p1.evaluate_holdout(universe([P] * 20), self.fm(11), rng).status, "small holdout")
        self.assertEqual(p1.evaluate_holdout(universe([P] * 9 + [N] * 30), self.fm(3), rng).status,
                         "below stop floor")
        u = universe([P] * 12 + [N] * 30, family=np.arange(42) % 19)
        self.assertEqual(p1.evaluate_holdout(u, self.fm(3), rng).status, "too few families")
        r = p1.evaluate_holdout(universe([P] * 12 + [N] * 30), self.fm(3), rng, n_perm=20, n_boot=50)
        self.assertEqual(r.status, "scored")
        self.assertTrue(r.evaluable_p1a)

    def test_no_feasible_k(self):
        fm = self.fm(3)
        fm.k = p1.KChoice(0, False, 0, 0)
        self.assertEqual(p1.evaluate_holdout(universe([P] * 30), fm, np.random.default_rng(0)).status,
                         "no feasible K")

    def test_bootstrap_discards(self):
        u = universe([P] * 12 + [N] * 30)
        iv = p1.bootstrap_interval(u, "P1a", self.fm(3).models, 22, np.random.default_rng(0), n_boot=100)
        self.assertFalse(iv.stable)    # most resamples hold 42 units < 44

    def test_imprecise_when_interval_wider_than_positives(self):
        wide = p1.Interval(True, 0.0, (0.0, 11.0), (0.0, 1.0), (0.0, 1.0))
        self.assertTrue(p1.is_imprecise(wide, 10))
        self.assertFalse(p1.is_imprecise(p1.Interval(True, 0.0, (0.0, 10.0), (0, 1), (0, 1)), 10))
        self.assertFalse(p1.is_imprecise(p1.Interval(False, 0.2), 10))

class FinalDecisions(unittest.TestCase):
    """Dots, 28354b6 item 3: imprecision before the gate; empty and small inputs."""

    def fm(self, K=3):
        return Holdout.fm(None, K)

    def test_wide_interval_blocks_the_claim_and_the_gate(self):
        u = universe([P] * 12 + [N] * 30)
        found = p1.TestResult(5, 4, 6, 0.001, True, False)
        wide = p1.Interval(True, 0.0, (0.0, 13.0), (0.0, 13.0), (0.0, 13.0))
        with mock.patch.object(p1, "permutation_test", return_value=found) as pt, \
                mock.patch.object(p1, "bootstrap_interval", return_value=wide):
            r = p1.evaluate_holdout(u, self.fm(), np.random.default_rng(0))
        self.assertTrue(r.p1a.found)              # raw diagnostic kept
        self.assertTrue(r.imprecise)
        self.assertFalse(r.p1a_claim)
        self.assertEqual(r.p1b_state, "descriptive")
        self.assertEqual(pt.call_count, 1)        # P1b never opened

    def test_p1b_imprecision_blocks_its_claim(self):
        u = universe([P] * 12 + [N] * 30)
        found = p1.TestResult(5, 4, 6, 0.001, True, False)
        narrow = p1.Interval(True, 0.0, (2.0, 6.0), (1.0, 6.0), (2.0, 7.0))
        wide = p1.Interval(True, 0.0, (0.0, 13.0), (0.0, 13.0), (0.0, 13.0))
        with mock.patch.object(p1, "permutation_test", return_value=found), \
                mock.patch.object(p1, "bootstrap_interval", side_effect=[narrow, wide]):
            r = p1.evaluate_holdout(u, self.fm(), np.random.default_rng(0))
        self.assertTrue(r.p1a_claim)
        self.assertEqual(r.p1b_state, "tested")
        self.assertTrue(r.p1b.found and r.imprecise_p1b)
        self.assertFalse(r.p1b_claim)

    def test_all_excluded_development(self):
        empty = universe([P])
        empty = empty.take(np.array([], int))
        fm = p1.freeze(empty)
        self.assertFalse(fm.k.feasible)
        self.assertEqual(len(fm.cuts), 0)
        r = p1.evaluate_holdout(universe([P] * 12 + [N] * 30), fm, np.random.default_rng(0))
        self.assertEqual(r.status, "no feasible K")

    def test_t2_entry_below_ten_positives_is_descriptive(self):
        dev = universe([P] * 9 + [N] * 60)
        self.assertEqual(p1.freeze_t2(dev).descriptive, p1.T2_TOO_FEW_POSITIVES)
        self.assertIsNone(p1.freeze(dev).descriptive)   # the mocks' fallback path is separate
        r = p1.evaluate_holdout(universe([P] * 12 + [N] * 30), p1.freeze_t2(dev),
                                np.random.default_rng(0))
        self.assertEqual(r.status, "descriptive")
        self.assertIsNone(p1.freeze_t2(universe([P] * 10 + [N] * 60)).descriptive)

    def test_conditional_generator_is_marked_pending(self):
        with self.assertRaises(NotImplementedError):
            p1.conditional_generator_test()


if __name__ == "__main__":
    unittest.main()

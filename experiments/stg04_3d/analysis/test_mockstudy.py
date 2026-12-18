"""Tests of the mock generator and the mock-study orchestration on tiny sizes.

The plan's sizes (200 pairs, 500 holdouts, 1,000 mocks, 2,000 targets) are Config
defaults; these tests shrink them so the whole path runs in seconds.
"""
import unittest
from dataclasses import replace
from unittest import mock

import numpy as np

from experiments.stg04_3d.analysis import calibration as cal, mockgen, mockstudy as ms, p1, refit


def tiny(**kw):
    base = dict(grid=(0.0, 2.0), pilot_pairs=3, pilot_holdouts=3, scored_mocks=2,
                target_holdouts=3, n_permutations=60, n_bootstrap=40, min_distinct=10,
                max_target_discard=1.0)
    base.update(kw)
    return ms.Config(**base)


def source(seed=1, n_families=80):
    return mockgen.synthetic_source(np.random.default_rng(seed), n_families=n_families)


class TestStreams(unittest.TestCase):
    def test_roles_have_distinct_keys(self):
        self.assertEqual(len(set(ms.ROLES.values())), len(ms.ROLES))

    def test_roles_give_different_draws(self):
        keys = (2, 1, 1, 0, 0)
        draws = {r: ms.stream(7, r, *keys).random(4).tobytes() for r in ms.ROLES}
        self.assertEqual(len(set(draws.values())), len(ms.ROLES))

    def test_same_role_and_keys_reproduce(self):
        a = ms.stream(7, "pilot", 1, 2).random(5)
        b = ms.stream(7, "pilot", 1, 2).random(5)
        np.testing.assert_array_equal(a, b)

    def test_pair_index_changes_draws(self):
        self.assertFalse(np.array_equal(ms.stream(7, "scored", 1, 1, 0).random(5),
                                        ms.stream(7, "scored", 1, 1, 1).random(5)))


class TestDraw(unittest.TestCase):
    def setUp(self):
        self.src, self.laws = source(), mockgen.default_laws()

    def test_eligibility_applied_inside_the_mock(self):
        rng = np.random.default_rng(3)
        d = mockgen.draw(self.src, self.laws, mockgen.Effects(), 2000, rng)
        self.assertGreaterEqual(d.pre_exclusion_units, 2000)
        self.assertLess(len(d.universe), d.pre_exclusion_units)
        # every kept unit traces back to an eligible T2 unit: the exclusion rate matches
        frac = self.src.eligible_mask().mean()
        self.assertAlmostEqual(len(d.universe) / d.pre_exclusion_units, frac, delta=0.06)

    def test_whole_families_resampled(self):
        rng = np.random.default_rng(4)
        rows, fam = mockgen._families(self.src, 500, rng)
        for f in np.unique(fam):
            r = rows[fam == f]
            src_fam = self.src.family[r]
            self.assertEqual(len(set(src_fam)), 1)
            self.assertEqual(len(r), np.sum(self.src.family == src_fam[0]))

    def test_small_t2_law_below_20_families(self):
        small = source(n_families=12)
        d = mockgen.draw(small, self.laws, mockgen.Effects(), 300, np.random.default_rng(5))
        self.assertTrue(d.small_t2_law)
        d2 = mockgen.draw(self.src, self.laws, mockgen.Effects(), 300, np.random.default_rng(5))
        self.assertFalse(d2.small_t2_law)

    def test_bperp_independent_of_f_residual(self):
        d = mockgen.draw(self.src, self.laws, mockgen.Effects.scenario("c", 1.0, 1.0), 20000,
                         np.random.default_rng(6))
        c = np.corrcoef(d.Bperp[:, 0], d.Fresid[:, 0])[0, 1]
        self.assertLess(abs(c), 0.03)

    def test_scenario_d_sets_bf_to_zero(self):
        # same stream: B differs between (a) and (d) by exactly Fresid @ C_F
        u_a = mockgen.draw(self.src, self.laws, mockgen.Effects(), 800, np.random.default_rng(8))
        u_d = mockgen.draw(self.src, self.laws, mockgen.Effects(zero_BF=True), 800,
                           np.random.default_rng(8))
        np.testing.assert_allclose(u_a.universe.B - u_d.universe.B, u_a.Fresid @ self.laws.C_F)

    def test_effects_enter_positive_logit_only(self):
        # a large effect on F raises the positive share, not the unknown share
        n = 30000
        a = mockgen.draw(self.src, self.laws, mockgen.Effects(), n, np.random.default_rng(9)).universe
        b = mockgen.draw(self.src, self.laws, mockgen.Effects(on_F=3.0), n,
                         np.random.default_rng(9)).universe
        pos = lambda u, m: np.mean(u.outcome[m] == p1.POSITIVE)
        hi_a = a.F[:, 0] + a.F[:, 1] > np.median(a.F[:, 0] + a.F[:, 1])
        hi_b = b.F[:, 0] + b.F[:, 1] > np.median(b.F[:, 0] + b.F[:, 1])
        self.assertGreater(pos(b, hi_b) - pos(b, ~hi_b), pos(a, hi_a) - pos(a, ~hi_a) + 0.05)

    def test_constant_unknown_mode(self):
        laws = replace(self.laws, constant_unknown=0.1)
        u = mockgen.draw(self.src, laws, mockgen.Effects(), 20000, np.random.default_rng(10)).universe
        self.assertAlmostEqual(np.mean(u.outcome == p1.UNKNOWN), 0.1, delta=0.01)


def feature_laws():
    L = mockgen.default_laws()
    return {k: getattr(L, k) for k in ("A_F", "sd_eF", "sd_uF", "C_H", "C_F", "sd_eperp", "sd_uperp")}


class TestOutcomeLaw(unittest.TestCase):
    """Dots, 28354b6 item 1: one explicit conversion from the fit to the generator."""

    def setUp(self):
        rng = np.random.default_rng(20)
        self.H = np.column_stack([rng.normal(6.0, 0.4, 200), rng.normal(2.0, 1, 200),
                                  rng.normal(-1.0, 1, 200)])
        self.mean = self.H.mean(axis=0)

    def check(self, fit, u=0.0):
        law = mockgen.outcome_law(fit, self.mean)
        laws = replace(mockgen.default_laws(), **law)
        pp, pu = mockgen.outcome_probabilities(laws, self.H - self.mean, np.full(len(self.H), u))
        P = refit.predict(fit, self.H, u)
        np.testing.assert_allclose(pp, P[:, refit.POS], atol=1e-12)
        np.testing.assert_allclose(pu, P[:, refit.UNK], atol=1e-12)
        return law

    def test_codes(self):
        o = np.array([p1.NEGATIVE, p1.POSITIVE, p1.UNKNOWN, p1.UNKNOWN])
        np.testing.assert_array_equal(mockgen.encode_outcome(o), [refit.NEG, refit.POS, refit.UNK,
                                                                  refit.UNK])
        with self.assertRaises(ValueError):
            mockgen.encode_outcome(np.array([2]))

    def test_unknowns_are_not_read_as_negatives(self):
        # P1's unknown code 0 is refit's NEG code; passing P1's array directly would turn
        # every unknown into a negative. The encoded fit keeps the unknown regression.
        src, laws = source(n_families=400), mockgen.default_laws(alpha_unk=-0.5)
        u = mockgen.draw(src, laws, mockgen.Effects(), 3000, np.random.default_rng(21)).universe
        f = mockgen.fit_outcome_law(u)
        self.assertEqual(f.kind, "multinomial")
        self.assertAlmostEqual(refit.predict(f, u.H).mean(axis=0)[refit.UNK],
                               np.mean(u.outcome == p1.UNKNOWN), delta=0.02)

    def test_multinomial_at_nonzero_means(self):
        f = refit.Fit("multinomial", np.array([-3.0, 0.5, 0.2, 0.0]), np.array([-2.0, 0.1, 0.0, 0.3]),
                      0.5, 0.7)
        for u in (0.0, 1.3):
            law = self.check(f, u)
        self.assertAlmostEqual(law["alpha_pos"], -3.0 + self.mean @ [0.5, 0.2, 0.0])

    def test_scales_pass_through(self):
        f = refit.Fit("multinomial", np.array([-3.0, 0.5, 0.2, 0.0]), np.array([-2.0, 0.1, 0.0, 0.3]),
                      0.0, 0.0)
        law = self.check(f, 1.0)
        self.assertEqual((law["re_pos"], law["re_unk"]), (0.0, 0.0))
        # Dots' eded28a case: a tiny positive scale with a material unknown scale survives
        f = refit.Fit("multinomial", np.array([0.0, 0, 0, 0]), np.array([0.0, 0, 0, 0]), 0.005, 1.0)
        law = self.check(f, -1.5)
        self.assertEqual((law["re_pos"], law["re_unk"]), (0.005, 1.0))

    def test_sparse_and_constant_fits(self):
        self.check(refit.Fit("binary+constant", np.array([-1.0, 0.3, 0.0, 0.0]), None, 0.4, 0.0,
                             constant_unknown=0.02))
        self.check(refit.Fit("constant", fractions=(0.7, 0.2, 0.1)))
        self.check(refit.Fit("constant", fractions=(0.8, 0.2, 0.0), constant_unknown=0.01))

    def test_absent_reference_class_is_unusable(self):
        # eded28a item 3: a flagged constant fit with no negatives must not divide by zero
        for fr in ((0.0, 0.8, 0.2), (1.0, 0.0, 0.0), (0.8, 0.2, 0.0)):
            with self.assertRaises(mockgen.UnusableLaw, msg=fr):
                mockgen.outcome_law(refit.Fit("constant", fractions=fr), self.mean)
        self.check(refit.Fit("constant", fractions=(0.8, 0.2, 0.0), constant_unknown=0.0))

    def test_nonfinite_values_fail(self):
        with self.assertRaises(ValueError):
            mockgen.outcome_law(refit.Fit("multinomial", np.array([0.0, 1, 0, 0]),
                                          np.array([0.0, 0, 0, 0]), 0.5, float("nan")), self.mean)

    def test_t2_laws_need_every_value(self):
        src = source()
        f = refit.Fit("constant", fractions=(0.7, 0.2, 0.1))
        for missing in ("merge_lambda", "between_var", "dir_F", "dir_B"):
            kw = dict(merge_lambda=0.4, between_var=np.ones(3), dir_F=np.ones(2), dir_B=np.ones(2))
            kw[missing] = None
            with self.assertRaises(ValueError, msg=missing):
                mockgen.t2_laws(feature_laws(), f, src, **kw)
        laws = mockgen.t2_laws(feature_laws(), f, src, 0.4, np.ones(3), np.ones(2) / 2 ** .5,
                               np.ones(2) / 2 ** .5)
        self.assertEqual(laws.origin, "T2")
        self.assertEqual(laws.flags, ())

    def test_t2_between_variance_fallback_is_explicit_and_flagged(self):
        src = source()
        f = refit.Fit("constant", fractions=(0.7, 0.2, 0.1))
        laws = mockgen.t2_laws(feature_laws(), f, src, 0.4, mockgen.BETWEEN_VAR_FALLBACK,
                               np.ones(2) / 2 ** .5, np.ones(2) / 2 ** .5)
        np.testing.assert_allclose(laws.between_var, 0.25 * src.H.var(axis=0))
        self.assertTrue(any("0.25 of total variance" in x for x in laws.flags))
        with self.assertRaises(ValueError):
            mockgen.t2_laws(feature_laws(), f, src, 0.4, "guess", np.ones(2), np.ones(2))

    def test_no_synthetic_fallbacks_on_the_t2_path(self):
        small = source(n_families=12)
        t2 = replace(mockgen.default_laws(), origin="T2")
        with self.assertRaises(ValueError):           # between-family variance missing
            mockgen.draw(small, t2, mockgen.Effects(), 100, np.random.default_rng(0))
        with self.assertRaises(ValueError):           # merger rate missing
            mockgen.draw(small, replace(mockgen.default_laws(), merge_lambda=None), mockgen.Effects(),
                         100, np.random.default_rng(0))
        with self.assertRaises(ValueError):           # effect directions missing
            mockgen.draw(source(), t2, mockgen.Effects(), 100, np.random.default_rng(0))


class TestFreshHoldouts(unittest.TestCase):
    def test_discards_only_below_2k(self):
        src, laws = source(), mockgen.default_laws()
        # draws of about 54 pre-exclusion units give universes on both sides of 2K = 40
        holds, disc = ms.fresh_holdouts(src, laws, mockgen.Effects(), 54, 20, 30,
                                        np.random.default_rng(11), max_factor=50)
        self.assertIsNotNone(holds)
        self.assertTrue(all(len(u) >= 40 for u in holds))
        self.assertGreater(disc, 0.0)
        # accepted holdouts may sit below the stop floor or have few families
        self.assertTrue(any(u.n_positive < p1.STOP_FLOOR or u.n_families() < p1.MIN_FAMILIES
                            for u in holds))

    def test_returns_none_when_target_unreachable(self):
        src, laws = source(), mockgen.default_laws()
        holds, disc = ms.fresh_holdouts(src, laws, mockgen.Effects(), 20, 500, 5,
                                        np.random.default_rng(12), max_factor=3)
        self.assertIsNone(holds)
        self.assertEqual(disc, 1.0)


class TestEndToEnd(unittest.TestCase):
    def test_calibrate_with_tiny_pilots_leaves_cells_uncalibrated(self):
        cells = ms.calibrate(source(), mockgen.default_laws(), tiny()).cells
        self.assertEqual(cells[("a", "single")].status, cal.CALIBRATED)
        for key in (("b", "small"), ("b", "large"), ("c", "small"), ("c", "large"), ("d", "large")):
            self.assertEqual(cells[key].status, cal.UNCALIBRATED, key)   # 3 pairs < 100 usable
            self.assertIsNone(ms.run_cell(source(), mockgen.default_laws(), cells[key], tiny()))

    def test_calibrate_path_with_lowered_usable_minimum(self):
        with mock.patch.object(cal, "USABLE_MIN", 1):
            c = ms.calibrate(source(), mockgen.default_laws(), tiny())
        cells = c.cells
        # every grid value keeps every pair's record, usable or not
        for key, vals in c.grids.items():
            self.assertEqual(len(vals), 2, key)
            for v in vals:
                self.assertEqual(len(v.pairs), 3)
                for r in v.pairs:
                    self.assertGreater(r.seconds, 0.0)
                    if r.usable:
                        self.assertEqual(set(r.gains["P1a"]), {"g0", "gl", "gu"})
                        self.assertTrue(np.isfinite(r.discarded))
                    else:
                        self.assertTrue(r.reason)
        self.assertEqual(set(cells), {("a", "single"), ("b", "small"), ("b", "large"),
                                      ("c", "small"), ("c", "large"), ("d", "large")})
        for c in cells.values():
            self.assertIn(c.status, (cal.CALIBRATED, cal.NOT_REACHED, cal.UNCALIBRATED))

    def test_scored_cell_a_and_verdict(self):
        src, laws, cfg = source(), mockgen.default_laws(), tiny()
        res = ms.run_cell(src, laws, cal.Cell("a", "single", cal.CALIBRATED), cfg)
        self.assertEqual(res.n_mocks, cfg.scored_mocks)
        self.assertLessEqual(res.n_evaluable, res.n_mocks)
        self.assertLessEqual(res.p1b_tested, res.p1b_reaching_gate)
        cells = ms.calibrate(src, laws, cfg).cells
        results = {k: ms.run_cell(src, laws, c, cfg) for k, c in cells.items()}
        results = {k: r for k, r in results.items() if r is not None}
        v = cal.p1a_calibration(cells, results)
        self.assertEqual(v.false_claim_basis, "(a) alone")          # (d) uncalibrated at tiny sizes
        b = cal.p1b_calibration(cells, results)
        self.assertFalse(b.calibrated)

    def test_shared_targets_for_both_contrasts(self):
        # one set of target holdouts per mock: P1b's coverage uses the same draw as P1a's
        src, laws, cfg = source(), mockgen.default_laws(), tiny(target_holdouts=4)
        calls = []
        real = ms.fresh_holdouts

        def spy(*a, **k):
            calls.append(1)
            return real(*a, **k)
        with mock.patch.object(ms, "fresh_holdouts", spy):
            o = ms.scored_mock(src, laws, mockgen.Effects.scenario("c", 3.0, 3.0), cfg, (3, 2, 0))
        self.assertLessEqual(len(calls), 1)
        if o.result.p1b_state == "tested":
            self.assertEqual(len(calls), 1)

    def test_summary_counts_final_claims_not_raw_tests(self):
        found = p1.TestResult(5, 4, 6, 0.01, True, False)
        r = p1.HoldoutResult("scored", p1a=found, p1b_state="descriptive", imprecise=True,
                             p1a_claim=False, n_positive=12, n_families=25)
        s = ms.summarize([ms.MockOutcome(r)])
        self.assertEqual((s.p1a_found, s.p1a_found_raw, s.p1b_reaching_gate), (0, 1, 0))

    def test_scored_mock_reproducible(self):
        src, laws, cfg = source(), mockgen.default_laws(), tiny()
        a = ms.scored_mock(src, laws, mockgen.Effects(), cfg, (1, 0, 0))
        b = ms.scored_mock(src, laws, mockgen.Effects(), cfg, (1, 0, 0))
        self.assertEqual(a.result.status, b.result.status)
        self.assertEqual(a.covered, b.covered)


if __name__ == "__main__":
    unittest.main()

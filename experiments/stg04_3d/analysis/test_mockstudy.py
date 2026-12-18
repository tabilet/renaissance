"""Tests of the mock generator and the mock-study orchestration on tiny sizes.

The plan's sizes (200 pairs, 500 holdouts, 1,000 mocks, 2,000 targets) are Config
defaults; these tests shrink them so the whole path runs in seconds.
"""
import unittest
from dataclasses import replace
from unittest import mock

import numpy as np

from experiments.stg04_3d.analysis import calibration as cal, mockgen, mockstudy as ms, p1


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
        cells = ms.calibrate(source(), mockgen.default_laws(), tiny())
        self.assertEqual(cells[("a", "single")].status, cal.CALIBRATED)
        for key in (("b", "small"), ("b", "large"), ("c", "small"), ("c", "large"), ("d", "large")):
            self.assertEqual(cells[key].status, cal.UNCALIBRATED, key)   # 3 pairs < 100 usable
            self.assertIsNone(ms.run_cell(source(), mockgen.default_laws(), cells[key], tiny()))

    def test_calibrate_path_with_lowered_usable_minimum(self):
        with mock.patch.object(cal, "USABLE_MIN", 1):
            cells = ms.calibrate(source(), mockgen.default_laws(), tiny())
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
        cells = ms.calibrate(src, laws, cfg)
        results = {k: ms.run_cell(src, laws, c, cfg) for k, c in cells.items()}
        results = {k: r for k, r in results.items() if r is not None}
        v = cal.p1a_calibration(cells, results)
        self.assertEqual(v.false_claim_basis, "(a) alone")          # (d) uncalibrated at tiny sizes
        b = cal.p1b_calibration(cells, results)
        self.assertFalse(b.calibrated)

    def test_scored_mock_reproducible(self):
        src, laws, cfg = source(), mockgen.default_laws(), tiny()
        a = ms.scored_mock(src, laws, mockgen.Effects(), cfg, (1, 0, 0))
        b = ms.scored_mock(src, laws, mockgen.Effects(), cfg, (1, 0, 0))
        self.assertEqual(a.result.status, b.result.status)
        self.assertEqual(a.covered, b.covered)


if __name__ == "__main__":
    unittest.main()

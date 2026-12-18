"""Calibration rules of plan section 5.1, with the cases Dots asked to keep as tests
(49563f1) and the further boundaries of a0f8f7a item 1."""
import unittest

from experiments.stg04_3d.analysis import calibration as cal
from experiments.stg04_3d.analysis.binom import cutoff, upper_tail
from fractions import Fraction

GOOD_COV = {"g0": 0.90, "gl": 0.91, "gu": 0.89}


def gv(coef, n_usable, mean, n_infeasible=0, n_pairs=200):
    incs = tuple([mean] * n_usable)
    infs = tuple([True] * n_infeasible + [False] * (n_usable - n_infeasible))
    return cal.GridValue(coef, n_pairs, incs, infs)


def passing(n_tested=1000, found=10, cov=GOOD_COV):
    return cal.CellResults(1000, 950, 30, n_tested, n_tested, n_tested, found, dict(GOOD_COV),
                           dict(cov) if cov is not None else None, 0.0, 0.0)


def cell(sc, size, status=cal.CALIBRATED, inf=0.0, coef=(1.0,)):
    return cal.Cell(sc, size, status, coef, (3.0,), 200, inf)


class Cutoffs(unittest.TestCase):
    def test_c_of_n(self):
        self.assertEqual(cutoff(1000), 66)
        self.assertEqual(cutoff(200), 17)

    def test_tails_quoted_in_the_plan(self):
        self.assertAlmostEqual(float(upper_tail(1000, 67)), 0.0106, places=4)
        self.assertAlmostEqual(float(upper_tail(1000, 68)), 0.0074, places=4)
        self.assertLessEqual(upper_tail(200, 19), Fraction(1, 100))
        self.assertGreater(upper_tail(200, 18), Fraction(1, 100))


class Usability(unittest.TestCase):
    """Dots 49563f1 case 1: 99 usable pairs of 200 against 100."""

    def test_99_unusable_100_usable(self):
        self.assertFalse(gv(1.0, 99, 5.0).usable)
        self.assertTrue(gv(1.0, 100, 5.0).usable)

    def test_99_makes_the_cell_uncalibrated(self):
        status, v = cal.choose([gv(0.0, 99, 9.0), gv(1.0, 99, 9.0)], 3.0)
        self.assertEqual((status, v), (cal.UNCALIBRATED, None))

    def test_joint_recheck_uses_the_same_rule(self):
        b = cell("b", "small")
        vals = [gv(1.0, 150, 4.0)]
        for n, expect in ((99, cal.UNCALIBRATED), (100, cal.CALIBRATED)):
            rc = cal.Recheck(200, (4.0,) * n, (4.0,) * n, (False,) * n)
            self.assertEqual(cal.cell_c("small", b, vals, rc, 3.0).status, expect)

    def test_no_usable_grid_value(self):
        c = cal.single_cell("b", "small", [gv(c, 0, 0.0) for c in range(12)], 3.0)
        self.assertEqual(c.status, cal.UNCALIBRATED)
        self.assertFalse(c.feasible)
        self.assertFalse(c.draws_scored_mocks)


class Choice(unittest.TestCase):
    def test_smallest_reaching_value(self):
        status, v = cal.choose([gv(2.0, 150, 4.0), gv(1.0, 150, 3.0), gv(0.0, 150, 1.0)], 3.0)
        self.assertEqual((status, v.coef), (cal.CALIBRATED, 1.0))

    def test_fallback_greatest_mean_smallest_on_ties(self):
        status, v = cal.choose([gv(0.0, 150, 1.0), gv(2.0, 150, 2.5), gv(1.0, 150, 2.5)], 3.0)
        self.assertEqual((status, v.coef), (cal.NOT_REACHED, 1.0))

    def test_unusable_value_never_chosen(self):
        status, v = cal.choose([gv(0.0, 150, 1.0), gv(1.0, 99, 9.0)], 3.0)
        self.assertEqual((status, v.coef), (cal.NOT_REACHED, 0.0))


class Increments(unittest.TestCase):
    """Dots 49563f1 case 2: each increment is checked on its own."""

    def test_p1a_reaching_cannot_carry_p1b(self):
        b = cell("b", "small")
        rc = cal.Recheck(200, (5.0,) * 150, (2.0,) * 150, (False,) * 150)
        c = cal.cell_c("small", b, [gv(1.0, 150, 3.5)], rc, 3.0)
        self.assertEqual(c.status, cal.NOT_REACHED)

    def test_p1b_reaching_cannot_carry_p1a(self):
        b = cell("b", "small")
        rc = cal.Recheck(200, (2.0,) * 150, (5.0,) * 150, (False,) * 150)
        self.assertEqual(cal.cell_c("small", b, [gv(1.0, 150, 3.5)], rc, 3.0).status, cal.NOT_REACHED)

    def test_total_room_alone_is_not_enough(self):
        # total of 7 over H exceeds 6, but P1b's own increment is 1
        b = cell("b", "small")
        rc = cal.Recheck(200, (6.0,) * 150, (1.0,) * 150, (False,) * 150)
        self.assertEqual(cal.cell_c("small", b, [gv(1.0, 150, 3.5)], rc, 3.0).status, cal.NOT_REACHED)


class Dependent(unittest.TestCase):
    def test_b_uncalibrated_makes_c_uncalibrated(self):
        b = cal.Cell("b", "large", cal.UNCALIBRATED)
        c = cal.cell_c("large", b, [gv(1.0, 150, 9.0)], None, 6.0)
        self.assertEqual(c.status, cal.UNCALIBRATED)
        self.assertIn("(b) uncalibrated", c.marks)

    def test_b_not_reached_carries_into_c(self):
        b = cal.Cell("b", "small", cal.NOT_REACHED, (1.0,), (2.0,), 150, 0.0)
        rc = cal.Recheck(200, (5.0,) * 150, (5.0,) * 150, (False,) * 150)
        c = cal.cell_c("small", b, [gv(1.0, 150, 5.0)], rc, 3.0)
        self.assertEqual(c.status, cal.NOT_REACHED)
        self.assertIn("(b) target not reached", c.marks)

    def test_d_uncalibrated_rests_p1a_on_a_alone(self):
        cells = {("a", "single"): cell("a", "single"), ("d", "large"): cal.Cell("d", "large", cal.UNCALIBRATED)}
        v = cal.p1a_calibration(cells, {("a", "single"): passing()})
        self.assertEqual(v.false_claim_basis, "(a) alone")
        self.assertTrue(v.usable)


class Infeasible(unittest.TestCase):
    def test_exactly_20_percent_is_not_infeasible(self):
        c = cal.single_cell("b", "small", [gv(1.0, 100, 4.0, n_infeasible=20)], 3.0)
        self.assertFalse(c.infeasible)
        self.assertTrue(c.feasible)

    def test_above_20_percent_is_infeasible(self):
        c = cal.single_cell("b", "small", [gv(1.0, 100, 4.0, n_infeasible=21)], 3.0)
        self.assertTrue(c.infeasible)
        self.assertFalse(c.feasible)
        self.assertTrue(c.draws_scored_mocks)   # kept for false claims and evaluability

    def test_k3_cannot_hold_plus_6(self):
        self.assertTrue(cal.pair_infeasible(3, 50.0, 0.0, 6.0))
        self.assertFalse(cal.pair_infeasible(3, 50.0, 0.0, 3.0))


def p1b_cells(b_small, b_large, c_small, c_large):
    return {("b", "small"): b_small, ("b", "large"): b_large,
            ("c", "small"): c_small, ("c", "large"): c_large}


class P1bCalibration(unittest.TestCase):
    def all_ok(self):
        cells = p1b_cells(cell("b", "small"), cell("b", "large"), cell("c", "small"), cell("c", "large"))
        results = {k: passing() for k in cells}
        return cells, results

    def test_all_passing(self):
        self.assertTrue(cal.p1b_calibration(*self.all_ok()).calibrated)

    def test_regression_49563f1_k4_zero_baseline(self):
        """Dots' exact case: K = 4, no baseline recoveries. (b) can hold +3 but neither
        (c) size can hold both increments; with every feasible (b) check passing, P1b
        stays descriptive and P1a stays independently assessable."""
        K, e_pos, e_base = 4, 40.0, 0.0
        self.assertFalse(cal.pair_infeasible(K, e_pos, e_base, 3.0))          # (b) small
        self.assertTrue(cal.pair_infeasible(K, e_pos, e_base, 6.0))           # (b) large
        self.assertTrue(cal.pair_infeasible(K, e_pos, e_base, (3.0, 3.0)))    # (c) small
        self.assertTrue(cal.pair_infeasible(K, e_pos, e_base, (6.0, 6.0)))    # (c) large
        n = 150
        b_small = cal.single_cell("b", "small", [gv(1.0, n, 3.2)], 3.0)
        b_large = cal.single_cell("b", "large", [gv(1.0, n, 3.5, n_infeasible=n)], 6.0)
        rc_s = cal.Recheck(200, (3.2,) * n, (3.1,) * n, (True,) * n)
        rc_l = cal.Recheck(200, (3.2,) * n, (0.5,) * n, (True,) * n)
        c_small = cal.cell_c("small", b_small, [gv(1.0, n, 3.1)], rc_s, 3.0)
        c_large = cal.cell_c("large", b_large, [gv(1.0, n, 0.5)], rc_l, 6.0)
        self.assertTrue(b_small.feasible)
        self.assertFalse(b_large.feasible)
        self.assertFalse(c_small.feasible)
        self.assertFalse(c_large.feasible)
        cells = p1b_cells(b_small, b_large, c_small, c_large)
        results = {k: passing() for k in cells}
        v = cal.p1b_calibration(cells, results)
        self.assertFalse(v.calibrated)
        self.assertIn("no feasible size in (c)", v.reason)
        cells_a = dict(cells)
        cells_a[("a", "single")] = cell("a", "single")
        cells_a[("d", "large")] = cell("d", "large")
        res_a = dict(results)
        res_a[("a", "single")] = passing()
        res_a[("d", "large")] = passing()
        # P1a's verdict does not depend on P1b's
        self.assertTrue(cal.p1a_calibration({k: v for k, v in cells_a.items() if k[0] in "ad"},
                                            res_a).usable)

    def test_no_feasible_b(self):
        cells, results = self.all_ok()
        cells[("b", "small")] = cell("b", "small", inf=0.5)
        cells[("b", "large")] = cal.Cell("b", "large", cal.UNCALIBRATED)
        v = cal.p1b_calibration(cells, results)
        self.assertFalse(v.calibrated)
        self.assertIn("no feasible size in (b)", v.reason)

    def test_infeasible_b_vetoes_above_cutoff(self):
        """Dots 49563f1 case 3, first half."""
        cells, results = self.all_ok()
        cells[("b", "large")] = cell("b", "large", inf=0.5)
        results[("b", "large")] = passing(n_tested=200, found=18)
        v = cal.p1b_calibration(cells, results)
        self.assertFalse(v.calibrated)
        self.assertIn("veto", v.reason)

    def test_infeasible_b_within_cutoff_adds_nothing(self):
        """Dots 49563f1 case 3, second half: within c(n) it neither vetoes nor supplies
        coverage; with no other feasible (b) size, P1b stays descriptive."""
        cells, results = self.all_ok()
        cells[("b", "large")] = cell("b", "large", inf=0.5)
        results[("b", "large")] = passing(n_tested=200, found=17)
        self.assertTrue(cal.p1b_calibration(cells, results).calibrated)
        cells[("b", "small")] = cell("b", "small", inf=0.5)
        v = cal.p1b_calibration(cells, results)
        self.assertFalse(v.calibrated)
        self.assertIn("no feasible size in (b)", v.reason)

    def test_missing_required_coverage(self):
        cells, results = self.all_ok()
        results[("c", "large")] = passing(cov=None)
        v = cal.p1b_calibration(cells, results)
        self.assertFalse(v.calibrated)
        self.assertIn("coverage unavailable", v.reason)

    def test_n_199_against_200_per_feasible_size(self):
        for sc in "bc":
            for size in ("small", "large"):
                cells, results = self.all_ok()
                results[(sc, size)] = passing(n_tested=199, found=0)
                self.assertFalse(cal.p1b_calibration(cells, results).calibrated, (sc, size))
                results[(sc, size)] = passing(n_tested=200, found=0)
                self.assertTrue(cal.p1b_calibration(cells, results).calibrated, (sc, size))

    def test_false_claims_in_b_at_a_feasible_size(self):
        cells, results = self.all_ok()
        results[("b", "small")] = passing(n_tested=200, found=18)
        self.assertFalse(cal.p1b_calibration(cells, results).calibrated)
        results[("b", "small")] = passing(n_tested=200, found=17)
        self.assertTrue(cal.p1b_calibration(cells, results).calibrated)

    def test_coverage_failure_at_one_feasible_size(self):
        cells, results = self.all_ok()
        results[("c", "small")] = passing(cov={"g0": 0.90, "gl": 0.86, "gu": 0.90})
        self.assertFalse(cal.p1b_calibration(cells, results).calibrated)


class Coverage(unittest.TestCase):
    def test_band_and_unstable(self):
        self.assertTrue(cal.coverage_ok({"g0": 0.87, "gl": 0.93, "gu": 0.9}, 0.0))
        self.assertFalse(cal.coverage_ok({"g0": 0.869, "gl": 0.9, "gu": 0.9}, 0.0))
        self.assertFalse(cal.coverage_ok(GOOD_COV, 0.11))
        self.assertTrue(cal.coverage_ok(GOOD_COV, 0.10))
        self.assertIsNone(cal.coverage_ok(None, 0.0))


class P1aCalibration(unittest.TestCase):
    def test_false_claims_66_of_1000(self):
        cells = {("a", "single"): cell("a", "single"), ("d", "large"): cell("d", "large")}
        ok = cal.CellResults(1000, 900, 66, coverage=dict(GOOD_COV))
        bad = cal.CellResults(1000, 900, 67, coverage=dict(GOOD_COV))
        self.assertTrue(cal.p1a_calibration(cells, {k: ok for k in cells}).usable)
        self.assertFalse(cal.p1a_calibration(cells, {("a", "single"): ok, ("d", "large"): bad}).usable)

    def test_evaluability_80_percent(self):
        cells = {("a", "single"): cell("a", "single")}
        self.assertTrue(cal.p1a_calibration(cells, {("a", "single"): cal.CellResults(
            1000, 800, 0, coverage=dict(GOOD_COV))}).usable)
        self.assertFalse(cal.p1a_calibration(cells, {("a", "single"): cal.CellResults(
            1000, 799, 0, coverage=dict(GOOD_COV))}).usable)

    def test_infeasible_cell_left_out_of_coverage(self):
        cells = {("a", "single"): cell("a", "single"), ("b", "large"): cell("b", "large", inf=0.5)}
        res = {("a", "single"): passing(), ("b", "large"): cal.CellResults(1000, 900, 300, coverage=None)}
        self.assertTrue(cal.p1a_calibration(cells, res).usable)


class MainRunModes(unittest.TestCase):
    """Dots, 396161f item 1: the generator may replace a failed permutation test only;
    it never clears failed coverage or evaluability."""

    good = cal.P1aVerdict(True, (), "(a) and (d)")
    yes, no = cal.P1bVerdict(True, ""), cal.P1bVerdict(False, "no feasible (b)")
    D = {"P1a": "descriptive", "P1b": "descriptive"}

    def test_failed_calibration_without_a_working_fallback_is_descriptive(self):
        bad = cal.P1aVerdict(False, ("false claims in a",), "(a) and (d)")
        self.assertEqual(cal.main_run_modes(bad, self.yes), self.D)
        self.assertEqual(cal.main_run_modes(self.good, self.no), {"P1a": "claimable", "P1b": "descriptive"})
        self.assertEqual(cal.main_run_modes(self.good, self.yes), {"P1a": "claimable", "P1b": "claimable"})

    def test_coverage_failure_is_not_rescued_by_the_generator(self):
        bad = cal.P1aVerdict(False, ("coverage in ('b', 'small')",), "(a) and (d)")
        self.assertEqual(cal.main_run_modes(bad, self.yes, conditional_generator_passed=True), self.D)

    def test_evaluability_failure_is_not_rescued(self):
        bad = cal.P1aVerdict(False, ("evaluability in ('a', 'single')",), "(a) and (d)")
        self.assertEqual(cal.main_run_modes(bad, self.yes, conditional_generator_passed=True), self.D)

    def test_combined_failure_is_not_rescued(self):
        bad = cal.P1aVerdict(False, ("false claims in a", "coverage in ('c', 'large')"), "(a) and (d)")
        self.assertEqual(cal.main_run_modes(bad, self.yes, conditional_generator_passed=True), self.D)

    def test_permutation_only_failure_is_eligible(self):
        bad = cal.P1aVerdict(False, ("false claims in a", "false claims in d"), "(a) and (d)")
        self.assertTrue(cal.rescuable_by_generator(bad))
        self.assertEqual(cal.main_run_modes(bad, self.yes, conditional_generator_passed=True),
                         {"P1a": "claimable", "P1b": "claimable"})
        self.assertEqual(cal.main_run_modes(bad, self.no, conditional_generator_passed=True),
                         {"P1a": "claimable", "P1b": "descriptive"})
        self.assertEqual(cal.main_run_modes(bad, self.yes), self.D)       # generator not passed

    def test_reasons_match_p1a_calibration(self):
        # the prefixes the rule reads are the ones p1a_calibration writes
        cells = {("a", "single"): cal.Cell("a", "single", cal.CALIBRATED)}
        r = cal.CellResults(1000, 1000, 100, coverage={"g0": .9, "gl": .9, "gu": .9})
        v = cal.p1a_calibration(cells, {("a", "single"): r})
        self.assertEqual(v.reasons, ("false claims in a",))
        self.assertTrue(cal.rescuable_by_generator(v))
        r2 = cal.CellResults(1000, 1000, 10, coverage={"g0": .5, "gl": .9, "gu": .9})
        v2 = cal.p1a_calibration(cells, {("a", "single"): r2})
        self.assertFalse(cal.rescuable_by_generator(v2))

    def test_t2_floor_overrides_everything(self):
        self.assertEqual(cal.main_run_modes(self.good, self.yes, t2_floor_met=False), self.D)


class BothStagesKept(unittest.TestCase):
    """Dots, 28354b6 item 4: a (c) grid that only reached its fallback stays "target not
    reached" even when the fresh recheck reaches both targets."""

    def test_fallback_mark_survives_a_reaching_recheck(self):
        b = cal.Cell("b", "small", cal.CALIBRATED, (1.0,), (3.4,), 150, 0.0)
        grid = [cal.GridValue(c, 200, (m,) * 150, (False,) * 150) for c, m in ((0.5, 2.6), (1.0, 2.9))]
        rc = cal.Recheck(200, (3.1,) * 150, (3.1,) * 150, (False,) * 150)
        c = cal.cell_c("small", b, grid, rc, 3.0)
        self.assertEqual(c.status, cal.NOT_REACHED)
        self.assertTrue(any("(c) grid: target not reached" in m for m in c.marks))
        self.assertAlmostEqual(c.achieved[0], 3.1)
        self.assertAlmostEqual(c.achieved[1], 3.1)


if __name__ == "__main__":
    unittest.main()

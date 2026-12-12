"""Tests that the number check passes on the draft and catches planted errors."""

import unittest

from experiments.m21 import check_numbers as cn


def draft():
    with open(cn.DRAFT) as f:
        return f.read()


class CheckNumbers(unittest.TestCase):
    def test_draft_passes(self):
        r = cn.check()
        self.assertEqual(r["problems"], [])
        self.assertGreater(r["table1_values"], 150)
        self.assertGreater(r["counts"]["source"], 250)
        self.assertGreater(r["claims"], 15)

    def planted(self, old, new):
        text = draft()
        self.assertIn(old, text)
        return cn.check(text.replace(old, new, 1))["problems"]

    def test_wrong_prose_value(self):
        self.assertTrue(self.planted("spans 381-fold", "spans 380-fold"))

    def test_wrong_range_end(self):
        self.assertTrue(self.planted("seeds are 0.0088 to", "seeds are 0.0089 to"))

    def test_wrong_table_cell(self):
        self.assertTrue(self.planted("47.5 / 1,517 / 5,383 | 78.2", "47.5 / 1,517 / 5,393 | 78.2"))

    def test_table_cell_rounded_to_hundreds(self):
        # Dots' finding: 5,383 printed as 5,400 used to pass as "rounded to the hundred".
        self.assertTrue(self.planted("47.5 / 1,517 / 5,383 | 78.2", "47.5 / 1,517 / 5,400 | 78.2"))

    def test_missing_sink_value(self):
        self.assertTrue(self.planted("47.5 / 1,517 / 5,383 | 78.2", "47.5 / 1,517 | 78.2"))

    def test_wrong_cell_count(self):
        self.assertTrue(self.planted("| 78.2 | all but outer shell |\n| `T200`",
                                     "| 78.2 | all but outer shell | |\n| `T200`"))

    def test_wrong_count(self):
        self.assertTrue(self.planted("but 9 of the 19 seeded", "but 8 of the 19 seeded"))

    def test_wrong_spelled_count(self):
        self.assertTrue(self.planted("in all five pairs", "in all six pairs"))

    def test_unchecked_spelled_counts(self):
        problems = self.planted("## Limitations", "## Limitations\n\nThirteen more, eighteen, and one.")
        for w in ("thirteen", "eighteen", "one"):
            self.assertTrue(any(f"'{w}' is not checked" in p for p in problems), w)

    def test_swapped_run_name(self):
        # Dots' finding: a run name swapped outside a checked snippet went unnoticed.
        self.assertTrue(self.planted("36,308 M☉ (`M76000`)", "36,308 M☉ (`n1e5`)"))

    def test_swapped_run_name_in_halo_pair(self):
        self.assertTrue(self.planted("`n1e3` 0.058 M☉", "`n1e5` 0.058 M☉"))

    def test_broken_bound(self):
        self.assertTrue(self.planted("within 5.1% at", "within 5.0% at"))

    def test_unchecked_number(self):
        problems = self.planted("## Limitations", "## Limitations\n\nAbout 42 more clouds.")
        self.assertTrue(any("'42' is not checked" in p for p in problems))

    def test_unknown_code_span(self):
        problems = self.planted("## Limitations", "## Limitations\n\nSee `fake_run`.")
        self.assertTrue(any("`fake_run`" in p for p in problems))

    def test_broken_link(self):
        self.assertTrue(self.planted("(../experiments/m21/plan.json)", "(../experiments/m21/plan2.json)"))

    def test_rounding_rule(self):
        self.assertTrue(cn.half_unit("53,100", 53141.8, 100))
        self.assertFalse(cn.half_unit("53,100", 53141.8))
        self.assertFalse(cn.half_unit("5,400", 5383.0))
        self.assertFalse(cn.half_unit("0.022", 0.02251))
        self.assertTrue(cn.half_unit("5 × 10⁻⁶", 5.16e-6))
        self.assertFalse(cn.half_unit("2.44 × 10¹¹", 2.4451e11))


if __name__ == "__main__":
    unittest.main()

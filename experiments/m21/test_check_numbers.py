"""Tests that the number check passes on the draft and catches planted errors."""

import os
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
        self.assertGreater(r["registry_values"], 200)

    def planted(self, old, new):
        text = draft()
        self.assertIn(old, text)
        return cn.check(text.replace(old, new, 1))["problems"]

    def test_wrong_prose_value(self):
        self.assertTrue(self.planted("spans 381-fold", "spans 380-fold"))

    def test_wrong_range_end(self):
        self.assertTrue(self.planted("a seed of 0.0088 to", "a seed of 0.0089 to"))

    def test_wrong_table_cell(self):
        self.assertTrue(self.planted("47.5 / 1,517 / 5,383 | 78.2", "47.5 / 1,517 / 5,393 | 78.2"))

    def test_wrong_count(self):
        self.assertTrue(self.planted("but 9 of the 19 seeded", "but 8 of the 19 seeded"))

    def test_broken_bound(self):
        self.assertTrue(self.planted("within 5.1% at", "within 5.0% at"))

    def test_unchecked_number(self):
        problems = self.planted("## Limitations", "## Limitations\n\nAbout 42 more clouds.")
        self.assertTrue(any("'42' is not checked" in p for p in problems))

    def test_broken_link(self):
        self.assertTrue(self.planted("(../experiments/m21/plan.json)", "(../experiments/m21/plan2.json)"))

    def test_rounding_rule(self):
        self.assertTrue(cn.half_unit("53,100", 53141.8))
        self.assertFalse(cn.half_unit("0.022", 0.02251))
        self.assertTrue(cn.half_unit("5 × 10⁻⁶", 5.16e-6))
        self.assertFalse(cn.half_unit("2.44 × 10¹¹", 2.4451e11))


if __name__ == "__main__":
    unittest.main()

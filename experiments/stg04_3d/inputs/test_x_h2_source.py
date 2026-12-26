"""The recorded initial x_H2: unit conversion, range, and its use as an Enzo input."""
import math
import unittest

from experiments.stg04_3d.inputs import gas_state, x_h2_source as S


class XH2Source(unittest.TestCase):
    def test_per_baryon_to_per_h_nucleus(self):
        # n_b / n_H = 1 + Y / (4 (1 - Y)); Y = 0.245 gives 1.08113
        self.assertAlmostEqual(S.per_h_nucleus(1.0), 1 + 0.245 / (4 * 0.755), places=12)
        self.assertEqual(S.per_h_nucleus(1.0, Y=0.0), 1.0)
        with self.assertRaises(ValueError):
            S.per_h_nucleus(1.0, Y=1.0)

    def test_record_is_ordered_and_cited(self):
        r = S.record()
        self.assertEqual(r["z"], 200.0)
        self.assertLess(r["x_h2_low"], r["x_h2"])
        self.assertLess(r["x_h2"], r["x_h2_high"])
        self.assertEqual(r["unit"], "n_H2 / n_H")
        self.assertIn("arXiv:1211.3319", r["source"])
        self.assertIn("Figure 2", r["source"])
        # the readings agree with each other within the stated half range
        a, b = S.LOG10_READINGS
        self.assertLessEqual(abs(a - b) / 2, S.READING_HALF_RANGE_DEX)

    def test_axis_check_matches_the_text(self):
        read, text = S.LOG10_AXIS_CHECK
        self.assertAlmostEqual(text, math.log10(6.3e-7), places=2)
        per_h = math.log10(S.per_h_nucleus(10.0 ** read))      # compared per H nucleus
        self.assertLess(abs(per_h - text), 0.05)

    def test_value_is_an_accepted_enzo_input(self):
        r = S.record()
        h = 0.674
        om, ob = (0.0224 + 0.120) / h ** 2, 0.0224 / h ** 2
        s = gas_state.enzo_settings(400.0, 2e-4, r["x_h2"], om, ob, h)
        self.assertGreater(float(s["CosmologySimulationInitialFractionH2I"]), 0.0)


if __name__ == "__main__":
    unittest.main()

"""Run python3 -B test_cooling_rule.py from this directory."""
import csv
import math
from pathlib import Path
import unittest

from cooling_rule import Parcel, transfer
from transfer_demo import DEFAULT, rows


class RuleTest(unittest.TestCase):
    def test_seed_and_formation(self):
        initial = Parcel(100, 500, 1e-4)
        self.assertTrue(initial.state(100)[2])
        self.assertFalse(initial.state(99)[2])
        self.assertFalse(Parcel(100, 500, 9e-5).state(100)[2])
        a = initial.step(2, 1e-5, 0.5, 0, 0)
        b = initial.step(1, 1e-5, 0.5, 0, 0).step(1, 1e-5, 0.5, 0, 0)
        self.assertAlmostEqual(a.f, 1e-4 / math.e + 2e-5 * (1 - 1 / math.e))
        self.assertAlmostEqual(a.f, b.f)
        self.assertAlmostEqual(initial.step(2, 1e-5, 0, 0, 0).f, 1.2e-4)

    def test_compression_and_reheating(self):
        p = Parcel(100, 200, 1e-4)
        self.assertAlmostEqual(p.state(800)[0], 800)
        self.assertFalse(p.state(800)[2])
        cold = p.step(1, 0, 0, 0, 80)
        self.assertTrue(cold.state(800)[2])
        self.assertFalse(cold.step(0, 0, 0, 10, 0).state(800)[2])

    def test_transfer(self):
        self.assertAlmostEqual(transfer(0.2, 0.3, 1, 2, 0.5), 0.5 * math.exp(-0.6))
        self.assertEqual(transfer(0.4, 0, 0.4, 0, 0.6), 0.6)
        self.assertIsNone(transfer(None, 0.2, 1, 1, 1))
        self.assertIsNone(transfer(0.2, 1.1, 1, 1, 1))
        for bad in (-1, math.nan, 1.1):
            with self.assertRaises(ValueError):
                transfer(0.2, 0.3, 1, 1, bad)

    def test_reference_and_limits(self):
        with (DEFAULT / "by_speed.csv").open() as stream:
            ref = {(r["profile"], int(r["speed"]), r["axis"], float(r["lambda"])): r
                   for r in csv.DictReader(stream)
                   if r["profile"] in ("narrow", "upstream") and r["speed"] in ("1", "3")}
        results = list(rows(DEFAULT))
        self.assertEqual(len(results), 288)
        for profile, speed, axis, solver, b, rate, count, lo, hi, delta, advance in results:
            self.assertEqual(count, 6)
            self.assertAlmostEqual(float(hi) - float(lo), float(delta), places=9)
            if b == 0 and rate > 0:
                key = "hit" if solver == "coupled" else solver
                self.assertAlmostEqual(float(delta), float(ref[profile, speed, axis, rate][key]), 10)
            if profile == "upstream" or speed == 1 or b == 0.4:
                self.assertEqual(float(advance), 0)
            if profile == "upstream" or speed == 1 or b == 0.4 or rate == 0:
                self.assertEqual(float(delta), 0)

    def test_saved_table(self):
        with Path(__file__).with_name("transfer.csv").open() as stream:
            table = list(csv.reader(stream))[1:]
        self.assertEqual(table, [list(map(str, r)) for r in rows(DEFAULT)])


if __name__ == "__main__":
    unittest.main()

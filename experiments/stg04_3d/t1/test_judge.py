"""T1's judging scripts on synthetic outputs that pass and that fail each test."""
import unittest

import numpy as np

from experiments.stg04_3d.t1 import judge as j


class Floor(unittest.TestCase):
    def test_1_floor_acts(self):
        p, own = np.array([2.0, 1.0, 3.0]), np.array([1.0, 1.0, 3.0])
        self.assertTrue(j.floor_acts(p, own, np.array([1, 0, 0]), np.array([True, False, False]))[0])
        self.assertFalse(j.floor_acts(p, own, np.array([0, 0, 0]), np.array([True, False, False]))[0])
        self.assertFalse(j.floor_acts(own, own, np.zeros(3), np.zeros(3, bool))[0])

    def test_2_control(self):
        self.assertTrue(j.no_floor_control(np.zeros(4), np.zeros(4, bool))[0])
        self.assertFalse(j.no_floor_control(np.array([0, 0.1]), np.zeros(2, bool))[0])

    def test_3_unchanged_hydro(self):
        a = {"density": np.ones(5), "energy": np.full(5, 2.0)}
        self.assertTrue(j.unchanged_hydro(a, {k: v.copy() for k, v in a.items()})[0])
        b = {"density": np.ones(5) * (1 + 1e-9), "energy": np.full(5, 2.0)}
        self.assertFalse(j.unchanged_hydro(b, a)[0])

    def test_4_and_5_conservation_and_leakage(self):
        self.assertTrue(j.phi_mass_conserved([1.0, 1.0, 1.0 + 1e-14])[0])
        self.assertFalse(j.phi_mass_conserved([1.0, 1.001])[0])
        lk = j.leakage(np.array([0.9, 0.2, 0.7]), np.array([1.0, 2.0, 3.0]),
                       np.array([True, True, False]), 0.5, 2.0)
        self.assertAlmostEqual(lk, 0.5)

    def test_6_7_identical(self):
        a = {"phi": np.arange(3.0), "flags": np.array([1, 0, 1])}
        self.assertTrue(j.identical(a, {k: v.copy() for k, v in a.items()})[0])
        self.assertFalse(j.identical(a, {"phi": np.arange(3.0), "flags": np.array([1, 1, 0])})[0])

    def test_8_pulse(self):
        self.assertTrue(j.pulse_traced([True, True])[0])
        self.assertFalse(j.pulse_traced([True, False])[0])

    def test_9_missed_mass_and_acceptance(self):
        m = np.array([50.0, 30.0, 0.5, 19.5])
        ok, frac = j.missed_affected_mass(100.0, np.array([0.9, 0.8, 0.1, 0.9]),
                                          np.array([False, False, False, True]), m, 0.5)
        self.assertTrue(ok)
        self.assertAlmostEqual(frac, 0.005)
        ok, frac = j.missed_affected_mass(100.0, np.array([0.9, 0.1, 0.1, 0.9]),
                                          np.zeros(4, bool), m, 0.5)
        self.assertFalse(ok)
        self.assertTrue(j.patch_accepted([True] * 8, 0.01))
        self.assertFalse(j.patch_accepted([True] * 7 + [False], 0.0))
        self.assertFalse(j.patch_accepted([True] * 8, 0.0101))


class Tracers(unittest.TestCase):
    def test_pancake(self):
        q = np.linspace(0, 1, 64, endpoint=False)
        k = 2 * np.pi
        x = j.zeldovich_positions(q, 0.5, 1.0, k)
        self.assertTrue(j.pancake(x + 0.05 / 256, x, 1 / 256)[0])
        self.assertFalse(j.pancake(x + 0.2 / 256, x, 1 / 256)[0])

    def test_periodic_crossing(self):
        self.assertTrue(j.periodic_crossing([1, 2, 3], [3, 1, 2])[0])
        self.assertFalse(j.periodic_crossing([1, 2, 3], [1, 2, 2])[0])
        self.assertFalse(j.periodic_crossing([1, 2, 3], [1, 2])[0])

    def test_streaming_decay(self):
        a = np.array([1 / 201, 1 / 151, 1 / 101])
        self.assertTrue(j.streaming_decay(5.9 * a[0] / a, a)[0])
        self.assertFalse(j.streaming_decay(5.9 * a[0] / a * np.array([1, 1, 1.02]), a)[0])


if __name__ == "__main__":
    unittest.main()

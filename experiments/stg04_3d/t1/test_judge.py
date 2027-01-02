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

    def test_9_counts_only_the_floored_material(self):
        # Dots, 0054989 item 7: 100 units floored; a 10-unit cell holding 0.5 affected units,
        # with phi < phi_c and no flagged tracer, misses 0.5%, not 10%
        cell_mass = np.array([10.0, 40.0, 60.0])
        colour = np.array([0.05, 1.0, 59.5 / 60])
        aff = j.affected_mass_from_colour(colour, cell_mass)
        ok, frac = j.missed_affected_mass(100.0, aff, np.array([0.1, 0.9, 0.9]),
                                          np.array([False, True, True]), 0.5)
        self.assertTrue(ok)
        self.assertAlmostEqual(frac, 0.005)

    def test_9_adding_pristine_gas_changes_nothing(self):
        aff = np.array([0.5, 40.0, 59.5])
        phi, flag = np.array([0.1, 0.9, 0.9]), np.array([False, True, True])
        base = j.missed_affected_mass(100.0, aff, phi, flag, 0.5)[1]
        # pristine gas mixes into the first cell: its mass grows, its colour falls, the
        # floored material it holds does not change
        cell = np.array([10.0, 40.0, 60.0])
        aff2 = j.affected_mass_from_colour(aff / (cell + [990.0, 0, 0]), cell + [990.0, 0, 0])
        self.assertAlmostEqual(j.missed_affected_mass(100.0, aff2, phi, flag, 0.5)[1], base)
        # and a wholly pristine extra cell adds nothing
        out = j.missed_affected_mass(100.0, np.append(aff, 0.0), np.append(phi, 0.0),
                                     np.append(flag, False), 0.5)[1]
        self.assertAlmostEqual(out, base)

    def test_9_limit_is_inclusive(self):
        phi, flag = np.array([0.1, 0.9]), np.array([False, False])
        self.assertTrue(j.missed_affected_mass(100.0, np.array([1.0, 99.0]), phi, flag, 0.5)[0])
        self.assertFalse(j.missed_affected_mass(100.0, np.array([1.0001, 98.9999]), phi, flag, 0.5)[0])

    def test_9_needs_the_total_colour_recovered(self):
        # Dots, b31a858 item 7: half the colour lost (to outflow, say) cannot pass as a small
        # missed fraction
        phi, flag = np.array([0.1, 0.9]), np.array([False, True])
        self.assertTrue(j.colour_recovered(np.array([0.5, 99.0]), 100.0)[0])
        ok, frac = j.missed_affected_mass(100.0, np.array([0.5, 49.5]), phi, flag, 0.5)
        self.assertFalse(ok)
        self.assertAlmostEqual(frac, 0.005)
        self.assertEqual(j.colour_recovered(np.array([0.5, 49.5]), 100.0), (False, 0.5))
        # carried through final acceptance: the failed recovery cannot pass on its fraction
        # (Dots, acf95f1 item 5)
        self.assertFalse(j.patch_accepted([True] * 8, (ok, frac)))
        with self.assertRaises(ValueError):
            j.patch_accepted([True] * 8, frac)           # a bare fraction is refused

    def test_9_refuses_inconsistent_inputs(self):
        with self.assertRaises(ValueError):
            j.missed_affected_mass(100.0, np.array([60.0, 50.0]), np.zeros(2), np.zeros(2, bool), 0.5)
        with self.assertRaises(ValueError):
            j.affected_mass_from_colour(np.array([1.2]), np.array([1.0]))

    def test_acceptance_needs_eight_explicit_booleans(self):
        self.assertTrue(j.patch_accepted([True] * 8, (True, 0.01)))
        self.assertFalse(j.patch_accepted([True] * 7 + [False], (True, 0.0)))
        self.assertFalse(j.patch_accepted([True] * 8, (True, 0.0101)))
        for bad in ([], [True] * 7, [True] * 9, [(False, 0.3)] * 8, [1] * 8, [True] * 7 + [(True, 1)]):
            with self.assertRaises(ValueError, msg=repr(bad)):
                j.patch_accepted(bad, (True, 0.0))
        self.assertTrue(j.patch_accepted(list(np.ones(8, bool)), (True, 0.0)))


class ReviewCases(unittest.TestCase):
    """Dots b3ca2cb, 5521021 and 2acd7d6: shared faces and the crossing flags."""

    def test_shared_face_conservation(self):
        ok, v = j.shared_face_conservation([1.0, 1.0, 1.0], [0, 0, 0], [[0, 0.5], [1.0], [0.2]])
        self.assertTrue(ok)
        self.assertFalse(j.shared_face_conservation([1.0, 1.01], [0, 0], [[0.5], [0.5]])[0])
        # mass added by zero clipping is accounted for, but itself limited
        self.assertTrue(j.shared_face_conservation([1.0, 1.0 + 1e-14], [0, 1e-14], [[0.5], [0.5]])[0])
        self.assertFalse(j.shared_face_conservation([1.0, 1.001], [0, 0.001], [[0.5], [0.5]])[0])
        self.assertFalse(j.shared_face_conservation([1.0, 1.0], [0, 0], [[0.5], [1.2]])[0])

    def test_shared_face_refuses_missing_evidence(self):
        for bad in (([1.0, 1.0], [0, 0], [[]]),               # no samples (Dots' case)
                    ([1.0, 1.0], [0, 0], [[0.5], []]),          # a state without samples
                    ([1.0, 1.0], [0, 0], [[0.5]]),              # fewer states than masses
                    ([1.0, 1.0], [1e-14, 2e-14], [[0.5], [0.5]]),   # clipping not from 0
                    ([1.0, 1.0, 1.0], [0, 2e-14, 1e-14], [[0.5]] * 3),  # decreasing
                    ([1.0], [0], [[0.5]]), ([0.0, 0.0], [0, 0], [[0], [0]]),
                    ([1.0, float("nan")], [0, 0], [[0.5], [0.5]])):
            with self.assertRaises(ValueError, msg=str(bad)):
                j.shared_face_conservation(*bad)
        ok, v = j.shared_face_conservation([1.0, 1.0], None, [[0.5], [0.5]])
        self.assertIsNone(ok)                          # unverified, never a pass
        self.assertFalse(v["verified"])

    def test_crossing_flags_need_the_expected_set(self):
        self.assertTrue(j.crossing_flags([7], [7], [7], [7], [])[0])
        # three agreeing empty sets fail when the crossing tracer must be flagged
        ok, v = j.crossing_flags([7], [], [], [], [])
        self.assertFalse(ok)
        self.assertEqual(v["with_extra"]["missing"], [7])
        self.assertFalse(j.crossing_flags([7], [7], [7, 9], [7, 9], [])[0])   # an output added one
        self.assertFalse(j.crossing_flags([7], [7], [7], [], [])[0])          # lost on reload
        self.assertFalse(j.crossing_flags([7], [7], [7], [7], [3])[0])        # clean control flagged
        with self.assertRaises(ValueError):
            j.crossing_flags([], [], [], [], [])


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

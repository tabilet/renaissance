"""A1 tests: clock, output grid and keys (plan sections 1 and 2)."""
import tempfile
import unittest

import numpy as np

from experiments.stg04_3d.common import clock, grid, keys


class Clock(unittest.TestCase):
    def test_integrator_matches_closed_form_without_radiation(self):
        c = clock.Cosmology(radiation=False)
        for z in (0.0, 15.0, 30.0, 200.0):
            self.assertAlmostEqual(clock.age_myr(z, c) / clock.age_myr_matter_lambda(z, c), 1.0,
                                   places=10)

    def test_plan_ages(self):
        # Dots, a0f8f7a item 3: about 268 and 245 Myr are ages; about 99 Myr at z = 30.
        self.assertAlmostEqual(clock.age_myr(30.0), 98.9, delta=0.5)
        self.assertAlmostEqual(clock.age_myr(16.0), 244.8, delta=0.5)
        self.assertAlmostEqual(clock.age_myr(15.0), 268.2, delta=0.5)

    def test_elapsed_segment_two(self):
        self.assertAlmostEqual(clock.age_myr(15.0) - clock.age_myr(30.0), 169.3, delta=0.5)
        self.assertAlmostEqual(clock.age_myr(16.0) - clock.age_myr(30.0), 145.9, delta=0.5)

    def test_radiation_lowers_age_slightly(self):
        self.assertLess(clock.age_myr(30.0), clock.age_myr(30.0, clock.Cosmology(radiation=False)))

    def test_inverse(self):
        for z in (15.0, 17.3, 30.0, 200.0):
            self.assertAlmostEqual(clock.redshift_at_age(clock.age_myr(z)), z, places=6)

    def test_omegas(self):
        c = clock.PLAN
        self.assertAlmostEqual(c.omega_m, 0.1424 / 0.674 ** 2, places=12)
        self.assertAlmostEqual(c.omega_m + c.omega_r + c.omega_l, 1.0, places=14)


class Grid(unittest.TestCase):
    def test_counts_on_the_plan_grid(self):
        # The plan says "about 155" (A) and "about 135" (B); the exact counts are recorded here.
        self.assertEqual(sum(s.kind == "transient" for s in grid.schedule("A")), 153)
        self.assertEqual(sum(s.kind == "transient" for s in grid.schedule("B")), 132)

    def test_transient_points_are_on_the_grid_before_the_endpoint(self):
        t0 = clock.age_myr(30.0)
        for opt in "AB":
            t_end = clock.age_myr(grid.ENDPOINT_Z[opt])
            for s in grid.schedule(opt):
                if s.kind == "transient":
                    self.assertAlmostEqual(s.t_myr, t0 + s.k * 1.1, places=9)
                    self.assertTrue(t0 < s.t_myr < t_end)

    def test_endpoint_is_the_last_save_and_kept(self):
        for opt, z in (("A", 15.0), ("B", 16.0)):
            last = grid.schedule(opt)[-1]
            self.assertEqual((last.kind, last.z), ("kept", z))

    def test_kept_saves_are_distinct_extra_saves(self):
        for opt in "AB":
            self.assertGreater(grid.min_kept_separation(opt), grid.MIN_SEPARATION_MYR)
            kept = [s.z for s in grid.schedule(opt) if s.kind == "kept"]
            self.assertEqual(tuple(sorted(kept, reverse=True)), grid.KEPT_Z[opt])

    def test_fallbacks_are_subsets_and_keep_every_kept_save(self):
        for opt in "AB":
            base = {s.k for s in grid.schedule(opt, "i") if s.kind == "transient"}
            t22 = clock.age_myr(22.0)
            for comb in ("ii", "iii", "iv"):
                sub = grid.schedule(opt, comb)
                ks = {s.k for s in sub if s.kind == "transient"}
                self.assertTrue(ks <= base)
                self.assertEqual([s.z for s in sub if s.kind == "kept"],
                                 [s.z for s in grid.schedule(opt) if s.kind == "kept"])
                if comb in ("iii", "iv"):
                    self.assertTrue(all(k % 4 == 0 for k in ks))
                if comb in ("ii", "iv"):
                    self.assertTrue(all(s.t_myr >= t22 for s in sub if s.kind == "transient"))

    def test_coincident_saves_are_refused(self):
        with self.assertRaises(ValueError):
            grid.check_distinct([grid.Save(10.0, "transient", 1), grid.Save(10.0, "kept")])


class Keys(unittest.TestCase):
    def test_order_and_hash(self):
        self.assertLess(keys.DumpKey(1.0, 5), keys.DumpKey(1.0, 6))
        with tempfile.NamedTemporaryFile() as f:
            f.write(b"abc")
            f.flush()
            self.assertEqual(keys.sha256_file(f.name),
                             "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
        self.assertEqual(keys.unit_hash(7), keys.unit_hash("7"))


if __name__ == "__main__":
    unittest.main()

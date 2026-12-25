import unittest
from experiments.stg04_3d.driver import memory_budget as mb

GiB = 2 ** 30


class Budget(unittest.TestCase):
    def test_per_particle_figures(self):
        self.assertEqual(mb.particle_bytes(), 72)
        self.assertEqual(mb.SORT_EXTRA_BYTES, 16)
        self.assertEqual(mb.write_peak(1 * GiB, 10, 0, 15, ranks=1), 1 * GiB + 160)
        self.assertEqual(mb.write_peak(1 * GiB, 10, 100, 15, ranks=8), 1 * GiB + 880 + 15 * 8 * 100)

    def test_planned_run_size(self):
        # 256^3 DM + 256^3 tracers, all on the top grid in the worst case; 262^3 cells with ghosts
        n, cells = 2 * 256 ** 3, 262 ** 3
        extra = mb.write_peak(0, n, cells, 15, ranks=8)
        self.assertAlmostEqual(extra / GiB, (88 * n + 15 * 8 * cells) / GiB)
        self.assertLess(extra / GiB, 5.0)                          # about 4.9 GiB worst case
        self.assertEqual(mb.launch_problems(22 * GiB, [1.5 * GiB] * 8, n, cells, 15), [])
        self.assertTrue(mb.launch_problems(22 * GiB, [2.0 * GiB] * 8, n, cells, 15))

    def test_refuses_without_measurements(self):
        self.assertTrue(mb.launch_problems(22 * GiB, [], 10, 10, 15))
        self.assertTrue(mb.launch_problems(0, [GiB], 10, 10, 15))


if __name__ == "__main__":
    unittest.main()

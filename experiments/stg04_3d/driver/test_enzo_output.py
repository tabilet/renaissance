"""Enzo's dumps around a StopCPUTime stop (Dots 0e0ce31 item 2), modelled from the source."""
import unittest

from experiments.stg04_3d.driver import enzo_output as eo
from experiments.stg04_3d.driver import gates


def trace(times, start=0.0, redshift_at=()):
    out, t = [], start
    for k, d in enumerate(times):
        t += d
        out.append(eo.Cycle(cpu_after=t, last=d, redshift_targets=1 if k in redshift_at else 0))
    return out


class StopDumps(unittest.TestCase):
    def test_dots_near_limit_case_writes_while_running(self):
        # 86,250 s accumulated and a 100 s cycle: a dump at 86,350 while the run continues
        cs = [eo.Cycle(86250.0, 100.0), eo.Cycle(86350.0, 100.0), eo.Cycle(86450.0, 100.0)]
        dumps, stop = eo.dumps_written(cs, 86400.0)
        self.assertEqual(stop, 2)
        self.assertEqual(dumps, [(0, "cpu"), (1, "cpu"), (2, "cpu")])   # three, not one

    def test_stopping_cycle_with_a_coincident_redshift(self):
        cs = trace([1000.0] * 90, redshift_at=(86,))
        dumps, stop = eo.dumps_written(cs, 86400.0)
        self.assertEqual(stop, 86)
        self.assertEqual([d for d in dumps if d[0] == 86], [(86, "cpu"), (86, "redshift")])
        self.assertIn((85, "cpu"), dumps)

    def test_a_cpu_stop_always_writes_its_own_dump(self):
        # on the stopping cycle CPUTime >= StopCPUTime, so the CPU-time rule fires and the
        # final writer never runs
        cs = [eo.Cycle(100.0, 1.0), eo.Cycle(201.0, 101.0)]
        dumps, stop = eo.dumps_written(cs, 200.0)
        self.assertEqual((stop, dumps), (1, [(1, "cpu")]))

    def test_bound_covers_varying_cycles(self):
        import random
        rng = random.Random(3)
        for _ in range(200):
            times = [rng.uniform(50.0, 400.0) for _ in range(400)]
            dumps, stop = eo.dumps_written(trace(times), 86400.0)
            n = sum(1 for d in dumps if d[1] == "cpu")
            self.assertLessEqual(n, eo.max_cpu_dumps(50.0, 400.0))
        self.assertEqual(eo.max_cpu_dumps(100.0, 100.0), 3)
        with self.assertRaises(ValueError):
            eo.max_cpu_dumps(0.0, 1.0)

    def test_resume_from_the_latest_verified_and_prefer_the_redshift_dump(self):
        dumps = [(85, "cpu", "DD0010"), (86, "cpu", "DD0011"), (86, "redshift", "RD0004")]
        self.assertEqual(eo.resume_from(dumps, {"DD0010", "DD0011", "RD0004"})[2], "RD0004")
        self.assertEqual(eo.resume_from(dumps, {"DD0010", "DD0011"})[2], "DD0011")
        self.assertEqual(eo.resume_from(dumps, {"DD0010"})[2], "DD0010")   # newer ones unverified
        with self.assertRaises(ValueError):
            eo.resume_from(dumps, set())

    PH = eo.Phases(startup_s=900.0, compute_s=300.0, post_sample_s=60.0, write_s=200.0,
                   verify_s=400.0, basis="bound")

    def test_budget_covers_the_full_stop_path(self):
        # worst case within the bounds: steady cycles, near-limit CPU dumps on the cycles before
        # the stop, and a redshift dump on the cycle before and on the stopping cycle itself
        b = eo.stop_budget(self.PH, redshift_per_cycle_max=1)
        self.assertEqual(b.basis, "hard bound")
        worst = 0.0
        for offset in range(0, 300, 7):
            times = [float(offset + 1)] + [300.0] * 400
            _, k, _ = eo.simulate_chunk(self.PH, b.stop_s, times, ())
            for rc in ((), (k,), (k - 1, k)):
                wall, k2, n = eo.simulate_chunk(self.PH, b.stop_s, times, rc)
                self.assertEqual(k2, k)
                self.assertEqual(n, 1 + (k in rc))        # the stop's CPU dump, and its redshift
                worst = max(worst, wall)
                self.assertTrue(eo.checkpoint_in_time(wall), (offset, rc, wall))
        self.assertLessEqual(worst, b.worst_wall_s)
        self.assertGreater(worst, 86400.0 - 2000.0)        # the budget is not idle
        # a stop that ignores the phases after the sample misses the interval
        naive = int(86400 - self.PH.startup_s - self.PH.compute_s - self.PH.write_s)
        wall, _, _ = eo.simulate_chunk(self.PH, naive, [300.0] * 400, ())
        self.assertFalse(eo.checkpoint_in_time(wall))

    def test_measured_phases_give_an_allowance_with_headroom(self):
        m = eo.Phases(900.0, 300.0, 60.0, 200.0, 400.0, basis="measured")
        a = eo.stop_budget(m, 1)
        self.assertEqual(a.basis, "measured allowance")
        self.assertLess(a.stop_s, eo.stop_budget(self.PH, 1).stop_s)
        with self.assertRaises(ValueError):
            eo.stop_budget(m, 1, headroom=0.9)
        with self.assertRaises(ValueError):
            eo.stop_budget(eo.Phases(85000.0, 3000.0, 0.0, 0.0, 0.0, "bound"), 1)
        with self.assertRaises(ValueError):
            eo.stop_budget(eo.Phases(0.0, 1.0, 0.0, 0.0, 0.0, "guess"), 1)

    def test_fill_segment1_stop(self):
        from experiments.stg04_3d.params import generator as g
        text = g.enzo_file(g.segment1(g.MAIN), g.MAIN)
        filled, b = eo.fill_segment1_stop(text, self.PH)
        self.assertIn(f"StopCPUTime                                  = {b.stop_s}\n", filled)
        with self.assertRaises(ValueError):
            eo.fill_segment1_stop(filled, self.PH)

    def test_space_for_the_generation_retained_at_a_stop(self):
        # redshift dumps counted from the chunk's own targets over the near-limit window
        targets = [10.0, 10.4, 10.9, 20.0, 30.0]
        n_cpu = eo.max_cpu_dumps(250.0, 300.0)
        self.assertEqual(eo.max_targets_in_window(targets, window=1.0), 3)
        self.assertEqual(eo.max_targets_in_window(targets, window=0.3), 1)
        self.assertEqual(eo.max_targets_in_window([], window=5.0), 0)
        need = gates.stop_space_needed(dump_bytes=4e10, cpu_dumps=n_cpu,
                                       redshift_dumps=eo.max_targets_in_window(targets, 1.0),
                                       previous_generation_bytes=8e10)
        self.assertEqual(need, 4e10 * (n_cpu + 3) + 8e10)
        with self.assertRaises(ValueError):
            gates.stop_space_needed(0.0, 3, 1, 0.0)
        with self.assertRaises(ValueError):
            gates.stop_space_needed(1.0, -1, 1, 0.0)

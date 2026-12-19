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

    def test_segment1_stop_leaves_margin_for_the_24_hour_interval(self):
        s = eo.segment1_stop(longest_cycle_s=300.0, write_s=200.0)
        self.assertEqual(s, 86400 - 1000)
        cs = trace([300.0] * 400)
        dumps, stop = eo.dumps_written(cs, s)
        self.assertLess(cs[stop].cpu_after + 200.0, 86400.0)              # stop and write in time
        with self.assertRaises(ValueError):
            eo.segment1_stop(50000.0, 0.0)

    def test_fill_segment1_stop(self):
        from experiments.stg04_3d.params import generator as g
        text = g.enzo_file(g.segment1(g.MAIN), g.MAIN)
        filled = eo.fill_segment1_stop(text, 600.0, 300.0)
        self.assertIn("StopCPUTime                                  = 84600\n", filled)
        with self.assertRaises(ValueError):
            eo.fill_segment1_stop(filled, 600.0, 300.0)

    def test_reserve(self):
        sz = gates.Sizes(transient=10.0, retained=12.0)
        self.assertEqual(gates.stop_dumps_reserve(sz, 7, 3), 10.0 * 7 * 4)
        with self.assertRaises(ValueError):
            gates.stop_dumps_reserve(sz, -1, 3)

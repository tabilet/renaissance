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
        every = {"DD0010", "DD0011", "RD0004"}
        self.assertEqual(eo.resume_from(dumps, {"DD0010", "DD0011", "RD0004"}, every)[2], "RD0004")
        self.assertEqual(eo.resume_from(dumps, {"DD0010", "DD0011"}, every)[2], "DD0011")
        self.assertEqual(eo.resume_from(dumps, {"DD0010"}, every)[2], "DD0010")   # newer ones unverified
        with self.assertRaises(ValueError):
            eo.resume_from(dumps, set(), every)

    def test_resume_only_from_restartable_checkpoints(self):
        # a near-limit CPU-time dump (85) is written after the rebuild; only the stopping
        # cycle's dumps (86) are checkpoints, and a newer ordinary sample is never chosen
        dumps = [(80, "final", "DD0009"), (85, "cpu", "DD0010"), (86, "cpu", "DD0011"),
                 (86, "redshift", "RD0004"), (90, "redshift", "RD0005")]
        verified = {"DD0009", "DD0010", "DD0011", "RD0004", "RD0005"}
        ck = {"DD0009", "DD0011", "RD0004"}
        self.assertEqual(eo.resume_from(dumps, verified, ck)[2], "RD0004")
        # the stop's dumps failed verification: the previous checkpoint stays, not DD0010
        self.assertEqual(eo.resume_from(dumps, {"DD0009", "DD0010", "RD0005"}, ck)[2], "DD0009")
        with self.assertRaises(ValueError):                  # nothing restartable verified
            eo.resume_from(dumps, {"DD0010", "RD0005"}, ck)
        with self.assertRaises(ValueError):                  # same cycle, different phase
            eo.resume_from(dumps, verified, {"DD0009", "DD0011"})

    def test_launch_check(self):
        ok = "InitialCycleNumber = 5\nStg04CheckpointPhase = 1\nStg04CheckpointReason = 3\n"
        self.assertEqual(eo.launch_check(ok), [])
        self.assertTrue(eo.launch_check(ok + "Stg04RestartProbe = 1\n"))        # probe override
        self.assertTrue(eo.launch_check(ok + "Stg04CheckpointPhase = 1\n"))     # duplicate
        self.assertTrue(eo.launch_check("Stg04CheckpointPhase = 1\n"))          # no reason
        self.assertTrue(eo.launch_check(ok.replace("Reason = 3", "Reason = 7")))  # unknown reason
        self.assertTrue(eo.launch_check(ok.replace("Phase = 1", "Phase = 0")))    # a sample
        self.assertTrue(eo.launch_check("InitialCycleNumber = 5\n"))           # another build

    def test_checkpoint_phase_from_the_parameter_file(self):
        self.assertTrue(eo.is_checkpoint({"Stg04CheckpointPhase": "1", "Stg04CheckpointReason": "3"}))
        self.assertFalse(eo.is_checkpoint({"Stg04CheckpointPhase": "0", "Stg04CheckpointReason": "0"}))
        self.assertFalse(eo.is_checkpoint({"Stg04CheckpointPhase": "1", "Stg04CheckpointReason": "0"}))
        self.assertFalse(eo.is_checkpoint({"Stg04CheckpointPhase": "1", "Stg04CheckpointReason": "9"}))
        self.assertFalse(eo.is_checkpoint({}))               # a dump from another build
        self.assertEqual(eo.checkpoint_phase({}), (None, None))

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
        be = eo.stop_budget(eo.Phases(120.0, 30.0, 10.0, 60.0, 90.0, "estimated"), 1)
        bm = eo.stop_budget(eo.Phases(120.0, 30.0, 10.0, 60.0, 90.0, "measured"), 1)
        self.assertEqual(be.basis, "estimated allowance")       # labelled as what it is
        self.assertEqual((be.stop_s, be.worst_wall_s), (bm.stop_s, bm.worst_wall_s))
        with self.assertRaises(ValueError):
            eo.stop_budget(eo.Phases(120.0, 30.0, 10.0, 60.0, 90.0, "guessed"), 1)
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
        # T3: the two-hour cap is the budget's limit, so StopCPUTime is well under 7200
        t3 = g.enzo_file(g.segment1(g.VARIANTS["T3"]), g.VARIANTS["T3"])
        quick = eo.Phases(120.0, 30.0, 10.0, 60.0, 90.0, "bound")
        _, b3 = eo.fill_segment1_stop(t3, quick)
        self.assertEqual(b3.stop_s, eo.stop_budget(quick, 1, 7200.0).stop_s)
        self.assertLess(b3.stop_s, 7200 - 120)
        self.assertLessEqual(b3.worst_wall_s, 7200.0)
        # an outer budget shorter than the cap shortens the interval
        _, bo = eo.fill_segment1_stop(text, self.PH, limit_s=50000.0)
        self.assertEqual(bo.stop_s, eo.stop_budget(self.PH, 1, 50000.0).stop_s)

    def test_stop_reserve_uses_frozen_sizes_and_fails_closed(self):
        # redshift dumps counted from the chunk's own targets over the near-limit window
        targets = [10.0, 10.4, 10.9, 20.0, 30.0]
        n_cpu = eo.max_cpu_dumps(250.0, 300.0)
        self.assertEqual(eo.max_targets_in_window(targets, window=1.0), 3)
        self.assertEqual(eo.max_targets_in_window(targets, window=0.3), 1)
        self.assertEqual(eo.max_targets_in_window([], window=5.0), 0)
        # Dots' sixth review: the latest dump (8) is smaller than the frozen next-dump size (12)
        # and the previous generation is still held; the gate composes the stop reserve with the
        # frozen sizes, the retained reserves and the 20 GB floor, and fails closed
        from experiments.stg04_3d.driver.test_driver import saves
        sz = gates.Sizes(transient=12.0, retained=12.0)
        stops = gates.StopPlan(n_stops=3, cpu_dumps=2)
        self.assertEqual(gates.stop_reserve(sz, stops, True), 12.0 * (2 + 1))
        self.assertEqual(gates.stop_reserve(sz, gates.StopPlan(1, 2), True), 24.0)
        self.assertEqual(gates.stop_reserve(sz, gates.StopPlan(1, 2, False), True), 36.0)
        self.assertEqual(gates.stop_reserve(sz, stops, False), 12.0 * 3 * 2)
        base = gates.launch_requirement(saves(), sz, True)
        need = gates.launch_requirement(saves(), sz, True, stops=stops)
        self.assertEqual(need - base, 36.0)
        latest_dump_estimate = 8.0 * (2 + 1)                    # what the old helper would add
        free = base + latest_dump_estimate + 1.0
        self.assertFalse(gates.launch_gate(saves(), sz, free, True, stops=stops)[0])
        self.assertTrue(gates.launch_gate(saves(), sz, need, True, stops=stops)[0])
        with self.assertRaises(ValueError):
            gates.stop_reserve(sz, gates.StopPlan(-1, 2), True)

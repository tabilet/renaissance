"""The driver on fake Enzo and fake passes: every T2 driver and failure case of plan §4, and
Dots' further injections (a0f8f7a item 4). Restart loading is the stand-in loader; the real
restart check is T1's and T2's."""
import os
import shutil
import tempfile
import unittest

import numpy as np

from experiments.stg04_3d.common.grid import Save
from experiments.stg04_3d.common.keys import DumpKey
from experiments.stg04_3d.driver import chain, dumps, fakes, gates, watcher
from experiments.stg04_3d.driver.store import CRASH_POINTS, Divergence, RecordStore


def saves():
    s = [Save(100.0, "transition", 0, 30.0)]
    s += [Save(100.0 + 1.1 * k, "transient", k) for k in range(1, 5)]
    s += [Save(105.0, "kept", -1, 22.0)]
    s += [Save(100.0 + 1.1 * k, "transient", k) for k in range(5, 7)]
    s += [Save(108.0, "kept", -1, 16.0)]
    return sorted(s, key=lambda x: x.t_myr)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_driver(self, enzo=None, red=None, ref=None, cfg=None, delete=None, probe=None):
        self.enzo = enzo or fakes.FakeEnzo(os.path.join(self.tmp, "run"))
        self.red = red or fakes.FakePass("reducer")
        self.ref = ref or fakes.FakePass("reference")
        d = chain.Driver(saves(), os.path.join(self.tmp, "work"), self.enzo, self.red, self.ref, cfg,
                         delete, memory_probe=probe)
        self.d = d
        return d.run()

    def pauses(self, res, word):
        return [e for e in res.events if e[0] == "pause" and word in e[1]]


class NormalRun(Base):
    def test_endpoint_and_files(self):
        r = self.run_driver()
        self.assertEqual(r.status, "endpoint reached")
        self.assertEqual(r.failures, 0)
        self.assertEqual(len(r.deleted), 6)                       # every transient
        self.assertEqual(sorted(s.kind for s in r.retained), ["kept", "kept", "transition"])
        self.assertLessEqual(r.max_transient_on_disk, 2)
        self.assertEqual(r.not_reached, [])
        for s in r.deleted:
            self.assertFalse(os.path.exists(self.enzo.path(s)))

    def test_records_agree_in_both_stores(self):
        self.run_driver()
        for fn in os.listdir(self.d.store_red.root):
            if fn.endswith(".json"):
                self.assertEqual(self.d.store_red.read(fn[:-5]), self.d.store_ref.read(fn[:-5]))


class SlowAndKilledPasses(Base):
    def test_slow_reducer_enzo_waits_nothing_deleted_early(self):
        r = self.run_driver(red=fakes.FakePass("reducer", hours=3.0))
        self.assertEqual(r.status, "endpoint reached")
        self.assertGreater(r.stall_h, 0)
        names = [e for e in r.events if e[0] in ("deleted",)]
        self.assertEqual(len(names), 6)
        for s in r.deleted:
            self.assertTrue(self.d.state[self.enzo.path(s)]["agree"])

    def test_reducer_killed_mid_dump(self):
        r = self.run_driver(red=fakes.FakePass("reducer", kill_on={2}))
        self.assertTrue(self.pauses(r, "process"))
        self.assertEqual((r.status, r.failures), ("endpoint reached", 0))

    def test_reference_killed_and_stalled(self):
        for kw in ({"kill_on": {1}}, {"stall_on": {3}}):
            r = self.run_driver(ref=fakes.FakePass("reference", **kw))
            self.assertTrue(self.pauses(r, "process"), kw)
            self.assertEqual(r.status, "endpoint reached", kw)
            shutil.rmtree(self.tmp)
            os.makedirs(self.tmp)

    def test_disagreement_holds_the_dump_and_keeps_evidence(self):
        r = self.run_driver(ref=fakes.FakePass("reference", disagree_on={1}))
        self.assertTrue(self.pauses(r, "process"))
        ev = os.listdir(os.path.join(self.d.store_ref.root, "evidence"))
        self.assertTrue(ev)
        self.assertEqual(r.status, "endpoint reached")

    def test_persistent_disagreement_is_a_failure(self):
        r = self.run_driver(ref=fakes.FakePass("reference", disagree_on={1, 2}))
        self.assertEqual(r.failures, 1)
        self.assertEqual(r.status, "endpoint reached")

    def test_reference_memory_counts_in_the_watcher(self):
        s = watcher.Sample(0, 40, 6, 9, 500, 0)
        self.assertEqual(watcher.stop_reason(s, 64), "memory above 85% of RAM")   # 55 > 54.4
        self.assertIsNone(watcher.stop_reason(watcher.Sample(0, 40, 6, 0, 500, 0), 64))


class EnzoFailures(Base):
    def test_killed_mid_chunk_resumes_from_last_verified(self):
        r = self.run_driver(enzo=fakes.FakeEnzo(os.path.join(self.tmp, "run"), crash_on={2}))
        self.assertEqual((r.status, r.failures), ("endpoint reached", 1))
        self.assertTrue(any(f.endswith(".partial") for f in os.listdir(self.d.evidence)))
        self.assertTrue(any(e[0] == "retry from last verified dump" for e in r.events))

    def test_second_failure_ends_the_run(self):
        r = self.run_driver(enzo=fakes.FakeEnzo(os.path.join(self.tmp, "run"), crash_on={2, 5}))
        self.assertEqual(r.status, "second failure")
        self.assertTrue(r.not_reached)

    def test_deletion_that_does_not_complete_starts_no_chunk(self):
        enzo = fakes.FakeEnzo(os.path.join(self.tmp, "run"))
        r = self.run_driver(enzo=enzo, delete=fakes.failing_delete)
        self.assertEqual(r.status, "second failure")
        self.assertTrue(self.pauses(r, "delete"))
        self.assertEqual(r.deleted, [])
        # chunk 1 and 2 ran (the first transient is only deleted before chunk 3); no more
        self.assertEqual(enzo.started, 2)


class Corruption(Base):
    INJECTORS = {"missing dataset": (dumps.inject_missing_dataset, 2),
                 "truncated file": (dumps.inject_truncated_file, 2),
                 "overwritten bytes": (dumps.inject_overwritten_bytes, 3),
                 "bit flip": (dumps.inject_bit_flip, 3),
                 "swapped flags": (dumps.inject_swapped_flags, 3)}

    def test_each_injection_fails_verification(self):
        rng = np.random.default_rng(0)
        for name, (inj, step) in self.INJECTORS.items():
            p = os.path.join(self.tmp, name.replace(" ", "_"))
            dumps.write_dump(p, {0: dumps.make_grid(rng, flagged=(1, 3))}, DumpKey(1.0, 1))
            self.assertTrue(dumps.verify(p).ok, name)
            inj(p)
            v = dumps.verify(p)
            self.assertFalse(v.ok, name)
            self.assertEqual(v.step, step, (name, v.reason))

    def test_bit_flip_and_swap_still_read_and_restart(self):
        rng = np.random.default_rng(1)
        for inj in (dumps.inject_bit_flip, dumps.inject_swapped_flags):
            p = os.path.join(self.tmp, inj.__name__)
            dumps.write_dump(p, {0: dumps.make_grid(rng, flagged=(1, 3))}, DumpKey(1.0, 1))
            before = dumps.restart_load(p)
            inj(p)
            after = dumps.restart_load(p)          # still reads and restarts
            self.assertEqual(before["n"], after["n"])
            self.assertEqual(len(before["flagged"]), len(after["flagged"]))

    def test_read_back_mode_cannot_catch_write_corruption(self):
        rng = np.random.default_rng(2)
        p = os.path.join(self.tmp, "rb")
        dumps.write_dump(p, {0: dumps.make_grid(rng)}, DumpKey(1.0, 1))
        dumps.inject_bit_flip(p)
        self.assertFalse(dumps.verify(p, dumps.MODE_WRITE_TIME).ok)
        self.assertTrue(dumps.verify(p, dumps.MODE_READ_BACK).ok)

    def test_each_injection_pauses_the_driver_in_a_run(self):
        for name, (inj, step) in self.INJECTORS.items():
            enzo = fakes.FakeEnzo(os.path.join(self.tmp, "run"), corrupt_on={1: inj})
            r = self.run_driver(enzo=enzo)
            self.assertTrue(self.pauses(r, "verify"), name)
            self.assertEqual(r.failures, 1, name)
            self.assertEqual(r.status, "endpoint reached", name)
            self.assertEqual(self.d.cfg.mode, dumps.MODE_WRITE_TIME, name)   # never downgraded
            shutil.rmtree(self.tmp)
            os.makedirs(self.tmp)


class Duplicates(Base):
    def test_identical_is_unchanged_different_keeps_both(self):
        st = RecordStore(os.path.join(self.tmp, "s"))
        self.assertEqual(st.commit("k", {"a": 1}), "written")
        self.assertEqual(st.commit("k", {"a": 1}), "unchanged")
        with self.assertRaises(Divergence):
            st.commit("k", {"a": 2})
        self.assertEqual(st.read("k"), {"a": 1})
        self.assertTrue(os.path.exists(os.path.join(self.tmp, "s", "aside", "k.json")))

    def test_divergent_reprocessing_in_a_run(self):
        # the first transient dump is corrupted, so its chunk is rerun and the transition
        # dump is processed again; the reducer's second record of it differs
        enzo = fakes.FakeEnzo(os.path.join(self.tmp, "run"), corrupt_on={0: dumps.inject_bit_flip})
        r = self.run_driver(enzo=enzo, red=fakes.FakePass("reducer", disagree_on={1}))
        self.assertTrue(any(e[0] == "divergence" for e in r.events))
        self.assertTrue(os.listdir(os.path.join(self.d.store_red.root, "aside")))
        self.assertEqual(r.status, "endpoint reached")


class InterruptedCommit(Base):
    def test_each_crash_point_recovers_with_evidence(self):
        for point in CRASH_POINTS:
            st = RecordStore(os.path.join(self.tmp, point))
            st.crash_at = point
            with self.assertRaises(Exception):
                st.commit("dump1", {"x": 1})
            redo = st.recover()
            if point == "after_hash":
                self.assertEqual(redo, set())        # fully committed before the crash
                self.assertTrue(st.exists("dump1"))
            else:
                self.assertEqual(redo, {"dump1"})
                self.assertTrue(os.listdir(os.path.join(st.root, "evidence")))
                self.assertEqual(st.commit("dump1", {"x": 1}), "written")

    def test_interrupted_commit_in_a_run_deletes_nothing_early(self):
        enzo = fakes.FakeEnzo(os.path.join(self.tmp, "run"))
        self.enzo = enzo
        d = chain.Driver(saves(), os.path.join(self.tmp, "work"), enzo, fakes.FakePass("reducer"),
                         fakes.FakePass("reference"))
        d.store_red.crash_at = "after_rename"
        r = d.run()
        self.assertTrue(any(e[0] == "commit interrupted" for e in r.events))
        self.assertTrue(os.listdir(os.path.join(d.store_red.root, "evidence")))
        self.assertEqual(r.status, "endpoint reached")
        for s in r.deleted:
            self.assertTrue(d.state[enzo.path(s)]["agree"])


class Gates(Base):
    def test_no_t2_pass_and_no_waiver_holds_transients(self):
        r = self.run_driver(cfg=chain.Config(t2_full_cadence_passed=False))
        self.assertEqual(r.deleted, [])
        self.assertEqual(len(r.held), 6)
        self.assertEqual(r.status, "endpoint reached")

    def test_waiver_must_name_deletion_and_v1(self):
        bad = gates.Waiver(True, False)
        r = self.run_driver(cfg=chain.Config(replay_passed=False, waiver=bad))
        self.assertEqual(r.deleted, [])
        shutil.rmtree(self.tmp); os.makedirs(self.tmp)
        r = self.run_driver(cfg=chain.Config(replay_passed=False, waiver=gates.Waiver(True, True)))
        self.assertEqual(len(r.deleted), 6)

    def test_retained_and_check_dumps_never_deleted(self):
        check = saves()[2].t_myr
        r = self.run_driver(cfg=chain.Config(check_times=(check,)))
        self.assertNotIn(check, [s.t_myr for s in r.deleted])
        self.assertIn(check, [s.t_myr for s in r.retained])
        for kind in gates.RETAINED_KINDS:
            self.assertFalse(gates.deletion_allowed(kind, True, True, True, True)[0])

    def test_no_space_pauses_for_peter(self):
        r = self.run_driver(cfg=chain.Config(free_gb=22.5))
        self.assertTrue(r.status.startswith("paused for Peter"))
        self.assertTrue(self.pauses(r, "space"))

    def test_launch_gate(self):
        ok, need = gates.launch_gate([1.0] * 10, [2.0, 3.0], 200.0)
        self.assertAlmostEqual(need, 10 * 15 + 20)
        self.assertTrue(ok)
        self.assertFalse(gates.launch_gate([1.0] * 10, [2.0, 3.0], 169.0)[0])

    def test_write_gate(self):
        self.assertTrue(gates.write_gate(5, 10, 35)[0])
        self.assertFalse(gates.write_gate(5, 10, 34.9)[0])


class Clock(Base):
    def test_seven_days(self):
        r = self.run_driver(enzo=fakes.FakeEnzo(os.path.join(self.tmp, "run"), hours_per_chunk=30.0))
        self.assertEqual(r.status, "7 days elapsed")
        self.assertIn(16.0, r.not_reached)

    def test_watcher_stop_is_a_failure(self):
        calls = [0]

        def probe(d):
            calls[0] += 1
            return watcher.Sample(0, 60 if calls[0] == 3 else 10, 1, 1, 500, 0)
        r = self.run_driver(probe=probe)
        self.assertEqual(r.failures, 1)
        self.assertTrue(any(e[0] == "watcher" for e in r.events))

    def test_watcher_rules(self):
        self.assertEqual(watcher.stop_reason(watcher.Sample(0, 1, 1, 1, 19.9, 0), 64),
                         "free disk below 20 GB")
        self.assertEqual(watcher.stop_reason(watcher.Sample(7201, 1, 1, 1, 100, 0), 64),
                         "no root step in 2 hours")
        self.assertIsNone(watcher.stop_reason(watcher.Sample(7200, 1, 1, 1, 100, 0), 64))


if __name__ == "__main__":
    unittest.main()

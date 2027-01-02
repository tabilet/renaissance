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
from experiments.stg04_3d.fixtures.analytic import LAUNCH, PROVENANCE, RUN, RUN_BYTES, T1_BYTES


def saves():
    s = [Save(100.0, "transition", 0, 30.0)]
    s += [Save(100.0 + 1.1 * k, "transient", k) for k in range(1, 5)]
    s += [Save(105.0, "kept", -1, 22.0)]
    s += [Save(100.0 + 1.1 * k, "transient", k) for k in range(5, 7)]
    s += [Save(108.0, "kept", -1, 16.0)]
    return sorted(s, key=lambda x: x.t_myr)


EVIDENCE = gates.T2Evidence(True, True, "ab" * 32)


def cfg(**kw):
    kw.setdefault("evidence", EVIDENCE)
    kw.setdefault("sizes", gates.Sizes(1.0, 1.0))
    kw.setdefault("stops", gates.NO_STOPS)
    return chain.Config(**kw)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def fresh(self):
        shutil.rmtree(self.tmp)
        os.makedirs(self.tmp)

    def run_driver(self, enzo=None, red=None, ref=None, cfg=None, delete=None, probe=None,
                   capacity=1000.0, disk=None, loader=dumps.restart_load):
        self.enzo = enzo or fakes.FakeEnzo(os.path.join(self.tmp, "run"))
        self.red = red or fakes.FakePass("reducer")
        self.ref = ref or fakes.FakePass("reference")
        self.disk = disk or self.make_disk(capacity)
        d = chain.Driver(saves(), os.path.join(self.tmp, "work"), self.enzo, self.red, self.ref,
                         cfg or globals()["cfg"](), delete, memory_probe=probe, disk=self.disk,
                         loader=loader)
        self.d = d
        return d.run()

    def make_disk(self, capacity=1000.0):
        return fakes.FakeDisk.for_stand_in([os.path.join(self.tmp, "run"),
                                            os.path.join(self.tmp, "work", "evidence")], capacity)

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
        idx = {sv.t_myr: i for i, sv in enumerate(self.d.saves)}
        for sv in r.deleted:
            self.assertIn(idx[sv.t_myr], self.d.processed)

    def test_reducer_killed_mid_dump(self):
        r = self.run_driver(red=fakes.FakePass("reducer", kill_on={2}))
        self.assertTrue(self.pauses(r, "process"))
        self.assertEqual((r.status, r.failures), ("endpoint reached", 0))

    def test_reference_killed_and_stalled(self):
        for kw in ({"kill_on": {1}}, {"stall_on": {3}}):
            r = self.run_driver(ref=fakes.FakePass("reference", **kw))
            self.assertTrue(self.pauses(r, "process"), kw)
            self.assertEqual(r.status, "endpoint reached", kw)
            self.fresh()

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
        ev = [f for _, _, fs in os.walk(self.d.evidence) for f in fs] + \
             [f for _, ds, _ in os.walk(self.d.evidence) for f in ds]
        self.assertTrue(any(f.endswith(".partial") for f in ev), ev)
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
            self.fresh()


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
        # the reference fails twice on the transition dump (a failure), so the step is redone
        # and both passes run again; the reducer's second record of it differs
        r = self.run_driver(ref=fakes.FakePass("reference", kill_on={0, 1}),
                            red=fakes.FakePass("reducer", disagree_on={2}))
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
                         fakes.FakePass("reference"), cfg(), disk=self.make_disk())
        d.store_red.crash_at = "after_rename"
        r = d.run()
        self.assertTrue(any(e[0] == "commit interrupted" for e in r.events))
        self.assertTrue(os.listdir(os.path.join(d.store_red.root, "evidence")))
        self.assertEqual(r.status, "endpoint reached")
        idx = {sv.t_myr: i for i, sv in enumerate(d.saves)}
        for sv in r.deleted:
            self.assertIn(idx[sv.t_myr], d.processed)


class Gates(Base):
    def test_no_t2_evidence_and_no_waiver_holds_transients(self):
        # Dots, 0054989 item 3: no evidence by default; the gate holds every unique file
        r = self.run_driver(cfg=chain.Config(stops=gates.NO_STOPS))
        self.assertEqual(r.deleted, [])
        self.assertEqual(len(r.held), 6)
        self.assertEqual(r.status, "endpoint reached")
        self.assertFalse(r.p1_scorable)

    def test_evidence_must_be_affirmative(self):
        for ev in (gates.T2Evidence(True, True, ""), gates.T2Evidence(True, 1, "ab" * 32),
                   gates.T2Evidence("yes", True, "ab" * 32), gates.T2Evidence(True, False, "ab" * 32)):
            self.assertFalse(gates.deletion_allowed("transient", True, True, "main", ev)[0], ev)
        self.assertTrue(gates.deletion_allowed("transient", True, True, "main", EVIDENCE)[0])
        self.assertFalse(gates.deletion_allowed("transient", True, True, "main", None)[0])
        self.assertFalse(gates.deletion_allowed("transient", 1, True, "main", EVIDENCE)[0])

    def test_waiver_must_name_deletion_and_v1_and_never_enables_p1(self):
        no_replay = gates.T2Evidence(True, False, "ab" * 32)
        r = self.run_driver(cfg=cfg(evidence=no_replay, waiver=gates.Waiver(True, False)))
        self.assertEqual(r.deleted, [])
        self.fresh()
        r = self.run_driver(cfg=cfg(evidence=None, waiver=gates.Waiver(True, True)))
        self.assertEqual(len(r.deleted), 6)
        self.assertTrue(r.v1_deferred)
        self.assertFalse(r.p1_scorable)          # a waiver never enables P1
        self.fresh()
        r = self.run_driver(cfg=cfg(evidence=no_replay, waiver=gates.Waiver(True, True)))
        self.assertTrue(r.p1_scorable and r.v1_deferred)

    def test_t2_retention_policy_is_its_own(self):
        # T2 deletes ordinary transients on (a) alone and keeps its check dumps; a waiver is
        # a main-run instrument only
        check = saves()[2].t_myr
        r = self.run_driver(cfg=chain.Config(role="T2", check_times=(check,), stops=gates.NO_STOPS))
        self.assertEqual(len(r.deleted), 5)
        self.assertNotIn(check, [s.t_myr for s in r.deleted])
        self.assertIsNone(r.p1_scorable)
        with self.assertRaises(ValueError):
            chain.Driver(saves(), os.path.join(self.tmp, "w2"), self.enzo, self.red, self.ref,
                         chain.Config(role="T2", waiver=gates.Waiver(True, True), stops=gates.NO_STOPS))

    def test_retained_and_check_dumps_never_deleted(self):
        check = saves()[2].t_myr
        r = self.run_driver(cfg=cfg(check_times=(check,)))
        self.assertNotIn(check, [s.t_myr for s in r.deleted])
        self.assertIn(check, [s.t_myr for s in r.retained])
        self.assertNotIn(check, [s.t_myr for s in r.held])
        for kind in gates.RETAINED_KINDS:
            for role in gates.ROLES:
                self.assertFalse(gates.deletion_allowed(kind, True, True, role, EVIDENCE)[0])

    def test_competing_disk_use_pauses_for_peter(self):
        # launch passes; another process then takes space and a later write gate fails
        disk = self.make_disk(40.0)

        def hours(i):
            if i == 1:
                disk.compete(20.0)
            return 1.0
        enzo = fakes.FakeEnzo(os.path.join(self.tmp, "run"), hours_for=hours)
        r = self.run_driver(enzo=enzo, disk=disk)
        self.assertTrue(r.status.startswith("paused for Peter"), r.status)
        self.assertTrue(self.pauses(r, "space"))

    def test_launch_gate_is_wired(self):
        r = self.run_driver(capacity=24.9)          # needs 3 retained + 2 transients + 20 GB
        self.assertTrue(r.status.startswith("paused for Peter: launch gate"), r.status)
        self.assertEqual(self.enzo.started, 0)
        self.fresh()
        self.assertEqual(self.run_driver(capacity=26.0).status, "endpoint reached")

    def test_launch_gate_adds_the_stop_reserve(self):
        # 25 GB was enough without stops; two stops of two CPU-time dumps add 2 + 1 held
        stops = gates.StopPlan(n_stops=2, cpu_dumps=2)
        r = self.run_driver(cfg=cfg(stops=stops), capacity=26.0)
        self.assertTrue(r.status.startswith("paused for Peter: launch gate"), r.status)
        self.assertEqual(self.enzo.started, 0)
        self.fresh()
        self.assertEqual(self.run_driver(cfg=cfg(stops=stops), capacity=29.0).status,
                         "endpoint reached")

    def counting_writer(self, enzo, after=None):
        calls = []
        real = enzo.write

        def write(save, finish=True):
            calls.append(save.t_myr)
            out = after(len(calls), real, save) if after else real(save, finish)
            return out
        enzo.write = write
        return calls

    def test_segment1_needs_an_explicit_stop_plan(self):
        enzo = fakes.FakeEnzo(os.path.join(self.tmp, "run"))
        calls = self.counting_writer(enzo)
        r = self.run_driver(enzo=enzo, cfg=cfg(stops=None))
        self.assertTrue(r.status.startswith("paused for Peter: no segment-1 stop plan"), r.status)
        self.assertEqual(calls, [])

    def test_segment1_writer_is_gated_after_launch(self):
        # launch passes, then another process takes space before segment 1's write: the
        # driver pauses and the writer never opens a file
        from unittest import mock
        stops = gates.StopPlan(n_stops=2, cpu_dumps=2)
        enzo = fakes.FakeEnzo(os.path.join(self.tmp, "run"))
        calls = self.counting_writer(enzo)
        real_gate = gates.launch_gate

        def gate_then_compete(*a, **k):
            out = real_gate(*a, **k)
            self.disk.others_gb += 5.0
            return out
        with mock.patch.object(chain.gates, "launch_gate", gate_then_compete):
            r = self.run_driver(enzo=enzo, cfg=cfg(stops=stops), capacity=29.0)
        self.assertTrue(r.status.startswith("paused for Peter: space for save 0"), r.status)
        self.assertEqual(calls, [])
        self.assertFalse(os.path.exists(enzo.path(saves()[0])))

    def test_segment1_retry_is_gated_again(self):
        # the first invocation leaves a partial dump (a failure, kept as evidence and still
        # on the volume); before the retry, space is checked again on measured free space
        stops = gates.StopPlan(n_stops=2, cpu_dumps=2)
        enzo = fakes.FakeEnzo(os.path.join(self.tmp, "run"))

        def after(n, real, save):
            if n == 1:
                real(save, False)
                self.disk.others_gb += 5.0
                return None
            return real(save, True)
        calls = self.counting_writer(enzo, after)
        r = self.run_driver(enzo=enzo, cfg=cfg(stops=stops), capacity=31.0)
        self.assertTrue(r.status.startswith("paused for Peter: space for save 0"), r.status)
        self.assertEqual(len(calls), 1)
        self.assertEqual(r.failures, 1)

    def test_segment1_gate_for_each_adapter_chunk(self):
        # the hook the multi-chunk adapter calls before each StopCPUTime chunk
        stops = gates.StopPlan(n_stops=2, cpu_dumps=2)
        self.run_driver(cfg=cfg(stops=stops), capacity=29.0)
        d = self.d
        self.disk.others_gb = 0.0
        d.paused_for_peter = None
        free = d._free_gb()
        self.disk.others_gb = free - (d._next_write_gb(0) + d._reserved_unwritten(0)
                                      + gates.MARGIN_GB) + 0.5
        with self.assertRaises(chain.StopRun):
            d.segment1_gate()

    def test_launch_gate_covers_every_transient_when_the_gate_holds(self):
        sz = gates.Sizes(1.0, 1.0)
        self.assertEqual(gates.launch_requirement(saves(), sz, False), 3 + 6 + 20)
        self.assertEqual(gates.launch_requirement(saves(), sz, True), 3 + 2 + 20)
        r = self.run_driver(cfg=chain.Config(stops=gates.NO_STOPS), capacity=28.0)
        self.assertTrue(r.status.startswith("paused for Peter: launch gate"), r.status)

    def test_reservations_include_check_dumps_records_and_digests(self):
        sz = gates.Sizes(transient=2.0, retained=3.0, records=0.25, digests=0.05)
        sv = saves()
        check = (sv[2].t_myr,)
        # from index 1: 2 kept + 1 check dump retained, records and digests for 8 dumps
        self.assertAlmostEqual(gates.reserved(sv, 1, sz, True, check), 3 * 3.0 + 8 * 0.3)
        self.assertAlmostEqual(gates.reserved(sv, 1, sz, False, check), 3 * 3.0 + 8 * 0.3 + 5 * 2.0)

    def test_write_gate(self):
        self.assertTrue(gates.write_gate(5, 10, 35)[0])
        self.assertFalse(gates.write_gate(5, 10, 34.9)[0])
        self.assertAlmostEqual(gates.main_run_gb(1.0), 10.0)


class DeletionConfirmed(Base):
    """Dots, 0054989 item 3: a deletion is confirmed by a fresh measurement of free space on
    the same volume covering the files' allocation, not by the path vanishing."""

    def test_unlinked_file_held_open_is_not_confirmed(self):
        disk = self.make_disk()
        enzo = fakes.FakeEnzo(os.path.join(self.tmp, "run"))
        disk.hold_open(enzo.path(saves()[1]))
        r = self.run_driver(enzo=enzo, disk=disk)
        self.assertTrue(self.pauses(r, "delete"))
        self.assertNotIn(saves()[1].t_myr, [s.t_myr for s in r.deleted])
        self.assertGreaterEqual(r.failures, 1)

    def test_delayed_release_is_confirmed_on_the_retry_without_double_credit(self):
        disk = self.make_disk()
        enzo = fakes.FakeEnzo(os.path.join(self.tmp, "run"))
        disk.delay(enzo.path(saves()[1]), 2)
        r = self.run_driver(enzo=enzo, disk=disk)
        self.assertEqual((r.status, r.failures), ("endpoint reached", 0))
        self.assertTrue(self.pauses(r, "delete"))
        self.assertEqual(len(r.deleted), 6)
        used = sum(disk.scale(disk._bytes(r)) for r in disk.roots if os.path.exists(r))
        self.assertAlmostEqual(disk.free_gb(), disk.capacity_gb - used, places=9)

    def test_competing_use_during_deletion_is_not_confirmed(self):
        disk = self.make_disk()
        disk.on_delete = lambda p: disk.compete(0.6)
        r = self.run_driver(disk=disk)
        self.assertTrue(self.pauses(r, "delete"))
        self.assertEqual(r.status, "second failure")

    def test_deletion_io_error_is_a_failed_check(self):
        r = self.run_driver(delete=fakes.io_error_delete)
        self.assertTrue(self.pauses(r, "delete"))
        self.assertEqual(r.status, "second failure")
        self.assertEqual(r.deleted, [])

    def test_confirmation_rule(self):
        self.assertTrue(gates.deletion_confirmed(False, 10.0, 11.0, 1.0))
        self.assertFalse(gates.deletion_confirmed(True, 10.0, 11.0, 1.0))
        self.assertFalse(gates.deletion_confirmed(False, 10.0, 10.5, 1.0))


class FailureRule(Base):
    """Dots, 0054989 item 5: every phase is under the failure rule."""

    def test_transition_verification_failure_is_retried_from_segment_1(self):
        calls = [0]

        def loader(p):
            calls[0] += 1
            if calls[0] <= 2:
                raise IOError("restart read failed")
            return dumps.restart_load(p)
        r = self.run_driver(loader=loader)
        self.assertEqual((r.status, r.failures), ("endpoint reached", 1))
        self.assertTrue(os.listdir(os.path.join(self.d.evidence, "attempt-1")))

    def test_persistent_transition_failure_ends_the_run(self):
        def bad(p):
            raise IOError("bad")
        r = self.run_driver(loader=bad)
        self.assertEqual(r.status, "second failure")
        self.assertEqual(self.enzo.started, 0)

    def test_drain_failure_once_and_persistently(self):
        n = len(saves())                          # the endpoint is the reference's last call
        r = self.run_driver(ref=fakes.FakePass("reference", kill_on={n - 1}))
        self.assertEqual((r.status, r.failures, r.drain_complete), ("endpoint reached", 0, True))
        self.fresh()
        r = self.run_driver(ref=fakes.FakePass("reference", kill_on={n - 1, n}))
        self.assertEqual((r.status, r.failures, r.drain_complete), ("endpoint reached", 1, True))
        self.fresh()
        r = self.run_driver(ref=fakes.FakePass("reference", kill_on={n - 1, n, n + 1, n + 2}))
        self.assertEqual((r.status, r.failures, r.drain_complete), ("endpoint reached", 2, False))

    def test_read_back_mismatch_is_a_failed_check(self):
        enzo = fakes.FakeEnzo(os.path.join(self.tmp, "run"))
        d = chain.Driver(saves(), os.path.join(self.tmp, "work"), enzo, fakes.FakePass("reducer"),
                         fakes.FakePass("reference"), cfg(), disk=self.make_disk())
        d.store_ref.corrupt_readback = True
        r = d.run()
        self.assertTrue(any(e[0] == "read-back mismatch" for e in r.events))
        self.assertEqual((r.status, r.failures), ("endpoint reached", 0))

    def test_retry_never_overwrites_the_failed_dump(self):
        enzo = fakes.FakeEnzo(os.path.join(self.tmp, "run"), corrupt_on={1: dumps.inject_bit_flip})
        r = self.run_driver(enzo=enzo)
        self.assertEqual(r.failures, 1)
        kept = os.listdir(os.path.join(self.d.evidence, "attempt-1"))
        failed = [f for f in kept if f.endswith(".failed")]
        self.assertTrue(failed, kept)
        self.assertFalse(dumps.verify(os.path.join(self.d.evidence, "attempt-1", failed[0])).ok)

    def test_recovered_keys_are_replayed(self):
        enzo = fakes.FakeEnzo(os.path.join(self.tmp, "run"))
        d = chain.Driver(saves(), os.path.join(self.tmp, "work"), enzo, fakes.FakePass("reducer"),
                         fakes.FakePass("reference"), cfg(), disk=self.make_disk())
        d.store_ref.crash_at = "after_tmp"
        r = d.run()
        self.assertTrue(any(e[0] == "commit interrupted" for e in r.events))
        for i in range(len(d.saves)):
            self.assertTrue(d.store_red.exists(d.names[i]) and d.store_ref.exists(d.names[i]), i)

    def test_names_carry_exact_time_and_cycle(self):
        self.run_driver()
        for i, name in self.d.names.items():
            self.assertIn(f"_t{self.d.saves[i].t_myr!r}_c", name)
        self.assertEqual(len(set(self.d.names.values())), len(self.d.saves))

    def test_unknown_digest_mode_is_refused(self):
        rng = np.random.default_rng(3)
        p = os.path.join(self.tmp, "m")
        dumps.write_dump(p, {0: dumps.make_grid(rng)}, DumpKey(1.0, 1))
        with self.assertRaises(ValueError):
            dumps.verify(p, "read back")

    def test_wrong_shape_with_a_matching_digest_fails_step_2(self):
        rng = np.random.default_rng(4)
        for name, bad in (("dm_vel", lambda g: g["dm_vel"][:, :2]),
                          ("tr_pos", lambda g: g["tr_pos"].reshape(-1)[:len(g["tr_id"])]),
                          ("dm_type", lambda g: np.full(len(g["dm_id"]), 3, np.int32)),
                          ("tr_flag", lambda g: np.full(len(g["tr_id"]), 2, np.int8))):
            g = dumps.make_grid(rng)
            g[name] = np.ascontiguousarray(bad(g))
            p = os.path.join(self.tmp, "shape_" + name)
            dumps.write_dump(p, {0: g}, DumpKey(1.0, 1))      # digests taken of what is written
            v = dumps.verify(p)
            self.assertEqual((v.ok, v.step), (False, 2), (name, v.reason))


class Resume(Base):
    def test_fresh_process_resumes_one_verified_chain(self):
        run = os.path.join(self.tmp, "run")
        disk = self.make_disk()
        d = chain.Driver(saves(), os.path.join(self.tmp, "work"), fakes.FakeEnzo(run, die_on={3}),
                         fakes.FakePass("reducer"), fakes.FakePass("reference"), cfg(), disk=disk)
        with self.assertRaises(fakes.DriverDied):
            d.run()
        before, chain_before = d.res.elapsed_h, list(d.chain)
        # a new process: new objects, the same directories
        d2 = chain.Driver(saves(), os.path.join(self.tmp, "work"), fakes.FakeEnzo(run),
                          fakes.FakePass("reducer"), fakes.FakePass("reference"), cfg(), disk=disk,
                          downtime_h=5.0)
        r = d2.run()
        self.assertEqual(r.status, "endpoint reached")
        self.assertEqual(r.failures, 1)                       # Enzo died with the driver
        self.assertEqual(d2.chain[:len(chain_before)], chain_before)
        self.assertEqual(d2.chain, list(range(len(saves()))))  # one chain, each dump once
        self.assertGreaterEqual(r.elapsed_h, before + 5.0)    # the clock persisted, downtime in
        kept = os.listdir(os.path.join(d2.evidence, "attempt-1"))
        self.assertTrue(any(f.endswith(".unverified") for f in kept), kept)

    def test_store_round_trip_is_lossless_for_real_records(self):
        from experiments.stg04_3d.fixtures import analytic as A
        from experiments.stg04_3d.reducer import pipeline
        rec = pipeline.reduce(A.snapshot(3), pipeline.Config(floor=PROVENANCE, run=RUN))
        rec[("extra", 1)] = {"nan": float("nan"), "inf": float("inf"), "np": np.float64(0.1),
                             "i": np.int64(7), "b": np.bool_(True), "t": (1, (2, 3)), "a": np.arange(3)}
        st = RecordStore(os.path.join(self.tmp, "s"))
        st.commit("r", rec)
        back = st.read("r")
        self.assertEqual(set(back), set(rec))
        self.assertEqual(back[("extra", 1)]["t"], (1, (2, 3)))
        self.assertTrue(np.isnan(back[("extra", 1)]["nan"]))
        self.assertEqual(back[("extra", 1)]["a"].tolist(), [0, 1, 2])
        k = next(k for k in rec if k[0] == "host")
        self.assertEqual(back[k]["W"], rec[k]["W"])           # every bit
        self.assertEqual(st.commit("r", back), "unchanged")


class Clock(Base):
    """Dots, 0054989 item 5: the clock counts segment 1, failed work and pauses, persists, and
    each chunk gets the remaining budget; the watcher samples every 30 s during work."""

    def test_seven_days(self):
        r = self.run_driver(enzo=fakes.FakeEnzo(os.path.join(self.tmp, "run"), hours_per_chunk=30.0))
        self.assertEqual(r.status, "7 days elapsed")
        self.assertIn(16.0, r.not_reached)
        self.assertFalse(r.endpoint_reached)
        self.assertAlmostEqual(r.elapsed_h, 168.0)            # the last chunk stopped at the budget

    def test_each_chunk_gets_the_remaining_budget(self):
        budgets = []

        class E(fakes.FakeEnzo):
            def run_chunk(self, a, b, monitor=None, budget_h=float("inf")):
                budgets.append(budget_h)
                return super().run_chunk(a, b, None, budget_h)
        c = cfg(segment1_hours=100.0, verify_hours=0.0)
        self.run_driver(enzo=E(os.path.join(self.tmp, "run")), cfg=c,
                        red=fakes.FakePass("reducer", hours=0.0), ref=fakes.FakePass("reference", hours=0.0))
        self.assertEqual(budgets, [68.0 - k for k in range(8)])

    def test_segment_1_failed_work_and_pauses_count(self):
        c = cfg(segment1_hours=50.0, verify_hours=0.0, pause_hours=0.25)
        r = self.run_driver(enzo=fakes.FakeEnzo(os.path.join(self.tmp, "run"), crash_on={2}), cfg=c,
                            red=fakes.FakePass("reducer", hours=0.0), ref=fakes.FakePass("reference", hours=0.0))
        # segment 1, every completed chunk, and the crashed chunk's lost half hour
        self.assertAlmostEqual(r.elapsed_h, 50.0 + 8 + 0.5)   # 8 chunks done + 0.5 h lost
        self.fresh()
        r = self.run_driver(cfg=c, ref=fakes.FakePass("reference", hours=0.0, kill_on={2}),
                            red=fakes.FakePass("reducer", hours=0.0))
        self.assertAlmostEqual(r.elapsed_h, 50.0 + 8 + 0.25)  # one pause

    def test_exact_168_hours_is_inside(self):
        z = dict(red=fakes.FakePass("reducer", hours=0.0), ref=fakes.FakePass("reference", hours=0.0))
        r = self.run_driver(cfg=cfg(segment1_hours=160.0, verify_hours=0.0), **z)
        self.assertEqual((r.status, r.drain_complete), ("endpoint reached", True))
        self.assertEqual(r.elapsed_h, 168.0)

    def test_endpoint_reached_with_the_drain_unfinished(self):
        r = self.run_driver(cfg=cfg(segment1_hours=160.0, verify_hours=0.0),
                            red=fakes.FakePass("reducer", hours=0.5), ref=fakes.FakePass("reference", hours=0.5))
        self.assertEqual(r.status, "endpoint reached")       # the first stop rule, in plan order
        self.assertTrue(r.endpoint_reached)
        self.assertFalse(r.drain_complete)                   # kept separately
        self.assertTrue(any(e[0] == "final drain stopped" for e in r.events))

    def test_second_failure_ranks_before_7_days(self):
        # a second failure whose lost work also crosses 168 h reports as a second failure
        d = chain.Driver(saves(), os.path.join(self.tmp, "work"), fakes.FakeEnzo(os.path.join(self.tmp, "run")),
                         fakes.FakePass("r"), fakes.FakePass("f"), cfg(), disk=self.make_disk())
        d.res.failures, d.res.elapsed_h = 1, 167.9

        def step():
            raise chain.Failure("watcher: memory", hours=1.0)
        with self.assertRaises(chain.StopRun):
            d._guarded(step, lambda: None)
        d._finish()
        self.assertEqual(d.res.status, "second failure")
        self.assertGreater(d.res.elapsed_h, 168.0)

    def test_watcher_samples_every_30_s_during_chunks(self):
        seen = []

        def probe(d, t):
            seen.append(t)
            return watcher.Sample(t, 10, 1, 1, 500, t)
        self.run_driver(probe=probe, red=fakes.FakePass("reducer", hours=0.0),
                        ref=fakes.FakePass("reference", hours=0.0))
        self.assertEqual(len(seen), 8 * 120)                  # eight 1 h chunks
        self.assertEqual(seen[:3], [30.0, 60.0, 90.0])

    def test_watcher_stop_mid_chunk_is_a_failure(self):
        calls = [0]

        def probe(d, t):
            calls[0] += 1
            return watcher.Sample(t, 60 if calls[0] == 300 else 10, 1, 1, 500, t)
        r = self.run_driver(probe=probe)
        self.assertEqual(r.failures, 1)
        self.assertTrue(any(e[0] == "watcher" for e in r.events))
        self.assertEqual(r.status, "endpoint reached")

    def test_watcher_rules(self):
        self.assertEqual(watcher.stop_reason(watcher.Sample(0, 1, 1, 1, 19.9, 0), 64),
                         "free disk below 20 GB")
        self.assertEqual(watcher.stop_reason(watcher.Sample(7201, 1, 1, 1, 100, 0), 64),
                         "no root step in 2 hours")
        self.assertIsNone(watcher.stop_reason(watcher.Sample(7200, 1, 1, 1, 100, 0), 64))


if __name__ == "__main__":
    unittest.main()

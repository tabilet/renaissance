"""Overlap step 2a: the analysis worker's ownership record (driver/worker.py)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

from experiments.stg04_3d.driver import chain
from experiments.stg04_3d.driver import worker as w

SLEEPER = [sys.executable, "-c", "import time; time.sleep(60)"]
FORKER = [sys.executable, "-c",
          "import os, time\nif os.fork() == 0:\n    os.setsid(); time.sleep(60)\nelse:\n    time.sleep(60)"]


class Clock:
    def __init__(self, t=1000.0):
        self.t = t

    def __call__(self):
        return self.t


class Ownership(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.clock = Clock()
        self.o = w.WorkerOwner(self.root, clock=self.clock, grace_s=3.0)
        self.kids = []

    def tearDown(self):
        for p in self.kids:
            try:
                os.killpg(p.pid, 9)
            except (ProcessLookupError, PermissionError):
                pass
            p.wait()
        left = w.marked(self.o.marker)
        for q in left or []:
            try:
                os.kill(q, 9)
            except ProcessLookupError:
                pass
        shutil.rmtree(self.root, ignore_errors=True)

    def spawn(self, argv=SLEEPER):
        p = self.o.spawn(argv)
        self.kids.append(p)
        return p

    def test_the_intent_is_on_disk_before_anything_is_spawned(self):
        seen = {}

        def popen(*a, **k):
            seen["rec"] = json.load(open(os.path.join(self.root, w.RECORD)))
            seen["env"] = k["env"][w.WORKER_ENV]
            seen["session"] = k["start_new_session"]
            return subprocess.Popen(*a, **k)
        self.o.popen = popen
        self.o.begin("process-0-1-first", 0, 10 * w.DAY_S)
        self.spawn()
        self.assertEqual(seen["rec"]["state"], "intent")
        self.assertIsNone(seen["rec"]["pid"])
        self.assertEqual(seen["env"], self.o.marker)
        self.assertTrue(seen["session"])
        rec = self.o.record()
        self.assertEqual(rec["state"], "running")
        self.assertEqual(rec["pgid"], rec["pid"])
        self.assertEqual(rec["start_identity"], w.start_identity(rec["pid"]))

    def test_a_second_begin_over_an_open_record_is_refused(self):
        self.o.begin("process-0-1-first", 0, w.DAY_S)
        with self.assertRaises(RuntimeError):
            self.o.begin("process-0-2-retry", 0, w.DAY_S)

    def test_the_deadline_runs_from_the_original_start_and_never_past_a_day(self):
        self.assertEqual(w.WorkerOwner.deadline_s(100.0, 10 * w.DAY_S), 100.0 + w.DAY_S)
        self.assertEqual(w.WorkerOwner.deadline_s(100.0, 3600.0), 3700.0)
        self.assertEqual(w.WorkerOwner.deadline_s(100.0, -5.0), 100.0)
        self.o.begin("process-0-1-first", 0, 3600.0)
        self.clock.t += 3599.0
        self.assertFalse(self.o.expired())
        self.clock.t += 1.0                                   # exactly at the cap
        self.assertTrue(self.o.expired())
        again = w.WorkerOwner(self.root, clock=self.clock)    # a restart grants no fresh time
        self.assertTrue(again.expired())

    def test_a_live_worker_owns_and_blocks_close_and_reconcile(self):
        self.o.begin("process-0-1-first", 0, w.DAY_S)
        p = self.spawn()
        self.assertIn(p.pid, self.o.owners())
        self.assertFalse(self.o.close())
        self.assertTrue(os.path.exists(self.o.path))
        self.assertEqual(self.o.record()["close_owners"], self.o.owners())
        with self.assertRaises(chain.StopRun):
            self.o.reconcile()

    def test_a_death_between_intent_and_bind_is_found_by_the_marker(self):
        self.o.begin("process-0-1-first", 0, w.DAY_S)
        e = dict(os.environ, **{w.WORKER_ENV: self.o.marker})
        p = subprocess.Popen(SLEEPER, env=e, start_new_session=True)   # spawned; the bind never written
        self.kids.append(p)
        time.sleep(0.2)
        again = w.WorkerOwner(self.root, clock=self.clock)
        self.assertIsNone(again.record()["pid"])
        self.assertIn(p.pid, again.owners())
        with self.assertRaises(chain.StopRun):
            again.reconcile()

    def test_a_child_that_left_the_group_still_carries_the_marker(self):
        self.o.begin("process-0-1-first", 0, w.DAY_S)
        p = self.spawn(FORKER)
        time.sleep(0.3)
        owners = self.o.owners()
        self.assertGreaterEqual(len(set(owners) - {p.pid}), 1)
        self.assertEqual(self.o.reap(), [])
        p.wait()
        self.assertEqual(self.o.owners(), [])

    def test_a_reused_pid_is_not_the_worker(self):
        self.o.begin("process-0-1-first", 0, w.DAY_S)
        mine = os.getpid()
        self.o._update(state="running", pid=mine, pgid=None, start_identity=w.start_identity(mine) + 1)
        self.assertEqual(self.o.owners(), [])

    def test_a_reused_group_id_is_neither_owned_nor_signalled(self):
        other = subprocess.Popen(SLEEPER, start_new_session=True)     # not the worker: no marker
        self.kids.append(other)
        self.o.begin("process-0-1-first", 0, w.DAY_S)
        self.o._update(state="running", pid=other.pid, pgid=other.pid,
                       start_identity=w.start_identity(other.pid) + 1)
        self.assertEqual(self.o.owners(), [])
        self.assertEqual(self.o.reap(), [])
        self.assertIsNone(other.poll())                                 # left alone

    def test_an_unbound_identity_trusts_only_the_marker(self):
        other = subprocess.Popen(SLEEPER, start_new_session=True)
        self.kids.append(other)
        self.o.begin("process-0-1-first", 0, w.DAY_S)
        self.o._update(state="running", pid=other.pid, pgid=None, start_identity=None)
        self.assertEqual(self.o.owners(), [])

    def test_unknown_ownership_pauses(self):
        self.o.begin("process-0-1-first", 0, w.DAY_S)
        self.o.marked = lambda *a: None
        self.assertIsNone(self.o.owners())
        self.assertFalse(self.o.close())
        with self.assertRaises(chain.StopRun):
            self.o.reconcile()
        self.o.marked = w.marked
        self.o._update(state="running", pid=os.getpid(), pgid=None, start_identity=1)

        def unreadable(pid, proc):
            raise PermissionError("stat")
        self.o.identity = unreadable
        self.assertIsNone(self.o.owners())
        with self.assertRaises(chain.StopRun):
            self.o.reconcile()

    def test_a_damaged_record_is_never_taken_for_no_worker(self):
        with open(self.o.path, "w") as f:
            f.write("[1]")
        with self.assertRaises(ValueError):
            self.o.reconcile()
        with open(self.o.path, "w") as f:
            f.write("{")
        with self.assertRaises(ValueError):
            self.o.reconcile()

    def test_a_finished_worker_is_reconciled_once_charged_from_its_start_and_closed(self):
        self.o.begin("process-0-1-first", 0, w.DAY_S)
        p = self.spawn([sys.executable, "-c", "pass"])
        p.wait()
        self.clock.t += 50.0
        got = self.o.reconcile()
        self.assertEqual((got["key"], got["state_found"], got["charge_s"]), ("process-0-1-first", "running", 50.0))
        self.clock.t += 30.0                                 # a second reconcile keeps the figures
        self.assertEqual(self.o.reconcile()["charge_s"], 50.0)
        self.assertTrue(self.o.close())
        self.assertFalse(os.path.exists(self.o.path))
        kept = json.load(open(os.path.join(self.root, "workers", "process-0-1-first.json")))
        self.assertEqual(kept["state"], "ended")
        self.assertIsNone(self.o.reconcile())

    def test_reap_terminates_the_group(self):
        self.o.begin("process-0-1-first", 0, w.DAY_S)
        p = self.spawn()
        self.assertEqual(self.o.reap(), [])
        p.wait()
        self.assertTrue(self.o.close())

    def test_the_parent_does_not_carry_the_marker(self):
        self.o.begin("process-0-1-first", 0, w.DAY_S)
        self.spawn()
        self.assertNotIn(os.getpid(), self.o.owners())
        self.assertNotIn(w.WORKER_ENV, os.environ)


class Union(unittest.TestCase):
    def test_overlap_is_counted_once(self):
        self.assertEqual(w.union_s([(0, 10), (5, 15)]), 15.0)
        self.assertEqual(w.union_s([(0, 10), (20, 25)]), 15.0)
        self.assertEqual(w.union_s([(0, 10), (2, 3), (10, 12)]), 12.0)
        self.assertEqual(w.union_s([(5, 5), (7, 3)]), 0.0)
        self.assertEqual(w.union_s([]), 0.0)


if __name__ == "__main__":
    unittest.main()

"""Overlap step 2b-1: the gated analysis worker program and the segment-2 runner using it in place
of the in-process analysis (driver/analysis_worker.py). Real worker subprocesses; synthetic Enzo
dumps and synthetic passes, labelled as such."""
import json
import os
import subprocess
import sys
import time

from experiments.stg04_3d.driver import analysis_worker as aw
from experiments.stg04_3d.driver import chain, enzo_chunk as ec, processing as pr, segment2 as s2
from experiments.stg04_3d.driver import worker as w
from experiments.stg04_3d.driver.test_processing import Ledger, Pass, Processing
from experiments.stg04_3d.driver.test_segment2 import FakeEnzo
from experiments.stg04_3d.driver.test_worker import undo_subreaper

FACTORY = "experiments.stg04_3d.driver.test_analysis_worker:factory"
SLEEPER = [sys.executable, "-c", "import time; time.sleep(60)"]


class SlowPass(Pass):
    def __call__(self, snap, prev):
        time.sleep(60)


def factory(root, kind="ok"):
    """The worker's processor, built in the worker: the same synthetic passes as the in-process
    fixture, or ones that fail or hang. "once" fails the first worker only (a file marks it)."""
    if kind == "once":
        flag = os.path.join(root, "..", "failed-once")
        kind = "ok" if os.path.exists(flag) else "fail"
        open(flag, "w").close()
    red = {"ok": Pass(), "fail": Pass(fail={0}), "slow": SlowPass()}[kind]
    proc = pr.PairProcessor(root, {"reducer": red, "reference": Pass()}, ec.read_params, "r" * 64,
                            {"reducer": "c" * 64, "reference": "d" * 64},
                            products=lambda p, s=None: {"save", "gas"})
    return proc, (lambda: [])


class Worker(Processing):
    for _n in [n for n in dir(Processing) if n.startswith("test_")]:
        locals()[_n] = None                     # the in-process tests run in test_processing
    del _n

    def setUp(self):
        super().setUp()
        self.t[0] = time.time()                 # the runner's clock, in step with the worker's
        self.led = Ledger()

    def tearDown(self):
        rec = None
        try:
            rec = json.load(open(os.path.join(self.root, w.RECORD)))
        except (OSError, ValueError):
            pass
        if rec is not None:
            for q in w.WorkerOwner(self.root).owners(rec) or []:
                try:
                    os.kill(q, 9)
                except ProcessLookupError:
                    pass
        super().tearDown()
        undo_subreaper()

    def analysis(self, r, kind="ok", left=lambda: 10 ** 6, **kw):
        owner = w.WorkerOwner(self.root, clock=self.tick, grace_s=3.0, **kw)
        r.analysis = aw.WorkerAnalysis(r.processor, owner, FACTORY,
                                       {"root": os.path.join(self.root, "records"), "kind": kind},
                                       remaining_s=left, clock=self.tick, poll_s=0.05)
        return r.analysis

    def runner_with(self, plans, kind="ok", **kw):
        self.r = self.started_with(FakeEnzo(plans), self.processor(), charge=self.led)
        self.analysis(self.r, kind, **kw)
        return self.r

    def archived(self, key):
        p = os.path.join(self.root, "workers", key + ".json")
        return json.load(open(p)) if os.path.exists(p) else None


class Program(Worker):
    def test_the_program_does_nothing_without_the_gate(self):
        spec = os.path.join(self.root, "spec.json")
        json.dump({"key": "process-0-1-first", "save": 0, "path": os.path.join(self.root, self.src),
                   "seal": "s" * 64, "prev": None, "factory": FACTORY,
                   "factory_args": {"root": os.path.join(self.root, "records")}}, open(spec, "w"))
        env = {k: v for k, v in os.environ.items() if not k.startswith("STG04_")}
        c = subprocess.run([sys.executable, "-m", "experiments.stg04_3d.driver.analysis_worker", spec],
                           cwd=aw.REPO, env=env, timeout=60)
        self.assertEqual(c.returncode, w.GATE_RC)
        self.assertFalse(os.path.exists(os.path.join(self.root, "records", "attempts")))

    def test_a_spec_that_is_not_the_record_s_try_is_refused(self):
        self.runner_with([["sample"], ["sample"]])
        a = self.r.analysis
        a.factory_args = {"root": os.path.join(self.root, "records")}
        real = aw._atomic_json

        def other(path, obj):
            if "worker-specs" in path:
                obj = dict(obj, key="process-0-9-first")
            real(path, obj)
        aw._atomic_json = other
        try:
            self.r.step()
            with self.assertRaises(chain.Failure):
                self.r.step()
        finally:
            aw._atomic_json = real
        tries = self.r.checks["0"]["tries"]
        self.assertEqual([t["state"] for t in tries], ["failed", "failed"])
        self.assertTrue(all("exited with 2" in t["why"] for t in tries))
        self.assertFalse(os.path.exists(os.path.join(self.root, "records", "attempts", "process-0-1-first",
                                                     "manifest.json")))


class Runner(Worker):
    def test_the_worker_s_pair_is_the_in_process_pair_and_its_record_is_settled_and_closed(self):
        self.runner_with([["sample"], ["sample"]])
        self.r.step()
        self.r.step()
        self.assertEqual(len(self.r.processed), 1)
        mine = {k: self.r.processor.stores[k].read("save0000") for k in pr.PASSES}
        again = self.started_with(FakeEnzo([["sample"], ["sample"]]), self.processor())
        self.assertEqual(self.r.processed[0]["reducer"], pr.digest_of(mine["reducer"]))
        self.assertFalse(os.path.exists(os.path.join(self.root, w.RECORD)))
        kept = self.archived("process-0-1-first")
        self.assertEqual((kept["state"], kept["state_found"]), ("settled", "running"))
        self.assertEqual(self.led.calls.count("process-0-1-first"), 1)
        self.assertEqual(self.r.checks["0"]["tries"][0]["state"], "passed")
        del again

    def test_nothing_launches_over_a_live_worker(self):
        self.runner_with([["sample"], ["sample"]])
        self.r.step()
        owner = self.r.analysis.owner
        owner.begin("process-0-1-first", 0, 10 ** 6)
        p = owner.spawn(SLEEPER)
        launches = len([d for d in os.listdir(self.root) if d.startswith("attempt-")])
        with self.assertRaises(chain.StopRun):
            self.r.step()
        self.assertEqual(len([d for d in os.listdir(self.root) if d.startswith("attempt-")]), launches)
        for call in (self.r.complete, self.r.drain):
            with self.assertRaises(chain.StopRun):
                call()
        os.kill(p.pid, 9)
        p.wait()

    def test_a_record_naming_no_journaled_try_pauses(self):
        self.runner_with([["sample"], ["sample"]])
        self.r.step()
        owner = self.r.analysis.owner
        owner.begin("process-0-7-retry", 0, 10 ** 6)
        with self.assertRaises(chain.StopRun) as e:
            self.r.step()
        self.assertIn("names no journaled try", str(e.exception))
        self.assertTrue(os.path.exists(owner.path))

    def test_a_death_after_the_worker_ended_is_charged_once_and_its_pair_adopted(self):
        self.runner_with([["sample"], ["sample"], ["sample"]])
        self.r.step()

        def die(point):
            if point == "ended":
                raise s2.SimulatedCrash("the parent died after the worker ended")
        self.r.analysis.owner.hook = die
        with self.assertRaises(s2.SimulatedCrash):
            self.r.step()
        self.assertEqual(json.load(open(self.r.analysis.owner.path))["state"], "ended")
        again = self.proc_runner(FakeEnzo([["sample"]]), self.processor(), charge=self.led).load(self.read())
        self.analysis(again)
        again.step()
        self.assertEqual(self.led.calls.count("process-0-1-first"), 2)     # asked twice, debited once
        self.assertIn("process-0-1-first", self.led.keys)
        self.assertEqual(again.checks["0"]["tries"][0]["state"], "passed")  # adopted from its manifest
        self.assertEqual(self.archived("process-0-1-first")["state"], "settled")
        self.assertFalse(os.path.exists(again.analysis.owner.path))

    def test_a_failed_worker_is_one_miss_and_the_retry_runs(self):
        self.runner_with([["sample"], ["sample"]], kind="once")
        self.r.step()
        self.r.step()
        t = self.r.checks["0"]["tries"]
        self.assertEqual([x["state"] for x in t], ["failed", "passed"])
        self.assertIn("exited with 1", t[0]["why"])
        for k in ("process-0-1-first", "process-0-2-retry"):
            self.assertEqual(self.archived(k)["state"], "settled")
            self.assertEqual(self.led.calls.count(k), 1)
        self.assertEqual(len(self.r.processed), 1)

    def test_a_worker_past_its_deadline_is_reaped_and_is_a_miss(self):
        left = [10 ** 6]
        self.runner_with([["sample"], ["sample"]], kind="slow", left=lambda: left[0])
        self.r.step()
        left[0] = 40.0                          # the run's budget at the try's start
        with self.assertRaises(chain.Failure):  # both tries reaped at their caps: two misses
            self.r.step()
        tries = self.r.checks["0"]["tries"]
        self.assertEqual([t["state"] for t in tries], ["failed", "failed"])
        self.assertTrue(all("past its deadline" in t["why"] for t in tries))
        for t in tries:
            kept = self.archived(t["key"])
            self.assertEqual(kept["state"], "settled")
            self.assertLessEqual(kept["deadline"] - kept["started"], 40.0)
            self.assertEqual(self.led.calls.count(t["key"]), 1)
        self.assertFalse(os.path.exists(os.path.join(self.root, w.RECORD)))
        self.assertEqual(w.WorkerOwner(self.root).owners(kept), [])   # nothing of either left

    def test_no_time_left_starts_no_worker(self):
        left = [10 ** 6]
        self.runner_with([["sample"], ["sample"]], left=lambda: left[0])
        self.r.step()
        left[0] = 0.0
        with self.assertRaises(chain.StopRun):
            self.r.step()
        self.assertFalse(os.path.exists(os.path.join(self.root, w.RECORD)))
        self.assertFalse(os.path.exists(os.path.join(self.root, "worker-specs", "process-0-1-first.json")))


del Processing, Worker

if __name__ == "__main__":
    import unittest
    unittest.main()

"""Overlap step 2b-1: the gated analysis worker program and the segment-2 runner using it in place
of the in-process analysis (driver/analysis_worker.py), with Dots' review of Dec 27 04:13 UTC: the
absolute fence at every transition, a durable parent verdict, one charge per try in a durable
ledger, exact binding, typed outcomes, and the leader waited for last. Real worker subprocesses;
synthetic Enzo dumps and synthetic passes, labelled as such."""
import json
import math
import os
import subprocess
import sys
import tempfile
import time
import unittest

from experiments.stg04_3d.driver import analysis_worker as aw
from experiments.stg04_3d.driver import chain, enzo_chunk as ec, processing as pr, segment2 as s2
from experiments.stg04_3d.driver import run as R
from experiments.stg04_3d.driver import worker as w
from experiments.stg04_3d.driver.test_processing import Pass, Processing
from experiments.stg04_3d.driver.test_segment2 import FakeEnzo
from experiments.stg04_3d.driver.test_worker import undo_subreaper

FACTORY = "experiments.stg04_3d.driver.test_analysis_worker:factory"
SLEEPER = [sys.executable, "-c", "import time; time.sleep(60)"]
KEY = "process-0-1-first"


class SlowPass(Pass):
    def __call__(self, snap, prev):
        time.sleep(60)


class StrayPass(Pass):
    """Leaves a live descendant behind (in the worker's group, with its marker): a broken contract."""

    def __call__(self, snap, prev):
        if os.fork() == 0:
            time.sleep(60)
            os._exit(0)
        return super().__call__(snap, prev)


class ZombiePass(Pass):
    """Forks a child that exits at once and is never waited for: when the worker exits, it is a
    dead member of the worker's group that reparents to the controller."""

    def __call__(self, snap, prev):
        if self.calls == 0 and os.fork() == 0:
            os._exit(0)
        time.sleep(0.3)
        return super().__call__(snap, prev)


def factory(root, kind="ok"):
    """The worker's processor, built in the worker: the same synthetic passes as the in-process
    fixture, or ones that fail, hang, leave a process behind or report a changed dump. "once"
    fails the first worker only (a file marks it)."""
    if kind == "once":
        flag = os.path.join(root, "..", "failed-once")
        kind = "ok" if os.path.exists(flag) else "fail"
        open(flag, "w").close()
    red = {"ok": Pass(), "fail": Pass(fail={0}), "slow": SlowPass(), "stray": StrayPass(),
           "zombie": ZombiePass(), "source": Pass()}[kind]
    proc = pr.PairProcessor(root, {"reducer": red, "reference": Pass()}, ec.read_params, "r" * 64,
                            {"reducer": "c" * 64, "reference": "d" * 64},
                            products=lambda p, s=None: {"save", "gas"})
    auth = (lambda: ["the worker found the dump changed"]) if kind == "source" else (lambda: [])
    return proc, auth


class Worker(Processing):
    for _n in [n for n in dir(Processing) if n.startswith("test_")]:
        locals()[_n] = None                     # the in-process tests run in test_processing
    del _n

    def setUp(self):
        super().setUp()
        self.t[0] = time.time()                 # the runner's clock, in step with the worker's
        self.ledger_path = os.path.join(self.root, "ledger.json")
        self.applied = []

    def tearDown(self):
        try:
            rec = json.load(open(os.path.join(self.root, w.RECORD)))
            for q in w.WorkerOwner(self.root).owners(rec) or []:
                os.kill(q, 9)
        except (OSError, ValueError, KeyError):
            pass
        super().tearDown()
        undo_subreaper()

    def accounted(self, r, t):
        """The try's debits: each taken once by the ledger, contiguous from its start, and the
        ledger's own takings for the try summing to exactly that interval."""
        ds = r.worker_debits(t["key"])
        keys = self.ledger().keys
        for d in ds:
            self.assertEqual(keys.count(d["key"]), 1)
        self.assertEqual(ds[0]["key"], t["key"])
        self.assertAlmostEqual(sum(d["s"] for d in ds), ds[-1]["until"] - t["t0"])
        took = sum(s for k, s in self.applied if k == t["key"] or k.startswith(t["key"] + "/"))
        self.assertAlmostEqual(took, ds[-1]["until"] - t["t0"])   # the ledger's total for the try
        return ds

    def ledger(self):
        return R.Ledger(self.ledger_path, 10 ** 4)

    def analysis(self, r, kind="ok", left=None, **kw):
        owner = w.WorkerOwner(self.root, clock=self.tick, grace_s=3.0, **kw)
        r.analysis = aw.WorkerAnalysis(r.processor, owner, FACTORY,
                                       {"root": os.path.join(self.root, "records"), "kind": kind},
                                       remaining_s=left or r.remaining_s, clock=self.tick, poll_s=0.05)
        return r.analysis

    def wire(self, r):
        led = self.ledger()

        def charge(s, key=None):
            ok = led.charge(s, key)
            if ok:
                self.applied.append((key, s))         # what the ledger actually took
            return ok
        r.charge = charge
        r.remaining_s = led.remaining_s
        r.charged, r.charged_under = led.charged, led.charged_under
        return led

    def runner_with(self, plans, kind="ok", **kw):
        self.r = self.started_with(FakeEnzo(plans), self.processor())
        self.led = self.wire(self.r)
        self.analysis(self.r, kind, **kw)
        return self.r

    def restarted(self, plans, kind="ok", analysis=True):
        again = self.proc_runner(FakeEnzo(plans), self.processor())
        self.led = self.wire(again)
        if analysis:
            self.analysis(again, kind)
        return again.load(self.read())        # the worker's ownership is settled inside load

    def archived(self, key):
        p = os.path.join(self.root, "workers", key + ".json")
        return json.load(open(p)) if os.path.exists(p) else None

    def launches(self):
        return len([d for d in os.listdir(self.root) if d.startswith("attempt-")])

    def stored(self):
        d = os.path.join(self.root, "records", "reducer")
        return os.path.isdir(d) and any(f.startswith("save0000") for f in os.listdir(d))


class Program(Worker):
    def test_the_program_does_nothing_without_the_gate(self):
        spec = os.path.join(self.root, "spec.json")
        json.dump({"key": KEY, "save": 0}, open(spec, "w"))
        env = {k: v for k, v in os.environ.items() if not k.startswith("STG04_")}
        c = subprocess.run([sys.executable, "-m", "experiments.stg04_3d.driver.analysis_worker", spec],
                           cwd=aw.REPO, env=env, timeout=60)
        self.assertEqual(c.returncode, w.GATE_RC)
        self.assertFalse(os.path.exists(os.path.join(self.root, "records", "attempts")))

    def spec_edited(self, edit):
        self.runner_with([["sample"], ["sample"]])
        real = aw._atomic_json

        def other(path, obj):
            if "worker-specs" in path:
                obj = edit(dict(obj))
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
        self.assertFalse(os.path.exists(os.path.join(self.root, "records", "attempts", KEY, "manifest.json")))

    def test_a_spec_of_another_key_nonce_or_binding_does_no_work(self):
        for why, edit in (("key", lambda s: dict(s, key="process-0-9-first")),
                          ("nonce", lambda s: dict(s, nonce="0" * 32)),
                          ("start", lambda s: dict(s, bind=dict(s["bind"], t0=s["bind"]["t0"] + 1))),
                          ("seal", lambda s: dict(s, seal="0" * 64, bind=dict(s["bind"], seal="0" * 64)))):
            with self.subTest(why):
                self.tearDown()
                self.setUp()
                self.spec_edited(edit)


class Runner(Worker):
    def test_one_charge_covers_worker_and_parent_and_the_record_is_settled(self):
        self.runner_with([["sample"], ["sample"]])
        self.r.step()
        before = self.led.used_s
        seen = {}
        real = self.r.processor.publish

        def publish(*a, **k):
            seen["t_publish"] = self.tick()     # the parent's own time is part of the try
            return real(*a, **k)
        self.r.processor.publish = publish
        self.r.step()
        t = self.r.checks["0"]["tries"][0]
        self.assertEqual(t["state"], "passed")
        self.assertEqual(self.ledger().keys.count(KEY), 1)
        rec = self.archived(KEY)
        self.assertEqual((rec["state"], rec["state_found"]), ("settled", "running"))
        self.assertGreater(seen["t_publish"], rec["reconciled"])
        self.assertGreater(self.led.used_s - before, rec["charge_s"])   # parent time included
        self.assertEqual(self.r.analysis.verdict(KEY)["outcome"], "ok")
        self.assertIsNotNone(self.r.analysis.receipt(KEY, self.r.processed[0]))
        self.assertFalse(os.path.exists(os.path.join(self.root, w.RECORD)))
        self.assertFalse(w.is_subreaper())     # set for the worker, undone at its close, and checked

    def test_nothing_launches_over_a_live_worker(self):
        self.runner_with([["sample"], ["sample"]])
        self.r.step()
        owner = self.r.analysis.owner
        owner.begin(KEY, 0, 10 ** 6)
        p = owner.spawn(SLEEPER)
        n, used = self.launches(), self.led.used_s
        for call in (self.r.step, self.r.complete, self.r.drain):
            with self.assertRaises(chain.StopRun):
                call()
        self.assertEqual((self.launches(), self.ledger().used_s), (n, used))
        os.kill(p.pid, 9)
        p.wait()

    def test_a_record_not_bound_to_its_try_pauses_and_debits_nothing(self):
        for why in ("no try", "start", "seal"):
            with self.subTest(why):
                self.tearDown()
                self.setUp()
                self.runner_with([["sample"], ["sample"]])
                self.r.step()
                c = self.r.checks.setdefault("0", {"tries": [], "terminal": None})
                c["tries"].append({"attempt": "first", "key": KEY, "state": "started", "t0": self.tick(),
                                   "run": 0, "worker": True})
                self.r._save()
                t = c["tries"][0]
                key = "process-0-7-retry" if why == "no try" else KEY
                bind = {"t0": t["t0"] + (1 if why == "start" else 0), "run": 0, "path": "p",
                        "seal": "0" * 64 if why == "seal" else self.r.done[0]["digest"], "prev": None}
                self.r.analysis.owner.begin(key, 0, 10 ** 6, started=t["t0"], bind=bind)
                n, used = self.launches(), self.ledger().used_s
                with self.assertRaises(chain.StopRun):
                    self.r.step()
                self.assertEqual((self.launches(), self.ledger().used_s), (n, used))
                self.assertTrue(os.path.exists(self.r.analysis.owner.path))
                self.assertIsNone(self.archived(key))

    def test_a_runner_without_its_analysis_worker_never_passes_an_open_record(self):
        self.runner_with([["sample"], ["sample"]])
        self.r.step()
        owner = self.r.analysis.owner
        owner.begin(KEY, 0, 10 ** 6)
        p = owner.spawn(SLEEPER)
        n, used = self.launches(), self.ledger().used_s
        with self.assertRaises(chain.StopRun):  # refused at the reload itself
            self.restarted([["sample"]], analysis=False)
        again = self.proc_runner(FakeEnzo([["sample"]]), self.processor())
        self.wire(again)
        again.done, again.resume, again.checks = self.r.done, self.r.resume, self.r.checks   # had it loaded
        for call in (again.step, again.complete):
            with self.assertRaises(chain.StopRun):
                call()
        self.assertEqual((self.launches(), self.ledger().used_s), (n, used))
        os.kill(p.pid, 9)
        p.wait()

    def test_a_worker_try_left_started_is_not_adopted_by_a_runner_without_one(self):
        self.runner_with([["sample"], ["sample"]])
        self.r.step()

        def publish(*a, **k):
            raise s2.SimulatedCrash("died in publish")
        self.r.processor.publish = publish
        with self.assertRaises(s2.SimulatedCrash):
            self.r.step()
        with self.assertRaises(chain.StopRun):  # the worker's started try, at the reload
            self.restarted([["sample"]], analysis=False)
        self.assertFalse(self.stored())

    def cut(self, where):
        """Run save 0's try with a death at `where`, then restart once."""
        self.runner_with([["sample"], ["sample"], ["sample"]])
        self.r.step()
        dead = s2.SimulatedCrash(f"the parent died at {where}")

        def die(point):
            if point == where:
                raise dead
        if where in ("ended", "archived", "removed"):
            self.r.analysis.owner.hook = die
        elif where in ("verdict", "receipt-written", "accepted"):
            self.r.analysis.hook = die
        elif where == "publish":
            def publish(*a, **k):
                self.tick()
                raise dead
            self.r.processor.publish = publish
        else:                                   # decided, debited, released
            self.r.hook = die
        with self.assertRaises(s2.SimulatedCrash):
            self.r.step()
        died_used = self.ledger().used_s
        again = self.restarted([["sample"]])
        again.step()
        return again, died_used

    def test_every_cut_charges_each_interval_of_the_try_once_and_loses_none(self):
        before_debit = ("ended", "verdict", "receipt-written", "accepted", "publish", "decided")
        after_debit = ("debited", "archived", "removed", "released")
        for where in before_debit + after_debit:
            with self.subTest(where):
                self.tearDown()
                self.setUp()
                again, died_used = self.cut(where)
                t = again.checks["0"]["tries"][0]
                # a death between the receipt and its seal leaves no acceptance: a miss, and the retry
                self.assertEqual(t["state"], "failed" if where == "receipt-written" else "passed")
                self.assertNotIn("pending", t)
                ds = self.accounted(again, t)
                n = 3 if where in before_debit else 4   # before and after the release, and the close, per finish
                self.assertEqual([d["key"] for d in ds], [KEY] + [f"{KEY}/part-{k}" for k in range(1, n)])
                self.assertEqual(self.archived(KEY)["state"], "settled")
                self.assertFalse(os.path.exists(os.path.join(self.root, w.RECORD)))
                self.assertEqual(len(again.processed), 1)       # its pair once, never twice

    def test_a_second_death_in_recovery_finishes_the_decided_outcome_once(self):
        cases = {"passed": "ok", "failed": "once", "source changed": "source"}
        for outcome, kind in cases.items():
            for second in ("debited", "archived", "removed", "released"):
                with self.subTest(outcome=outcome, second=second):
                    self.tearDown()
                    self.setUp()
                    self.runner_with([["sample"], ["sample"], ["sample"]], kind=kind)
                    self.r.step()
                    if outcome == "source changed":
                        self.r._live_seal = lambda x: ["the parent finds the dump changed too"]

                    def first(point):
                        if point == "decided":
                            raise s2.SimulatedCrash("died once the outcome was decided")
                    self.r.hook = first
                    with self.assertRaises(s2.SimulatedCrash):
                        self.r.step()
                    decided = self.read()["checks"]["0"]["tries"][0]
                    self.assertEqual((decided["state"], decided["pending"]["state"]), ("started", outcome))
                    again = self.restarted([["sample"]], kind=kind)   # the same factory: it is bound
                    if outcome == "source changed":
                        again._live_seal = lambda x: ["changed"]

                    def die(point):
                        if point == second:
                            raise s2.SimulatedCrash(f"died again at {second}")
                    if second in ("archived", "removed"):
                        again.analysis.owner.hook = die
                    else:
                        again.hook = die
                    with self.assertRaises(s2.SimulatedCrash):
                        again.step()
                    third = self.restarted([["sample"]], kind=kind)
                    if outcome == "source changed":
                        third._live_seal = lambda x: ["changed"]
                        with self.assertRaises(s2.Terminal):
                            third.step()
                    else:
                        third.step()
                    t = third.checks["0"]["tries"][0]
                    self.assertEqual(t["state"], outcome)
                    self.accounted(third, t)
                    if outcome == "passed":
                        self.assertEqual(len(third.processed), 1)
                    elif outcome == "failed":
                        self.assertEqual(third.checks["0"]["tries"][1]["state"], "passed")
                        self.assertEqual(len(third.processed), 1)
                    else:
                        self.assertTrue(third.checks["0"]["final"])
                        self.assertEqual(len(third.failures), 0)

    def died_at_verdict(self):
        self.runner_with([["sample"], ["sample"], ["sample"]])
        self.r.step()

        def die(point):
            if point == "verdict":
                raise s2.SimulatedCrash("died after the verdict, before the try was journaled")
        self.r.analysis.hook = die
        with self.assertRaises(s2.SimulatedCrash):
            self.r.step()
        self.assertTrue(os.path.exists(os.path.join(self.root, "records", "attempts", KEY, "manifest.json")))
        return os.path.join(self.root, "worker-verdicts", KEY + ".json")

    def test_an_unauthenticated_verdict_is_no_authority(self):
        for why, edit in (("nonce", lambda v: dict(v, nonce="0" * 32)),
                          ("deadline", lambda v: dict(v, deadline=v["deadline"] + 3600)),
                          ("no deadline", lambda v: dict(v, deadline=float("nan"))),
                          ("ok but late", lambda v: dict(v, late=True)),
                          ("ok but exit 1", lambda v: dict(v, exit=1)),
                          ("spec", lambda v: dict(v, spec="0" * 64))):
            with self.subTest(why):
                self.tearDown()
                self.setUp()
                vp = self.died_at_verdict()
                v = json.load(open(vp))
                self.assertEqual(v["outcome"], "ok")
                os.remove(vp)
                with open(vp, "w") as f:
                    f.write(json.dumps(edit(v)))
                again = self.restarted([["sample"]])
                again.step()
                tries = again.checks["0"]["tries"]
                self.assertEqual(tries[0]["state"], "interrupted")         # the complete manifest is not adopted
                self.assertEqual(tries[1]["state"], "passed")
                self.assertIsNone(again.analysis.receipt(KEY))

    def test_a_verdict_is_written_once(self):
        vp = self.died_at_verdict()
        v = json.load(open(vp))
        a = self.r.analysis
        with self.assertRaises(RuntimeError):
            a._write_verdict(KEY, a.record_of(KEY), **{k: v[k] for k in ("exit", "timed_out", "late", "stray")},
                             outcome="failed")
        self.assertEqual(json.load(open(vp)), v)

    def commit_crossing(self, which, crash=False):
        """The absolute deadline passes during the reducer's or the reference's commit, or after
        both read back and checked; with crash, the parent then dies before the try's outcome."""
        self.runner_with([["sample"], ["sample"], ["sample"]])
        self.r.step()
        proc = self.r.processor
        crossed = []

        def jump():
            if not crossed:
                crossed.append(1)
                self.t[0] += 2 * w.DAY_S
        if which in pr.PASSES:
            st = proc.stores[which]
            real = st.commit

            def commit(*a, **k):
                out = real(*a, **k)
                jump()
                return out
            st.commit = commit
        else:
            real = proc.check

            def check(*a, **k):
                jump()
                return real(*a, **k)
            proc.check = check
        if crash:
            def die(point):
                if point == "debited" and crossed:
                    raise s2.SimulatedCrash("died after the late commit, before the outcome")
            self.r.hook = die
            with self.assertRaises(s2.SimulatedCrash):
                self.r.step()
            return self.restarted([["sample"]])
        self.r.step()
        return self.r

    def test_a_deadline_crossed_in_any_commit_or_after_readback_accepts_nothing(self):
        for which in ("reducer", "reference", "readback"):
            for crash in (False, True):
                with self.subTest(which=which, crash=crash):
                    self.tearDown()
                    self.setUp()
                    r = self.commit_crossing(which, crash)
                    if crash:
                        r.step()
                    tries = r.checks["0"]["tries"]
                    self.assertEqual(tries[0]["state"], "failed")          # never accepted
                    self.assertIsNone(r.analysis.receipt(KEY))
                    self.assertEqual(tries[1]["state"], "passed")          # the retry's own pair
                    self.assertIsNotNone(r.analysis.receipt(tries[1]["key"], r.processed[0]))
                    ev = os.path.join(self.root, "records", "reducer", "evidence")
                    self.assertTrue(any(KEY in f for f in os.listdir(ev)))  # the late records set aside

    def test_a_stale_factory_path_or_start_is_not_the_try_s_record(self):
        for why in ("factory", "start"):
            with self.subTest(why):
                self.tearDown()
                self.setUp()
                self.runner_with([["sample"], ["sample"], ["sample"]])
                self.r.step()

                def die(point):
                    if point == "ended":
                        raise s2.SimulatedCrash("died with the record open")
                self.r.analysis.owner.hook = die
                with self.assertRaises(s2.SimulatedCrash):
                    self.r.step()
                state = self.read()
                if why == "start":
                    state["checks"]["0"]["tries"][0]["t0"] += 1
                    self.write(state)
                used = self.ledger().used_s
                again = self.proc_runner(FakeEnzo([["sample"]]), self.processor())
                self.wire(again)
                self.analysis(again, kind="fail" if why == "factory" else "ok")
                with self.assertRaises(chain.StopRun):
                    again.load(self.read())
                self.assertEqual(self.ledger().used_s, used)
                self.assertTrue(os.path.exists(os.path.join(self.root, w.RECORD)))

    def test_a_reload_with_an_unresolved_worker_touches_no_shared_record(self):
        self.runner_with([["sample"], ["sample"], ["sample"]])
        self.r.step()
        self.r.step()                                      # save 0's pair, by a worker
        st = self.r.processor.stores["reducer"]
        path = os.path.join(st.root, "save0000.json")
        with open(path, "a") as f:
            f.write(" ")                                   # a damaged prefix record
        before = open(path).read()
        owner = self.r.analysis.owner
        owner.begin("process-0-9-retry", 0, 10 ** 6)
        p = owner.spawn(SLEEPER)
        used = self.ledger().used_s
        again = self.proc_runner(FakeEnzo([["sample"]]), self.processor())
        self.wire(again)
        self.analysis(again)
        with self.assertRaises(chain.StopRun):
            again.load(self.read())
        bare = self.proc_runner(FakeEnzo([["sample"]]), self.processor())
        with self.assertRaises(chain.StopRun):
            bare.load(self.read())                         # no analysis worker: refused just the same
        self.assertEqual(open(path).read(), before)        # not set aside
        self.assertEqual(self.ledger().used_s, used)
        os.kill(p.pid, 9)
        p.wait()

    def test_refused_reloads_then_a_good_one_charge_each_interval_once(self):
        self.runner_with([["sample"], ["sample"], ["sample"]])
        self.r.step()

        def die(point):
            if point == "decided":
                raise s2.SimulatedCrash("died once the outcome was decided")
        self.r.hook = die
        with self.assertRaises(s2.SimulatedCrash):
            self.r.step()
        good = self.read()
        bad = json.loads(json.dumps(good))
        bad["resume"]["cycle"] = bad["resume"]["cycle"] + 1        # a journal this run refuses
        for _ in range(2):                                         # refused twice
            again = self.proc_runner(FakeEnzo([["sample"]]), self.processor())
            self.wire(again)
            self.analysis(again)
            with self.assertRaises(ValueError):
                again.load(bad)
        again = self.restarted([["sample"]])                       # then the good journal
        again.step()
        t = again.checks["0"]["tries"][0]
        self.assertEqual(t["state"], "passed")
        ds = self.accounted(again, t)
        self.assertEqual(len(ds), 5)                   # two refusals, before and after release, the close

    def test_a_budget_gone_at_the_durable_start_is_no_miss(self):
        self.runner_with([["sample"], ["sample"]])
        self.r.step()
        real = self.r.analysis.can_start
        calls = []

        def can_start(left):
            calls.append(left)
            return len(calls) == 1 and real(left)                  # true for the runner, gone for the worker
        self.r.analysis.can_start = can_start
        with self.assertRaises(chain.StopRun):
            self.r.step()
        t = self.r.checks["0"]["tries"][0]
        self.assertEqual(t["state"], "not launched")
        self.assertFalse(os.path.exists(os.path.join(self.root, w.RECORD)))
        self.r.analysis.can_start = real
        self.r.step()                                              # the next try is the first miss-free one
        self.assertEqual([x["state"] for x in self.r.checks["0"]["tries"]], ["not launched", "passed"])

    def test_a_death_after_the_try_is_journaled_and_before_its_worker_begins_is_no_miss(self):
        self.runner_with([["sample"], ["sample"]])
        self.r.step()

        def die(point):
            if point == "process-started":
                raise s2.SimulatedCrash("died after the try was journaled")
        self.r.hook = die
        with self.assertRaises(s2.SimulatedCrash):
            self.r.step()
        again = self.restarted([["sample"]])
        again.step()
        self.assertEqual([x["state"] for x in again.checks["0"]["tries"]], ["not launched", "passed"])

    def test_an_archived_record_with_altered_inputs_is_not_the_try_s(self):
        for why in ("factory", "start"):
            with self.subTest(why):
                self.tearDown()
                self.setUp()
                self.runner_with([["sample"], ["sample"], ["sample"]])
                self.r.step()

                def die(point):
                    if point == "removed":
                        raise s2.SimulatedCrash("died after the record was archived")
                self.r.analysis.owner.hook = die
                with self.assertRaises(s2.SimulatedCrash):
                    self.r.step()
                self.assertFalse(os.path.exists(os.path.join(self.root, w.RECORD)))
                state = self.read()
                if why == "start":
                    state["checks"]["0"]["tries"][0]["t0"] += 1
                used = self.ledger().used_s
                again = self.proc_runner(FakeEnzo([["sample"]]), self.processor())
                self.wire(again)
                self.analysis(again, kind="fail" if why == "factory" else "ok")
                with self.assertRaises(chain.StopRun):
                    again.load(state)
                self.assertEqual(self.ledger().used_s, used)

    def test_stored_records_need_an_ok_verdict_and_a_whole_sealed_receipt(self):
        for why in ("verdict failed", "no verdict", "completed bool", "completed -inf", "completed before start",
                    "exit False", "exit 0.0", "no seal", "receipt crossed"):
            with self.subTest(why):
                self.tearDown()
                self.setUp()
                self.runner_with([["sample"], ["sample"], ["sample"]])
                self.r.step()
                point = "receipt-written" if why in ("no seal", "receipt crossed") else "accepted"

                crossed = []

                def die(p, point=point):
                    if p == point:
                        if why == "receipt crossed":
                            if not crossed:            # the receipt's write ran past the deadline, once
                                crossed.append(1)
                                self.t[0] += 2 * w.DAY_S
                            return
                        raise s2.SimulatedCrash(f"died at {p}")
                self.r.analysis.hook = die
                if why == "receipt crossed":
                    self.r.step()                          # refused at once: a miss, the retry passes
                    tries = self.r.checks["0"]["tries"]
                    self.assertEqual(tries[0]["state"], "failed")
                    self.assertIn("not durable", tries[0]["why"])
                    continue
                with self.assertRaises(s2.SimulatedCrash):
                    self.r.step()
                vd = os.path.join(self.root, "worker-verdicts")
                vp, rp = os.path.join(vd, KEY + ".json"), os.path.join(vd, KEY + ".accepted.json")

                def edit(path, change):
                    obj = json.load(open(path))
                    os.remove(path)
                    if change is not None:
                        with open(path, "w") as f:
                            f.write(json.dumps(change(obj)))
                if why == "verdict failed":
                    edit(vp, lambda v: dict(v, outcome="failed", exit=1))
                elif why == "no verdict":
                    edit(vp, None)
                elif why.startswith("completed"):
                    val = {"completed bool": True, "completed -inf": float("-inf"),
                           "completed before start": 0.0}[why]
                    edit(rp, lambda r: dict(r, completed=val))
                elif why.startswith("exit"):
                    edit(vp, lambda v: dict(v, exit=False if why == "exit False" else 0.0))
                again = self.restarted([["sample"]])
                again.step()
                tries = again.checks["0"]["tries"]
                self.assertEqual(tries[0]["state"], "failed")       # the stored pair is not its result
                self.assertEqual(tries[1]["state"], "passed")
                self.assertEqual(len(again.processed), 1)

    def test_a_reload_under_a_wrong_root_touches_nothing(self):
        self.runner_with([["sample"], ["sample"], ["sample"]])
        self.r.step()
        self.r.step()
        st = self.r.processor.stores["reducer"]
        path = os.path.join(st.root, "save0000.json")
        with open(path, "a") as f:
            f.write(" ")                                   # a damaged prefix record
        before = open(path).read()
        owner = self.r.analysis.owner
        owner.begin("process-0-9-retry", 0, 10 ** 6)
        p = owner.spawn(SLEEPER)
        used = self.ledger().used_s
        again = self.proc_runner(FakeEnzo([["sample"]]), self.processor())
        self.wire(again)
        a = self.analysis(again)
        a.owner = w.WorkerOwner(os.path.join(self.root, "elsewhere"), clock=self.tick)
        os.makedirs(a.owner.root)
        with self.assertRaises(ValueError):
            again.load(self.read())
        self.assertEqual(open(path).read(), before)
        self.assertEqual(self.ledger().used_s, used)
        os.kill(p.pid, 9)
        p.wait()

    def test_cleanup_at_the_cap_keeps_the_record_and_waits_no_longer(self):
        self.runner_with([["sample"], ["sample"]])
        self.r.step()
        owner = self.r.analysis.owner
        owner.begin(KEY, 0, 30.0)
        p = owner.spawn([sys.executable, "-c", "import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); "
                                               "time.sleep(60)"])
        time.sleep(1.0)                                            # its TERM handler is set
        self.t[0] += 31.0                                          # the cap has passed
        t0 = time.monotonic()
        left = owner.reap()                                        # TERM is ignored; no full grace is waited
        self.assertLess(time.monotonic() - t0, owner.grace_s)
        self.assertTrue(left)
        self.assertTrue(os.path.exists(owner.path))                # unresolved: kept
        os.kill(p.pid, 9)
        p.wait()

    def decided_pass(self, then=None):
        """Save 0's worker try decided "passed" with a death right after; optionally a second death
        in recovery at `then` (its record then archived or removed)."""
        self.runner_with([["sample"], ["sample"], ["sample"]])
        self.r.step()

        def first(point):
            if point == "decided":
                raise s2.SimulatedCrash("died once the pass was decided")
        self.r.hook = first
        with self.assertRaises(s2.SimulatedCrash):
            self.r.step()
        if then is not None:
            again = self.restarted([["sample"]])

            def die(point):
                if point == then:
                    raise s2.SimulatedCrash(f"died again at {then}")
            again.analysis.owner.hook = die
            with self.assertRaises(s2.SimulatedCrash):
                again.step()
        self.assertEqual(self.read()["checks"]["0"]["tries"][0]["pending"]["state"], "passed")

    def test_a_decided_pass_is_finished_only_with_its_whole_proof(self):
        vd = lambda *p: os.path.join(self.root, "worker-verdicts", *p)
        cases = {
            "seal lost": (None, lambda: os.remove(vd(KEY + ".sealed.json"))),
            "receipt lost": (None, lambda: os.remove(vd(KEY + ".accepted.json"))),
            "verdict failed": (None, lambda: self.rewrite(vd(KEY + ".json"), outcome="failed", exit=1)),
            "receipt edited after its seal": ("removed", lambda: self.rewrite(vd(KEY + ".accepted.json"),
                                                                                completed=None, keep=True)),
            "archive not settled": ("removed", lambda: self.rewrite(
                os.path.join(self.root, "workers", KEY + ".json"), state="ended")),
            "archive malformed, no spec": ("removed", lambda: (
                open(os.path.join(self.root, "workers", KEY + ".json"), "w").write("{"),
                os.remove(os.path.join(self.root, "worker-specs", KEY + ".json")))),
        }
        for why, (then, damage) in cases.items():
            with self.subTest(why):
                self.tearDown()
                self.setUp()
                self.decided_pass(then)
                damage()
                again = self.restarted([["sample"]])
                again.step()
                tries = again.checks["0"]["tries"]
                self.assertEqual(tries[0]["state"], "failed")      # never restored as a pass
                self.assertIn("no whole proof", tries[0]["why"])
                self.assertEqual(tries[1]["state"], "passed")      # the retry's own pair
                self.assertEqual(len(again.processed), 1)
                self.assertTrue(any(KEY in n for n in os.listdir(
                    os.path.join(again.processor.stores["reducer"].root, "evidence"))))
                self.accounted(again, tries[0])

    def rewrite(self, path, keep=False, **change):
        obj = json.load(open(path))
        if keep:                                   # the same values, other bytes: a different file
            body = json.dumps(obj, indent=3)
        else:
            obj.update(change)
            body = json.dumps(obj)
        os.remove(path)
        with open(path, "w") as f:
            f.write(body)

    def test_a_pass_whose_proof_is_lost_is_not_a_held_prefix(self):
        self.runner_with([["sample"], ["sample"], ["sample"]])
        self.r.step()
        self.r.step()
        self.assertIsNone(self.r._prefix_problems(0))
        os.remove(os.path.join(self.root, "worker-verdicts", KEY + ".sealed.json"))
        self.assertEqual(self.r._prefix_problems(0), 0)            # nothing is released over it

    def test_anything_left_of_a_worker_is_not_a_launch_that_never_happened(self):
        a = self.analysis(self.started_with(FakeEnzo([["sample"]]), self.processor()))
        self.assertFalse(a.begun(KEY))
        for p in (os.path.join(self.root, "workers", KEY + ".json"),
                  os.path.join(self.root, "worker-verdicts", KEY + ".accepted.json")):
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as f:
                f.write("{")
            self.assertTrue(a.begun(KEY))
            with self.assertRaises(chain.StopRun):        # begun, with no whole record: unknown, a pause
                a.recover(0, "p", "s", None, KEY, lambda: [], 0.0, 0)
            os.remove(p)

    def test_a_confirmed_predecessor_change_survives_deaths_before_the_prefix_is_dropped(self):
        for second in (None, "debited", "released", "processed"):
            with self.subTest(second=second):
                self.tearDown()
                self.setUp()
                self.runner_with([["sample"]] * 5)
                self.r.step()
                self.r.step()                              # save 0's pair
                st = self.r.processor.stores["reducer"]
                key1 = "process-1-1-first"

                def damage_then_die(point):
                    if point == "process-started":         # after the try's own predecessor check
                        with open(os.path.join(st.root, "save0000.json"), "a") as f:
                            f.write(" ")
                    if point == "decided":
                        raise s2.SimulatedCrash("died once the change was decided")
                self.r.hook = damage_then_die
                with self.assertRaises(s2.SimulatedCrash):
                    self.r.step()
                t = self.read()["checks"]["1"]["tries"][0]
                self.assertEqual(t["pending"]["state"], "predecessor changed")
                if second is not None:                     # the reload has dropped save 0 already
                    again = self.restarted([["sample"]] * 3)

                    def die(point):
                        if point == second:
                            raise s2.SimulatedCrash(f"died again at {second}")
                    again.hook = die
                    with self.assertRaises(s2.SimulatedCrash):
                        again.step()
                last = self.restarted([["sample"]] * 3)
                last.step()
                t = last.checks["1"]["tries"][0]
                self.assertEqual(t["state"], "predecessor changed")
                self.assertFalse(os.path.exists(os.path.join(self.root, w.RECORD)))
                self.assertEqual(self.archived(key1)["state"], "settled")
                self.accounted(last, t)
                self.assertEqual([x["state"] for x in last.checks["0"]["tries"]][-1], "passed")  # remade
                self.assertEqual(len(last.failures), 0)

    def test_the_seal_attests_a_completion_made_before_the_deadline(self):
        for how in ("slow seal", "death after the seal", "death before the seal"):
            with self.subTest(how):
                self.tearDown()
                self.setUp()
                self.runner_with([["sample"], ["sample"], ["sample"]])
                self.r.step()
                real = aw._no_clobber

                def slow(path, obj):
                    real(path, obj)
                    if path.endswith(".sealed.json"):
                        self.t[0] += 2 * w.DAY_S           # durable only past the deadline
                        if how == "death after the seal":
                            raise s2.SimulatedCrash("died after the seal was linked")
                    elif path.endswith(".accepted.json") and how == "death before the seal":
                        raise s2.SimulatedCrash("died after the receipt, before the seal")
                aw._no_clobber = slow
                try:
                    if how == "slow seal":
                        self.r.step()
                        r = self.r
                    else:
                        with self.assertRaises(s2.SimulatedCrash):
                            self.r.step()
                        aw._no_clobber = real
                        r = self.restarted([["sample"]])
                        r.step()
                finally:
                    aw._no_clobber = real
                t = r.checks["0"]["tries"][0]
                self.assertEqual(t["state"], "failed" if how == "death before the seal" else "passed")
                ds = self.accounted(r, t)
                if how == "slow seal":                     # the finalization is charged to the try
                    self.assertGreater(ds[-1]["until"] - t["t0"], 2 * w.DAY_S)

    def test_a_receipt_and_seal_of_other_bytes_or_bounds_are_no_acceptance(self):
        self.runner_with([["sample"], ["sample"], ["sample"]])
        self.r.step()
        self.r.step()
        a, rec = self.r.analysis, self.r.analysis.record_of(KEY)
        entry = self.r.processed[0]
        self.assertIsNotNone(a.receipt(KEY, entry, rec))
        sp = os.path.join(self.root, "worker-verdicts", KEY + ".sealed.json")
        good = json.load(open(sp))
        for change in ({"receipt": "0" * 64}, {"margin": good["margin"] / 2}, {"deadline": good["deadline"] + 1},
                       {"checked": rec["deadline"]}, {"checked": True}, {"extra": 1}):
            with self.subTest(change):
                os.remove(sp)
                with open(sp, "w") as f:
                    f.write(json.dumps(dict(good, **change)))
                self.assertIsNone(a.receipt(KEY, entry, rec))
        bad = dict(rec, bind=dict(rec["bind"], margin=float("inf")))
        self.assertTrue(a.binding_problems(bad, 0, rec["bind"]["path"], rec["bind"]["seal"], rec["bind"]["prev"],
                                           rec["started"], 0))

    def test_a_debit_log_that_does_not_match_the_ledger_pauses_before_any_debit(self):
        cases = ("start moved", "gap", "key reused", "seconds inf", "seconds wrong", "entry lost",
                 "log lost", "ledger amount differs", "extra field")
        for why in cases:
            with self.subTest(why):
                self.tearDown()
                self.setUp()
                self.runner_with([["sample"], ["sample"], ["sample"]])
                self.r.step()

                def die(point):
                    if point == "debited":
                        raise s2.SimulatedCrash("died after the first debit")
                self.r.hook = die
                with self.assertRaises(s2.SimulatedCrash):
                    self.r.step()
                lp = os.path.join(self.root, "try-debits.json")
                log = json.load(open(lp))
                ds = log["tries"][KEY]
                if why == "start moved":
                    ds[0]["start"] += 1
                elif why == "gap":
                    ds.append({"key": KEY + "/part-1", "start": ds[0]["until"] + 5, "until": ds[0]["until"] + 6,
                               "s": 1.0})
                elif why == "key reused":
                    ds.append(dict(ds[0], start=ds[0]["until"], until=ds[0]["until"] + 1, s=1.0))
                elif why == "seconds inf":
                    ds[0]["s"] = float("inf")
                elif why == "seconds wrong":
                    ds[0]["s"] = ds[0]["s"] / 2
                elif why == "entry lost":
                    ds.pop()
                elif why == "log lost":
                    os.remove(lp)
                elif why == "extra field":
                    ds[0]["note"] = 1
                if why == "ledger amount differs":
                    led = json.load(open(self.ledger_path))
                    led["amounts"][KEY] += 1            # a self-consistent ledger, at another amount
                    led["used_s"] += 1
                    with open(self.ledger_path, "w") as f:
                        json.dump(led, f)
                elif why != "log lost":
                    with open(lp, "w") as f:
                        json.dump(log, f)
                used = self.ledger().used_s
                with self.assertRaises(chain.StopRun):
                    self.restarted([["sample"]]).step()
                self.assertEqual(self.ledger().used_s, used)        # nothing more was charged

    def test_a_death_after_an_intent_and_before_its_charge_charges_it_once(self):
        for nth in (1, 2, 3):
            with self.subTest(nth=nth):
                self.tearDown()
                self.setUp()
                self.runner_with([["sample"], ["sample"], ["sample"]])
                self.r.step()
                seen = []

                def die(point):
                    if point == "intent-written":
                        seen.append(1)
                        if len(seen) == nth:
                            raise s2.SimulatedCrash(f"died after intent {nth}, before its charge")
                self.r.hook = die
                with self.assertRaises(s2.SimulatedCrash):
                    self.r.step()
                again = self.restarted([["sample"]])
                again.step()
                t = again.checks["0"]["tries"][0]
                self.assertEqual(t["state"], "passed")
                self.accounted(again, t)

    def test_the_final_save_and_cleanup_are_charged_to_the_independently_seen_end(self):
        self.runner_with([["sample"], ["sample"], ["sample"]])
        self.r.step()
        journal, owner = self.r.journal, self.r.analysis.owner
        ends = []

        def slow_journal(state):
            t = state["checks"].get("0", {}).get("tries", [{}])[0]
            journal(state)
            if t.get("state") == "passed":             # the final save is slow
                self.t[0] += 50.0
                ends.append(self.t[0])                 # seen here, when it is durable
        real_close = owner.close

        def slow_close():
            self.t[0] += 30.0
            return real_close()
        self.r.journal, owner.close = slow_journal, slow_close
        self.r.step()
        t = self.r.checks["0"]["tries"][0]
        ds = self.accounted(self.r, t)
        self.assertGreaterEqual(ds[-1]["until"], ends[0])
        self.assertLessEqual(ds[-1]["until"] - ends[0], 2.0)    # one or two reads of the test's clock

    def test_a_death_after_the_final_save_closes_the_try_on_reload(self):
        self.runner_with([["sample"], ["sample"], ["sample"]])
        self.r.step()

        def die(point):
            if point == "processed":
                raise s2.SimulatedCrash("died after the final save")
        self.r.hook = die
        with self.assertRaises(s2.SimulatedCrash):
            self.r.step()
        self.t[0] += 10.0
        seen = self.t[0]
        again = self.restarted([["sample"]])
        t = again.checks["0"]["tries"][0]
        ds = self.accounted(again, t)
        self.assertGreaterEqual(ds[-1]["until"], seen)          # to the reload: more, never less
        n = len(ds)
        self.restarted([["sample"]])                             # closed once
        self.assertEqual(len(self.r.worker_debits(KEY)), n)

    def test_a_late_or_failed_verdict_with_a_complete_manifest_is_a_miss_and_never_adopted(self):
        for outcome in ("late", "failed"):
            with self.subTest(outcome):
                self.tearDown()
                self.setUp()
                vp = self.died_at_verdict()
                v = json.load(open(vp))
                v.update(outcome=outcome, exit=0 if outcome == "late" else 1, late=outcome == "late")
                os.remove(vp)
                aw._atomic_json(vp, v)
                again = self.restarted([["sample"]])
                again.step()
                tries = again.checks["0"]["tries"]
                self.assertEqual(tries[0]["state"], "failed")              # one miss, its own
                self.assertEqual(tries[1]["state"], "passed")              # the retry's pair
                self.assertEqual(self.ledger().keys.count(KEY), 1)
                self.assertEqual(len(again.failures), 0)

    def test_no_verdict_after_a_death_is_an_interruption(self):
        self.runner_with([["sample"], ["sample"], ["sample"]])
        self.r.step()

        def die(point):
            if point == "observed":
                raise s2.SimulatedCrash("died after the exit was seen, before the verdict")
        self.r.analysis.hook = die
        with self.assertRaises(s2.SimulatedCrash):
            self.r.step()
        again = self.restarted([["sample"]])
        again.step()
        self.assertEqual([t["state"] for t in again.checks["0"]["tries"]], ["interrupted", "passed"])

    def test_a_late_success_is_a_miss(self):
        self.runner_with([["sample"], ["sample"]])
        self.r.step()

        def sleep(s):
            time.sleep(1.5)                     # the worker exits meanwhile...
            self.t[0] += 2 * w.DAY_S            # ...and is first seen past its work deadline
        self.r.analysis.sleep = sleep
        with self.assertRaises(chain.Failure):
            self.r.step()
        tries = self.r.checks["0"]["tries"]
        self.assertTrue(all("at or past its work deadline" in t["why"] or "no time left" in t["why"]
                            for t in tries))
        self.assertIn("at or past its work deadline", tries[0]["why"])
        self.assertFalse(self.stored())

    def test_the_deadline_during_the_parent_s_checks_commits_nothing(self):
        self.runner_with([["sample"], ["sample"], ["sample"]])
        self.r.step()
        real = self.r.processor.read
        jumped = []

        def read(p):
            if not jumped:
                jumped.append(1)
                self.t[0] += 2 * w.DAY_S        # the parent's re-read runs past the absolute deadline
            return real(p)
        self.r.processor.read = read
        self.r.step()
        tries = self.r.checks["0"]["tries"]
        self.assertEqual([t["state"] for t in tries], ["failed", "passed"])
        self.assertIn("absolute deadline", tries[0]["why"])

    def test_a_failed_worker_is_one_miss_and_the_retry_runs(self):
        self.runner_with([["sample"], ["sample"]], kind="once")
        self.r.step()
        self.r.step()
        t = self.r.checks["0"]["tries"]
        self.assertEqual([x["state"] for x in t], ["failed", "passed"])
        self.assertIn("exited with 1", t[0]["why"])
        for k in (KEY, "process-0-2-retry"):
            self.assertEqual(self.archived(k)["state"], "settled")
            self.assertEqual(self.ledger().keys.count(k), 1)

    def test_a_worker_past_its_work_deadline_is_reaped_and_is_a_miss(self):
        self.runner_with([["sample"], ["sample"]], kind="slow")
        self.r.step()
        self.r.remaining_s = lambda: 40.0       # the run's budget at the try's start
        self.r.analysis.remaining_s = self.r.remaining_s
        with self.assertRaises(chain.Failure):  # both tries reaped: two misses
            self.r.step()
        tries = self.r.checks["0"]["tries"]
        self.assertTrue(all("ran past its work deadline" in t["why"] for t in tries))
        for t in tries:
            kept = self.archived(t["key"])
            self.assertEqual(kept["state"], "settled")
            self.assertLessEqual(kept["deadline"] - kept["started"], 40.0)
            self.assertEqual(w.WorkerOwner(self.root).owners(kept), [])

    def test_no_time_left_journals_no_try_and_starts_no_worker(self):
        self.runner_with([["sample"], ["sample"]])
        self.r.step()
        self.r.remaining_s = lambda: 0.0
        self.r.analysis.remaining_s = self.r.remaining_s
        with self.assertRaises(chain.StopRun):
            self.r.step()
        self.assertEqual(self.read()["checks"].get("0", {"tries": []})["tries"], [])
        self.assertFalse(os.path.exists(os.path.join(self.root, w.RECORD)))
        self.assertFalse(os.path.exists(os.path.join(self.root, "worker-specs", KEY + ".json")))

    def test_a_reported_source_change_is_terminal_only_when_the_parent_finds_it(self):
        self.runner_with([["sample"], ["sample"], ["sample"]], kind="source")
        self.r.step()
        with self.assertRaises(chain.Failure):  # the dump is unchanged: two ordinary misses
            self.r.step()
        tries = self.r.checks["0"]["tries"]
        self.assertTrue(all("does not find" in t["why"] for t in tries))
        self.assertFalse(self.r.checks["0"].get("final"))

    def test_a_confirmed_source_change_is_terminal_once(self):
        self.runner_with([["sample"], ["sample"], ["sample"]], kind="source")
        self.r.step()
        self.r._live_seal = lambda x: ["the parent finds the dump changed too"]
        with self.assertRaises(s2.Terminal):
            self.r.step()
        st = self.read()["checks"]["0"]
        self.assertEqual(st["tries"][0]["state"], "source changed")
        self.assertTrue(st["final"])
        self.assertEqual(len(self.read()["failures"]), 0)  # not also a run failure
        self.assertEqual(self.ledger().keys.count(KEY), 1)

    def test_a_reported_predecessor_change_is_replayed_only_when_the_parent_finds_it(self):
        a = self.analysis(self.started_with(FakeEnzo([["sample"]]), self.processor()))
        v = {"outcome": "predecessor", "exit": aw.PREDECESSOR, "deadline": time.time() + 99}
        prev = {"i": 0, "reducer": "0" * 64, "reference": "0" * 64}
        a.processor.predecessor_problems = lambda i, p: ["the reducer record of save 0 does not authenticate"]
        with self.assertRaises(pr.PredecessorChanged):
            a._act(1, "p", "s", prev, "process-1-1-first", lambda: [], v)
        a.processor.predecessor_problems = lambda i, p: []
        with self.assertRaises(pr.PairFailed) as e:
            a._act(1, "p", "s", prev, "process-1-1-first", lambda: [], v)
        self.assertNotIsInstance(e.exception, pr.PredecessorChanged)

    def test_a_descendant_left_running_breaks_the_contract_and_is_reaped(self):
        self.runner_with([["sample"], ["sample"], ["sample"]], kind="stray")
        self.r.step()
        with self.assertRaises(chain.Failure):
            self.r.step()
        tries = self.r.checks["0"]["tries"]
        self.assertTrue(all("left processes running" in t["why"] for t in tries))
        for t in tries:
            self.assertEqual(w.WorkerOwner(self.root).owners(self.archived(t["key"])), [])
        self.assertFalse(self.stored())

    def test_a_dead_member_is_cleaned_with_the_leader_last_and_other_children_keep_their_status(self):
        sibling = subprocess.Popen([sys.executable, "-c", "import sys; sys.exit(5)"])  # an Enzo stand-in
        self.runner_with([["sample"], ["sample"]], kind="zombie")
        self.r.step()
        self.r.step()
        self.assertEqual(self.r.checks["0"]["tries"][0]["state"], "passed")
        self.assertEqual(self.r.analysis.verdict(KEY)["outcome"], "ok")
        self.assertEqual(sibling.wait(), 5)


class ProofPaths(Worker):
    """Dots, Dec 27 05:46 UTC, item 1: one proof-aware check of a processed pair on load,
    before the next try, for the prefix and before a release; each pair linked to its try."""

    def setUp(self):
        super().setUp()
        self.freed = [0]

    def free(self):
        return 10 ** 11 + self.freed[0]

    def delete(self, p, files):
        d = os.path.dirname(p)
        self.freed[0] += sum(os.lstat(os.path.join(d, f)).st_blocks * 512 for f in files
                             if os.path.lexists(os.path.join(d, f)))
        return s2.delete_sealed(p, files)

    def lose(self, what, key=KEY):
        os.remove(os.path.join(self.root, "worker-verdicts", key + {"seal": ".sealed.json", "receipt": ".accepted.json",
                                                                     "verdict": ".json"}[what]))

    def evidence(self, tag="unverified"):
        d = os.path.join(self.root, "records", "reducer", "evidence")
        return [n for n in os.listdir(d) if tag in n] if os.path.isdir(d) else []

    def test_a_reload_remakes_a_retained_pair_whose_proof_alone_is_lost(self):
        for what in ("seal", "receipt", "verdict"):
            with self.subTest(what):
                self.tearDown()
                self.setUp()
                self.runner_with([["sample"], ["sample"], ["sample"]])
                self.r.step()
                self.r.step()
                self.assertEqual(self.r.checks["0"]["pair_of"], {"try": KEY, "kind": "worker"})
                self.lose(what)                            # the stores themselves are intact
                again = self.restarted([["sample"], ["sample"]])
                self.assertEqual(again.processed, [])       # not kept on load
                self.assertTrue(self.evidence())
                again.step()
                c = again.checks["0"]
                self.assertNotEqual(c["pair_of"]["try"], KEY)   # remade by a try of its own
                self.assertEqual(c["tries"][-1]["state"], "passed")
                self.assertEqual(again._pair_problems(0, again.processed[0], None), [])

    def test_a_running_step_remakes_the_predecessor_before_the_next_try(self):
        self.runner_with([["sample"]] * 4)
        self.r.step()
        self.r.step()
        self.lose("seal")
        self.r.step()                                      # would start save 1's try on save 0
        c0 = self.r.checks["0"]
        self.assertNotEqual(c0["pair_of"]["try"], KEY)
        t1 = (self.r.checks.get("1") or {"tries": []})["tries"]
        self.assertTrue(all(t.get("prev") == self.r.processed[0] for t in t1))

    def test_a_missing_or_substituted_link_is_a_broken_pair(self):
        def no_link(st):
            st["checks"]["0"].pop("pair_of")

        def other(st):
            st["checks"]["0"]["pair_of"]["try"] = "process-0-2-retry"

        def not_passed(st):
            st["checks"]["0"]["tries"][0]["state"] = "failed"

        def kind(st):
            st["checks"]["0"]["pair_of"]["kind"] = "in-process"
        for change in (no_link, other, not_passed, kind):
            with self.subTest(change.__name__):
                self.tearDown()
                self.setUp()
                self.runner_with([["sample"], ["sample"], ["sample"]])
                self.r.step()
                self.r.step()
                st = self.read()
                change(st)
                again = self.proc_runner(FakeEnzo([["sample"]]), self.processor())
                self.wire(again)
                self.analysis(again)
                again.load(st)
                self.assertEqual(again.processed, [])

    def test_a_released_predecessor_with_its_proof_lost_stops_before_anything_changes(self):
        r = self.started_with(FakeEnzo([["sample"]] * 4), self.processor(), delete=self.delete)
        self.led = self.wire(r)
        self.analysis(r)
        r.retention, r.free_bytes = (lambda i, kind: (kind == "transient", kind)), self.free
        for _ in range(3):
            r.step()
        self.assertEqual(r.done[1]["released"]["state"], "deleted")
        key1 = r.checks["1"]["pair_of"]["try"]
        self.lose("seal", key1)
        before = sorted(os.listdir(os.path.join(self.root, "records", "reducer")))
        again = self.proc_runner(FakeEnzo([["sample"]]), self.processor(), delete=self.delete)
        self.wire(again)
        self.analysis(again)
        again.retention, again.free_bytes = r.retention, self.free
        with self.assertRaises(ValueError) as e:
            again.load(self.read())
        self.assertIn("lost after its dump was deleted", str(e.exception))
        self.assertEqual(sorted(os.listdir(os.path.join(self.root, "records", "reducer"))), before)
        with self.assertRaises(s2.Terminal):                # and in a running process
            r.drain()

    def test_the_close_is_marked_and_not_inferred_from_timestamps(self):
        self.runner_with([["sample"], ["sample"], ["sample"]])
        self.r.step()
        fixed = [self.t[0]]
        self.r.clock = lambda: fixed[0]                    # the runner's clock does not move
        journal = self.r.journal

        def slow(state):
            journal(state)
            t = state["checks"].get("0", {}).get("tries", [{}])[0]
            if t.get("state") == "passed" and not fixed[1:]:
                fixed[0] += 50.0                           # only the final save takes time
                fixed.append(fixed[0])
        self.r.journal = slow
        self.r.step()
        t = self.r.checks["0"]["tries"][0]
        ds = self.accounted(self.r, t)
        self.assertTrue(self.r.worker_closed(KEY))
        self.assertEqual(ds[-1]["s"], 50.0)                # the save's own time, charged
        self.assertEqual(ds[-1]["until"], fixed[1])

    def test_a_death_around_the_close_closes_once_to_a_seen_end(self):
        for where in ("processed", "close intent"):
            with self.subTest(where):
                self.tearDown()
                self.setUp()
                self.runner_with([["sample"], ["sample"], ["sample"]])
                self.r.step()
                seen, intents = [], []

                def die(point):
                    if point == "processed":
                        seen.append(self.t[0])
                        if where == "processed":
                            raise s2.SimulatedCrash("died after the final save, before the close")
                    if point == "intent-written":
                        intents.append(1)
                        if where == "close intent" and seen:
                            raise s2.SimulatedCrash("died after the close intent, before its charge")
                self.r.hook = die
                with self.assertRaises(s2.SimulatedCrash):
                    self.r.step()
                again = self.restarted([["sample"]])
                t = again.checks["0"]["tries"][0]
                ds = self.accounted(again, t)
                self.assertTrue(again.worker_closed(KEY))
                self.assertGreaterEqual(ds[-1]["until"], seen[0])
                n = len(ds)
                self.restarted([["sample"]])
                self.assertEqual(len(again.worker_debits(KEY)), n)   # closed once

    def test_a_close_marker_not_naming_the_last_interval_pauses(self):
        self.runner_with([["sample"], ["sample"], ["sample"]])
        self.r.step()
        self.r.step()
        lp = os.path.join(self.root, "try-debits.json")
        log = json.load(open(lp))
        log["closed"][KEY] = KEY
        with open(lp, "w") as f:
            json.dump(log, f)
        with self.assertRaises(chain.StopRun):
            self.restarted([["sample"]])


class HeldPrefix(ProofPaths):
    """Dots, Dec 27 06:11 UTC: the whole held prefix before any next analysis, and closed
    accounting authenticated against the ledger on disk at every release and completion gate."""
    for _n in [n for n in dir(ProofPaths) if n.startswith("test_")]:
        locals()[_n] = None
    del _n

    def held_runner(self, plans, allow=False):
        r = self.started_with(FakeEnzo(plans), self.processor(), delete=self.delete)
        self.led = self.wire(r)
        self.analysis(r)
        r.retention = (lambda i, kind: (kind == "transient", kind)) if allow else (lambda i, kind: (False, "held"))
        r.free_bytes = self.free
        self.r = r
        return r

    def test_an_earlier_ancestor_s_lost_proof_is_remade_before_the_next_analysis(self):
        r = self.held_runner([["sample"]] * 5)
        for _ in range(3):
            r.step()
        self.assertEqual(len(r.processed), 2)
        key1 = r.checks["1"]["pair_of"]["try"]
        self.lose("seal")                                  # save 0's proof alone; save 1 holds against it
        r.drain()                                          # the analysis of saves 2 and 3 is next
        self.assertNotEqual(r.checks["0"]["pair_of"]["try"], KEY)
        self.assertNotEqual(r.checks["1"]["pair_of"]["try"], key1)
        for t in r.checks["2"]["tries"]:
            self.assertEqual(t["prev"], r.processed[1])    # save 2 ran on the remade pair

    def test_with_every_save_processed_and_none_released_a_lost_proof_is_still_remade(self):
        r = self.held_runner([["sample"]] * 3)
        for _ in range(3):
            r.step()
        r.drain()
        n = len(r.processed)
        self.assertEqual(n, len(r.done))
        self.lose("seal")
        r.drain()                                          # no new try is due: the prefix is held anyway
        self.assertNotEqual(r.checks["0"]["pair_of"]["try"], KEY)
        self.assertEqual(len(r.processed), n)
        self.assertTrue(r.complete())

    def test_a_released_ancestor_with_its_proof_lost_stops_the_next_step_before_any_change(self):
        r = self.held_runner([["sample"]] * 5, allow=True)
        for _ in range(3):
            r.step()
        self.assertEqual(r.done[1]["released"]["state"], "deleted")
        self.lose("seal", r.checks["1"]["pair_of"]["try"])
        before = sorted(os.listdir(os.path.join(self.root, "records", "reducer")))
        with self.assertRaises(s2.Terminal):
            r.drain()                                      # before save 2's analysis
        self.assertEqual(sorted(os.listdir(os.path.join(self.root, "records", "reducer"))), before)
        self.assertNotIn("2", r.checks)

    def test_a_downstream_try_orphaned_by_an_ancestor_keeps_its_predecessor(self):
        r = self.held_runner([["sample"]] * 5)
        for _ in range(3):
            r.step()

        def die(point):
            if point == "decided":
                raise s2.SimulatedCrash("died once save 2's try was decided")
        r.hook = die
        with self.assertRaises(s2.SimulatedCrash):
            r.drain()
        st = self.read()
        t2 = st["checks"]["2"]["tries"][0]
        self.assertEqual(t2["pending"]["state"], "passed")
        self.lose("seal")                                  # save 0's proof
        again = self.proc_runner(FakeEnzo([["sample"]] * 3), self.processor(), delete=self.delete)
        self.wire(again)
        self.analysis(again)
        again.retention, again.free_bytes = r.retention, self.free
        again.load(st)
        self.assertEqual(again.processed, [])
        again.drain()
        t = again.checks["2"]["tries"][0]
        self.assertEqual(t["state"], "predecessor changed")
        self.assertEqual(t["prev"], t2["prev"])            # its own predecessor, kept
        self.assertEqual(self.archived(t["key"])["state"], "settled")
        self.accounted(again, t)
        self.assertNotEqual(again.checks["0"]["pair_of"]["try"], KEY)

    def test_damaged_accounting_in_a_live_process_releases_nothing_and_completes_nothing(self):
        lp = lambda: os.path.join(self.root, "try-debits.json")

        def marker(_):
            log = json.load(open(lp()))
            log["closed"][KEY] = KEY
            json.dump(log, open(lp(), "w"))

        def interval(_):
            log = json.load(open(lp()))
            log["tries"][KEY].pop(1)
            json.dump(log, open(lp(), "w"))

        def no_ledger(_):
            os.remove(self.ledger_path)

        def aggregate(_):
            led = json.load(open(self.ledger_path))
            led["used_s"] += 5.0
            json.dump(led, open(self.ledger_path, "w"))
        for damage in (marker, interval, no_ledger, aggregate):
            with self.subTest(damage.__name__):
                self.tearDown()
                self.setUp()
                r = self.held_runner([["sample"]] * 3)
                for _ in range(3):
                    r.step()
                r.drain()
                self.assertTrue(r.complete())
                damage(r)
                with self.assertRaises(chain.StopRun):
                    r.complete()                           # no success over it
                r.retention = lambda i, kind: (kind == "transient", kind)   # deletion now allowed
                with self.assertRaises(chain.StopRun):
                    r.drain()
                try:
                    done = r.complete()
                except chain.StopRun:
                    done = False
                self.assertFalse(done)
                self.assertTrue(all("released" not in x for x in r.done))
                self.assertTrue(all(os.path.exists(os.path.join(self.root, x["path"])) for x in r.done))



# -- the same worker tests on the run's version-3 ledger (W2b-2) -----------------------------------
class _V3Clock:
    """The test's clock on the version-3 ledger: reading it reads the ledger's coordinate, and
    setting it moves only the parent's boot clock forward by the difference (an artificial,
    parent-only advance: a child's projection never sees it, which is what each such test uses it
    for). Genuine same-coordinate agreement with a child is tested on its own, with no advance."""

    def __init__(self, test):
        self.test = test

    def __getitem__(self, i):
        return self.test.led3.now()

    def __setitem__(self, i, v):
        self.test.skew[0] += max(0.0, v - self.test.led3.now())


class V3:
    """Mixed in before a worker test class: its runners on a real version-3 ledger on the real
    boot (boot id and CLOCK_BOOTTIME, wall time), with chunk tries ("s2"), named analysis tries
    ("a2"), the ledger's one clock for the runner, the adapter, the worker's owner and its parent
    side, and no amount ledger."""
    BUDGET_S = 10 ** 6

    def setUp(self):
        super().setUp()
        from experiments.stg04_3d.driver import ledger as lg
        self.skew = [0.0]
        self.led3 = lg.Ledger(os.path.join(self.root, "run-ledger.json"), self.BUDGET_S,
                              run={"nonce": "e" * 32, "role": "T2"}, wall=time.time,
                              boottime=lambda: lg._boottime() + self.skew[0])
        self.t = _V3Clock(self)
        self.ledger_path = self.led3.path

    def tearDown(self):
        try:
            self.led3.close()
        except Exception:
            pass
        super().tearDown()

    def tick(self):
        return self.led3.now()

    def proc_runner(self, fake, proc, **kw):
        from experiments.stg04_3d.driver.tries import Named, Tries
        r = super().proc_runner(fake, proc, **kw)
        owner = "T2:" + "e" * 32
        r.tries = Tries(self.led3, owner, "s2")
        r.tries.save = r._save
        r.named = Named(self.led3, owner, "a2")
        r.charge = r.remaining_s = r.charged = r.charged_under = None
        return r

    def wire(self, r):
        return self.ledger()

    def ledger(self):
        """The legacy tests' view of the ledger, read from the version-3 one: the analysis try keys
        it holds (each one interval) and the union it has used."""
        led = self.led3

        class View:
            @property
            def keys(self):
                return [k[3:] for k in led.intervals() if k.startswith("a2/")]

            @property
            def used_s(self):                      # what has been settled: the union of its spans
                from experiments.stg04_3d.driver import ledger as lg
                return lg.union_s([(v["start"], v["end"]) for v in led.intervals().values() if v["end"] is not None])
        return View()

    def burn(self, leave=0.0):
        from experiments.stg04_3d.driver import ledger as lg
        n = 0
        while self.led3.remaining_s() > leave + 1e-6:
            cap = min(self.led3.remaining_s() - leave, lg.DAY_S)
            self.led3.begin(f"burn/{n}", "burner", cap)
            self.skew[0] += cap
            self.led3.settle(f"burn/{n}", "burner")
            n += 1

    def accounted(self, r, t):
        """The try's time on the version-3 ledger: one interval from its journaled start, settled
        exactly at the closing endpoint of its log, whose parts are contiguous from that start."""
        ds = r.worker_debits(t["key"])
        iv = self.led3.interval("a2/" + t["key"])
        self.assertEqual((iv["start"], ds[0]["start"]), (t["t0"], t["t0"]))
        for a, b in zip(ds, ds[1:]):
            self.assertEqual(a["until"], b["start"])
        self.assertTrue(r.worker_closed(t["key"]))
        self.assertEqual(iv["end"], ds[-1]["until"])
        return ds

    def analysis(self, r, kind="ok", left=None, **kw):
        owner = w.WorkerOwner(self.root, clock=self.led3.now, grace_s=3.0, **kw)
        r.analysis = aw.WorkerAnalysis(r.processor, owner, FACTORY,
                                       {"root": os.path.join(self.root, "records"), "kind": kind},
                                       remaining_s=left or r.named.left, clock=self.led3.now, poll_s=0.05)
        return r.analysis


class ProgramV3(V3, Program):
    pass


class RunnerV3(V3, Runner):
    # the legacy tests below count the amount ledger's charges; on the version-3 ledger the try is
    # one interval and the log's parts are evidence: before the release and the close (W2b-2)
    def test_every_cut_charges_each_interval_of_the_try_once_and_loses_none(self):
        before_debit = ("ended", "verdict", "receipt-written", "accepted", "publish", "decided")
        after_debit = ("debited", "archived", "removed", "released")
        for where in before_debit + after_debit:
            with self.subTest(where):
                self.tearDown()
                self.setUp()
                again, _ = self.cut(where)
                t = again.checks["0"]["tries"][0]
                self.assertEqual(t["state"], "failed" if where == "receipt-written" else "passed")
                self.assertNotIn("pending", t)
                ds = self.accounted(again, t)
                n = 2 if where in before_debit else 3       # the part before the release, and the close
                self.assertEqual([d["key"] for d in ds], [KEY] + [f"{KEY}/part-{k}" for k in range(1, n)])
                self.assertEqual(self.ledger().keys.count(KEY), 1)
                self.assertEqual(self.archived(KEY)["state"], "settled")
                self.assertEqual(len(again.processed), 1)

    def test_refused_reloads_then_a_good_one_charge_each_interval_once(self):
        self.runner_with([["sample"], ["sample"], ["sample"]])
        self.r.step()

        def die(point):
            if point == "decided":
                raise s2.SimulatedCrash("died once the outcome was decided")
        self.r.hook = die
        with self.assertRaises(s2.SimulatedCrash):
            self.r.step()
        bad = json.loads(json.dumps(self.read()))
        bad["resume"]["cycle"] = bad["resume"]["cycle"] + 1
        for _ in range(2):
            again = self.proc_runner(FakeEnzo([["sample"]]), self.processor())
            self.analysis(again)
            with self.assertRaises(ValueError):
                again.load(bad)
            self.assertIsNone(self.led3.interval("a2/" + KEY)["end"])   # left open: still counted
        again = self.restarted([["sample"]])
        again.step()
        t = again.checks["0"]["tries"][0]
        self.assertEqual(t["state"], "passed")
        self.assertEqual(len(self.accounted(again, t)), 2)

    def test_a_debit_log_that_does_not_match_the_ledger_pauses_before_any_debit(self):
        cases = ("start moved", "gap", "key reused", "seconds inf", "seconds wrong", "extra field",
                 "past the last accepted time", "interval settled with the log open", "ledger interval moved")
        for why in cases:
            with self.subTest(why):
                self.tearDown()
                self.setUp()
                self.runner_with([["sample"], ["sample"], ["sample"]])
                self.r.step()

                def die(point):
                    if point == "debited":
                        raise s2.SimulatedCrash("died after the first part")
                self.r.hook = die
                with self.assertRaises(s2.SimulatedCrash):
                    self.r.step()
                lp = os.path.join(self.root, "try-debits.json")
                log = json.load(open(lp))
                ds = log["tries"][KEY]
                if why == "start moved":
                    ds[0]["start"] += 1
                elif why == "gap":
                    ds.append({"key": KEY + "/part-1", "start": ds[0]["until"] + 5, "until": ds[0]["until"] + 6,
                               "s": 1.0})
                elif why == "key reused":
                    ds.append(dict(ds[0], start=ds[0]["until"], until=ds[0]["until"] + 1, s=1.0))
                elif why == "seconds inf":
                    ds[0]["s"] = float("inf")
                elif why == "seconds wrong":
                    ds[0]["s"] = ds[0]["s"] / 2
                elif why == "extra field":
                    ds[0]["note"] = 1
                elif why == "past the last accepted time":
                    ds[0]["until"] += 10 ** 5
                    ds[0]["s"] = ds[0]["until"] - ds[0]["start"]
                elif why == "interval settled with the log open":
                    self.led3.settle("a2/" + KEY, "T2:" + "e" * 32)
                if why == "ledger interval moved":
                    led = json.load(open(self.ledger_path))
                    led["intervals"]["a2/" + KEY]["start"] += 1
                    with open(self.ledger_path, "w") as f:
                        json.dump(led, f)
                else:
                    with open(lp, "w") as f:
                        json.dump(log, f)
                end = self.led3.interval("a2/" + KEY)["end"] if why != "ledger interval moved" else None
                with self.assertRaises(chain.StopRun):
                    self.restarted([["sample"]]).step()
                if why != "ledger interval moved":
                    self.assertEqual(self.led3.interval("a2/" + KEY)["end"], end)   # nothing settled

    def test_a_death_after_an_intent_and_before_its_charge_charges_it_once(self):
        for nth in (1, 2):                          # the part before the release, the closing part
            with self.subTest(nth=nth):
                self.tearDown()
                self.setUp()
                self.runner_with([["sample"], ["sample"], ["sample"]])
                self.r.step()
                seen = []

                def die(point):
                    if point == "intent-written":
                        seen.append(1)
                        if len(seen) == nth:
                            raise s2.SimulatedCrash(f"died after part {nth}")
                self.r.hook = die
                with self.assertRaises(s2.SimulatedCrash):
                    self.r.step()
                if nth == 2:                        # the one transient: the endpoint logged, unsettled
                    self.assertTrue(self.r.worker_closed(KEY))
                    self.assertIsNone(self.led3.interval("a2/" + KEY)["end"])
                    until = self.r.worker_debits(KEY)[-1]["until"]
                again = self.restarted([["sample"]])
                again.step()
                t = again.checks["0"]["tries"][0]
                self.assertEqual(t["state"], "passed")
                ds = self.accounted(again, t)
                if nth == 2:
                    self.assertEqual(ds[-1]["until"], until)    # settled at the logged endpoint

    def test_the_final_save_and_cleanup_are_charged_to_the_independently_seen_end(self):
        self.runner_with([["sample"], ["sample"], ["sample"]])
        self.r.step()
        journal, owner = self.r.journal, self.r.analysis.owner
        closed, saved = [], []

        def slow_journal(state):
            t = state["checks"].get("0", {}).get("tries", [{}])[0]
            journal(state)
            if t.get("state") == "passed":
                self.t[0] += 50.0                  # the outcome's save: after the settle
                saved.append(self.t[0])
        real_close = owner.close

        def slow_close():
            self.t[0] += 30.0                      # the archive and cleanup: inside the interval
            closed.append(self.t[0])
            return real_close()
        self.r.journal, owner.close = slow_journal, slow_close
        self.r.step()
        t = self.r.checks["0"]["tries"][0]
        ds = self.accounted(self.r, t)
        self.assertGreaterEqual(ds[-1]["until"], closed[0])
        self.assertLess(ds[-1]["until"], saved[0])

    def test_a_death_after_the_final_save_closes_the_try_on_reload(self):
        self.runner_with([["sample"], ["sample"], ["sample"]])
        self.r.step()
        for point in ("worker-closed", "processed"):   # after the settle, and after the outcome
            with self.subTest(point):
                self.tearDown()
                self.setUp()
                self.runner_with([["sample"], ["sample"], ["sample"]])
                self.r.step()

                def die(p, point=point):
                    if p == point:
                        raise s2.SimulatedCrash(f"died at {point}")
                self.r.hook = die
                with self.assertRaises(s2.SimulatedCrash):
                    self.r.step()
                n = len(self.r.worker_debits(KEY))
                iv = self.led3.interval("a2/" + KEY)
                again = self.restarted([["sample"]])
                again.step()
                t = again.checks["0"]["tries"][0]
                self.assertEqual(t["state"], "passed")
                ds = self.accounted(again, t)
                self.assertEqual((len(ds), self.led3.interval("a2/" + KEY)["end"]), (n, iv["end"]))

    def test_a_budget_gone_at_the_durable_start_is_no_miss(self):
        self.runner_with([["sample"], ["sample"]])
        self.r.step()
        real = self.r.analysis.can_start
        calls = []

        def can_start(left):
            calls.append(left)
            return len(calls) == 1 and real(left)      # true before the reservation, not on the interval
        self.r.analysis.can_start = can_start
        with self.assertRaises(chain.StopRun):
            self.r.step()
        t = self.r.checks["0"]["tries"][0]
        self.assertEqual(t["state"], "paused")         # a budget pause on the v3 ledger: no miss
        self.assertIsNotNone(self.led3.interval("a2/" + KEY)["end"])
        self.assertFalse(os.path.exists(os.path.join(self.root, w.RECORD)))
        self.r.analysis.can_start = real
        self.r.step()
        self.assertEqual([x["state"] for x in self.r.checks["0"]["tries"]], ["paused", "passed"])

    def test_a_worker_past_its_work_deadline_is_reaped_and_is_a_miss(self):
        self.runner_with([["sample"], ["sample"]], kind="slow")
        self.r.step()
        self.r.interval_s = 40.0                   # each try's interval: 40 s
        with self.assertRaises(chain.Failure):
            self.r.step()
        tries = self.r.checks["0"]["tries"]
        self.assertTrue(all("ran past its work deadline" in t["why"] for t in tries))
        for t in tries:
            kept = self.archived(t["key"])
            iv = self.led3.interval("a2/" + t["key"])
            self.assertEqual(kept["state"], "settled")
            self.assertEqual((kept["started"], kept["deadline"]), (iv["start"], iv["deadline"]))
            self.assertLessEqual(kept["deadline"] - kept["started"], 40.0)
            self.assertEqual(kept["anchor"], self.led3.projection())
            self.assertEqual(w.WorkerOwner(self.root).owners(kept), [])

    def test_a_decided_pass_is_finished_only_with_its_whole_proof(self):
        """As the legacy test, except that a lost or unsettled archive leaves no proof that the
        worker is gone: a pause with the interval open, never a miss (Dots, 00:28 UTC, item 3)."""
        vd = lambda *p: os.path.join(self.root, "worker-verdicts", *p)
        cases = {
            "seal lost": (None, lambda: os.remove(vd(KEY + ".sealed.json")), "failed"),
            "receipt lost": (None, lambda: os.remove(vd(KEY + ".accepted.json")), "failed"),
            "verdict failed": (None, lambda: self.rewrite(vd(KEY + ".json"), outcome="failed", exit=1), "failed"),
            "receipt edited after its seal": ("removed", lambda: self.rewrite(vd(KEY + ".accepted.json"),
                                                                                completed=None, keep=True), "failed"),
            "archive not settled": ("removed", lambda: self.rewrite(
                os.path.join(self.root, "workers", KEY + ".json"), state="ended"), "pause"),
            "archive malformed, no spec": ("removed", lambda: (
                open(os.path.join(self.root, "workers", KEY + ".json"), "w").write("{"),
                os.remove(os.path.join(self.root, "worker-specs", KEY + ".json"))), "pause"),
        }
        for why, (then, damage, want) in cases.items():
            with self.subTest(why):
                self.tearDown()
                self.setUp()
                self.decided_pass(then)
                damage()
                again = self.restarted([["sample"]])
                if want == "pause":
                    with self.assertRaises(chain.StopRun) as e:
                        again.step()
                    self.assertIn("gone is unknown", str(e.exception))
                    self.assertIsNone(self.led3.interval("a2/" + KEY)["end"])   # kept open
                    self.assertEqual(len(again.checks["0"]["tries"]), 1)        # nothing new
                    continue
                again.step()
                tries = again.checks["0"]["tries"]
                self.assertEqual(tries[0]["state"], "failed")
                self.assertIn("no whole proof", tries[0]["why"])
                self.assertEqual(tries[1]["state"], "passed")
                self.accounted(again, tries[0])

    def test_no_time_left_journals_no_try_and_starts_no_worker(self):
        self.runner_with([["sample"], ["sample"]])
        self.r.step()
        self.burn()
        with self.assertRaises(chain.StopRun):
            self.r.step()
        self.assertEqual(self.read()["checks"].get("0", {"tries": []})["tries"], [])
        self.assertFalse(os.path.exists(os.path.join(self.root, w.RECORD)))
        self.assertFalse(os.path.exists(os.path.join(self.root, "worker-specs", KEY + ".json")))


class ProofPathsV3(V3, ProofPaths):
    def test_the_close_is_marked_and_not_inferred_from_timestamps(self):
        self.runner_with([["sample"], ["sample"], ["sample"]])
        self.r.step()
        journal, marks = self.r.journal, []

        def watch(state):
            t = state["checks"].get("0", {}).get("tries", [{}])[0]
            if t.get("state") == "passed":
                marks.append(self.r.worker_closed(KEY))   # the close comes before the outcome
            journal(state)
        self.r.journal = watch
        self.r.step()
        t = self.r.checks["0"]["tries"][0]
        ds = self.accounted(self.r, t)
        self.assertEqual(marks[:1], [True])          # the first save of the outcome: already closed
        self.assertEqual(self.led3.interval("a2/" + KEY)["end"], ds[-1]["until"])

    def test_a_death_around_the_close_closes_once_to_a_seen_end(self):
        for where in ("close part", "worker-closed", "processed"):
            with self.subTest(where):
                self.tearDown()
                self.setUp()
                self.runner_with([["sample"], ["sample"], ["sample"]])
                self.r.step()
                intents = []

                def die(point):
                    if point == "intent-written":
                        intents.append(1)
                        if where == "close part" and len(intents) == 2:
                            raise s2.SimulatedCrash("died after the closing part, before the settle")
                    if point == where:
                        raise s2.SimulatedCrash(f"died at {where}")
                self.r.hook = die
                with self.assertRaises(s2.SimulatedCrash):
                    self.r.step()
                until = self.r.worker_debits(KEY)[-1]["until"]
                again = self.restarted([["sample"]])
                again.step()
                t = again.checks["0"]["tries"][0]
                ds = self.accounted(again, t)
                self.assertEqual(ds[-1]["until"], until)          # the logged endpoint, once
                n = len(ds)
                self.restarted([["sample"]])
                self.assertEqual(len(again.worker_debits(KEY)), n)


class HeldPrefixV3(V3, HeldPrefix):
    pass


class WorkerOnLedger(V3, Worker):
    """W2b-2: the worker try on the version-3 ledger (Dots, Dec 30 23:36 UTC)."""

    def test_the_interval_is_begun_before_the_intent_and_bound_into_the_record(self):
        self.runner_with([["sample"], ["sample"]])
        self.r.step()
        seen = []

        def hook(point):
            if point == "process-started":
                seen.append((self.led3.interval("a2/" + KEY) is not None, os.path.exists(os.path.join(self.root, w.RECORD))))
        self.r.hook = hook
        self.r.step()
        self.assertEqual(seen, [(True, False)])            # the interval first, then the intent
        t = self.r.checks["0"]["tries"][0]
        iv, rec = self.led3.interval("a2/" + KEY), self.archived(KEY)
        want = {"owner": "T2:" + "e" * 32, "anchor": self.led3.projection(), "deadline": iv["deadline"]}
        self.assertEqual(t["ledger_interval"], want)
        self.assertEqual((rec["started"], rec["deadline"], rec["anchor"]), (iv["start"], iv["deadline"], want["anchor"]))
        self.assertEqual(rec["bind"]["ledger"], want)
        spec = json.load(open(os.path.join(self.root, "worker-specs", KEY + ".json")))
        self.assertEqual(spec["ledger"], want)             # in the spec, so in its digest's chain
        self.assertEqual(self.r.analysis.verdict(KEY)["spec"], rec["bind"]["spec"])
        self.accounted(self.r, t)

    def test_a_child_computes_the_parents_coordinate(self):
        a = self.led3.projection()                          # no artificial advance here
        before = self.led3.now()
        code = ("import json,sys; from experiments.stg04_3d.driver import ledger as lg; "
                "print(repr(lg.project(json.loads(sys.argv[1]))))")
        out = subprocess.run([sys.executable, "-c", code, json.dumps(a)], cwd=aw.REPO, capture_output=True,
                             text=True, timeout=60)
        after = self.led3.now()
        child = float(out.stdout.strip())
        self.assertTrue(before <= child <= after, (before, child, after))

    def test_a_parent_wall_clock_jump_does_not_move_the_deadline(self):
        self.runner_with([["sample"], ["sample"]])
        self.r.step()
        real = self.led3.wall
        jump = [0.0]
        self.led3.wall = lambda: real() + jump[0]

        def hook(point):
            if point == "process-started":
                jump[0] = -7200.0                           # the wall clock set back two hours
        self.r.hook = hook
        self.r.step()
        t = self.r.checks["0"]["tries"][0]
        rec = self.archived(KEY)
        self.assertEqual((t["state"], rec["deadline"]), ("passed", t["deadline"]))
        self.assertGreater(self.led3.now(), t["t0"])        # the coordinate went on, not back

    def cut_at(self, point, owner_hook=False):
        self.runner_with([["sample"], ["sample"], ["sample"]])
        self.r.step()

        def die(p):
            if p == point:
                raise s2.SimulatedCrash(f"died at {point}")
        if owner_hook:
            self.r.analysis.owner.hook = die
        else:
            self.r.hook = die
        with self.assertRaises(s2.SimulatedCrash):
            self.r.step()

    def test_a_cut_after_the_reservation_or_the_begin_is_no_miss_and_launches_nothing_over_it(self):
        for point, interval in (("process-reserved", False), ("process-started", True)):
            with self.subTest(point):
                self.tearDown()
                self.setUp()
                self.cut_at(point)
                self.assertEqual(self.led3.interval("a2/" + KEY) is not None, interval)
                self.assertFalse(os.path.exists(os.path.join(self.root, w.RECORD)))
                again = self.restarted([["sample"]])
                again.step()
                ts = again.checks["0"]["tries"]
                if interval:
                    self.assertEqual([x["state"] for x in ts], ["not launched", "passed"])
                    self.accounted(again, ts[0])             # its interval closed and settled once
                else:
                    self.assertEqual([x["state"] for x in ts], ["passed"])   # the reservation voided
                self.assertEqual(again.failures, [])

    def test_a_cut_after_the_intent_or_the_spawn_is_resolved_from_the_record(self):
        for point in ("spawning-written", "bound"):
            with self.subTest(point):
                self.tearDown()
                self.setUp()
                self.cut_at(point, owner_hook=True)
                rec = json.load(open(os.path.join(self.root, w.RECORD)))
                if point == "bound":                  # the child, held at its gate, is stopped
                    for q in w.WorkerOwner(self.root).owners(rec) or []:
                        os.kill(q, 9)
                    self.assertTrue(self.until_gone(rec))
                else:                                 # no child: past its startup window
                    self.t[0] += w.STARTUP_S + w.MARGIN_S + 1.0
                again = self.restarted([["sample"]])
                again.step()
                ts = again.checks["0"]["tries"]
                self.assertEqual(ts[-1]["state"], "passed")
                for x in ts:
                    self.accounted(again, x)
                self.assertFalse(os.path.exists(os.path.join(self.root, w.RECORD)))

    def until_gone(self, rec, s=15.0):
        end = time.time() + s
        while time.time() < end:
            if w.WorkerOwner(self.root).owners(rec) == []:
                return True
            time.sleep(0.05)
        return False

    def test_a_ledger_refusal_at_the_spawn_is_a_pause_and_no_miss(self):
        from experiments.stg04_3d.driver.tries import LedgerStop
        self.runner_with([["sample"], ["sample"]])
        self.r.step()
        real = self.r.named.admit
        n = []

        def admit(name):
            n.append(1)
            if len(n) == 1:
                raise LedgerStop("the run's clock was refused")
            return real(name)
        self.r.named.admit = admit
        with self.assertRaises(LedgerStop):
            self.r.step()
        self.assertEqual(self.r.analysis.verdict(KEY)["outcome"], "refused")
        self.assertFalse(os.path.exists(os.path.join(self.root, "records", "attempts", KEY, "manifest.json")))
        again = self.restarted([["sample"]])
        again.step()
        ts = again.checks["0"]["tries"]
        self.assertEqual([x["state"] for x in ts], ["not launched", "passed"])
        self.assertEqual([x["attempt"] for x in ts], ["first", "first"])   # no retry used
        self.assertEqual(again.failures, [])

    def test_a_spawn_refused_by_its_own_check_is_no_miss(self):
        self.runner_with([["sample"], ["sample"]])
        self.r.step()
        owner = self.r.analysis.owner
        real = owner.spawn

        def spawn(*a, **k):
            owner.spawn = real
            raise w.SpawnRefused("the controller cannot become its workers' reaper; nothing is spawned")
        owner.spawn = spawn
        with self.assertRaises(chain.StopRun):
            self.r.step()
        ts = self.r.checks["0"]["tries"]
        self.assertEqual(ts[0]["state"], "not launched")
        self.accounted(self.r, ts[0])
        self.r.step()
        self.assertEqual([x["state"] for x in self.r.checks["0"]["tries"]], ["not launched", "passed"])

    def test_an_altered_anchor_in_the_record_or_the_journal_is_refused(self):
        for where in ("record", "journal"):
            with self.subTest(where):
                self.tearDown()
                self.setUp()
                self.cut_at("ended", owner_hook=True)
                if where == "record":
                    p = os.path.join(self.root, w.RECORD)
                    rec = json.load(open(p))
                    rec["anchor"] = dict(rec["anchor"], wall0=rec["anchor"]["wall0"] + 1.0)
                    w._atomic_json(p, rec)
                    state = self.read()
                else:
                    state = self.read()
                    li = state["checks"]["0"]["tries"][0]["ledger_interval"]
                    li["anchor"] = dict(li["anchor"], wall0=li["anchor"]["wall0"] + 1.0)
                again = self.proc_runner(FakeEnzo([["sample"]]), self.processor())
                self.analysis(again)
                with self.assertRaises(chain.StopRun):
                    again.load(state)
                self.assertIsNone(self.led3.interval("a2/" + KEY)["end"])   # nothing settled
                self.assertTrue(os.path.exists(os.path.join(self.root, w.RECORD)))

    # -- W2b-2 revise (Dots, Dec 31 00:28 UTC) ----------------------------------------------------
    def popens(self, r):
        owner, real, n = r.analysis.owner, r.analysis.owner.popen, []

        def popen(*a, **k):
            n.append(1)
            return real(*a, **k)
        owner.popen = popen
        return n

    def test_a_reserve_pause_after_the_begin_reopens_from_disk(self):
        for cut in (True, False):
            with self.subTest(cut=cut):
                self.tearDown()
                self.setUp()
                self.runner_with([["sample"], ["sample"]])
                self.r.step()
                real, calls = self.r.analysis.can_start, []

                def can_start(left):
                    calls.append(left)
                    return len(calls) == 1 and real(left)        # room before, none on the interval
                self.r.analysis.can_start = can_start
                if cut:
                    def die(point):
                        if point == "decided":
                            raise s2.SimulatedCrash("died in the pause")
                    self.r.hook = die
                    with self.assertRaises(s2.SimulatedCrash):
                        self.r.step()
                else:
                    with self.assertRaises(chain.StopRun):
                        self.r.step()
                again = self.restarted([["sample"]])           # a new runner, from the journal on disk
                again.step()
                ts = again.checks["0"]["tries"]
                self.assertEqual([(x["state"], x["attempt"]) for x in ts], [("paused", "first"), ("passed", "first")])
                self.assertFalse(again.analysis.begun(KEY))     # no record, spec or verdict for it
                self.accounted(again, ts[0])                    # closed and settled once
                self.assertEqual(again.failures, [])

    def test_a_slow_preparation_is_refused_at_the_spawns_boundary_with_no_process(self):
        self.runner_with([["sample"], ["sample"]])
        self.r.step()
        n = self.popens(self.r)
        real = w.shim_argv

        def slow(*a, **k):
            self.t[0] += 10 ** 5                            # the preparation runs past the work end
            return real(*a, **k)
        w.shim_argv = slow
        try:
            with self.assertRaises(chain.StopRun) as e:
                self.r.step()
        finally:
            w.shim_argv = real
        self.assertEqual(n, [])                             # no Popen
        self.assertEqual(self.r.analysis.verdict(KEY)["outcome"], "refused")
        self.assertEqual(self.archived(KEY)["state_found"], "intent")
        self.assertEqual(self.r.checks["0"]["tries"][0]["state"], "not launched")
        self.assertEqual(self.r.failures, [])

    def test_a_clock_refusal_after_the_popen_is_a_typed_pause_and_never_no_launch(self):
        from experiments.stg04_3d.driver.tries import LedgerStop
        self.runner_with([["sample"], ["sample"]])
        self.r.step()
        n = self.popens(self.r)
        owner = self.r.analysis.owner

        def hook(point):
            if point == "spawned":
                raise LedgerStop("the run's clock was refused")
        owner.hook = hook
        with self.assertRaises(chain.StopRun):
            self.r.step()
        self.assertEqual(n, [1])
        self.assertEqual(self.r.analysis.verdict(KEY)["outcome"], "paused")   # not "refused"
        rec = json.load(open(os.path.join(self.root, w.RECORD)))
        self.assertEqual(rec["state"], "spawning")         # the record stands for its ownership
        self.assertIsNone(self.led3.interval("a2/" + KEY)["end"])
        for q in w.WorkerOwner(self.root).owners(rec) or []:   # its child, held at its gate, stopped
            os.kill(q, 9)
        end = time.time() + 15
        while w.WorkerOwner(self.root).owners(rec) and time.time() < end:
            time.sleep(0.1)
        self.t[0] += w.STARTUP_S + w.MARGIN_S + 1.0         # and its startup window passed
        again = self.restarted([["sample"]])
        again.step()
        ts = again.checks["0"]["tries"]
        self.assertEqual([(x["state"], x["attempt"]) for x in ts], [("paused", "first"), ("passed", "first")])
        self.accounted(again, ts[0])
        self.assertEqual(again.failures, [])

    def test_a_lost_record_is_never_taken_for_a_gone_worker(self):
        for case in ("after the spawn", "after a decision", "unreadable"):
            with self.subTest(case):
                self.tearDown()
                self.setUp()
                self.runner_with([["sample"], ["sample"], ["sample"]])
                self.r.step()

                def die(point):
                    if (case == "after a decision" and point == "debited") or (case != "after a decision" and point == "ended"):
                        raise s2.SimulatedCrash(f"died ({case})")
                if case == "after a decision":
                    self.r.hook = die
                else:
                    self.r.analysis.owner.hook = die
                with self.assertRaises(s2.SimulatedCrash):
                    self.r.step()
                p = os.path.join(self.root, w.RECORD)
                if case == "unreadable":
                    with open(p, "w") as f:
                        f.write("{")
                else:
                    os.remove(p)
                n = self.launches()
                again = self.proc_runner(FakeEnzo([["sample"]]), self.processor())
                self.analysis(again)
                with self.assertRaises((chain.StopRun, ValueError)):
                    again.load(self.read())
                    again.step()
                self.assertIsNone(self.led3.interval("a2/" + KEY)["end"])   # nothing settled
                self.assertIsNone(self.archived(KEY))                       # nothing archived
                self.assertEqual(self.launches(), n)                        # nothing launched
                self.assertEqual(again.processed, [] if again.processed is not None else [])

    def test_an_orphan_log_or_a_changed_interval_refuses_before_any_archive(self):
        for case in ("orphan log key", "orphan close", "changed interval"):
            with self.subTest(case):
                self.tearDown()
                self.setUp()
                self.runner_with([["sample"], ["sample"], ["sample"]])
                self.r.step()

                def die(point):
                    if point == "debited":
                        raise s2.SimulatedCrash("died with the record open, after a part")
                self.r.hook = die
                with self.assertRaises(s2.SimulatedCrash):
                    self.r.step()
                lp = os.path.join(self.root, "try-debits.json")
                log = json.load(open(lp))
                if case == "orphan log key":
                    log["tries"]["process-0-7-first"] = []
                elif case == "orphan close":
                    log["closed"]["process-0-8-first"] = "process-0-8-first"
                if case == "changed interval":
                    led = json.load(open(self.ledger_path))
                    led["intervals"]["a2/" + KEY]["deadline"] += 1
                    with open(self.ledger_path, "w") as f:
                        json.dump(led, f)
                else:
                    with open(lp, "w") as f:
                        json.dump(log, f)
                again = self.proc_runner(FakeEnzo([["sample"]]), self.processor())
                self.analysis(again)
                with self.assertRaises(chain.StopRun):
                    again.load(self.read())
                self.assertTrue(os.path.exists(os.path.join(self.root, w.RECORD)))   # not archived
                self.assertIsNone(self.archived(KEY))
                if case != "changed interval":
                    self.assertIsNone(self.led3.interval("a2/" + KEY)["end"])

    def test_no_worker_is_started_under_an_anchor_that_is_not_the_ledgers(self):
        self.runner_with([["sample"], ["sample"]])
        self.r.step()
        n = self.popens(self.r)
        real, calls = self.r.named.anchor, []

        def anchor():
            calls.append(1)
            a = real()
            return a if len(calls) == 1 else dict(a, boot="after-a-reboot")
        self.r.named.anchor = anchor
        with self.assertRaises(chain.StopRun):
            self.r.step()
        self.assertEqual(n, [])
        t = self.r.checks["0"]["tries"][0]
        self.assertEqual(t["state"], "paused")
        self.assertFalse(self.r.analysis.begun(KEY))
        self.accounted(self.r, t)

    def _cut_at_debited(self, steps=1):
        """A runner cut with a worker's record open, its decision pending and a first part logged."""
        self.runner_with([["sample"], ["sample"], ["sample"], ["sample"]])
        for _ in range(steps):
            self.r.step()

        def die(point):
            if point == "debited":
                raise s2.SimulatedCrash("died with the record open, after a part")
        self.r.hook = die
        with self.assertRaises(s2.SimulatedCrash):
            self.r.step()
        return [x for c in self.r.checks.values() for x in c["tries"] if x["state"] == "started"][0]

    def _refused_on_reload(self, key):
        """A fresh runner refuses the journal at load; the open record, its archive, the ledger and
        what was published are all as the cut left them."""
        rp = os.path.join(self.root, w.RECORD)
        before = open(rp).read()
        n, led = self.launches(), open(self.ledger_path).read()
        again = self.proc_runner(FakeEnzo([["sample"]]), self.processor())
        self.analysis(again)
        touched, real = [], again.analysis.owner.reconcile
        again.analysis.owner.reconcile = lambda *a, **k: touched.append(1) or real(*a, **k)
        with self.assertRaises(chain.StopRun):
            again.load(self.read())
        self.assertEqual(touched, [])                                # refused before any recovery
        self.assertEqual(open(rp).read(), before)                  # the record unchanged
        self.assertIsNone(self.archived(key))                        # nothing archived
        self.assertIsNone(self.led3.interval("a2/" + key)["end"])     # nothing settled
        self.assertEqual(open(self.ledger_path).read(), led)
        self.assertEqual(self.launches(), n)                         # nothing launched

    def test_a_premature_close_over_a_live_worker_stops_before_any_effect(self):
        t = self._cut_at_debited()
        self.assertIn("pending", t)
        lp = os.path.join(self.root, "try-debits.json")
        log = json.load(open(lp))
        log["closed"][KEY] = log["tries"][KEY][-1]["key"]            # contiguous, inside the interval
        with open(lp, "w") as f:
            json.dump(log, f)
        self._refused_on_reload(KEY)

    def test_a_settled_worker_interval_needs_its_close_in_the_log(self):
        for case in ("key absent", "log absent"):
            with self.subTest(case):
                self.tearDown()
                self.setUp()
                t = self._cut_at_debited(steps=2)                    # the second worker open
                self.assertNotEqual(t["key"], KEY)
                self.assertIsNotNone(self.led3.interval("a2/" + KEY)["end"])
                lp = os.path.join(self.root, "try-debits.json")
                if case == "log absent":
                    os.remove(lp)
                else:
                    log = json.load(open(lp))
                    log["tries"].pop(KEY)
                    log["closed"].pop(KEY)
                    with open(lp, "w") as f:
                        json.dump(log, f)
                self._refused_on_reload(t["key"])

    def test_the_genuine_transient_after_the_archive_still_settles(self):
        self.runner_with([["sample"], ["sample"], ["sample"]])
        self.r.step()
        intents = []

        def die(point):
            if point == "intent-written":
                intents.append(1)
                if len(intents) == 2:
                    raise s2.SimulatedCrash("died after the closing part, before the settle")
        self.r.hook = die
        with self.assertRaises(s2.SimulatedCrash):
            self.r.step()
        self.assertFalse(os.path.exists(os.path.join(self.root, w.RECORD)))
        self.assertEqual(self.archived(KEY)["state"], "settled")
        self.assertIsNone(self.led3.interval("a2/" + KEY)["end"])
        until = self.r.worker_debits(KEY)[-1]["until"]
        again = self.restarted([["sample"]])
        again.step()
        self.assertEqual(self.led3.interval("a2/" + KEY)["end"], until)

    def test_the_final_admission_after_the_spawning_record_refuses_with_no_process(self):
        for past in ("work cutoff", "absolute deadline"):
            with self.subTest(past):
                self.tearDown()
                self.setUp()
                self.runner_with([["sample"], ["sample"]])
                self.r.step()
                n = self.popens(self.r)
                owner, an = self.r.analysis.owner, self.r.analysis

                def hook(point):
                    if point == "spawning-written":
                        rec = owner.record()
                        end = rec["deadline"] - an.reserve_s(rec["deadline"] - rec["started"])
                        to = (end + rec["deadline"]) / 2 if past == "work cutoff" else rec["deadline"] + 1.0
                        self.assertLess(end + 0.0, to)
                        self.t[0] += to - owner.clock()
                owner.hook = hook
                with self.assertRaises(chain.StopRun):
                    self.r.step()
                self.assertEqual(n, [])                            # no Popen
                self.assertEqual(self.r.analysis.verdict(KEY)["outcome"], "paused")
                rec = json.load(open(os.path.join(self.root, w.RECORD)))
                self.assertEqual(rec["state"], "spawning")         # kept for reconciliation
                self.assertEqual(self.r.failures, [])              # no miss
                self.t[0] += w.STARTUP_S + w.MARGIN_S + 1.0
                again = self.restarted([["sample"]])
                again.step()
                ts = again.checks["0"]["tries"]
                self.assertEqual([(x["state"], x["attempt"]) for x in ts], [("paused", "first"), ("passed", "first")])
                self.accounted(again, ts[0])
                self.assertEqual(again.failures, [])
                self.assertFalse(os.path.exists(os.path.join(self.root, w.RECORD)))

    def test_the_admissions_own_time_is_checked_against_the_work_cutoff(self):
        self.runner_with([["sample"], ["sample"]])
        self.r.step()
        n = self.popens(self.r)
        owner, an, real, calls = self.r.analysis.owner, self.r.analysis, self.r.named.admit, []

        def admit(name):
            got = real(name)                                   # the real admission, written
            if name == KEY:
                calls.append(1)
                if len(calls) == 2:                            # the one after the spawning record
                    rec = owner.record()
                    end = rec["deadline"] - an.reserve_s(rec["deadline"] - rec["started"])
                    self.t[0] += (end + rec["deadline"]) / 2 - owner.clock()   # into the reserve
            return got
        self.r.named.admit = admit
        with self.assertRaises(chain.StopRun):
            self.r.step()
        self.assertEqual(len(calls), 2)
        self.assertEqual(n, [])                                # no Popen
        self.assertEqual(self.r.analysis.verdict(KEY)["outcome"], "paused")
        self.assertEqual(json.load(open(os.path.join(self.root, w.RECORD)))["state"], "spawning")
        self.assertEqual(self.r.failures, [])
        self.t[0] += w.STARTUP_S + w.MARGIN_S + 1.0
        again = self.restarted([["sample"]])
        again.step()
        ts = again.checks["0"]["tries"]
        self.assertEqual([(x["state"], x["attempt"]) for x in ts], [("paused", "first"), ("passed", "first")])
        self.accounted(again, ts[0])
        self.assertEqual(again.failures, [])

    def test_the_owners_last_reading_is_checked_against_the_work_cutoff(self):
        self.runner_with([["sample"], ["sample"]])
        self.r.step()
        n = self.popens(self.r)
        owner, an, real, peeks, admits = self.r.analysis.owner, self.r.analysis, self.r.named.peek, [], []
        real_admit = self.r.named.admit

        def admit(name):
            admits.append(name)
            return real_admit(name)

        def peek():                                          # only the owner's last reading
            peeks.append(1)
            rec = owner.record()
            end = rec["deadline"] - an.reserve_s(rec["deadline"] - rec["started"])
            self.t[0] += (end + rec["deadline"]) / 2 - owner.clock()   # into the reserve
            return real()
        self.r.named.admit, self.r.named.peek = admit, peek
        with self.assertRaises(chain.StopRun):
            self.r.step()
        self.assertEqual((admits.count(KEY), peeks), (2, [1]))      # both admissions passed first
        self.assertEqual(n, [])                                # no Popen
        self.assertEqual(self.r.analysis.verdict(KEY)["outcome"], "paused")
        self.assertEqual(json.load(open(os.path.join(self.root, w.RECORD)))["state"], "spawning")
        self.assertEqual(self.r.failures, [])
        self.t[0] += w.STARTUP_S + w.MARGIN_S + 1.0
        again = self.restarted([["sample"]])
        again.step()
        ts = again.checks["0"]["tries"]
        self.assertEqual([(x["state"], x["attempt"]) for x in ts], [("paused", "first"), ("passed", "first")])
        self.accounted(again, ts[0])
        self.assertEqual(again.failures, [])

    def test_the_ledgers_peek_writes_nothing(self):
        self.runner_with([["sample"], ["sample"]])
        self.r.step()
        before = open(self.ledger_path).read()
        t = self.r.named.peek()
        self.assertGreaterEqual(t, self.r.named.last_accepted())
        self.assertEqual(open(self.ledger_path).read(), before)

    def _cut_at(self, r, point):
        def die(p):
            if p == point:
                raise s2.SimulatedCrash(f"died at {point}")
        r.hook = die
        with self.assertRaises(s2.SimulatedCrash):
            r.step()

    def test_a_close_on_a_pre_release_part_is_refused_before_the_settle(self):
        for repeats in (0, 2):
            with self.subTest(repeats=repeats):
                self.tearDown()
                self.setUp()
                self.runner_with([["sample"], ["sample"], ["sample"]])
                self.r.step()
                r = self.r
                for _ in range(repeats):                      # each replay adds a pre-release part
                    self._cut_at(r, "debited")
                    r = self.restarted([["sample"]])
                self._cut_at(r, "released")
                self.assertEqual(self.archived(KEY)["state"], "settled")
                lp = os.path.join(self.root, "try-debits.json")
                log = json.load(open(lp))
                self.assertEqual(len(log["tries"][KEY]), repeats + 1)
                log["closed"][KEY] = log["tries"][KEY][-1]["key"]   # an early endpoint, before cleanup
                with open(lp, "w") as f:
                    json.dump(log, f)
                arch = json.dumps(self.archived(KEY), sort_keys=True)
                with self.assertRaises(chain.StopRun):
                    again = self.restarted([["sample"]])
                    again.step()
                self.assertIsNone(self.led3.interval("a2/" + KEY)["end"])   # nothing settled
                self.assertEqual(json.dumps(self.archived(KEY), sort_keys=True), arch)

    def test_an_untouched_cut_after_the_release_charges_the_cleanup(self):
        self.runner_with([["sample"], ["sample"], ["sample"]])
        self.r.step()
        owner, real_close, closed = self.r.analysis.owner, self.r.analysis.owner.close, []

        def slow_close():
            self.t[0] += 30.0                                  # the archive and cleanup
            closed.append(self.led3.now())
            return real_close()
        owner.close = slow_close
        self._cut_at(self.r, "released")
        before = self.r.worker_debits(KEY)[-1]["until"]
        self.assertLess(before, closed[0])                     # the pre-release part ends before it
        again = self.restarted([["sample"]])
        again.step()
        t = again.checks["0"]["tries"][0]
        ds = self.accounted(again, t)
        self.assertGreaterEqual(ds[-1]["until"], closed[0])    # the cleanup inside the interval
        self.assertTrue(ds[-1].get("final"))
        self.assertEqual(self.led3.interval("a2/" + KEY)["end"], ds[-1]["until"])   # settled once

    def test_the_worker_and_a_chunk_overlapping_are_counted_once(self):
        from experiments.stg04_3d.driver import ledger as lg
        owner = "T2:" + "e" * 32
        before = self.led3.used_s()
        self.led3.begin("a2/process-9-1-first", owner, 100.0)
        self.skew[0] += 10.0
        self.led3.begin("s2/try-99", owner, 100.0)          # beside it, as the overlap will run
        self.skew[0] += 10.0
        a = self.led3.settle("a2/process-9-1-first", owner)[0]
        self.skew[0] += 10.0
        b = self.led3.settle("s2/try-99", owner)[0]
        used = self.led3.used_s() - before
        self.assertAlmostEqual(used, lg.union_s([(a["start"], a["end"]), (b["start"], b["end"])]), places=6)
        self.assertLess(used, (a["end"] - a["start"]) + (b["end"] - b["start"]) - 5.0)

class LedgerChecks(unittest.TestCase):
    """Dots, Dec 27 05:46 UTC, item 3: the run's ledger checked whole, its total included."""

    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.path = os.path.join(self.d, "ledger.json")
        led = R.Ledger(self.path, 1.0, identity="T2")
        led.charge(10.0)
        led.charge(5.0, "a")
        led.charge(7.0, "b")

    def edit(self, change, allow_nan=False):
        st = json.load(open(self.path))
        change(st)
        with open(self.path, "w") as f:
            json.dump(st, f, allow_nan=allow_nan)

    def test_a_whole_ledger_reloads(self):
        led = R.Ledger(self.path, 1.0, identity="T2")
        self.assertEqual((led.used_s, led.charged("a"), led.charged("c")), (22.0, 5.0, None))
        self.assertEqual(led.remaining_s(), 3600.0 - 22.0)

    def test_an_altered_aggregate_or_key_is_refused(self):
        cases = {"lower total": lambda st: st.update(used_s=12.0),
                 "infinite total": lambda st: st.update(used_s=float("inf")),
                 "duplicate key": lambda st: st["keys"].append("a"),
                 "amount missing": lambda st: st["amounts"].pop("b"),
                 "amount negative": lambda st: st["amounts"].update(b=-7.0),
                 "unkeyed lower": lambda st: st.update(unkeyed_s=0.0),
                 "another identity": lambda st: st.update(identity="T3"),
                 "no version": lambda st: st.pop("version")}
        for why, change in cases.items():
            with self.subTest(why):
                self.setUp()
                self.edit(change, allow_nan=True)
                with self.assertRaises(ValueError):
                    R.Ledger(self.path, 1.0, identity="T2")

    def test_a_ledger_altered_under_a_running_process_is_refused_before_any_budget(self):
        led = R.Ledger(self.path, 1.0, identity="T2")
        self.edit(lambda st: (st["amounts"].update(a=1.0), st.update(used_s=18.0)))   # self-consistent
        with self.assertRaises(ValueError):
            led.remaining_s()
        with self.assertRaises(ValueError):
            led.charge(1.0, "c")

    def test_a_charge_must_be_a_finite_non_negative_number(self):
        led = R.Ledger(self.path, 1.0, identity="T2")
        for s in (float("nan"), float("inf"), -1.0, True):
            with self.assertRaises(ValueError):
                led.charge(s, "c")
        self.assertIsNone(led.charged("c"))

    def test_an_older_ledger_is_carried_over_explicitly(self):
        with open(self.path, "w") as f:
            json.dump({"budget_s": 3600.0, "used_s": 100.0, "keys": ["x", "y"]}, f)
        led = R.Ledger(self.path, 1.0, identity="T2")
        self.assertEqual((led.used_s, led.unkeyed_s, led.legacy_keys), (100.0, 100.0, ["x", "y"]))
        self.assertTrue(math.isnan(led.charged("x")))
        self.assertFalse(led.charge(3.0, "x"))             # already taken, once
        led.charge(3.0, "z")
        back = R.Ledger(self.path, 1.0, identity="T2")
        self.assertEqual((back.used_s, back.charged("z")), (103.0, 3.0))

    def test_a_death_before_the_rename_leaves_the_last_durable_ledger(self):
        led = R.Ledger(self.path, 1.0, identity="T2")
        real = os.replace

        def die(a, b):
            raise OSError("died before the rename")
        os.replace = die
        try:
            with self.assertRaises(OSError):
                led.charge(4.0, "c")
        finally:
            os.replace = real
        back = R.Ledger(self.path, 1.0, identity="T2")      # the half-written one is not read
        self.assertEqual((back.used_s, back.charged("c")), (22.0, None))
        back.charge(4.0, "c")
        self.assertEqual(R.Ledger(self.path, 1.0, identity="T2").used_s, 26.0)


del Processing, Worker

if __name__ == "__main__":
    import unittest
    unittest.main()

"""Overlap step 2b-1: the gated analysis worker program and the segment-2 runner using it in place
of the in-process analysis (driver/analysis_worker.py), with Dots' review of Dec 27 04:13 UTC: the
absolute fence at every transition, a durable parent verdict, one charge per try in a durable
ledger, exact binding, typed outcomes, and the leader waited for last. Real worker subprocesses;
synthetic Enzo dumps and synthetic passes, labelled as such."""
import json
import os
import subprocess
import sys
import time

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

    def tearDown(self):
        try:
            rec = json.load(open(os.path.join(self.root, w.RECORD)))
            for q in w.WorkerOwner(self.root).owners(rec) or []:
                os.kill(q, 9)
        except (OSError, ValueError, KeyError):
            pass
        super().tearDown()
        undo_subreaper()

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
        r.charge = led.charge
        r.remaining_s = led.remaining_s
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
        elif where == "verdict":
            self.r.analysis.hook = die
        elif where == "publish":
            def publish(*a, **k):
                self.tick()
                raise dead
            self.r.processor.publish = publish
        elif where == "process-charged":
            self.r.hook = die
        with self.assertRaises(s2.SimulatedCrash):
            self.r.step()
        died_used = self.ledger().used_s
        again = self.restarted([["sample"]])
        again.step()
        return again, died_used

    def test_every_cut_charges_each_interval_of_the_try_once_and_loses_none(self):
        for where in ("ended", "verdict", "publish", "process-charged", "archived", "removed"):
            with self.subTest(where):
                self.tearDown()
                self.setUp()
                again, died_used = self.cut(where)
                t = again.checks["0"]["tries"][0]
                self.assertEqual(t["state"], "passed")
                ds = t["debits"]
                keys = self.ledger().keys
                for d in ds:
                    self.assertEqual(keys.count(d["key"]), 1)              # each interval once
                self.assertAlmostEqual(sum(d["s"] for d in ds), ds[-1]["until"] - t["t0"])   # contiguous
                self.assertEqual(ds[0]["key"], KEY)
                if where in ("process-charged", "archived", "removed"):    # after the try's own debit
                    self.assertEqual([d["key"] for d in ds], [KEY, KEY + "/recovery-1"])
                    self.assertGreater(ds[1]["s"], 0)                      # the recovery is charged too
                else:
                    self.assertEqual([d["key"] for d in ds], [KEY])
                    self.assertGreater(ds[0]["s"], self.archived(KEY)["charge_s"])   # the whole try
                self.assertEqual(self.archived(KEY)["state"], "settled")
                self.assertFalse(os.path.exists(os.path.join(self.root, w.RECORD)))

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
                if point == "process-charged" and crossed:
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


del Processing, Worker

if __name__ == "__main__":
    import unittest
    unittest.main()

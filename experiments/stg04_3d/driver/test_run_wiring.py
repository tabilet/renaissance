"""The run's lock, manifest, segment binding and launch environment in the real builders
(overlap step 2b-2 part 2 W1; Dots, Dec 27 10:57 UTC)."""
import json
import os
import shutil
import tempfile
import time
import unittest

from experiments.stg04_3d.driver import chain, enzo_chunk as ec, enzo_output as eo, launch_env as le
from experiments.stg04_3d.driver import run as R, run_id
from experiments.stg04_3d.driver import test_run_and_verify as tv


class T3Order(unittest.TestCase):
    def setUp(self):
        self.top = tempfile.mkdtemp()
        self.out = os.path.join(self.top, "t3")
        self.ics = os.path.join(self.top, "ics")
        os.makedirs(self.ics)
        with open(os.path.join(self.ics, "GridDensity"), "w") as f:
            f.write("x")
        self.calls = []
        self.text = R.enzo_text_for("T3", "fletcher32", gas_state={"T": 400.0, "x_e": 2e-4, "x_h2": 5e-7})
        self.ph = eo.Phases(300.0, 30.0, 10.0, 60.0, 120.0)

    def tearDown(self):
        R.close_admitted()
        shutil.rmtree(self.top)

    def build(self, **kw):
        def crash(argv, cwd, timeout=None, on_start=None):
            self.calls.append(cwd)
            return 1
        crash = kw.pop("execute", crash)
        args = dict(measure=lambda p: 1000.0, clock=lambda: 100.0, ic_dir=self.ics, h5py=tv.FAKE_H5PY,
                    write_check="fletcher32", free_bytes=lambda p: 10 ** 12, binary_sha256="e" * 64,
                    memory_plan=tv.t3_memory(), fixture=True)
        args.update(kw)
        out = args.pop("out", self.out)
        text = args.pop("text", self.text)
        binary = args.pop("binary", "/enzo")
        return R.build_runner("T3", out, binary, args.pop("ranks", 8), self.ph, tv.T3.SIZES, 3, crash,
                              text, **args)

    def test_the_lock_and_manifest_come_first_and_the_lock_is_held(self):
        runner, ctx = self.build()
        m = json.load(open(os.path.join(self.out, run_id.MANIFEST)))
        self.assertEqual((m["plan"]["role"], m["plan"]["budget_s"]), ("T3", 2 * 3600.0))
        self.assertEqual(m["plan"]["initial_source"]["ics"]["GridDensity"], ec.sha256(os.path.join(self.ics, "GridDensity")))
        self.assertEqual(ctx["run"].nonce, m["nonce"])
        with self.assertRaises(ValueError):                 # a second controller, while this one lives
            self.build()
        lk = None
        with self.assertRaises(run_id.RunIdError):          # in another process too: the lock
            lk = run_id.RunLock(self.out)
        R.close_run(ctx)
        runner, ctx = self.build()                           # the next controller binds the same run
        self.assertEqual(ctx["run"].nonce, m["nonce"])
        R.close_run(ctx)

    def test_a_refused_admission_makes_nothing(self):
        os.makedirs(self.out)
        open(os.path.join(self.out, "stray"), "w").close()   # a record with no manifest
        with self.assertRaises(run_id.RunIdError):
            self.build()
        self.assertEqual(os.listdir(self.out), ["stray"])     # no lock, no ledger, no segment1

    def test_a_changed_plan_is_refused_before_any_launch(self):
        runner, ctx = self.build()
        R.close_run(ctx)
        for kw in ({"ranks": 4, "memory_plan": tv.t3_memory(ranks=4, running=[2 ** 30] * 4,
                                                              largest_grid_particles=[1000] * 4,
                                                              largest_grid_cells=[1000] * 4)},
                   {"text": self.text + "# changed\n"}, {"binary_sha256": "f" * 64,
                                                          "memory_plan": tv.t3_memory(binary_sha256="f" * 64)}):
            with self.subTest(list(kw)):
                with self.assertRaises((run_id.RunIdError, ValueError)) as e:
                    self.build(**kw)
                self.assertNotIsInstance(e.exception, chain.StopRun)
        self.assertEqual(self.calls, [])

    def test_production_and_fixture_directories_do_not_cross(self):
        with self.assertRaises(ValueError):
            self.build(fixture=False)                       # a production run lives under ROOT
        with self.assertRaises(ValueError):
            self.build(out=os.path.join(R.ROOT, "t3"))      # a fixture never opens a production directory
        self.assertFalse(os.path.exists(self.out))

    def test_a_substituted_manifest_stops_every_guarded_effect(self):
        runner, ctx = self.build()
        p = os.path.join(self.out, run_id.MANIFEST)
        body = open(p).read()
        os.rename(p, p + ".old")
        with open(p, "w") as f:                              # the same content, another file
            f.write(body)
        with self.assertRaises(chain.StopRun):
            ctx["run"].check()
        with self.assertRaises(chain.StopRun):
            runner.write()                                   # nothing launched under it
        self.assertEqual(self.calls, [])
        R.close_run(ctx)

    def test_the_production_builders_refuse_before_any_effect_while_closed(self):
        self.assertFalse(R.PRODUCTION_OPEN)
        existed = os.path.exists(R.ROOT)
        with self.assertRaises(ValueError) as e:
            self.build(fixture=False, out=os.path.join(R.ROOT, "t3"), launcher="/usr/bin/env")
        self.assertIn("closed", str(e.exception))
        self.assertEqual(os.path.exists(R.ROOT), existed)    # the production host is not touched
        self.assertEqual(self.calls, [])

    def test_one_admitted_run_per_process_and_its_own_environment(self):
        runner, ctx = self.build()
        other = os.path.join(self.top, "other")
        with self.assertRaises(ValueError):
            self.build(out=other)                            # a second run in this process
        self.assertFalse(os.path.exists(other))
        self.assertEqual(le._BOUND, ctx["run"].manifest["plan"]["environment"])
        self.assertTrue(le._BOUND["HOME"].startswith(os.path.realpath(self.out)))
        R.close_run(ctx)
        self.assertEqual(le._BOUND, {})                      # closed: nothing bound
        runner, ctx = self.build(out=other)
        self.assertTrue(le._BOUND["HOME"].startswith(os.path.realpath(other)))

    def test_a_changed_executable_or_code_stops_the_launch(self):
        runner, ctx = self.build()
        plan = ctx["run"].manifest["plan"]
        real = ec.sha256
        for path in (plan["interpreter"]["path"], plan["launcher"]["path"],
                     os.path.join(R.PKG, "driver/analysis_worker.py")):
            with self.subTest(path):
                ec.sha256 = lambda p, _x=path: "0" * 64 if p == _x else real(p)
                try:
                    with self.assertRaises(chain.StopRun):
                        ctx["run"].launch_check()
                finally:
                    ec.sha256 = real
        ctx["run"].launch_check()                            # unchanged: it passes

    def test_a_changed_initial_condition_is_refused_on_the_next_admission(self):
        runner, ctx = self.build()
        R.close_run(ctx)
        with open(os.path.join(self.ics, "GridDensity"), "w") as f:
            f.write("y")
        with self.assertRaises(run_id.RunIdError):
            self.build()

    def test_a_changed_initial_condition_after_admission_stops_before_any_launch(self):
        for name, spoil in (("added", lambda: open(os.path.join(self.ics, "Extra"), "w").close()),
                            ("replaced", lambda: open(os.path.join(self.ics, "GridDensity"), "w").write("y"))):
            with self.subTest(name):
                R.close_admitted()
                shutil.rmtree(self.top)
                self.setUp()
                runner, ctx = self.build()
                spoil()
                with self.assertRaises(chain.StopRun) as e:
                    runner.write()
                self.assertNotIsInstance(e.exception, chain.Failure)
                self.assertIn("initial condition", str(e.exception))
                self.assertEqual(self.calls, [])                 # nothing launched
                staged = [os.path.join(dp, f) for dp, _, fs in os.walk(self.out) for f in fs if f == "GridDensity"]
                self.assertEqual(staged, [])                     # and nothing left staged
                R.close_run(ctx)

    def test_a_removed_or_half_staged_initial_condition_set_is_a_run_stop(self):
        with open(os.path.join(self.ics, "ParticlePositions"), "w") as f:
            f.write("p")
        real_link = os.link
        for name in ("directory removed", "a link fails half way", "unreadable"):
            with self.subTest(name):
                R.close_admitted()
                shutil.rmtree(self.top)
                self.setUp()
                with open(os.path.join(self.ics, "ParticlePositions"), "w") as f:
                    f.write("p")
                runner, ctx = self.build()
                made = []
                if name == "directory removed":
                    shutil.rmtree(self.ics)
                elif name == "a link fails half way":
                    def link(a, b):
                        if made:
                            raise OSError(5, "I/O error")
                        real_link(a, b)
                        made.append(b)
                    os.link = link
                else:                                            # the directory cannot be listed
                    real_listdir = os.listdir
                    os.listdir = lambda p=".": (_ for _ in ()).throw(PermissionError(13, "denied", p)) \
                        if os.path.realpath(p) == os.path.realpath(self.ics) else real_listdir(p)
                try:
                    with self.assertRaises(chain.StopRun) as e:
                        runner.write()
                finally:
                    os.link = real_link
                    if name == "unreadable":
                        os.listdir = real_listdir
                self.assertNotIsInstance(e.exception, chain.Failure)
                self.assertIn("initial conditions", str(e.exception))
                self.assertEqual(self.calls, [])                 # nothing launched
                self.assertFalse(any(os.path.exists(q) for q in made))   # no half-staged link left
                R.close_run(ctx)

    def test_a_link_among_the_starting_files_removes_what_was_staged(self):
        # after admission GridDensity stays and a later name becomes a link: the names still match
        with open(os.path.join(self.ics, "ZLater"), "w") as f:
            f.write("z")
        runner, ctx = self.build()
        os.remove(os.path.join(self.ics, "ZLater"))
        os.symlink(os.path.join(self.ics, "GridDensity"), os.path.join(self.ics, "ZLater"))
        with self.assertRaises(chain.StopRun) as e:
            runner.write()
        self.assertIn("is a link", str(e.exception))
        self.assertEqual(self.calls, [])
        staged = [os.path.join(dp, f) for dp, _, fs in os.walk(self.out) for f in fs if f == "GridDensity"]
        self.assertEqual(staged, [])                         # the earlier link is removed
        R.close_run(ctx)

    def test_the_build_is_bound_and_launched_by_its_real_path(self):
        real = os.path.join(self.top, "enzo.exe")
        with open(real, "w") as f:
            f.write("build")
        os.symlink(real, os.path.join(self.top, "enzo-link"))
        cwd = os.getcwd()
        os.chdir(self.top)
        try:
            h = ec.sha256(real)
            runner, ctx = self.build(binary_sha256=h, binary="enzo-link",
                                     memory_plan=tv.t3_memory(binary_sha256=h))
        finally:
            os.chdir(cwd)
        self.assertEqual(ctx["run"].binary, os.path.realpath(real))
        R.close_run(ctx)

    def test_the_time_spent_hashing_comes_out_of_the_launch_timeout(self):
        runner, ctx = self.build()
        got = []
        real = ec.sha256

        def slow(p, *a, **k):
            time.sleep(0.02)
            return real(p, *a, **k)
        ec.sha256 = slow
        try:
            g = ctx["run"].guard(lambda *a, timeout=None, **k: got.append(timeout), launch=True)
            g(timeout=100.0)
            self.assertLess(got[0], 100.0 - 0.02)
            with self.assertRaises(chain.Failure):              # nothing left: no launch at all
                g(timeout=0.01)
            self.assertEqual(len(got), 1)
        finally:
            ec.sha256 = real
        R.close_run(ctx)


class T3Ledger(T3Order):
    """The T3 builder on the version-3 ledger (overlap step 2b-2 part 2 W2a)."""
    for _n in [n for n in dir(T3Order) if n.startswith("test_")]:
        locals()[_n] = None
    del _n

    def test_each_try_is_one_journaled_interval_of_the_runs_ledger(self):
        from experiments.stg04_3d.driver import ledger as lg
        runner, ctx = self.build()
        with self.assertRaises(chain.Failure):              # the fixture's launch exits 1
            runner.write()
        led = ctx["ledger"]
        iv = led.interval("s1/try-0")
        self.assertEqual(iv["owner"], f"T3:{ctx['run'].nonce}")
        self.assertIsNotNone(iv["end"])                     # settled once, the failure included
        j = json.load(open(os.path.join(self.out, "segment1", ec.JOURNAL)))
        self.assertEqual(j["tries"], {"next": 1, "open": None})
        rec = json.load(open(os.path.join(self.out, "segment1", "attempt-001", "attempt.json")))
        self.assertEqual(rec["try"], "s1/try-0")            # the attempt names its try
        self.assertEqual(led.st["run"], {"nonce": ctx["run"].nonce, "role": "T3"})
        self.assertEqual(led.budget_s, 2 * 3600.0)          # the manifest's budget
        self.assertEqual(len(self.calls), 1)
        R.close_run(ctx)
        again = lg.Ledger(os.path.join(self.out, R.LEDGER), 2 * 3600.0,
                          run={"nonce": ctx["run"].nonce, "role": "T3"})   # its lock went with the run
        again.close()

    def test_an_earlier_ledger_stops_before_any_effect_and_releases_the_run(self):
        runner, ctx = self.build()
        R.close_run(ctx)
        p = os.path.join(self.out, R.LEDGER)
        with open(p, "w") as f:                              # a version-2 ledger in its place
            json.dump({"version": 2, "budget_h": 2.0, "identity": "T3", "keys": {}, "unkeyed_s": 0.0,
                       "legacy_keys": []}, f)
        before = sorted(os.listdir(self.out))
        with self.assertRaises(chain.StopRun) as e:
            self.build()
        self.assertIn("ledger", str(e.exception))
        self.assertEqual(sorted(os.listdir(self.out)), before)   # nothing made
        self.assertEqual(R._ADMITTED, [])                        # and the run released
        run_id.RunLock(self.out).close()

    def test_a_builder_failure_after_the_ledger_releases_its_lock(self):
        real = ec.Segment1Enzo

        def broken(*a, **k):
            raise RuntimeError("the adapter could not be made")
        ec.Segment1Enzo = broken
        try:
            with self.assertRaises(RuntimeError):
                self.build()
        finally:
            ec.Segment1Enzo = real
        runner, ctx = self.build()                               # the ledger's lock is free again
        R.close_run(ctx)

    def _cut(self, own):
        """A controller that reserved and began try 0 (and, with own, journaled its launch
        intent), then died before any record; the run is closed and rebuilt."""
        runner, ctx = self.build()
        t = ctx["tries"]
        t.reserve()
        t.begin(3600.0)
        if own:
            t.own()
        R.close_run(ctx)
        return self.build()

    def test_a_cut_before_any_record_settles_the_try_as_never_launched(self):
        runner, ctx = self._cut(own=False)
        with self.assertRaises(chain.Failure):               # try 1 launches (the fixture exits 1)
            runner.write()
        led = ctx["ledger"]
        self.assertIsNotNone(led.interval("s1/try-0")["end"])
        self.assertIsNotNone(led.interval("s1/try-1"))
        self.assertEqual(len(self.calls), 1)
        R.close_run(ctx)

    def test_an_owned_try_whose_record_is_gone_pauses_and_launches_nothing(self):
        runner, ctx = self._cut(own=True)
        with self.assertRaises(chain.StopRun) as e:
            runner.write()
        self.assertNotIsInstance(e.exception, chain.Failure)
        self.assertIn("whether it launched is unknown", str(e.exception))
        self.assertIsNone(ctx["ledger"].interval("s1/try-0")["end"])   # never settled as unlaunched
        self.assertEqual(self.calls, [])
        R.close_run(ctx)

    def test_a_journal_behind_the_ledger_pauses_and_launches_nothing(self):
        runner, ctx = self.build()
        t = ctx["tries"]
        t.reserve()
        t.begin(3600.0)
        j = os.path.join(self.out, "segment1", ec.JOURNAL)
        R.close_run(ctx)
        for name in ("removed", "rolled back"):
            with self.subTest(name):
                if name == "removed":
                    os.remove(j)
                else:
                    st = json.load(open(j)) if os.path.exists(j) else None
                    with open(j, "w") as f:
                        json.dump({"resume": None, "lineage": [], "held": [], "evidence": [], "pending": [],
                                   "rescan": False, "final": None, "interrupted": [], "seals": {},
                                   "tries": {"next": 0, "open": None}}, f)
                runner, ctx = self.build()
                with self.assertRaises(chain.StopRun) as e:
                    runner.write()
                self.assertIn("journal", str(e.exception))
                self.assertEqual(self.calls, [])
                self.assertIsNone(ctx["ledger"].interval("s1/try-0")["end"])   # the old interval not reused
                self.assertIsNone(ctx["ledger"].interval("s1/try-1"))
                R.close_run(ctx)

    def test_a_clock_or_identity_refusal_during_a_launch_is_a_pause_with_nothing_settled(self):
        from experiments.stg04_3d.driver import ledger as lg
        for name in ("the ledger's clock", "the run's identity"):
            with self.subTest(name):
                R.close_admitted()
                shutil.rmtree(self.top)
                self.setUp()
                box = {}

                def execute(argv, cwd, timeout=None, on_start=None):
                    self.calls.append(cwd)
                    if name == "the ledger's clock":
                        real = box["led"].now
                        box["restore"] = lambda: setattr(box["led"], "now", real)
                        box["led"].now = lambda: (_ for _ in ()).throw(lg.LedgerError("clock refused"))
                    else:
                        p = os.path.join(self.out, run_id.MANIFEST)
                        body = open(p).read()
                        os.rename(p, p + ".old")
                        with open(p, "w") as f:
                            f.write(body)                   # the same content, another file
                    return 0
                runner, ctx = self.build(execute=execute)
                box["led"] = ctx["ledger"]
                with self.assertRaises(chain.StopRun) as e:
                    runner.write()
                self.assertNotIsInstance(e.exception, chain.Failure)
                self.assertEqual(len(self.calls), 1)        # no scientific retry, no second launch
                box.get("restore", lambda: None)()
                self.assertIsNone(ctx["ledger"].st["intervals"]["s1/try-0"]["end"])   # nothing settled
                R.close_run(ctx)

    def test_hashing_that_uses_up_the_try_launches_nothing(self):
        t = [100.0]
        runner, ctx = self.build(clock=lambda: t[0])
        real = ec.sha256

        def slow(p, *a, **k):
            if p == ctx["run"].manifest["plan"]["launcher"]["path"]:
                t[0] += 3 * 3600.0                          # past the try's 2 h bound
            return real(p, *a, **k)
        ec.sha256 = slow
        try:
            with self.assertRaises(chain.StopRun) as e:
                runner.write()
        finally:
            ec.sha256 = real
        self.assertNotIsInstance(e.exception, chain.Failure)
        self.assertEqual(self.calls, [])                    # admitted after hashing: no launch
        R.close_run(ctx)

    def test_an_owned_tries_record_lost_or_changed_before_settlement_pauses(self):
        # Dots, 20:35 UTC, item 1: after the launch, before the settle, the record is removed or
        # names another try; the owned try is not settled and its interval stays open
        for name in ("removed", "another try"):
            with self.subTest(name):
                R.close_admitted()
                shutil.rmtree(self.top)
                self.setUp()
                runner, ctx = self.build()
                a, real = ctx["adapter"], runner.current_attempt

                def current():
                    p = a._inflight_path()
                    o = runner.tries.state["open"]
                    if o and o["state"] == "owned" and os.path.exists(p):   # after the launch
                        if name == "removed":
                            os.remove(p)
                        else:
                            a._inflight(**{"try": "s1/try-9"})
                        runner.current_attempt = real
                    return real()
                runner.current_attempt = current
                with self.assertRaises(chain.Failure) as e:      # the launch's failure, and the pause
                    runner.write()
                self.assertIn("try" if name == "removed" else "could not be closed", str(e.exception))
                self.assertIsNone(ctx["ledger"].interval("s1/try-0")["end"])
                self.assertEqual(len(self.calls), 1)
                R.close_run(ctx)

    def test_a_manifest_replaced_during_the_proof_leaves_the_try_open(self):
        runner, ctx = self.build()
        real = runner.prove_gone

        def proof(key):
            p = os.path.join(self.out, run_id.MANIFEST)
            body = open(p).read()
            os.rename(p, p + ".old")
            with open(p, "w") as f:
                f.write(body)
            return real.__wrapped__(key) if hasattr(real, "__wrapped__") else ctx["adapter"].proved_gone(key)
        runner.prove_gone = proof
        with self.assertRaises(chain.StopRun) as e:
            runner.write()
        self.assertNotIsInstance(e.exception, chain.Failure)
        self.assertIsNone(ctx["ledger"].st["intervals"]["s1/try-0"]["end"])   # no debit
        self.assertTrue(os.path.exists(ctx["adapter"]._inflight_path()))      # no close
        R.close_run(ctx)

    def test_a_journaled_try_of_another_prefix_is_refused_on_load(self):
        runner, ctx = self.build()
        R.close_run(ctx)
        j = os.path.join(self.out, "segment1", ec.JOURNAL)
        with open(j, "w") as f:
            json.dump({"resume": None, "lineage": [], "held": [], "evidence": [], "pending": [],
                       "rescan": False, "final": None, "interrupted": [], "seals": {},
                       "tries": {"next": 1, "open": {"key": "s2/try-0", "state": "owned",
                                                     "start": 100.0, "deadline": 200.0}}}, f)
        with self.assertRaises(chain.StopRun):
            self.build()
        self.assertEqual(self.calls, [])

    def test_a_production_run_takes_no_other_clock(self):
        class FakeRun:
            out, nonce, manifest = self.top, "c" * 32, {"plan": {"budget_s": 10.0}}
        with self.assertRaises(ValueError):
            R.run_ledger(FakeRun, "T3", lambda: 5.0, fixture=False)


class Segment2Ledger(tv.AnalysisWiring):
    """Segment 2's chunks and in-process analysis tries on the version-3 ledger (W2b-1)."""
    for _n in [n for n in dir(tv.AnalysisWiring) if n.startswith("test_")]:
        locals()[_n] = None
    del _n

    def keys(self, led, prefix):
        return sorted(k for k in led.intervals() if k.startswith(prefix + "/"))

    def test_each_chunk_is_one_journaled_try_named_by_its_attempt(self):
        runner, ctx = self.build()
        self.assertEqual(runner.step(), 1)
        led = ctx["ledger"]
        iv = led.interval("s2/try-0")
        self.assertEqual(iv["owner"], f"T2:{ctx['run'].nonce}")
        self.assertIsNotNone(iv["end"])
        j = json.load(open(os.path.join(self.out, "segment2.json")))
        self.assertEqual(j["tries"], {"next": 1, "open": None})
        att = sorted(d for d in os.listdir(self.root) if d.startswith("attempt-"))[-1]   # the chunk's
        self.assertEqual(json.load(open(os.path.join(self.root, att, "attempt.json")))["try"], "s2/try-0")

    def test_an_earlier_ledger_is_refused_before_any_effect(self):
        runner, ctx = self.build()
        self.end_runs()
        with open(os.path.join(self.out, R.LEDGER), "w") as f:
            json.dump({"version": 2, "budget_h": 36.0, "identity": "T2", "keys": {}, "unkeyed_s": 0.0,
                       "legacy_keys": []}, f)
        with self.assertRaises(chain.StopRun):
            self.build()
        self.assertEqual(self.launches, [])
        self.assertEqual(R._ADMITTED, [])

    def test_an_owned_chunk_whose_record_is_lost_before_its_settle_pauses(self):
        runner, ctx = self.build()
        real = runner._settle_chunk

        def settle(a, err):
            p = a._inflight_path()
            if os.path.exists(p):
                os.remove(p)                           # after the launch and its checks, before the settle
            return real(a, err)
        runner._settle_chunk = settle
        with self.assertRaises(chain.StopRun) as e:
            runner.step()
        self.assertIn("no in-flight record", str(e.exception))
        self.assertIsNone(ctx["ledger"].interval("s2/try-0")["end"])     # left open
        self.assertEqual(len(self.launches), 1)

    def test_a_preflight_refusal_settles_its_try_with_no_launch(self):
        runner, ctx = self.build()
        runner.gate = lambda: (_ for _ in ()).throw(chain.StopRun("no space"))
        with self.assertRaises(chain.StopRun):
            runner.step()
        self.assertIsNotNone(ctx["ledger"].interval("s2/try-0")["end"])
        self.assertEqual(self.launches, [])

    def test_the_worker_is_refused_on_the_v3_ledger_until_it_is_wired(self):
        runner, ctx = self.build()
        runner.analysis = object()
        with self.assertRaises(chain.StopRun) as e:
            runner.step()
        self.assertIn("W2b-2", str(e.exception))
        self.assertEqual(self.launches, [])

    def test_each_in_process_analysis_try_is_one_interval_from_its_journaled_start(self):
        runner, ctx = self.build(analysis=self.analysis())
        runner.retention = lambda k, kind: (False, "held for this fixture")
        R.run_segment2(runner)
        led = ctx["ledger"]
        ts = [t for c in runner.checks.values() for t in c["tries"]]
        self.assertEqual(self.keys(led, "a2"), sorted("a2/" + t["key"] for t in ts))
        for t in ts:
            iv = led.interval("a2/" + t["key"])
            self.assertEqual((iv["start"], t["ledger"]), (t["t0"], "begun"))
            self.assertIsNotNone(iv["end"])

    def test_a_cut_inside_an_analysis_try_settles_it_once_on_reload(self):
        from experiments.stg04_3d.driver import segment2 as s2
        for cut in ("after begin", "before begin"):
            with self.subTest(cut):
                self.tearDown()
                self.setUp()
                runner, ctx = self.build(analysis=self.analysis())
                runner.retention = lambda k, kind: (False, "held for this fixture")
                fired = []
                if cut == "after begin":
                    def hook(point):
                        if point == "process-started" and not fired:
                            fired.append(1)
                            raise s2.SimulatedCrash("the controller dies inside the try")
                    runner.hook = hook
                else:
                    real = runner.named.begin

                    def begin(name, cap_s):
                        if not fired:
                            fired.append(1)
                            raise s2.SimulatedCrash("the controller dies before the interval begins")
                        return real(name, cap_s)
                    runner.named.begin = begin
                with self.assertRaises(s2.SimulatedCrash):
                    R.run_segment2(runner)
                j = json.load(open(os.path.join(self.out, "segment2.json")))
                (t,) = [t for c in j["checks"].values() for t in c["tries"]]
                self.assertEqual((t["state"], t["ledger"]), ("started", "begun" if cut == "after begin" else "reserved"))
                again, ctx2 = self.build(analysis=self.analysis())
                again.retention = runner.retention
                R.run_segment2(again)
                led = ctx2["ledger"]
                if cut == "after begin":
                    iv = led.interval("a2/" + t["key"])
                    self.assertEqual(iv["start"], t["t0"])          # its own start, settled once
                    self.assertIsNotNone(iv["end"])
                ts = [x for c in again.checks.values() for x in c["tries"]]
                self.assertTrue(all(led.interval("a2/" + x["key"])["end"] is not None for x in ts))
                self.assertEqual(self.keys(led, "a2"), sorted("a2/" + x["key"] for x in ts))

    def test_an_analysis_interval_the_journal_does_not_hold_is_refused(self):
        runner, ctx = self.build(analysis=self.analysis())
        ctx["ledger"].begin("a2/process-9-9-first", f"T2:{ctx['run'].nonce}", 10.0)
        self.end_runs()
        with self.assertRaises(chain.StopRun):
            self.build(analysis=self.analysis())

    # -- W2b-1 revise (Dots, Dec 30 21:43 UTC) ------------------------------------------------
    def journal(self):
        return os.path.join(self.out, "segment2.json")

    def edit(self, fn):
        with open(self.journal()) as f:
            j = json.load(f)
        fn(j)
        with open(self.journal(), "w") as f:
            json.dump(j, f)

    def burn(self, led, leave=0.0):
        """Use up the run's real ledger budget down to `leave`, in settled intervals of their own."""
        from experiments.stg04_3d.driver import ledger as lg
        n = 0
        while led.remaining_s() > leave + 1e-6:
            cap = min(led.remaining_s() - leave, lg.DAY_S)
            led.begin(f"burn/{n}", "burner", cap)
            self.now[0] += cap
            led.settle(f"burn/{n}", "burner")
            n += 1

    def analysed(self):
        runner, ctx = self.build(analysis=self.analysis())
        runner.retention = lambda k, kind: (False, "held for this fixture")
        return runner, ctx

    def test_an_exhausted_budget_starts_no_analysis_try(self):
        from experiments.stg04_3d.driver import segment2 as s2
        runner, ctx = self.analysed()
        real = runner.named.left

        def left():
            self.burn(ctx["ledger"])                     # the real ledger, used up before the try
            return real()
        runner.named.left = left
        with self.assertRaises(s2.AnalysisBudget):
            R.run_segment2(runner)
        j = json.load(open(self.journal()))
        self.assertEqual([t for c in j["checks"].values() for t in c["tries"]], [])   # nothing journaled
        self.assertEqual((self.red.calls, j["failures"], j["processed"]), (0, [], []))
        self.assertEqual(self.keys(ctx["ledger"], "a2"), [])

    def test_an_analysis_past_its_deadline_is_a_pause_with_nothing_accepted(self):
        from experiments.stg04_3d.driver import segment2 as s2
        runner, ctx = self.analysed()
        inner, fired = runner.processor._obj, []
        real = inner.make

        def make(*a, **k):
            if not fired:
                fired.append(1)
                self.now[0] += runner.interval_s + 10.0   # the analysis clock passes its deadline
            return real(*a, **k)
        inner.make = make
        with self.assertRaises(s2.AnalysisBudget):
            R.run_segment2(runner)
        j = json.load(open(self.journal()))
        (t,) = [t for c in j["checks"].values() for t in c["tries"]]
        self.assertEqual((t["key"], t["state"]), ("process-0-1-first", "paused"))
        self.assertGreaterEqual(t["evidence"]["seen"], t["deadline"])
        self.assertEqual((j["processed"], j["failures"], j["released"]), ([], [], []))
        self.assertNotIn("save0000.json", os.listdir(os.path.join(self.out, "records", "reducer")))
        iv = ctx["ledger"].interval("a2/process-0-1-first")
        self.assertEqual((iv["start"], iv["deadline"]), (t["t0"], t["deadline"]))
        self.assertIsNotNone(iv["end"])
        again, ctx2 = self.analysed()                    # with time: a fresh try, still the "first"
        R.run_segment2(again)
        ts = again.checks["0"]["tries"]
        self.assertEqual([(x["key"], x["state"]) for x in ts],
                         [("process-0-1-first", "paused"), ("process-0-2-first", "passed")])
        self.assertEqual(again.failures, [])

    def test_a_cut_before_publication_past_the_deadline_is_not_published(self):
        from experiments.stg04_3d.driver import segment2 as s2
        runner, ctx = self.analysed()
        inner = runner.processor._obj

        def publish(*a, **k):
            raise s2.SimulatedCrash("the controller dies after the candidates, before publication")
        inner.publish = publish
        with self.assertRaises(s2.SimulatedCrash):
            R.run_segment2(runner)
        self.now[0] += runner.interval_s + 10.0           # the restart comes after the try's deadline
        again, ctx2 = self.analysed()
        R.run_segment2(again)
        ts = again.checks["0"]["tries"]
        self.assertEqual([x["state"] for x in ts], ["paused", "passed"])
        self.assertEqual([x["attempt"] for x in ts], ["first", "first"])
        self.assertEqual(again.failures, [])

    def test_no_journal_over_this_runs_ledger_is_refused(self):
        runner, ctx = self.analysed()
        R.run_segment2(runner)
        self.end_runs()
        for how in ("deleted", "rolled back"):
            with self.subTest(how):
                saved = open(self.journal()).read()
                if how == "deleted":
                    os.remove(self.journal())
                else:
                    self.edit(lambda j: (j["checks"].clear(), j.update(tries={"next": 0, "open": None})))
                with self.assertRaises(chain.StopRun):
                    self.build(analysis=self.analysis())
                self.assertEqual(R._ADMITTED, [])
                with open(self.journal(), "w") as f:
                    f.write(saved)

    def test_the_journals_analysis_tries_are_audited_against_the_ledger(self):
        runner, ctx = self.analysed()
        R.run_segment2(runner)
        self.end_runs()
        saved = open(self.journal()).read()
        cases = {
            "twice": lambda j: j["checks"]["0"]["tries"].append(dict(j["checks"]["0"]["tries"][0])),
            "has no interval": lambda j: j["checks"]["0"]["tries"][0].update(key="process-0-7-first"),
            "start or deadline": lambda j: j["checks"]["0"]["tries"][0].update(t0=j["checks"]["0"]["tries"][0]["t0"] + 1),
            "start or deadline ": lambda j: j["checks"]["0"]["tries"][0].update(
                deadline=j["checks"]["0"]["tries"][0]["deadline"] - 1),
            "not one of its own": lambda j: j["checks"]["0"]["tries"][0].update(key="process-1-1-first"),
            "ledger phase": lambda j: j["checks"]["0"]["tries"][0].pop("ledger"),
            "journal does not": lambda j: j["checks"]["0"].update(tries=[]),
        }
        for why, fn in cases.items():
            with self.subTest(why):
                self.edit(fn)
                with self.assertRaises(chain.StopRun) as e:
                    self.build(analysis=self.analysis())
                self.assertIn(why.strip(), str(e.exception))
                with open(self.journal(), "w") as f:
                    f.write(saved)
        self.build(analysis=self.analysis())             # the journal as written still loads

    def test_a_new_analysis_try_never_begins_over_an_interval_already_there(self):
        runner, ctx = self.analysed()
        led, owner = ctx["ledger"], f"T2:{ctx['run'].nonce}"

        def hook(point):
            if point == "process-reserved":
                led.begin("a2/process-0-1-first", owner, 5.0)
                led.settle("a2/process-0-1-first", owner)
        runner.hook = hook
        with self.assertRaises(chain.StopRun) as e:
            R.run_segment2(runner)
        self.assertIn("already holds", str(e.exception))
        self.assertEqual(self.red.calls, 0)

    def test_a_failed_analysis_journal_write_is_a_ledger_stop(self):
        from experiments.stg04_3d.driver.tries import LedgerStop
        runner, ctx = self.analysed()
        real = runner.journal

        def journal(state):
            if any(t.get("ledger") == "reserved" for c in state["checks"].values() for t in c["tries"]):
                raise OSError("the volume is read-only")
            return real(state)
        runner.journal = journal
        with self.assertRaises(LedgerStop):
            R.run_segment2(runner)
        self.assertEqual((self.red.calls, self.keys(ctx["ledger"], "a2")), (0, []))

    def test_a_refused_reload_debits_nothing_over_an_inconsistent_analysis_try(self):
        from experiments.stg04_3d.driver import segment2 as s2
        runner, ctx = self.analysed()

        def hook(point):
            if point == "process-started":
                raise s2.SimulatedCrash("the controller dies inside the try")
        runner.hook = hook
        with self.assertRaises(s2.SimulatedCrash):
            R.run_segment2(runner)
        self.end_runs()

        def damage(j):
            j["checks"]["0"]["tries"][0]["t0"] += 1                 # not the ledger's start
            j["resume"]["digest"] = "0" * 64                         # and the reload is refused
        self.edit(damage)
        with self.assertRaises(chain.StopRun) as e:
            self.build(analysis=self.analysis())
        self.assertIn("start or deadline", str(e.exception))
        from experiments.stg04_3d.driver import ledger as lg
        led = lg.Ledger(os.path.join(self.out, R.LEDGER), ctx["run"].manifest["plan"]["budget_s"],
                        run={"nonce": ctx["run"].nonce, "role": "T2"}, wall=lambda: self.now[0],
                        boottime=lambda: self.now[0], boot_id=lambda: "fixture-boot")
        self.assertIsNone(led.intervals()["a2/process-0-1-first"]["end"])   # not debited
        led.close()

    # -- the chunk's record authenticated before any disposition -------------------------------
    def test_a_refusal_at_the_launch_boundary_is_no_scientific_miss_on_reopen(self):
        from experiments.stg04_3d.driver.tries import LedgerStop
        for how in ("clock refused", "hashing used up the try"):
            with self.subTest(how):
                self.tearDown()
                self.setUp()
                runner, ctx = self.build()
                if how == "clock refused":
                    real, n = runner.tries.admit, []

                    def admit():
                        n.append(1)
                        if len(n) == 2:                  # the launch boundary's admission
                            raise LedgerStop("the run's clock was refused")
                        return real()
                    runner.tries.admit = admit
                else:
                    run_, real = ctx["run"], ctx["run"].launch_check

                    def launch_check():
                        self.now[0] += runner.interval_s + 10.0
                        return real()
                    run_.launch_check = launch_check
                with self.assertRaises(chain.StopRun):
                    runner.step()
                self.assertEqual(self.launches, [])
                rec = json.load(open(runner.adapter_for(1)._inflight_path()))
                self.assertTrue(rec["prelaunch"])
                self.assertIsNone(rec["pid"])
                again, ctx2 = self.build()
                self.assertEqual(again.step(), 1)
                self.assertEqual((again.failures, len(self.launches)), ([], 1))
                led = ctx2["ledger"]
                self.assertEqual([led.interval(k)["end"] is not None for k in self.keys(led, "s2")], [True, True])

    def test_a_record_naming_another_try_records_no_failure_and_launches_nothing(self):
        from experiments.stg04_3d.driver.tries import LedgerStop
        runner, ctx = self.build()
        real, n = runner.tries.admit, []

        def admit():
            n.append(1)
            if len(n) == 2:
                raise LedgerStop("the run's clock was refused")
            return real()
        runner.tries.admit = admit
        with self.assertRaises(chain.StopRun):
            runner.step()
        p = runner.adapter_for(1)._inflight_path()
        rec = json.load(open(p))
        rec["try"] = "s2/try-5"
        rec.pop("prelaunch")
        for marked in (True, False):
            with self.subTest(marked=marked):
                r = dict(rec)
                if not marked:                           # no mark: the try key is what refuses it
                    r.pop("controller_pause", None)
                json.dump(r, open(p, "w"))
                again, ctx2 = self.build()
                with self.assertRaises(chain.StopRun) as e:
                    again.step()
                self.assertIn("not its own" if marked else "s2/try-5", str(e.exception))
                self.assertEqual((again.failures, self.launches), ([], []))
                self.assertEqual(json.load(open(self.journal()))["failures"], [])

    def test_a_completed_chunk_whose_record_does_not_close_is_no_completed_step(self):
        runner, ctx = self.build()
        made = runner.adapter_for

        def adapter_for(i):
            a = made(i)
            a.close_attempt = lambda: False
            return a
        runner.adapter_for = adapter_for
        with self.assertRaises(chain.StopRun) as e:
            runner.step()
        self.assertIn("could not be closed", str(e.exception))

    # -- W2b-1 second revise (Dots, Dec 30 22:11 UTC) -----------------------------------------
    def crash_in_publish(self, runner, after_commit=False):
        from experiments.stg04_3d.driver import segment2 as s2
        inner = runner.processor._obj
        real = inner.publish

        def publish(*a, **k):
            if after_commit:
                real(*a, **k)                            # the pair committed, then the cut
            raise s2.SimulatedCrash("the controller dies in publication")
        inner.publish = publish
        with self.assertRaises(s2.SimulatedCrash):
            R.run_segment2(runner)

    def test_a_recovery_inside_the_bound_publishes_under_the_open_interval(self):
        runner, ctx = self.analysed()
        self.crash_in_publish(runner)
        again, ctx2 = self.analysed()
        inner, seen = again.processor._obj, []
        real = inner.publish

        def publish(*a, **k):
            self.now[0] += 5.0                           # publication takes time, inside the interval
            seen.append(self.now[0])
            return real(*a, **k)
        inner.publish = publish
        R.run_segment2(again)
        t = again.checks["0"]["tries"][0]
        self.assertEqual((len(again.checks["0"]["tries"]), t["state"]), (1, "passed"))
        iv = ctx2["ledger"].interval("a2/process-0-1-first")
        self.assertGreaterEqual(iv["end"], seen[0])      # settled after the publication, not before
        self.assertEqual(self.red.calls, 2)              # saves 1 and 2 only: save 0 was not made again

    def test_a_pair_committed_before_a_cut_past_the_deadline_is_not_accepted(self):
        runner, ctx = self.analysed()
        self.crash_in_publish(runner, after_commit=True)
        self.now[0] += runner.interval_s + 10.0
        again, ctx2 = self.analysed()
        R.run_segment2(again)
        ts = again.checks["0"]["tries"]
        self.assertEqual([(x["state"], x["attempt"]) for x in ts], [("paused", "first"), ("passed", "first")])
        self.assertEqual(again.processed[0], json.load(open(self.journal()))["processed"][0])
        ev = os.listdir(os.path.join(self.out, "records", "reducer", "evidence"))
        self.assertIn("save0000.process-0-1-first.json", ev)   # retained as evidence, not accepted
        self.assertEqual(again.failures, [])

    def test_a_settled_interval_with_candidates_publishes_nothing(self):
        runner, ctx = self.analysed()
        self.crash_in_publish(runner)
        ctx["ledger"].settle("a2/process-0-1-first", f"T2:{ctx['run'].nonce}")   # settled, undecided
        again, ctx2 = self.analysed()
        inner, keys = again.processor._obj, []
        real = inner.publish

        def publish(i, path, seal, prev, attempt, **k):
            keys.append(attempt)
            return real(i, path, seal, prev, attempt, **k)
        inner.publish = publish
        R.run_segment2(again)
        self.assertNotIn("process-0-1-first", keys)
        self.assertEqual([x["state"] for x in again.checks["0"]["tries"]], ["paused", "passed"])
        self.assertEqual(again.failures, [])

    def test_a_cut_after_the_settle_finishes_the_decided_pass_without_new_work(self):
        from experiments.stg04_3d.driver import segment2 as s2
        runner, ctx = self.analysed()
        fired = []

        def hook(point):
            if point == "process-charged" and not fired:
                fired.append(1)
                raise s2.SimulatedCrash("the controller dies between the settle and the outcome")
        runner.hook = hook
        with self.assertRaises(s2.SimulatedCrash):
            R.run_segment2(runner)
        (t,) = json.load(open(self.journal()))["checks"]["0"]["tries"]
        self.assertEqual((t["state"], t["pending"]["state"]), ("started", "passed"))
        self.assertLess(t["pending"]["at"], t["deadline"])
        self.assertIsNotNone(ctx["ledger"].interval("a2/" + t["key"])["end"])
        again, ctx2 = self.analysed()
        R.run_segment2(again)
        self.assertEqual([x["state"] for x in again.checks["0"]["tries"]], ["passed"])
        self.assertEqual(self.red.calls, 2)              # nothing made again for save 0

    def test_a_cut_while_an_overrun_pair_is_set_aside_keeps_the_pause(self):
        from experiments.stg04_3d.driver import segment2 as s2
        runner, ctx = self.analysed()
        inner = runner.processor._obj
        real_pub, real_aside, fired = inner.publish, inner.set_aside, []

        def publish(*a, **k):
            out = real_pub(*a, **k)
            self.now[0] += runner.interval_s + 10.0      # accepted only after the deadline
            return out

        def set_aside(i, tag):
            real_aside(i, tag)
            if not fired:
                fired.append(1)
                raise s2.SimulatedCrash("the controller dies after setting the pair aside")
        inner.publish, inner.set_aside = publish, set_aside
        with self.assertRaises(s2.SimulatedCrash):
            R.run_segment2(runner)
        (t,) = json.load(open(self.journal()))["checks"]["0"]["tries"]
        self.assertEqual(t["pending"]["state"], "paused")
        again, ctx2 = self.analysed()
        R.run_segment2(again)
        self.assertEqual([x["state"] for x in again.checks["0"]["tries"]], ["paused", "passed"])
        self.assertEqual(again.failures, [])

    def test_a_typed_refusal_after_a_launch_is_no_scientific_miss_on_reopen(self):
        from experiments.stg04_3d.driver.tries import LedgerStop
        for how in ("clock refused in verification", "identity refused"):
            with self.subTest(how):
                self.tearDown()
                self.setUp()
                p = os.path.join(self.out, run_id.MANIFEST)
                ex = self.ex
                if how == "identity refused":
                    def swapped(argv, cwd, timeout=None, on_start=None):
                        out = ex(argv, cwd, timeout, on_start)
                        if "restart-check" not in cwd and not os.path.exists(p + ".old"):
                            body = open(p).read()
                            os.rename(p, p + ".old")
                            with open(p, "w") as f:
                                f.write(body)
                        return out
                    self.ex = swapped
                runner, ctx = self.build()
                if how == "clock refused in verification":
                    real, n = runner.verify, []

                    def verify(path):
                        n.append(1)
                        if len(n) == 1:
                            raise LedgerStop("the run's clock was refused")
                        return real(path)
                    runner.verify = verify
                with self.assertRaises(chain.StopRun):
                    runner.step()
                self.assertEqual(len(self.launches), 1)
                rec = json.load(open(runner.adapter_for(1)._inflight_path()))
                self.assertTrue(rec["controller_pause"])
                self.assertIsNotNone(ctx["ledger"].intervals())
                if how == "identity refused":                    # authority restored before the reopen
                    os.remove(p)
                    os.rename(p + ".old", p)
                    self.ex = ex
                again, ctx2 = self.build()
                self.assertEqual(again.step(), 1)
                self.assertEqual((again.failures, len(self.launches)), ([], 2))
                led = ctx2["ledger"]
                self.assertEqual([led.interval(k)["end"] is not None for k in self.keys(led, "s2")], [True, True])

    # -- W2b-1 third revise (Dots, Dec 30 22:40 UTC) ------------------------------------------
    def refuse_verification(self, runner, before=None):
        from experiments.stg04_3d.driver.tries import LedgerStop
        real, n = runner.verify, []

        def verify(path):
            n.append(1)
            if len(n) == 1:
                if before:
                    before()
                raise LedgerStop("the run's clock was refused")
            return real(path)
        runner.verify = verify

    def test_a_pause_mark_is_refused_on_a_record_that_is_not_its_attempts(self):
        runner, ctx = self.build()
        p = runner.adapter_for(1)._inflight_path()

        def retag():
            rec = json.load(open(p))
            rec["try"] = "s2/try-9"
            json.dump(rec, open(p, "w"))
        self.refuse_verification(runner, retag)
        with self.assertRaises(chain.StopRun) as e:
            runner.step()
        self.assertIn("not this adapter's attempt", str(e.exception))
        rec = json.load(open(p))
        self.assertNotIn("controller_pause", rec)                  # the record left as it was
        self.assertEqual(rec["try"], "s2/try-9")
        again, ctx2 = self.build()
        with self.assertRaises(chain.StopRun):
            again.step()
        self.assertEqual((again.failures, len(self.launches)), ([], 1))

    def test_a_containment_pause_after_a_launch_is_no_miss_once_its_owners_are_gone(self):
        ex = self.ex

        def unproved(argv, cwd, timeout=None, on_start=None):
            out = ex(argv, cwd, timeout, on_start)
            if "restart-check" not in cwd:
                raise chain.CleanupIncomplete("the chunk could not be proved gone")
            return out
        self.ex = unproved
        runner, ctx = self.build()
        with self.assertRaises(chain.CleanupIncomplete):
            runner.step()
        rec = json.load(open(runner.adapter_for(1)._inflight_path()))
        self.assertEqual(rec["state"], "unsettled")
        self.assertEqual(rec["controller_pause"]["try"], "s2/try-0")
        self.ex = ex                                     # its processes later proved gone
        again, ctx2 = self.build()
        self.assertEqual(again.step(), 1)
        self.assertEqual((again.failures, len(self.launches)), ([], 2))

    def test_a_refused_close_of_a_paused_unpromoted_attempt_counts_no_miss(self):
        runner, ctx = self.build()
        self.refuse_verification(runner)
        with self.assertRaises(chain.StopRun):
            runner.step()
        again, ctx2 = self.build()
        made = again.adapter_for

        def adapter_for(i):
            a = made(i)
            a.close_attempt = lambda: False
            return a
        again.adapter_for = adapter_for
        with self.assertRaises(chain.StopRun) as e:
            again.step()
        self.assertIn("could not be closed", str(e.exception))
        third, ctx3 = self.build()
        self.assertEqual(third.step(), 1)
        self.assertEqual((third.failures, len(self.launches)), ([], 2))
        self.assertEqual(json.load(open(self.journal()))["failures"], [])

    def cut_after_settle(self, runner, when=lambda: True):
        from experiments.stg04_3d.driver import segment2 as s2
        fired = []
        prev = runner.hook

        def hook(point):
            if prev:
                prev(point)
            if point == "process-charged" and not fired and when():
                fired.append(1)
                raise s2.SimulatedCrash("the controller dies between the settle and the outcome")
        runner.hook = hook
        with self.assertRaises(s2.SimulatedCrash):
            R.run_segment2(runner)

    def test_a_malformed_or_out_of_interval_decision_accepts_nothing(self):
        runner, ctx = self.analysed()
        self.cut_after_settle(runner)
        (t,) = json.load(open(self.journal()))["checks"]["0"]["tries"]
        end = ctx["ledger"].interval("a2/" + t["key"])["end"]
        self.end_runs()
        saved = open(self.journal()).read()

        def at(v):
            return lambda q: q.update(at=v)
        cases = {"-inf": at(float("-inf")), "before its start": at(t["t0"] - 1.0),
                 "after its end": at(end + 1.0), "a boolean": at(True),
                 "no pair": lambda q: q.update(entry=None), "an extra field": lambda q: q.update(by="x"),
                 "a pause with no evidence": lambda q: (q.clear(), q.update(state="paused", why="w")),
                 "an unknown outcome": lambda q: q.update(state="adopted")}
        for name, fn in cases.items():
            with self.subTest(name):
                self.edit(lambda j: fn(j["checks"]["0"]["tries"][0]["pending"]))
                with self.assertRaises(chain.StopRun) as e:
                    self.build(analysis=self.analysis())
                self.assertIn("decision is not well formed", str(e.exception))
                self.assertEqual(self.red.calls, 0)
                with open(self.journal(), "w") as f:
                    f.write(saved)
        again, _ = self.analysed()                       # the decision as written is finished
        R.run_segment2(again)
        self.assertEqual([x["state"] for x in again.checks["0"]["tries"]], ["passed"])

    def test_a_detected_source_change_survives_a_cut_after_the_settle(self):
        from experiments.stg04_3d.driver import segment2 as s2
        runner, ctx = self.analysed()
        dump = os.path.join(self.root, self.src)
        body, mode = open(dump).read(), os.stat(dump).st_mode & 0o7777

        def hook(point):
            if point == "process-reserved" and "0" in runner.checks:
                os.chmod(dump, 0o644)
                with open(dump, "a") as f:
                    f.write("\n")                       # the sealed dump changes under the try
        runner.hook = hook
        self.cut_after_settle(runner)
        (t,) = json.load(open(self.journal()))["checks"]["0"]["tries"]
        self.assertEqual(t["pending"]["state"], "source changed")
        with open(dump, "w") as f:
            f.write(body)                                # its bytes restored before the reopen
        os.chmod(dump, mode)
        again, ctx2 = self.analysed()
        with self.assertRaises(s2.Terminal):
            R.run_segment2(again)
        self.assertEqual(again.checks["0"]["tries"][0]["state"], "source changed")
        self.assertEqual(len(again.checks["0"]["tries"]), 1)

    def test_a_detected_predecessor_change_survives_a_cut_after_the_settle(self):
        runner, ctx = self.analysed()
        rec = os.path.join(self.out, "records", "reducer", "save0000.json")
        kept, mode = [], []

        def hook(point):
            if point == "process-reserved" and "1" in runner.checks and not kept:
                kept.append(open(rec, "rb").read())
                mode.append(os.stat(rec).st_mode & 0o7777)
                os.chmod(rec, 0o644)
                with open(rec, "ab") as f:
                    f.write(b" ")                         # save 0's record no longer authenticates
        runner.hook = hook
        self.cut_after_settle(runner, when=lambda: "1" in runner.checks)
        j = json.load(open(self.journal()))
        self.assertEqual(j["checks"]["1"]["tries"][0]["pending"]["state"], "predecessor changed")
        os.chmod(rec, 0o644)
        with open(rec, "wb") as f:
            f.write(kept[0])                             # restored: only the decision says replay
        os.chmod(rec, mode[0])
        again, ctx2 = self.analysed()
        R.run_segment2(again)
        self.assertEqual([x["state"] for x in again.checks["1"]["tries"]], ["predecessor changed", "passed"])
        self.assertEqual(len(again.checks["0"]["tries"]), 2)       # save 0 replayed, as decided
        self.assertEqual(again.failures, [])

    # -- W2b-1 fourth revise (Dots, Dec 30 23:05 UTC) -----------------------------------------
    def tamper_predecessor(self, runner, crash_at):
        """Save 0's record changed while save 1 is analysed, a cut at `crash_at`; returns a
        function that restores the record's bytes and mode."""
        from experiments.stg04_3d.driver import segment2 as s2
        rec = os.path.join(self.out, "records", "reducer", "save0000.json")
        kept = []

        def hook(point):
            if point == "process-reserved" and "1" in runner.checks and not kept:
                kept.append((open(rec, "rb").read(), os.stat(rec).st_mode & 0o7777))
                os.chmod(rec, 0o644)
                with open(rec, "ab") as f:
                    f.write(b" ")
            if point == crash_at and kept and len(kept) == 1:
                kept.append(None)
                raise s2.SimulatedCrash(f"the controller dies at {point}")
        runner.hook = hook
        with self.assertRaises(s2.SimulatedCrash):
            R.run_segment2(runner)

        def restore():
            os.chmod(rec, 0o644)
            with open(rec, "wb") as f:
                f.write(kept[0][0])
            os.chmod(rec, kept[0][1])
        return restore

    def test_a_replay_owed_survives_a_cut_before_the_prefix_drop(self):
        runner, ctx = self.analysed()
        restore = self.tamper_predecessor(runner, "replay-owed")
        j = json.load(open(self.journal()))
        self.assertEqual((j["checks"]["1"]["tries"][0]["state"], j["checks"]["1"].get("replay")),
                         ("predecessor changed", True))
        restore()                                        # the prefix holds again: only the owed replay says not
        again, ctx2 = self.analysed()
        R.run_segment2(again)
        self.assertEqual(len(again.checks["0"]["tries"]), 2)       # save 0 replayed
        self.assertEqual([x["state"] for x in again.checks["1"]["tries"]], ["predecessor changed", "passed"])
        self.assertNotIn("replay", again.checks["1"])
        self.assertEqual(again.failures, [])

    def test_a_replay_owed_on_recovery_survives_a_cut_before_the_prefix_drop(self):
        from experiments.stg04_3d.driver import segment2 as s2
        runner, ctx = self.analysed()
        restore = self.tamper_predecessor(runner, "process-charged")
        restore()
        again, ctx2 = self.analysed()                    # the recovery finishes the decision, then a cut
        fired = []

        def hook(point):
            if point == "replay-owed" and not fired:
                fired.append(1)
                raise s2.SimulatedCrash("the controller dies before the prefix drop")
        again.hook = hook
        with self.assertRaises(s2.SimulatedCrash):
            R.run_segment2(again)
        j = json.load(open(self.journal()))
        self.assertEqual((j["checks"]["1"]["tries"][0]["state"], j["checks"]["1"].get("replay")),
                         ("predecessor changed", True))
        third, _ = self.analysed()
        R.run_segment2(third)
        self.assertEqual(len(third.checks["0"]["tries"]), 2)
        self.assertEqual(third.failures, [])

    def deadline_pause_after_launch(self, runner, crash_at=None, close=None):
        from experiments.stg04_3d.driver import segment2 as s2

        def hook(point):
            if point == "seal":
                self.now[0] += runner.interval_s + 10.0  # the time runs out while the dump is sealed
            if point == crash_at:
                raise s2.SimulatedCrash(f"the controller dies at {point}")
        runner.hook = hook
        if close is not None:
            made = runner.adapter_for

            def adapter_for(i):
                a = made(i)
                close(a)
                return a
            runner.adapter_for = adapter_for

    def test_an_ordinary_pause_after_a_launch_cut_before_its_close_is_no_miss(self):
        from experiments.stg04_3d.driver import segment2 as s2
        runner, ctx = self.build()
        self.deadline_pause_after_launch(runner, crash_at="charged")
        with self.assertRaises(s2.SimulatedCrash):
            runner.step()
        rec = json.load(open(runner.adapter_for(1)._inflight_path()))
        self.assertIn("time ran out", rec["controller_pause"]["why"])
        self.assertIsNotNone(ctx["ledger"].interval("s2/try-0")["end"])    # settled after the mark
        again, ctx2 = self.build()
        self.assertEqual(again.step(), 1)
        self.assertEqual((again.failures, len(self.launches)), ([], 2))

    def test_a_newly_refused_close_of_a_paused_unpromoted_attempt_is_no_miss(self):
        runner, ctx = self.build()

        def refuse(a):
            a.close_attempt = lambda: False
        self.deadline_pause_after_launch(runner, close=refuse)
        with self.assertRaises(chain.StopRun) as e:
            runner.step()
        self.assertIn("could not be closed", str(e.exception))
        rec = json.load(open(runner.adapter_for(1)._inflight_path()))
        self.assertTrue(rec["controller_pause"]["why"])
        again, ctx2 = self.build()
        self.assertEqual(again.step(), 1)
        self.assertEqual((again.failures, len(self.launches)), ([], 2))

    def test_a_pause_whose_record_mark_fails_is_kept_by_the_journal(self):
        from experiments.stg04_3d.driver import segment2 as s2
        runner, ctx = self.build()

        def unwritable(a):
            def note_pause(why, try_key):
                raise OSError("the attempt's directory is read-only")
            a.note_pause = note_pause
        self.deadline_pause_after_launch(runner, crash_at="charged", close=unwritable)
        with self.assertRaises(s2.SimulatedCrash):
            runner.step()
        rec = json.load(open(runner.adapter_for(1)._inflight_path()))
        self.assertNotIn("controller_pause", rec)
        (x,) = json.load(open(self.journal()))["interrupted"]
        self.assertEqual((x["try"], x["attempt"]), ("s2/try-0", rec["attempt"]))
        self.assertIn("time ran out", x["paused"])
        again, ctx2 = self.build()
        self.assertEqual(again.step(), 1)
        self.assertEqual((again.failures, len(self.launches)), ([], 2))

    def test_a_null_mark_and_a_journal_reason_for_another_try_count_as_nothing(self):
        from experiments.stg04_3d.driver import segment2 as s2
        for case in ("null mark", "journal reason for another try", "empty journal reason"):
            with self.subTest(case):
                self.tearDown()
                self.setUp()
                runner, ctx = self.build()

                def unwritable(a):
                    a.note_pause = lambda why, try_key: (_ for _ in ()).throw(OSError("read-only"))
                self.deadline_pause_after_launch(runner, crash_at="charged", close=unwritable)
                with self.assertRaises(s2.SimulatedCrash):
                    runner.step()
                p = runner.adapter_for(1)._inflight_path()
                if case == "null mark":
                    rec = json.load(open(p))
                    rec["controller_pause"] = None
                    json.dump(rec, open(p, "w"))
                else:
                    self.edit(lambda j: j["interrupted"][0].update(
                        **({"try": "s2/try-7"} if case.endswith("another try") else {"paused": " "})))
                again, ctx2 = self.build()
                if case == "null mark":                  # present and malformed: unknown, a refusal
                    with self.assertRaises(chain.StopRun) as e:
                        again.step()
                    self.assertIn("not its own", str(e.exception))
                    self.assertEqual(again.failures, [])
                else:                                    # no disposition for this attempt: a cut
                    again.step()
                    self.assertEqual(len(again.failures), 1)

    def test_an_unmarked_interrupted_launch_still_counts_once(self):
        from experiments.stg04_3d.driver import segment2 as s2
        ex = self.ex

        def dies(argv, cwd, timeout=None, on_start=None):
            out = ex(argv, cwd, timeout, on_start)
            if "restart-check" not in cwd:
                raise s2.SimulatedCrash("the controller dies while the chunk runs")
            return out
        self.ex = dies
        runner, ctx = self.build()
        with self.assertRaises(s2.SimulatedCrash):
            runner.step()
        self.ex = ex
        again, ctx2 = self.build()
        again.step()
        self.assertEqual(len(again.failures), 1)
        third, _ = self.build()
        self.assertEqual(len(third.failures), 1)                      # once, however many reopens


class Segment2Admission(tv.Segment2Wiring):
    def test_a_production_t2_without_its_segment1_manifest_is_refused_and_makes_nothing(self):
        from experiments.stg04_3d.params import generator as g
        before = sorted(os.listdir(self.out))
        with self.assertRaises((run_id.RunIdError, ValueError)):
            self.build(fixture=False, cfg=g.VARIANTS["T2"], ic_digests={"GridDensity": "a" * 64})
        self.assertEqual(sorted(os.listdir(self.out)), before)   # no lock, manifest, ledger or log

    def test_the_segment_binding_is_fixed_and_the_journal_carries_the_nonce(self):
        runner, ctx = self.build()
        b = json.load(open(os.path.join(self.out, "segment2-binding.json")))
        self.assertEqual((b["nonce"], b["record"]["schedule_digest"]), (ctx["run"].nonce, self.sched["digest"]))
        self.assertEqual(runner.identity["run_nonce"], ctx["run"].nonce)
        self.end_runs()
        with self.assertRaises(run_id.RunIdError):           # another transition: the binding refuses
            R.build_segment2("T2", self.out, self.binary, 8, self.sched,
                             {"path": self.src, "digest": "0" * 64, "cycle": 95, "time": "10.0"}, self.ex,
                             write_check="fletcher32", memory_plan=self.plan(), sizes=tv.gates.Sizes(1.0, 1.0),
                             binary_sha256=self.B, measure=lambda p: 1000.0, h5py=tv.FAKE_H5PY, fixture=True,
                             free_bytes=lambda p: 10 ** 12, phases=self.PH, clock=lambda: self.now[0])

    def test_a_journal_of_another_run_is_refused(self):
        runner, ctx = self.build()
        self.end_runs()
        j = os.path.join(self.out, "segment2.json")
        st = json.load(open(j))
        st["identity"]["run_nonce"] = "f" * 32               # the journal of another run's controller
        write, _ = __import__("experiments.stg04_3d.driver.segment2", fromlist=["x"]).journal_file(j)
        write(st)
        with self.assertRaises(ValueError):
            self.build()
        self.assertEqual(self.launches, [])


    def test_a_production_segment2_is_closed_before_any_effect(self):
        from experiments.stg04_3d.params import generator as g
        before = sorted(os.listdir(self.out))
        with self.assertRaises(ValueError) as e:
            self.build(fixture=False, cfg=g.VARIANTS["T2"], ic_digests={"GridDensity": "a" * 64},
                       launcher="/usr/bin/env")
        self.assertEqual(sorted(os.listdir(self.out)), before)

    def test_a_changed_manifest_or_binding_stops_a_step_and_an_attempt_close(self):
        for name in (run_id.MANIFEST, "segment2-binding.json"):
            with self.subTest(name):
                self.end_runs()
                runner, ctx = self.build()
                p = os.path.join(self.out, name)
                body = open(p).read()
                os.rename(p, p + ".old")
                with open(p, "w") as f:                      # identical content, another file
                    f.write(body)
                n = len(self.launches)
                with self.assertRaises(chain.StopRun):
                    runner.step()
                self.assertEqual(len(self.launches), n)
                with self.assertRaises(chain.StopRun):
                    runner.adapter_for(1).close_attempt()
                with self.assertRaises(chain.StopRun):
                    runner.verify(os.path.join(self.root, self.src))   # the reload path's entry
                os.remove(p)
                os.rename(p + ".old", p)

    def test_a_containment_pause_stands_when_its_log_line_cannot_be_written(self):
        def unproved(argv, cwd, timeout=None, on_start=None):
            raise chain.CleanupIncomplete("the chunk could not be proved gone")
        self.ex = unproved
        runner, ctx = self.build()
        log = os.path.join(self.out, "segment2-log.jsonl")
        if os.path.exists(log):
            os.remove(log)
        os.mkdir(log)                                        # the log cannot be written
        with self.assertRaises(chain.CleanupIncomplete):
            runner.step()


class T2bAdmission(tv.T2bWiring):
    def test_t2b_binds_t2s_nonce_and_stages_only_after_its_admission(self):
        runner, ctx = self.t2b()
        m = json.load(open(os.path.join(self.out, "t2b", run_id.MANIFEST)))
        t2 = json.load(open(os.path.join(self.t2out, run_id.MANIFEST)))
        self.assertEqual(m["plan"]["initial_source"]["t2"]["nonce"], t2["nonce"])
        self.assertNotEqual(m["nonce"], t2["nonce"])

    def test_an_unusable_destination_ledger_stages_nothing_and_binds_nothing(self):
        d = os.path.join(self.out, "t2b")
        self.t2b()
        self.end_runs()
        binding = os.path.join(d, "segment2-binding.json")
        for kind in ("version 2", "unreadable"):
            with self.subTest(kind):
                p = os.path.join(d, R.LEDGER)
                if os.path.exists(p):
                    os.remove(p)
                if kind == "version 2":
                    with open(p, "w") as f:
                        json.dump({"version": 2, "budget_h": 36.0, "identity": "T2b", "keys": {},
                                   "unkeyed_s": 0.0, "legacy_keys": []}, f)
                else:
                    with open(p, "w") as f:
                        f.write("{not json")
                staged, real = [], R._stage_t2b
                before = os.stat(binding).st_mtime_ns
                R._stage_t2b = lambda *a, **k: staged.append(1) or real(*a, **k)
                try:
                    with self.assertRaises(chain.StopRun):
                        self.t2b()
                finally:
                    R._stage_t2b = real
                self.assertEqual(staged, [])                       # no save staged
                self.assertEqual(os.stat(binding).st_mtime_ns, before)   # no successor published
                self.assertEqual(R._ADMITTED, [])
                os.remove(p)

    def test_t2b_from_a_run_that_is_not_t2_stages_nothing(self):
        p = os.path.join(self.t2out, run_id.MANIFEST)
        m = json.load(open(p))
        m["plan"]["role"] = "T3"
        m["plan_sha256"] = run_id.digest(m["plan"])
        os.chmod(p, 0o600)
        with open(p, "w") as f:
            json.dump(m, f)
        with self.assertRaises(ValueError):
            self.t2b()
        self.assertFalse(os.path.exists(os.path.join(self.out, "t2b", "segment1")))

    def test_t2s_records_must_be_one_run(self):
        from experiments.stg04_3d.driver import segment2 as s2
        cases = []
        cases.append(("journal nonce", lambda: self.write_t2(run_nonce="f" * 32)))

        def other_schedule():
            p = os.path.join(self.t2out, "segment2-binding.json")
            b = json.load(open(p))
            b["record"]["schedule_digest"] = "0" * 64
            os.chmod(p, 0o600)
            with open(p, "w") as f:
                json.dump(b, f)
        cases.append(("binding schedule", other_schedule))

        def other_transition():                             # the same nonce and schedule
            p = os.path.join(self.t2out, "segment2-binding.json")
            b = json.load(open(p))
            b["record"]["transition"] = dict(b["record"]["transition"], digest="0" * 64)
            os.chmod(p, 0o600)
            with open(p, "w") as f:
                json.dump(b, f)
        cases.append(("binding transition", other_transition))
        cases.append(("journal ranks", lambda: self.write_t2(ranks=4)))
        # the same nonce and schedule, another configuration or identity (Dots, Dec 30 18:23 UTC)
        cases.append(("binding config", lambda: self.rebind_t2(config=dict(self.t2config, cfg="T2-other"))))
        cases.append(("no binding config", lambda: self.rebind_t2(config=None)))

        def schema():                                       # a consistent forgery: journal and hash
            self.write_t2(schema_sha256="0" * 64)
            self.rebind_t2(identity_sha256=R._digest(self.t2_identity(schema_sha256="0" * 64)))
        cases.append(("journal schema", schema))

        def analysis():
            self.write_t2(analysis={"reducer": "0" * 64})
            self.rebind_t2(identity_sha256=R._digest(self.t2_identity(analysis={"reducer": "0" * 64})))
        cases.append(("journal analysis", analysis))
        cases.append(("journal identity", lambda: self.write_t2(write_check="none")))
        cases.append(("binding phases", lambda: self.rebind_t2(phases=None)))
        for name, spoil in cases:
            with self.subTest(name):
                self.setUp()
                spoil()
                with self.assertRaises(ValueError):
                    self.t2b()
                self.assertFalse(os.path.exists(os.path.join(self.out, "t2b", "segment1")))
        for name, kw in (("T2b's write check", {"write_check": "none"}), ("T2b's schema", {"schema_kw": {"x": 1}})):
            with self.subTest(name):
                self.setUp()
                with self.assertRaises(ValueError) as e:
                    self.t2b(**kw)
                self.assertIn("not T2's", str(e.exception))
        with self.subTest("generator code"):
            self.setUp()
            real = R.GENERATOR_FILES
            R.GENERATOR_FILES = tuple(real)[:-1]
            try:
                with self.assertRaises(ValueError) as e:
                    self.t2b()
            finally:
                R.GENERATOR_FILES = real
            self.assertIn("generator code", str(e.exception))
        self.setUp()
        with self.assertRaises(ValueError):                  # a sparse T2 journal outside a fixture
            self.t2b(fixture=False, fixture_t2=True, launcher="/usr/bin/env")

    def test_a_refused_t2b_admission_stages_nothing(self):
        out = os.path.join(self.out, "t2b")
        os.makedirs(out)
        open(os.path.join(out, "stray"), "w").close()
        with self.assertRaises(run_id.RunIdError):
            self.t2b()
        self.assertEqual(os.listdir(out), ["stray"])

    def test_a_production_t2b_refuses_a_fixture_t2(self):
        with self.assertRaises(ValueError) as e:
            self.t2b(fixture=False, launcher="/usr/bin/env")
        self.assertIn("policies are not a production T2's", str(e.exception))
        self.assertFalse(os.path.exists(os.path.join(self.out, "t2b", "segment1")))

    def test_t2b_cannot_be_built_around_build_t2b(self):
        # build_t2b's own call, captured, then replayed with a caller-made source record (the real
        # class, fake digests) or a substituted staging step: refused before any effect
        seen, real = [], R._segment2
        R._segment2 = lambda *a, **k: seen.append((a, k)) or (None, {})
        try:
            self.t2b()
        finally:
            R._segment2 = real
        (a, k), = seen
        self.assertEqual((a[0], a[4], a[5]), ("T2b", None, None))   # no schedule or staging step goes in
        self.end_runs()
        fake = R._T2bSource("f" * 32, "1" * 64, "2" * 64, self.t2["digest"], None, self.entry["digest"])
        sched = self.ss.t2b_from_t2(self.t2, self.t2cfg, 156.0)
        staged = []
        for name, call in (
                ("public, a real record with fake digests",
                 lambda: R.build_segment2("T2b", *a[1:4], sched, lambda: staged.append(1), a[6],
                                          **{x: v for x, v in k.items() if x != "t2b_from"}, t2b_source=fake)),
                ("private, a substituted staging step",
                 lambda: R._segment2(*a[:5], lambda: staged.append(1), a[6], **k)),
                ("private, its own schedule",
                 lambda: R._segment2(a[0], *a[1:4], sched, None, a[6], **k))):
            with self.subTest(name):
                with self.assertRaises(ValueError) as e:
                    call()
                self.assertIn("build_t2b", str(e.exception))
        self.assertEqual(staged, [])
        self.assertFalse(os.path.exists(os.path.join(self.out, "t2b", "segment1")))

    def test_the_staged_start_must_be_t2s_retained_save(self):
        from experiments.stg04_3d.driver import segment2 as s2
        real = s2.stage_start

        def other(src_root, entry, bsha, dst_root):
            t = real(src_root, entry, bsha, dst_root)
            return dict(t, cycle=t["cycle"] + 1)          # a staged copy that is not T2's save
        s2.stage_start = other
        try:
            with self.assertRaises(chain.StopRun) as e:
                self.t2b()
        finally:
            s2.stage_start = real
        self.assertIn("retained save", str(e.exception))


class _ProdAnalysis:
    """A production analysis step's inputs, as the builder reads them before admission."""
    def __init__(self, uuid):
        self.write_identity = {"simulation_uuid": uuid}

    def production_problems(self, *a):
        return []

    def digests(self):
        return dict(tv.PROD_ANALYSIS)


class T2bProductionShape(tv.T2bWiring):
    """A production-shaped, complete T2 (its ICs, analysis and write-time identity bound, no fixture
    marks): T2b's real provenance check runs on T2's own authenticated start save before admission,
    and nothing is staged (Dots, Dec 30 18:23 and 18:51 UTC)."""
    PRODUCTION_T2 = True

    def prod(self, uuid):
        return self.t2b(fixture=False, launcher="/usr/bin/env", analysis=_ProdAnalysis(uuid))

    def test_the_matching_write_identity_passes_provenance_and_reaches_the_closed_gate(self):
        with self.assertRaises(ValueError) as e:
            self.prod("sim-uuid-t2")
        self.assertIn("production runs are closed", str(e.exception))   # every check before it passed
        self.assertFalse(os.path.exists(os.path.join(self.out, "t2b")))

    def test_another_or_no_write_identity_is_refused_before_staging(self):
        for uuid in ("sim-uuid-other", None):
            with self.subTest(uuid):
                with self.assertRaises(ValueError) as e:
                    self.prod(uuid)
                self.assertIn("simulation UUID", str(e.exception))
                self.assertFalse(os.path.exists(os.path.join(self.out, "t2b")))


class T2bIncompleteProduction(tv.T2bWiring):
    """A production-shaped T2 with no bound ICs and no analysis step: internally consistent, but no
    production T2 can have it, so a production T2b refuses it (Dots, Dec 30 18:51 UTC, item 1)."""
    PRODUCTION_T2 = "incomplete"

    def test_an_incomplete_production_t2_is_refused(self):
        with self.assertRaises(ValueError) as e:
            self.t2b(fixture=False, launcher="/usr/bin/env", analysis=_ProdAnalysis("sim-uuid-t2"))
        self.assertIn("does not bind its initial conditions", str(e.exception))
        self.assertIn("without its analysis step", str(e.exception))
        self.assertFalse(os.path.exists(os.path.join(self.out, "t2b")))

class LaunchEnvironment(unittest.TestCase):
    def tearDown(self):
        le.unbind()
        os.environ.pop("STG04_TEST_SECRET", None)

    def test_ambient_variables_never_reach_a_launch(self):
        os.environ["STG04_TEST_SECRET"] = "a token"
        d = tempfile.mkdtemp()
        bound = le.effective(os.path.join(d, "home"), os.path.join(d, "tmp"), "/usr/bin/env",
                             os.path.realpath(__import__("sys").executable))
        le.bind(bound)
        out = os.path.join(d, "env.txt")
        rc = ec.execute_enzo(["/bin/sh", "-c", f"/usr/bin/env > {out}"], d, timeout=30)
        self.assertEqual(rc, 0)
        got = dict(line.split("=", 1) for line in open(out).read().splitlines() if "=" in line)
        self.assertNotIn("STG04_TEST_SECRET", got)
        self.assertEqual({k: v for k, v in got.items() if k not in le.MARKERS and k not in ("PWD", "SHLVL", "_")},
                         bound)
        self.assertEqual(got["STG04_ATTEMPT"], os.path.realpath(d))

    def test_a_worker_environment_other_than_the_bound_one_is_refused(self):
        d = tempfile.mkdtemp()
        bound = le.effective(os.path.join(d, "h"), os.path.join(d, "t"), "/usr/bin/env", "/usr/bin/python3")
        self.assertEqual(le.problems(dict(bound, STG04_ATTEMPT="x"), bound), [])
        self.assertTrue(le.problems(dict(bound, OMP_NUM_THREADS="8"), bound))     # a changed value
        self.assertTrue(le.problems(dict(bound, EXTRA="1"), bound))               # an added one
        with self.assertRaises(le.EnvError):
            le.for_launch({"NOT_A_MARKER": "1"})
        with self.assertRaises(le.EnvError):
            le.effective("/h", "/t", "/usr/bin/env", "/usr/bin/python3", mca={"OMPI_X": "1"})
        with self.assertRaises(le.EnvError):
            le.effective("/h", "/t", "/usr/bin/env", "/usr/bin/python3", library_path=["relative"])

    def test_the_plan_binds_the_environments_values(self):
        d = tempfile.mkdtemp()
        p1 = R.common_plan("T3", d, "e" * 64, 8, 3600.0, {"ics": {"a": "b" * 64}}, {}, {}, {"x": 1})
        p2 = R.common_plan("T3", d, "e" * 64, 8, 3600.0, {"ics": {"a": "b" * 64}}, {}, {"mca": {"OMPI_MCA_btl": "self"}},
                           {"x": 1})
        self.assertEqual(p1["environment"]["OMP_NUM_THREADS"], "1")
        self.assertNotEqual(p1["environment"], p2["environment"])
        self.assertEqual(run_id.plan_problems(p1), [])


def load_tests(loader, tests, pattern):
    """Only the tests defined here, not those the fixture classes inherit."""
    suite = unittest.TestSuite()
    for cls in (T3Order, T3Ledger, Segment2Ledger, Segment2Admission, T2bAdmission, T2bProductionShape,
                T2bIncompleteProduction, LaunchEnvironment):
        for name in sorted(vars(cls)):
            if name.startswith("test_") and callable(vars(cls)[name]):
                suite.addTest(cls(name))
    return suite


if __name__ == "__main__":
    unittest.main()

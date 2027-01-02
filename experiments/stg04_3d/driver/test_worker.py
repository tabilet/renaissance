"""Overlap step 2a: the analysis worker's ownership record (driver/worker.py), with Dots' Dec 26
21:59 UTC review: launch cuts, identity transitions and closure crashes."""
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

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SLEEPER = [sys.executable, "-c", "import time; time.sleep(60)"]


def gated(flag, delay=0.0):
    """A worker that waits `delay`, passes the gate, then marks that it worked."""
    code = (f"import sys, time; sys.path.insert(0, {REPO!r}); time.sleep({delay})\n"
            "from experiments.stg04_3d.driver import worker\n"
            "worker.gate()\n"
            f"open({flag!r}, 'w').write('worked'); time.sleep(60)")
    return [sys.executable, "-c", code]


def controller(root, flag, die_at, delay):
    """A separate parent process that begins, spawns a gated worker, and dies at `die_at`."""
    code = (f"import os, sys; sys.path.insert(0, {REPO!r})\n"
            "from experiments.stg04_3d.driver import worker as w\n"
            f"def hook(p):\n    if p == {die_at!r}: os._exit(0)\n"
            f"o = w.WorkerOwner({root!r}, hook=hook)\n"
            "o.begin('process-0-1-first', 0, w.DAY_S)\n"
            f"o.spawn({gated(flag, delay)!r})\n"
            "os._exit(3)")
    return [sys.executable, "-c", code]


def undo_subreaper():
    """The controller's subreaper setting is process-wide: a test leaves none behind, nor any
    orphan that came to this process while it was set."""
    w._subreaper(False)
    while True:
        try:
            pid, _ = os.waitpid(-1, os.WNOHANG)
        except ChildProcessError:
            return
        if pid == 0:
            return


class Clock:
    def __init__(self, t=None):
        self.t = time.time() if t is None else t

    def __call__(self):
        return self.t


class Ledger:
    def __init__(self):
        self.debits = {}

    def charge(self, s, key):
        self.debits.setdefault(key, s)         # keyed: a replay never debits twice


class Base(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.clock = Clock()
        self.o = self.owner()
        self.kids = []

    def owner(self, **kw):
        kw.setdefault("clock", self.clock)
        kw.setdefault("grace_s", 3.0)
        return w.WorkerOwner(self.root, **kw)

    def tearDown(self):
        for p in self.kids:
            try:
                os.killpg(p.pid, 9)
            except (ProcessLookupError, PermissionError):
                pass
            p.wait()
        try:
            rec = json.load(open(self.o.path))
            for q in w.WorkerOwner(self.root).owners(rec) or []:
                os.kill(q, 9)
        except (OSError, ValueError, KeyError):
            pass
        shutil.rmtree(self.root, ignore_errors=True)
        undo_subreaper()

    def spawn(self, argv=SLEEPER):
        p = self.o.spawn(argv)
        self.kids.append(p)
        return p

    def until(self, cond, s=10.0):
        t = time.time() + s
        while time.time() < t:
            if cond():
                return True
            time.sleep(0.05)
        return False


class Launch(Base):
    def test_intent_then_spawning_are_on_disk_before_popen(self):
        seen = {}

        def popen(*a, **k):
            seen["rec"] = json.load(open(self.o.path))
            seen["env"] = k["env"]
            seen["session"] = k["start_new_session"]
            return subprocess.Popen(*a, **k)
        self.o.popen = popen
        rec = self.o.begin("process-0-1-first", 0, 10 * w.DAY_S)
        self.assertEqual(rec["state"], "intent")
        self.spawn()
        self.assertEqual(seen["rec"]["state"], "spawning")
        self.assertEqual(seen["env"][w.WORKER_ENV], self.o.marker(rec))
        self.assertEqual(seen["env"][w.PARENT_ENV], str(os.getpid()))
        self.assertTrue(seen["session"])
        rec = self.o.record()
        self.assertEqual(rec["state"], "running")
        self.assertEqual(rec["sid"], rec["pid"])
        self.assertEqual(rec["start_identity"], w.start_identity(rec["pid"]))

    def test_a_second_begin_is_refused_and_each_record_has_its_own_marker(self):
        a = self.o.begin("process-0-1-first", 0, w.DAY_S)
        with self.assertRaises(RuntimeError):
            self.o.begin("process-0-2-retry", 0, w.DAY_S)
        os.remove(self.o.path)
        b = self.o.begin("process-0-2-retry", 0, w.DAY_S)
        self.assertNotEqual(self.o.marker(a), self.o.marker(b))

    def test_the_deadline_runs_from_the_original_start_and_bars_a_late_spawn(self):
        self.assertEqual(w.WorkerOwner.deadline_s(100.0, 10 * w.DAY_S), 100.0 + w.DAY_S)
        self.assertEqual(w.WorkerOwner.deadline_s(100.0, 3600.0), 3700.0)
        self.assertEqual(w.WorkerOwner.deadline_s(100.0, -5.0), 100.0)
        self.o.begin("process-0-1-first", 0, 3600.0)
        self.clock.t += 3599.0
        self.assertFalse(self.o.expired())
        self.clock.t += 1.0                                   # exactly at the cap
        self.assertTrue(self.o.expired())
        self.assertTrue(self.owner().expired())               # a restart grants no fresh time
        with self.assertRaises(RuntimeError):
            self.o.spawn(SLEEPER)
        self.assertEqual(self.o.record()["state"], "intent")  # nothing was asked for

    def test_a_late_bind_is_refused_and_its_child_stopped(self):
        for late in ("window", "deadline"):
            with self.subTest(late=late):
                flag = os.path.join(self.root, f"flag-{late}")
                rec = self.o.begin("process-0-1-first", 0, 3600.0 if late == "window" else 30.0)

                def popen(*a, **k):
                    p = subprocess.Popen(*a, **k)
                    self.clock.t += w.STARTUP_S if late == "window" else 30.0   # the bind comes late
                    return p
                self.o.popen = popen
                p = self.spawn(gated(flag))
                if late == "deadline":                         # past the cap: no wait at all
                    p.wait(timeout=10)
                self.assertEqual(p.returncode, -9)             # stopped
                got = self.o.record()
                self.assertEqual(got["state"], "spawning")
                self.assertNotIn("pid", got)
                self.assertFalse(os.path.exists(flag))
                os.remove(self.o.path)
                self.o.popen = subprocess.Popen

    def test_a_zero_budget_spawns_nothing(self):
        self.o.begin("process-0-1-first", 0, 0.0)
        with self.assertRaises(RuntimeError):
            self.o.spawn(SLEEPER)

    def test_an_intent_with_no_spawn_ends_at_once(self):
        self.o.begin("process-0-1-first", 0, w.DAY_S)
        self.clock.t += 7.0
        got = self.owner().reconcile()                        # the parent died before spawning
        self.assertEqual((got["state_found"], got["charge_s"]), ("intent", 7.0))

    def test_a_bound_gated_worker_works(self):
        flag = os.path.join(self.root, "flag")
        self.o.begin("process-0-1-first", 0, w.DAY_S)
        self.spawn(gated(flag))
        self.assertTrue(self.until(lambda: os.path.exists(flag)))

    def test_a_parent_death_after_popen_before_the_bind_never_lets_the_child_work(self):
        for delay in (0.0, 1.0):                               # a child that starts late too
            with self.subTest(delay=delay):
                flag = os.path.join(self.root, f"flag{delay}")
                c = subprocess.run(controller(self.root, flag, "spawned", delay), timeout=30)
                self.assertEqual(c.returncode, 0)             # died at the cut
                rec = self.o.record()
                self.assertEqual(rec["state"], "spawning")
                self.assertNotIn("pid", rec)
                with self.assertRaises(chain.StopRun):        # inside the window: unresolved
                    self.o.reconcile()
                self.assertTrue(self.until(lambda: self.o.owners(rec) == [], 15))
                with self.assertRaises(chain.StopRun):        # nothing marked, still in the window
                    self.o.reconcile()
                time.sleep(delay + 0.5)
                self.assertFalse(os.path.exists(flag))
                self.clock.t = rec["spawning_at"] + w.STARTUP_S + w.MARGIN_S
                self.assertEqual(self.o.reconcile()["state_found"], "spawning")
                self.assertFalse(os.path.exists(flag))
                os.remove(self.o.path)

    def test_a_parent_death_just_after_spawning_is_written_ends_after_the_window(self):
        flag = os.path.join(self.root, "flag")
        c = subprocess.run(controller(self.root, flag, "spawning-written", 0.0), timeout=30)
        self.assertEqual(c.returncode, 0)
        rec = self.o.record()
        self.assertEqual(self.o.owners(rec), [])
        with self.assertRaises(chain.StopRun):
            self.o.reconcile()
        self.clock.t = rec["spawning_at"] + w.STARTUP_S + w.MARGIN_S
        self.assertEqual(self.o.reconcile()["state_found"], "spawning")

    def test_a_parent_death_after_the_bind_takes_the_worker_with_it(self):
        flag = os.path.join(self.root, "flag")
        c = subprocess.run(controller(self.root, flag, "bound", 1.0), timeout=30)
        self.assertEqual(c.returncode, 0)
        rec = self.o.record()
        self.assertEqual(rec["state"], "running")
        self.assertTrue(self.until(lambda: self.o.owners(rec) == [], 15))
        time.sleep(0.3)
        self.assertFalse(os.path.exists(flag))
        self.clock.t = time.time()
        self.assertEqual(self.o.reconcile()["state_found"], "running")


class Gate(Base):
    def env(self, rec):
        return {w.PARENT_ENV: str(os.getppid()), w.RECORD_ENV: self.o.path, w.WORKER_ENV: self.o.marker(rec)}

    def gate(self, env, clock=None, pdeathsig=lambda: True):
        def stop(rc):
            raise SystemExit(rc)
        return w.gate(env, clock=clock or time.time, sleep=lambda s: None, exit=stop, pdeathsig=pdeathsig)

    def test_the_gate_refuses_every_mismatch(self):
        rec = self.o.begin("process-0-1-first", 0, w.DAY_S)
        e = self.env(rec)
        with self.assertRaises(SystemExit):                    # an intent: nothing was asked for
            self.gate(e)
        rec = self.o._write(dict(rec, state="running", spawning_at=rec["started"], pid=os.getpid(),
                                 sid=os.getpid(), start_identity=w.start_identity(os.getpid())))
        with self.assertRaises(SystemExit):                    # another parent
            self.gate(dict(e, **{w.PARENT_ENV: str(os.getppid() + 1)}))
        with self.assertRaises(SystemExit):                    # another record's marker
            self.gate(dict(e, **{w.WORKER_ENV: os.path.realpath(self.o.path) + "#" + "0" * 32}))
        with self.assertRaises(SystemExit):                    # no death signal could be set
            self.gate(e, pdeathsig=lambda: False)
        self.o._write(dict(rec, start_identity=rec["start_identity"] + 1))
        with self.assertRaises(SystemExit):                    # bound to another process
            self.gate(e)
        self.o._write(rec)
        self.assertIsNone(self.gate(e))                        # bound to this one: may work

    def test_a_matching_bind_seen_late_gives_no_authority(self):
        rec = self.o.begin("process-0-1-first", 0, 3600.0)
        me = os.getpid()
        rec = self.o._write(dict(rec, state="running", spawning_at=rec["started"], pid=me, sid=me,
                                 start_identity=w.start_identity(me)))
        e = self.env(rec)
        with self.assertRaises(SystemExit):                    # first gated after the window
            self.gate(e, clock=lambda: rec["spawning_at"] + w.STARTUP_S)
        rec = self.o._write(dict(rec, deadline=rec["started"] + 30.0))
        with self.assertRaises(SystemExit):                    # inside the window, past the cap
            self.gate(e, clock=lambda: rec["started"] + 30.0)
        self.assertIsNone(self.gate(e, clock=lambda: rec["started"] + 29.0))

    def bound_here(self, anchor):
        now = self.o.clock()
        rec = self.o.begin("process-0-1-first", 0, started=now, deadline=now + 3600.0, anchor=anchor)
        me = os.getpid()
        return self.o._write(dict(rec, state="running", spawning_at=rec["started"], pid=me, sid=me,
                                  start_identity=w.start_identity(me)))

    def test_the_gate_reads_the_ledger_projection_and_refuses_another_boot(self):
        from experiments.stg04_3d.driver import ledger as lg

        def stop(rc):
            raise SystemExit(rc)
        rec = self.bound_here(w.real_anchor())
        e = self.env(rec)
        self.assertIsNone(w.gate(e, sleep=lambda s: None, exit=stop, pdeathsig=lambda: True))   # the projection
        cases = {"another boot": dict(w.real_anchor(), boot="another-boot"),
                 "a boot clock behind the anchor": dict(w.real_anchor(), boot0=lg._boottime() + 3600.0)}
        for why, anchor in cases.items():
            with self.subTest(why):
                os.remove(self.o.path)
                rec = self.bound_here(anchor)
                with self.assertRaises(SystemExit) as c:
                    w.gate(self.env(rec), sleep=lambda s: None, exit=stop, pdeathsig=lambda: True)
                self.assertEqual(c.exception.code, w.GATE_RC)

    def test_a_record_without_a_whole_anchor_is_not_a_record(self):
        rec = self.bound_here(w.real_anchor())
        for bad in (None, {}, dict(rec["anchor"], wall0=float("nan")), dict(rec["anchor"], extra=1)):
            with self.subTest(bad=bad):
                self.assertTrue(w.record_problems(dict(rec, anchor=bad)))
        self.assertTrue(w.record_problems({k: v for k, v in rec.items() if k != "anchor"}))

    def test_the_shim_projects_the_same_coordinate_and_refuses_another_boot(self):
        from experiments.stg04_3d.driver import contain as ct, ledger as lg
        a = w.real_anchor()
        before = lg.project(a)
        got = ct._project(a)
        self.assertTrue(before <= got <= lg.project(a))
        self.assertIsNone(ct._project(dict(a, boot="another-boot")))
        self.assertIsNone(ct._project(dict(a, boot0=lg._boottime() + 3600.0)))
        self.assertIsNone(ct._project({"boot": a["boot"]}))

    def test_the_gate_gives_up_at_the_end_of_the_window(self):
        rec = self.o.begin("process-0-1-first", 0, w.DAY_S)
        rec = self.o._write(dict(rec, state="spawning", spawning_at=rec["started"]))
        t = [rec["spawning_at"]]

        def clock():
            t[0] += 10.0
            return t[0]
        with self.assertRaises(SystemExit):
            self.gate(self.env(rec), clock=clock)
        self.assertGreaterEqual(t[0], rec["spawning_at"] + w.STARTUP_S)


class FakePin:
    """A stand-in pidfd: any signal fails the test, and so does a second close."""
    opened = []

    def __init__(self, pid, lives):
        self.pid, self.lives, self.closed = pid, lives, False
        FakePin.opened.append(self)

    def alive(self):
        assert not self.closed, f"pin {self.pid} used after close"
        return self.lives(self.pid)

    def send(self, sig):
        raise AssertionError(f"no signal may reach stand-in {self.pid}")

    def close(self):
        assert not self.closed, f"pin {self.pid} closed twice"
        self.closed = True


class Stale(Base):
    """Deterministic stand-ins for the leader and session transitions (Dots, 22:17 UTC item 2;
    22:36 UTC item 3a: every handle closed exactly once)."""

    def setUp(self):
        super().setUp()
        FakePin.opened = []

    def tearDown(self):
        leaked = [p.pid for p in FakePin.opened if not p.closed]
        super().tearDown()
        self.assertEqual(leaked, [], "every pin is closed")

    def world(self, procs, anchor_alive=lambda n: True, group_empty=True):
        d = os.path.join(self.root, "proc")
        os.makedirs(d, exist_ok=True)
        for pid in procs:
            os.makedirs(os.path.join(d, str(pid)), exist_ok=True)
        rec = self.o.begin("process-0-1-first", 0, w.DAY_S)
        rec = self.o._write(dict(rec, state="running", spawning_at=rec["started"], pid=100, sid=100,
                                 start_identity=7))

        def lives(pid):
            return anchor_alive(pid) if pid == 100 else pid in procs
        o = self.owner(proc=d, stat=lambda pid, proc: procs.get(pid), environ=lambda pid, proc: [],
                       pin=lambda pid: FakePin(pid, lives) if pid in procs else None,
                       listdir=lambda proc: [str(k) for k in procs], group_empty=lambda n: group_empty)
        return o, rec

    def test_a_marker_free_member_after_the_leader_is_gone_is_unknown_and_unsignalled(self):
        o, rec = self.world({200: ("S", 100, 100, 9)})           # the leader's pid is free
        self.assertIsNone(o.owners())
        self.assertIsNone(o.reap())
        with self.assertRaises(chain.StopRun):
            o.reconcile()

    def test_a_new_session_under_the_old_number_with_its_leader_gone_is_unknown(self):
        # the old session emptied, 100 was reused by a new session leader that then exited,
        # leaving its own child: nothing proves it is not the worker's, so nothing is assumed
        o, rec = self.world({300: ("S", 100, 100, 11)})
        self.assertIsNone(o.owners())

    def test_a_reused_leader_pid_proves_the_old_session_empty(self):
        o, rec = self.world({100: ("S", 100, 100, 8), 200: ("S", 100, 100, 9)})   # 100 is another process now
        self.assertEqual(o.owners(), [])
        self.assertEqual(o.reap(), [])

    def test_a_leader_that_dies_during_classification_makes_members_unknown(self):
        state = {"n": 0}

        # pid 100's liveness is asked, in order: (1) the anchor's pin; (2) 100 as a candidate;
        # (3) the anchor while classifying 100; (4) the anchor while classifying 200; (5) the
        # final check. Both members are selected by check 4; the anchor is gone at check 5 only
        # (Dots, Dec 26 22:52 UTC).
        def anchor_alive(pid):
            state["n"] += 1
            return state["n"] <= 4
        o, rec = self.world({100: ("S", 100, 100, 7), 200: ("S", 100, 100, 9)}, anchor_alive=anchor_alive)
        FakePin.opened = []
        self.assertIsNone(o.owners())
        self.assertEqual(state["n"], 5)                  # it was the final check that failed
        self.assertEqual(sorted(p.pid for p in FakePin.opened), [100, 100, 200])   # anchor, two members
        self.assertTrue(all(p.closed for p in FakePin.opened))                     # each closed once
        for call in (o.reap,):
            state["n"] = 0
            FakePin.opened = []
            self.assertIsNone(call())                    # nothing signalled (a send would raise)
            self.assertEqual(state["n"], 5)
            self.assertTrue(all(p.closed for p in FakePin.opened))
        state["n"] = -100                                # with the anchor alive throughout: both owned
        self.assertEqual(o.owners(), [100, 200])

    def test_zombies_are_waited_for_only_inside_an_authenticated_group(self):
        calls = []
        for anchor, procs in (("reused", {100: ("S", 100, 100, 8)}), ("gone", {})):
            with self.subTest(anchor=anchor):
                o, rec = self.world(procs)
                o.reap_zombies = lambda n, held, skip: calls.append(n)
                o.owners()
                os.remove(o.path)
        self.assertEqual(calls, [])
        o, rec = self.world({100: ("S", 100, 100, 7)})
        o.reap_zombies = lambda n, held, skip: calls.append((n, held(), skip))
        o.owners()
        self.assertEqual(calls, [(100, True, (100,))])

    def test_a_live_identity_proved_leader_anchors_its_members(self):
        o, rec = self.world({100: ("S", 100, 100, 7), 200: ("S", 100, 100, 9)})
        self.assertEqual(o.owners(), [100, 200])

    def test_an_empty_scan_is_not_trusted_without_the_group_being_empty(self):
        # a listed process forked after the listing and exited before its read: its child was
        # never listed; the kernel still sees the group
        o, rec = self.world({}, group_empty=False)
        self.assertIsNone(o.owners())
        with self.assertRaises(chain.StopRun):
            o.reconcile()
        o.group_empty = lambda n: True
        self.assertEqual(o.owners(), [])


class Identity(Base):
    def running(self, pid, ident):
        rec = self.o.begin("process-0-1-first", 0, w.DAY_S)
        return self.o._write(dict(rec, state="running", spawning_at=rec["started"], pid=pid, sid=pid,
                                  start_identity=ident))

    def test_a_live_worker_owns_and_blocks_close_and_reconcile(self):
        self.o.begin("process-0-1-first", 0, w.DAY_S)
        p = self.spawn()
        self.assertIn(p.pid, self.o.owners())
        with self.assertRaises(chain.StopRun):
            self.o.reconcile()
        self.assertFalse(self.o.close())

    def test_a_reused_pid_or_session_is_neither_owned_nor_signalled(self):
        other = subprocess.Popen(SLEEPER, start_new_session=True)      # no marker
        self.kids.append(other)
        self.running(other.pid, w.start_identity(other.pid) + 1)
        self.assertEqual(self.o.owners(), [])
        self.assertEqual(self.o.reap(), [])
        self.assertIsNone(other.poll())

    def test_a_descendant_without_the_marker_is_owned_through_the_session(self):
        self.o.begin("process-0-1-first", 0, w.DAY_S)
        code = ("import os, time\n"
                "if os.fork() == 0:\n    os.execve('/bin/sleep', ['sleep', '60'], {})\n"
                "time.sleep(60)")
        p = self.spawn([sys.executable, "-c", code])
        self.assertTrue(self.until(lambda: len(self.o.owners()) == 2))
        self.assertEqual(self.o.reap(), [])
        p.wait()

    def test_a_marked_process_that_left_the_session_is_still_owned(self):
        self.o.begin("process-0-1-first", 0, w.DAY_S)
        code = ("import os, time\n"
                "if os.fork() == 0:\n    os.setsid(); time.sleep(60)\n"
                "time.sleep(60)")
        p = self.spawn([sys.executable, "-c", code])
        self.assertTrue(self.until(lambda: len(self.o.owners()) == 2))
        self.assertEqual(self.o.reap(), [])
        p.wait()

    def test_an_identity_transition_between_discovery_and_signal_reaches_nothing_else(self):
        self.o.begin("process-0-1-first", 0, w.DAY_S)
        p = self.spawn()
        bystander, calls = [], []
        real_kill, real_killpg = os.kill, os.killpg
        os.kill = lambda *a: calls.append(("kill", a))
        os.killpg = lambda *a: calls.append(("killpg", a))
        try:
            def hook(point):
                if point == "pinned" and not bystander:
                    real_kill(p.pid, 9)                        # the worker exits after discovery
                    p.wait()
                    bystander.append(subprocess.Popen(SLEEPER, start_new_session=True))
            self.o.hook = hook
            self.assertEqual(self.o.reap(), [])
        finally:
            os.kill, os.killpg = real_kill, real_killpg
        self.kids.extend(bystander)
        self.assertEqual(calls, [])                            # signals go only through pidfds
        self.assertIsNone(bystander[0].poll())                 # a process after the cut is untouched

    def test_a_read_after_the_pin_of_an_exited_process_is_not_trusted(self):
        self.o.begin("process-0-1-first", 0, w.DAY_S)
        p = self.spawn()
        real = self.o.stat

        def stat(pid, proc):
            got = real(pid, proc)
            if pid == p.pid:
                os.kill(p.pid, 9)
                p.wait()                                       # gone: what was read may be stale
            return got
        self.o.stat = stat
        self.assertNotIn(p.pid, self.o.owners())

    def test_an_unrelated_child_under_a_reused_group_number_keeps_its_exit_status(self):
        # the controller's own other child (an Enzo stand-in) exits with 3 and is not yet waited
        # for; its pid and group number are what the stale worker record names
        other = subprocess.Popen([sys.executable, "-c", "import sys; sys.exit(3)"], start_new_session=True)
        self.assertTrue(self.until(lambda: w._stat(other.pid)[0] == "Z"))
        self.running(other.pid, w._stat(other.pid)[3] + 1)          # not the worker's identity
        self.assertEqual(self.o.owners(), [])
        self.assertEqual(self.o.reap(), [])
        self.assertEqual(other.wait(), 3)                            # its own Popen still gets it

    def test_a_dead_member_reparented_to_the_controller_is_waited_for_while_the_leader_holds_the_group(self):
        self.o.begin("process-0-1-first", 0, w.DAY_S)
        code = ("import os, time\n"
                "pid = os.fork()\n"
                "if pid == 0:\n"
                "    if os.fork() == 0:\n        time.sleep(0.5); os._exit(0)\n"
                "    os._exit(0)\n"
                "os.waitpid(pid, 0); time.sleep(60)")
        p = self.spawn([sys.executable, "-c", code])
        # the grandchild reparents to the controller (its subreaper) and exits: a zombie of ours
        # in the worker's group, waited for while the live leader authenticates the group
        time.sleep(1.5)
        self.assertEqual(self.o.owners(), [p.pid])
        self.assertEqual(self.o.reap(), [])
        p.wait()

    def test_unknown_ownership_pauses(self):
        self.o.begin("process-0-1-first", 0, w.DAY_S)
        self.spawn()

        def bad_pin(pid):
            raise PermissionError("pidfd")

        def bad_stat(pid, proc):
            raise PermissionError("stat")
        for kw in ({"pin": bad_pin}, {"stat": bad_stat}, {"proc": os.path.join(self.root, "none")}):
            with self.subTest(kw=sorted(kw)):
                o = self.owner(**kw)
                self.assertIsNone(o.owners())
                self.assertIsNone(o.reap())
                with self.assertRaises(chain.StopRun):
                    o.reconcile()


class Record(Base):
    def test_an_incomplete_or_inconsistent_record_is_never_taken_for_no_worker(self):
        good = self.o.begin("process-0-1-first", 0, w.DAY_S)
        os.remove(self.o.path)
        s = good["started"]
        bad = [
            {"key": "process-0-1-first", "state": "running"},
            dict(good, save=1),
            dict(good, key="../x"),
            dict(good, deadline=float("inf")),
            dict(good, deadline=s + 2 * w.DAY_S),
            dict(good, nonce="x"),
            dict(good, state="running", spawning_at=s, pid=0, sid=0, start_identity=1),
            dict(good, state="running", spawning_at=s, pid=5, sid=6, start_identity=1),
            dict(good, state="running", spawning_at=s),
            dict(good, state="ended", spawning_at=s, state_found="running", reconciled=s + 5, charge_s=4.0),
            dict(good, state="settled", spawning_at=s),
            dict(good, state="settled", spawning_at=s, state_found="running", reconciled=s + 5, charge_s=5.0),
            dict(good, state="settled", spawning_at=s, state_found="spawning", reconciled=s + 5, charge_s=5.0,
                 pid=5, sid=5, start_identity=1),
            dict(good, state="ended", spawning_at=s + 9, state_found="spawning", reconciled=s + 5, charge_s=5.0),
            dict(good, state="running", spawning_at=s, pid=5, sid="5", start_identity=1),
            dict(good, extra=1),
            [1],
        ]
        for rec in bad:
            with self.subTest(rec=rec):
                with open(self.o.path, "w") as f:
                    json.dump(rec, f)
                for call in (self.o.reconcile, self.o.close, self.o.owners, lambda: self.o.settle(good["key"])):
                    with self.assertRaises(ValueError):
                        call()
                self.assertTrue(os.path.exists(self.o.path))
        with open(self.o.path, "w") as f:
            f.write("{")
        with self.assertRaises(ValueError):
            self.o.reconcile()

    def test_only_a_settled_record_is_closed(self):
        self.o.begin("process-0-1-first", 0, w.DAY_S)
        self.assertFalse(self.o.close())                       # an intent
        with self.assertRaises(RuntimeError):
            self.o.settle("process-0-1-first")                 # nothing reconciled yet
        self.o.reconcile()
        self.assertFalse(self.o.close())                       # ended but not debited
        with self.assertRaises(RuntimeError):
            self.o.settle("process-0-2-retry")
        self.o.settle("process-0-1-first")
        self.assertTrue(self.o.close())
        self.assertFalse(os.path.exists(self.o.path))

    def run_to_end(self):
        self.o.begin("process-0-1-first", 0, w.DAY_S)
        p = self.spawn([sys.executable, "-c", "pass"])
        p.wait()
        self.clock.t += 50.0

    def test_a_finished_worker_is_charged_once_from_its_start_across_every_cut(self):
        for cut in ("ended", "settled", "linked", "archived", "removed"):
            with self.subTest(cut=cut):
                self.tearDown()
                self.setUp()
                led = Ledger()
                self.run_to_end()

                def hook(point, cut=cut):
                    if point == cut:
                        raise KeyboardInterrupt(cut)          # the parent dies here
                self.o.hook = hook
                with self.assertRaises(KeyboardInterrupt):
                    got = self.o.reconcile()
                    led.charge(got["charge_s"], got["key"])
                    self.o.settle(got["key"])
                    self.o.close()
                self.clock.t += 30.0                           # the restart comes later
                again = self.owner()
                got = again.reconcile()
                if cut == "removed":
                    self.assertIsNone(got)                     # closed: nothing left to settle
                else:
                    self.assertEqual(got["charge_s"], 50.0)    # fixed the first time
                    led.charge(got["charge_s"], got["key"])
                    again.settle(got["key"])
                    self.assertTrue(again.close())
                self.assertEqual(led.debits, {"process-0-1-first": 50.0})
                self.assertFalse(os.path.exists(again.path))
                kept = json.load(open(os.path.join(self.root, "workers", "process-0-1-first.json")))
                self.assertEqual((kept["state"], kept["charge_s"]), ("settled", 50.0))
                self.assertIsNone(again.reconcile())

    def test_a_replayed_archive_is_made_durable_before_the_record_goes(self):
        self.run_to_end()
        got = self.o.reconcile()
        self.o.settle(got["key"])

        def hook(point):
            if point == "linked":
                raise KeyboardInterrupt("died after the link, before the directory flush")
        self.o.hook = hook
        with self.assertRaises(KeyboardInterrupt):
            self.o.close()
        seen = []
        real_fsync, real_remove = w._fsync_dir, os.remove
        w._fsync_dir = lambda d: (seen.append(("fsync", os.path.realpath(d))), real_fsync(d))
        os.remove = lambda path: (seen.append(("remove", os.path.realpath(path))), real_remove(path))
        try:
            self.assertTrue(self.owner().close())
        finally:
            w._fsync_dir, os.remove = real_fsync, real_remove
        arch, root = os.path.realpath(os.path.join(self.root, "workers")), os.path.realpath(self.root)
        rm = seen.index(("remove", os.path.realpath(self.o.path)))
        self.assertIn(("fsync", arch), seen[:rm])
        self.assertIn(("fsync", root), seen[:rm])
        self.assertEqual(seen[rm + 1], ("fsync", root))

    def test_a_different_archive_for_the_key_refuses_and_keeps_the_record(self):
        self.run_to_end()
        got = self.o.reconcile()
        self.o.settle(got["key"])
        os.makedirs(os.path.join(self.root, "workers"))
        with open(os.path.join(self.root, "workers", "process-0-1-first.json"), "w") as f:
            f.write("{}")
        with self.assertRaises(RuntimeError):
            self.o.close()
        self.assertTrue(os.path.exists(self.o.path))

    def test_the_parent_does_not_carry_the_marker(self):
        rec = self.o.begin("process-0-1-first", 0, w.DAY_S)
        self.spawn()
        self.assertNotIn(os.getpid(), self.o.owners())
        self.assertNotIn(w.WORKER_ENV, os.environ)
        self.assertNotEqual(self.o.marker(rec), os.path.realpath(self.o.path))


class Union(unittest.TestCase):
    def test_overlap_is_counted_once(self):
        self.assertEqual(w.union_s([(0, 10), (5, 15)]), 15.0)
        self.assertEqual(w.union_s([(0, 10), (20, 25)]), 15.0)
        self.assertEqual(w.union_s([(0, 10), (2, 3), (10, 12)]), 12.0)
        self.assertEqual(w.union_s([(5, 5), (7, 3)]), 0.0)
        self.assertEqual(w.union_s([]), 0.0)


if __name__ == "__main__":
    unittest.main()

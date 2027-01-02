"""Overlap step 2b-2, part 1: the exec shim (driver/contain.py) that replaces preexec_fn (Dots'
design answers of Dec 27 06:39 UTC, item 1). Real processes; a controller run as its own
process, killed at each of the shim's points, so nothing outside the gate ever runs."""
import json
import os
import signal
import subprocess
import sys
import tempfile
import textwrap
import threading
import time
import unittest

from experiments.stg04_3d.driver import worker as w
from experiments.stg04_3d.driver.test_worker import undo_subreaper

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
PY = os.path.realpath(sys.executable)


def wait_for(cond, limit=10.0):
    end = time.monotonic() + limit
    while time.monotonic() < end:
        if cond():
            return True
        time.sleep(0.02)
    return False


class Shim(unittest.TestCase):
    """The shim alone, started the way the controller starts it."""

    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.flag = os.path.join(self.d, "ran")

    def run_shim(self, role="enzo", marker="m", env=None, prog=None, new_session=True, parent_start=None):
        e = dict(os.environ, STG04_ATTEMPT="m", **(env or {}))
        e["STG04_PARENT_PID"] = str(os.getpid())
        e["STG04_PARENT_START"] = str(parent_start if parent_start is not None else w.start_identity(os.getpid()))
        prog = prog or [PY, "-c", f"open({self.flag!r}, 'w').write('x')"]
        p = subprocess.run([PY, "-I", w.SHIM, role, marker, "--"] + prog, env=e, start_new_session=new_session,
                           timeout=30)
        return p.returncode

    def test_a_well_started_child_runs_its_program(self):
        self.assertEqual(self.run_shim(), 0)
        self.assertTrue(os.path.exists(self.flag))

    def test_anything_not_as_started_runs_nothing(self):
        cases = {"another parent start": dict(parent_start=w.start_identity(os.getpid()) + 1),
                 "not its own session": dict(new_session=False),
                 "another marker": dict(marker="other"),
                 "a relative program": dict(prog=["python3", "-c", "pass"]),
                 "an unknown role": dict(role="other")}
        for why, kw in cases.items():
            with self.subTest(why):
                self.assertEqual(self.run_shim(**kw), 125)
                self.assertFalse(os.path.exists(self.flag))

    def test_a_worker_is_not_released_without_its_own_bind(self):
        rec = os.path.join(self.d, "worker.json")
        for why, body in {"no record": None,
                          "another nonce": {"nonce": "b", "state": "running", "spawning_at": time.time()},
                          "bound to another pid": {"nonce": "a", "state": "running", "pid": 1,
                                                   "start_identity": 1, "deadline": time.time() + 99,
                                                   "spawning_at": time.time()},
                          "its startup window passed": {"nonce": "a", "state": "spawning",
                                                        "spawning_at": time.time() - 120}}.items():
            with self.subTest(why):
                if os.path.exists(rec):
                    os.remove(rec)
                if body is not None:
                    json.dump(body, open(rec, "w"))
                env = {"STG04_WORKER": f"{os.path.realpath(rec)}#a", "STG04_WORKER_RECORD": rec}
                self.assertEqual(self.run_shim(role="worker", marker=env["STG04_WORKER"], env=env), 125)
                self.assertFalse(os.path.exists(self.flag))

    def test_the_controller_refuses_to_start_a_child_from_a_second_thread(self):
        th = threading.Thread(target=time.sleep, args=(1.0,))
        th.start()
        try:
            with self.assertRaises(RuntimeError):
                w.shim_argv("enzo", "m", ["/bin/true"], {})
        finally:
            th.join()

    def test_a_changed_shim_is_not_started(self):
        real = w.SHIM_SHA256
        w.SHIM_SHA256 = "0" * 64
        try:
            with self.assertRaises(RuntimeError):
                w.shim_argv("enzo", "m", ["/bin/true"], {})
        finally:
            w.SHIM_SHA256 = real


class BoundCaps(unittest.TestCase):
    """A worker correctly bound, and then out of time: never exec'd."""

    def tearDown(self):
        undo_subreaper()

    def spawn(self, clock, budget, hold_point=None, hold_s=0.0):
        root = tempfile.mkdtemp()
        flag, hold = os.path.join(root, "ran"), os.path.join(root, "hold")
        env = dict(os.environ)
        if hold_point:
            open(hold, "w").close()
            env["STG04_SHIM_HOLD"] = f"{hold_point}:{hold}"
        owner = w.WorkerOwner(root, clock=clock)
        owner.begin("process-0-1-first", 0, budget)
        p = owner.spawn([PY, "-c", f"open({flag!r}, 'w').write('x')"], env=env)
        if hold_point:
            self.assertTrue(wait_for(lambda: os.path.exists(hold + ".at")))
            time.sleep(hold_s)
            os.remove(hold)
        rc = p.wait(timeout=30)
        return rc, os.path.exists(flag), owner

    def test_a_bound_worker_held_past_its_deadline_is_not_execd(self):
        rc, ran, _ = self.spawn(time.time, budget=1.5, hold_point="after-bind", hold_s=2.0)
        self.assertEqual((rc, ran), (125, False))

    def test_a_worker_bound_after_its_startup_window_is_not_released(self):
        shift = [0.0]
        rc, ran, owner = self.spawn(lambda: time.time() - 59.5 + shift[0], budget=10 ** 4,
                                    hold_point="before-bind", hold_s=1.0)
        self.assertEqual((rc, ran), (125, False))

    def test_a_bound_worker_in_time_runs(self):
        rc, ran, _ = self.spawn(time.time, budget=10 ** 4, hold_point="after-bind", hold_s=0.2)
        self.assertEqual((rc, ran), (0, True))


CONTROLLER = textwrap.dedent("""
    import os, sys, time
    sys.path.insert(0, {repo!r})
    from experiments.stg04_3d.driver import worker as w
    owner = w.WorkerOwner({root!r})
    owner.begin("process-0-1-first", 0, 10 ** 4)
    p = owner.spawn([{py!r}, "-c", "open({flag!r}, 'w').write('x')"])
    open({ready!r}, "w").write(str(p.pid))
    time.sleep(60)
""")


class ControllerDeath(unittest.TestCase):
    """The controller dies while its worker is at each point of the shim: the program never
    runs, and nothing of the child is left running."""

    def tearDown(self):
        undo_subreaper()

    def test_a_controller_death_at_any_shim_point_runs_nothing(self):
        for point in ("start", "after-prctl", "before-bind", "after-bind"):
            with self.subTest(point):
                root = tempfile.mkdtemp()
                flag, ready, hold = (os.path.join(root, n) for n in ("ran", "ready", "hold"))
                open(hold, "w").close()
                env = dict(os.environ, STG04_SHIM_HOLD=f"{point}:{hold}")
                ctl = subprocess.Popen([PY, "-c", CONTROLLER.format(repo=REPO, root=root, py=PY, flag=flag,
                                                                    ready=ready)], env=env)
                try:
                    self.assertTrue(wait_for(lambda: os.path.exists(hold + ".at")), "the shim reached its point")
                    child = int(open(hold + ".at").read())
                    ctl.kill()
                    ctl.wait()
                    os.remove(hold)                         # the shim goes on, with no controller
                    self.assertTrue(wait_for(lambda: w.start_identity(child) is None), "the child is gone")
                    time.sleep(0.3)
                    self.assertFalse(os.path.exists(flag), "the program never ran")
                finally:
                    if ctl.poll() is None:
                        ctl.kill()
                        ctl.wait()


if __name__ == "__main__":
    unittest.main()

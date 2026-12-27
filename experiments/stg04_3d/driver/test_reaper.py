"""Overlap step 2b-2, part 1: the shared reaper (driver/reaper.py) against the real topology:
Open MPI's mpirun with two ranks for Enzo's side, a worker-shaped group for the other, both
started through the exec shim. Ranks are synthetic (Python sleepers), labelled as such; the
launcher is the real mpirun. Dots' design answers of Dec 27 06:39 UTC, items 2 and 3."""
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest

from experiments.stg04_3d.driver import reaper as rp
from experiments.stg04_3d.driver import worker as w
from experiments.stg04_3d.driver.test_contain import wait_for
from experiments.stg04_3d.driver.test_worker import undo_subreaper

PY = os.path.realpath(sys.executable)
MPIRUN = shutil.which("mpirun")
RANK = textwrap.dedent("""
    import os, sys, time
    kind = sys.argv[1]
    if kind == "escape" and os.fork() == 0:     # a child that leaves the session, keeping its marker
        os.setsid()                             # (a rank leads its own group, so it forks first)
    elif kind == "clear" and os.fork() == 0:    # a child that leaves and clears its marker
        os.setsid()
        os.execve(sys.executable, [sys.executable, "-c", "import time; time.sleep(60)", "rank.py-clear"], {})
    elif kind == "cross":                       # stays inside, carries the worker's marker too
        os.environ["STG04_WORKER"] = sys.argv[2]
        os.execv(sys.executable, [sys.executable, "-c", "import time; time.sleep(60)", "rank.py-cross"])
    time.sleep(60)
""")
WORKERISH = textwrap.dedent("""
    import os, sys, time
    if os.fork() == 0:                          # a member left behind by its leader
        time.sleep(float(sys.argv[1]))
        os._exit(0)
    time.sleep(float(sys.argv[2]))
""")


@unittest.skipIf(MPIRUN is None, "mpirun is not installed here")
class Topology(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.rank = os.path.join(self.d, "rank.py")
        with open(self.rank, "w") as f:
            f.write(RANK)
        self.wscript = os.path.join(self.d, "workerish.py")
        with open(self.wscript, "w") as f:
            f.write(WORKERISH)
        undo_subreaper()
        self.r = rp.Reaper().open()
        self.procs = []

    def tearDown(self):
        for p in self.procs:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass
        os.system("pkill -9 -f 'rank.py' >/dev/null 2>&1")
        for p in self.procs:
            try:
                p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                pass
        for name in list(self.r.owners):
            self.r.unregister(name)
        self.r.close()
        undo_subreaper()

    def enzo(self, kind="sleep", extra=()):
        marker = os.path.join(self.d, "attempt-001")
        env = dict(os.environ, STG04_ATTEMPT=marker)
        prog = [MPIRUN, "--oversubscribe", "--allow-run-as-root", "-np", "2", PY, self.rank, kind, *extra]
        p = subprocess.Popen(w.shim_argv("enzo", marker, prog, env), env=env, start_new_session=True,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.procs.append(p)
        self.assertTrue(wait_for(lambda: len(self.ranks(p.pid)) == 2), "both ranks are up")
        return p, marker

    def ranks(self, sid):
        out = []
        for n in os.listdir("/proc"):
            if n.isdigit():
                st = rp._status(int(n))
                if st and st[3] == sid and int(n) != sid and st[0] not in ("Z", "X"):
                    env = w._environ(int(n)) or []
                    if any(b"rank.py" in x for x in [open(f"/proc/{n}/cmdline", "rb").read()]):
                        out.append(int(n))
        return out

    def workerish(self, child_s, leader_s):
        marker = f"{self.d}/worker.json#n1"
        env = dict(os.environ, STG04_WORKER=marker)
        env.pop("STG04_ATTEMPT", None)
        p = subprocess.Popen([PY, self.wscript, str(child_s), str(leader_s)], env=env, start_new_session=True)
        self.procs.append(p)
        return p, marker

    def test_mpirun_ranks_are_in_its_session_each_in_a_group_of_its_own(self):
        p, marker = self.enzo()
        for q in self.ranks(p.pid):
            st = rp._status(q)
            self.assertEqual(st[3], p.pid)                 # the session: Enzo's
            self.assertNotEqual(st[2], p.pid)              # the group: not mpirun's
            self.assertIn(f"STG04_ATTEMPT={marker}".encode(), w._environ(q))
        self.r.register("enzo", "session", p.pid, f"STG04_ATTEMPT={marker}")
        s = self.r.scan()
        self.assertEqual(sorted(x for x, _ in s.members["enzo"] if x != p.pid), sorted(self.ranks(p.pid)))
        self.assertEqual((s.escaped, s.ambiguous), ([], []))

    def test_orphaned_ranks_are_stopped_and_reaped_with_the_leader_left_to_its_owner(self):
        p, marker = self.enzo()
        self.r.register("enzo", "session", p.pid, f"STG04_ATTEMPT={marker}")
        ranks = self.ranks(p.pid)
        os.kill(p.pid, signal.SIGKILL)                     # mpirun dies; its ranks are orphans
        self.assertTrue(wait_for(lambda: rp._status(p.pid)[0] == "Z"))
        self.assertTrue(wait_for(lambda: all(rp._status(q)[1] == os.getpid() for q in ranks)),
                        "the ranks reparented to this controller, the subreaper")
        self.assertFalse(self.r.empty("enzo"))
        self.r.stop("enzo")
        self.assertTrue(wait_for(lambda: self.r.reap("enzo") >= 0 and self.r.empty("enzo")))
        self.assertEqual(rp._status(p.pid)[0], "Z")       # the leader: not consumed by the reaper
        self.assertEqual(p.wait(timeout=5), -signal.SIGKILL)   # its own status, for its owner
        self.r.unregister("enzo")

    def test_two_owners_side_by_side_never_cross_in_either_death_order(self):
        for first in ("enzo", "worker"):
            for name in list(self.r.owners):
                self.r.unregister(name)
            with self.subTest(first=first):
                p, marker = self.enzo()
                q, wmark = self.workerish(child_s=0.2, leader_s=0.6 if first == "worker" else 3.0)
                self.r.register("enzo", "session", p.pid, f"STG04_ATTEMPT={marker}")
                self.r.register("worker", "group", q.pid, f"STG04_WORKER={wmark}")
                if first == "enzo":
                    os.kill(p.pid, signal.SIGKILL)
                self.assertTrue(wait_for(lambda: any(st == "Z" for _, st in self.r.scan().members["worker"]
                                                     if _ != q.pid) or self.r.empty("worker"), 5))
                s = self.r.scan()
                self.assertEqual((s.escaped, s.ambiguous), ([], []))
                wz = [x for x, st in s.members["worker"] if st == "Z" and x != q.pid]
                ez = {x for x, _ in s.members["enzo"]}
                self.assertFalse(set(wz) & ez)              # attributed to its own owner only
                self.r.reap("enzo")                         # Enzo's reap leaves the worker's zombies
                for x in wz:
                    self.assertIsNotNone(rp._status(x))
                self.r.reap("worker")
                self.assertTrue(wait_for(lambda: self.r.reap("worker") >= 0 and self.r.empty("worker")))
                self.r.stop("enzo")
                self.assertTrue(wait_for(lambda: self.r.reap("enzo") >= 0 and self.r.empty("enzo")))
                for x in (p, q):
                    try:
                        os.kill(x.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    x.wait(timeout=5)
                self.r.unregister("enzo")
                self.r.unregister("worker")
                self.procs.clear()

    def test_a_rank_that_leaves_with_its_marker_is_an_escape_and_is_stopped(self):
        p, marker = self.enzo("escape")
        self.r.register("enzo", "session", p.pid, f"STG04_ATTEMPT={marker}")
        self.assertTrue(wait_for(lambda: len(self.r.scan().escaped) == 2))
        s = self.r.scan()
        self.assertEqual({o for _, o, _ in s.escaped}, {"enzo"})
        gone = [x for x, _, _ in s.escaped]
        self.r.stop("enzo")
        self.assertTrue(wait_for(lambda: all(rp._status(x) is None or rp._status(x)[0] == "Z" for x in gone)))

    def test_a_cross_marked_member_is_ambiguous_and_nothing_is_signalled(self):
        p, marker = self.enzo("cross", extra=(f"{self.d}/worker.json#n1",))
        q, wmark = self.workerish(child_s=30, leader_s=30)
        self.r.register("enzo", "session", p.pid, f"STG04_ATTEMPT={marker}")
        self.r.register("worker", "group", q.pid, f"STG04_WORKER={wmark}")
        self.assertTrue(wait_for(lambda: len(self.r.scan().ambiguous) >= 2))
        before = sorted(x for x, _ in self.r.scan().members["enzo"])
        with self.assertRaises(rp.Ambiguous):
            self.r.stop("enzo")
        self.assertEqual(sorted(x for x, _ in self.r.scan().members["enzo"]), before)   # all still there

    def test_a_rank_that_leaves_and_clears_its_marker_is_outside_what_a_scan_can_see(self):
        """The contract's limit, stated: a descendant that both leaves its session and clears
        its marker is not found by a scan. The real launch does neither; if yixin's cannot be
        shown to keep that, a containment boundary with recorded membership is needed."""
        p, marker = self.enzo("clear")
        self.r.register("enzo", "session", p.pid, f"STG04_ATTEMPT={marker}")
        time.sleep(1.0)
        s = self.r.scan()
        self.assertEqual(s.escaped, [])                     # not found: the limit, not a pass

    def test_an_unrelated_child_keeps_its_wait_status(self):
        p, marker = self.enzo()
        self.r.register("enzo", "session", p.pid, f"STG04_ATTEMPT={marker}")
        other = subprocess.Popen([PY, "-c", "import sys; sys.exit(7)"], start_new_session=True)
        self.assertTrue(wait_for(lambda: rp._status(other.pid)[0] == "Z"))
        os.kill(p.pid, signal.SIGKILL)
        self.r.stop("enzo")
        self.assertTrue(wait_for(lambda: self.r.reap("enzo") >= 0 and self.r.empty("enzo")))
        self.assertEqual(other.wait(timeout=5), 7)          # never waited for by the reaper

    def test_the_subreaper_setting_is_restored_not_cleared_and_only_with_no_owner_left(self):
        p, marker = self.enzo()
        self.r.register("enzo", "session", p.pid, f"STG04_ATTEMPT={marker}")
        with self.assertRaises(RuntimeError):
            self.r.close()
        os.killpg(p.pid, signal.SIGKILL)
        self.r.stop("enzo")
        p.wait(timeout=5)
        self.r.unregister("enzo")
        self.r.close()
        self.assertFalse(w.is_subreaper())                  # it was off before
        w._subreaper(True)
        r2 = rp.Reaper().open()
        r2.close()
        self.assertTrue(w.is_subreaper())                   # it was on before: still on
        undo_subreaper()


if __name__ == "__main__":
    unittest.main()


class EnzoLaunch(unittest.TestCase):
    """execute_enzo follows the launch's session, not only its group (the measured topology)."""

    def setUp(self):
        self.d = tempfile.mkdtemp()

    def test_a_leader_that_exits_leaving_a_member_in_its_own_group_is_a_stray(self):
        from experiments.stg04_3d.driver import enzo_chunk as ec
        flag = os.path.join(self.d, "child.pid")
        argv = [PY, "-c", "import subprocess; p = subprocess.Popen(['sleep', '30'], process_group=0); "
                          f"open({flag!r}, 'w').write(str(p.pid))"]
        rc = ec.execute_enzo(argv, self.d, timeout=20)
        self.assertEqual(rc, ec.STRAY_RC)                  # its group was empty; its session was not
        child = int(open(flag).read())
        self.assertTrue(wait_for(lambda: rp._status(child) is None or rp._status(child)[0] == "Z"))

    @unittest.skipIf(MPIRUN is None, "mpirun is not installed here")
    def test_real_mpirun_past_its_timeout_leaves_nothing_of_its_session(self):
        from experiments.stg04_3d.driver import enzo_chunk as ec
        rank = os.path.join(self.d, "rank.py")
        with open(rank, "w") as f:
            f.write(RANK)
        pids = []
        argv = [MPIRUN, "--oversubscribe", "--allow-run-as-root", "-np", "2", PY, rank, "sleep"]
        rc = ec.execute_enzo(argv, self.d, timeout=3, on_start=pids.append)
        self.assertEqual(rc, ec.TIMEOUT_RC)
        self.assertTrue(wait_for(lambda: rp.session_gone(pids[0])))

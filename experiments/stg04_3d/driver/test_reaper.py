"""Overlap step 2b-2, part 1: the shared reaper (driver/reaper.py) against the real topology:
Open MPI's mpirun with two ranks for Enzo's side, a worker-shaped group for the other, both
started through the exec shim. Ranks are synthetic (Python sleepers), labelled as such; the
launcher is the real mpirun. Dots' design answers of Dec 27 06:39 UTC, items 2 and 3."""
import json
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
    def note():                                 # the fixture's own record of what it started
        st = open("/proc/self/stat").read()
        start = st[st.rindex(")") + 2:].split()[19]
        open(os.path.join(sys.argv[2], f"child-{os.getpid()}"), "w").write(start)
    if kind in ("escape", "zombie") and os.fork() == 0:  # a child that leaves the session, keeping its marker
        os.setsid()                             # (a rank leads its own group, so it forks first)
        note()
        if kind == "zombie":
            os._exit(0)                         # dies at once: a zombie of the live rank, not ours
        time.sleep(60)
        os._exit(0)
    elif kind == "clear" and os.fork() == 0:    # a child that leaves and clears its marker
        os.setsid()
        note()
        os.execve(sys.executable, [sys.executable, "-c", "import time; time.sleep(60)"], {})
    elif kind == "cross":                       # stays inside, carries the worker's marker too
        os.environ["STG04_WORKER"] = sys.argv[3]
        os.execv(sys.executable, [sys.executable, "-c", "import time; time.sleep(60)"])
    time.sleep(60)
""")
WORKERISH = textwrap.dedent("""
    import os, sys, time
    if os.fork() == 0:                          # a member left behind by its leader
        time.sleep(float(sys.argv[1]))
        os._exit(0)
    time.sleep(float(sys.argv[2]))
""")


def gone_or_zombie(pid):
    st = rp._status(pid)
    return st is None or st[0] == "Z"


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
        """Only this fixture's own processes: each launch's session while its leader is still
        unconsumed (so its number is still its own), and the children it recorded, by identity."""
        for p in self.procs:
            if p.returncode is None:
                rp.stop_session(p.pid)
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except (ProcessLookupError, PermissionError):
                    pass
        for n in os.listdir(self.d):
            if n.startswith("child-"):
                pid, start = int(n[6:]), int(open(os.path.join(self.d, n)).read())
                h = w.pin(pid)
                if h is not None:
                    st = rp._status(pid)
                    if st is not None and st[4] == start:
                        h.send(signal.SIGKILL)
                    h.close()
        for p in self.procs:
            try:
                p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                pass
        for name in list(self.r.owners):
            self.r.unregister(name)
        for _ in range(20):                         # this fixture's escaped zombies, by identity
            for n in os.listdir(self.d):
                if n.startswith("child-"):
                    pid = int(n[6:])
                    st = rp._status(pid)
                    if st is not None and st[0] == "Z" and st[1] == os.getpid() \
                            and st[4] == int(open(os.path.join(self.d, n)).read()):
                        try:
                            os.waitpid(pid, os.WNOHANG)
                        except ChildProcessError:
                            pass
            time.sleep(0.05)
        self.r.close()
        undo_subreaper()

    def enzo(self, kind="sleep", extra=()):
        marker = os.path.join(self.d, "attempt-001")
        env = dict(os.environ, STG04_ATTEMPT=marker)
        prog = [MPIRUN, "--oversubscribe", "--allow-run-as-root", "-np", "2", PY, self.rank, kind, self.d, *extra]
        p = subprocess.Popen(w.shim_argv("enzo", marker, prog, env), env=env, start_new_session=True,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.procs.append(p)
        self.assertTrue(wait_for(lambda: len(self.ranks(p.pid)) == 2), "both ranks are up")
        return p, marker

    def ranks(self, sid):
        out = []
        for pid, state, _ in rp.session_members(sid) or []:
            if pid != sid and state not in ("Z", "X"):
                try:
                    if b"rank.py" in open(f"/proc/{pid}/cmdline", "rb").read() or state:
                        out.append(pid)
                except OSError:
                    pass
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
        self.assertEqual(sorted(x for x, _, _ in s.members["enzo"] if x != p.pid), sorted(self.ranks(p.pid)))
        self.assertEqual((s.escaped, s.ambiguous), ([], []))

    def test_owners_are_disjoint(self):
        p, marker = self.enzo()
        q, wmark = self.workerish(30, 30)
        self.r.register("enzo", "session", p.pid, f"STG04_ATTEMPT={marker}")
        with self.assertRaises(ValueError):
            self.r.register("again", "group", q.pid, f"STG04_ATTEMPT={marker}")   # the same marker
        with self.assertRaises(ValueError):
            self.r.register("worker", "group", p.pid, f"STG04_WORKER={wmark}")    # the same leader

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

    def test_a_pid_replaced_between_scan_and_pin_is_never_signalled(self):
        p, marker = self.enzo()
        self.r.register("enzo", "session", p.pid, f"STG04_ATTEMPT={marker}")
        ranks = self.ranks(p.pid)
        real, seen = self.r.status, []

        def status(pid):                                   # rank 0 "becomes another process"
            st = real(pid)                                 # after its first observation
            if pid == ranks[0] and st is not None:
                seen.append(pid)
                if len(seen) > 1:
                    return st[:4] + (st[4] + 1,)
            return st
        self.r.status = status
        sent = self.r.stop("enzo")
        self.assertNotIn(ranks[0], sent)
        self.assertIn(ranks[1], sent)
        self.assertFalse(gone_or_zombie(ranks[0]))         # the "other" process was not touched

    def test_a_consumed_leader_anchors_nothing_and_nothing_is_signalled(self):
        p, marker = self.enzo()
        self.r.register("enzo", "session", p.pid, f"STG04_ATTEMPT={marker}")
        ranks = self.ranks(p.pid)
        os.kill(p.pid, signal.SIGKILL)
        p.wait(timeout=5)                                  # its status taken: its number may be reused
        with self.assertRaises(rp.Ambiguous):
            self.r.stop("enzo")
        self.assertFalse(self.r.empty("enzo"))
        self.assertTrue(all(not gone_or_zombie(q) for q in ranks))   # not signalled by number
        for q in ranks:                                    # the fixture's own cleanup, by identity
            st = rp._status(q)
            h = w.pin(q)
            if h and st and rp._status(q)[4] == st[4]:
                h.send(signal.SIGKILL)
            if h:
                h.close()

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
                self.assertTrue(wait_for(lambda: any(st == "Z" for x, st, _ in self.r.scan().members["worker"]
                                                     if x != q.pid), 5))
                s = self.r.scan()
                self.assertEqual((s.escaped, s.ambiguous), ([], []))
                wz = [x for x, st, _ in s.members["worker"] if st == "Z" and x != q.pid]
                ez = {x for x, _, _ in s.members["enzo"]}
                self.assertFalse(set(wz) & ez)              # attributed to its own owner only
                self.r.reap("enzo")                         # Enzo's reap leaves the worker's zombies
                for x in wz:
                    self.assertIsNotNone(rp._status(x))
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

    def test_an_escape_is_tracked_through_its_death_and_is_a_breach(self):
        p, marker = self.enzo("escape")
        self.r.register("enzo", "session", p.pid, f"STG04_ATTEMPT={marker}")
        self.assertTrue(wait_for(lambda: len(self.r.scan().escaped) == 2))
        gone = sorted(self.r.owners["enzo"].escapes)
        self.assertTrue(self.r.breached("enzo"))           # a topology failure, whatever follows
        self.r.stop("enzo")
        self.assertTrue(wait_for(lambda: all(gone_or_zombie(x) for x in gone)))
        self.assertFalse(self.r.empty("enzo")) if any(rp._status(x) for x in gone) else None
        self.assertTrue(wait_for(lambda: self.r.reap("enzo") >= 0 and self.r.empty("enzo")))
        self.assertTrue(all(rp._status(x) is None for x in gone))   # reaped, not merely unmarked
        self.assertTrue(self.r.breached("enzo"))

    def test_an_escaped_zombie_of_a_live_rank_keeps_the_owner_open_until_it_is_ours_and_reaped(self):
        p, marker = self.enzo("zombie")
        self.r.register("enzo", "session", p.pid, f"STG04_ATTEMPT={marker}")
        kids = lambda: [int(n[6:]) for n in os.listdir(self.d) if n.startswith("child-")]
        self.assertTrue(wait_for(lambda: len(kids()) == 2))
        self.r.scan()                                      # the escapes may be dead before they are seen:
        for x in kids():                                   # the fixture tells the reaper what it started
            st = rp._status(x)
            if st is not None:
                self.r.owners["enzo"].escapes.add((x, st[4]))
        self.assertTrue(wait_for(lambda: all(gone_or_zombie(x) for x in kids())))
        self.assertTrue(all(rp._status(x)[1] != os.getpid() for x in kids()))   # a rank's zombies, not ours
        self.r.stop("enzo")                                # the ranks die; their zombies come to us
        self.assertTrue(wait_for(lambda: self.r.reap("enzo") >= 0 and self.r.empty("enzo")))
        self.assertTrue(all(rp._status(x) is None for x in kids()))

    def test_a_cross_marked_member_is_ambiguous_and_only_proved_members_are_signalled(self):
        p, marker = self.enzo("cross", extra=(f"{self.d}/worker.json#n1",))
        q, wmark = self.workerish(child_s=30, leader_s=30)
        self.r.register("enzo", "session", p.pid, f"STG04_ATTEMPT={marker}")
        self.r.register("worker", "group", q.pid, f"STG04_WORKER={wmark}")
        self.assertTrue(wait_for(lambda: len(self.r.scan().ambiguous) >= 2))
        amb = [x for x, _ in self.r.scan().ambiguous]
        with self.assertRaises(rp.Ambiguous):
            self.r.stop("worker")                          # the worker's own members are proved
        self.assertTrue(all(not gone_or_zombie(x) for x in amb))   # the ambiguous ones: untouched
        self.assertFalse(self.r.empty("enzo"))

    def test_stopping_the_owner_that_holds_ambiguous_ranks_signals_only_the_proved(self):
        p, marker = self.enzo("cross", extra=(f"{self.d}/worker.json#n1",))
        q, wmark = self.workerish(child_s=30, leader_s=30)
        self.r.register("enzo", "session", p.pid, f"STG04_ATTEMPT={marker}")
        self.r.register("worker", "group", q.pid, f"STG04_WORKER={wmark}")
        self.assertTrue(wait_for(lambda: len(self.r.scan().ambiguous) >= 2))
        amb = sorted(self.r.scan().ambiguous_pids)
        with self.assertRaises(rp.Ambiguous):
            self.r.stop("enzo")                            # mpirun is proved; its ranks are not
        self.assertTrue(wait_for(lambda: rp._status(p.pid)[0] == "Z"))
        time.sleep(0.3)
        self.assertTrue(all(not gone_or_zombie(x) for x in amb))   # the ambiguous ranks: alive
        with self.assertRaises(rp.Ambiguous):
            self.r.stop("worker")                          # the other order: the same
        self.assertTrue(all(not gone_or_zombie(x) for x in amb))
        self.assertTrue(self.r.ambiguous())

    def test_a_marker_that_appears_between_observation_and_pin_is_never_signalled(self):
        p, marker = self.enzo()
        self.r.register("enzo", "session", p.pid, f"STG04_ATTEMPT={marker}")
        ranks = self.ranks(p.pid)
        real, calls = self.r.environ, []

        def environ(pid):
            env = real(pid)
            if pid == ranks[0]:
                calls.append(pid)
                if len(calls) > 1:                         # after the scan, before the signal
                    return (env or []) + [b"STG04_WORKER=/elsewhere#x"]
            return env
        self.r.environ = environ
        with self.assertRaises(rp.Ambiguous):
            self.r.stop("enzo")
        time.sleep(0.3)
        self.assertFalse(gone_or_zombie(ranks[0]))
        self.assertTrue(gone_or_zombie(ranks[1]))

    def test_a_contradiction_seen_only_at_the_proof_is_kept_after_it_clears(self):
        p, marker = self.enzo()
        self.r.register("enzo", "session", p.pid, f"STG04_ATTEMPT={marker}")
        ranks = self.ranks(p.pid)
        real, calls = self.r.environ, []

        def environ(pid):                                  # one contradiction, at the first proof only
            env = real(pid)
            if pid == ranks[0]:
                calls.append(pid)
                if len(calls) == 2:
                    return (env or []) + [b"STG04_WORKER=/elsewhere#x"]
            return env
        self.r.environ = environ
        with self.assertRaises(rp.Ambiguous):
            self.r.stop("enzo", sig=signal.SIGCONT)        # a harmless signal: only who gets it matters
        self.assertEqual(self.r.scan().ambiguous, [])       # it looks clean now
        with self.assertRaises(rp.Ambiguous):
            sent = self.r.stop("enzo")                      # and is still never signalled
        time.sleep(0.3)
        self.assertFalse(gone_or_zombie(ranks[0]))
        self.assertTrue(self.r.ambiguous())
        self.assertFalse(self.r.empty("enzo"))

    def test_an_ambiguity_that_is_gone_still_keeps_the_owner_open(self):
        p, marker = self.enzo("cross", extra=(f"{self.d}/worker.json#n1",))
        q, wmark = self.workerish(child_s=30, leader_s=30)
        self.r.register("enzo", "session", p.pid, f"STG04_ATTEMPT={marker}")
        self.r.register("worker", "group", q.pid, f"STG04_WORKER={wmark}")
        self.assertTrue(wait_for(lambda: len(self.r.scan().ambiguous) >= 2))
        rp.stop_session(p.pid)                             # the fixture removes them itself
        self.assertTrue(wait_for(lambda: self.r.reap("enzo") >= 0 and not self.r.scan().ambiguous))
        self.assertTrue(self.r.ambiguous())
        self.assertFalse(self.r.empty("enzo"))

    def test_a_rank_that_leaves_and_clears_its_marker_is_outside_what_a_scan_can_see(self):
        """The contract's limit, stated: a descendant that both leaves its session and clears
        its marker is not found by a scan. The real launch does neither; if yixin's cannot be
        shown to keep that, a containment boundary with recorded membership is needed."""
        p, marker = self.enzo("clear")
        self.r.register("enzo", "session", p.pid, f"STG04_ATTEMPT={marker}")
        self.assertTrue(wait_for(lambda: len([n for n in os.listdir(self.d) if n.startswith("child-")]) == 2))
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
        self.r.stop("enzo")
        os.killpg(p.pid, signal.SIGKILL)
        self.assertTrue(wait_for(lambda: self.r.reap("enzo") >= 0 and self.r.empty("enzo")))
        p.wait(timeout=5)
        self.r.unregister("enzo")
        self.r.close()
        self.assertFalse(w.is_subreaper())                  # it was off before
        w._subreaper(True)
        r2 = rp.Reaper().open()
        r2.close()
        self.assertTrue(w.is_subreaper())                   # it was on before: still on
        undo_subreaper()
        self.r.open()                                       # for the fixture's own close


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


class EnzoRecovery(unittest.TestCase):
    """The attempt's recovery sees its launch's whole session, across a restart, and fails
    closed on a number it cannot tell apart; an unrelated child keeps its status."""

    def setUp(self):
        self.d = tempfile.mkdtemp()

    def adapter(self, **kw):
        from experiments.stg04_3d.driver import enzo_chunk as ec
        from experiments.stg04_3d.driver.test_enzo_chunk import PH, seg1_text
        return ec.Segment1Enzo(self.d, "/opt/enzo", 2, seg1_text(), PH, final_z=30.0, **kw)

    def test_a_restarted_controller_finds_a_rank_in_its_own_group_by_the_launch_s_session(self):
        flag = os.path.join(self.d, "rank.pid")
        script = ("import os, subprocess, time; p = subprocess.Popen(['sleep', '30'], process_group=0); "
                  f"open({flag!r}, 'w').write(str(p.pid)); time.sleep(30)")
        leader = subprocess.Popen([PY, "-c", script], start_new_session=True,
                                  env={k: v for k, v in os.environ.items() if not k.startswith("STG04_")})
        try:
            self.assertTrue(wait_for(lambda: os.path.exists(flag) and open(flag).read()))
            rank = int(open(flag).read())
            a = self.adapter()                             # a new controller: nothing in memory
            rec = {"pid": leader.pid, "attempt": os.path.join(self.d, "attempt-001")}
            os.makedirs(rec["attempt"], exist_ok=True)
            got = a.owners(rec)
            self.assertIn(rank, got)                       # not its group's, not marked: its session's
        finally:
            rp.stop_session(leader.pid)
            leader.kill()
            leader.wait()

    def test_a_number_the_recovery_cannot_tell_apart_fails_closed(self):
        a = self.adapter(session_members=lambda sid: [(424242, "S", 1)])   # a reused session number
        rec = {"pid": 4242, "attempt": os.path.join(self.d, "attempt-001")}
        os.makedirs(rec["attempt"], exist_ok=True)
        self.assertEqual(a.owners(rec), [424242])          # counted as the launch's: nothing new starts
        self.assertIsNone(self.adapter(session_members=lambda sid: None).owners(rec))   # unlisted: unknown

    def test_an_unrelated_child_keeps_its_status_through_a_launch_and_its_cleanup(self):
        from experiments.stg04_3d.driver import enzo_chunk as ec
        other = subprocess.Popen([PY, "-c", "import sys; sys.exit(9)"], start_new_session=True)
        self.assertTrue(wait_for(lambda: rp._status(other.pid)[0] == "Z"))
        rc = ec.execute_enzo(["/bin/sh", "-c", "sleep 30 & exit 0"], self.d, timeout=10)
        self.assertEqual(rc, ec.STRAY_RC)
        self.assertEqual(other.wait(timeout=5), 9)

    def test_a_relative_launcher_is_refused_before_anything_starts(self):
        from experiments.stg04_3d.driver import enzo_chunk as ec
        with self.assertRaises(ValueError):
            ec.execute_enzo(["mpirun", "-np", "2", "/bin/true"], self.d, timeout=10)
        self.assertFalse(os.path.exists(os.path.join(self.d, "enzo.log")))


class FakeTable(unittest.TestCase):
    """The reaper's bookkeeping on a process table it is given: one pid, two identities."""

    def setUp(self):
        self.proc = tempfile.mkdtemp()
        self.table, self.envs = {}, {}
        self.r = rp.Reaper(proc=self.proc, status=lambda pid: self.table.get(pid),
                           environ=lambda pid: self.envs.get(pid, []))
        self.r.open_ = True
        me = os.getpid()

        class Pin:
            def __init__(self):
                self.sent = []

            def send(self, sig):
                self.sent.append(sig)
                return True

            def close(self):
                pass
        self.pins = {}

        def pin(pid):
            self.pins.setdefault(pid, Pin())
            return self.pins[pid]
        self.real_pin, w.pin = w.pin, pin
        self.me = me
        self.put(100, "S", me, 100, 100, 1)                # Enzo's leader
        self.put(200, "S", me, 200, 200, 2)                # the worker's leader
        o = rp.Owner("enzo", "session", 100, b"STG04_ATTEMPT=/a", pin(100), 1)
        v = rp.Owner("worker", "group", 200, b"STG04_WORKER=/w#n", pin(200), 2)
        self.r.owners = {"enzo": o, "worker": v}

    def tearDown(self):
        w.pin = self.real_pin

    def put(self, pid, state, ppid, pgid, sid, start, env=None):
        os.makedirs(os.path.join(self.proc, str(pid)), exist_ok=True)
        self.table[pid] = (state, ppid, pgid, sid, start)
        if env is not None:
            self.envs[pid] = env

    def drop(self, pid):
        self.table.pop(pid, None)
        os.rmdir(os.path.join(self.proc, str(pid)))

    def test_a_pid_reused_by_a_second_escape_is_its_own_identity(self):
        self.put(300, "S", 1, 300, 300, 5, [b"STG04_ATTEMPT=/a"])     # escape one
        self.r.scan()
        self.drop(300)                                     # gone
        self.put(300, "S", 1, 300, 300, 9, [b"STG04_ATTEMPT=/a"])     # the same pid: escape two
        self.r.scan()
        self.assertEqual(self.r.owners["enzo"].escapes, {(300, 5), (300, 9)})
        self.assertFalse(self.r.empty("enzo"))             # the live second one keeps it open
        self.assertEqual(self.r.stop("enzo"), [100, 300])  # and is signalled, by its own identity
        self.drop(300)
        self.assertTrue(self.r.empty("enzo"))
        self.assertTrue(self.r.breached("enzo"))

    def test_no_registered_leader_is_ever_waited_for(self):
        self.r.owners["enzo"].escapes.add((200, 2))        # history naming the worker's leader
        self.put(200, "Z", self.me, 200, 200, 2)
        waited = []
        real, os.waitpid = os.waitpid, lambda pid, opt: waited.append(pid) or (0, 0)
        try:
            self.r.reap("enzo")
            self.r.reap("worker")
        finally:
            os.waitpid = real
        self.assertNotIn(200, waited)
        self.assertNotIn(100, waited)


class SequentialAnchor(unittest.TestCase):
    """execute_enzo's own cleanup: nothing is signalled without a held leader, and a cleanup
    that cannot be proved is an error that leaves the attempt open."""

    def setUp(self):
        self.d = tempfile.mkdtemp()

    def test_a_leader_whose_status_was_taken_elsewhere_is_never_signalled(self):
        from experiments.stg04_3d.driver import enzo_chunk as ec
        p = subprocess.Popen(["/bin/sleep", "30"], start_new_session=True)
        p.stg04_start = w.start_identity(p.pid)
        os.kill(p.pid, signal.SIGKILL)
        os.waitpid(p.pid, 0)                               # consumed, not by its Popen
        sent = []
        real = os.killpg
        os.killpg = lambda pg, sig: sent.append((pg, sig))
        try:
            self.assertFalse(ec._kill_group(p, grace=0.1))
        finally:
            os.killpg = real
        self.assertEqual(sent, [])
        with self.assertRaises(ec.CleanupIncomplete):
            ec._exited_nowait(p.pid)
        p.returncode = -9

    def test_a_cleanup_that_cannot_be_proved_raises_and_leaves_the_leader_unconsumed(self):
        from experiments.stg04_3d.driver import enzo_chunk as ec
        pids = []
        real, grace = rp.session_gone, ec.TERM_GRACE_S
        rp.session_gone = lambda *a, **k: False            # the listing never proves it gone
        ec.TERM_GRACE_S = 0.2
        try:
            with self.assertRaises(ec.CleanupIncomplete):
                ec.execute_enzo(["/bin/sh", "-c", "exit 0"], self.d, timeout=10, on_start=pids.append)
        finally:
            rp.session_gone, ec.TERM_GRACE_S = real, grace
        self.assertIsNotNone(os.waitid(os.P_PID, pids[0], os.WEXITED | os.WNOHANG | os.WNOWAIT))
        held = [x for x in ec._UNSETTLED if x.pid == pids[0]]
        self.assertEqual(len(held), 1)                     # kept, so nothing takes its status
        held[0].wait()                                     # the fixture's own leader, taken now
        ec._UNSETTLED.remove(held[0])

    def test_a_rank_in_its_own_group_that_exits_first_is_an_ordinary_end(self):
        from experiments.stg04_3d.driver import enzo_chunk as ec
        argv = [PY, "-c", "import subprocess; subprocess.run(['sleep', '0.2'], process_group=0)"]
        self.assertEqual(ec.execute_enzo(argv, self.d, timeout=20), 0)


class Containment(unittest.TestCase):
    """An unproved cleanup is a containment pause at every caller: staged inputs stay, nothing
    is retried, reloaded, launched or closed before reconcile proves the owner gone (Dots,
    Dec 27 07:51 UTC, item 2)."""

    def setUp(self):
        self.d = tempfile.mkdtemp()

    def test_a_restart_check_passes_the_pause_up_and_keeps_its_staged_inputs(self):
        from experiments.stg04_3d.driver import chain, enzo_verify as ev
        from experiments.stg04_3d.driver.test_run_and_verify import FAKE_H5PY, enzo_like_dump

        def unproved(argv, cwd, timeout=None, on_start=None):
            raise chain.CleanupIncomplete("the reload could not be proved gone")
        p = enzo_like_dump(self.d, 3, 40, 61.0)
        scratch = os.path.join(self.d, "s")
        with self.assertRaises(chain.CleanupIncomplete):
            ev.restart_check("/enzo", 8, p, scratch, unproved, FAKE_H5PY, free_bytes=lambda q: 1 << 40,
                             deadline=lambda: 5.0, clock=lambda: 0.0, schema_kw={})
        staged = [os.path.join(r, f) for r, _, fs in os.walk(scratch) for f in fs]
        self.assertTrue(any(os.stat(f).st_nlink > 1 for f in staged))   # the dump's links, kept

    def test_a_reload_is_refused_while_an_earlier_one_is_unproved(self):
        from experiments.stg04_3d.driver import chain, enzo_chunk as ec
        from experiments.stg04_3d.driver.test_enzo_chunk import PH, seg1_text
        a = ec.Segment1Enzo(self.d, "/opt/enzo", 2, seg1_text(), PH, final_z=30.0, clock=time.time)
        att = os.path.join(self.d, "attempt-001")
        os.makedirs(att)
        a._inflight(attempt=att, state="exited", started=time.time(), deadline=time.time() + 60, pid=None)
        calls = []

        def unproved(argv, cwd, timeout=None, on_start=None, marker=None):
            calls.append(argv)
            raise chain.CleanupIncomplete("the first reload could not be proved gone")
        run = a.reload_execute(unproved)
        with self.assertRaises(chain.CleanupIncomplete):
            run(["/bin/true"], self.d, timeout=5)
        self.assertEqual(a._inflight()["state"], "unsettled")
        with self.assertRaises(chain.CleanupIncomplete):
            run(["/bin/true"], self.d, timeout=5)           # the retry: refused before any launch
        self.assertEqual(len(calls), 1)
        self.assertFalse(a.close_attempt())                 # the record stays for reconcile
        self.assertTrue(os.path.exists(os.path.join(self.d, ec.INFLIGHT)))

    def test_an_unproved_record_moves_on_only_through_reconcile_with_its_proof(self):
        from experiments.stg04_3d.driver import enzo_chunk as ec
        from experiments.stg04_3d.driver.test_enzo_chunk import PH, seg1_text
        a = ec.Segment1Enzo(self.d, "/opt/enzo", 2, seg1_text(), PH, final_z=30.0, clock=time.time,
                            session_members=lambda sid: [])
        att = os.path.join(self.d, "attempt-001")
        os.makedirs(att)
        a._inflight(attempt=att, state="unsettled", unsettled="unproved", started=time.time(),
                    deadline=time.time() + 60, pid=None)
        self.assertFalse(a.close_attempt())
        got = a.reconcile()                                 # nothing of it is found: interrupted
        self.assertEqual(got["state_found"], "unsettled")
        self.assertTrue(a.close_attempt())

    def test_a_reconcile_that_cannot_list_the_session_pauses(self):
        from experiments.stg04_3d.driver import chain, enzo_chunk as ec
        from experiments.stg04_3d.driver.test_enzo_chunk import PH, seg1_text
        a = ec.Segment1Enzo(self.d, "/opt/enzo", 2, seg1_text(), PH, final_z=30.0, clock=time.time,
                            session_members=lambda sid: None)
        att = os.path.join(self.d, "attempt-001")
        os.makedirs(att)
        a._inflight(attempt=att, state="unsettled", unsettled="unproved", started=time.time(),
                    deadline=time.time() + 60, pid=4242)
        with self.assertRaises(chain.StopRun):
            a.reconcile()

    def test_a_segment2_verification_does_not_retry_over_an_unproved_cleanup(self):
        from experiments.stg04_3d.driver import chain
        from experiments.stg04_3d.driver import test_segment2 as ts
        calls = []

        def unproved(p):
            calls.append(p)
            raise chain.CleanupIncomplete("a reload under the verifier could not be proved gone")

        class Case(ts.Base):
            def runTest(self):
                pass
        c = Case()
        c.setUp()
        try:
            r = c.started(ts.FakeEnzo([["sample"]]), verify=unproved)
            with self.assertRaises(chain.CleanupIncomplete):
                r.step()
            self.assertEqual(len(calls), 1)                 # no second try of the same dump
            self.assertEqual(r.verified, {})
        finally:
            c.tearDown()

    def staged(self, root, second):
        """A first chunk to restart from, then a second (restart) call that does `second`."""
        from experiments.stg04_3d.driver import enzo_chunk as ec
        from experiments.stg04_3d.driver import test_enzo_chunk as te
        fake = te.FakeEnzo([[(3, 40, 61.0, "data")]])
        calls, marks = [], []

        def execute(argv, cwd, timeout=None, on_start=None):
            calls.append(cwd)
            if len(calls) == 1:
                return fake(argv, cwd, timeout=timeout, on_start=on_start)
            on_start(4243)
            return second(marks)
        a = ec.Segment1Enzo(root, "/opt/enzo", 8, te.seg1_text(), te.PH, final_z=30.0, execute=execute,
                            clock=lambda: 100.0, alive=lambda pid, b: False, group_alive=lambda pid: False,
                            marked=lambda m: list(marks))
        first = a.invoke(None, 86400.0)
        self.assertTrue(a.close_attempt())
        return a, first.dumps[0][2], calls

    def test_an_unproved_restart_keeps_its_staged_links_and_launches_nothing_more(self):
        from experiments.stg04_3d.driver import chain

        def typed(marks):
            raise chain.CleanupIncomplete("the restart could not be proved gone")

        def owners_left(marks):
            marks.append(4243)                             # Enzo exits 0, a marked process remains
            return 0
        for second in (typed, owners_left):
            with self.subTest(second.__name__):
                root = tempfile.mkdtemp()
                a, resume, calls = self.staged(root, second)
                with self.assertRaises(chain.CleanupIncomplete):
                    a.invoke(resume, 3600.0)
                d2 = calls[1]
                staged = [os.path.join(r, f) for r, _, fs in os.walk(os.path.join(d2, "DD0003")) for f in fs]
                linked = [f for f in staged if os.stat(f).st_nlink > 1]
                self.assertEqual(len(linked), 4)           # the dump's data files: still linked in place
                self.assertTrue(os.path.exists(os.path.join(d2, "DD0003", "DD0003")))   # and its parameter copy
                self.assertEqual(a._inflight()["state"], "unsettled")
                with self.assertRaises(Exception):
                    a.invoke(resume, 3600.0)               # refused: an attempt is open
                self.assertEqual(len(calls), 2)
                self.assertFalse(a.close_attempt())

    def test_a_cleanup_that_fails_during_a_launch_error_is_the_pause_and_keeps_the_handle(self):
        from experiments.stg04_3d.driver import chain, enzo_chunk as ec
        real = ec._kill_group

        def broken(p, grace=None):
            raise OSError("the scan failed")
        pids = []

        def fail(pid):
            pids.append(pid)
            raise RuntimeError("recording the pid failed")
        ec._kill_group = broken
        try:
            with self.assertRaises(chain.CleanupIncomplete) as e:
                ec.execute_enzo(["/bin/sleep", "30"], self.d, timeout=10, on_start=fail)
        finally:
            ec._kill_group = real
        self.assertIsInstance(e.exception.__cause__, RuntimeError)   # the original cause, chained
        held = [x for x in ec._UNSETTLED if x.pid == pids[0]]
        self.assertEqual(len(held), 1)
        held[0].kill()                                     # the fixture's own process, by its handle
        held[0].wait()
        ec._UNSETTLED.remove(held[0])


class DeferredCharge(unittest.TestCase):
    """A containment pause defers the attempt's charge and close to reconcile, which charges the
    whole interval once (Dots, Dec 27 08:12 UTC, item 2)."""

    def test_segment1_charges_an_unproved_attempt_once_at_reconcile(self):
        from experiments.stg04_3d.driver import chain, enzo_chunk as ec
        from experiments.stg04_3d.driver import test_enzo_chunk as te
        from experiments.stg04_3d.driver.segment1 import Segment1Runner
        root = tempfile.mkdtemp()
        t, marks, charges, closes = [100.0], [], [], []
        fake = te.FakeEnzo([[(2, 90, 30.0, "data")]])
        n = [0]

        def execute(argv, cwd, timeout=None, on_start=None):
            n[0] += 1
            if n[0] == 1:
                on_start(4242)
                marks.append(4242)
                t[0] += 50.0
                raise chain.CleanupIncomplete("the chunk could not be proved gone")
            return fake(argv, cwd, timeout=timeout, on_start=on_start)
        a = ec.Segment1Enzo(root, "/opt/enzo", 8, te.seg1_text(), te.PH, final_z=30.0, execute=execute,
                            clock=lambda: t[0], alive=lambda pid, b: False, group_alive=lambda pid: False,
                            marked=lambda m: list(marks))

        def close():
            closes.append(t[0])
            return a.close_attempt()

        def pause(why):
            raise chain.StopRun(why)
        from experiments.stg04_3d.driver import fixture_tries as ft
        tries = ft.make(lambda: t[0], 36 * 3600.0, charges=charges)
        run = Segment1Runner(invoke=a.invoke, verify=lambda n: True, delete=lambda n: True, gate=lambda: None,
                             pause=pause, clock=lambda: t[0], tries=tries,
                             bind_try=lambda k: setattr(a, "try_key", k), prove_gone=a.proved_gone, scan=a.scan, close_attempt=close,
                             reconcile=a.reconcile, select_endpoint=a.select_endpoint,
                             current_attempt=a.current_attempt)
        with self.assertRaises(chain.CleanupIncomplete):
            run.write()
        self.assertEqual((charges, closes), ([], []))      # nothing settled or closed at the pause
        rec = a._inflight()
        self.assertEqual((rec["state"], rec["try"]), ("unsettled", "s1/try-0"))
        self.assertEqual(tries.ledger.interval("s1/try-0")["end"], None)   # open, with its own start
        t[0] = 900.0                                       # later: the launch is proved gone
        marks.clear()
        try:
            run.write()
        except chain.StopRun:
            pass
        iv = tries.ledger.interval("s1/try-0")
        self.assertEqual((iv["start"], iv["end"]), (100.0, 900.0))   # the whole interval, from the try's start
        self.assertEqual(charges[0], 800.0)                # settled once, by reconcile

    def test_segment2_defers_a_pause_raised_under_its_verifier(self):
        from experiments.stg04_3d.driver import chain, enzo_chunk as ec
        from experiments.stg04_3d.driver import test_segment2 as ts
        charges = []

        class Case(ts.Base):
            def runTest(self):
                pass
        c = Case()
        c.setUp()
        try:
            state = {"pause": True}

            def verify(p):
                if state["pause"]:
                    raise chain.CleanupIncomplete("a reload under the verifier could not be proved gone")
                return ec.hashes(p)
            r = c.started(ts.FakeEnzo([["sample"], ["sample"]]), verify=verify,
                          charge=lambda s, key: charges.append((key, s)) or True)
            with self.assertRaises(chain.CleanupIncomplete):
                r.step()
            att = r.adapter_for(len(r.done)).current_attempt()
            self.assertIsNotNone(att)                      # not closed
            self.assertEqual([k for k, _ in charges if k == att], [])   # not charged
            state["pause"] = False
            try:
                r.step()                                   # reconcile first, then onwards
            except chain.StopRun:
                pass
            keyed = [s for k, s in charges if k == att]
            self.assertEqual(len(keyed), 1)                # once
            done = json.load(open(os.path.join(att, "attempt.json")))
            self.assertEqual(keyed[0], done["charge_s"])
            self.assertEqual(done["charge_s"], done["reconciled"] - done["charge_from"])
        finally:
            c.tearDown()

class ReloadProof(unittest.TestCase):
    """A reload's ordinary error proves its owners gone before anything is unlinked or retried,
    and no reload starts while the attempt is not proved clear (Dots, Dec 27 08:36 UTC, item 1)."""

    def test_an_ordinary_reload_error_proves_its_owners_before_the_check_unlinks(self):
        from experiments.stg04_3d.driver import chain, enzo_chunk as ec, enzo_verify as ev
        from experiments.stg04_3d.driver.test_enzo_chunk import PH, seg1_text
        from experiments.stg04_3d.driver.test_run_and_verify import FAKE_H5PY, enzo_like_dump
        for after in ([4243], None):                       # a marked survivor, or a scan that fails
            with self.subTest(after=after):
                d = tempfile.mkdtemp()
                seen = {"now": []}
                a = ec.Segment1Enzo(d, "/opt/enzo", 2, seg1_text(), PH, final_z=30.0, clock=time.time,
                                    alive=lambda pid, b: False, group_alive=lambda pid: False,
                                    session_members=lambda sid: [], marked=lambda m: seen["now"])
                att = os.path.join(d, "attempt-001")
                os.makedirs(att)
                a._inflight(attempt=att, state="exited", started=time.time(), deadline=time.time() + 60,
                            pid=None)
                calls = []

                def failing(argv, cwd, timeout=None, on_start=None, marker=None):
                    calls.append(argv)
                    seen["now"] = after
                    raise RuntimeError("the reload failed")
                p = enzo_like_dump(d, 3, 40, 61.0)
                scratch = os.path.join(d, "s")
                with self.assertRaises(chain.CleanupIncomplete) as e:
                    ev.restart_check("/enzo", 8, p, scratch, a.reload_execute(failing), FAKE_H5PY,
                                     free_bytes=lambda q: 1 << 40, deadline=lambda: 5.0,
                                     clock=lambda: 0.0, schema_kw={})
                self.assertIsInstance(e.exception.__cause__, RuntimeError)   # the original cause
                self.assertEqual(a._inflight()["state"], "unsettled")
                staged = [os.path.join(r, f) for r, _, fs in os.walk(scratch) for f in fs]
                self.assertTrue(any(os.stat(f).st_nlink > 1 for f in staged))   # links kept
                self.assertEqual(len(calls), 1)            # no retry
                self.assertFalse(a.close_attempt())

    def test_a_reload_is_refused_while_the_attempt_is_not_proved_clear(self):
        from experiments.stg04_3d.driver import chain, enzo_chunk as ec
        from experiments.stg04_3d.driver.test_enzo_chunk import PH, seg1_text
        for before in ([4242], None):                      # a live process of the attempt, or no list
            with self.subTest(before=before):
                d = tempfile.mkdtemp()
                a = ec.Segment1Enzo(d, "/opt/enzo", 2, seg1_text(), PH, final_z=30.0, clock=time.time,
                                    alive=lambda pid, b: False, group_alive=lambda pid: False,
                                    session_members=lambda sid: [], marked=lambda m: before)
                att = os.path.join(d, "attempt-001")
                os.makedirs(att)
                a._inflight(attempt=att, state="exited", started=time.time(), deadline=time.time() + 60,
                            pid=None)
                calls = []
                run = a.reload_execute(lambda argv, cwd, timeout=None, on_start=None, marker=None:
                                       calls.append(argv) or 0)
                with self.assertRaises(chain.CleanupIncomplete):
                    run(["/bin/true"], d, timeout=5)
                self.assertEqual((calls, a._inflight()["state"]), ([], "unsettled"))


class FailedDeferral(unittest.TestCase):
    """A failed write while deferring the charge leaves the attempt uncharged and open (Dots,
    Dec 27 08:36 UTC, item 2)."""

    def test_segment2_neither_charges_nor_closes_when_the_deferral_cannot_be_written(self):
        from experiments.stg04_3d.driver import chain, enzo_chunk as ec
        from experiments.stg04_3d.driver import test_segment2 as ts
        charges, closes = [], []

        class Case(ts.Base):
            def runTest(self):
                pass
        c = Case()
        c.setUp()
        real_defer, real_close = ec.Segment1Enzo.defer_charge, ec.Segment1Enzo.close_attempt

        def broken(self, t0):
            raise OSError("the record could not be written")

        def close(self):
            closes.append(1)
            return real_close(self)
        try:
            def verify(p):
                raise chain.CleanupIncomplete("a reload under the verifier could not be proved gone")
            r = c.started(ts.FakeEnzo([["sample"]]), verify=verify,
                          charge=lambda s, key: charges.append((key, s)) or True)
            ec.Segment1Enzo.defer_charge, ec.Segment1Enzo.close_attempt = broken, close
            with self.assertRaises(chain.CleanupIncomplete) as e:   # the typed pause, kept (08:57 UTC)
                r.step()
            self.assertIn("could not be recorded", str(e.exception))
            self.assertEqual((charges, closes), ([], []))  # no charge, no close
            self.assertIsNotNone(r.adapter_for(len(r.done)).current_attempt())   # still open
        finally:
            ec.Segment1Enzo.defer_charge, ec.Segment1Enzo.close_attempt = real_defer, real_close
            c.tearDown()


class FailedRecordWrite(unittest.TestCase):
    """The containment pause stands, in the running controller, when writing its own record
    fails (Dots, Dec 27 08:57 UTC)."""

    def adapter(self, d, marked):
        from experiments.stg04_3d.driver import enzo_chunk as ec
        from experiments.stg04_3d.driver.test_enzo_chunk import PH, seg1_text
        a = ec.Segment1Enzo(d, "/opt/enzo", 2, seg1_text(), PH, final_z=30.0, clock=time.time,
                            alive=lambda pid, b: False, group_alive=lambda pid: False,
                            session_members=lambda sid: [], marked=marked)
        att = os.path.join(d, "attempt-001")
        os.makedirs(att)
        a._inflight(attempt=att, state="exited", started=time.time(), deadline=time.time() + 60, pid=None)
        real = a._inflight

        def failing(**kw):
            if "unsettled" in kw:
                raise OSError("the volume refused the write")
            return real(**kw)
        a._inflight = failing
        self.addCleanup(lambda: setattr(a, "held_unsettled", None))
        return a

    def test_a_restart_check_keeps_the_pause_when_its_record_cannot_be_written(self):
        from experiments.stg04_3d.driver import chain, enzo_verify as ev
        from experiments.stg04_3d.driver.test_run_and_verify import FAKE_H5PY, enzo_like_dump

        def ordinary(argv, cwd, timeout=None, on_start=None, marker=None):
            seen["now"] = after
            raise RuntimeError("the reload failed")

        def typed(argv, cwd, timeout=None, on_start=None, marker=None):
            raise chain.CleanupIncomplete("the reload could not be proved gone")
        for name, ex, after in (("ordinary, survivor", ordinary, [4243]), ("ordinary, no list", ordinary, None),
                                ("typed", typed, [])):
            with self.subTest(name):
                d = tempfile.mkdtemp()
                seen = {"now": []}
                a = self.adapter(d, lambda m: seen["now"])
                calls = []

                def counted(*args, **kw):
                    calls.append(1)
                    return ex(*args, **kw)
                p = enzo_like_dump(d, 3, 40, 61.0)
                scratch = os.path.join(d, "s")
                run = a.reload_execute(counted)
                with self.assertRaises(chain.CleanupIncomplete) as e:
                    ev.restart_check("/enzo", 8, p, scratch, run, FAKE_H5PY, free_bytes=lambda q: 1 << 40,
                                     deadline=lambda: 5.0, clock=lambda: 0.0, schema_kw={})
                self.assertIn("could not be written", str(e.exception))
                self.assertIsNotNone(e.exception.__cause__)          # the original error, kept
                staged = [os.path.join(r, f) for r, _, fs in os.walk(scratch) for f in fs]
                self.assertTrue(any(os.stat(f).st_nlink > 1 for f in staged))   # links kept
                self.assertNotEqual(a._inflight()["state"], "unsettled")   # the write did fail
                seen["now"] = []                                     # even with nothing left now:
                with self.assertRaises(chain.CleanupIncomplete):
                    run(["/bin/true"], d, timeout=5)                 # no second reload
                self.assertEqual(len(calls), 1)
                self.assertFalse(a.close_attempt())                  # no close
                from experiments.stg04_3d.driver.segment1 import OpenAttempt
                os.remove(a._inflight_path())                        # even with no record at all,
                with self.assertRaises(OpenAttempt):                 # no new launch on this root
                    a.invoke(None, 3600.0)

    def test_segment1_keeps_the_pause_when_its_partials_cannot_be_recorded(self):
        from experiments.stg04_3d.driver import chain
        from experiments.stg04_3d.driver.segment1 import Segment1Runner
        charges, closes = [], []
        att = [None]

        launched = [False]

        def invoke(resume, interval):
            att[0] = "/x/attempt-001"                          # the launch made its record
            launched[0] = True
            raise chain.CleanupIncomplete("the chunk could not be proved gone")

        def scan():
            raise OSError("the volume cannot be listed")
        journal_calls = []

        def journal(rec):
            journal_calls.append(1)
            if launched[0]:                                    # every note after the pause fails
                raise OSError("the journal could not be written")

        def pause(why):
            raise chain.StopRun(why)
        for broken in ("partials", "deferral"):
            with self.subTest(broken):
                from experiments.stg04_3d.driver import fixture_tries as ft
                journal_calls.clear()
                att[0], launched[0] = None, False
                run = Segment1Runner(invoke=invoke, verify=lambda n: True, delete=lambda n: True,
                                     gate=lambda: None, pause=pause, clock=lambda: 100.0,
                                     tries=ft.make(lambda: 100.0, 36 * 3600.0, charges=charges),
                                     scan=scan if broken == "partials" else (lambda: []),
                                     close_attempt=lambda: closes.append(1) or True,
                                     reconcile=lambda: None, select_endpoint=lambda *a: None,
                                     current_attempt=lambda: att[0], journal=journal)
                run.tries.save = run._save
                with self.assertRaises(chain.CleanupIncomplete) as e:
                    run.write()
                self.assertIn("could not be recorded", str(e.exception))
                self.assertEqual((charges, closes), ([], []))

    def test_a_chunk_keeps_the_pause_and_its_links_when_its_record_cannot_be_written(self):
        from experiments.stg04_3d.driver import chain

        def typed(marks):
            raise chain.CleanupIncomplete("the restart could not be proved gone")

        def owners_left(marks):
            marks.append(4243)
            return 0
        for second in (typed, owners_left):
            with self.subTest(second.__name__):
                root = tempfile.mkdtemp()
                a, resume, calls = Containment.staged(self, root, second)
                self.addCleanup(lambda: setattr(a, "held_unsettled", None))
                real = a._inflight

                def failing(**kw):
                    if "unsettled" in kw:
                        raise OSError("the volume refused the write")
                    return real(**kw)
                a._inflight = failing
                with self.assertRaises(chain.CleanupIncomplete) as e:
                    a.invoke(resume, 3600.0)
                self.assertIn("could not be written", str(e.exception))
                d2 = calls[1]
                staged = [os.path.join(r, f) for r, _, fs in os.walk(os.path.join(d2, "DD0003")) for f in fs]
                self.assertEqual(len([f for f in staged if os.stat(f).st_nlink > 1]), 4)   # links kept
                self.assertFalse(a.close_attempt())
                self.assertEqual(len(calls), 2)


class HoldOverMissingRecord(unittest.TestCase):
    """The hold dominates a missing or unreadable record at every caller boundary (Dots, Dec 27
    09:17 UTC)."""

    def adapter(self, d):
        from experiments.stg04_3d.driver import enzo_chunk as ec
        from experiments.stg04_3d.driver.test_enzo_chunk import PH, seg1_text
        a = ec.Segment1Enzo(d, "/opt/enzo", 2, seg1_text(), PH, final_z=30.0, clock=time.time,
                            alive=lambda pid, b: False, group_alive=lambda pid: False,
                            session_members=lambda sid: [], marked=lambda m: [])
        self.addCleanup(lambda: setattr(a, "held_unsettled", None))
        return a

    def opened(self, a, d):
        att = os.path.join(d, "attempt-001")
        os.makedirs(att, exist_ok=True)
        a._inflight(attempt=att, state="exited", started=time.time(), deadline=time.time() + 60, pid=None)

    def test_a_second_adapter_over_the_root_sees_the_hold_with_the_record_missing_or_corrupt(self):
        from experiments.stg04_3d.driver import chain, enzo_chunk as ec
        from experiments.stg04_3d.driver.segment1 import OpenAttempt
        for record in ("missing", "corrupt", "clean"):
            with self.subTest(record):
                d = tempfile.mkdtemp()
                a = self.adapter(d)
                self.opened(a, d)
                with self.assertRaises(chain.CleanupIncomplete):
                    a._unsettle("a launch was not proved gone")
                if record == "missing":
                    os.remove(a._inflight_path())
                elif record == "corrupt":
                    with open(a._inflight_path(), "w") as f:
                        f.write("{not json")
                else:
                    a._inflight(state="exited", unsettled=None)   # the record says nothing is wrong
                b = self.adapter(d)                       # another adapter, the same root
                calls = []
                run = b.reload_execute(lambda argv, cwd, timeout=None, on_start=None, marker=None:
                                       calls.append(argv) or 0)
                with self.assertRaises(chain.CleanupIncomplete):
                    run(["/bin/true"], d, timeout=5)
                self.assertEqual(calls, [])
                self.assertFalse(b.close_attempt())
                with self.assertRaises(chain.StopRun) if record != "clean" else _nothing():
                    b.reconcile()                         # missing or corrupt: a stop, never "none open"
                if record != "clean":
                    with self.assertRaises(chain.CleanupIncomplete):
                        b.current_attempt()               # never None while held
                    with self.assertRaises((OpenAttempt, chain.CleanupIncomplete)):
                        b.invoke(None, 3600.0)
                    self.assertIsNotNone(b.held_unsettled)

    def test_a_reload_without_a_readable_record_is_the_pause(self):
        from experiments.stg04_3d.driver import chain
        for record in ("missing", "corrupt", "no attempt"):
            with self.subTest(record):
                d = tempfile.mkdtemp()
                a = self.adapter(d)
                if record == "corrupt":
                    with open(a._inflight_path(), "w") as f:
                        f.write("{not json")
                elif record == "no attempt":
                    a._inflight(state="exited")
                calls = []
                run = a.reload_execute(lambda argv, cwd, timeout=None, on_start=None, marker=None:
                                       calls.append(argv) or 0)
                with self.assertRaises(chain.CleanupIncomplete):
                    run(["/bin/true"], d, timeout=5)
                self.assertEqual(calls, [])
                self.assertIsNotNone(a.held_unsettled)
                self.assertFalse(a.close_attempt())

    def test_a_restart_check_without_a_record_keeps_its_links_and_counts_no_miss(self):
        from experiments.stg04_3d.driver import chain, enzo_verify as ev
        from experiments.stg04_3d.driver.test_run_and_verify import FAKE_H5PY, enzo_like_dump
        d = tempfile.mkdtemp()
        a = self.adapter(d)
        calls = []
        p = enzo_like_dump(d, 3, 40, 61.0)
        scratch = os.path.join(d, "s")
        with self.assertRaises(chain.CleanupIncomplete):
            ev.restart_check("/enzo", 8, p, scratch, a.reload_execute(
                lambda argv, cwd, timeout=None, on_start=None, marker=None: calls.append(1) or 0),
                FAKE_H5PY, free_bytes=lambda q: 1 << 40, deadline=lambda: 5.0, clock=lambda: 0.0,
                schema_kw={})
        staged = [os.path.join(r, f) for r, _, fs in os.walk(scratch) for f in fs]
        self.assertTrue(any(os.stat(f).st_nlink > 1 for f in staged))   # links kept
        self.assertEqual(calls, [])

    def test_segment1_charges_and_closes_nothing_for_a_pause_with_no_attempt_found(self):
        from experiments.stg04_3d.driver import chain
        from experiments.stg04_3d.driver.segment1 import Segment1Runner
        charges, closes = [], []

        def invoke(resume, interval):
            raise chain.CleanupIncomplete("the chunk could not be proved gone")

        def pause(why):
            raise chain.StopRun(why)
        from experiments.stg04_3d.driver import fixture_tries as ft
        tries = ft.make(lambda: 100.0, 36 * 3600.0, charges=charges)
        run = Segment1Runner(invoke=invoke, verify=lambda n: True, delete=lambda n: True, gate=lambda: None,
                             pause=pause, clock=lambda: 100.0, tries=tries, scan=lambda: [],
                             close_attempt=lambda: closes.append(1) or True, reconcile=lambda: None,
                             select_endpoint=lambda *a: None, current_attempt=lambda: None)
        with self.assertRaises(chain.CleanupIncomplete):
            run.write()
        self.assertEqual((charges, closes, run.final), ([], [], None))   # nothing settled, no success
        self.assertEqual(tries.ledger.interval("s1/try-0")["end"], None)  # the try stays open


class _nothing:
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

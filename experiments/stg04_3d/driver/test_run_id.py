"""The run's lock and manifest (driver/run_id.py; Dots, Dec 27 06:39 UTC answer 6, 09:39 and
10:24 UTC reviews)."""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest

from experiments.stg04_3d.driver import run_id as R

CHECKOUT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


def plan(**kw):
    p = {"role": "T2", "budget_s": 36 * 3600.0, "wall_cap_s": 86400.0, "binary_sha256": "b" * 64,
         "ranks": 8, "launcher": {"path": "/usr/bin/mpirun", "sha256": "c" * 64}, "shim_sha256": "d" * 64,
         "interpreter": {"path": "/usr/bin/python3", "sha256": "5" * 64},
         "entrypoints": {"driver/contain.py": "d" * 64, "driver/analysis_worker.py": "6" * 64},
         "environment": {"OMP_NUM_THREADS": "1", "PATH": "/usr/bin:/bin"}, "initial_source": {"ics": {"a.h5": "e" * 64}},
         "memory_plan_sha256": "f" * 64, "config_sha256": "1" * 64, "generator_sha256": "2" * 64,
         "policies": {"retention": "two", "stop": "cpu"}}
    p.update(kw)
    return p


class Base(unittest.TestCase):
    def setUp(self):
        self.out = tempfile.mkdtemp()

    def lock(self, out=None):
        lk = R.RunLock(out or self.out)
        self.addCleanup(lk.close)
        return lk


class Manifest(Base):
    def test_published_once_and_reused_with_the_same_nonce(self):
        lk = self.lock()
        m = R.bind(lk, plan())
        self.assertEqual(R.bind(lk, plan())["nonce"], m["nonce"])
        lk.close()
        again = self.lock()                              # a later segment's controller
        self.assertEqual(R.bind(again, plan())["nonce"], m["nonce"])
        self.assertEqual(sorted(os.listdir(self.out)), sorted([R.LOCK, R.MANIFEST]))   # no temporary left
        st = os.stat(os.path.join(self.out, R.MANIFEST))
        self.assertEqual(st.st_nlink, 1)

    def test_a_reused_manifest_binding_another_plan_is_refused_by_field(self):
        lk = self.lock()
        R.bind(lk, plan())
        for k, v in (("binary_sha256", "9" * 64), ("ranks", 16), ("config_sha256", "3" * 64),
                     ("generator_sha256", "4" * 64), ("role", "main"),
                     ("initial_source", {"ics": {"a.h5": "0" * 64}})):
            with self.subTest(k):
                with self.assertRaises(R.RunIdError) as e:
                    R.bind(lk, plan(**{k: v}))
                self.assertIn(k, str(e.exception))

    def test_records_without_a_manifest_are_not_adopted(self):
        for name in ("ledger.json", "segment1", "segment2.json", "inflight.json", "worker.json",
                     "try-debits.json", "attempt-001", "segment2-log.jsonl", "windows", "ledger.json.lock"):
            with self.subTest(name):
                out = tempfile.mkdtemp()
                (os.makedirs if "." not in name else (lambda p: open(p, "w").close()))(os.path.join(out, name))
                with self.assertRaises(R.RunIdError):
                    lk = R.RunLock(out)                  # the lock is never made over a run's records
                    try:
                        R.bind(lk, plan())
                    finally:
                        lk.close()

    def test_a_forged_or_unreadable_manifest_is_refused(self):
        lk = self.lock()
        m = R.bind(lk, plan())
        p = os.path.join(self.out, R.MANIFEST)
        for forged in (dict(m, plan_sha256="0" * 64), dict(m, nonce="zz"), dict(m, version=2),
                       dict(m, version=True), dict(m, version=1.0), dict(m, nonce=1),
                       dict(m, lock=dict(m["lock"], ino=str(m["lock"]["ino"]))),
                       dict(m, lock=dict(m["lock"], dev=True)), dict(m, lock={"token": m["lock"]["token"]}),
                       {k: v for k, v in m.items() if k != "lock"}, "not json"):
            with self.subTest(str(forged)[:30]):
                os.chmod(p, 0o600)
                with open(p, "w") as f:
                    f.write(forged if isinstance(forged, str) else json.dumps(forged))
                with self.assertRaises(R.RunIdError):
                    R.bind(lk, plan())

    def test_a_manifest_that_is_a_link_is_refused(self):
        lk = self.lock()
        R.bind(lk, plan())
        p = os.path.join(self.out, R.MANIFEST)
        real = p + ".real"
        os.rename(p, real)
        os.symlink(real, p)
        with self.assertRaises(R.RunIdError):
            R.bind(lk, plan())

    def test_an_interrupted_first_publication_leaves_nothing_bound_and_the_next_start_publishes(self):
        lk = self.lock()

        def cut(point):
            if point == "written":
                raise KeyboardInterrupt("the process died after writing its temporary file")
        with self.assertRaises(KeyboardInterrupt):
            R.bind(lk, plan(), hook=cut)
        self.assertFalse(os.path.exists(os.path.join(self.out, R.MANIFEST)))
        stale = [n for n in os.listdir(self.out) if n.endswith(".new")]
        self.assertEqual(len(stale), 1)
        lk.close()
        again = self.lock()
        m = R.bind(again, plan())
        self.assertTrue(m["nonce"])
        self.assertEqual([n for n in os.listdir(self.out) if n.endswith(".new")], stale)   # never removed

    def test_a_publisher_that_loses_the_link_validates_the_winner_and_keeps_its_file(self):
        for same in (True, False):
            with self.subTest(same=same):
                self.setUp()
                lk = self.lock()
                other = os.path.join(self.out, f"{R.MANIFEST}.{'e' * 32}.new")

                def race(point):
                    if point == "written":            # another publisher links first
                        w = {"version": 1, "nonce": "e" * 32, "plan": plan() if same else plan(ranks=4),
                             "lock": lk.identity()}
                        w["plan_sha256"] = R.digest(w["plan"])
                        with open(other, "w") as f:
                            json.dump(w, f)
                        os.link(other, os.path.join(self.out, R.MANIFEST))
                if same:
                    self.assertEqual(R.bind(lk, plan(), hook=race)["nonce"], "e" * 32)
                else:
                    with self.assertRaises(R.RunIdError):
                        R.bind(lk, plan(), hook=race)
                self.assertTrue(os.path.exists(other))  # the other publisher's file, left alone
                self.assertEqual([n for n in os.listdir(self.out) if n.endswith(".new")],
                                 [os.path.basename(other)])

    def test_a_plan_that_does_not_hold_is_refused(self):
        lk = self.lock()
        bads = [{k: v for k, v in plan().items() if k != "ranks"}, plan(extra=1), plan(budget_s=float("nan")),
                {k: None for k in R.PLAN_KEYS},                       # every field present, none meant
                plan(role=""), plan(role="T9"), plan(budget_s=-1.0), plan(budget_s=0),
                plan(budget_s=R.MAX_BUDGET_S + 1), plan(wall_cap_s=86401.0), plan(wall_cap_s=True),
                plan(ranks=0), plan(ranks=-8), plan(ranks=8.0), plan(ranks=True),
                plan(binary_sha256="B" * 64), plan(shim_sha256="d" * 63), plan(config_sha256=None),
                plan(launcher={"path": "mpirun", "sha256": "c" * 64}), plan(launcher={"path": "/usr/bin/mpirun"}),
                plan(launcher="/usr/bin/mpirun"), plan(environment={}), plan(environment={"A": 1}),
                plan(environment={"A=B": "c"}), plan(environment=["OMP"]), plan(interpreter={"path": "python3", "sha256": "5" * 64}),
                plan(entrypoints={}), plan(entrypoints={"x": "nothex"}), plan(initial_source={}), plan(policies=None),
                plan(role=["T2"]), plan(role={"T2": 1}), plan(budget_s=10 ** 400),
                plan(wall_cap_s=10 ** 400)]
        for bad in bads:
            with self.subTest(str(bad)[:60]):
                with self.assertRaises(R.RunIdError):
                    R.bind(lk, bad)
        self.assertFalse(os.path.exists(os.path.join(self.out, R.MANIFEST)))   # nothing published

    def test_a_cut_between_the_link_and_the_directory_flush_is_flushed_before_any_bind(self):
        lk = self.lock()

        def cut(point):
            if point == "linked":
                raise KeyboardInterrupt("the process died after the link, before the flush")
        with self.assertRaises(KeyboardInterrupt):
            R.bind(lk, plan(), hook=cut)
        self.assertTrue(os.path.exists(os.path.join(self.out, R.MANIFEST)))   # visible, unflushed
        lk.close()
        again = self.lock()
        real, flushed = R._fsync_dir, []

        def failing(d):
            raise OSError("the directory flush failed")
        R._fsync_dir = failing
        try:
            for _ in range(2):                                  # a repeated failure keeps refusing
                with self.assertRaises(R.RunIdError):
                    R.bind(again, plan())
        finally:
            R._fsync_dir = real
        R._fsync_dir = lambda d: (flushed.append(d), real(d))[1]
        try:
            m = R.bind(again, plan())                           # the reuse path flushes first
        finally:
            R._fsync_dir = real
        self.assertEqual(flushed, [os.path.realpath(self.out)])
        self.assertTrue(m["nonce"])

    def test_every_reuse_flushes_the_manifest_and_its_directory(self):
        lk = self.lock()
        R.bind(lk, plan())
        real, flushed = R._fsync_dir, []
        R._fsync_dir = lambda d: (flushed.append(d), real(d))[1]
        try:
            R.bind(lk, plan())
        finally:
            R._fsync_dir = real
        self.assertEqual(len(flushed), 1)


class Lock(Base):
    def test_a_second_controller_is_refused_while_the_first_holds_the_run(self):
        lk = self.lock()
        R.bind(lk, plan())
        with self.assertRaises(R.RunIdError):
            R.RunLock(self.out)
        lk.close()
        R.bind(self.lock(), plan())

    def test_an_absent_lock_with_a_manifest_or_records_refuses(self):
        lk = self.lock()
        R.bind(lk, plan())
        lk.close()
        os.remove(os.path.join(self.out, R.LOCK))
        with self.assertRaises(R.RunIdError):
            R.RunLock(self.out)
        self.assertFalse(os.path.exists(os.path.join(self.out, R.LOCK)))   # none made in its place

    def test_a_lock_made_again_never_matches_its_manifest(self):
        lk = self.lock()
        R.bind(lk, plan())
        tok = lk.identity()["token"]
        lk.close()
        p = os.path.join(self.out, R.LOCK)
        os.remove(p)
        open(os.path.join(self.out, "decoy"), "w").close()   # the freed inode number goes elsewhere
        with open(p, "w") as f:                          # even with the token copied in
            f.write(tok + "\n")
        self.assertNotEqual(os.stat(p).st_ino, lk.id[1])
        lk2 = self.lock()
        with self.assertRaises(R.RunIdError):
            R.bind(lk2, plan())                          # another inode: refused

    def test_a_cut_while_the_holder_line_is_rewritten_keeps_the_token(self):
        lk = self.lock()
        m = R.bind(lk, plan())
        lk.close()
        p = os.path.join(self.out, R.LOCK)
        with open(p, "r+") as f:                            # a cut mid-rewrite: the holder's line torn
            f.truncate(R.TOKEN_LEN + 3)
        again = self.lock()
        self.assertEqual(R.bind(again, plan())["nonce"], m["nonce"])
        with open(p) as f:
            self.assertEqual(f.read(R.TOKEN_LEN), m["lock"]["token"] + "\n")

    def test_a_lock_made_again_without_its_token_is_refused(self):
        lk = self.lock()
        R.bind(lk, plan())
        lk.close()
        p = os.path.join(self.out, R.LOCK)
        os.remove(p)
        open(p, "w").close()                             # a cleanup that made it again, empty
        with self.assertRaises(R.RunIdError):
            R.RunLock(self.out)

    def test_a_lock_removed_or_replaced_under_its_holder_stops_it(self):
        for how in ("removed", "replaced"):
            with self.subTest(how):
                self.setUp()
                lk = self.lock()
                R.bind(lk, plan())
                p = os.path.join(self.out, R.LOCK)
                os.remove(p)
                if how == "replaced":
                    open(p, "w").close()
                with self.assertRaises(R.RunIdError):
                    lk.check()
                with self.assertRaises(R.RunIdError):
                    R.bind(lk, plan())

    def test_a_lock_that_is_a_link_or_not_a_file_is_refused(self):
        for kind in ("link", "directory", "fifo"):
            with self.subTest(kind):
                out = tempfile.mkdtemp()
                p = os.path.join(out, R.LOCK)
                if kind == "link":
                    target = os.path.join(out, "elsewhere")
                    open(target, "w").close()
                    os.symlink(target, p)
                elif kind == "directory":
                    os.mkdir(p)
                else:
                    os.mkfifo(p)
                with self.assertRaises(R.RunIdError):
                    R.RunLock(out)
                if kind == "link":
                    self.assertEqual(os.path.getsize(target), 0)   # nothing written through it

    def test_a_forked_child_cannot_act_and_its_close_keeps_the_parents_lock(self):
        lk = self.lock()
        R.bind(lk, plan())
        r, w = os.pipe()
        pid = os.fork()
        if pid == 0:
            try:
                try:
                    lk.check()
                    os.write(w, b"acted")
                except R.RunIdError:
                    os.write(w, b"refused")
                lk.close()
            finally:
                os._exit(0)
        os.waitpid(pid, 0)
        self.assertEqual(os.read(r, 16), b"refused")
        os.close(r)
        os.close(w)
        with self.assertRaises(R.RunIdError):
            R.RunLock(self.out)
        lk.check()

    def test_simultaneous_first_starts_and_a_contender_during_work_admit_exactly_one(self):
        go = time.time() + 1.0
        code = (
            "import sys, time; sys.path.insert(0, %r)\n"
            "from experiments.stg04_3d.driver import run_id as R, test_run_id as T\n"
            "while time.time() < %r: pass\n"
            "try:\n"
            "    lk = R.RunLock(%r); m = R.bind(lk, T.plan())\n"
            "    time.sleep(1.0)\n"                       # outstanding work under the lock
            "    lk.check(); print('won', m['nonce'])\n"
            "except R.RunIdError: print('refused')\n"
        ) % (CHECKOUT, go, self.out)
        ps = [subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, text=True)
              for _ in range(6)]
        time.sleep(1.5)                                   # a late contender, while the winner works
        late = subprocess.run([sys.executable, "-c", code.replace(repr(go), "0")], stdout=subprocess.PIPE,
                              text=True, timeout=60).stdout.strip()
        outs = [p.communicate(timeout=60)[0].strip() for p in ps]
        won = [o for o in outs if o.startswith("won")]
        self.assertEqual((len(won), outs.count("refused"), late), (1, 5, "refused"))
        self.assertEqual(json.load(open(os.path.join(self.out, R.MANIFEST)))["nonce"], won[0].split()[1])


if __name__ == "__main__":
    unittest.main()

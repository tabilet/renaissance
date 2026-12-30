import hashlib
import json
import os
import shutil
import tempfile
import unittest

from experiments.stg04_3d.driver import chain
from experiments.stg04_3d.driver import dump_seal as ds
from experiments.stg04_3d.driver import enzo_chunk as ec
from experiments.stg04_3d.driver import fixture_tries as ft
from experiments.stg04_3d.driver.segment1 import Segment1Runner
from experiments.stg04_3d.driver.test_enzo_chunk import FakeEnzo, PH, seg1_text, write_dump

B = "b" * 64


def writable(p):
    os.chmod(p, 0o644)


class SealAndCheck(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.dump = write_dump(os.path.join(self.root, "run"), 3, 60, 31.5)
        self.digest = ds.seal(self.root, self.dump, B, ec.hashes(self.dump))

    def tearDown(self):
        for dp, dn, fn in os.walk(self.root):
            for x in dn + fn:
                os.chmod(os.path.join(dp, x), 0o755)
        shutil.rmtree(self.root)

    def test_a_sealed_dump_checks_clean_and_is_read_only(self):
        self.assertEqual(ds.check(self.root, self.dump, self.digest, B), [])
        self.assertEqual(ds.seal(self.root, self.dump, B, ec.hashes(self.dump)), self.digest)       # same bytes, same seal
        d = os.path.dirname(self.dump)
        for f in os.listdir(d):
            self.assertFalse(os.stat(os.path.join(d, f)).st_mode & 0o222, f)
        self.assertFalse(os.stat(ds.seal_path(self.root, self.dump)).st_mode & 0o222)
        with open(ds.seal_path(self.root, self.dump), "rb") as f:
            self.assertEqual(hashlib.sha256(f.read()).hexdigest(), self.digest)

    def test_every_change_after_sealing_refuses_the_restart(self):
        def d():
            return os.path.dirname(self.dump)

        def cpu():
            return self.dump + ".cpu0001"

        def flip():
            writable(cpu())
            with open(cpu(), "w") as f:
                f.write("y")
            os.chmod(cpu(), 0o444)

        def extra():
            open(self.dump + ".cpu0007", "w").close()
            os.chmod(self.dump + ".cpu0007", 0o444)

        def foreign():
            open(os.path.join(d(), "notes.txt"), "w").close()

        def missing():
            os.remove(cpu())

        def symlink():
            os.rename(cpu(), os.path.join(self.root, "moved"))
            os.symlink(os.path.join(self.root, "moved"), cpu())

        def subdir():
            os.mkdir(os.path.join(d(), "DD0003.extra"))

        def mode():
            writable(cpu())

        def reseal_other():
            p = ds.seal_path(self.root, self.dump)
            m = json.loads(open(p, "rb").read())
            m["files"]["DD0003.cpu0001"]["size"] = 99
            writable(p)
            with open(p, "wb") as f:
                f.write(ds.canonical(m))
            os.chmod(p, 0o444)

        cases = {"a file's bytes change": (flip, None, B),
                 "a file is added": (extra, None, B),
                 "a foreign file appears": (foreign, None, B),
                 "a file is removed": (missing, None, B),
                 "a file becomes a link": (symlink, None, B),
                 "a subdirectory appears": (subdir, None, B),
                 "a file becomes writable": (mode, None, B),
                 "the seal file is replaced": (reseal_other, None, B),
                 "the journal's digest differs": (None, "c" * 64, B),
                 "no digest in the journal": (None, "", B),
                 "another build": (None, None, "d" * 64)}
        for why, (act, digest, build) in cases.items():
            with self.subTest(why):
                self.tearDown()
                self.setUp()
                if act:
                    act()
                self.assertTrue(ds.check(self.root, self.dump, digest if digest is not None else self.digest,
                                         build), why)

    def test_a_noncanonical_or_missing_seal_is_refused(self):
        p = ds.seal_path(self.root, self.dump)
        body = json.dumps(json.loads(open(p, "rb").read()), indent=1).encode()
        writable(p)
        with open(p, "wb") as f:
            f.write(body)
        os.chmod(p, 0o444)
        self.assertTrue(ds.check(self.root, self.dump, hashlib.sha256(body).hexdigest(), B))
        os.remove(p)
        self.assertTrue(ds.check(self.root, self.dump, self.digest, B))

    def test_sealing_refuses_strays_bad_lines_and_a_changed_dump(self):
        d = os.path.dirname(self.dump)
        cpu = self.dump + ".cpu0000"
        writable(cpu)
        with open(cpu, "w") as f:
            f.write("z")
        with self.assertRaises(ds.SealError):          # the existing seal is never overwritten
            ds.seal(self.root, self.dump, B, ec.hashes(self.dump))
        other = write_dump(os.path.join(self.root, "run2"), 4, 70, 31.0)
        open(os.path.join(os.path.dirname(other), "stray"), "w").close()
        with self.assertRaises(ds.SealError):
            ds.seal(self.root, other, B, ec.hashes(other))
        third = write_dump(os.path.join(self.root, "run3"), 5, 80, 30.5)
        with open(third) as f:
            text = f.read()
        for bad in (text.replace("Stg04CheckpointReason", "XStg04CheckpointReason"),
                    text + "Stg04CheckpointPhase = 0\n"):
            with open(third, "w") as f:
                f.write(bad)
            with self.assertRaises(ds.SealError):
                ds.seal(self.root, third, B, ec.hashes(third))
        self.assertFalse(os.path.exists(ds.seal_path(self.root, third)))


def runner(a, root, deleted=None):
    t = [0.0]

    def clock():
        t[0] += 60.0
        return t[0]

    def pause(why):
        raise chain.StopRun(why)

    return Segment1Runner(invoke=a.invoke, close_attempt=a.close_attempt, current_attempt=a.current_attempt,
                          verify=lambda n: True,
                          delete=lambda n: (deleted.append(n) if deleted is not None else None) or True,
                          gate=lambda: None, pause=pause, clock=clock, tries=ft.make(clock, 36 * 3600.0),
                          bind_try=lambda k: setattr(a, "try_key", k), prove_gone=a.proved_gone, scan=a.scan,
                          journal=ec.journal_writer(root), seal=lambda n: a.seal(n, ec.hashes(n)),
                          check_seal=a.check_seal)


class ThroughTheRunner(unittest.TestCase):
    """The real adapter and runner with the synthetic fake (labelled as such)."""

    def adapter(self, root, fake):
        return ec.Segment1Enzo(root, "/opt/enzo", 8, seg1_text(), PH, final_z=30.0, execute=fake,
                               require_seal=True, binary_sha256=B)

    def test_each_resume_is_sealed_and_checked_before_its_restart(self):
        with tempfile.TemporaryDirectory() as root:
            fake = FakeEnzo([[(1, 40, 61.0, "data")], [(2, 90, 30.0, "data")]])
            a = self.adapter(root, fake)
            run = runner(a, root, deleted=[])
            final = run.write()
            self.assertTrue(final.endswith("DD0002"))
            self.assertEqual(list(run.seals), [final])
            self.assertEqual(ds.check(root, final, run.seals[final], B), [])
            fresh = ec.load_state(root, Segment1Runner(*[None] * 8))
            self.assertEqual(fresh.seals, run.seals)
            self.assertEqual(len(fake.calls), 2)
            self._open_all(root)

    def test_a_resume_changed_after_sealing_never_launches(self):
        with tempfile.TemporaryDirectory() as root:
            fake = FakeEnzo([[(1, 40, 61.0, "data")], [(2, 90, 30.0, "data")]])
            a = self.adapter(root, fake)
            run = runner(a, root)
            run.one_chunk = True
            first = run.write()
            run.one_chunk, run.final = False, None
            cpu = first + ".cpu0001"
            writable(cpu)
            with open(cpu, "w") as f:
                f.write("changed")
            os.chmod(cpu, 0o444)
            with self.assertRaises(chain.StopRun):
                run.write()
            self.assertEqual(len(fake.calls), 1)                 # nothing launched
            self.assertEqual(run.resume, first)
            self.assertTrue(os.path.exists(cpu))                 # and nothing removed
            self._open_all(root)

    def test_the_adapter_refuses_a_restart_not_checked_against_its_seal(self):
        with tempfile.TemporaryDirectory() as root:
            fake = FakeEnzo([[(1, 40, 61.0, "data")], [(2, 90, 30.0, "data")]])
            a = self.adapter(root, fake)
            run = runner(a, root)
            run.one_chunk = True
            first = run.write()
            with self.assertRaises(RuntimeError):
                a.invoke(first, 3600.0)                          # no check_seal just before
            self.assertEqual(len(fake.calls), 1)
            self.assertEqual(a.check_seal(first, run.seals[first]), [])
            a._sealed_ok[first] = {"DD0001": "0" * 64}           # a stale or forged check
            with self.assertRaises(RuntimeError):
                a.invoke(first, 3600.0)
            self.assertEqual(len(fake.calls), 1)
            self._open_all(root)

    def test_a_dump_that_cannot_be_sealed_is_evidence_and_not_promoted(self):
        with tempfile.TemporaryDirectory() as root:
            fake = FakeEnzo([[(1, 40, 61.0, "data")]])
            a = self.adapter(root, fake)
            run = runner(a, root)
            run.seal = lambda n: (_ for _ in ()).throw(ds.SealError("stray file"))
            run.one_chunk = True
            with self.assertRaises(chain.Failure):
                run.write()
            self.assertIsNone(run.resume)
            self.assertIsNone(run.final)
            self.assertEqual(run.seals, {})
            self.assertEqual(len(run.evidence), 1)
            fresh = ec.load_state(root, Segment1Runner(*[None] * 8))
            self.assertEqual((fresh.resume, fresh.final, fresh.evidence), (None, None, run.evidence))

    def test_a_seal_that_finishes_late_promotes_and_releases_nothing(self):
        with tempfile.TemporaryDirectory() as root:
            fake = FakeEnzo([[(1, 40, 61.0, "data")], [(2, 90, 30.0, "data")]])
            a = self.adapter(root, fake)
            deleted = []
            run = runner(a, root, deleted=deleted)
            run.one_chunk = True
            first = run.write()
            run.one_chunk, run.final = False, None
            t = [10 ** 6]
            run.clock = lambda: t[0]

            def slow_seal(n):
                t[0] += 30 * 3600.0                      # the hashing takes past the interval
                return a.seal(n, ec.hashes(n))
            run.seal = slow_seal
            with self.assertRaises(chain.StopRun):
                run.write()
            self.assertEqual((run.resume, run.final, deleted), (first, None, []))
            self.assertEqual(list(run.seals), [first])
            second = [n for n in run.held if n != first]
            self.assertEqual(len(second), 1)                     # kept, not released or promoted
            self.assertTrue(os.path.exists(second[0]) and os.path.exists(first))
            fresh = ec.load_state(root, Segment1Runner(*[None] * 8))
            self.assertEqual((fresh.resume, fresh.seals), (first, {first: run.seals[first]}))
            self._open_all(root)

    def test_a_dump_changed_after_verification_is_not_sealed(self):
        with tempfile.TemporaryDirectory() as root:
            fake = FakeEnzo([[(1, 40, 61.0, "data")]])
            a = self.adapter(root, fake)
            run = runner(a, root)
            run.one_chunk = True
            verified = {}

            def verify(n):
                verified[n] = ec.hashes(n)
                cpu = n + ".cpu0000"                             # changed between check and seal
                with open(cpu, "w") as f:
                    f.write("later")
                return True
            run.verify = verify
            run.seal = lambda n: a.seal(n, verified[n])
            with self.assertRaises(chain.Failure):
                run.write()
            self.assertEqual((run.resume, run.final, run.seals), (None, None, {}))
            self.assertEqual(len(run.evidence), 1)

    def test_the_launch_uses_the_snapshot_it_authenticated(self):
        with tempfile.TemporaryDirectory() as root:
            fake = FakeEnzo([[(1, 40, 61.0, "data")], [(2, 90, 30.0, "data")]])
            a = self.adapter(root, fake)
            run = runner(a, root)
            run.one_chunk = True
            first = run.write()
            self.assertEqual(a.check_seal(first, run.seals[first]), [])
            p = ds.seal_path(root, first)                        # the manifest swapped afterwards
            m = json.loads(open(p, "rb").read())
            m["files"]["DD0001.cpu0000"]["sha256"] = "0" * 64
            writable(p)
            with open(p, "wb") as f:
                f.write(ds.canonical(m))
            cpu = first + ".cpu0000"                             # and the file to match it
            writable(cpu)
            with open(cpu, "w") as f:
                f.write("swapped")
            os.chmod(cpu, 0o444)
            with self.assertRaises(RuntimeError):
                a.invoke(first, 3600.0)                          # the snapshot, not the new file
            self.assertEqual(len(fake.calls), 1)
            self.assertFalse(os.listdir(os.path.join(a.root, "attempt-002")))
            self._open_all(root)

    def test_one_name_in_two_attempts_is_two_seals(self):
        with tempfile.TemporaryDirectory() as root:
            a1 = write_dump(os.path.join(root, "attempt-001"), 1, 40, 61.0)
            a2 = write_dump(os.path.join(root, "attempt-002"), 1, 40, 61.0)
            with open(a2 + ".cpu0000", "w") as f:
                f.write("other")
            d1 = ds.seal(root, a1, B, ec.hashes(a1))
            d2 = ds.seal(root, a2, B, ec.hashes(a2))
            self.assertNotEqual(ds.seal_path(root, a1), ds.seal_path(root, a2))
            self.assertNotEqual(d1, d2)
            self.assertEqual((ds.check(root, a1, d1, B), ds.check(root, a2, d2, B)), ([], []))
            self.assertTrue(ds.check(root, a1, d2, B))
            self.assertTrue(ds.check(root, a2, d1, B))
            outside = write_dump(tempfile.mkdtemp(), 3, 60, 31.0)
            with self.assertRaises(ds.SealError):
                ds.seal(root, outside, B, ec.hashes(outside))
            os.symlink(os.path.dirname(os.path.dirname(outside)), os.path.join(root, "linked"))
            through = os.path.join(root, "linked", "DD0003", "DD0003")
            with self.assertRaises(ds.SealError):
                ds.seal(root, through, B, ec.hashes(through))
            self.assertTrue(ds.check(root, through, d1, B))
            self._open_all(root)
            self._open_all(os.path.dirname(os.path.dirname(outside)))
            shutil.rmtree(os.path.dirname(os.path.dirname(outside)))

    @staticmethod
    def _open_all(root):
        for dp, dn, fn in os.walk(root):
            for x in dn + fn:
                os.chmod(os.path.join(dp, x), 0o755)


if __name__ == "__main__":
    unittest.main()

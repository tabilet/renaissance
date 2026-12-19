"""The real-dump verifier and the run script on stand-ins: OutputLog, the hierarchy's files, a
full read through a fake h5py that raises where a checksum would, the digest sidecar format the
patch writes, Enzo's own load in a scratch directory that is removed, the ledger kept on disk,
T3's gate, and T3 end to end: one chunk, its dump verified, nothing released, the record's
basis; T2, T2b and the main run refused."""
import json
import os
import tempfile
import types
import unittest

from experiments.stg04_3d.driver import chain, enzo_output as eo, enzo_verify as ev, gates
from experiments.stg04_3d.driver import run as R
from experiments.stg04_3d.driver import test_enzo_chunk as tc


class FakeDataset:
    shape, dtype = (2,), "f8"

    def __init__(self, bad=False):
        self.bad = bad

    def __getitem__(self, k):
        if self.bad:
            raise OSError("Can't read data (filter returned failure during read)")
        import numpy as np
        return np.zeros(2)


def fake_h5py(bad_files=()):
    class File:
        def __init__(self, path, mode):
            self.path = path

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def visititems(self, fn):
            fn("Grid00000001/Density", FakeDataset(bad=os.path.basename(self.path) in bad_files))

    return types.SimpleNamespace(File=File)


def enzo_like_dump(cwd, number, cycle, z, logged=True):
    stem = tc.write_dump(cwd, number, cycle, z)
    with open(stem + ".hierarchy", "w") as f:
        f.write(f"Grid = 1\nBaryonFileName = DD{number:04d}/data{number:04d}.cpu0000\n"
                f"ParticleFileName = DD{number:04d}/data{number:04d}.cpu0001\n")
    if logged:
        with open(os.path.join(cwd, "OutputLog"), "a") as f:
            f.write(f"DATASET WRITTEN ./DD{number:04d}/data{number:04d} {cycle} 1.0 0 1\n")
    return stem


class Verify(unittest.TestCase):
    def test_pass_and_each_failure(self):
        with tempfile.TemporaryDirectory() as d:
            p = enzo_like_dump(d, 3, 40, 61.0)
            calls = []
            ex = lambda argv, cwd: calls.append((argv, cwd)) or 0
            v = ev.make_verifier(fake_h5py(), lambda q: d, "/enzo", 8, os.path.join(d, "ev"), ex)
            self.assertTrue(v(p))
            argv, cwd = calls[0]
            self.assertEqual(argv[-2], "-r")
            self.assertFalse(os.path.exists(cwd))                    # scratch removed
            bad = ev.make_verifier(fake_h5py({"data0003.cpu0001"}), lambda q: d, "/enzo", 8,
                                   os.path.join(d, "ev"), ex)
            self.assertFalse(bad(p))
            fails_load = ev.make_verifier(fake_h5py(), lambda q: d, "/enzo", 8, os.path.join(d, "ev"),
                                          lambda argv, cwd: 1)
            self.assertFalse(fails_load(p))
            q = enzo_like_dump(d, 4, 41, 60.0, logged=False)
            self.assertFalse(v(q))
            os.remove(p + ".cpu0001")
            self.assertFalse(v(p))

    def test_restart_check_stops_at_the_dumps_cycle(self):
        with tempfile.TemporaryDirectory() as d:
            p = enzo_like_dump(d, 3, 40, 61.0)
            seen = {}

            def ex(argv, cwd):
                from experiments.stg04_3d.driver import enzo_chunk as ec
                seen.update(ec.read_params(argv[-1]))
                return 0
            self.assertTrue(ev.restart_check("/enzo", 8, p, os.path.join(d, "s"), ex))
            self.assertEqual(seen["StopCycle"], "40")
            with open(p) as f:
                self.assertNotIn("StopCycle", f.read())

    def test_digest_sidecar_format(self):
        with tempfile.TemporaryDirectory() as d:
            p = enzo_like_dump(d, 3, 40, 61.0)
            with open(p + ".cpu0000.digests", "w") as f:
                f.write(f"/abs/DD0003/data0003.cpu0000 /Grid00000001/Density 8 2 {ev.fnv1a64(bytes(16)):016x}\n")
            dg = ev.read_digests(p)
            self.assertEqual(list(dg), ["data0003.cpu0000:Grid00000001/Density"])
            n, problems = ev.read_all(fake_h5py(), p + ".cpu0000", dg)
            self.assertEqual((n, problems), (1, []))
            with open(p + ".cpu0000.digests", "a") as f:
                f.write(f"/abs/DD0003/data0003.cpu0000 /Grid00000001/Density 8 2 {1:016x}\n")
            with self.assertRaises(ValueError):
                ev.read_digests(p)

    def test_fnv(self):
        self.assertEqual(ev.fnv1a64(b""), 0xcbf29ce484222325)
        self.assertEqual(ev.fnv1a64(b"a"), 0xaf63dc4c8601ec8c)


class Ledger(unittest.TestCase):
    def test_persists(self):
        with tempfile.TemporaryDirectory() as d:
            led = R.Ledger(os.path.join(d, "l.json"), 2.0)
            led.charge(1800.0)
            again = R.Ledger(os.path.join(d, "l.json"), 2.0)
            self.assertEqual(again.remaining_s(), 5400.0)
            with self.assertRaises(ValueError):
                R.Ledger(os.path.join(d, "l.json"), 36.0)


class T3(unittest.TestCase):
    SIZES = gates.Sizes(transient=1.0, retained=1.0)

    def _run(self, measure, chunks):
        with tempfile.TemporaryDirectory() as out:
            ics = os.path.join(out, "ics")
            os.makedirs(ics)
            with open(os.path.join(ics, "GridDensity"), "w") as f:
                f.write("x")

            def ex(argv, cwd):
                if "-r" in argv and "restart-check" in cwd:
                    return 0
                assert os.path.exists(os.path.join(cwd, "GridDensity"))   # ICs linked in
                plan = chunks.pop(0)
                for number, cycle, z in plan:
                    enzo_like_dump(cwd, number, cycle, z)
                return 0
            text = R.enzo_text_for("T3", gas_state={"T": 400.0, "x_e": 2e-4, "x_h2": 5e-7})
            ph = eo.Phases(300.0, 30.0, 10.0, 60.0, 120.0)
            t = [0.0]

            def clock():
                t[0] += 30.0
                return t[0]
            runner, ctx = R.build_runner("T3", out, "/enzo", 8, ph, self.SIZES, 3, ex, text,
                                         measure=measure, clock=clock, ic_dir=ics, h5py=fake_h5py())
            try:
                final = runner.write()
            except chain.StopRun as e:
                return None, str(e), ctx
            self.assertFalse(os.path.exists(os.path.join(out, "segment1", "attempt-001", "GridDensity")))
            with open(os.path.join(out, R.LEDGER)) as f:
                ledger = json.load(f)
            return final, runner, ctx | {"ledger_used": ledger["used_s"]}

    def test_one_chunk_verified_and_kept(self):
        final, runner, ctx = self._run(lambda p: 1000.0, [[(1, 50, 150.0), (2, 51, 149.9)]])
        self.assertTrue(final.endswith("data0002"))
        self.assertEqual(runner.invocations, 1)
        self.assertEqual(sorted(os.path.basename(h) for h in runner.held), ["data0001", "data0002"])
        self.assertLess(ctx["adapter"].budgets[0]["stop_s"], 7200)
        self.assertEqual(ctx["gate_need_gb"], 3 * 1.0 + 20.0)
        self.assertGreater(ctx["ledger_used"], 0)

    def test_gate_stops_before_launch(self):
        final, why, ctx = self._run(lambda p: 10.0, [[(1, 50, 150.0)]])
        self.assertIsNone(final)
        self.assertIn("write gate", why)

    def test_other_roles_refused(self):
        for role in ("T2", "T2b", "main"):
            with self.assertRaises(SystemExit):
                R.main([role, "--binary", "x", "--binary-sha256", "y", "--build", "patched",
                        "--ranks", "8", "--phases", "{}", "--sizes", "{}", "--cycle-min-s", "1",
                        "--cycle-max-s", "2", "--gas-state", "{}", "--ics", "/x"])
            with self.assertRaises(ValueError):
                R.build_runner(role, "/tmp/none", "/enzo", 8, None, self.SIZES, 3, None, "")


if __name__ == "__main__":
    unittest.main()

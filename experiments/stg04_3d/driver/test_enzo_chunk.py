"""The segment-1 Enzo adapter with a stand-in for Enzo that writes Enzo-shaped dumps (a parameter
file of the dump's own name with InitialCycleNumber and CosmologyCurrentRedshift, and its grid
files): fresh attempt directories, the stop filled for each interval, a restart from hard links
with an edited parameter file and the original untouched, kinds and the endpoint read from each
dump's own redshift, a crash's partial files found by the scan, the journal written atomically
and reloaded into a fresh runner, and the whole run under Segment1Runner to the z = 30 dump."""
import os
import tempfile
import unittest

from experiments.stg04_3d.driver import chain
from experiments.stg04_3d.driver import enzo_chunk as ec
from experiments.stg04_3d.driver import enzo_output as eo
from experiments.stg04_3d.driver.segment1 import Segment1Runner
from experiments.stg04_3d.params import generator as g

PH = eo.Phases(startup_s=600.0, compute_s=200.0, post_sample_s=30.0, write_s=100.0, verify_s=300.0)


def seg1_text():
    return g.enzo_file(g.segment1(g.VARIANTS["T2"]), g.VARIANTS["T2"], build="patched")


def write_dump(cwd, number, cycle, z, kind="data", grids=2):
    dirname, name = ("RD", "RedshiftOutput") if kind == "redshift" else ("DD", "data")
    d = os.path.join(cwd, f"{dirname}{number:04d}")
    os.makedirs(d, exist_ok=True)
    stem = os.path.join(d, f"{name}{number:04d}")
    with open(stem, "w") as f:
        f.write(f"InitialCycleNumber  = {cycle}\nCosmologyCurrentRedshift    = {z}\n"
                f"DataDumpName        = data\nRedshiftDumpName    = RedshiftOutput\n"
                f"BoundaryConditionName = {dirname}{number:04d}/{name}{number:04d}.boundary\n")
    for ext in [".hierarchy", ".boundary"] + [f".cpu{i:04d}" for i in range(grids)]:
        with open(stem + ext, "w") as f:
            f.write("x")
    return stem


class FakeEnzo:
    """Each call writes the dumps of one planned chunk; a planned crash writes a partial dump
    (no parameter file keys) and exits 1. Restarts check the hard-linked files and the edit."""

    def __init__(self, chunks, root=None, tamper=False):
        self.chunks, self.calls, self.n = list(chunks), [], 0
        self.root, self.tamper, self.inflight = root, tamper, []

    def __call__(self, argv, cwd, timeout=None, on_start=None):
        self.calls.append((argv, cwd))
        self.timeouts = getattr(self, "timeouts", []) + [timeout]
        if self.root:                       # the attempt is on disk before Enzo starts
            import json
            with open(os.path.join(self.root, ec.INFLIGHT)) as f:
                self.inflight.append(json.load(f))
        if on_start:
            on_start(4242)
        if "-r" in argv:
            param = argv[argv.index("-r") + 1]
            prm = ec.read_params(param)
            assert prm["InitialCPUTime"] == "0" and int(prm["StopCPUTime"]) > 0
            for f in ec.dump_files(param):
                assert os.path.exists(f)
            # the boundary file resolves from the new working directory as recorded
            assert os.path.exists(os.path.join(cwd, prm["BoundaryConditionName"]))
            if self.tamper:
                with open(os.path.join(cwd, prm["BoundaryConditionName"]), "w") as f:
                    f.write("changed")
        else:
            prm = ec.read_params(argv[-1])
            assert int(prm["StopCPUTime"]) > 0 and prm["InitialCPUTime"] == "0"
        plan = self.chunks.pop(0)
        if plan == "crash":
            d = os.path.join(cwd, "DD9999")
            os.makedirs(d)
            open(os.path.join(d, "data9999"), "w").close()
            return 1
        if plan == "partial":                # an HDF5 file alone, no parameter file
            d = os.path.join(cwd, "DD9998")
            os.makedirs(d)
            open(os.path.join(d, "data9998.cpu0003"), "w").close()
            return 1
        if plan == "timeout":
            return ec.TIMEOUT_RC
        for number, cycle, z, kind in plan:
            write_dump(cwd, number, cycle, z, kind)
        return 0


def adapter(root, fake):
    return ec.Segment1Enzo(root, "/opt/enzo", 8, seg1_text(), PH, final_z=30.0, execute=fake)


class Adapter(unittest.TestCase):
    def test_first_chunk_and_kinds(self):
        with tempfile.TemporaryDirectory() as root:
            fake = FakeEnzo([[(1, 40, 61.2, "data"), (2, 41, 61.0, "data"), (0, 41, 61.0, "redshift")]])
            a = adapter(root, fake)
            out = a.invoke(None, 86400.0)
            self.assertFalse(out.reached_end)
            self.assertIsNone(out.endpoint)
            kinds = [k for _, k, _ in out.dumps]
            self.assertEqual(sorted(kinds), ["cpu", "cpu", "redshift"])
            self.assertTrue(fake.calls[0][1].endswith("attempt-001"))
            self.assertEqual(fake.calls[0][0][:4], ["mpirun", "-np", "8", "/opt/enzo"])
            self.assertEqual(a.budgets[0]["interval_s"], 86400.0)
            self.assertLess(a.budgets[0]["stop_s"], 86400)

    def test_restart_from_links_keeps_the_original(self):
        with tempfile.TemporaryDirectory() as root:
            fake = FakeEnzo([[(3, 40, 61.0, "data")], [(4, 90, 30.0, "data")]])
            a = adapter(root, fake)
            first = a.invoke(None, 86400.0)
            resume = first.dumps[0][2]
            with open(resume) as f:
                before = f.read()
            out = a.invoke(resume, 3600.0 * 10)
            with open(resume) as f:
                self.assertEqual(f.read(), before)              # never edited
            self.assertTrue(out.reached_end)
            self.assertEqual([k for _, k, _ in out.dumps], ["final"])
            self.assertEqual(out.endpoint, out.dumps[0][2])
            d2 = fake.calls[1][1]
            self.assertTrue(d2.endswith("attempt-002"))
            self.assertFalse(os.path.exists(os.path.join(d2, "DD0003")))    # links removed
            self.assertTrue(all(os.path.exists(f) for f in ec.dump_files(resume)))
            self.assertLess(a.budgets[1]["stop_s"], 36000)

    def test_a_cpu_dump_at_the_final_redshift_is_the_endpoint(self):
        with tempfile.TemporaryDirectory() as root:
            a = adapter(root, FakeEnzo([[(5, 90, 30.0 * (1 + 1e-9), "data")]]))
            out = a.invoke(None, 86400.0)
            self.assertTrue(out.reached_end)
            self.assertEqual(a.select_endpoint(out.endpoints), out.endpoint)   # CPU-only end

    def test_coincident_endpoints_agree_or_fail(self):
        with tempfile.TemporaryDirectory() as root:
            fake = FakeEnzo([[(5, 90, 30.0, "data"), (0, 90, 30.0, "redshift")]] * 2)
            a = adapter(root, fake)
            out = a.invoke(None, 86400.0)
            self.assertTrue(out.reached_end)
            self.assertIsNone(out.endpoint)
            self.assertEqual(len(out.endpoints), 2)
            with self.assertRaises(chain.Failure):                # no comparison available
                a.select_endpoint(out.endpoints)
            a.compare = lambda x, y: []
            self.assertIn("RedshiftOutput", a.select_endpoint(out.endpoints))
            a.compare = lambda x, y: ["particle IDs by type differ"]
            with self.assertRaises(chain.Failure):
                a.select_endpoint(out.endpoints)

    def test_crash_and_scan(self):
        with tempfile.TemporaryDirectory() as root:
            a = adapter(root, FakeEnzo(["crash", "partial"]))
            with self.assertRaises(RuntimeError):
                a.invoke(None, 86400.0)
            a.close_attempt()
            with self.assertRaises(RuntimeError):
                a.invoke(None, 86400.0)
            found = a.scan()
            self.assertTrue(any(p.endswith("DD9999/data9999") for p in found))
            self.assertTrue(any(p.endswith("DD9998/data9998") for p in found))   # HDF5 alone

    def test_inflight_written_before_start_and_timeout(self):
        with tempfile.TemporaryDirectory() as root:
            fake = FakeEnzo(["timeout"], root=root)
            a = adapter(root, fake)
            with self.assertRaises(RuntimeError) as e:
                a.invoke(None, 3600.0)
            self.assertIn("wall limit", str(e.exception))
            seen = fake.inflight[0]
            self.assertEqual(seen["state"], "starting")
            self.assertEqual(seen["deadline"] - seen["started"], 3600.0)
            self.assertEqual(fake.timeouts, [3600.0])

    def test_restart_input_cannot_change(self):
        with tempfile.TemporaryDirectory() as root:
            fake = FakeEnzo([[(3, 40, 61.0, "data")], [(4, 90, 30.0, "data")]], tamper=True)
            a = adapter(root, fake)
            resume = a.invoke(None, 86400.0).dumps[0][2]
            a.close_attempt()
            before = ec.hashes(resume)
            try:
                a.invoke(resume, 3600.0)
            except (RuntimeError, PermissionError) as e:     # read-only, or the hash changed
                if isinstance(e, RuntimeError):
                    self.assertIn("changed", str(e))
                    self.assertNotEqual(ec.hashes(resume), before)
            else:
                self.fail("a changed restart input was not caught")

    def test_reconcile(self):
        with tempfile.TemporaryDirectory() as root:
            t = [1000.0]
            a = ec.Segment1Enzo(root, "/opt/enzo", 8, seg1_text(), PH, final_z=30.0,
                                execute=FakeEnzo([]), clock=lambda: t[0],
                                alive=lambda pid, b: pid == 7, file_time=lambda d, s: s + 600.0)
            self.assertIsNone(a.reconcile())
            os.makedirs(os.path.join(root, "attempt-001"))
            a._inflight(attempt=os.path.join(root, "attempt-001"), state="running",
                        started=1000.0, deadline=4600.0, pid=7)
            t[0] = 5000.0
            with self.assertRaises(chain.StopRun):            # still running: nothing starts
                a.reconcile()
            a._inflight(pid=8)
            out = a.reconcile()
            self.assertEqual((out["ran_s"], out["down_s"], out["charge_s"]), (600.0, 3400.0, 4000.0))
            self.assertIsNone(a.reconcile())                  # closed once
            self.assertTrue(os.path.exists(os.path.join(root, "attempt-001", "attempt.json")))

    def test_execute_enzo_wall_timeout(self):
        with tempfile.TemporaryDirectory() as d:
            pids = []
            rc = ec.execute_enzo(["sleep", "30"], d, timeout=0.5, on_start=pids.append)
            self.assertEqual(rc, ec.TIMEOUT_RC)
            self.assertTrue(pids)
            self.assertEqual(ec.execute_enzo(["true"], d, timeout=10), 0)

    def test_set_params(self):
        t = ec.set_params("A = 1\n# StopCPUTime = 3\nStopCPUTime = 5\n", {"StopCPUTime": "7", "B": "2"})
        self.assertIn("# StopCPUTime = 3", t)
        self.assertIn("StopCPUTime                                  = 7", t)
        self.assertTrue(t.rstrip().endswith("= 2"))


class JournalAndRunner(unittest.TestCase):
    def test_journal_round_trip(self):
        with tempfile.TemporaryDirectory() as root:
            w = ec.journal_writer(root)
            st = {"resume": "a", "lineage": ["a"], "held": ["a"], "evidence": ["x"], "pending": [],
                  "rescan": False, "final": None, "interrupted": []}
            w(st)
            self.assertFalse(os.path.exists(os.path.join(root, ec.JOURNAL + ".new")))
            r = ec.load_state(root, Segment1Runner(*[None] * 8))
            self.assertEqual((r.resume, r.lineage, r.evidence), ("a", ["a"], ["x"]))
            with self.assertRaises(ValueError):
                w({"resume": "a"})

    def test_two_chunks_to_the_transition_dump(self):
        with tempfile.TemporaryDirectory() as root:
            fake = FakeEnzo([[(1, 40, 61.0, "data")], [(2, 90, 30.0, "data")]])
            a = adapter(root, fake)
            t = [0.0]
            deleted = []

            def clock():
                t[0] += 60.0
                return t[0]

            def pause(why):
                raise chain.StopRun(why)

            run = Segment1Runner(invoke=a.invoke, verify=lambda n: True,
                                 delete=lambda n: deleted.append(n) or True, gate=lambda: None,
                                 pause=pause, clock=clock, charge=lambda s: None,
                                 remaining_s=lambda: 36 * 3600.0, scan=a.scan,
                                 journal=ec.journal_writer(root))
            final = run.write()
            self.assertTrue(final.endswith("data0002"))
            self.assertEqual(len(run.lineage), 2)
            self.assertEqual(len(deleted), 1)                 # the first chunk's dump released
            fresh = ec.load_state(root, Segment1Runner(*[None] * 8))
            self.assertEqual(fresh.final, final)

    def test_interrupted_attempt_charged_and_rescanned(self):
        with tempfile.TemporaryDirectory() as root:
            t = [10000.0]

            def clock():
                t[0] += 60.0
                return t[0]
            fake = FakeEnzo([[(2, 90, 30.0, "data")]])
            a = ec.Segment1Enzo(root, "/opt/enzo", 8, seg1_text(), PH, final_z=30.0, execute=fake,
                                clock=clock, alive=lambda pid, b: False,
                                file_time=lambda d, s: s + 1200.0)
            # a crash of the driver left attempt-001 open, with an HDF5-only partial
            d1 = os.path.join(root, "attempt-001", "DD0001")
            os.makedirs(d1)
            open(os.path.join(d1, "data0001.cpu0000"), "w").close()
            a._inflight(attempt=os.path.dirname(d1), state="running", started=5000.0,
                        deadline=90000.0, pid=99)
            charged = []

            def pause(why):
                raise chain.StopRun(why)
            run = Segment1Runner(invoke=a.invoke, verify=lambda n: True, delete=lambda n: True,
                                 gate=lambda: None, pause=pause, clock=clock,
                                 charge=charged.append, remaining_s=lambda: 36 * 3600.0,
                                 scan=a.scan, journal=ec.journal_writer(root),
                                 reconcile=a.reconcile, close_attempt=a.close_attempt,
                                 select_endpoint=a.select_endpoint)
            final = run.write()
            self.assertTrue(final.endswith("data0002"))
            self.assertAlmostEqual(charged[0], 10060.0 - 5000.0)   # run time and downtime
            self.assertEqual(run.interrupted[0]["ran_s"], 1200.0)
            self.assertTrue(any(e.endswith("DD0001/data0001") for e in run.evidence))
            self.assertFalse(os.path.exists(os.path.join(root, ec.INFLIGHT)))


if __name__ == "__main__":
    unittest.main()

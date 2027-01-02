"""The segment-1 Enzo adapter with a stand-in for Enzo that writes Enzo-shaped dumps (a parameter
file of the dump's own name with InitialCycleNumber and CosmologyCurrentRedshift, and its grid
files): fresh attempt directories, the stop filled for each interval, a restart from hard links
with an edited parameter file and the original untouched, kinds and the endpoint read from each
dump's own redshift, a crash's partial files found by the scan, the journal written atomically
and reloaded into a fresh runner, and the whole run under Segment1Runner to the z = 30 dump."""
import json
import os
import tempfile
import unittest

from experiments.stg04_3d.driver import chain
from experiments.stg04_3d.driver import enzo_chunk as ec
from experiments.stg04_3d.driver import fixture_tries as ft
from experiments.stg04_3d.driver import enzo_output as eo
from experiments.stg04_3d.driver.segment1 import Segment1Runner
from experiments.stg04_3d.params import generator as g

PH = eo.Phases(startup_s=600.0, compute_s=200.0, post_sample_s=30.0, write_s=100.0, verify_s=300.0)


def seg1_text():
    return g.enzo_file(g.segment1(g.VARIANTS["T2"]), g.VARIANTS["T2"], build="patched")


def write_dump(cwd, number, cycle, z, kind="data", grids=2, phase=1):
    dirname, name = ("RD", "RedshiftOutput") if kind == "redshift" else ("DD", "DD")
    d = os.path.join(cwd, f"{dirname}{number:04d}")
    os.makedirs(d, exist_ok=True)
    stem = os.path.join(d, f"{name}{number:04d}")
    with open(stem, "w") as f:
        f.write(f"InitialCycleNumber  = {cycle}\nInitialTime = {cycle * 0.5}\nCosmologyCurrentRedshift    = {z}\n"
                + "".join(f"{k} = {v}\n" for k, v in ec.OUTPUT_LAYOUT.items())
                + "GlobalDir = .\n" + "".join(f"{k} = 0\n" for k in ec.OUTPUT_MODES_OFF)
                + "RestartDumpNumber = 0\n" + "".join(f"{k} = 0\n" for k in ec.ORDER_OFF) +
                f"BoundaryConditionName = {dirname}{number:04d}/{name}{number:04d}.boundary\n"
                f"Stg04CheckpointPhase = {phase}\nStg04CheckpointReason = {3 if phase == 1 else 0}\n"
                f"DataDumpNumber = {number + 1}\n")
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
            open(os.path.join(d, "DD9999"), "w").close()
            return 1
        if plan == "partial":                # an HDF5 file alone, no parameter file
            d = os.path.join(cwd, "DD9998")
            os.makedirs(d)
            open(os.path.join(d, "DD9998.cpu0003"), "w").close()
            return 1
        if plan == "timeout":
            return ec.TIMEOUT_RC
        top = max(d[1] for d in plan)
        for d in plan:
            number, cycle, z, kind = d[:4]
            # as the patched build seals them: only the stopping cycle's dumps are checkpoints,
            # unless the plan gives a dump's phase itself (a synthetic negative control)
            phase = d[4] if len(d) > 4 else (1 if cycle == top else 0)
            write_dump(cwd, number, cycle, z, kind, phase=phase)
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
            self.assertEqual(fake.calls[0][0][:4], [ec._mpirun_path(), "-np", "8", "/opt/enzo"])
            self.assertEqual(a.budgets[0]["interval_s"], 86400.0)
            self.assertLess(a.budgets[0]["stop_s"], 86400)

    def test_restart_from_links_keeps_the_original(self):
        with tempfile.TemporaryDirectory() as root:
            fake = FakeEnzo([[(3, 40, 61.0, "data")], [(4, 90, 30.0, "data")]])
            a = adapter(root, fake)
            first = a.invoke(None, 86400.0)
            self.assertTrue(a.close_attempt())             # each attempt is closed before the next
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

    def test_a_dump_that_is_not_a_checkpoint_is_refused_before_anything_is_linked(self):
        # found on the real build (spec §7a): the refusal must leave no links in the attempt
        with tempfile.TemporaryDirectory() as root:
            fake = FakeEnzo([[(3, 40, 61.0, "data")]])
            a = adapter(root, fake)
            src = os.path.join(root, "elsewhere")
            resume = write_dump(src, 7, 70, 50.0, phase=0)
            with self.assertRaisesRegex(RuntimeError, "cannot be restarted"):
                a.invoke(resume, 3600.0)
            self.assertEqual(fake.calls, [])                    # Enzo never started
            d = os.path.join(root, "attempt-001")
            left = [os.path.relpath(os.path.join(r, f), d) for r, _, fs in os.walk(d) for f in fs]
            self.assertEqual(sorted(left), ["attempt.json"] if "attempt.json" in left else [])
            self.assertTrue(all(os.access(f, os.W_OK) for f in ec.dump_files(resume)))  # untouched

    def test_an_aliased_output_layout_is_refused_before_anything_is_linked(self):
        # Dots' 03:53 UTC example: DataDumpDir "./DD" writes the same directory as "DD"
        for key, value in (("DataDumpDir", "./DD"), ("RedshiftDumpDir", "./RD"), ("GlobalDir", "./")):
            with self.subTest(key), tempfile.TemporaryDirectory() as root:
                fake = FakeEnzo([[(3, 40, 61.0, "data")]])
                a = adapter(root, fake)
                resume = write_dump(os.path.join(root, "elsewhere"), 5, 50, 50.0)
                before = ec.hashes(resume)
                with open(resume) as f:
                    text = f.read()
                with open(resume, "w") as f:
                    f.write(ec.set_params(text, {key: value}))
                before = ec.hashes(resume)
                with self.assertRaisesRegex(RuntimeError, "cannot be restarted"):
                    a.invoke(resume, 3600.0)
                self.assertEqual(fake.calls, [])
                d = os.path.join(root, "attempt-001")
                left = [os.path.relpath(os.path.join(r, f), d) for r, _, fs in os.walk(d) for f in fs]
                self.assertEqual(sorted(left), ["attempt.json"] if "attempt.json" in left else [])
                self.assertEqual(ec.hashes(resume), before)

    def test_the_parameter_copy_enzo_reads_is_checked_again(self):
        # the guard binds the copy actually launched, not only the dump it came from
        with tempfile.TemporaryDirectory() as root:
            fake = FakeEnzo([[(3, 40, 61.0, "data")]])
            a = adapter(root, fake)
            resume = write_dump(os.path.join(root, "elsewhere"), 5, 50, 50.0)
            with open(resume) as f:
                text = f.read()
            with open(resume, "w") as f:
                f.write(ec.set_params(text, {"DataDumpNumber": "5"}))
            real = ec.set_params
            ec.set_params = lambda t, kv: real(t, {k: v for k, v in kv.items() if k != "DataDumpNumber"})
            try:
                with self.assertRaisesRegex(RuntimeError, "does not pass the staging guard"):
                    a.invoke(resume, 3600.0)
            finally:
                ec.set_params = real
            self.assertEqual(fake.calls, [])
            d = os.path.join(root, "attempt-001")
            left = [os.path.relpath(os.path.join(r, f), d) for r, _, fs in os.walk(d) for f in fs]
            self.assertEqual(sorted(left), ["attempt.json"] if "attempt.json" in left else [])

    def test_settings_are_read_as_enzo_reads_them(self):
        # Dots' 06:45 UTC review: Enzo reads each line with sscanf from its first character, the
        # last match wins; read_params strips, so an indented copy would be seen only here
        gp = ec.grammar_problems
        self.assertEqual(gp("DataDumpNumber = 5\nDataDumpDir = DD\nTopGridRank = 3\n  Foo = 1\n"), [])
        for why, text in {
            "indented second copy": "DataDumpNumber = 5\n DataDumpNumber = 6\n",
            "indented only": "\tDataDumpNumber = 6\n",
            "stated twice": "DataDumpNumber = 5\nDataDumpNumber = 6\n",
            "trailing comment": "DataDumpNumber = 5 // 6\n",
            "two tokens": "DataDumpDir = DD x\n",
            "slot spelled twice": "CosmologyOutputRedshift[1] = 27\nCosmologyOutputRedshift[01] = 26\n",
            "triple quote": 'TopGridRank = 3\n"""\nDataDumpNumber = 5\n',
            "long line": "DataDumpNumber = 5" + " " * 600 + "\n",
            "full-width digit (Dots' 10:01 UTC)": "DataDumpNumber = 5\uff12\n",
            "Arabic-Indic digit": "DataDumpNumber = \u0665\n",
            "comment mark in a path (Dots' 10:01 UTC)": "GlobalDir = .//..\n",
            "hash in a token": "DataDumpDir = DD#x\n",
            "carriage return": "DataDumpNumber = 5\r\n",
            "form feed": "DataDumpNumber = 5\x0c\n",
            "non-ASCII anywhere": "TopGridRank = 3 \u00e9\nDataDumpNumber = 5\n",
            "index on a plain key": "DataDumpNumber[0] = 5\n",
            "slot without index": "CosmologyOutputRedshift = 25\n",
            "wide byte line": "DataDumpNumber = 5 " + "\u00e9" * 300 + "\n",
        }.items():
            with self.subTest(why):
                self.assertTrue(gp(text), why)
        slots = lambda prm: (lambda p: (ec.redshift_slots(prm, p), p))([])
        self.assertEqual(slots({"CosmologyOutputRedshift[499]": "25"}), ([(499, 25.0)], []))
        for k, v in (("CosmologyOutputRedshift[500]", "25"), ("CosmologyOutputRedshift[9999]", "25"),
                     ("CosmologyOutputRedshift[01]", "25"), ("CosmologyOutputRedshift[1]", "-inf"),
                     ("CosmologyOutputRedshift[1]", "-2"), ("CosmologyOutputRedshift[1]", "inf")):
            with self.subTest(k + v):
                self.assertTrue(slots({k: v})[1])
        self.assertTrue(ec.mode_is_off("dtRestartDump", "-99999"))
        for k, v in (("dtRestartDump", "-inf"), ("dtRestartDump", "-1"), ("CycleSkipRestartDump", "-1"),
                     ("CycleSkipRestartDump", "0.0")):
            with self.subTest(k + v):
                self.assertFalse(ec.mode_is_off(k, v))
        # first chunk: same grammar, layout where stated, slot bounds
        self.assertTrue(ec.first_chunk_problems("DataDumpDir = ./DD\n"))
        self.assertTrue(ec.first_chunk_problems("CosmologyOutputRedshift[500] = 25\n"))
        self.assertTrue(ec.first_chunk_problems("dtHistoryDump = 1\n"))
        self.assertEqual(ec.first_chunk_problems("CosmologyOutputRedshift[0] = 30\nTopGridRank = 3\n"), [])

    def test_a_wide_digit_or_a_hidden_path_is_refused_with_nothing_linked(self):
        # Dots' 10:01 UTC examples: Python reads 52 and ".", Enzo reads 5 and ".//.."
        for tail in ("DataDumpNumber = 5\uff12\n", "GlobalDir = .//..\n"):
            with self.subTest(tail), tempfile.TemporaryDirectory() as root:
                fake = FakeEnzo([[(3, 40, 61.0, "data")]])
                a = adapter(root, fake)
                resume = write_dump(os.path.join(root, "elsewhere"), 5, 50, 50.0)
                with open(resume) as f:
                    lines = [l for l in f.read().splitlines(True)
                             if not l.startswith(tail.split(" =")[0] + " ")]
                with open(resume, "w") as f:
                    f.write("".join(lines) + tail)
                before = ec.hashes(resume)
                with self.assertRaisesRegex(RuntimeError, "cannot be restarted"):
                    a.invoke(resume, 3600.0)
                self.assertEqual(fake.calls, [])
                d = os.path.join(root, "attempt-001")
                left = [os.path.relpath(os.path.join(r, f), d) for r, _, fs in os.walk(d) for f in fs]
                self.assertEqual(sorted(left), ["attempt.json"] if "attempt.json" in left else [])
                self.assertEqual(ec.hashes(resume), before)
        self.assertTrue(ec.first_chunk_problems("DataDumpNumber = 5\uff12\n"))
        self.assertTrue(ec.first_chunk_problems("GlobalDir = .//..\n"))
        self.assertTrue(ec.first_chunk_problems("DataDumpNumber = 9999\n"))

    def test_an_indented_counter_is_refused_with_nothing_linked(self):
        # Dots' 06:45 UTC counterexample: the guard would see 6, Enzo 5, and overwrite DD0005
        with tempfile.TemporaryDirectory() as root:
            fake = FakeEnzo([[(3, 40, 61.0, "data")]])
            a = adapter(root, fake)
            resume = write_dump(os.path.join(root, "elsewhere"), 5, 50, 50.0)
            with open(resume) as f:
                text = f.read()
            with open(resume, "w") as f:
                f.write(ec.set_params(text, {"DataDumpNumber": "5"}) + " DataDumpNumber = 6\n")
            before = ec.hashes(resume)
            with self.assertRaisesRegex(RuntimeError, "cannot be restarted"):
                a.invoke(resume, 3600.0)
            self.assertEqual(fake.calls, [])
            d = os.path.join(root, "attempt-001")
            left = [os.path.relpath(os.path.join(r, f), d) for r, _, fs in os.walk(d) for f in fs]
            self.assertEqual(sorted(left), ["attempt.json"] if "attempt.json" in left else [])
            self.assertEqual(ec.hashes(resume), before)

    def test_a_restart_never_writes_into_its_staged_dump(self):
        g = ec.staging_guard
        base = dict(ec.OUTPUT_LAYOUT, GlobalDir=".", RestartDumpNumber="0",
                    **{k: "0" for k in ec.OUTPUT_MODES_OFF + ec.ORDER_OFF})
        P = lambda **kw: dict(base, **kw)
        self.assertEqual(g("DD0005", "DD0005", P(DataDumpNumber="5")), ({"DataDumpNumber": "6"}, []))
        self.assertEqual(g("DD0005", "DD0005", P(DataDumpNumber="6")), ({}, []))
        self.assertEqual(g("RD0000", "RedshiftOutput0000", P(DataDumpNumber="0",
                           **{"CosmologyOutputRedshift[1]": "25.0"})), ({}, []))   # consumed slot omitted
        refused = {
            "no counter": ("DD0005", "DD0005", base),
            "a pending slot is the staged RD": ("RD0000", "RedshiftOutput0000",
                                                P(DataDumpNumber="3", **{"CosmologyOutputRedshift[0]": "30.0"})),
            "custom redshift name": ("RD0000", "RedshiftOutput0000",
                                     P(DataDumpNumber="3", **{"CosmologyOutputRedshiftName[1]": "z25"})),
            "./DD alias (Dots' 03:53 UTC example)": ("DD0005", "DD0005", P(DataDumpNumber="5", DataDumpDir="./DD")),
            "./RD alias": ("RD0000", "RedshiftOutput0000", P(DataDumpNumber="3", RedshiftDumpDir="./RD",
                                                             **{"CosmologyOutputRedshift[0]": "30.0"})),
            "stem ending in digits": ("DD10005", "DD10005", P(DataDumpNumber="5", DataDumpDir="DD1",
                                                              DataDumpName="DD1")),
            "overlapping names": ("DD0005", "DD0005", P(DataDumpNumber="9", RestartDumpName="DD")),
            "GlobalDir a path": ("DD0005", "DD0005", P(DataDumpNumber="9", GlobalDir="/x")),
            "GlobalDir ./": ("DD0005", "DD0005", P(DataDumpNumber="9", GlobalDir="./")),
            "GlobalDir missing": ("DD0005", "DD0005", {k: v for k, v in P(DataDumpNumber="9").items()
                                                       if k != "GlobalDir"}),
            "LocalDir": ("DD0005", "DD0005", P(DataDumpNumber="9", LocalDir="/scratch")),
            "history dumps on": ("DD0005", "DD0005", P(DataDumpNumber="9", dtHistoryDump="0.1")),
            "output mode not stated": ("DD0005", "DD0005", {k: v for k, v in P(DataDumpNumber="9").items()
                                                            if k != "OutputOnDensity"}),
            "counter not a number": ("DD0005", "DD0005", P(DataDumpNumber="5.0")),
            "counter too large": ("DD0005", "DD0005", P(DataDumpNumber="9999")),
            "slot not finite": ("RD0001", "RedshiftOutput0001", P(DataDumpNumber="3",
                                                                  **{"CosmologyOutputRedshift[0]": "nan"})),
            "slot index malformed": ("RD0001", "RedshiftOutput0001", P(DataDumpNumber="3",
                                                                       **{"CosmologyOutputRedshift[x]": "25"})),
            "staged name not native": ("DD0005", "data0005", P(DataDumpNumber="9")),
            "staged dir not native": ("out/DD0005", "DD0005", P(DataDumpNumber="9")),
            "restart dump staged": ("RS0002", "restart0002", P(DataDumpNumber="7")),
            "particles grouped by type": ("DD0005", "DD0005", P(DataDumpNumber="9", OutputParticleTypeGrouping="1")),
            "star formation on": ("DD0005", "DD0005", P(DataDumpNumber="9", StarParticleCreation="2")),
            "grouping not stated": ("DD0005", "DD0005", {k: v for k, v in P(DataDumpNumber="9").items()
                                                         if k != "OutputParticleTypeGrouping"}),
            "active particles": ("DD0005", "DD0005", P(DataDumpNumber="9",
                                                       **{"AppendActiveParticleType": "PopIII"})),
            "rebuild skipped": ("DD0005", "DD0005", P(DataDumpNumber="9",
                                                      **{"RebuildHierarchyCycleSkip[0]": "2"})),
            "conduction rebuilds": ("DD0005", "DD0005", P(DataDumpNumber="9",
                                                          ConductionDynamicRebuildHierarchy="1")),
        }
        for why, args in refused.items():
            with self.subTest(why):
                self.assertTrue(g(*args)[1], why)
        with tempfile.TemporaryDirectory() as root:
            fake = FakeEnzo([[(3, 40, 61.0, "data")], [(4, 90, 30.0, "data")]])
            a = adapter(root, fake)
            first = a.invoke(None, 86400.0)
            self.assertTrue(a.close_attempt())
            resume = first.dumps[0][2]
            with open(resume) as f:
                text = f.read()
            with open(resume, "w") as f:
                f.write(ec.set_params(text, {"DataDumpNumber": "3"}))
            seen = []
            real = fake.__call__

            def spy(argv, cwd, timeout=None, on_start=None):
                seen.append(ec.read_params(argv[argv.index("-r") + 1]).get("DataDumpNumber"))
                return real(argv, cwd, timeout, on_start)
            a.execute = spy
            a.invoke(resume, 3600.0)
            self.assertTrue(a.close_attempt())
            self.assertEqual(seen, ["4"])
            with open(resume, "a") as f:
                f.write("GlobalDir = /elsewhere\n")
            with self.assertRaisesRegex(RuntimeError, "GlobalDir"):
                a.invoke(resume, 3600.0)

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
            self.assertTrue(any(p.endswith("DD9999/DD9999") for p in found))
            self.assertTrue(any(p.endswith("DD9998/DD9998") for p in found))   # HDF5 alone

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
            self.assertEqual(len(fake.timeouts), 1)
            self.assertTrue(3590.0 < fake.timeouts[0] <= 3600.0)   # less the setup time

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
                                alive=lambda pid, b: pid == 7, file_time=lambda d, s: s + 600.0,
                                group_alive=lambda pid: pid == 9, marked=lambda m: [])
            a.wall = lambda: t[0]                            # the diagnostics' wall clock
            self.assertIsNone(a.reconcile())
            att = os.path.join(root, "attempt-001")
            os.makedirs(att)
            a._inflight(attempt=att, state="running", started=1000.0, deadline=4600.0, pid=7)
            t[0] = 5000.0
            with self.assertRaises(chain.StopRun):            # still running: nothing starts
                a.reconcile()
            a._inflight(pid=9)
            with self.assertRaises(chain.StopRun):            # leader gone, a rank still runs
                a.reconcile()
            a._inflight(pid=8)
            out = a.reconcile()
            self.assertEqual((out["ran_s"], out["down_s"], out["charge_s"]), (600.0, 3400.0, 4000.0))
            self.assertEqual(out["attempt"], att)
            t[0] = 9000.0
            self.assertEqual(a.reconcile(), out)              # the same until it is closed
            a.close_attempt()
            self.assertIsNone(a.reconcile())
            with open(os.path.join(att, "attempt.json")) as f:
                self.assertEqual(json.load(f)["state"], "interrupted")

    def test_reconcile_refuses_uncertain_ownership(self):
        with tempfile.TemporaryDirectory() as root:
            att = os.path.join(root, "attempt-001")
            os.makedirs(att)
            for marked in (lambda m: None, lambda m: [4242]):
                a = ec.Segment1Enzo(root, "/opt/enzo", 8, seg1_text(), PH, final_z=30.0,
                                    execute=FakeEnzo([]), clock=lambda: 50.0,
                                    alive=lambda pid, b: False, group_alive=lambda pid: False,
                                    marked=marked)
                a._inflight(attempt=att, state="starting", started=10.0, deadline=40.0, pid=None)
                with self.assertRaises(chain.StopRun):       # crash before the pid was written
                    a.reconcile()
            a = ec.Segment1Enzo(root, "/opt/enzo", 8, seg1_text(), PH, final_z=30.0,
                                execute=FakeEnzo([]), clock=lambda: 50.0,
                                alive=lambda pid, b: False, group_alive=lambda pid: False,
                                marked=lambda m: [])
            self.assertEqual(a.reconcile()["state_found"], "starting")   # listed: none owns it

    def test_marker_reaches_every_process(self):
        with tempfile.TemporaryDirectory() as d:
            ec.execute_enzo(["/bin/sh", "-c", f"echo ${ec.ATTEMPT_ENV}"], d, timeout=10)
            with open(os.path.join(d, "enzo.log")) as f:
                self.assertEqual(f.read().strip(), os.path.realpath(d))
            pids = []
            import threading
            th = threading.Thread(target=ec.execute_enzo,
                                  args=(["/bin/sh", "-c", "sleep 3 & wait"], d),
                                  kwargs={"timeout": 10, "on_start": pids.append})
            from experiments.stg04_3d.driver import worker as wk
            wk.REQUIRE_SINGLE_THREAD = False      # this test drives the launch from a helper thread
            try:
                th.start()
                import time as _t
                _t.sleep(0.5)
                found = ec._marked(os.path.realpath(d))
                th.join()
            finally:
                wk.REQUIRE_SINGLE_THREAD = True
            if found is not None:                              # /proc readable here
                self.assertGreaterEqual(len(found), 2)        # the shell and its child
                self.assertIn(pids[0], found)

    def test_one_deadline_bounds_enzo(self):
        with tempfile.TemporaryDirectory() as root:
            calls = []

            def ex(argv, cwd, timeout=None, on_start=None):
                calls.append(timeout)
                return 0
            t = [100.0]
            a = ec.Segment1Enzo(root, "/opt/enzo", 8, seg1_text(), PH, final_z=30.0, execute=ex,
                                clock=lambda: t[0], deadline=lambda: 1300.0)
            a.invoke(None, 3600.0)
            self.assertEqual(calls, [1200.0])                 # what is left, not the interval
            a.close_attempt()
            a = ec.Segment1Enzo(root, "/opt/enzo", 8, seg1_text(), PH, final_z=30.0, execute=ex,
                                clock=lambda: t[0], deadline=lambda: 100.0)
            with self.assertRaises(RuntimeError):
                a.invoke(None, 3600.0)

    def test_execute_enzo_wall_timeout(self):
        with tempfile.TemporaryDirectory() as d:
            pids = []
            rc = ec.execute_enzo(["/bin/sleep", "30"], d, timeout=0.5, on_start=pids.append)
            self.assertEqual(rc, ec.TIMEOUT_RC)
            self.assertTrue(pids)
            self.assertEqual(ec.execute_enzo(["/bin/true"], d, timeout=10), 0)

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
                  "rescan": False, "final": None, "interrupted": [], "seals": {"DD0001/DD0001": "a" * 64},
                  "tries": {"next": 2, "open": None}}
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

            run = Segment1Runner(invoke=a.invoke, close_attempt=a.close_attempt,
                                 current_attempt=a.current_attempt, verify=lambda n: True,
                                 delete=lambda n: deleted.append(n) or True, gate=lambda: None,
                                 pause=pause, clock=clock, tries=ft.make(clock, 36 * 3600.0),
                                 bind_try=lambda k: setattr(a, "try_key", k), prove_gone=a.proved_gone, scan=a.scan,
                                 journal=ec.journal_writer(root))
            final = run.write()
            self.assertTrue(final.endswith("DD0002"))
            self.assertEqual(len(run.lineage), 2)
            self.assertEqual(len(deleted), 1)                 # the first chunk's dump released
            fresh = ec.load_state(root, Segment1Runner(*[None] * 8))
            self.assertEqual(fresh.final, final)

    def test_same_time_mixed_phase_is_never_promoted(self):
        # Dots' 01:07 UTC review: a synthetic negative control through the real scanner and
        # runner; native runs wrote no such pair (spec §7a, z = 30), so the phases are forced
        for second in ([(2, 50, 55.0, "data", 1), (0, 50, 55.0, "redshift", 0)],     # mid-segment
                       [(2, 90, 30.0, "data", 1), (0, 90, 30.0, "redshift", 0)]):    # at the end
            with tempfile.TemporaryDirectory() as root:
                fake = FakeEnzo([[(1, 40, 61.0, "data")], second])
                a = adapter(root, fake)
                deleted = []

                def pause(why):
                    raise chain.StopRun(why)
                run = Segment1Runner(invoke=a.invoke, close_attempt=a.close_attempt,
                                     current_attempt=a.current_attempt, verify=lambda n: True,
                                     delete=lambda n: deleted.append(n) or True, gate=lambda: None,
                                     pause=pause, clock=lambda: 0.0, tries=ft.make(lambda: 0.0, 36 * 3600.0),
                                     bind_try=lambda k: setattr(a, "try_key", k), prove_gone=a.proved_gone, scan=a.scan,
                                     journal=ec.journal_writer(root), select_endpoint=a.select_endpoint)
                with self.assertRaises(chain.Failure) as cm:
                    run.write()
                self.assertIn("no restartable checkpoint", str(cm.exception))
                self.assertIn("different phases", str(cm.exception))
                self.assertTrue(run.resume.endswith("DD0001"))           # the earlier point kept
                self.assertEqual([os.path.basename(x) for x in run.lineage], ["DD0001"])
                self.assertIsNone(run.final)
                self.assertEqual(deleted, [])                              # nothing released
                names = sorted(os.path.basename(x) for x in run.held + run.evidence)
                self.assertEqual(names, ["DD0001", "DD0002", "RedshiftOutput0000"])
                for x in run.held + run.evidence:
                    self.assertTrue(os.path.exists(x))                     # every file kept
                fresh = ec.load_state(root, Segment1Runner(*[None] * 8))   # and so journaled
                self.assertTrue(fresh.resume.endswith("DD0001"))

    def _runner(self, root, fake, verify):
        a = adapter(root, fake)
        deleted = []

        def pause(why):
            raise chain.StopRun(why)
        run = Segment1Runner(invoke=a.invoke, close_attempt=a.close_attempt,
                             current_attempt=a.current_attempt, verify=verify,
                             delete=lambda n: deleted.append(n) or True, gate=lambda: None,
                             pause=pause, clock=lambda: 0.0, tries=ft.make(lambda: 0.0, 36 * 3600.0),
                             bind_try=lambda k: setattr(a, "try_key", k), prove_gone=a.proved_gone, scan=a.scan,
                             journal=ec.journal_writer(root), select_endpoint=a.select_endpoint)
        return run, deleted

    def _kept_earlier(self, root, run, deleted, names):
        self.assertTrue(run.resume.endswith("DD0001"))                   # the earlier point kept
        self.assertEqual([os.path.basename(x) for x in run.lineage], ["DD0001"])
        self.assertIsNone(run.final)
        self.assertEqual(deleted, [])                                      # nothing released
        self.assertEqual(sorted(os.path.basename(x) for x in run.held + run.evidence), names)
        for x in run.held + run.evidence:
            self.assertTrue(os.path.exists(x))                             # every file kept
        fresh = ec.load_state(root, Segment1Runner(*[None] * 8))           # and so journaled
        self.assertTrue(fresh.resume.endswith("DD0001"))
        self.assertEqual([os.path.basename(x) for x in fresh.lineage], ["DD0001"])
        self.assertIsNone(fresh.final)
        self.assertEqual(sorted(os.path.basename(x) for x in fresh.held + fresh.evidence), names)

    def test_a_same_cycle_peer_that_fails_verification_stops_the_cycle(self):
        # Dots' 03:12 and 01:07 UTC reviews: two same-phase saves of one state, one failing its
        # verification, mid-segment and at the end: the cycle is not used, nothing is promoted
        for second in ([(2, 50, 55.0, "data", 1), (0, 50, 55.0, "redshift", 1)],
                       [(2, 90, 30.0, "data", 1), (0, 90, 30.0, "redshift", 1)]):
            with self.subTest(cycle=second[0][1]), tempfile.TemporaryDirectory() as root:
                fake = FakeEnzo([[(1, 40, 61.0, "data")], second])
                run, deleted = self._runner(root, fake, lambda n: "RedshiftOutput" not in n)
                with self.assertRaises(chain.Failure):
                    run.write()
                self._kept_earlier(root, run, deleted, ["DD0001", "DD0002", "RedshiftOutput0000"])

    def test_a_chunk_ending_on_phase_0_saves_only_is_never_promoted(self):
        # the endpoint written with phase 0 only (no restartable stop at z = 30)
        for second in ([(2, 90, 30.0, "data", 0)], [(2, 90, 30.0, "data", 0), (0, 90, 30.0, "redshift", 0)]):
            with self.subTest(n=len(second)), tempfile.TemporaryDirectory() as root:
                fake = FakeEnzo([[(1, 40, 61.0, "data")], second])
                run, deleted = self._runner(root, fake, lambda n: True)
                with self.assertRaises(chain.Failure) as cm:
                    run.write()
                self.assertIn("no restartable checkpoint", str(cm.exception))
                names = ["DD0001", "DD0002"] + (["RedshiftOutput0000"] if len(second) == 2 else [])
                self._kept_earlier(root, run, deleted, sorted(names))

    def test_interrupted_attempt_charged_and_rescanned(self):
        # a cut after the attempt's in-flight record named its begun try: reconcile proves the
        # launch gone, and that same try is settled once (W2, Dots Dec 30 19:24 UTC)
        with tempfile.TemporaryDirectory() as root:
            t = [10000.0]

            def clock():
                t[0] += 60.0
                return t[0]
            fake = FakeEnzo([[(2, 90, 30.0, "data")]])
            a = ec.Segment1Enzo(root, "/opt/enzo", 8, seg1_text(), PH, final_z=30.0, execute=fake,
                                clock=clock, alive=lambda pid, b: False,
                                file_time=lambda d, s: s + 1200.0,
                                group_alive=lambda pid: False, marked=lambda m: [])
            charged = []
            tries = ft.make(clock, 36 * 3600.0, charges=charged)
            key = tries.reserve()
            iv = tries.begin(eo.DAY_S)
            d1 = os.path.join(root, "attempt-001", "DD0001")
            os.makedirs(d1)
            open(os.path.join(d1, "DD0001.cpu0000"), "w").close()
            a._inflight(attempt=os.path.dirname(d1), state="running", started=iv["start"],
                        deadline=iv["deadline"], pid=99, **{"try": key})

            def pause(why):
                raise chain.StopRun(why)
            run = Segment1Runner(invoke=a.invoke, verify=lambda n: True, delete=lambda n: True,
                                 gate=lambda: None, pause=pause, clock=clock, tries=tries,
                                 bind_try=lambda k: setattr(a, "try_key", k), prove_gone=a.proved_gone,
                                 scan=a.scan, journal=ec.journal_writer(root),
                                 reconcile=a.reconcile, close_attempt=a.close_attempt,
                                 select_endpoint=a.select_endpoint)
            final = run.write()
            self.assertTrue(final.endswith("DD0002"))
            self.assertEqual(tries.ledger.interval(key)["start"], iv["start"])   # its own start
            self.assertIsNotNone(tries.ledger.interval(key)["end"])              # settled once
            self.assertEqual(len(charged), 2)                     # that try, then the new one
            self.assertEqual(run.interrupted[0]["ran_s"], 1200.0)
            self.assertTrue(any(e.endswith("DD0001/DD0001") for e in run.evidence))
            self.assertFalse(os.path.exists(os.path.join(root, ec.INFLIGHT)))

    def test_crash_between_charge_and_close_charges_once(self):
        # settled in the ledger and the journal, then the driver died before the close: the
        # record still names the try, whose stored end is reused; nothing is settled again
        with tempfile.TemporaryDirectory() as root:
            t = [10000.0]

            def clock():
                t[0] += 60.0
                return t[0]
            charged = []
            tries = ft.make(clock, 36 * 3600.0, charges=charged)
            key = tries.reserve()
            iv = tries.begin(eo.DAY_S)
            att = os.path.join(root, "attempt-001")
            os.makedirs(att)
            a = ec.Segment1Enzo(root, "/opt/enzo", 8, seg1_text(), PH, final_z=30.0,
                                execute=FakeEnzo([[(2, 90, 30.0, "data")]]), clock=clock,
                                alive=lambda pid, b: False, group_alive=lambda pid: False,
                                marked=lambda m: [], file_time=lambda d, s: s)
            a._inflight(attempt=att, state="exited", started=iv["start"], deadline=iv["deadline"],
                        pid=99, **{"try": key})
            settled = tries.settle()                          # settled, then the driver died
            charged.clear()

            def pause(why):
                raise chain.StopRun(why)
            run = Segment1Runner(invoke=a.invoke, verify=lambda n: True, delete=lambda n: True,
                                 gate=lambda: None, pause=pause, clock=clock, tries=tries,
                                 bind_try=lambda k: setattr(a, "try_key", k), prove_gone=a.proved_gone, scan=a.scan,
                                 journal=ec.journal_writer(root), reconcile=a.reconcile,
                                 close_attempt=a.close_attempt, current_attempt=a.current_attempt,
                                 select_endpoint=a.select_endpoint)
            run.write()
            self.assertEqual(len(run.interrupted), 1)
            self.assertEqual(tries.ledger.interval(key), settled)   # its stored end, reused
            self.assertEqual(sorted(tries.ledger.st["intervals"]), [key, "s1/try-1"])
            self.assertEqual(len(charged), 1)                 # only the new try was settled


class LaunchAndOwnership(unittest.TestCase):
    """Dots ebd2125 third review, item 4: the launch waits for the pid to be recorded; reloads
    run under the attempt's identity; an incomplete process listing stops; a journaled final
    result is reconciled before it is returned."""

    def test_enzo_starts_only_after_the_pid_is_recorded(self):
        import time as _t
        with tempfile.TemporaryDirectory() as d:
            ran = os.path.join(d, "ran")

            def record(pid):
                _t.sleep(0.3)
                self.assertFalse(os.path.exists(ran))          # nothing ran before this returned
            self.assertEqual(ec.execute_enzo(["/bin/sh", "-c", f"touch {ran}"], d, timeout=10,
                                             on_start=record), 0)
            self.assertTrue(os.path.exists(ran))

    def test_failure_to_record_the_pid_runs_nothing(self):
        import time as _t
        with tempfile.TemporaryDirectory() as d:
            ran = os.path.join(d, "ran")
            pids = []

            def fail(pid):
                pids.append(pid)
                raise OSError("disk full")
            with self.assertRaises(OSError):
                ec.execute_enzo(["/bin/sh", "-c", f"touch {ran}"], d, timeout=10, on_start=fail)
            _t.sleep(0.3)
            self.assertFalse(os.path.exists(ran))
            with self.assertRaises(ProcessLookupError):
                os.killpg(pids[0], 0)

    def test_reload_runs_under_the_attempt_identity(self):
        import threading
        import time as _t
        with tempfile.TemporaryDirectory() as root:
            a = ec.Segment1Enzo(root, "/opt/enzo", 8, seg1_text(), PH, final_z=30.0,
                                execute=FakeEnzo([]), clock=_t.time)
            att = os.path.join(root, "attempt-001")
            os.makedirs(att)
            a._inflight(attempt=att, state="exited", started=_t.time(), deadline=_t.time() + 60,
                        pid=None)
            scratch = os.path.join(root, "evidence", "restart-check-0001")
            os.makedirs(scratch)
            run = a.reload_execute(ec.execute_enzo)
            th = threading.Thread(target=run, args=(["/bin/sleep", "2"], scratch), kwargs={"timeout": 10})
            from experiments.stg04_3d.driver import worker as wk
            wk.REQUIRE_SINGLE_THREAD = False      # this test drives the reload from a helper thread
            self.addCleanup(setattr, wk, "REQUIRE_SINGLE_THREAD", True)
            th.start()
            _t.sleep(0.5)
            try:
                with open(os.path.join(root, ec.INFLIGHT)) as f:
                    rec = json.load(f)
                self.assertEqual(len(rec["reload_pids"]), 1)
                found = ec._marked(os.path.realpath(att))
                if found is not None:
                    self.assertIn(rec["reload_pids"][0], found)    # the reload carries it
                with self.assertRaises(chain.StopRun):                 # a crash now: no relaunch
                    a.reconcile()
            finally:
                th.join()
            with self.assertRaises(RuntimeError):                      # no open attempt: refused
                a.close_attempt()
                a.reload_execute(ec.execute_enzo)(["true"], scratch)

    def test_incomplete_listing_stops_even_with_a_pid(self):
        with tempfile.TemporaryDirectory() as root:
            att = os.path.join(root, "attempt-001")
            os.makedirs(att)
            a = ec.Segment1Enzo(root, "/opt/enzo", 8, seg1_text(), PH, final_z=30.0,
                                execute=FakeEnzo([]), clock=lambda: 50.0,
                                alive=lambda pid, b: False, group_alive=lambda pid: False,
                                marked=lambda m: None)
            a._inflight(attempt=att, state="running", started=10.0, deadline=40.0, pid=1234)
            with self.assertRaises(chain.StopRun):
                a.reconcile()

    def test_journaled_final_is_reconciled_before_it_is_returned(self):
        # the final result journaled, the try still open (a cut before its settle): reconcile
        # proves the launch gone and settles that try once; nothing relaunches
        with tempfile.TemporaryDirectory() as root:
            charged = []
            tries = ft.make(lambda: 9000.0, 36 * 3600.0, charges=charged)
            key = tries.reserve()
            iv = tries.begin(eo.DAY_S)
            att = os.path.join(root, "attempt-001")
            os.makedirs(att)
            a = ec.Segment1Enzo(root, "/opt/enzo", 8, seg1_text(), PH, final_z=30.0,
                                execute=FakeEnzo([]), clock=lambda: 9000.0,
                                alive=lambda pid, b: False, group_alive=lambda pid: False,
                                marked=lambda m: [], file_time=lambda d, s: s)
            a._inflight(attempt=att, state="exited", started=iv["start"], deadline=iv["deadline"],
                        pid=99, **{"try": key})
            ec.journal_writer(root)({"resume": "x", "lineage": ["x"], "held": ["x"],
                                     "evidence": [], "pending": [], "rescan": False,
                                     "final": "x", "interrupted": [], "seals": {},
                                     "tries": dict(tries.state)})
            calls = []
            run = Segment1Runner(invoke=lambda *a_: calls.append(a_), verify=lambda n: True,
                                 delete=lambda n: True, gate=lambda: None, pause=None,
                                 clock=lambda: 9000.0, tries=tries, scan=a.scan,
                                 journal=ec.journal_writer(root), reconcile=a.reconcile,
                                 close_attempt=a.close_attempt, current_attempt=a.current_attempt)
            tries.save = run._save
            ec.load_state(root, run)
            self.assertEqual(run.write(), "x")
            self.assertEqual(calls, [])                               # no relaunch
            self.assertEqual(len(charged), 1)                         # settled once
            self.assertFalse(os.path.exists(os.path.join(root, ec.INFLIGHT)))
            self.assertEqual(run.write(), "x")
            self.assertEqual(len(charged), 1)


class AfterRelease(unittest.TestCase):
    """Dots ebd2125 fourth review, item 1: after the launch is released, an interrupted driver
    stops the group, a leader that exits on TERM does not leave its workers, and the in-flight
    record stays open while anything of the attempt may run."""

    def test_interrupt_during_wait_stops_the_group(self):
        import signal as _s
        with tempfile.TemporaryDirectory() as d:
            pids = []

            def boom(signum, frame):
                raise KeyboardInterrupt
            old = _s.signal(_s.SIGALRM, boom)
            _s.setitimer(_s.ITIMER_REAL, 0.5)
            try:
                with self.assertRaises(KeyboardInterrupt):
                    ec.execute_enzo(["/bin/sh", "-c", "sleep 30 & sleep 30"], d, timeout=60,
                                    on_start=pids.append)
            finally:
                _s.setitimer(_s.ITIMER_REAL, 0)
                _s.signal(_s.SIGALRM, old)
            self.assertTrue(ec.group_gone(pids[0]))          # its worker went with it

    def test_worker_that_outlives_its_leader_is_stopped(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as d, mock.patch.object(ec, "TERM_GRACE_S", 0.5):
            pids = []
            # the leader exits on TERM; its worker ignores TERM
            rc = ec.execute_enzo(["/bin/sh", "-c", "(trap '' TERM; sleep 30) & exec sleep 30"], d,
                                 timeout=0.5, on_start=pids.append)
            self.assertEqual(rc, ec.TIMEOUT_RC)
            self.assertTrue(ec.group_gone(pids[0]))

    def test_record_kept_while_anything_may_run(self):
        with tempfile.TemporaryDirectory() as root:
            att = os.path.join(root, "attempt-001")
            os.makedirs(att)
            state = {"marked": [4242]}
            a = ec.Segment1Enzo(root, "/opt/enzo", 8, seg1_text(), PH, final_z=30.0,
                                execute=FakeEnzo([]), clock=lambda: 50.0,
                                alive=lambda pid, b: False, group_alive=lambda pid: False,
                                marked=lambda m: state["marked"], file_time=lambda d, s: s)
            a._inflight(attempt=att, state="exited", started=10.0, deadline=40.0, pid=99)
            self.assertFalse(a.close_attempt())                # a marked worker survives
            self.assertTrue(os.path.exists(os.path.join(root, ec.INFLIGHT)))
            with self.assertRaises(chain.StopRun):
                a.reconcile()                                   # so nothing new starts
            state["marked"] = None
            self.assertFalse(a.close_attempt())                # cannot be told: kept
            state["marked"] = []
            self.assertTrue(a.reconcile())                      # gone: reconciled once
            self.assertTrue(a.close_attempt())
            self.assertFalse(os.path.exists(os.path.join(root, ec.INFLIGHT)))


class StrayWorkers(unittest.TestCase):
    """Dots ebd2125 fifth review, item 1: a leader that exits 0 and leaves workers fails the
    current leg; nothing it wrote is adopted."""

    def test_zero_exit_with_a_surviving_worker_is_not_success(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as d, mock.patch.object(ec, "TERM_GRACE_S", 0.5):
            pids = []
            rc = ec.execute_enzo(["/bin/sh", "-c", "sleep 30 & exit 0"], d, timeout=10,
                                 on_start=pids.append)
            self.assertEqual(rc, ec.STRAY_RC)
            self.assertTrue(ec.group_gone(pids[0]))

    def test_endpoint_not_adopted_while_a_worker_remains(self):
        with tempfile.TemporaryDirectory() as root:
            fake = FakeEnzo([[(2, 90, 30.0, "data")]])              # an apparent endpoint
            a = ec.Segment1Enzo(root, "/opt/enzo", 8, seg1_text(), PH, final_z=30.0,
                                execute=fake, clock=lambda: 100.0, alive=lambda pid, b: False,
                                group_alive=lambda pid: False, marked=lambda m: [4242])

            def pause(why):
                raise chain.StopRun(why)
            run = Segment1Runner(invoke=a.invoke, verify=lambda n: True, delete=lambda n: True,
                                 gate=lambda: None, pause=pause, clock=lambda: 100.0,
                                 tries=ft.make(lambda: 100.0, 36 * 3600.0), bind_try=lambda k: setattr(a, "try_key", k), prove_gone=a.proved_gone,
                                 scan=a.scan, close_attempt=a.close_attempt,
                                 reconcile=a.reconcile, select_endpoint=a.select_endpoint)
            with self.assertRaises(chain.StopRun):              # containment: a pause, not a failure
                run.write()                                     # (overlap step 2b-2, part 1)
            self.assertIsNone(run.final)
            self.assertIsNone(run.resume)
            self.assertEqual(run.held, [])
            self.assertTrue(os.path.exists(os.path.join(root, ec.INFLIGHT)))   # kept open
            with self.assertRaises(chain.StopRun):
                run.write()                                     # nothing new starts

    def test_reload_with_a_surviving_worker_fails(self):
        with tempfile.TemporaryDirectory() as root:
            a = ec.Segment1Enzo(root, "/opt/enzo", 8, seg1_text(), PH, final_z=30.0,
                                execute=FakeEnzo([]), clock=lambda: 100.0,
                                alive=lambda pid, b: False, group_alive=lambda pid: False,
                                marked=lambda m: [4242])
            att = os.path.join(root, "attempt-001")
            os.makedirs(att)
            a._inflight(attempt=att, state="exited", started=10.0, deadline=1e9, pid=None)
            with self.assertRaises(chain.CleanupIncomplete):    # the same pause as any unproved cleanup
                a.reload_execute(lambda argv, cwd, timeout=None, on_start=None: 0)(["x"], att)
            self.assertEqual(a._inflight()["state"], "unsettled")


if __name__ == "__main__":
    unittest.main()


class Ownership(unittest.TestCase):
    """Dots, Dec 26 15:07 UTC: segment 1 and the shared adapter never launch over an open attempt;
    a close that does not confirm keeps its marker and pauses, also after the endpoint is
    promoted; a refusal before launch is identifiable and charges or closes nothing."""

    def make(self, root, chunks, clock):
        return ec.Segment1Enzo(root, "/opt/enzo", 8, seg1_text(), PH, final_z=30.0,
                               execute=FakeEnzo(chunks), clock=clock, alive=lambda pid, b: False,
                               group_alive=lambda pid: False, marked=lambda m: [],
                               file_time=lambda d, s: s)

    def runner(self, root, a, led, clock, refuse=None):
        def pause(why):
            raise chain.StopRun(why)
        close = a.close_attempt
        if refuse is not None:
            def close():
                if refuse[0] > 0:
                    refuse[0] -= 1
                    return False                     # e.g. a worker still listed: the marker stays
                return a.close_attempt()
        from experiments.stg04_3d.driver.tries import Tries
        tries = Tries(led, "T2:test", "s1")      # a controller's own view of the one ledger
        run = Segment1Runner(invoke=a.invoke, verify=lambda n: True, delete=lambda n: True,
                             gate=lambda: None, pause=pause, clock=clock, tries=tries,
                             bind_try=lambda k: setattr(a, "try_key", k), prove_gone=a.proved_gone,
                             scan=a.scan, journal=ec.journal_writer(root), reconcile=a.reconcile,
                             close_attempt=close, current_attempt=a.current_attempt,
                             select_endpoint=a.select_endpoint)
        tries.save = run._save
        return run

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.t = [10000.0]
        self.led = ft.make(self.clock, 36 * 3600.0, path=os.path.join(self.root, "ledger.json")).ledger

    def keys(self):
        return sorted(self.led.st["intervals"])

    def tearDown(self):
        import shutil
        self.led.close()
        shutil.rmtree(self.root)

    def clock(self):
        self.t[0] += 60.0
        return self.t[0]

    def attempts(self):
        return sorted(d for d in os.listdir(self.root) if d.startswith("attempt-"))

    def test_the_adapter_refuses_an_open_attempt_before_allocating_one(self):
        from experiments.stg04_3d.driver.segment1 import OpenAttempt
        a = self.make(self.root, [[(2, 90, 30.0, "data")]], self.clock)
        att = os.path.join(self.root, "attempt-001")
        os.makedirs(att)
        a._inflight(attempt=att, state="running", started=5000.0, deadline=90000.0, pid=99)
        before = open(os.path.join(self.root, ec.INFLIGHT)).read()
        with self.assertRaises(OpenAttempt):
            a.invoke(None, 3600.0)
        self.assertEqual(self.attempts(), ["attempt-001"])          # nothing allocated
        self.assertEqual(open(os.path.join(self.root, ec.INFLIGHT)).read(), before)

    def test_an_open_record_stops_before_preflight_whatever_reconciles_it(self):
        """Dots, 15:45 UTC: with a record left open and no reconcile wired, or a reconcile that
        returns None, no new attempt's preflight runs: the gate is not asked, nothing is charged,
        and the old record is not closed."""
        for why in ("no reconcile", "a reconcile that finds nothing"):
            with self.subTest(why):
                self.tearDown()
                self.setUp()
                a = self.make(self.root, [[(2, 90, 30.0, "data")]], self.clock)
                att = os.path.join(self.root, "attempt-001")
                os.makedirs(att)
                a._inflight(attempt=att, state="running", started=5000.0, deadline=90000.0, pid=99)
                before = open(os.path.join(self.root, ec.INFLIGHT)).read()
                run = self.runner(self.root, a, self.led, self.clock)
                asked = []
                run.gate = lambda: asked.append(1) or (_ for _ in ()).throw(chain.StopRun("no space"))
                run.reconcile = None if why == "no reconcile" else (lambda: None)
                with self.assertRaises(chain.StopRun) as e:
                    run.write()
                self.assertIn("still open", str(e.exception))
                self.assertEqual(asked, [])                              # no preflight
                self.assertEqual((self.led.used_s(), self.keys()), (0.0, []))   # no try reserved
                self.assertEqual(open(os.path.join(self.root, ec.INFLIGHT)).read(), before)
                self.assertEqual(self.attempts(), ["attempt-001"])

    def test_a_preflight_refusal_with_no_record_is_settled_under_its_try(self):
        a = self.make(self.root, [[(2, 90, 30.0, "data")]], self.clock)
        run = self.runner(self.root, a, self.led, self.clock)
        run.gate = lambda: (_ for _ in ()).throw(chain.StopRun("no space"))
        with self.assertRaises(chain.StopRun):
            run.write()
        self.assertGreater(self.led.used_s(), 0.0)                       # the preflight's own time
        self.assertEqual(self.keys(), ["s1/try-0"])                      # under its reserved try
        self.assertIsNotNone(self.led.interval("s1/try-0")["end"])       # settled, zero launches
        self.assertEqual(self.attempts(), [])

    def test_a_failed_launch_whose_close_is_refused_keeps_both(self):
        a = self.make(self.root, ["crash", [(2, 90, 30.0, "data")]], self.clock)
        refuse = [2]
        run = self.runner(self.root, a, self.led, self.clock, refuse)
        with self.assertRaises(chain.Failure) as e:
            run.write()
        self.assertIn("segment-1 chunk", str(e.exception))               # the real failure
        self.assertIn("could not be closed", str(e.exception))           # and the unsettled close
        cut = a.current_attempt()
        self.assertTrue(cut.endswith("attempt-001"))
        self.assertTrue(any("DD9999" in x for x in run.evidence))        # its evidence kept
        self.assertEqual(self.keys(), ["s1/try-0"])
        used = self.led.used_s()
        with self.assertRaises(chain.StopRun) as e:                      # recovery, still refused
            run.write()
        self.assertIn("could not be closed", str(e.exception))
        self.assertEqual(self.attempts(), ["attempt-001"])               # no launch over it
        self.assertEqual(self.led.used_s(), used)                        # no second debit
        final = run.write()                                              # the close now confirms
        self.assertTrue(final.endswith("DD0002"))
        self.assertEqual(self.attempts(), ["attempt-001", "attempt-002"])
        self.assertEqual(self.keys(), ["s1/try-0", "s1/try-1"])

    def test_a_refused_close_after_a_launch_pauses_and_hands_on_nothing(self):
        a = self.make(self.root, [[(2, 90, 30.0, "data")]], self.clock)
        refuse = [1]
        run = self.runner(self.root, a, self.led, self.clock, refuse)
        with self.assertRaises(chain.StopRun) as e:
            run.write()                                            # the endpoint is promoted, then
        self.assertIn("could not be closed", str(e.exception))     # its close does not confirm
        self.assertIsNotNone(a.current_attempt())
        used = self.led.used_s()
        self.assertGreater(used, 0.0)
        again = ec.load_state(self.root, self.runner(self.root, self.make(self.root, [], self.clock),
                                                     self.led, self.clock))
        final = again.write()                                      # reconciled, charged once, closed
        self.assertTrue(final.endswith("DD0002"))
        self.assertIsNone(a.current_attempt())
        self.assertEqual(self.led.used_s(), used)                  # no second debit under its key
        self.assertEqual(self.attempts(), ["attempt-001"])         # no new launch

    def test_an_unproved_end_keeps_the_try_open_until_recovery_proves_it(self):
        # Dots, 20:10 UTC, item 3: the proof before the settle; the try's interval runs to the
        # recovery that proves the launch gone, and a replay adds nothing
        a = self.make(self.root, [[(2, 90, 30.0, "data")]], self.clock)
        run = self.runner(self.root, a, self.led, self.clock)
        proofs = [False]
        run.prove_gone = lambda k: proofs.pop(0) if proofs else a.proved_gone(k)
        with self.assertRaises(chain.StopRun) as e:
            run.write()
        self.assertIn("could not be closed", str(e.exception))
        self.assertIsNone(self.led.interval("s1/try-0")["end"])      # still open: not proved gone
        self.assertIsNotNone(a.current_attempt())                   # its record kept
        before = self.t[0]
        again = ec.load_state(self.root, self.runner(self.root, self.make(self.root, [], self.clock),
                                                     self.led, self.clock))
        final = again.write()
        self.assertTrue(final.endswith("DD0002"))
        iv = self.led.interval("s1/try-0")
        self.assertGreater(iv["end"], before)                       # the full time until the proof
        self.assertEqual(again.charged_s, iv["end"] - iv["start"])  # settled once, here
        third = ec.load_state(self.root, self.runner(self.root, self.make(self.root, [], self.clock),
                                                     self.led, self.clock))
        self.assertEqual(third.write(), final)
        self.assertEqual((third.charged_s, self.led.interval("s1/try-0")), (0.0, iv))   # a replay adds nothing

    def test_a_refused_close_on_recovery_pauses_before_any_launch(self):
        a = self.make(self.root, [[(2, 90, 30.0, "data")]], self.clock)
        att = os.path.join(self.root, "attempt-001")
        d1 = os.path.join(att, "DD0001")
        os.makedirs(d1)
        open(os.path.join(d1, "DD0001.cpu0000"), "w").close()
        run = self.runner(self.root, a, self.led, self.clock, refuse=[1])
        key = run.tries.reserve()                  # a cut after the record named its begun try
        iv = run.tries.begin(eo.DAY_S)
        a._inflight(attempt=att, state="running", started=iv["start"], deadline=iv["deadline"],
                    pid=99, **{"try": key})
        with self.assertRaises(chain.StopRun) as e:
            run.write()
        self.assertIn("could not be closed", str(e.exception))
        self.assertEqual(self.attempts(), ["attempt-001"])         # nothing launched over it
        self.assertEqual(a.current_attempt(), att)
        self.assertIsNotNone(self.led.interval(key)["end"])        # settled once its launch was proved gone
        settled = self.led.interval(key)
        final = ec.load_state(self.root, self.runner(self.root, a, self.led, self.clock)).write()
        self.assertTrue(final.endswith("DD0002"))
        self.assertEqual(self.attempts(), ["attempt-001", "attempt-002"])
        self.assertEqual(self.led.interval(key), settled)          # its stored end, reused
        self.assertEqual(self.keys(), ["s1/try-0", "s1/try-1"])    # and only the new try added

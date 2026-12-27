"""The run's lock, manifest, segment binding and launch environment in the real builders
(overlap step 2b-2 part 2 W1; Dots, Dec 27 10:57 UTC)."""
import json
import os
import shutil
import tempfile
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
        le.unbind()
        shutil.rmtree(self.top)

    def build(self, **kw):
        def crash(argv, cwd, timeout=None, on_start=None):
            self.calls.append(cwd)
            return 1
        args = dict(measure=lambda p: 1000.0, clock=lambda: 100.0, ic_dir=self.ics, h5py=tv.FAKE_H5PY,
                    write_check="fletcher32", free_bytes=lambda p: 10 ** 12, binary_sha256="e" * 64,
                    memory_plan=tv.t3_memory(), fixture=True)
        args.update(kw)
        out = args.pop("out", self.out)
        text = args.pop("text", self.text)
        return R.build_runner("T3", out, "/enzo", args.pop("ranks", 8), self.ph, tv.T3.SIZES, 3, crash,
                              text, **args)

    def test_the_lock_and_manifest_come_first_and_the_lock_is_held(self):
        runner, ctx = self.build()
        m = json.load(open(os.path.join(self.out, run_id.MANIFEST)))
        self.assertEqual((m["plan"]["role"], m["plan"]["budget_s"]), ("T3", 2 * 3600.0))
        self.assertEqual(m["plan"]["initial_source"]["ics"]["GridDensity"], ec.sha256(os.path.join(self.ics, "GridDensity")))
        self.assertEqual(ctx["run"].nonce, m["nonce"])
        with self.assertRaises(run_id.RunIdError):          # a second controller, while this one lives
            self.build()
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

    def test_the_production_entry_point_stays_closed(self):
        self.assertFalse(R.PRODUCTION_OPEN)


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


class T2bAdmission(tv.T2bWiring):
    def test_t2b_binds_t2s_nonce_and_stages_only_after_its_admission(self):
        runner, ctx = self.t2b()
        m = json.load(open(os.path.join(self.out, "t2b", run_id.MANIFEST)))
        t2 = json.load(open(os.path.join(self.t2out, run_id.MANIFEST)))
        self.assertEqual(m["plan"]["initial_source"]["t2"]["nonce"], t2["nonce"])
        self.assertNotEqual(m["nonce"], t2["nonce"])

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

    def test_a_refused_t2b_admission_stages_nothing(self):
        out = os.path.join(self.out, "t2b")
        os.makedirs(out)
        open(os.path.join(out, "stray"), "w").close()
        with self.assertRaises(run_id.RunIdError):
            self.t2b()
        self.assertEqual(os.listdir(out), ["stray"])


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
    for cls in (T3Order, Segment2Admission, T2bAdmission, LaunchEnvironment):
        for name in sorted(vars(cls)):
            if name.startswith("test_"):
                suite.addTest(cls(name))
    return suite


if __name__ == "__main__":
    unittest.main()

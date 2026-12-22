"""The launch procedure of the frozen T1 request (Request 5, source notes §38, revised for Dots'
2026-12-22 20:23 UTC review): durable records at every stop, distinct stage outcomes, the CAMB
build bound to later steps, the reviewed commit, and the space floor during commands."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from experiments.stg04_3d.t1 import run as runmod
from experiments.stg04_3d.t1 import stages

COMMIT = "a" * 40


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = os.path.join(self.tmp.name, "out")
        os.makedirs(self.out)
        self.patches = [mock.patch.object(runmod, "OUT", self.out), mock.patch.object(runmod, "cap"),
                        mock.patch("sys.stdout"),
                        mock.patch.object(stages, "binding", lambda: {"b": 1}),
                        mock.patch.object(runmod, "preflight_check",
                                          lambda step, a: {"ok": True, "problems": []}),
                        mock.patch.object(runmod, "camb_record_check", lambda p, c: [])]
        for p in self.patches:
            m = p.start()
            if p.attribute == "cap":
                m.return_value.remaining_s.return_value = 100
                m.return_value.bounded.side_effect = lambda what, fn, *a, **k: fn(*a, **k)
                m.return_value.timeout.side_effect = lambda s: s
        self.camb = os.path.join(self.tmp.name, "camb")
        os.makedirs(os.path.join(self.camb, "camb"))
        with open(os.path.join(self.camb, "camb", "camblib.so"), "wb") as f:
            f.write(b"lib")

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def record(self, step):
        return runmod.read_json_bytes(os.path.join(self.out, f"record-{step}.json"))[0]

    def stage_args(self, step="stageA"):
        return [step, "--execute", "--x-h2", "4e-10", "--camb-path", self.camb, "--commit", COMMIT]


class DurableRecords(Base):
    def test_a_cap_stop_mid_build_leaves_the_commands_so_far(self):
        calls = []

        def ex(cmd, cwd, log, t, *a, **k):
            calls.append(cmd)
            if len(calls) == 2:
                raise runmod.CapReached('{"cap_reached": true}')
            return {"returncode": 0, "argv": cmd}
        with mock.patch.object(runmod, "fetch_commands", lambda: [("f", ["true"], None)]), \
                mock.patch.object(runmod, "verify_sources", lambda: {"x": {"ok": True}}), \
                mock.patch.object(runmod, "build_commands",
                                  lambda: [("b1", ["true"], None), ("b2", ["true"], None)]), \
                mock.patch.object(runmod, "execute", ex):
            with self.assertRaises(runmod.CapReached):
                runmod.main(["build", "--execute", "--x-h2", "4e-10", "--camb-path", self.camb,
                             "--commit", COMMIT])
        r = self.record("build")
        self.assertEqual((r["outcome"], r["completed"]), ("cap_reached", False))
        self.assertEqual([c["label"] for c in r["commands"]], ["f"])
        self.assertIn("CapReached", r["stopped_because"])
        self.assertFalse(os.path.exists(runmod.attempt_path()))

    def test_a_failed_fetch_is_recorded(self):
        with mock.patch.object(runmod, "fetch_commands", lambda: [("f", ["false"], None)]), \
                mock.patch.object(runmod, "execute", lambda *a, **k: {"returncode": 1}):
            with self.assertRaises(SystemExit):
                runmod.main(["build", "--execute", "--x-h2", "4e-10", "--camb-path", self.camb,
                             "--commit", COMMIT])
        r = self.record("build")
        self.assertEqual((r["outcome"], r["completed"]), ("build_failed", False))

    def test_a_stage_stopped_part_way_keeps_its_partial_runs_and_is_not_complete(self):
        runmod.write_attempt({"b": 1}, runmod.input_identity(mock.Mock(x_h2=4e-10, camb_path=self.camb)))

        def run_stage(stage, a, execute, out, progress):
            progress({"runs": [{"problem": "floor_acts"}]})
            raise KeyboardInterrupt
        with mock.patch.object(stages, "run_stage", run_stage):
            with self.assertRaises(KeyboardInterrupt):
                runmod.main(self.stage_args())
        r = self.record("stageA")
        self.assertEqual((r["outcome"], r["completed"]), ("interrupted", False))
        self.assertEqual(r["partial"]["runs"][0]["problem"], "floor_acts")

    def test_an_earlier_record_is_kept(self):
        with open(os.path.join(self.out, "record-stageA.json"), "w") as f:
            f.write('{"old": true}')
        runmod.write_attempt({"b": 1}, runmod.input_identity(mock.Mock(x_h2=4e-10, camb_path=self.camb)))
        with mock.patch.object(stages, "run_stage",
                               lambda *a: {"gates": {"outcome": "stage_b"}}):
            runmod.main(self.stage_args())
        kept = [n for n in os.listdir(self.out) if n.startswith("record-stageA.prior-")]
        self.assertEqual(len(kept), 1)
        with open(os.path.join(self.out, kept[0])) as f:
            self.assertEqual(json.load(f), {"old": True})


class Outcomes(Base):
    def run_a(self, outcome):
        runmod.write_attempt({"b": 1}, runmod.input_identity(mock.Mock(x_h2=4e-10, camb_path=self.camb)))
        result = {"gates": {"outcome": outcome},
                  "judged": {"mixing_leakage": {"phi_c": {"chosen": 1e-3}}}}
        with mock.patch.object(stages, "run_stage", lambda *a: result):
            return runmod.main(self.stage_args())

    def test_stage_a_exit_codes(self):
        for outcome, code in (("stage_b", 0), ("stop_for_peter", 3), ("fallback", 4)):
            self.assertEqual(self.run_a(outcome), code, outcome)
            r = self.record("stageA")
            self.assertEqual((r["outcome"], r["completed"]), (outcome, True))

    def test_a_stage_with_no_outcome_stops_for_peter(self):
        runmod.write_attempt({"b": 1}, runmod.input_identity(mock.Mock(x_h2=4e-10, camb_path=self.camb)))
        with mock.patch.object(stages, "run_stage", lambda *a: {}):
            self.assertEqual(runmod.main(self.stage_args()), 3)

    def test_stage_b_missing_evidence_is_a_stop_not_a_fallback(self):
        rec = {"runs": []}
        a = {"judged": {}}
        args = mock.Mock(phi_c=1e-3, pulse=(0.1, 0.2))
        with mock.patch.object(stages, "_pulse_leg",
                               lambda name, rec, args, kw: ({"verdict": False, "evidence": "missing",
                                                             "why": "no end"}, None)):
            out = stages._judge_stage_b(rec, a, args)
        self.assertEqual(out["outcome"], "stop_for_peter")
        self.assertEqual(set(out["stop_causes"]), {"pulse_traced", "pulse_untraced"})
        with mock.patch.object(stages, "_pulse_leg",
                               lambda name, rec, args, kw: ({"verdict": False,
                                                             "evidence": "floor_outside_window",
                                                             "why": "outside"}, None)):
            self.assertEqual(stages._judge_stage_b({"runs": []}, a, args)["outcome"], "stop_for_peter")

    def test_stage_b_complete_evidence_gives_fallback_or_acceptance(self):
        args = mock.Mock(phi_c=1e-3, pulse=(0.1, 0.2))
        for ok, want in ((True, "patch_accepted"), (False, "fallback")):
            leg = {"verdict": ok, "missed_fraction": 0.001 if ok else 0.5}
            with mock.patch.object(stages, "_pulse_leg", lambda name, rec, args, kw: (dict(leg), None)), \
                    mock.patch.object(stages, "tests_1_to_8", lambda aj, b: [True] * 8):
                self.assertEqual(stages._judge_stage_b({"runs": []}, {"judged": {}}, args)["outcome"],
                                 want)


class CambBinding(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = os.path.join(self.tmp.name, "t1")
        self.root = os.path.join(self.tmp.name, "opt", "camb")
        self.path = os.path.join(self.root, "CAMB-2.0.5")
        os.makedirs(os.path.join(self.path, "camb"))
        os.makedirs(self.out)
        with open(os.path.join(self.path, "camb", "camblib.so"), "wb") as f:
            f.write(b"lib v1")
        self.p = [mock.patch.object(runmod, "OUT", self.out),
                  mock.patch.object(runmod, "CAMB_PATH", self.path)]
        for p in self.p:
            p.start()

    def tearDown(self):
        for p in self.p:
            p.stop()
        self.tmp.cleanup()

    def write(self, **over):
        rec = {"completed": True, "outcome": "camb_built", "commit": COMMIT,
               "camblib_sha256": runmod.sha256(os.path.join(self.path, "camb", "camblib.so")),
               "camb_sha256": runmod.tree_sha256(self.path)}
        rec.update(over)
        with open(os.path.join(self.out, "record-camb.json"), "w") as f:
            json.dump(rec, f)

    def test_the_recorded_build_passes(self):
        self.write()
        self.assertEqual(runmod.camb_record_check(self.path, COMMIT), [])

    def test_refusals(self):
        self.assertIn("no record of the camb step", runmod.camb_record_check(self.path, COMMIT))
        self.write(completed=False)
        self.assertTrue(runmod.camb_record_check(self.path, COMMIT))
        self.write(commit="b" * 40)
        self.assertTrue(runmod.camb_record_check(self.path, COMMIT))
        self.write()
        self.assertTrue(runmod.camb_record_check("/elsewhere/CAMB-2.0.5", COMMIT))
        with open(os.path.join(self.path, "camb", "camblib.so"), "wb") as f:
            f.write(b"substituted")                 # a tree changed between camb and build
        probs = runmod.camb_record_check(self.path, COMMIT)
        self.assertTrue(any("camblib.so" in p for p in probs))
        self.write(camb_sha256=None)
        self.assertTrue(runmod.camb_record_check(self.path, COMMIT))


class CambStep(Base):
    def test_refuses_an_existing_build_directory_before_any_change(self):
        root = os.path.join(self.tmp.name, "camb-root")
        os.makedirs(root)
        calls = []
        with mock.patch.object(runmod, "CAMB_ROOT", root), \
                mock.patch.object(runmod, "execute", lambda *a, **k: calls.append(a)):
            with self.assertRaises(SystemExit) as cm:
                runmod.main(["camb", "--execute", "--commit", COMMIT])
        self.assertIn("exists", str(cm.exception))
        self.assertEqual(calls, [])
        self.assertEqual(self.record("camb")["outcome"], "stopped")

    def test_refuses_another_setuptools_before_any_change(self):
        calls = []
        with mock.patch.object(runmod, "CAMB_ROOT", os.path.join(self.tmp.name, "new")), \
                mock.patch("importlib.metadata.version", lambda n: "70.0.0"), \
                mock.patch.object(runmod, "execute", lambda *a, **k: calls.append(a)):
            with self.assertRaises(SystemExit) as cm:
                runmod.main(["camb", "--execute", "--commit", COMMIT])
        self.assertIn("70.0.0", str(cm.exception))
        self.assertEqual(calls, [])

    def test_one_bound_for_both_commands(self):
        limits = []
        clock = iter([0.0, 0.0, 1000.0, 1000.0] + [1000.0] * 20)
        with mock.patch.object(runmod, "CAMB_ROOT", os.path.join(self.tmp.name, "new")), \
                mock.patch.object(runmod, "OPT", os.path.join(self.tmp.name, "opt")), \
                mock.patch.object(runmod, "ROOT", self.tmp.name), \
                mock.patch("importlib.metadata.version", lambda n: None), \
                mock.patch.object(runmod, "_capture", lambda argv, own_s=300: {"returncode": 0, "stdout": ""}), \
                mock.patch.object(runmod.time, "time", lambda: next(clock)), \
                mock.patch.object(runmod, "execute",
                                  lambda cmd, cwd, log, t, *a, **k: limits.append(t) or {"returncode": 0}):
            with self.assertRaises(SystemExit):        # setuptools and the library are absent here
                runmod.main(["camb", "--execute", "--commit", COMMIT])
        self.assertEqual(limits[0], runmod.CAMB_BUILD_S)
        self.assertEqual(limits[1], runmod.CAMB_BUILD_S - 1000.0)
        self.assertEqual(self.record("camb")["outcome"], "camb_failed")

    def test_commands_avoid_the_pip_cache(self):
        self.assertIn("--no-cache-dir", runmod.camb_commands("/v/bin/python")[0][1])


class RepoCheck(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = self.tmp.name

        def git(*a):
            subprocess.run(["git", "-C", self.repo, *a], check=True, capture_output=True)
        self.git = git
        git("init", "-q")
        git("config", "user.email", "t@example.invalid")
        git("config", "user.name", "t")
        os.makedirs(os.path.join(self.repo, "experiments"))
        with open(os.path.join(self.repo, "experiments", "code.py"), "w") as f:
            f.write("x = 1\n")
        git("add", "-A")
        git("commit", "-q", "-m", "code")
        self.commit = subprocess.run(["git", "-C", self.repo, "rev-parse", "HEAD"],
                                     capture_output=True, text=True).stdout.strip()

    def tearDown(self):
        self.tmp.cleanup()

    def check(self, commit=None):
        return runmod.repo_check(commit or self.commit, repo=self.repo)["problems"]

    def test_clean_and_equal(self):
        self.assertEqual(self.check(), [])

    def test_a_later_notes_commit_is_allowed(self):
        with open(os.path.join(self.repo, "notes.md"), "w") as f:
            f.write("note\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "notes")
        self.assertEqual(self.check(), [])

    def test_refusals(self):
        self.assertTrue(runmod.repo_check(None, repo=self.repo)["problems"])
        self.assertTrue(runmod.repo_check("abc", repo=self.repo)["problems"])
        self.assertTrue(self.check("b" * 40))
        with open(os.path.join(self.repo, "untracked.txt"), "w") as f:
            f.write("x")
        self.assertIn("the working tree is not clean", self.check())
        os.remove(os.path.join(self.repo, "untracked.txt"))
        with open(os.path.join(self.repo, "experiments", "code.py"), "w") as f:
            f.write("x = 2\n")
        self.git("commit", "-q", "-am", "changed code")
        self.assertIn("the code differs from the reviewed commit", self.check())


class SpaceFloor(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.c = mock.Mock()
        self.c.timeout.side_effect = lambda s: s

    def tearDown(self):
        self.tmp.cleanup()

    def test_does_not_start_below_the_floor(self):
        with self.assertRaises(runmod.SpaceStop) as cm:
            runmod.execute(["true"], self.tmp.name, os.path.join(self.tmp.name, "l"), 10,
                           the_cap=self.c, min_free=100, free=lambda p: 99)
        self.assertTrue(json.loads(str(cm.exception))["space_stop"])
        self.assertFalse(os.path.exists(os.path.join(self.tmp.name, "l")))

    def test_stops_a_running_command_when_space_falls(self):
        seq = iter([10 ** 6] + [10] * 100)
        with self.assertRaises(runmod.SpaceStop) as cm:
            runmod.execute([sys.executable, "-c", "import time; time.sleep(30)"], self.tmp.name,
                           os.path.join(self.tmp.name, "l"), 60, the_cap=self.c, min_free=100,
                           free=lambda p: next(seq), poll_s=0.05)
        rec = json.loads(str(cm.exception))
        self.assertTrue(rec["space_stop"])
        self.assertLess(rec["wall_s"], 20)

    def test_runs_normally_with_room(self):
        r = runmod.execute(["true"], self.tmp.name, os.path.join(self.tmp.name, "l"), 10,
                           the_cap=self.c, min_free=100, free=lambda p: 10 ** 6, poll_s=0.05)
        self.assertEqual(r["returncode"], 0)


if __name__ == "__main__":
    unittest.main()

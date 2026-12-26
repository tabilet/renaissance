"""The launch procedure of the frozen T1 request (Request 5, source notes §38, revised for Dots'
2026-12-22 20:23 UTC review): durable records at every stop, distinct stage outcomes, the CAMB
build bound to later steps, the reviewed commit, and the space floor during commands."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

import numpy as np
from unittest import mock

from experiments.stg04_3d.t1 import run as runmod
from experiments.stg04_3d.t1 import stages

COMMIT = "a" * 40



def _feed(events):
    """A stand-in for the streaming event scan: hands each event to the callback."""
    def scan(run_dir, ranks, on_event):
        for e in events:
            e = dict(e)
            if isinstance(e.get("tracers"), set):
                e["tracers"] = np.asarray(sorted(e["tracers"]), np.int64)
            on_event(e)
        return [1.5], []
    return scan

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
                        mock.patch.object(runmod, "camb_record_check", lambda p, c: []),
                        mock.patch.object(runmod, "mpi_witness", lambda step, record: None)]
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
            leg = {"verdict": ok, "missed_fraction": 0.001 if ok else 0.5, "evidence": "complete"}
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
        rec = {"completed": True, "outcome": "camb_built", "commit": COMMIT, "cap": {"started": 1.0},
               "camblib_sha256": runmod.sha256(os.path.join(self.path, "camb", "camblib.so")),
               "camb_sha256": runmod.tree_sha256(self.path)}
        rec.update(over)
        with open(os.path.join(self.out, "record-camb.json"), "w") as f:
            json.dump(rec, f)

    def test_the_recorded_build_passes(self):
        self.write()
        self.assertEqual(runmod.camb_record_check(self.path, COMMIT, 1.0), [])

    def test_refusals(self):
        self.assertIn("no record of the camb step", runmod.camb_record_check(self.path, COMMIT, 1.0))
        self.write(completed=False)
        self.assertTrue(runmod.camb_record_check(self.path, COMMIT, 1.0))
        self.write(commit="b" * 40)
        self.assertTrue(runmod.camb_record_check(self.path, COMMIT, 1.0))
        self.write()
        self.assertTrue(runmod.camb_record_check("/elsewhere/CAMB-2.0.5", COMMIT, 1.0))
        with open(os.path.join(self.path, "camb", "camblib.so"), "wb") as f:
            f.write(b"substituted")                 # a tree changed between camb and build
        probs = runmod.camb_record_check(self.path, COMMIT, 1.0)
        self.assertTrue(any("camblib.so" in p for p in probs))
        self.write(camb_sha256=None)
        self.assertTrue(runmod.camb_record_check(self.path, COMMIT, 1.0))

    def test_another_cap_is_another_attempt(self):
        self.write()
        self.assertIn("the camb step ran under another cap, not this T1 attempt's",
                      runmod.camb_record_check(self.path, COMMIT, 2.0))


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
        clock = lambda: 1000.0 if limits else 0.0           # the first command takes 1000 s
        with mock.patch.object(runmod, "CAMB_ROOT", os.path.join(self.tmp.name, "new")), \
                mock.patch.object(runmod, "OPT", os.path.join(self.tmp.name, "opt")), \
                mock.patch.object(runmod, "ROOT", self.tmp.name), \
                mock.patch("importlib.metadata.version", lambda n: None), \
                mock.patch.object(runmod, "_capture", lambda argv, own_s=300: {"returncode": 0, "stdout": "pip==25.0\n"}), \
                mock.patch.object(runmod.time, "time", clock), \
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
        self.c.remaining_s.return_value = 10 ** 6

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


class PulseEvidenceRealEvaluator(unittest.TestCase):
    """Dots' 20:46 UTC review item 1: the real evaluators' outputs, not mocks with markers."""

    def setUp(self):
        import numpy as np
        from experiments.stg04_3d.t1 import evaluate as E
        from experiments.stg04_3d.t1.test_evaluate import pulse_dump
        self.E, self.np, self.pd = E, np, pulse_dump
        c = np.zeros((2, 2, 2))
        c[0, 0, 0] = 1
        self.c = c
        self.before = pulse_dump(c, c, [True, False], 0.125, 1.0)
        self.after = pulse_dump(c * 0.1, c, [True, False], 0.125, 1.5)

    def ev(self, name, res):
        return stages.pulse_evidence(name, res)

    def test_traced(self):
        E, b, a = self.E, self.before, self.after
        good = E.pulse_traced([b, a], 1.2, events=[{"time": 1.1, "tracers": {1}}], t_start=1.0)
        self.assertEqual(self.ev("pulse_traced", good), "complete")
        unflagged = E.pulse_traced([b, self.pd(self.c, self.c, [False, False], 0.125, 1.5)], 1.2,
                                   events=[{"time": 1.1, "tracers": {1}}], t_start=1.0)
        self.assertFalse(unflagged["verdict"])
        self.assertEqual(self.ev("pulse_traced", unflagged), "complete")   # a measured failure
        outside = E.pulse_traced([b, a], 1.2, events=[{"time": 1.1, "tracers": {1}},
                                                      {"time": 1.3, "tracers": {2}}], t_start=1.0)
        self.assertEqual(self.ev("pulse_traced", outside), "floor_outside_window")
        for res in (E.pulse_traced([b, a], 1.2),                                   # no log
                    E.pulse_traced([b, a], 1.2, events=[], t_start=1.0),           # no event
                    E.pulse_traced([b, a], 1.2, events=[{"time": 1.1, "tracers": set()}],
                                   t_start=1.0),                                    # no exposure
                    E.pulse_traced([b, a], 1.2, events=[{"time": 1.1, "tracers": {9}}],
                                   t_start=1.0),                                    # a tracer gone
                    None, {"verdict": None}):
            self.assertEqual(self.ev("pulse_traced", res), "unevaluable", res)

    def test_untraced(self):
        E, c = self.E, self.c
        ok = E.pulse_untraced([self.pd(c, c, [False, False], 0.125, 1.5)], 1.2, 1e-3)
        self.assertEqual(self.ev("pulse_untraced", ok), "complete")
        bad = E.pulse_untraced([self.pd(c, c * 1e-4, [False, False], 0.125, 1.5)], 1.2, 1e-3)
        self.assertFalse(bad["verdict"])
        self.assertEqual(self.ev("pulse_untraced", bad), "complete")       # measured: a fallback
        nothing = E.pulse_untraced([self.pd(c, c, [False, False], 0.0, 1.5)], 1.2, 1e-3)
        self.assertEqual(self.ev("pulse_untraced", nothing), "unevaluable")  # zero floored mass
        for frac in (float("nan"), float("inf"), None):
            r = dict(ok, missed_fraction=frac)
            self.assertEqual(self.ev("pulse_untraced", r), "unevaluable", frac)
        self.assertEqual(self.ev("pulse_untraced", dict(ok, verdict=None)), "unevaluable")

    def judge_b(self, traced, untraced):
        legs = {"pulse_traced": traced, "pulse_untraced": untraced}
        args = mock.Mock(phi_c=1e-3, pulse=(1.0, 1.2))
        with mock.patch.object(stages, "_pulse_leg",
                               lambda name, rec, args, kw: (dict(legs[name], evidence=
                                                                 stages.pulse_evidence(name, legs[name])), None)), \
                mock.patch.object(stages, "tests_1_to_8", lambda aj, b: [True] * 8):
            return stages._judge_stage_b({"runs": []}, {"judged": {}}, args)

    def test_stage_b_outcomes_from_real_results(self):
        E, b, a, c = self.E, self.before, self.after, self.c
        tr_ok = E.pulse_traced([b, a], 1.2, events=[{"time": 1.1, "tracers": {1}}], t_start=1.0)
        tr_out = E.pulse_traced([b, a], 1.2, events=[{"time": 1.1, "tracers": {1}},
                                                     {"time": 1.3, "tracers": {2}}], t_start=1.0)
        un_ok = E.pulse_untraced([self.pd(c, c, [False, False], 0.125, 1.5)], 1.2, 1e-3)
        un_bad = E.pulse_untraced([self.pd(c, c * 1e-4, [False, False], 0.125, 1.5)], 1.2, 1e-3)
        un_none = E.pulse_untraced([self.pd(c, c, [False, False], 0.0, 1.5)], 1.2, 1e-3)
        self.assertEqual(self.judge_b(tr_ok, un_ok)["outcome"], "patch_accepted")
        self.assertEqual(self.judge_b(tr_ok, un_bad)["outcome"], "fallback")
        self.assertEqual(self.judge_b(tr_out, un_ok)["outcome"], "stop_for_peter")
        self.assertEqual(self.judge_b(tr_ok, un_none)["outcome"], "stop_for_peter")
        self.assertEqual(self.judge_b(E.pulse_traced([b, a], 1.2), un_ok)["outcome"], "stop_for_peter")

    def test_pulse_leg_checks_outside_window_on_both_legs_first(self):
        good = [{"cycle": 0, "time": 0.0}, {"cycle": 9, "time": 1.5}]
        events = [{"time": 1.1, "tracers": {1}}, {"time": 1.3, "tracers": {2}}]
        rec = {"runs": [{"problem": n, "build": "diag", "ranks": 8, "tag": "", "run": {"returncode": 0}}
                        for n in ("pulse_traced", "pulse_untraced")]}
        args = mock.Mock(phi_c=1e-3, pulse=(1.0, 1.2))
        for name in ("pulse_traced", "pulse_untraced"):
            with mock.patch.object(stages, "dumps_of", return_value=good), \
                    mock.patch.object(stages, "intended_end", return_value={}), \
                    mock.patch.object(stages.evaluate, "reaches", return_value=True), \
                    mock.patch.object(stages, "covers", return_value=True), \
                    mock.patch.object(stages, "required_samples", return_value={}), \
                    mock.patch.object(stages.evaluate, "_scan_floor_events", side_effect=_feed(events)), \
                    mock.patch.object(stages.evaluate, "_match_checks", return_value=1.5), \
                    mock.patch.object(stages.evaluate, "pulse_traced",
                                      side_effect=AssertionError("judged before the window check")), \
                    mock.patch.object(stages.evaluate, "pulse_untraced",
                                      side_effect=AssertionError("judged before the window check")):
                r, _ = stages._pulse_leg(name, rec, args, {})
            self.assertEqual(r["evidence"], "floor_outside_window", name)
            with mock.patch.object(stages, "dumps_of", return_value=good), \
                    mock.patch.object(stages, "intended_end", return_value={}), \
                    mock.patch.object(stages.evaluate, "reaches", return_value=True), \
                    mock.patch.object(stages, "covers", return_value=True), \
                    mock.patch.object(stages, "required_samples", return_value={}), \
                    mock.patch.object(stages.evaluate, "_scan_floor_events",
                                      side_effect=ValueError("rank 0 wrote no floor event log")):
                r, _ = stages._pulse_leg(name, rec, args, {})
            self.assertEqual(r["evidence"], "missing", name)


class Shutdown(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.c = mock.Mock()
        self.c.remaining_s.return_value = 10 ** 6
        self.c.timeout.side_effect = lambda s: s
        self.free = lambda p: 10 ** 12

    def tearDown(self):
        self.tmp.cleanup()

    def x(self, code, timeout=60, grace=1.0):
        return runmod.execute([sys.executable, "-c", code], self.tmp.name,
                              os.path.join(self.tmp.name, "l"), timeout, the_cap=self.c,
                              free=self.free, poll_s=0.05, grace=grace)

    def test_a_timeout_never_passes_even_with_exit_0(self):
        code = ("import signal, sys, time\n"
                "signal.signal(signal.SIGTERM, lambda *a: sys.exit(0))\n"
                "time.sleep(30)\n")
        r = self.x(code, timeout=0.5)
        self.assertTrue(r["timed_out"])
        self.assertEqual(r["leader_returncode"], 0)
        self.assertEqual(r["returncode"], 124)
        self.assertEqual(r["limited_by"], "own")

    def test_the_cap_at_equality_is_the_caps_limit(self):
        self.c.remaining_s.return_value = 0.5
        self.c.timeout.side_effect = lambda s: min(s, 0.5)
        with self.assertRaises(runmod.CapReached) as cm:
            self.x("import time; time.sleep(30)", timeout=0.5)
        self.assertEqual(json.loads(str(cm.exception))["limited_by"], "cap")

    def test_a_child_that_outlives_its_leader_is_stopped_and_fails(self):
        code = ("import subprocess, sys\n"
                "subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n")
        r = self.x(code)
        self.assertTrue(r["descendants_outlived_leader"])
        self.assertEqual(r["leader_returncode"], 0)
        self.assertEqual(r["returncode"], 124)
        self.assertFalse(r["stop"]["group_alive"])

    def test_a_group_that_ignores_term_gets_kill_within_bounds(self):
        code = ("import signal, subprocess, sys, time\n"
                "signal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
                "subprocess.Popen([sys.executable, '-c', 'import signal, time; "
                "signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(60)'])\n"
                "time.sleep(60)\n")
        import time
        t = time.time()
        r = self.x(code, timeout=0.5, grace=0.5)
        self.assertLess(time.time() - t, 15)
        self.assertEqual(r["stop"]["signals"], [15, 9])
        self.assertFalse(r["stop"]["group_alive"])
        self.assertNotEqual(r["returncode"], 0)

    def test_space_is_checked_on_completion(self):
        seen = iter([10 ** 12] * 6 + [10] * 100)
        with self.assertRaises(runmod.SpaceStop) as cm:
            runmod.execute(["true"], self.tmp.name, os.path.join(self.tmp.name, "l"), 10,
                           the_cap=self.c, free=lambda p: next(seen), poll_s=10)
        rec = json.loads(str(cm.exception))
        self.assertTrue(rec["space_checked_at_end"])
        self.assertIn(rec["space_stop"]["role"], runmod.destinations(self.tmp.name))

    def test_every_destination_is_watched(self):
        self.assertEqual(set(runmod.destinations("/x")), {"out", "opt", "src", "venv", "tmp", "cwd"})
        for role in ("src", "venv", "tmp"):
            path = runmod.destinations()[role]
            low = runmod.space_low(None, 100, lambda p: 10 if p == path else 10 ** 6)
            self.assertEqual(low["role"], role)


class NestedCap(unittest.TestCase):
    def test_a_nested_bound_keeps_the_outer_deadline(self):
        import signal
        import time
        c = runmod.Cap(os.path.join(tempfile.mkdtemp(), "cap.json"), cap_s=1.0)
        def inner():
            return c.bounded("inner", lambda: "x")
        def outer():
            self.assertEqual(inner(), "x")
            left, _ = signal.getitimer(signal.ITIMER_REAL)
            self.assertGreater(left, 0)                  # the outer alarm is re-armed
            time.sleep(5)
        t = time.time()
        with self.assertRaises(runmod.CapReached):
            c.bounded("outer", outer)
        self.assertLess(time.time() - t, 3)


class EntryRecords(Base):
    def test_a_used_up_cap_at_entry_leaves_a_record(self):
        runmod.cap.return_value.remaining_s.return_value = 0
        with self.assertRaises(runmod.CapReached):
            runmod.main(["build", "--execute", "--commit", COMMIT])
        r = self.record("build")
        self.assertEqual((r["outcome"], r["completed"]), ("cap_reached", False))
        self.assertIn("cap", r)

    def test_a_patch_digest_failure_leaves_a_record(self):
        with mock.patch.object(runmod, "check_patch_hashes", side_effect=SystemExit("patch differs")):
            with self.assertRaises(SystemExit):
                runmod.main(["build", "--execute", "--commit", COMMIT])
        r = self.record("build")
        self.assertEqual((r["outcome"], r["completed"]), ("stopped", False))

    def test_no_success_after_the_deadline(self):
        runmod.write_attempt({"b": 1}, runmod.input_identity(mock.Mock(x_h2=4e-10, camb_path=self.camb)))
        left = iter([100] + [0] * 50)
        runmod.cap.return_value.remaining_s.side_effect = lambda: next(left)
        with mock.patch.object(stages, "run_stage", lambda *a: {"gates": {"outcome": "stage_b"}}):
            with self.assertRaises(runmod.CapReached):
                runmod.main(self.stage_args())
        r = self.record("stageA")
        self.assertEqual((r["outcome"], r["completed"]), ("cap_reached", False))

    def test_an_unknown_outcome_fails_closed(self):
        runmod.write_attempt({"b": 1}, runmod.input_identity(mock.Mock(x_h2=4e-10, camb_path=self.camb)))
        with mock.patch.object(stages, "run_stage", lambda *a: {"gates": {"outcome": "something"}}):
            self.assertEqual(runmod.main(self.stage_args()), 3)
        self.assertEqual(self.record("stageA")["outcome"], "stop_for_peter")

    def test_progress_checks_space_between_parts(self):
        runmod.write_attempt({"b": 1}, runmod.input_identity(mock.Mock(x_h2=4e-10, camb_path=self.camb)))

        def run_stage(stage, a, execute, out, progress):
            progress({"judged": {"x": 1}})
            raise AssertionError("not reached")
        with mock.patch.object(stages, "run_stage", run_stage), \
                mock.patch.object(runmod, "space_low", lambda *a, **k: {"role": "out"}):
            with self.assertRaises(runmod.SpaceStop):
                runmod.main(self.stage_args())
        r = self.record("stageA")
        self.assertEqual(r["outcome"], "space_stop")
        self.assertEqual(r["partial"], {"judged": {"x": 1}})


class VenvInventory(Base):
    def run_camb(self, before, after, version="84.2.1"):
        import shutil
        shutil.rmtree(os.path.join(self.tmp.name, "new"), ignore_errors=True)   # the test's own tree
        seq = iter([{"returncode": 0, "stdout": before}, {"returncode": 0, "stdout": after},
                    {"returncode": 0, "stdout": ""}, {"returncode": 0, "stdout": version + "\n"}])
        path = os.path.join(self.tmp.name, "new", "CAMB-2.0.5")
        with mock.patch.object(runmod, "CAMB_ROOT", os.path.join(self.tmp.name, "new")), \
                mock.patch.object(runmod, "CAMB_PATH", path), \
                mock.patch.object(runmod, "OPT", os.path.join(self.tmp.name, "opt")), \
                mock.patch.object(runmod, "ROOT", self.tmp.name), \
                mock.patch("importlib.metadata.version", lambda n: None), \
                mock.patch.object(runmod, "_capture", lambda argv, own_s=300: next(seq)), \
                mock.patch.object(runmod, "execute", lambda *a, **k: (
                    os.makedirs(os.path.join(path, "camb"), exist_ok=True),
                    open(os.path.join(path, "camb", "camblib.so"), "wb").close(),
                    {"returncode": 0})[-1]):
            return runmod.main(["camb", "--execute", "--commit", COMMIT])

    def test_only_setuptools_may_change(self):
        self.assertEqual(self.run_camb("numpy==2.5.5\n", "numpy==2.5.5\nsetuptools==84.2.1\n"), 0)
        r = self.record("camb")
        self.assertEqual((r["outcome"], r["venv_changed"]), ("camb_built", ["setuptools"]))
        with self.assertRaises(SystemExit):
            self.run_camb("numpy==2.5.5\n", "numpy==2.5.6\nsetuptools==84.2.1\n")
        self.assertIn("numpy", self.record("camb")["stopped_because"])

    def test_an_unreadable_inventory_stops_before_any_change(self):
        with self.assertRaises(SystemExit) as cm:
            self.run_camb("", "")
        self.assertIn("could not be read before", str(cm.exception))


class Logs(unittest.TestCase):
    def test_an_earlier_log_is_kept(self):
        d = tempfile.mkdtemp()
        log = os.path.join(d, "build-x.log")
        with open(log, "w") as f:
            f.write("first")
        c = mock.Mock()
        c.remaining_s.return_value = 10 ** 6
        c.timeout.side_effect = lambda s: s
        runmod.execute(["true"], d, log, 10, the_cap=c, free=lambda p: 10 ** 12, poll_s=0.05)
        prior = [n for n in os.listdir(d) if n.startswith("build-x.log.prior-")]
        self.assertEqual(len(prior), 1)
        with open(os.path.join(d, prior[0])) as f:
            self.assertEqual(f.read(), "first")


class EventsInWindow(unittest.TestCase):
    """Dots' 21:05 UTC review item 1: a complete but empty event series, or no valid event in
    the window, beside a positive marked mass, is a stop on either leg; the ordinary measured
    negative stays a fallback. Real evaluators, real parsed-event shapes."""

    def setUp(self):
        import numpy as np
        from experiments.stg04_3d.t1.test_evaluate import pulse_dump
        c = np.zeros((2, 2, 2))
        c[0, 0, 0] = 1
        self.c, self.pd = c, pulse_dump
        self.rec = {"runs": [{"problem": n, "build": "diag", "ranks": 8, "tag": "",
                              "run": {"returncode": 0}} for n in ("pulse_traced", "pulse_untraced")]}
        self.args = mock.Mock(phi_c=1e-3, pulse=(1.0, 1.2))

    def event(self, t, tracers=(1,), n_active=1, mass=0.125):
        return {"time": t, "dx": 0.5, "n_all": 1, "n_active": n_active, "mass_active": mass,
                "phi_min": 1.0, "n_nonfinite": 0, "tracers": set(tracers), "rank": 0}

    def leg(self, name, dumps, events):
        with mock.patch.object(stages, "dumps_of", return_value=dumps), \
                mock.patch.object(stages, "intended_end", return_value={}), \
                mock.patch.object(stages.evaluate, "reaches", return_value=True), \
                mock.patch.object(stages, "covers", return_value=True), \
                mock.patch.object(stages, "required_samples", return_value={}), \
                mock.patch.object(stages.evaluate, "_scan_floor_events", side_effect=_feed(events)), \
                    mock.patch.object(stages.evaluate, "_match_checks", return_value=1.5):
            return stages._pulse_leg(name, self.rec, self.args, {})[0]

    def test_untraced_empty_series_with_marked_mass_stops(self):
        d = [self.pd(self.c, self.c * 1e-4, [False, False], 0.125, 0.0),
             self.pd(self.c, self.c * 1e-4, [False, False], 0.125, 1.5)]
        self.assertGreater(d[-1]["t1diag"]["T1ColourMarkedMass"], 0)
        r = self.leg("pulse_untraced", d, [])
        self.assertEqual(r["evidence"], "missing")
        self.assertEqual(r["events_in_window"], 0)
        r = self.leg("pulse_untraced", d, [self.event(1.1, n_active=0)])      # not a valid action
        self.assertEqual(r["evidence"], "missing")
        r = self.leg("pulse_untraced", d, [self.event(1.1, tracers=())])      # no tracer needed here
        self.assertEqual((r["evidence"], r["verdict"]), ("complete", False))   # measured: fallback

    def test_traced_empty_series_stops(self):
        d = [self.pd(self.c, self.c, [True, False], 0.125, 0.0),
             self.pd(self.c * 0.1, self.c, [True, False], 0.125, 1.5)]
        self.assertEqual(self.leg("pulse_traced", d, [])["evidence"], "missing")
        r = self.leg("pulse_traced", d, [self.event(1.1)])
        self.assertEqual((r["evidence"], r["verdict"]), ("complete", True))


class LaunchCutoff(unittest.TestCase):
    def test_a_slow_space_check_past_the_cap_launches_nothing(self):
        d = tempfile.mkdtemp()
        state = {"checked": False}
        c = mock.Mock()
        c.remaining_s.side_effect = lambda: 0.0 if state["checked"] else 100.0
        c.timeout.side_effect = lambda s: min(s, 100.0)

        def free(p):
            state["checked"] = True                     # the check takes the cap past its end
            return 10 ** 12
        with mock.patch.object(runmod.subprocess, "Popen", side_effect=AssertionError("launched")):
            with self.assertRaises(runmod.CapReached) as cm:
                runmod.execute(["true"], d, os.path.join(d, "l"), 10, the_cap=c, free=free)
        self.assertFalse(json.loads(str(cm.exception))["started"])

    def test_the_wait_counts_from_the_launch_with_the_caps_limit_then(self):
        d = tempfile.mkdtemp()
        left = iter([100.0, 0.4] + [0.4] * 10)
        c = mock.Mock()
        c.remaining_s.side_effect = lambda: next(left)
        c.timeout.side_effect = lambda s: min(s, 100.0)
        with self.assertRaises(runmod.CapReached) as cm:
            runmod.execute([sys.executable, "-c", "import time; time.sleep(30)"], d,
                           os.path.join(d, "l"), 10, the_cap=c, free=lambda p: 10 ** 12, poll_s=0.05,
                           grace=0.5)
        rec = json.loads(str(cm.exception))
        self.assertEqual(rec["limited_by"], "cap")
        self.assertLess(rec["limit_s"], 1)


class EscapedGroup(unittest.TestCase):
    def test_a_descendant_in_its_own_group_is_tracked_and_stopped(self):
        d = tempfile.mkdtemp()
        c = mock.Mock()
        c.remaining_s.return_value = 10 ** 6
        c.timeout.side_effect = lambda s: s
        code = ("import os, subprocess, sys, time\n"
                "subprocess.Popen([sys.executable, '-c', 'import os, time; os.setsid(); time.sleep(60)'])\n"
                "time.sleep(1.0)\n")
        r = runmod.execute([sys.executable, "-c", code], d, os.path.join(d, "l"), 30, the_cap=c,
                           free=lambda p: 10 ** 12, poll_s=0.05, grace=1.0)
        self.assertTrue(r["descendants_seen"])
        self.assertTrue(r["descendants_outlived_leader"])
        self.assertEqual(r["returncode"], 124)
        self.assertEqual(r["stop"]["descendants_alive"], [])
        self.assertFalse(r["stop"]["unconfirmed"])


class StagePreparation(unittest.TestCase):
    def test_a_restart_copy_waits_for_space_and_the_cap(self):
        d = tempfile.mkdtemp()
        src = os.path.join(d, "half", "DD0001")
        os.makedirs(src)
        with open(os.path.join(src, "DD0001"), "w") as f:
            f.write("x")
        calls = []
        with mock.patch.object(runmod, "run_dir", lambda n, b, r, t="": os.path.join(d, n + b + str(r) + t)), \
                mock.patch.object(stages.collect, "dump_paths", return_value=[os.path.join(src, "DD0001")]), \
                mock.patch.object(runmod, "space_floor",
                                  side_effect=runmod.SpaceStop('{"space_stop": "out"}')), \
                mock.patch.object(runmod, "execute", lambda *a, **k: calls.append(a)):
            with self.assertRaises(runmod.SpaceStop):
                stages.run_one("restart", "diag", 8, "", {}, "full", mock.Mock(), d)
        self.assertEqual(calls, [])
        c = mock.Mock()
        c.bounded.side_effect = runmod.CapReached("cap")
        with mock.patch.object(runmod, "run_dir", lambda n, b, r, t="": os.path.join(d, "b" + n + b + str(r) + t)), \
                mock.patch.object(stages.collect, "dump_paths", return_value=[os.path.join(src, "DD0001")]), \
                mock.patch.object(runmod, "space_floor", lambda what, cwd=None: None), \
                mock.patch.object(runmod, "cap", return_value=c), \
                mock.patch.object(runmod, "execute", lambda *a, **k: calls.append(a)):
            with self.assertRaises(runmod.CapReached):
                stages.run_one("restart", "diag", 8, "", {}, "full", mock.Mock(), d)
        self.assertEqual(calls, [])


class GrackleFound(unittest.TestCase):
    """T1 attempt 1: Enzo's FindGrackle.cmake reads GRACKLE_ROOT only; after each Enzo configure
    the cache must name T1's own Grackle."""

    def cache(self, lib, inc):
        d = tempfile.mkdtemp()
        with open(os.path.join(d, "CMakeCache.txt"), "w") as f:
            f.write(f"GRACKLE_INCLUDE_DIR:PATH={inc}\nGRACKLE_LIBRARY:FILEPATH={lib}\n")
        return d

    def test_own_grackle(self):
        d = self.cache("/p/grackle/lib/libgrackle.a", "/p/grackle/include")
        self.assertEqual(runmod.grackle_found(d, "/p/grackle"), [])

    def test_refusals(self):
        for lib, inc in (("GRACKLE_LIBRARY-NOTFOUND", "GRACKLE_INCLUDE_DIR-NOTFOUND"),
                         ("/usr/lib/libgrackle.so", "/usr/include"),
                         ("/p/grackle/lib/libgrackle.a", "/usr/include")):
            self.assertTrue(runmod.grackle_found(self.cache(lib, inc), "/p/grackle"), lib)
        self.assertTrue(runmod.grackle_found(tempfile.mkdtemp(), "/p/grackle"))

    def test_the_build_stops_when_enzo_finds_another_grackle(self):
        out = tempfile.mkdtemp()
        opt = tempfile.mkdtemp()
        os.makedirs(os.path.join(opt, "build", "enzo-patched"))
        with open(os.path.join(opt, "build", "enzo-patched", "CMakeCache.txt"), "w") as f:
            f.write("GRACKLE_INCLUDE_DIR:PATH=/usr/include\nGRACKLE_LIBRARY:FILEPATH=/usr/lib/libgrackle.so\n")
        record = {"step": "build"}
        c = mock.Mock()
        c.bounded.side_effect = lambda what, fn, *a, **k: fn(*a, **k)
        c.remaining_s.return_value = 100
        with mock.patch.object(runmod, "OUT", out), mock.patch.object(runmod, "OPT", opt), \
                mock.patch.object(runmod, "cap", return_value=c), \
                mock.patch.object(runmod, "retire_attempt", lambda: None), \
                mock.patch.object(runmod, "input_identity", lambda a: {"x_h2": 4e-10, "camb_sha256": "x"}), \
                mock.patch.object(runmod, "camb_record_check", lambda *a: []), \
                mock.patch.object(runmod, "fetch_commands", lambda: []), \
                mock.patch.object(runmod, "verify_sources", lambda: {}), \
                mock.patch.object(runmod, "build_commands",
                                  lambda: [("enzo patched configure", ["true"], None),
                                           ("enzo patched build", ["true"], None)]), \
                mock.patch.object(runmod, "execute", lambda *a, **k: {"returncode": 0}):
            with self.assertRaises(SystemExit) as cm:
                runmod._build_step(mock.Mock(camb_path="/c", commit=COMMIT), record)
        self.assertIn("enzo patched configure", str(cm.exception))
        self.assertEqual(len(record["commands"]), 1)
        self.assertTrue(record["commands"][0]["grackle_found"])


class MpiWitness(Base):
    def test_runs_after_the_preflight_through_execute_and_stops_on_failure(self):
        self.patches[-1].stop()                      # the real witness
        self.patches.pop()
        calls = []

        def ex(cmd, cwd, log, t, *a, **k):
            calls.append((cmd, t))
            return {"returncode": 124, "timed_out": True}
        with mock.patch.object(runmod, "execute", ex):
            with self.assertRaises(SystemExit) as cm:
                runmod.main(self.stage_args())
        self.assertIn("mpirun could not launch", str(cm.exception))
        self.assertEqual(calls, [(["mpirun", "-np", "2", "/bin/true"], runmod.MPI_WITNESS_S)])
        r = self.record("stageA")
        self.assertEqual((r["outcome"], r["completed"]), ("preflight_failed", False))
        self.assertEqual(r["mpi_witness"]["returncode"], 124)

    def test_not_after_a_failed_preflight_and_not_for_camb(self):
        self.patches[-1].stop()
        self.patches.pop()
        calls = []
        with mock.patch.object(runmod, "preflight_check", lambda s, a: {"ok": False, "problems": ["x"]}), \
                mock.patch.object(runmod, "execute", lambda *a, **k: calls.append(a)):
            with self.assertRaises(SystemExit):
                runmod.main(self.stage_args())
        self.assertEqual(calls, [])
        self.assertNotIn("camb", runmod.MPI_STEPS)

    def test_a_cap_or_space_stop_in_the_witness_is_recorded(self):
        self.patches[-1].stop()
        self.patches.pop()
        with mock.patch.object(runmod, "execute", side_effect=runmod.SpaceStop('{"space_stop": 1}')):
            with self.assertRaises(runmod.SpaceStop):
                runmod.main(self.stage_args())
        self.assertEqual(self.record("stageA")["outcome"], "space_stop")


class Archive(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        for d in runmod.ARCHIVED:
            os.makedirs(os.path.join(self.root, d))
            with open(os.path.join(self.root, d, "f"), "w") as f:
                f.write(d)
        self.ok = mock.patch.object(runmod, "repo_check", lambda c: {"problems": []})
        self.ok.start()

    def tearDown(self):
        self.ok.stop()

    def run_(self, **kw):
        args = dict(root=self.root, others=lambda: [], lock_free=lambda p: True)
        args.update(kw)
        return runmod.archive_attempt("attempt-1", COMMIT, **args)

    def rec(self):
        with open(os.path.join(self.root, "archive-attempt-1.json")) as f:
            return json.load(f)

    def test_moves_each_directory_by_rename_and_records_it(self):
        self.assertEqual(self.run_(), 0)
        for d in runmod.ARCHIVED:
            self.assertFalse(os.path.exists(os.path.join(self.root, d)))
            with open(os.path.join(self.root, "attempt-1", d, "f")) as f:
                self.assertEqual(f.read(), d)
        r = self.rec()
        self.assertTrue(r["completed"])
        self.assertEqual([m["from"] for m in r["moved"]],
                         [os.path.join(self.root, d) for d in runmod.ARCHIVED])

    def test_refusals_before_any_change(self):
        cases = [dict(others=lambda: [123]), dict(others=lambda: None),
                 dict(lock_free=lambda p: False)]
        for kw in cases:
            with self.assertRaises(SystemExit):
                self.run_(**kw)
            self.assertFalse(os.path.exists(os.path.join(self.root, "attempt-1")), kw)
            self.assertEqual(self.rec()["moved"], [])
            os.remove(os.path.join(self.root, "archive-attempt-1.json"))
        os.makedirs(os.path.join(self.root, "attempt-1"))
        with self.assertRaises(SystemExit):
            self.run_()
        os.rmdir(os.path.join(self.root, "attempt-1"))
        os.remove(os.path.join(self.root, "archive-attempt-1.json"))
        os.rename(os.path.join(self.root, "src"), os.path.join(self.root, "src-real"))
        os.symlink(os.path.join(self.root, "src-real"), os.path.join(self.root, "src"))
        with self.assertRaises(SystemExit) as cm:
            self.run_()
        self.assertIn("not a real directory", str(cm.exception))
        self.assertFalse(os.path.exists(os.path.join(self.root, "attempt-1")))

    def test_a_partial_move_is_kept_and_recorded(self):
        real = os.rename
        def flaky(a, b):
            if a.endswith("/src"):
                raise OSError(18, "Invalid cross-device link")
            return real(a, b)
        with mock.patch.object(runmod.os, "rename", flaky):
            with self.assertRaises(SystemExit) as cm:
                self.run_()
        self.assertIn("cross-device", str(cm.exception))
        r = self.rec()
        self.assertFalse(r["completed"])
        self.assertEqual([os.path.basename(m["from"]) for m in r["moved"]], ["t1", "opt"])
        self.assertTrue(os.path.isdir(os.path.join(self.root, "src")))     # left in place

    def test_a_second_try_under_the_same_name_is_refused(self):
        self.run_()
        with self.assertRaises(SystemExit):
            self.run_()

    def test_the_name_is_checked(self):
        with self.assertRaises(SystemExit):
            runmod.archive_attempt("../x", COMMIT, root=self.root, others=lambda: [],
                                   lock_free=lambda p: True)


class StableLock(unittest.TestCase):
    """Dots' 23:18 UTC review: one stable lock under ROOT, held by the archive step and every
    executing step, so neither can enter while the other runs."""

    def setUp(self):
        import fcntl
        self.fcntl = fcntl
        self.root = tempfile.mkdtemp()
        for d in runmod.ARCHIVED:
            os.makedirs(os.path.join(self.root, d))
        self.p = [mock.patch.object(runmod, "OUT", os.path.join(self.root, "t1")),
                  mock.patch.object(runmod, "repo_check", lambda c: {"problems": []})]
        for p in self.p:
            p.start()

    def tearDown(self):
        for p in self.p:
            p.stop()

    def hold(self, path):
        f = open(path, "a")
        self.fcntl.flock(f, self.fcntl.LOCK_EX | self.fcntl.LOCK_NB)
        return f

    def test_the_lock_is_under_root_outside_the_moved_directories(self):
        self.assertEqual(runmod.steps_lock_path(), os.path.join(self.root, "t1-steps.lock"))
        self.assertNotIn(os.path.basename(os.path.dirname(runmod.steps_lock_path())), runmod.ARCHIVED)

    def test_neither_archive_nor_a_step_enters_while_the_lock_is_held(self):
        f = self.hold(runmod.steps_lock_path(self.root))
        try:
            before = sorted(os.listdir(self.root))
            with self.assertRaises(SystemExit) as cm:
                runmod.archive_attempt("attempt-1", COMMIT, root=self.root, others=lambda: [],
                                       lock_free=lambda p: True)
            self.assertIn("one at a time", str(cm.exception))
            with mock.patch.object(runmod, "_main_locked", side_effect=AssertionError("entered")):
                with self.assertRaises(SystemExit) as cm:
                    runmod.main(["camb", "--execute", "--commit", COMMIT])
            self.assertIn("one at a time", str(cm.exception))
            self.assertEqual(sorted(os.listdir(self.root)), before)      # nothing written
        finally:
            f.close()

    def test_an_unfinished_archive_stops_every_step(self):
        with open(os.path.join(self.root, "archive-attempt-1.json"), "w") as fh:
            json.dump({"completed": False}, fh)
        with mock.patch.object(runmod, "_main_locked", side_effect=AssertionError("entered")):
            with self.assertRaises(SystemExit) as cm:
                runmod.main(["camb", "--execute", "--commit", COMMIT])
        self.assertIn("did not complete", str(cm.exception))
        with open(os.path.join(self.root, "archive-attempt-1.json"), "w") as fh:
            json.dump({"completed": True}, fh)
        self.assertEqual(runmod.unfinished_archives(self.root), [])

    def test_the_old_attempt_lock_held_stops_the_archive(self):
        f = self.hold(os.path.join(self.root, "t1", "attempt.lock"))
        try:
            with self.assertRaises(SystemExit) as cm:
                runmod.archive_attempt("attempt-1", COMMIT, root=self.root, others=lambda: [])
            self.assertIn("attempt lock is held", str(cm.exception))
            self.assertTrue(os.path.isdir(os.path.join(self.root, "t1")))
        finally:
            f.close()

    def test_the_old_attempt_lock_is_held_through_the_moves(self):
        import fcntl
        seen = []
        real = os.rename

        def rename(a, b):
            # while each directory is renamed, the moved t1's old lock is still held
            lock = os.path.join(self.root, "t1", "attempt.lock") if a.endswith("/t1") else \
                os.path.join(self.root, "attempt-1", "t1", "attempt.lock")
            g = open(lock, "a")
            try:
                fcntl.flock(g, fcntl.LOCK_EX | fcntl.LOCK_NB)
                seen.append(False)
            except OSError:
                seen.append(True)
            finally:
                g.close()
            return real(a, b)
        open(os.path.join(self.root, "t1", "attempt.lock"), "w").close()
        with mock.patch.object(runmod.os, "rename", rename):
            runmod.archive_attempt("attempt-1", COMMIT, root=self.root, others=lambda: [])
        self.assertEqual(seen, [True] * len(runmod.ARCHIVED))


class RunnerMatch(unittest.TestCase):
    def test_only_the_runner_itself_matches(self):
        self.assertTrue(runmod.is_t1_runner(["/v/bin/python", "-m", "experiments.stg04_3d.t1.run",
                                             "stageA", "--execute"]))
        shell = ["bash", "-c", "( $PY -m experiments.stg04_3d.t1.run archive --execute; echo $? ) > x"]
        self.assertFalse(runmod.is_t1_runner(shell))
        self.assertFalse(runmod.is_t1_runner(["tmux", "new", "-s", "experiments.stg04_3d.t1.run"]))
        self.assertFalse(runmod.is_t1_runner([""]))


class ArchiveLaunchDir(unittest.TestCase):
    """T1 attempt 2 kept its outputs in t1-launch-attempt2: the launch directory is named."""

    def setUp(self):
        self.root = tempfile.mkdtemp()
        for d in ("t1", "opt", "src", "t1-launch-attempt2", "t1-launch-attempt3"):
            os.makedirs(os.path.join(self.root, d))
        self.ok = mock.patch.object(runmod, "repo_check", lambda c: {"problems": []})
        self.ok.start()

    def tearDown(self):
        self.ok.stop()

    def test_moves_the_named_launch_directory_and_leaves_the_current_one(self):
        self.assertEqual(runmod.archive_attempt("attempt-2", COMMIT, root=self.root,
                                                others=lambda: [], lock_free=lambda p: True,
                                                launch_dir="t1-launch-attempt2"), 0)
        self.assertTrue(os.path.isdir(os.path.join(self.root, "attempt-2", "t1-launch-attempt2")))
        self.assertTrue(os.path.isdir(os.path.join(self.root, "t1-launch-attempt3")))
        with open(os.path.join(self.root, "archive-attempt-2.json")) as f:
            r = json.load(f)
        self.assertEqual(r["directories"], ["t1", "opt", "src", "t1-launch-attempt2"])
        self.assertEqual(len(r["moved"]), 4)

    def test_a_missing_or_bad_launch_directory_stops_before_any_change(self):
        with self.assertRaises(SystemExit):
            runmod.archive_attempt("attempt-2", COMMIT, root=self.root, others=lambda: [],
                                   lock_free=lambda p: True, launch_dir="t1-launch")   # absent
        self.assertFalse(os.path.exists(os.path.join(self.root, "attempt-2")))
        for bad in ("../t1", "opt", "", None):
            with self.assertRaises(SystemExit):
                runmod.archive_attempt("attempt-3", COMMIT, root=self.root, others=lambda: [],
                                       lock_free=lambda p: True, launch_dir=bad)

    def test_the_enzo_binary_is_in_the_worktree(self):
        self.assertEqual(runmod.enzo_binary("patched"), f"{runmod.OPT}/src/enzo-patched/bin/enzo")

    def test_the_onezone_build_comes_right_after_grackle_and_uses_grackle_root(self):
        labels = [c[0] for c in runmod.build_commands()]
        gi = labels.index("grackle install")
        self.assertEqual(labels[gi + 1:gi + 3], ["onezone configure", "onezone build"])
        cfg = dict((c[0], c[1]) for c in runmod.build_commands())["onezone configure"]
        self.assertIn(f"-DGRACKLE_ROOT={runmod.OPT}/grackle", cfg)
        self.assertFalse(any("Grackle_DIR" in x for x in cfg))

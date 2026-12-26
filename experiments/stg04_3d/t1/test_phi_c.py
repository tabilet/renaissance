"""The approved phi_c rule (Peter, 2026-12-20 17:37 UTC: "Approve with 1%"; requests draft,
Request 4, decision 3) on synthetic test-4 dumps, and stage B's binding to stage A's record."""
import math
import os
import tempfile
import unittest
from unittest import mock

import numpy as np

from experiments.stg04_3d.t1 import evaluate as E, stages


def dump(phi, mass=None, time=0.0, cycle=0):
    phi = np.asarray(phi, float)
    mass = np.ones_like(phi) if mass is None else np.asarray(mass, float)
    return {"time": time, "cycle": cycle, "leaf": {"phi": phi, "mass": mass}}


# 100 cells of unit mass: 30 fully flagged, and 70 unflagged-origin cells with small phi.
BASE = [1.0] * 30 + [0.0] * 70
FINAL = [1.0] * 30 + [5e-3] + [2e-3] + [5e-4] * 3 + [0.0] * 65


def rule(final=FINAL, base=BASE, t0=0.0, t1=3.0, **kw):
    args = {"leg_ok": True, "conservation_ok": True}
    args.update({k: kw.pop(k) for k in list(kw) if k in args})
    return E.phi_c_rule([dump(base, time=t0), dump(final, time=t1, cycle=40)], **args, **kw)


class Rule(unittest.TestCase):
    def test_the_smallest_value_within_the_budget_is_chosen(self):
        r = rule()
        self.assertTrue(r["verdict"], r)
        u = 70 - 5e-3 - 2e-3 - 3 * 5e-4                         # 3 crossings
        self.assertAlmostEqual(r["U_final"], u)
        per = {k: v["per_crossing"] for k, v in r["table"].items()}
        self.assertAlmostEqual(per["0.0001"], ((1 - 5e-3) + (1 - 2e-3) + 3 * (1 - 5e-4)) / u / 3)
        self.assertGreater(per["0.0001"], 0.01)
        self.assertLessEqual(per["0.001"], 0.01)
        self.assertEqual(r["chosen"], 1e-3)
        self.assertEqual(r["crossings"], 3.0)

    def test_exactly_at_the_budget_passes(self):
        r = rule()
        exact = r["table"]["0.001"]["per_crossing"]
        self.assertEqual(rule(budget=exact)["chosen"], 1e-3)
        self.assertEqual(rule(budget=math.nextafter(exact, 0))["chosen"], 3e-3)

    def test_a_tie_goes_to_the_smaller_value(self):
        final = [1.0] * 30 + [0.05] * 2 + [0.0] * 68       # the same leakage at every grid value
        r = rule(final=final, budget=1.0)
        self.assertEqual(len({v["per_crossing"] for v in r["table"].values()}), 1)
        self.assertEqual(r["chosen"], 1e-4)

    def test_no_passing_value_stops_for_peter(self):
        final = [1.0] * 30 + [0.05] * 10 + [0.0] * 60
        r = rule(final=final)
        self.assertFalse(r["verdict"])
        self.assertTrue(r["stop_for_peter"])
        self.assertIsNone(r["chosen"])
        self.assertIn("no grid value", r["why"])

    def test_the_clock_runs_from_the_baseline(self):
        r = rule(t0=1.0, t1=4.0)
        self.assertEqual(r["crossings"], 3.0)
        self.assertEqual(rule(t0=1.0, t1=1.0)["why"], "the elapsed crossings are not finite and positive")

    def test_ineligible_test_4_stops(self):
        cases = [({"leg_ok": False}, "did not verify"),
                 ({"conservation_ok": None}, "conservation"),
                 ({"final": [1.0] * 100}, "not positive"),
                 ({"final": FINAL[:-1] + [1.2]}, "outside"),
                 ({"final": FINAL[:-1] + [math.nan]}, "outside"),
                 ({"base": [1.0] * 30 + [0.0] * 69 + [-1e-6]}, "outside"),
                 ({"final": [1.0] * 60 + [0.0] * 40}, "drifted")]
        for kw, why in cases:
            r = rule(**kw)
            self.assertFalse(r["verdict"], kw)
            self.assertTrue(r["stop_for_peter"], kw)
            self.assertIn(why, r["why"], kw)
        bad_mass = E.phi_c_rule([dump(BASE), dump(FINAL, mass=[1.0] * 99 + [0.0], time=3.0)],
                                True, True)
        self.assertIn("mass", bad_mass["why"])
        not_zero = E.phi_c_rule([dump(BASE, cycle=5), dump(FINAL, time=3.0)], True, True)
        self.assertIn("cycle-0", not_zero["why"])


def passing_stage_a():
    """A stage A record in which every gate's verdict is true."""
    rec = {}
    for _, _, path in stages.HARD_STOPS + stages.QUALIFICATION:
        x = rec
        for k in path[:-1]:
            x = x.setdefault(k, {})
        x[path[-1]] = True if path[-1] == "diag_counts" else {"verdict": True}
    return rec


class StageBGate(unittest.TestCase):
    NOW = {"patches": {"a.diff": "1"},
           "binaries": {"diag": "2", "patched": "3", "unpatched": "4", "music": "5",
                        "onezone": "6"},
           "commit": "abc"}
    INPUTS = {"x_h2": 4e-10, "camb_path": "/camb", "camb_sha256": None}
    MANIFEST = {"attempt_id": "att1", "binding": NOW, "inputs": INPUTS}

    def record(self, chosen=1e-3, verdict=True, **over):
        r = {"binding": dict(self.NOW), "attempt_id": "att1", "attempt_sha256": "msha",
             "completed": True, "inputs": dict(self.INPUTS)}
        r.update(passing_stage_a())
        r["judged"]["mixing_leakage"]["phi_c"] = {"verdict": verdict, "chosen": chosen, "why": "x"}
        r["gates"] = stages.stage_a_gates(r)
        r["outcome"] = r["gates"]["outcome"]
        r.update(over)
        return r

    def test_the_stored_outcome_must_be_stage_b(self):
        for bad in ("fallback", "stop_for_peter", None):
            self.assertIn("own outcome", self.gate(record=self.record(outcome=bad)))
        rec = self.record()
        rec["gates"] = dict(rec["gates"], outcome="fallback")
        self.assertIn("own outcome", self.gate(record=rec))

    def args(self, **over):
        a = mock.Mock(phi_c=1e-3, x_h2=4e-10, camb_path="/camb", stage_a_sha256="rsha",
                      attempt=(self.MANIFEST, "msha"))
        for k, v in over.items():
            setattr(a, k, v)
        return a

    def gate(self, record=None, args=None, now=None, sha="rsha"):
        return stages.stage_b_gate(record or self.record(), args or self.args(),
                                   self.NOW if now is None else now, sha)

    def test_the_matching_record_and_value_pass(self):
        self.assertIsNone(self.gate())

    def test_another_attempt_or_record_stops(self):
        self.assertIn("--stage-a-sha256", self.gate(sha="other"))
        self.assertIn("--stage-a-sha256", self.gate(args=self.args(stage_a_sha256=None)))
        # an identical build from an older attempt: same binding, another attempt id
        self.assertIn("another attempt", self.gate(record=self.record(attempt_id="att0")))
        self.assertIn("another attempt", self.gate(record=self.record(attempt_sha256="old")))
        self.assertIn("incomplete", self.gate(record=self.record(completed=False)))

    def test_builds_and_inputs_must_match(self):
        stale = dict(self.NOW, commit="def")
        self.assertIn("another build", self.gate(record=self.record(binding=stale)))
        self.assertIn("another build", self.gate(now=dict(self.NOW, commit=None)))
        for gone in ("unpatched", "music", "onezone"):
            partial = dict(self.NOW, binaries={k: v for k, v in self.NOW["binaries"].items()
                                               if k != gone})
            m = dict(self.MANIFEST, binding=partial)
            self.assertIn("missing", self.gate(record=self.record(binding=partial), now=partial,
                                               args=self.args(attempt=(m, "msha"))), gone)
        self.assertIn("other inputs", self.gate(args=self.args(x_h2=4e-9)))
        self.assertIn("other inputs", self.gate(args=self.args(camb_path="/other")))

    def test_the_frozen_value_must_be_given(self):
        self.assertIn("not the frozen", self.gate(args=self.args(phi_c=3e-3)))
        self.assertIn("not the frozen", self.gate(args=self.args(phi_c=None)))
        self.assertIn("HS-16", self.gate(record=self.record(None, False)))

    def test_run_stage_b_stops_before_any_run(self):
        import json, os, tempfile
        with tempfile.TemporaryDirectory() as out:
            with open(os.path.join(out, "record-stageA.json"), "w") as f:
                json.dump(self.record(), f)
            args = self.args(phi_c=3e-3)
            args.stage_a_sha256 = stages.runmod.read_json_bytes(
                os.path.join(out, "record-stageA.json"))[1]
            with mock.patch.object(stages, "binding", lambda: dict(self.NOW)), \
                    mock.patch.object(stages.runmod, "OUT", out), \
                    mock.patch.object(stages, "run_one") as run_one:      # the cap file in out
                with self.assertRaises(SystemExit) as cm:
                    stages.run_stage("B", args, None, out)
            self.assertIn("not the frozen", str(cm.exception))
            run_one.assert_not_called()


class Main(unittest.TestCase):
    def setUp(self):
        import tempfile
        from experiments.stg04_3d.t1 import run as runmod
        self.runmod = runmod
        self.tmp = tempfile.TemporaryDirectory()
        self.out = os.path.join(self.tmp.name, "out")
        self.camb = os.path.join(self.tmp.name, "camb")
        os.makedirs(os.path.join(self.camb, "camb"))
        os.makedirs(self.out)
        with open(os.path.join(self.camb, "camb", "cambdll.so"), "wb") as f:
            f.write(b"lib v1")
        self.patches = [mock.patch.object(runmod, "OUT", self.out),
                        mock.patch.object(runmod, "cap"), mock.patch("sys.stdout"),
                        mock.patch.object(stages, "binding", lambda: {"b": 1}),
                        mock.patch.object(runmod, "preflight_check",
                                          lambda step, a: {"ok": True, "problems": []}),
                        mock.patch.object(runmod, "camb_record_check", lambda path, commit: []),
                        mock.patch.object(runmod, "mpi_witness", lambda step, record: None)]
        for p in self.patches:
            m = p.start()
            if p.attribute == "cap":
                m.return_value.remaining_s.return_value = 100
                m.return_value.bounded.side_effect = lambda what, fn, *a, **k: fn(*a, **k)

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def test_a_failed_preflight_stops_the_step_before_anything(self):
        calls = []
        with mock.patch.object(self.runmod, "preflight_check",
                               lambda step, a: {"ok": False, "problems": ["mpirun is not on the path"]}), \
                mock.patch.object(self.runmod, "execute", lambda *a, **k: calls.append(a)), \
                mock.patch.object(stages, "run_stage", lambda *a: calls.append("stage")):
            for argv in (["camb", "--execute"],
                         ["build", "--camb-path", self.camb, "--x-h2", "4e-10", "--execute"],
                         ["stageA", "--camb-path", self.camb, "--x-h2", "4e-10", "--execute"]):
                with self.assertRaises(SystemExit) as cm:
                    self.runmod.main(argv)
                self.assertIn("preflight failed", str(cm.exception))
                self.assertTrue(os.path.exists(os.path.join(self.out, f"record-{argv[0]}-preflight.json")))
                rec, _ = self.runmod.read_json_bytes(os.path.join(self.out, f"record-{argv[0]}.json"))
                self.assertEqual((rec["outcome"], rec["completed"]), ("preflight_failed", False))
        self.assertEqual(calls, [])

    def main(self, *argv, build_rc=0):
        with mock.patch.object(self.runmod, "fetch_commands", lambda: []), \
                mock.patch.object(self.runmod, "verify_sources", lambda: {}), \
                mock.patch.object(self.runmod, "build_commands",
                                  lambda: [("enzo", ["false"], self.out)]), \
                mock.patch.object(self.runmod, "execute", lambda *a: {"returncode": build_rc}), \
                mock.patch.object(stages, "run_stage", lambda *a: {"stage": "x"}):
            return self.runmod.main(list(argv))

    def args(self):
        return ["--execute", "--x-h2", "4e-10", "--camb-path", self.camb]

    def test_a_failed_build_exits_without_a_manifest_and_stages_need_one(self):
        with self.assertRaises(SystemExit) as cm:
            self.main("build", *self.args(), build_rc=2)
        self.assertIn("build failed", str(cm.exception))
        self.assertFalse(os.path.exists(self.runmod.attempt_path()))
        self.assertTrue(os.path.exists(os.path.join(self.out, "record-build.json")))
        with self.assertRaises(SystemExit) as cm:
            self.main("stageA", *self.args())
        self.assertIn("no attempt manifest", str(cm.exception))

    def test_a_failed_rebuild_retires_a_valid_prior_attempt(self):
        old, _ = self.runmod.write_attempt({"b": 1}, self.runmod.input_identity(
            mock.Mock(x_h2=4e-10, camb_path=self.camb)))
        with open(os.path.join(self.out, "record-stageA.json"), "w") as f:
            f.write('{"attempt_id": "%s", "completed": true}' % old["attempt_id"])
        with self.assertRaises(SystemExit):
            self.main("build", *self.args(), build_rc=2)
        self.assertFalse(os.path.exists(self.runmod.attempt_path()))
        self.assertTrue(os.path.exists(os.path.join(
            self.out, f"attempt-{old['attempt_id']}.retired.json")))
        for step in ("stageA", "stageB"):
            with self.assertRaises(SystemExit) as cm:
                self.main(step, *self.args(), "--phi-c", "1e-3")
            self.assertIn("no attempt manifest", str(cm.exception), step)

    def test_build_needs_the_inputs_and_stages_need_the_same_bytes(self):
        with self.assertRaises(SystemExit) as cm:
            self.main("build", "--execute", build_rc=0)
        self.assertIn("needs --x-h2", str(cm.exception))
        with mock.patch.object(self.runmod, "ENZO_BUILDS", {}), \
                mock.patch.object(self.runmod, "MUSIC_BINARY", self.camb), \
                mock.patch.object(self.runmod, "ONEZONE_BINARY", self.camb):
            self.main("build", *self.args(), build_rc=0)
        m, _ = self.runmod.read_attempt()
        self.assertEqual(m["inputs"]["x_h2"], 4e-10)
        self.assertIsNotNone(m["inputs"]["camb_sha256"])
        self.main("stageA", *self.args())                    # the same inputs: it starts
        with open(os.path.join(self.camb, "camb", "cambdll.so"), "wb") as f:
            f.write(b"lib v2")                               # the same path, other bytes
        with self.assertRaises(SystemExit) as cm:
            self.main("stageA", *self.args())
        self.assertIn("CAMB build's files", str(cm.exception))

    def test_a_record_is_parsed_from_the_bytes_it_is_hashed_from(self):
        p = os.path.join(self.out, "r.json")
        with open(p, "wb") as f:
            f.write(b'{"a": 1}')
        obj, sha = self.runmod.read_json_bytes(p)
        self.assertEqual(obj, {"a": 1})
        self.assertEqual(sha, self.runmod.sha256(p))


class Disposition(unittest.TestCase):
    def test_a_tie_under_the_approved_budget_goes_to_the_smallest(self):
        final = [1.0] * 30 + [0.05] * 2 + [0.0] * 68      # the same leakage at every grid value
        r = rule(final=final)                             # the approved budget, 0.01
        self.assertEqual(E.PHI_C_BUDGET, 0.01)
        per = {v["per_crossing"] for v in r["table"].values()}
        self.assertEqual(len(per), 1)
        self.assertAlmostEqual(per.pop(), 2 * 0.95 / 69.9 / 3)
        self.assertEqual(r["chosen"], 1e-4)

    def test_an_unreadable_test_4_is_a_stop_with_no_value(self):
        r = stages.freeze_phi_c([{"time": 0.0, "cycle": 0, "leaf": {}},
                                 {"time": 3.0, "cycle": 9, "leaf": {}}], True, True)
        self.assertFalse(r["verdict"])
        self.assertTrue(r["stop_for_peter"])
        self.assertIsNone(r["chosen"])
        self.assertIn("could not apply", r["why"])


class CambOrigin(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.tmp = tempfile.TemporaryDirectory()
        self.good = os.path.join(self.tmp.name, "CAMB-2.0.5")
        os.makedirs(os.path.join(self.good, "camb"))
        with open(os.path.join(self.good, "camb", "__init__.py"), "w") as f:
            f.write("")
        self.lib = os.path.join(self.good, "camb", "camblib.so")
        with open(self.lib, "wb") as f:
            f.write(b"lib")
        self.maps = os.path.join(self.tmp.name, "maps")

    def tearDown(self):
        self.tmp.cleanup()

    def write_maps(self, *libs):
        with open(self.maps, "w") as f:
            f.write("7f00-7f01 r-xp 00000000 08:01 1 /usr/lib/libc.so.6\n")
            for x in libs:
                f.write(f"7f02-7f03 r-xp 00000000 08:01 2 {x}\n")

    def test_the_frozen_package_and_library_pass(self):
        self.write_maps(self.lib)
        mod = mock.Mock(__file__=os.path.join(self.good, "camb", "__init__.py"))
        r = stages.verify_camb_origin(mod, self.good, self.maps)
        self.assertEqual(r["libraries"], [os.path.realpath(self.lib)])

    def test_a_package_or_library_from_elsewhere_stops(self):
        self.write_maps(self.lib)
        with self.assertRaises(SystemExit):
            stages.verify_camb_origin(mock.Mock(__file__="/usr/lib/python3/camb/__init__.py"),
                                      self.good, self.maps)
        self.write_maps("/opt/other/camb/cambdll.so")
        with self.assertRaises(SystemExit):
            stages.verify_camb_origin(mock.Mock(__file__=os.path.join(self.good, "camb", "__init__.py")),
                                      self.good, self.maps)
        self.write_maps()
        with self.assertRaises(SystemExit) as cm:
            stages.verify_camb_origin(mock.Mock(__file__=os.path.join(self.good, "camb", "__init__.py")),
                                      self.good, self.maps)
        self.assertIn("no CAMB native library", str(cm.exception))

    def test_a_wrong_directory_with_a_fallback_camb_on_the_path_stops(self):
        import sys
        wrong = os.path.join(self.tmp.name, "wrong")
        os.makedirs(wrong)
        with open(os.path.join(wrong, "README"), "w") as f:
            f.write("not camb")
        fallback = os.path.join(self.tmp.name, "site")
        os.makedirs(os.path.join(fallback, "camb"))
        with open(os.path.join(fallback, "camb", "__init__.py"), "w") as f:
            f.write("")
        self.write_maps(self.lib)
        saved_path, saved = list(sys.path), sys.modules.pop("camb", None)
        try:
            sys.path.append(fallback)
            with self.assertRaises(SystemExit) as cm:
                stages.import_camb(wrong, self.maps)
            self.assertIn("not inside", str(cm.exception))
            # a CAMB imported earlier from elsewhere is refused too
            with self.assertRaises(SystemExit):
                stages.import_camb(self.good, self.maps)
        finally:
            sys.path[:] = saved_path
            sys.modules.pop("camb", None)
            if saved is not None:
                sys.modules["camb"] = saved

    def witness_args(self, expected):
        manifest = {"inputs": {"camb_sha256": expected}}
        return mock.Mock(camb_path=self.good, attempt=(manifest, "m"))

    def test_the_live_witness_records_the_package_libraries_and_digest(self):
        from experiments.stg04_3d.t1 import run as runmod
        self.write_maps(self.lib)
        mod = mock.Mock(__file__=os.path.join(self.good, "camb", "__init__.py"))
        digest = runmod.tree_sha256(self.good)
        w = stages.camb_witness(mod, self.witness_args(digest), self.maps)
        self.assertEqual(w["path"], os.path.realpath(self.good))
        self.assertEqual(w["package"], os.path.realpath(os.path.join(self.good, "camb", "__init__.py")))
        self.assertEqual(w["libraries"], [{"path": os.path.realpath(self.lib),
                                           "sha256": runmod.sha256(self.lib)}])
        self.assertEqual(w["tree_sha256"], digest)
        self.assertEqual(w["manifest_tree_sha256"], digest)

    def test_the_live_witness_stops_on_a_changed_tree_or_no_manifest(self):
        from experiments.stg04_3d.t1 import run as runmod
        self.write_maps(self.lib)
        mod = mock.Mock(__file__=os.path.join(self.good, "camb", "__init__.py"))
        digest = runmod.tree_sha256(self.good)
        with open(self.lib, "wb") as f:                  # the library changed after the manifest
            f.write(b"other")
        with self.assertRaises(SystemExit) as cm:
            stages.camb_witness(mod, self.witness_args(digest), self.maps)
        self.assertIn("changed since the attempt manifest", str(cm.exception))
        with self.assertRaises(SystemExit) as cm:
            stages.camb_witness(mod, mock.Mock(camb_path=self.good, attempt=None), self.maps)
        self.assertIn("no attempt manifest", str(cm.exception))
        other = os.path.join(self.good, "camb", "cambdll.so")   # another layout's name only
        with open(other, "wb") as f:
            f.write(b"lib")
        self.write_maps(other)
        with self.assertRaises(SystemExit) as cm:
            stages.camb_witness(mod, self.witness_args(runmod.tree_sha256(self.good)), self.maps)
        self.assertIn("no camblib.so", str(cm.exception))
        with self.assertRaises(SystemExit):              # a library from elsewhere still stops it
            self.write_maps("/opt/other/camb/cambdll.so")
            stages.camb_witness(mod, self.witness_args(runmod.tree_sha256(self.good)), self.maps)

    def test_ic_inputs_stops_before_camb_runs_when_the_witness_fails(self):
        from experiments.stg04_3d.inputs import ic_pipeline as icp
        args = mock.Mock(camb_path=self.good, x_h2=1e-6, attempt=None)
        with mock.patch.object(stages, "import_camb", lambda p: "camb"), \
                mock.patch.object(icp, "camb_outputs") as run_camb:
            with self.assertRaises(SystemExit) as cm:
                stages.ic_inputs(self.tmp.name, args)
        self.assertIn("not inside", str(cm.exception))
        run_camb.assert_not_called()

    def test_a_symlinked_layout_has_no_digest(self):
        from experiments.stg04_3d.t1 import run as runmod
        self.assertIsNotNone(runmod.tree_sha256(self.good))
        os.symlink(self.lib, os.path.join(self.good, "camb", "link.so"))
        self.assertIsNone(runmod.tree_sha256(self.good))
        self.assertIsNone(runmod.tree_sha256(os.path.join(self.tmp.name, "missing")))


class Lock(unittest.TestCase):
    def test_a_second_step_waits_for_none(self):
        import fcntl, tempfile
        from experiments.stg04_3d.t1 import run as runmod
        with tempfile.TemporaryDirectory() as out, mock.patch.object(runmod, "OUT", out):
            held = open(os.path.join(out, "attempt.lock"), "w")
            fcntl.flock(held, fcntl.LOCK_EX)
            try:
                with self.assertRaises(SystemExit) as cm:
                    runmod.main(["stageA", "--execute"])
                self.assertIn("attempt lock", str(cm.exception))
            finally:
                held.close()


class Gates(unittest.TestCase):
    def set(self, rec, path, value):
        x = rec
        for k in path[:-1]:
            x = x[k]
        x[path[-1]] = value

    def test_every_gate_passing_lets_stage_b_run(self):
        g = stages.stage_a_gates(passing_stage_a())
        self.assertEqual(g["outcome"], "stage_b")
        self.assertEqual(g["failed"], [])

    def test_a_failed_missing_or_unverified_hard_stop_goes_to_peter(self):
        for gid, _, path in stages.HARD_STOPS:
            for bad in ({"verdict": False}, {"verdict": None}, {}, "yes"):
                rec = passing_stage_a()
                self.set(rec, path, bad)
                g = stages.stage_a_gates(rec)
                self.assertEqual(g["outcome"], "stop_for_peter", (gid, bad))
                self.assertIn(gid, g["failed"])
        rec = passing_stage_a()
        del rec["judged"]["cpu_dump_split"]
        self.assertEqual(stages.stage_a_gates(rec)["outcome"], "stop_for_peter")

    def test_a_hard_stop_comes_before_the_fallback(self):
        rec = passing_stage_a()
        self.set(rec, ("judged", "floor_acts", "marking"), {"verdict": False})
        self.assertEqual(stages.stage_a_gates(rec)["outcome"], "fallback")
        self.set(rec, ("judged", "unchanged_hydro"), {"verdict": False})
        self.assertEqual(stages.stage_a_gates(rec)["outcome"], "stop_for_peter")

    def test_each_failed_qualification_test_takes_the_fallback(self):
        for gid, _, path in stages.QUALIFICATION:
            rec = passing_stage_a()
            self.set(rec, path, False if path[-1] == "diag_counts" else {"verdict": None})
            g = stages.stage_a_gates(rec)
            self.assertEqual(g["outcome"], "fallback", gid)
            self.assertEqual(g["failed"], [gid])

    def test_unwritten_witnesses_block_stage_b(self):
        rec = passing_stage_a()
        for key in ("grackle_check", "reducer_pancake", "tracer_ghost_source",
                    "tracer_removed_child_seam", "tracer_right_face", "real_dump_checks"):
            r = dict(rec, judged=dict(rec["judged"]))
            del r["judged"][key]
            self.assertEqual(stages.stage_a_gates(r)["outcome"], "stop_for_peter", key)

    def test_floor_physics_and_marking_route_apart(self):
        from experiments.stg04_3d.t1 import evaluate as E
        good = {"dx": 1.0, "phi_min": 1.0, "tracers": {1}, "time": 0.1}
        with mock.patch.object(E, "floor_candidates", lambda *a: 0), \
                mock.patch.object(E, "_valid_event", lambda e: e.get("valid", True)), \
                mock.patch.object(E, "exposed_flagged_after",
                                  lambda *a: (True, {"checks": 1, "events_without_a_later_dump": 0})):
            ok = E.floor_acts([], 1, 1, 1, 0, events=[good])
            badphys = E.floor_acts([], 1, 1, 1, 0, events=[dict(good, valid=False)])
            badmark = E.floor_acts([], 1, 1, 1, 0, events=[dict(good, phi_min=0.5)])
            nolog = E.floor_acts([], 1, 1, 1, 0, events=None)
        self.assertTrue(ok["floor_physics"]["verdict"] and ok["marking"]["verdict"])
        for name, r, want in (("physics", badphys, "stop_for_peter"), ("marking", badmark, "fallback"),
                              ("no log", nolog, "stop_for_peter")):
            rec = passing_stage_a()
            rec["judged"]["floor_acts"] = r
            self.assertEqual(stages.stage_a_gates(rec)["outcome"], want, name)
        failed = stages.require(ok, [(("floor_acts", "diag", 8, ""), False)])
        self.assertFalse(failed["floor_physics"]["verdict"])
        rec = passing_stage_a()
        rec["judged"]["floor_acts"] = failed
        self.assertEqual(stages.stage_a_gates(rec)["outcome"], "stop_for_peter")

    def test_a_real_test_4_failure_also_fails_phi_c_and_stops(self):
        rec = passing_stage_a()
        rec["judged"]["mixing_leakage"]["conservation"] = {"verdict": False}
        rec["judged"]["mixing_leakage"]["phi_c"] = stages.freeze_phi_c(
            [{"time": 0.0, "cycle": 0, "leaf": {"phi": np.zeros(3), "mass": np.ones(3)}},
             {"time": 3.0, "cycle": 9, "leaf": {"phi": np.zeros(3), "mass": np.ones(3)}}], True, False)
        g = stages.stage_a_gates(rec)
        self.assertEqual(g["outcome"], "stop_for_peter")
        self.assertIn("HS-16", g["failed"])
        self.assertIn("Q-04", g["failed"])

    def test_the_stage_b_gate_refuses_both(self):
        sb = StageBGate()
        rec = sb.record()
        self.set(rec, ("judged", "restart"), {"verdict": False})
        self.assertIn("fallback", sb.gate(record=rec))
        rec = sb.record()
        self.set(rec, ("judged", "write_check"), {"verdict": False})
        self.assertIn("stop for Peter", sb.gate(record=rec))


if __name__ == "__main__":
    unittest.main()


class JudgingCheckpoints(unittest.TestCase):
    """Source notes §42 (Dots' 20:32 UTC review, "Before Request 8"): stage A's judging reads one
    leg or pair at a time, checkpoints each judged part as incomplete with its time and memory,
    and a cap stop while reading leaves no result that reads as stage A's."""

    def test_cap_stop_while_reading(self):
        from experiments.stg04_3d.t1 import run as runmod
        seen, calls = [], []

        def dumps(*a, **k):
            calls.append(a)
            if len(calls) == 2:
                raise runmod.CapReached("T1's cap ran out during judging stage A")
            return []
        with tempfile.TemporaryDirectory() as out, \
                mock.patch.object(stages.runmod, "OUT", out), \
                mock.patch.object(stages, "dumps_of", side_effect=dumps):
            with self.assertRaises(runmod.CapReached):
                stages.judge_stage_a([], progress=lambda p: seen.append(p))
        self.assertEqual(len(seen), 1)
        self.assertFalse(seen[0]["complete"])
        self.assertEqual(seen[0]["judged_parts"], ["floor_acts"])
        r = seen[0]["resources"]
        self.assertIn("floor_acts diag ranks=8", r["legs"])
        self.assertIn("floor_acts", r["judges"])
        for v in r["legs"].values():
            self.assertEqual(set(v), {"read_s", "samples", "bytes_held", "peak_rss_mb",
                                      "metadata_inventory"})
        self.assertFalse(r["judges"]["floor_acts"]["verdicts"]["verdict"])     # its verdict, kept
        self.assertTrue(r["judges"]["floor_acts"]["verdicts"]["why"])

    def test_inventory_marks_unreadable_listings(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "DD0001"))
            open(os.path.join(d, "DD0001", "DD0001.cpu0000"), "w").close()
            ok = stages._inventory([{"path": os.path.join(d, "DD0001", "DD0001")}])
            self.assertTrue(ok["complete"])
            self.assertEqual(ok["files"], 1)
            gone = stages._inventory([{"path": os.path.join(d, "DD0001", "DD0001")},
                                      {"path": os.path.join(d, "DD0009", "DD0009")}])
            self.assertFalse(gone["complete"])
            self.assertEqual(len(gone["errors"]), 1)
            self.assertIn("DD0009", gone["errors"][0])

    def test_bytes_held(self):
        a = np.zeros(10)
        self.assertEqual(stages._nbytes([{"x": a, "y": [a, np.zeros(3, dtype=np.int32)]}]), 80 + 12)

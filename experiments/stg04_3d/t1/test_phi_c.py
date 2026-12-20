"""The approved phi_c rule (Peter, 2026-12-20 17:37 UTC: "Approve with 1%"; requests draft,
Request 4, decision 3) on synthetic test-4 dumps, and stage B's binding to stage A's record."""
import math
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


class StageBGate(unittest.TestCase):
    NOW = {"patches": {"a.diff": "1"}, "binaries": {"diag": "2", "patched": "3", "unpatched": "4"},
           "commit": "abc"}
    MANIFEST = {"attempt_id": "att1", "binding": NOW}

    def record(self, chosen=1e-3, verdict=True, **over):
        r = {"binding": dict(self.NOW), "attempt_id": "att1", "attempt_sha256": "msha",
             "completed": True, "inputs": {"x_h2": 4e-10, "camb_path": "/camb"},
             "judged": {"mixing_leakage": {"phi_c": {"verdict": verdict, "chosen": chosen,
                                                      "why": "x"}}}}
        r.update(over)
        return r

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
        partial = dict(self.NOW, binaries={"diag": "2", "patched": "3"})
        self.assertIn("missing", self.gate(record=self.record(binding=partial), now=partial,
                                           args=self.args(attempt=({"attempt_id": "att1",
                                                                   "binding": partial}, "msha"))))
        self.assertIn("other inputs", self.gate(args=self.args(x_h2=4e-9)))
        self.assertIn("other inputs", self.gate(args=self.args(camb_path="/other")))

    def test_the_frozen_value_must_be_given(self):
        self.assertIn("not the frozen", self.gate(args=self.args(phi_c=3e-3)))
        self.assertIn("not the frozen", self.gate(args=self.args(phi_c=None)))
        self.assertIn("froze no phi_c", self.gate(record=self.record(None, False)))

    def test_run_stage_b_stops_before_any_run(self):
        import json, os, tempfile
        with tempfile.TemporaryDirectory() as out:
            with open(os.path.join(out, "record-stageA.json"), "w") as f:
                json.dump(self.record(), f)
            args = self.args(phi_c=3e-3)
            args.stage_a_sha256 = stages.runmod.sha256(os.path.join(out, "record-stageA.json"))
            with mock.patch.object(stages, "binding", lambda: dict(self.NOW)), \
                    mock.patch.object(stages, "run_one") as run_one:
                with self.assertRaises(SystemExit) as cm:
                    stages.run_stage("B", args, None, out)
            self.assertIn("not the frozen", str(cm.exception))
            run_one.assert_not_called()


class Main(unittest.TestCase):
    def test_a_failed_build_exits_without_a_manifest_and_stages_need_one(self):
        import os, tempfile
        from experiments.stg04_3d.t1 import run as runmod
        with tempfile.TemporaryDirectory() as out, mock.patch.object(runmod, "OUT", out), \
                mock.patch.object(runmod, "cap") as cap, \
                mock.patch.object(runmod, "fetch_commands", lambda: []), \
                mock.patch.object(runmod, "verify_sources", lambda: {}), \
                mock.patch.object(runmod, "build_commands", lambda: [("enzo", ["false"], out)]), \
                mock.patch.object(runmod, "execute", lambda *a: {"returncode": 2}), \
                mock.patch("sys.stdout"):
            cap.return_value.remaining_s.return_value = 100
            with self.assertRaises(SystemExit) as cm:
                runmod.main(["build", "--execute"])
            self.assertIn("build failed", str(cm.exception))
            self.assertFalse(os.path.exists(runmod.attempt_path()))
            self.assertTrue(os.path.exists(os.path.join(out, "record-build.json")))
            with self.assertRaises(SystemExit) as cm:
                runmod.main(["stageA", "--execute"])
            self.assertIn("no attempt manifest", str(cm.exception))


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


if __name__ == "__main__":
    unittest.main()

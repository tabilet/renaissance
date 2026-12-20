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
    NOW = {"patches": {"a.diff": "1"}, "binaries": {"diag": "2"}, "commit": "abc"}

    def record(self, chosen=1e-3, verdict=True, binding=None):
        return {"binding": dict(self.NOW) if binding is None else binding,
                "judged": {"mixing_leakage": {"phi_c": {"verdict": verdict, "chosen": chosen,
                                                         "why": "x"}}}}

    def test_the_matching_record_and_value_pass(self):
        self.assertIsNone(stages.stage_b_gate(self.record(), 1e-3, self.NOW))

    def test_stale_records_other_values_and_no_freeze_stop(self):
        stale = dict(self.NOW, commit="def")
        self.assertIn("another build", stages.stage_b_gate(self.record(binding=stale), 1e-3, self.NOW))
        other = dict(self.NOW, binaries={"diag": "3"})
        self.assertIn("another build", stages.stage_b_gate(self.record(binding=other), 1e-3, self.NOW))
        self.assertIn("another build", stages.stage_b_gate(self.record(), 1e-3, dict(self.NOW, commit=None)))
        self.assertIn("not the frozen", stages.stage_b_gate(self.record(), 3e-3, self.NOW))
        self.assertIn("not the frozen", stages.stage_b_gate(self.record(), None, self.NOW))
        self.assertIn("froze no phi_c", stages.stage_b_gate(self.record(None, False), 1e-3, self.NOW))

    def test_run_stage_b_stops_before_any_run(self):
        import json, os, tempfile
        with tempfile.TemporaryDirectory() as out:
            with open(os.path.join(out, "record-stageA.json"), "w") as f:
                json.dump(self.record(), f)
            args = mock.Mock(phi_c=3e-3)
            with mock.patch.object(stages, "binding", lambda: dict(self.NOW)), \
                    mock.patch.object(stages, "run_one") as run_one:
                with self.assertRaises(SystemExit) as cm:
                    stages.run_stage("B", args, None, out)
            self.assertIn("not the frozen", str(cm.exception))
            run_one.assert_not_called()


if __name__ == "__main__":
    unittest.main()

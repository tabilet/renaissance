"""Checks that paired M11 labels, budgets, and nuisance variants stay independent."""

import csv
import json
from pathlib import Path
import tempfile
import unittest

from experiments.m11.compare import build_report, write_csv


def row(group, pred, score, ratio, endpoint, variant="nominal"):
    return {"id": f"{group}-{variant}", "group": group, "variant": variant,
            "early_nested": {"pass": pred, "score": score},
            "early_spherical": {"jeans_mass_ratio": ratio},
            "outcome": {"status": endpoint}}


class TestPairedM11(unittest.TestCase):
    def test_paired_recovery_reports_each_winner_plus_common_support(self):
        cases = [
            row("both", True, 2., 1.7, "qualified_core"),
            row("nest", True, 1., .8, "qualified_core"),
            row("sph", False, .3, 1.4, "qualified_core"),
            row("nfail", True, .9, .5, "no_core"),
            row("sfail", False, .2, 2.5, "no_core"),
            row("unclear", True, 3., 1., "indeterminate"),
            row("bad_support", None, None, 2., "qualified_core"),
        ]
        report = build_report(cases)
        results = report["nominal"]
        self.assertEqual(results["common_predictor_support"], 6)
        self.assertEqual(results["n_known_outcomes_in_common_support"], 5)
        self.assertEqual(results["n_qualified_cores_in_common_support"], 3)
        winners = results["paired_fixed_thresholds"]["by_independent_endpoint"]["qualified_core"]
        self.assertEqual(winners["nested_only"], ["nest-nominal"])
        self.assertEqual(winners["spherical_only"], ["sph-nominal"])
        self.assertEqual(results["paired_fixed_thresholds"][
            "net_additional_selected_qualified_cores_nested_minus_spherical"], 0)
        self.assertEqual(results["excluded_missing_common_support"][0]["case"], "bad_support-nominal")
        for info in results["methods_fixed_thresholds"].values():
            self.assertEqual((info["tp"], info["fp"], info["fn"], info["tn"]), (2, 1, 1, 1))
            self.assertEqual(info["selected_indeterminate"], 1)
            self.assertEqual(info["precision_among_known_outcomes"], 2/3)
        self.assertEqual(results["equal_budget_followup"]["candidate_budget"], 4)
        json.dumps(report, allow_nan=False)

    def test_fixed_prescription_is_not_relabelled_to_fit_budget(self):
        fixtures = [
            row("a", False, .5, .8, "no_core"),
            row("b", True, .5, .8, "qualified_core"),
            row("c", False, .5, 2., "no_core"),
        ]
        out = build_report(fixtures)["nominal"]
        self.assertEqual(out["methods_fixed_thresholds"]["nested"]["tp"], 1)
        r = out["equal_budget_followup"]["methods"]["nested"]
        self.assertEqual(r["tp"], 0)
        t = r["cutoff_tie"]
        self.assertEqual(t["qualified_cores_bound_over_tie_breaks_only"], [0, 1])
        self.assertEqual(t["tied_cases"], 3)

    def test_nuisance_outcome_transition_not_silently_pooled(self):
        fixtures = [
            row("a", True, .7, .8, "qualified_core"),
            row("b", False, .3, .4, "no_core"),
            row("a", True, .7, .8, "no_core", variant="short"),
            row("b", True, .9, .4, "no_core", variant="short"),
        ]
        out = build_report(fixtures)
        m = out["nuisance_sensitivity_against_nominal"]["short"]
        self.assertEqual(m["known_both_endpoint_count"], 2)
        self.assertEqual(m["endpoint_transitions"], [{"group": "a", "nominal": "qualified_core",
                                                       "variant": "no_core"}])
        self.assertEqual([t["group"] for t in m["early_selection_toggles"]["nested"]], ["b"])
        self.assertEqual(out["nominal"]["n_material_cases"], 2)
        self.assertEqual(out["by_variant_separate_not_pooled"]["short"][
            "n_qualified_cores_in_common_support"], 0)

    def test_exact_jeans_boundary_and_csv(self):
        fixtures = [row("a", True, 1., 1., "indeterminate")]
        source = build_report(fixtures)
        self.assertTrue(source["case_records"][0]["early_selected"]["spherical"])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "out.csv"
            write_csv(path, source["case_records"])
            with path.open() as f:
                record = next(csv.DictReader(f))
            self.assertEqual(record["later_independent_endpoint"], "indeterminate")

    def test_common_gate_changes_both_predictions_but_not_endpoints(self):
        base = [row("a", True, .7, 1.4, "qualified_core"),
                row("b", True, .5, 1.2, "no_core"),
                row("c", True, .5, 1.2, "qualified_core")]
        base[0]["early_shared_gate"] = True
        base[1]["early_shared_gate"] = False
        r = build_report(base)["nominal"]
        self.assertEqual(r["methods_fixed_thresholds"]["nested"]["tp"], 2)
        shared = r["shared_early_gate_sensitivity"]
        self.assertEqual(shared["known_gate_cases"], 2)
        self.assertEqual(shared["excluded_unknown_gate"], ["c-nominal"])
        for m in shared["methods"].values():
            self.assertEqual((m["tp"], m["fp"], m["tn"], m["fn"]), (1, 0, 1, 0))

    def test_bad_duplicate_material_and_invalid_ratio(self):
        r = row("a", False, .2, .8, "no_core")
        with self.assertRaisesRegex(ValueError, "must be unique"):
            build_report([r, {**r, "id": "b"}])
        with self.assertRaisesRegex(ValueError, "cannot be negative"):
            build_report([row("a", False, .2, -.1, "no_core")])

    def test_null_or_empty_labels_are_not_named_none(self):
        for key in ("id", "group", "variant"):
            for bad in (None, "", True, 1.5):
                with self.subTest(key=key, bad=bad):
                    with self.assertRaisesRegex(ValueError, "nonempty strings or integers"):
                        build_report([{**row("a", False, .2, .8, "no_core"), key: bad}])


if __name__ == "__main__":
    unittest.main()

"""Controls for frozen holdout scoring (never generate the holdout in tests)."""

import unittest

import numpy as np

from experiments.m10.evaluate import (ApertureBank, _paired_by_truth, _strict_dataset,
                                      candidates_spherical, deduplicate, pair_masks,
                                      score)


def item(i, mask, axis=1, parent=None, score_value=0.):
    return {"id": i, "mask": mask, "axis_count": axis, "parent_id": parent,
            "center": [0., 0., 0.], "score": score_value}


class TestBlindEvaluator(unittest.TestCase):
    def setUp(self):
        self.support = np.ones((9, 9, 9), dtype=bool)
        self.parent = np.zeros_like(self.support)
        self.parent[1:-1, 1:-1, 1:-1] = True
        self.child = np.zeros_like(self.support)
        self.child[2:-2, 2:-2, 2:-2] = True

    def test_truth_is_not_a_detector_feature(self):
        data = {k: k for k in ("positions", "density", "density_frames", "velocity", "times",
                               "valid_mask", "truth", "kind", "pattern_velocity")}
        x = _strict_dataset(data)
        self.assertEqual(set(x), {"positions", "density", "density_frames", "velocity", "times",
                                  "valid_mask"})

    def test_flow_duplicates_keep_strongest_not_text_order(self):
        # Native flow candidates carry integer IDs and "strength", not "score".
        flow = [{"id": i, "mask": self.parent, "axis_count": 1, "parent_id": None,
                 "center": [0., 0., 0.], "strength": s}
                for i, s in ((2, 5.), (10, 1.), (3, 1.))]
        kept, aliases = deduplicate(flow, self.support)
        self.assertEqual([r["id"] for r in kept], ["2"])
        self.assertEqual(aliases, {"10": "2", "3": "2"})
        # Equal strength keeps input order rather than sorting "10" before "2".
        for c in flow:
            c["strength"] = 1.
        kept, _ = deduplicate(flow, self.support)
        self.assertEqual([r["id"] for r in kept], ["2"])
        spheres = [item(f"s{i}", self.parent, axis=None, score_value=.5) for i in (2, 10)]
        self.assertEqual([r["id"] for r in deduplicate(spheres, self.support)[0]], ["s2"])

    def test_same_rank_duplicates_and_geometry_links(self):
        estimates = [item("dup", self.parent, score_value=.2), item("p", self.parent, score_value=.5),
                     item("c", self.child, axis=2, parent="dup")]
        ref = [item("P", self.parent), item("C", self.child, axis=2, parent="P")]
        kept, aliases = deduplicate(estimates, self.support)
        self.assertEqual([r["id"] for r in kept], ["p", "c"])
        self.assertEqual(aliases, {"dup": "p"})
        r = score(estimates, ref, self.support)
        self.assertEqual((r["tp"], r["fp"], r["fn"], r["scale_duplicates_suppressed"]),
                         (2, 0, 0, 1))
        self.assertEqual((r["tp_nesting"], r["fp_nesting"], r["fn_nesting"]), (1, 0, 0))

    def test_one_candidate_cannot_recover_two_overlapping_truths(self):
        pairs = pair_masks([item("p", self.parent)],
                           [item("P", self.parent), item("C", self.child)])
        self.assertEqual(pairs, [(0, 0, 1.)])

    def test_unmatched_parent_edge_counts_false(self):
        r = score([item("p", self.parent), item("c", self.child, axis=2, parent="p")],
                  [item("P", self.parent)], self.support)
        self.assertEqual((r["tp_nesting"], r["fp_nesting"], r["fn_nesting"]), (0, 1, 0))

    def test_radius_contrast_and_valid_support(self):
        density = np.zeros(self.support.shape)
        density[self.child] = 1.5
        axis = np.linspace(-1, 1, len(density))
        bank = ApertureBank(density, axis, self.support)
        found = candidates_spherical(bank, radii=[2], quantile=.99)
        self.assertTrue(found)
        self.assertTrue((found[0]["mask"] & self.support).any())
        r = bank.contrast(bank.mask((4,4,4), 1), [0,0,0])
        self.assertTrue(r["high_contrast_top_decile"])
        self.assertTrue(r["absolute_spherical_delta_ge_1"])
        self.assertAlmostEqual(r["footprint_mean_delta"], 1.5)
        invalid = bank.contrast(bank.mask((0,0,0), 1), [-1,-1,-1])
        self.assertIsNone(invalid["equal_volume_sphere_mean_delta"])

    def test_paired_counts_use_fixed_truth_contrast(self):
        row = {"kind": "filament", "seed": 16, "truth": {"t": {
            "axis_count": 2, "high_contrast_top_decile": True,
            "absolute_spherical_delta_ge_1": False}}, "methods": {
            "flow": {"matches": [{"truth": "t", "predicted_axes": 2}]},
            "density_spheres": {"matches": []}, "local_tide_spheres": {"matches": []}}}
        got = _paired_by_truth([row])["by_truth_axis_count"]["2"]
        self.assertEqual(got["flow_only"], 1)
        self.assertEqual(got["by_method"]["flow"]["axis_exact_top_decile"], 1)
        self.assertEqual(got["by_method"]["flow"]["recovered_truth_delta_ge_1"], 0)


if __name__ == "__main__":
    unittest.main()

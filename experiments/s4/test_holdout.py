"""The holdout driver: seeds, protocol checks, and the full verdict path on
constructed inputs (Dots, 080eafa and 9425c12: exactly-at and just-over limits,
zero spend and fallback precedence)."""
import json
import random
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from experiments.m10 import scenes
from experiments.s4 import holdout as ho
from experiments.s4 import methods as me
from experiments.s4 import pipeline as pl
from experiments.s4 import scoring as sc

OK = dict(calibration_passed=True, precision_meets=True, subsets_calibrated=True,
          subsets_precise=dict(S1=True, S2=True))


def constructed(n_flagged=0, empty=False, offset=0.):
    """54 scenes, one truth object and one matching candidate each, distinct scores."""
    out = []
    i = 0
    for kind in scenes.KINDS:
        for _ in range(ho.PER_KIND):
            k = 0 if empty else 1
            out.append(sc.Scene(kind=kind, scores=np.full(k, 100. - i + offset),
                                axis_counts=[1]*k, cand_truth_iou=np.ones((k, 1)),
                                cand_cand_iou=np.ones((k, k)), n_truth=1,
                                flagged=np.full(k, i < n_flagged), label=f"{kind}:{i}"))
            i += 1
    return out


def tg(r):
    counts = {(s.kind, j): s.n_truth for j, s in enumerate(r)}
    return ho.targets(counts)


class VerdictPath(unittest.TestCase):
    def run_assess(self, r4, r5, status=OK, checks=True, subsets=None):
        t = tg(r4)
        return ho.assess(r4, r5, 50, T=t["T"], draws=40, seed=1, status=status, checks_passed=checks,
                         subsets=subsets, targets_=t["subsets"])

    def test_flagged_exactly_at_limit_passes(self):
        res = self.run_assess(constructed(), constructed(n_flagged=5))
        self.assertEqual(res["flagged_share"], .10)
        self.assertNotEqual(res["row"], 1)

    def test_flagged_just_over_limit_fails(self):
        res = self.run_assess(constructed(), constructed(n_flagged=6))
        self.assertAlmostEqual(res["flagged_share"], .12)
        self.assertEqual(res["row"], 1)

    def test_zero_spend_fails_checks(self):
        res = self.run_assess(constructed(), constructed(empty=True))
        self.assertEqual(res["spend"][1], 0)
        self.assertEqual(res["row"], 1)
        self.assertIn("a method spent nothing", res["reasons"])

    def test_zero_spend_by_r4_fails_checks(self):
        res = self.run_assess(constructed(empty=True), constructed())
        self.assertEqual(res["row"], 1)

    def test_calibration_fallback_takes_precedence(self):
        res = self.run_assess(constructed(), constructed(empty=True),
                              status=dict(OK, calibration_passed=False))
        self.assertEqual(res["row"], 0)

    def test_precision_fallback_takes_precedence(self):
        res = self.run_assess(constructed(), constructed(n_flagged=6),
                              status=dict(OK, precision_meets=False))
        self.assertEqual(res["row"], 0)

    def test_failed_check_is_row_1(self):
        res = self.run_assess(constructed(), constructed(), checks=False)
        self.assertEqual(res["row"], 1)

    def test_identical_methods_near_zero(self):
        res = self.run_assess(constructed(), constructed(), subsets=me.SUBSETS)
        self.assertEqual((res["L"], res["U"]), (0., 0.))
        self.assertEqual(res["row"], 5)
        self.assertTrue(all(v["status"] == "exploratory" for v in res["subsets"]["report"].values()))

    def test_subsets_exploratory_when_not_calibrated(self):
        res = self.run_assess(constructed(), constructed(), subsets=me.SUBSETS,
                              status=dict(OK, subsets_calibrated=False))
        self.assertEqual(res["subsets"]["holm_rejected"], {})

    def test_target_boundaries(self):
        T = 5
        self.assertEqual(sc.verdict(5, 9, T)[0], 3)            # L exactly at T
        self.assertEqual(sc.verdict(4.999, 9, T)[0], 4)        # just under
        self.assertEqual(sc.verdict(1, 4.999, T)[1].endswith("(below target)"), True)
        self.assertEqual(sc.verdict(0, 4.999, T)[0], 5)
        self.assertEqual(sc.verdict(0, 5, T)[0], 6)            # U at T is not near zero
        self.assertEqual(sc.verdict(-4.999, 0, T)[0], 5)
        self.assertEqual(sc.verdict(-5, 0, T)[0], 6)

    def test_flag_limit_compared_unrounded(self):
        args = dict(spend=(50, 50), calibration_passed=True, precision_meets=True, checks_passed=True)
        self.assertNotEqual(sc.final_verdict(0, 1, 5, flagged_share=.1, **args)[0], 1)
        self.assertEqual(sc.final_verdict(0, 1, 5, flagged_share=.1 + 1e-12, **args)[0], 1)


class Seeds(unittest.TestCase):
    def test_draw_is_balanced_and_reserved(self):
        seeds = ho.draw_seeds(random.Random(3))
        flat = ho.check_seeds(seeds)
        self.assertEqual(len(flat), 54)
        self.assertFalse({s for _, s in flat} & ho.reserved_seeds())

    def test_development_seeds_refused(self):
        dev = {}
        for k, s in me.scene_seeds("precision", 0, ho.PER_KIND):
            dev.setdefault(k, []).append(s)
        with self.assertRaises(ho.Refused):
            ho.check_seeds(dev)
        self.assertEqual(len(ho.check_seeds(dev, dry_run=True)), 54)

    def test_duplicate_or_unbalanced_refused(self):
        seeds = ho.draw_seeds(random.Random(4))
        seeds["knot"][1] = seeds["knot"][0]
        with self.assertRaises(ho.Refused):
            ho.check_seeds(seeds)
        seeds = ho.draw_seeds(random.Random(5))
        seeds["knot"].pop()
        with self.assertRaises(ho.Refused):
            ho.check_seeds(seeds)

    def test_draw_never_overwrites(self):
        d = tempfile.mkdtemp()
        with mock.patch("builtins.print"):
            self.assertEqual(ho.main(["draw", "--out-dir", d]), 0)
        first = (Path(d)/"holdout-seeds.json").read_text()
        with self.assertRaises(FileExistsError):
            ho.main(["draw", "--out-dir", d])
        self.assertEqual((Path(d)/"holdout-seeds.json").read_text(), first)


class Targets(unittest.TestCase):
    def test_subset_targets(self):
        counts = {(k, i): 1 for i, k in enumerate(k for k in scenes.KINDS for _ in range(6))}
        t = ho.targets(counts)
        self.assertEqual((t["N"], t["T"]), (54, 6))
        self.assertEqual(t["subsets"]["S1"], dict(members=["nested"], N_S=6, N_C=48, T_S=3, T_C=5))
        self.assertEqual(t["subsets"]["S2"]["N_S"], 12)


class Verify(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.seeds = ho.dev_seed_file(self.d/"seeds.json")
        proto = dict(label="DEVELOPMENT DRY RUN", code=dict(code_digest=ho.cb.code_digest(), commit="x"),
                     seeds=dict(sha256=ho.sha256(self.seeds)),
                     rungs=dict(fit_sha256=ho.sha256(ho.FIT)),
                     sensitivity=dict(alt_scales_standard=dict(sha256=ho.sha256(ho.ALT_STANDARD))))
        self.proto = self.d/"protocol.json"
        self.proto.write_text(json.dumps(proto))

    def test_matching_dry_run_accepted(self):
        ho.verify(self.proto, self.seeds, True, False)

    def test_changed_seed_file_refused(self):
        self.seeds.write_text(self.seeds.read_text() + " ")
        with self.assertRaises(ho.Refused):
            ho.verify(self.proto, self.seeds, True, False)

    def test_changed_code_refused(self):
        with mock.patch.object(ho.cb, "code_digest", return_value="0"*64):
            with self.assertRaises(ho.Refused):
                ho.verify(self.proto, self.seeds, True, False)

    def test_uncommitted_protocol_refused(self):
        with self.assertRaises(ho.Refused):
            ho.verify(self.proto, self.seeds, False, False)

    def test_scored_once(self):
        (self.d/ho.RESULT).write_text("{}")
        with self.assertRaises(ho.Refused):
            ho.score(self.proto, self.seeds, self.d)


class Sensitivity(unittest.TestCase):
    def test_primary_unchanged_and_variants_differ(self):
        obs = me._observed(scenes.create_scene("nested", 100_000_000, 40))
        fit = me.Fit.from_json(ho.FIT.read_text())
        frozen = pl.shared(obs, fit.standard)
        base = pl.velocity_block(obs, frozen)
        self.assertEqual(pl.velocity_block(obs, frozen, boundary_factor=1.), base)
        zero = pl.velocity_block(obs, frozen, frame_mode="zero")
        v = np.asarray(obs["velocity"], dtype=float)
        for c in frozen:
            if c["state"] == "eligible" and zero[c["key"]]["frame_speed"] is not None:
                self.assertAlmostEqual(zero[c["key"]]["frame_speed"],
                                       float(np.linalg.norm(v[0][c["mask"]].mean(axis=0))))
        with self.assertRaises(ValueError):
            pl.velocity_block(obs, frozen, frame_mode="true")


if __name__ == "__main__":
    unittest.main()

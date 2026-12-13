"""The holdout driver: seeds, protocol checks, and the full verdict path on
constructed inputs (Dots, 080eafa and 9425c12: exactly-at and just-over limits,
zero spend and fallback precedence; ddd7c13: dry runs kept apart from the
holdout score, subset diagnostics, rung accounting, resume and environment)."""
import json
import os
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from experiments.m10 import scenes
from experiments.s4 import diagnostics as dg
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
        dev = dev_set("precision", 0)
        with self.assertRaises(ho.Refused):
            ho.check_seeds(dev)
        self.assertEqual(len(ho.check_seeds(dev, dry_run=True)), 54)

    def test_dry_run_refuses_holdout_seeds(self):
        with self.assertRaises(ho.Refused):
            ho.check_seeds(ho.draw_seeds(random.Random(6)), dry_run=True)

    def test_dry_run_refuses_mixed_or_partial_development_seeds(self):
        mixed = dev_set("precision", 0)
        mixed["knot"][0] = dev_set("precision", 1)["knot"][0]
        self.assertIsNone(ho.development_set(mixed))
        with self.assertRaises(ho.Refused):
            ho.check_seeds(mixed, dry_run=True)

    def test_development_sets_recognised(self):
        for space in ("tuning", "calibration", "precision"):
            self.assertEqual(ho.development_set(dev_set(space, 3)), (space, 3))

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


def dev_set(space, index):
    out = {}
    for k, s in me.scene_seeds(space, index, ho.PER_KIND):
        out.setdefault(k, []).append(s)
    return out


LOCK = json.loads(ho.cb.ENV_LOCK.read_text())
GOOD_ENV = {v: "1" for v in ho.THREAD_VARS}
GOOD_LAUNCH = dict(env=GOOD_ENV, numpy_preloaded=False)


def launch(**env):
    return dict(env=dict(GOOD_ENV, **env), numpy_preloaded=False)


def manifest(d, mode, seeds_path, **over):
    """A constructed protocol file of either mode that matches this checkout."""
    digest = ho.cb.code_digest()
    raw = json.loads(Path(seeds_path).read_text())
    dev = ho.development_set(raw)
    proto = dict(label=ho.MODES[mode], mode=mode,
                 code=dict(code_digest=digest, commit="x", env_lock=LOCK,
                           digests=dict(reviewed_driver=dict(code_digest=digest))),
                 seeds=dict(sha256=ho.sha256(seeds_path), development_set=list(dev) if dev else None),
                 rungs=dict(fit_sha256=ho.sha256(ho.FIT)),
                 sensitivity=dict(alt_scales_standard=dict(sha256=ho.sha256(ho.ALT_STANDARD))),
                 interval=dict(draws=10), budget=dict(B=50), calibration={}, targets={})
    proto.update(over)
    path = Path(d)/f"protocol-{mode}.json"
    path.write_text(json.dumps(proto))
    return path


def no_scenes(*a, **k):
    raise AssertionError("a scene was generated before the mode checks")


@mock.patch.object(ho, "LAUNCH", GOOD_LAUNCH)
@mock.patch.object(scenes, "create_scene", no_scenes)
class Modes(unittest.TestCase):
    """Dots finding 1: a dry run never touches a holdout protocol or seed file,
    and the holdout score never takes a development one, before any scene."""

    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.dev_seeds = ho.dev_seed_file(self.d/"dev-seeds.json")
        self.hold_seeds = self.d/"holdout-seeds.json"
        self.hold_seeds.write_text(json.dumps(ho.draw_seeds(random.Random(7))))
        self.dev_proto = manifest(self.d, "development", self.dev_seeds)
        self.hold_proto = manifest(self.d, "holdout", self.hold_seeds)

    def test_matching_dry_run_accepted(self):
        ho.verify(self.dev_proto, self.dev_seeds, True, False)

    def test_dry_run_refuses_holdout_protocol(self):
        with self.assertRaisesRegex(ho.Refused, "needs a development protocol"):
            ho.score(self.hold_proto, self.hold_seeds, self.d/"out", dry_run=True)
        self.assertFalse((self.d/"out").exists())

    def test_dry_run_refuses_holdout_seeds_with_dev_protocol(self):
        with self.assertRaises(ho.Refused):
            ho.score(self.dev_proto, self.hold_seeds, self.d/"out", dry_run=True)

    def test_holdout_score_refuses_dev_protocol(self):
        with self.assertRaisesRegex(ho.Refused, "needs a holdout protocol"):
            ho.score(self.dev_proto, self.dev_seeds)

    def test_holdout_score_refuses_dev_seeds(self):
        proto = manifest(self.d, "holdout", self.dev_seeds)
        with self.assertRaises(ho.Refused):
            ho.score(proto, self.dev_seeds)

    def test_relabelled_protocol_refused(self):
        proto = manifest(self.d, "development", self.dev_seeds, label=ho.MODES["holdout"])
        with self.assertRaises(ho.Refused):
            ho.verify(proto, self.dev_seeds, True, False)

    def test_other_development_set_refused(self):
        other = self.d/"other.json"
        other.write_text(json.dumps(dev_set("precision", 1)))
        proto = manifest(self.d, "development", self.dev_seeds, seeds=dict(
            sha256=ho.sha256(other), development_set=["precision", 0]))
        with self.assertRaisesRegex(ho.Refused, "not the development set"):
            ho.verify(proto, other, True, False)

    def test_dry_protocol_refuses_holdout_seeds(self):
        with mock.patch.object(ho, "truth_count", no_scenes):
            with self.assertRaises(ho.Refused):
                ho.build_protocol(self.hold_seeds, dry_run=True)

    def test_holdout_protocol_needs_reviewed_digest(self):
        with mock.patch.object(ho, "truth_count", no_scenes):
            with self.assertRaisesRegex(ho.Refused, "reviewed-digest"):
                ho.build_protocol(self.hold_seeds, dry_run=False)
            with self.assertRaisesRegex(ho.Refused, "reviewed-digest"):
                ho.build_protocol(self.hold_seeds, dry_run=False, reviewed_digest="0"*64)

    def test_changed_seed_file_refused(self):
        self.dev_seeds.write_text(self.dev_seeds.read_text() + " ")
        with self.assertRaises(ho.Refused):
            ho.verify(self.dev_proto, self.dev_seeds, True, False)

    def test_changed_code_refused(self):
        with mock.patch.object(ho.cb, "code_digest", return_value="0"*64):
            with self.assertRaises(ho.Refused):
                ho.verify(self.dev_proto, self.dev_seeds, True, False)

    def test_unreviewed_digest_refused(self):
        proto = manifest(self.d, "development", self.dev_seeds,
                         code=dict(code_digest=ho.cb.code_digest(), commit="x", env_lock=LOCK,
                                   digests=dict(reviewed_driver=dict(code_digest="0"*64))))
        with self.assertRaisesRegex(ho.Refused, "reviewed driver"):
            ho.verify(proto, self.dev_seeds, True, False)

    def test_uncommitted_holdout_protocol_refused(self):
        with self.assertRaisesRegex(ho.Refused, "not committed"):
            ho.verify(self.hold_proto, self.hold_seeds, False, False)

    def test_designated_directory(self):
        want = ho.RUNS/ho.sha256(self.hold_proto)[:16]
        self.assertEqual(ho.scoring_dir(self.hold_proto, False, None), want)
        self.assertEqual(ho.scoring_dir(self.hold_proto, False, want), want)
        with self.assertRaisesRegex(ho.Refused, "writes only to"):
            ho.scoring_dir(self.hold_proto, False, self.d/"elsewhere")
        with self.assertRaisesRegex(ho.Refused, "under holdout-runs"):
            ho.scoring_dir(self.dev_proto, True, ho.RUNS/"x")
        with self.assertRaisesRegex(ho.Refused, "--out-dir"):
            ho.scoring_dir(self.dev_proto, True, None)

    def test_binding(self):
        out = self.d/"run"
        ho.bind(out, "a"*64, "development", 10, False)
        ho.bind(out, "a"*64, "development", 10, False)            # resume: same protocol and settings
        for args in (("b"*64, "development", 10, False), ("a"*64, "development", 20, False),
                     ("a"*64, "holdout", 10, True)):
            with self.assertRaisesRegex(ho.Refused, "bound to"):
                ho.bind(out, *args)
        stray = self.d/"stray"
        stray.mkdir()
        (stray/"x").write_text("")
        with self.assertRaisesRegex(ho.Refused, "no binding"):
            ho.bind(stray, "a"*64, "development", 10, False)

    def test_scored_once(self):
        out = self.d/"run"
        out.mkdir()
        (out/ho.DRY_RESULT).write_text("{}")
        with self.assertRaisesRegex(ho.Refused, "scored once"):
            ho.score(self.dev_proto, self.dev_seeds, out, dry_run=True)
        with mock.patch.object(ho, "_git", return_value=(0, "abc123")):
            self.assertIn("abc123", ho.already_scored(ho.RUNS/"0", False))

    def test_env_override_development_only(self):
        with self.assertRaisesRegex(ho.Refused, "development dry runs only"):
            ho.verify(self.hold_proto, self.hold_seeds, False, True)


class Environment(unittest.TestCase):
    """Dots finding 4: the live environment against the protocol's saved lock."""

    def test_matching_lock(self):
        self.assertEqual(ho.env_against(LOCK, GOOD_LAUNCH), [])

    def test_inherited_thread_count_refused(self):
        bad = ho.env_against(LOCK, launch(OPENBLAS_NUM_THREADS="4"))
        self.assertEqual(bad, ["OPENBLAS_NUM_THREADS='4', locked '1'"])
        self.assertTrue(ho.env_against(LOCK, launch(MKL_NUM_THREADS=None)))   # unset is not 1

    def test_numpy_imported_first_refused(self):
        self.assertTrue(ho.env_against(LOCK, dict(GOOD_LAUNCH, numpy_preloaded=True)))

    def test_lock_without_threads_refused(self):
        lock = {k: v for k, v in LOCK.items() if k != "threads"}
        self.assertIn("the lock does not fix all three thread settings", ho.env_against(lock, GOOD_LAUNCH))

    def test_dry_run_refuses_inherited_threads_unless_overridden(self):
        d = Path(tempfile.mkdtemp())
        seeds = ho.dev_seed_file(d/"s.json")
        proto = manifest(d, "development", seeds)
        with mock.patch.object(ho, "LAUNCH", launch(OMP_NUM_THREADS="8")):
            with self.assertRaisesRegex(ho.Refused, "OMP_NUM_THREADS"):
                ho.verify(proto, seeds, True, False)
            _, bad = ho.verify(proto, seeds, True, True)
            self.assertTrue(bad)

    def test_fresh_process_with_a_setting_absent(self):
        """calibrate.py fills in a missing setting at import; the launch record
        must still show it missing, and the check must refuse (Dots, 7736bd0)."""
        env = dict(os.environ, **GOOD_ENV)
        del env["OMP_NUM_THREADS"]
        code = ("import json, os; from experiments.s4 import holdout as h; "
                "print(json.dumps(dict(launch=h.LAUNCH, now=os.environ.get('OMP_NUM_THREADS'), "
                "bad=h.env_against(json.loads(h.cb.ENV_LOCK.read_text())))))")
        r = subprocess.run([sys.executable, "-c", code], cwd=ho.ROOT, env=env, capture_output=True, text=True,
                           check=True)
        out = json.loads(r.stdout)
        self.assertIsNone(out["launch"]["env"]["OMP_NUM_THREADS"])
        self.assertFalse(out["launch"]["numpy_preloaded"])
        self.assertEqual(out["now"], "1")                          # filled in by the import
        self.assertIn("OMP_NUM_THREADS=None, locked '1'", out["bad"])


class Reached(Exception):
    pass


def reached(*a, **k):
    raise Reached


@mock.patch.object(ho, "LAUNCH", GOOD_LAUNCH)
@mock.patch.object(scenes, "create_scene", no_scenes)
class OneProcess(unittest.TestCase):
    """Dots, 7736bd0: a second live start stops before any work; an
    interrupted run stays resumable; the result appears whole or not at all."""

    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.seeds = ho.dev_seed_file(self.d/"dev-seeds.json")
        self.proto = manifest(self.d, "development", self.seeds)
        self.out = self.d/"run"

    def test_second_live_start_refused_then_resumes(self):
        with mock.patch.object(ho, "_map", reached):
            with self.assertRaises(Reached):                       # first start, interrupted mid-work
                ho.score(self.proto, self.seeds, self.out, dry_run=True)
            starts = (self.out/"starts.jsonl").read_text()
            with ho.ProtocolLock(self.out):                        # a live first process
                with self.assertRaisesRegex(ho.Refused, "another scoring process"):
                    ho.score(self.proto, self.seeds, self.out, dry_run=True)
            self.assertEqual((self.out/"starts.jsonl").read_text(), starts)
            with self.assertRaises(Reached):                       # the lock is free again: resumes
                ho.score(self.proto, self.seeds, self.out, dry_run=True)
        self.assertEqual(len((self.out/"starts.jsonl").read_text().splitlines()), 2)

    def test_lock_released_when_holder_dies(self):
        code = ("import sys, os; from experiments.s4 import holdout as h; "
                f"l = h.ProtocolLock({str(self.out)!r}); l.__enter__(); os._exit(0)")
        subprocess.run([sys.executable, "-c", code], cwd=ho.ROOT, check=True)
        with ho.ProtocolLock(self.out):
            pass

    def test_completion_checked_under_the_lock(self):
        self.out.mkdir()
        (self.out/ho.DRY_RESULT).write_text("{}")
        with ho.ProtocolLock(self.out):
            with self.assertRaisesRegex(ho.Refused, "another scoring process"):
                ho.score(self.proto, self.seeds, self.out, dry_run=True)
        with self.assertRaisesRegex(ho.Refused, "scored once"):
            ho.score(self.proto, self.seeds, self.out, dry_run=True)

    def test_failed_history_query_refused(self):
        with mock.patch.object(ho, "_git", return_value=(128, "")):
            with self.assertRaisesRegex(ho.Refused, "history"):
                ho.already_scored(ho.RUNS/"0", False)

    def test_publish_whole_and_once(self):
        self.out.mkdir()
        path = self.out/ho.RESULT
        ho.publish(path, dict(a=1))
        self.assertEqual(json.loads(path.read_text()), dict(a=1))
        with self.assertRaises(FileExistsError):
            ho.publish(path, dict(a=2))
        self.assertEqual(json.loads(path.read_text()), dict(a=1))
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), [ho.RESULT])

    def test_interrupted_publish_leaves_no_result(self):
        self.out.mkdir()
        path = self.out/ho.RESULT
        with mock.patch.object(ho.os, "link", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                ho.publish(path, dict(a=1))
        self.assertEqual(list(self.out.iterdir()), [])


class Reproduction(unittest.TestCase):
    """Dots finding 4: an interrupted reproduction is moved aside, never reused."""

    def test_interrupted_then_promoted(self):
        out = Path(tempfile.mkdtemp())

        def interrupted(stage):
            stage.mkdir()
            (stage/"m10-repeat.json").write_text("partial")
            raise KeyboardInterrupt

        def complete(stage):
            stage.mkdir()
            rep = dict(passed=True, hash_mismatches=[])
            (stage/"reproduction-report.json").write_text(json.dumps(rep))
            return rep

        with self.assertRaises(KeyboardInterrupt):
            ho.staged_reproduction(out, interrupted)
        self.assertFalse((out/"reproduction").exists())
        rep, moved = ho.staged_reproduction(out, complete)
        self.assertTrue(rep["passed"])
        self.assertEqual(len(moved), 1)
        self.assertTrue(moved[0]["was"].startswith("reproduction-staging-"))
        self.assertEqual((out/moved[0]["now"]/"m10-repeat.json").read_text(), "partial")
        self.assertTrue((out/"reproduction"/"reproduction-report.json").exists())
        again, moved = ho.staged_reproduction(out, interrupted)   # complete: never rerun
        self.assertEqual((again, moved), (rep, []))

    def test_report_required(self):
        out = Path(tempfile.mkdtemp())
        with self.assertRaisesRegex(ho.Refused, "without its report"):
            ho.staged_reproduction(out, lambda stage: stage.mkdir() or {})
        self.assertFalse((out/"reproduction").exists())


def two_candidates(kind, hit_score, miss_score, label):
    """One truth object; candidate 0 matches it, candidate 1 matches nothing."""
    return sc.Scene(kind=kind, scores=np.array([hit_score, miss_score]), axis_counts=[1, 1],
                    cand_truth_iou=np.array([[1.], [0.]]), cand_cand_iou=np.eye(2), n_truth=1,
                    label=label)


def offsetting():
    """R5 finds every nested object R4 misses and misses six objects elsewhere."""
    r4, r5 = [], []
    lost = 0
    for i, kind in enumerate(k for k in scenes.KINDS for _ in range(ho.PER_KIND)):
        nested = kind == "nested"
        r4.append(two_candidates(kind, .1 if nested else 10., 10. if nested else .1, f"{kind}:{i}"))
        lose = not nested and lost < 6 and i % 2 == 0
        lost += lose
        r5.append(two_candidates(kind, .1 if lose else 10., 10. if lose else .1, f"{kind}:{i}"))
    return r4, r5


class SubsetDiagnostics(unittest.TestCase):
    """Dots finding 2: per-subset diagnostic gains from the pooled selections and
    the same resamples, repeats averaged inside each draw."""

    def test_subset_gain_offset_by_complement(self):
        r4, r5 = offsetting()
        g = dg.group_gains(r4, [r5], 54, list(range(54)), me.SUBSETS)
        self.assertEqual(g["pooled"], (0., 0.))
        self.assertEqual(g["S1"], (6., 6.))
        self.assertEqual(g["S1_complement"], (-6., -6.))
        boot = dg.diagnostic_bootstrap(r4, [r5], 54, 200, 11, me.SUBSETS)["groups"]
        self.assertEqual((boot["S1"]["L"], boot["S1"]["U"]), (6., 6.))
        self.assertLess(boot["S1_complement"]["U"], 0)
        self.assertLessEqual(boot["pooled"]["L"], 0)
        self.assertGreaterEqual(boot["pooled"]["U"], 0)

    def test_repeats_averaged_inside_draw(self):
        r4, r5 = offsetting()
        g = dg.group_gains(r4, [r5, r4], 54, list(range(54)), me.SUBSETS)
        self.assertEqual(g["S1"], (3., 3.))

    def test_fraction_defined_only_above_zero(self):
        self.assertEqual(dg.fraction_of_observed((3., 3.), (6., 6.)), .5)
        self.assertIsNone(dg.fraction_of_observed((3., 3.), (0., 6.)))
        self.assertIsNone(dg.fraction_of_observed((0., 0.), (-6., -6.)))
        r4, r5 = offsetting()
        obs = dg.group_gains(r4, [r5], 54, list(range(54)), me.SUBSETS)
        rows = [obs]*5
        rep = ho.diagnostic_report(rows, obs, obs, 5, 1)["groups"]
        self.assertEqual(rep["S1"]["fraction_of_observed"], 1.)
        self.assertIsNone(rep["pooled"]["fraction_of_observed"])
        self.assertIn("[0, 0]", rep["pooled"]["fraction_note"])

    def test_pooled_matches_primary_bootstrap(self):
        rng = np.random.default_rng(2)
        r4 = [two_candidates(k, *rng.random(2), f"{k}:{i}") for i, k in
              enumerate(k for k in scenes.KINDS for _ in range(ho.PER_KIND))]
        xs = [[two_candidates(s.kind, *rng.random(2), s.label) for s in r4] for _ in range(3)]
        one = dg.diagnostic_bootstrap(r4, xs[:1], 30, 60, 5, me.SUBSETS)["groups"]["pooled"]
        ref = sc.bootstrap(r4, xs[0], 30, 60, 5)
        self.assertEqual((one["L"], one["U"]), (ref["L"], ref["U"]))
        avg = dg.diagnostic_bootstrap(r4, xs, 30, 60, 5)["groups"]["pooled"]
        ref = dg.averaged_bootstrap(r4, xs, 30, 60, 5)
        self.assertAlmostEqual(avg["L"], ref["L"])
        self.assertAlmostEqual(avg["U"], ref["U"])
        idx = ho.boot_indices([s.kind for s in r4], 60, 5)
        rows = [dg.group_gains(r4, xs[:1], 30, i) for i in idx]
        self.assertEqual(float(np.quantile([r["pooled"][0] for r in rows], .025)), one["L"])


class RungAccounting(unittest.TestCase):
    """Dots finding 3."""

    def test_duplicates_waste_a_slot_but_are_no_false_positive(self):
        s = sc.Scene(kind="knot", scores=np.array([2., 1.]), axis_counts=[1, 1],
                     cand_truth_iou=np.array([[1.], [.9]]), cand_cand_iou=np.ones((2, 2)), n_truth=1,
                     label="knot:0")
        sel = sc.select([s], 2)
        found = sc.bounds([s], sel)
        self.assertEqual((sel.spend, found), (2, (1, 1)))
        self.assertEqual(sel.spend - found[1], 1)                  # one wasted follow-up
        self.assertEqual(sc.bounds([ho._Counted(s, ho._post_dedup_fp)], sel), (0, 0))
        self.assertEqual(sc.bounds([ho._Counted(s, ho._kept)], sel), (1, 1))

    def test_false_positive_bounds_over_ties(self):
        s = sc.Scene(kind="knot", scores=np.array([1., 1.]), axis_counts=[1, 1],
                     cand_truth_iou=np.array([[1.], [0.]]), cand_cand_iou=np.eye(2), n_truth=1, label="k")
        sel = sc.select([s], 1)
        self.assertEqual(sc.bounds([ho._Counted(s, ho._post_dedup_fp)], sel), (0, 1))

    def test_unassessable_categories(self):
        recs = [dict(counts=dict(ineligible=2, ambiguous=1), r2=dict(counts=dict(ineligible=3)),
                     controls=dict(flow_counts=dict(indeterminate=4, ambiguous=5, selectable=6)))]*2
        self.assertTrue(ho.unassessable(recs, "R0")["ineligible"].startswith("inapplicable"))
        self.assertTrue(ho.unassessable(recs, "R1")["ambiguous"].startswith("inapplicable"))
        self.assertEqual(ho.unassessable(recs, "R2")["ineligible"], 6)
        self.assertEqual(ho.unassessable(recs, "R4")["ambiguous"], 2)
        self.assertIn("missing_velocity", ho.unassessable(recs, "R5"))
        flow = ho.unassessable(recs, "flow")
        self.assertEqual((flow["indeterminate"], flow["ambiguous"]), (8, 10))

    def test_followups_to_reach(self):
        r4, _ = offsetting()
        self.assertEqual(ho.followups_to_reach(r4, 0), 0)
        self.assertIsNone(ho.followups_to_reach(r4, 55))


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

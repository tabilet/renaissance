import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from experiments.m10 import scenes
from experiments.s4 import calibrate as cb
from experiments.s4 import methods as me
from experiments.s4 import scoring as sc

HOLDOUT = Path(__file__).resolve().parents[1]/"m10"/"holdout-seeds.json"


class Seeds(unittest.TestCase):
    def test_spaces_disjoint(self):
        spaces = {}
        for space in me.SEED_BASE:
            spaces[space] = {s for i in (0, 1, 999) for _, s in me.scene_seeds(space, i, 12)}
        names = list(spaces)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                self.assertFalse(spaces[a] & spaces[b], (a, b))
        archived = set(scenes.DEVELOPMENT_SEEDS.values())
        holdout = {s for v in json.loads(HOLDOUT.read_text()).values() for s in v}
        for space, seeds in spaces.items():
            self.assertFalse(seeds & archived, space)
            self.assertFalse(seeds & holdout, space)
            self.assertLess(max(seeds), min(holdout))

    def test_layout(self):
        got = me.scene_seeds("calibration", 3, 6)
        self.assertEqual(len(got), 54)
        self.assertEqual(got[0], ("nested", 200_030_000))
        self.assertEqual(got[-1], ("transient", 200_038_005))
        self.assertEqual(me.scene_seeds("calibration", 3, 12)[:6], got[:6])
        with self.assertRaises(ValueError):
            me.scene_seeds("tuning", 0, 1000)


class DevFit(unittest.TestCase):
    """A small fit on one tuning scene per kind: identity, invariance, budget."""

    @classmethod
    def setUpClass(cls):
        seeds = me.scene_seeds("tuning", 0, 1)
        cls.standard = me.fit_standard(me.collect_strengths(seeds))
        cls.records = [me.process(k, s, cls.standard) for k, s in seeds]
        cls.fit = me.fit(cls.records, cls.standard)

    def test_r2_exclusions_kept(self):
        for r in self.records:
            c = r["r2"]["counts"]
            self.assertEqual(c["eligible"], len(r["r2"]["axis_counts"]))
            self.assertGreaterEqual(c["ineligible"], 0)

    def test_identity(self):
        res = me.identity_check(self.records, self.fit, self.fit.budget(len(self.records)))
        self.assertTrue(res["passed"], res)

    def test_r5_disabled_is_r4(self):
        zero = dict.fromkeys(me.pl.VELOCITY_FEATURES, 0.)
        for r in self.records:
            a = me.score(r, self.fit, "R4")
            b, _ = me.score(r, self.fit, "R5", velocity_weights=zero)
            self.assertTrue(np.array_equal(a, b))

    def test_missing_velocity_is_neutral_and_flagged(self):
        r = next(r for r in self.records if len(r["features"]))
        bad = dict(r, velocity=np.full_like(r["velocity"], np.nan))
        s, flagged = me.score(bad, self.fit, "R5")
        self.assertTrue(flagged.all())
        self.assertTrue(np.array_equal(s, me.score(r, self.fit, "R4")))

    def test_fit_round_trip(self):
        again = me.Fit.from_json(self.fit.to_json())
        self.assertEqual(again.digest(), self.fit.digest())
        self.assertEqual(self.fit.budget(54), round(self.fit.mean_selections["R4"]*54))

    def test_rungs_rank_raw_scores(self):
        for rung in ("R2", "R4"):
            got = me.rung_scenes(self.records, self.fit, rung)
            for r, g in zip(self.records, got):
                self.assertTrue(np.array_equal(g.scores, me.score(r, self.fit, rung)))

    def test_prior_is_setting_zero(self):
        w = me._settings(me.pl.R4_FEATURES, me.PRIOR, 1)
        self.assertEqual(len(w), me.SETTINGS)
        self.assertEqual(w[0]["density"], 1.)
        self.assertEqual(w[0]["tide"], 0.)

    def test_invariance(self):
        self.assertEqual(me.r4_invariance("knot", me.scene_seeds("tuning", 0, 1)[6][1], self.standard),
                         dict(random=True, nan=True, inf=True))


class FirstEpochR2(unittest.TestCase):
    """Dots finding 4: R2 depends on the first epoch alone."""

    def test_later_frames_change_nothing(self):
        kind, seed = me.scene_seeds("tuning", 0, 1)[0]
        obs = me._observed(scenes.create_scene(kind, seed, 40))
        standard = me.fit_standard(me.collect_strengths([(kind, seed)]))
        before = me.pl.first_frame(obs, standard)
        rng = np.random.default_rng(7)
        frames = np.asarray(obs["density_frames"], dtype=float).copy()
        frames[1:] = rng.permutation(frames[1:].ravel()).reshape(frames[1:].shape) + 1.
        changed = dict(obs, density_frames=frames)
        for key in ("velocity_frames", "velocity"):
            if key in obs:
                changed[key] = rng.normal(size=np.shape(obs[key]))
        after = me.pl.first_frame(changed, standard)
        self.assertTrue(before)
        self.assertEqual([(c["key"], c["state"]) for c in before], [(c["key"], c["state"]) for c in after])
        for x, y in zip(before, after):
            self.assertEqual(x["features"], y["features"])
            self.assertTrue(np.array_equal(x["mask"], y["mask"]))


def toy_scene(scores, truth_iou, n_truth):
    n = len(scores)
    return sc.Scene(kind="k", scores=np.asarray(scores, float), axis_counts=[1]*n,
                    cand_truth_iou=np.asarray(truth_iou, float).reshape(n, n_truth),
                    cand_cand_iou=np.zeros((n, n)), n_truth=n_truth, label="k:1")


class RawRanking(unittest.TestCase):
    """Amendment 1 (Dots finding 2): unseen scores that share a percentile bin,
    or lie above the development maximum, stay apart under raw ranking."""

    def setUp(self):
        self.fit = me.Fit(standard={}, feature_mu=[], feature_sd=[], r2_mu=[], r2_sd=[], velocity_mu=[],
                          velocity_sd=[], weights={}, velocity_weights={}, q={},
                          dev_scores={"R4": [0., 1., 2.]}, mean_selections={"R4": 1.}, report={})

    def check(self, a, b):
        pa, pb = self.fit.percentile(np.array([a, b]), "R4")
        self.assertEqual(pa, pb)
        sel = sc.select([toy_scene([a], [[0.]], 1), toy_scene([b], [[0.]], 1)], 1)
        self.assertEqual(sum(map(len, sel.tied)), 0)
        self.assertEqual([list(f) for f in sel.fixed], [[], [0]])

    def test_same_bin(self):
        self.check(1.2, 1.5)

    def test_above_development_maximum(self):
        self.check(5., 6.)

    def test_exact_equality_still_ties(self):
        sel = sc.select([toy_scene([1.5], [[0.]], 1), toy_scene([1.5], [[0.]], 1)], 1)
        self.assertEqual(sum(map(len, sel.tied)), 2)


class Identities(unittest.TestCase):
    def test_guaranteed_and_possible(self):
        """One certain pick finds truth 0; two candidates tie for one slot, one
        finding truth 1 and the other truth 2."""
        s = toy_scene([3., 1., 1.], [[.9, 0, 0], [0, .9, 0], [0, 0, .9]], 3)
        rec = dict(kind="k", seed=1, truth_ids=[10, 11, 12])
        sel = sc.select([s], 2)
        self.assertEqual(sel.free, 1)
        g, p = me.identities([rec], [s], sel)
        self.assertEqual(g, {"k:1:10"})
        self.assertEqual(p, {"k:1:10", "k:1:11", "k:1:12"})

    def test_ties_across_scenes(self):
        """Two scenes tie for one slot: neither tied find is guaranteed."""
        a = toy_scene([1.], [[.9]], 1)
        b = toy_scene([1.], [[.9]], 1)
        recs = [dict(kind="k", seed=1, truth_ids=[0]), dict(kind="k", seed=2, truth_ids=[0])]
        g, p = me.identities(recs, [a, b], sc.select([a, b], 1))
        self.assertEqual(g, set())
        self.assertEqual(p, {"k:1:0", "k:2:0"})


def write_attempts(out, fit, cal, pre, draws=2000, sigma=.3, pre_draws=None):
    """Sigma file and one attempt of each kind, as the calibrate command lays them out.
    A row's own fields override the defaults (to construct bad rows)."""
    code = cb.code_digest()
    cb._dump(Path(out)/"sigma-54.json", dict(fit_digest=fit.digest(), code_digest=code, size=54,
                                             sigma=sigma))
    for kind, rows, draws in (("calibration", cal, draws), ("precision", pre, pre_draws or draws)):
        cfg = cb.attempt_config(kind, out, 54, draws, fit, code)
        d = cb.open_attempt(out, cfg)
        with open(d/"rows.jsonl", "w") as fh:
            for r in rows:
                fh.write(json.dumps(dict(dict(fit_digest=fit.digest(), sigma=cfg["sigma"],
                                              attempt=cb.attempt_id(cfg), draws=draws), **r)) + "\n")


class Summary(unittest.TestCase):
    def setup(self, cal, pre):
        out = tempfile.mkdtemp()
        fit = me.Fit(standard={}, feature_mu=[], feature_sd=[], r2_mu=[], r2_sd=[], velocity_mu=[],
                     velocity_sd=[], weights={}, velocity_weights={}, q={}, dev_scores={},
                     mean_selections={"R4": 1.}, report={})
        (Path(out)/"fit.json").write_text(fit.to_json())
        write_attempts(out, fit, cal, pre)
        return out

    def cal(self, n, **over):
        base = dict(two_sided=False, positive=False, harm=False, subset_claim=False,
                    changed_recovery=True, changed_selection=True)
        return [dict(base, index=i, **({k: v(i) for k, v in over.items()})) for i in range(n)]

    def pre(self, n, hw):
        sub = dict(half_width=1., N_S=6)
        return [dict(index=i, half_width=hw, n_truth=48, flagged_share=0., subsets=dict(S1=sub, S2=sub))
                for i in range(n)]

    def test_pass_and_size(self):
        res = cb.summarize(self.setup(self.cal(1000), self.pre(200, 4.)), 54)
        self.assertTrue(res["calibration"]["passed"])
        self.assertEqual(res["holdout_size"], 54)

    def test_incomplete_decides_nothing(self):
        res = cb.summarize(self.setup(self.cal(10), self.pre(200, 4.)), 54)
        self.assertFalse(res["calibration"]["passed"])
        self.assertTrue(res["holdout_size"].startswith("not decided"))

    def test_degenerate_null_fails(self):
        res = cb.summarize(self.setup(self.cal(1000, changed_recovery=lambda i: i % 10 == 0),
                                      self.pre(200, 4.)), 54)
        self.assertFalse(res["calibration"]["nondegenerate"])
        self.assertFalse(res["calibration"]["passed"])

    def test_rate_limit(self):
        res = cb.summarize(self.setup(self.cal(1000, two_sided=lambda i: i % 10 == 0),
                                      self.pre(200, 4.)), 54)
        self.assertFalse(res["calibration"]["passed"])

    def test_wide_intervals_go_to_108(self):
        res = cb.summarize(self.setup(self.cal(1000), self.pre(200, 6.)), 54)
        self.assertEqual(res["holdout_size"], "repeat calibration and precision at 108")

    def test_subset_target(self):
        self.assertEqual(sc.target(6), 3)


if __name__ == "__main__":
    unittest.main()

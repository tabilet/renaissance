import unittest

import numpy as np

from experiments.m10 import scenes
from experiments.s4 import pipeline as pl


def observed(kind):
    s = scenes.create_scene(kind, scenes.DEVELOPMENT_SEEDS[kind])
    return {k: v for k, v in s.items() if k not in ("truth", "pattern_velocity")}


def frozen_view(cands):
    """Everything R4 can see, as plain comparable values."""
    out = []
    for c in cands:
        row = dict(key=c["key"], state=c["state"], axis_count=c["axis_count"],
                   center=np.asarray(c["center"]).tolist(), mask=int(np.count_nonzero(c["mask"])),
                   features=None if c["features"] is None else dict(c["features"]),
                   first_frame=None if c["first_frame"] is None else dict(c["first_frame"]))
        out.append(row)
    return out


class R4ReadsNoVelocity(unittest.TestCase):
    """Plan §4.1: R4's candidates and features cannot depend on velocity."""

    @classmethod
    def setUpClass(cls):
        cls.scene = observed("nested")
        cls.base = frozen_view(pl.shared(cls.scene))

    def check(self, velocity):
        s = dict(self.scene, velocity=velocity)
        self.assertEqual(frozen_view(pl.shared(s)), self.base)

    def test_random_velocity(self):
        rng = np.random.default_rng(1)
        self.check(rng.normal(scale=5., size=np.shape(self.scene["velocity"])))

    def test_nonfinite_velocity(self):
        v = np.array(self.scene["velocity"], dtype=float)
        v[..., 0] = np.nan
        v[..., 1] = np.inf
        v[..., 2] = -np.inf
        self.check(v)

    def test_velocity_absent(self):
        s = {k: v for k, v in self.scene.items() if k != "velocity"}
        self.assertEqual(frozen_view(pl.shared(s)), self.base)

    def test_has_eligible_candidates(self):
        self.assertTrue(any(c["state"] == "eligible" for c in self.base))
        for c in self.base:
            if c["state"] == "eligible":
                self.assertEqual(set(c["features"]), set(pl.R4_FEATURES))
                self.assertTrue(set(pl.SHAPE_ONLY) <= set(c["first_frame"]))


class VelocityBlock(unittest.TestCase):
    def test_keys_and_missing(self):
        s = observed("nested")
        frozen = pl.shared(s)
        block = pl.velocity_block(s, frozen)
        eligible = {c["key"] for c in frozen if c["state"] == "eligible"}
        self.assertEqual(set(block), eligible)
        for feats in block.values():
            self.assertEqual(set(feats), set(pl.VELOCITY_FEATURES))
        # Non-finite velocity everywhere: every feature is missing, none is removed.
        bad = dict(s, velocity=np.full(np.shape(s["velocity"]), np.nan))
        block = pl.velocity_block(bad, frozen)
        self.assertEqual(set(block), eligible)
        for feats in block.values():
            self.assertTrue(all(v is None for v in feats.values()))

    def test_collect_hook(self):
        s = observed("filament")
        got = {}
        a = frozen_view(pl.shared(s, collect=got))
        self.assertEqual(frozen_view(pl.shared(s)), a)
        self.assertTrue(got)
        self.assertTrue(all(k in {str(x) for x in pl.PipelineConfig().scales} for k in got))


if __name__ == "__main__":
    unittest.main()

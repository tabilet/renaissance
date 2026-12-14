import os
import types
import unittest
from unittest import mock

import numpy as np

from experiments.m10 import detect as archived
from experiments.m10 import scenes
from experiments.s4 import flow
from experiments.s4.archive import compare

SLOW = os.environ.get("S4_SLOW") == "1"


def wide_scene(kind, pad=12, n=40):
    """The development scene evaluated on a grid padded by `pad` cells per side.

    Same analytic fields and spacing; every structure lies far from the grid
    edge, so edge handling cannot matter (the interior control of plan §3).
    """
    dx = 2./(n - 1)
    proxy = types.SimpleNamespace(**{k: getattr(np, k) for k in dir(np) if not k.startswith("__")})
    proxy.linspace = lambda a, b, num: np.linspace(a - pad*dx, b + pad*dx, num + 2*pad)
    with mock.patch.object(scenes, "np", proxy):
        s = scenes.create_scene(kind, scenes.DEVELOPMENT_SEEDS[kind], n)
    return {k: v for k, v in s.items() if k not in ("truth", "pattern_velocity")}


def observed(kind):
    s = scenes.create_scene(kind, scenes.DEVELOPMENT_SEEDS[kind])
    return {k: v for k, v in s.items() if k not in ("truth", "pattern_velocity")}


def summary(objs):
    return [dict(axis_count=o["axis_count"], center=o["center"].tolist(),
                 halfwidths=o["halfwidths"].tolist(), eig=o["eigenvalues"].tolist(),
                 frame=o["tracked_frame_velocity"].tolist(), parent=o["parent_id"])
            for o in sorted(objs, key=lambda o: (o["axis_count"], *o["center"]))]


class InteriorControl(unittest.TestCase):
    def check(self, kind):
        scene = wide_scene(kind)
        old = archived.detect(scene)
        new = flow.detect(scene)
        self.assertTrue(all(o["state"] == "pass" for o in new))
        a, b = summary(old), summary(new)
        # Parent IDs are positional in each output; compare the linked axis pattern.
        ids_old = {o["id"]: o["axis_count"] for o in old}
        ids_new = {o["id"]: o["axis_count"] for o in new}
        for x, d in ((a, ids_old), (b, ids_new)):
            for row in x:
                row["parent"] = None if row["parent"] is None else d[row["parent"]]
        diffs, _ = compare(a, b)
        self.assertEqual(diffs, [], kind)

    def test_nested(self):
        self.check("nested")

    @unittest.skipUnless(SLOW, "S4_SLOW=1 runs every kind")
    def test_every_kind(self):
        for kind in scenes.KINDS:
            self.check(kind)


class ExteriorInvariance(unittest.TestCase):
    def test_masked_exterior(self):
        scene = observed("nested")
        p = scene["positions"]
        x, y, z = np.meshgrid(p, p, p, indexing="ij")
        valid = (np.abs(x) < .9) & (np.abs(y) < .8) & (np.abs(z) < .95)
        scene["valid_mask"] = valid
        base = flow.detect(scene)
        self.assertTrue(base)
        rng = np.random.default_rng(2)
        for fill in ("random", np.nan, np.inf, -np.inf):
            s = dict(scene)
            d = np.array(scene["density_frames"], dtype=float)
            v = np.array(scene["velocity"], dtype=float)
            out = np.broadcast_to(~valid, d.shape)
            if fill == "random":
                d[out] = rng.uniform(.01, 50, out.sum())
                v[out] = rng.normal(0, 30, (out.sum(), 3))
            else:
                d[out] = fill
                v[out] = fill
            s["density_frames"], s["density"], s["velocity"] = d, d[0], v
            got = flow.detect(s)
            self.assertEqual(len(got), len(base))
            for a, b in zip(base, got):
                for key in ("axis_count", "state", "parent_id", "parent_state"):
                    self.assertEqual(a[key], b[key])
                for key in ("center", "halfwidths", "face_flux_tracked"):
                    self.assertTrue(np.array_equal(a[key], b[key], equal_nan=True))


class ClippedFaces(unittest.TestCase):
    def test_sheet_with_cut_support_is_unassessable(self):
        scene = observed("sheet_only")
        (sheet,) = flow.detect(scene)
        self.assertEqual(sheet["state"], "pass")
        p = scene["positions"]
        # Cut the support through the sheet's in-plane extent along its longest axis.
        axis = sheet["axes"][:, 2]
        grid = np.stack(np.meshgrid(p, p, p, indexing="ij"), -1)
        reach = (grid - sheet["center"])@axis
        scene["valid_mask"] = reach < .8*sheet["halfwidths"][2]
        got = flow.detect(scene)
        self.assertEqual([(o["axis_count"], o["state"]) for o in got], [(1, "indeterminate")])
        self.assertFalse(flow.selectable(got[0]))


if __name__ == "__main__":
    unittest.main()

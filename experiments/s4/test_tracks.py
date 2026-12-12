import itertools
import random
import unittest
from unittest import mock

import numpy as np

from experiments.m10 import detect as archived
from experiments.s4 import tracks as tk

I3 = np.eye(3)
HW = np.array([.05, .05, .05])  # allowable shift = max(3 dx, 0.4|hw|) = 0.15 at dx 0.05


def det(x, y=0., z=0., count=3, hw=HW, axes=I3):
    return dict(center=np.array([x, y, z], float), halfwidths=np.array(hw, float),
                axes=np.array(axes, float), axis_count=count, scale=.075)


def chains(result):
    return sorted((tuple(t["members"]), t["state"]) for t in result.tracks)


class GreedyMiss(unittest.TestCase):
    def setUp(self):
        self.by_epoch = [[det(0.), det(.12)], [det(.04), det(-.14)]]

    def test_archive_finds_one_revision_two(self):
        self.assertEqual(len(archived._tracks(self.by_epoch, archived.Config(), .05)), 1)
        res = tk.assign(self.by_epoch, .05)
        complete = [t for t in res.tracks if t["persistence"] == 2]
        self.assertEqual(len(complete), 2)
        self.assertTrue(all(t["state"] == "resolved" for t in res.tracks))


class TiedAssignment(unittest.TestCase):
    def setUp(self):
        self.by_epoch = [[det(-.05), det(.05)], [det(0., .05), det(0., -.05)]]

    def test_tie_is_ambiguous_under_every_permutation(self):
        base = None
        for a in itertools.permutations(self.by_epoch[0]):
            for b in itertools.permutations(self.by_epoch[1]):
                res = tk.assign([list(a), list(b)], .05)
                self.assertTrue(all(t["state"] == "ambiguous" for t in res.tracks))
                got = chains(res)
                base = base or got
                self.assertEqual(got, base)

    def test_near_tie_within_tolerance(self):
        by = [[det(-.05), det(.05)], [det(0., .05), det(1e-12, -.05)]]
        self.assertTrue(all(t["state"] == "ambiguous" for t in tk.assign(by, .05).tracks))
        by = [[det(-.05), det(.05)], [det(0., .05), det(.01, -.05)]]
        self.assertTrue(all(t["state"] == "resolved" for t in tk.assign(by, .05).tracks))


class Objectives(unittest.TestCase):
    def test_complete_before_partial_before_cost(self):
        # A can link to x (cheap) or y; only A->y->z is complete.
        by = [[det(0.)], [det(.01), det(.1)], [det(.2)]]
        res = tk.assign(by, .05)
        (t,) = res.tracks
        self.assertEqual(t["persistence"], 3)
        self.assertAlmostEqual(t["members"][1][2], .1)

    def test_axis_count_and_orientation_gate_links(self):
        rot = np.array([[0, 1, 0], [1, 0, 0], [0, 0, 1.]])
        by = [[det(0., count=1)], [det(.01, count=2), det(.01, count=1, axes=rot)]]
        res = tk.assign(by, .05)
        self.assertEqual(res.tracks[0]["persistence"], 1)


class OrderInvariance(unittest.TestCase):
    def test_random_scenes(self):
        rng = np.random.default_rng(5)
        for trial in range(20):
            by = [[det(*rng.uniform(-.3, .3, 3), count=int(rng.integers(1, 3)))
                   for _ in range(int(rng.integers(2, 6)))] for _ in range(3)]
            base = chains(tk.assign(by, .05))
            r = random.Random(trial)
            for _ in range(4):
                shuffled = [r.sample(e, len(e)) for e in by]
                self.assertEqual(chains(tk.assign(shuffled, .05)), base)


def box_points(center, hw, n=5):
    g = [np.linspace(c - h, c + h, n) for c, h in zip(center, hw)]
    return np.stack(np.meshgrid(*g, indexing="ij"), -1).reshape(-1, 3)


def track(count, centers, hw, axes=I3):
    return dict(axis_count=count, members=[
        dict(center=np.array(c, float), halfwidths=np.array(hw, float), axes=np.array(axes, float),
             points=box_points(np.array(c, float), hw)) for c in centers])


class ParentLinks(unittest.TestCase):
    def test_departing_child(self):
        # Sheet (count 1, normal x) stays put; a filament leaves along x.
        sheet = track(1, [(0, 0, 0)]*3, (.1, .5, .5))
        child_centers = [(0, 0, 0), (.25, 0, 0), (.6, 0, 0)]
        filament = track(2, child_centers, (.05, .05, .3))
        res = tk.parent_links({"s": sheet, "f": filament}, extra=lambda *a: tk.PASS)
        self.assertEqual(res["f"]["state"], "none")
        # The archive checks the first epoch only, so it links.
        xyz = np.stack(np.meshgrid(*[np.linspace(-1, 1, 41)]*3, indexing="ij"), -1)
        def cand(i, count, c, hw):
            c, hw = np.array(c, float), np.array(hw, float)
            return dict(id=i, axis_count=count, center=c, axes=I3, halfwidths=hw,
                        mask=np.all(np.abs(xyz - c) <= hw, axis=-1))
        cands = [cand(0, 1, (0, 0, 0), (.1, .5, .5)), cand(1, 2, child_centers[0], (.05, .05, .3))]
        with mock.patch.object(archived, "_parent_flux", return_value=("faces", "bounds")):
            archived._attach_parent(cands, {0: None, 1: None}, xyz, None, .05, None, None, None,
                                    archived.Config())
        self.assertEqual(cands[1]["parent_id"], 0)

    def test_staying_child_links(self):
        sheet = track(1, [(0, 0, 0)]*3, (.1, .5, .5))
        filament = track(2, [(0, 0, 0), (.02, 0, 0), (.04, 0, 0)], (.05, .05, .3))
        res = tk.parent_links({"s": sheet, "f": filament})
        self.assertEqual(res["f"]["state"], "linked")
        self.assertEqual(res["f"]["parent"], "s")

    def test_missing_epoch_is_indeterminate(self):
        """Dots finding 6: an all-epoch claim needs both tracks at every epoch."""
        sheet = track(1, [(0, 0, 0)]*3, (.1, .5, .5))
        sheet["members"][2] = None
        filament = track(2, [(0, 0, 0), (.02, 0, 0), (.04, 0, 0)], (.05, .05, .3))
        res = tk.parent_links({"s": sheet, "f": filament})
        self.assertEqual(res["f"]["state"], "indeterminate")
        # A present epoch that fails still decides the link.
        filament = track(2, [(.6, 0, 0)]*3, (.05, .05, .3))
        filament["members"][1] = None
        res = tk.parent_links({"s": sheet, "f": filament})
        self.assertEqual(res["f"]["state"], "none")

    def test_boundary_factor_disagreement_is_indeterminate(self):
        # Centre offset passes at factor 1.15 and 1.0 but not 0.85.
        sheet = track(1, [(0, 0, 0)]*3, (.1, .5, .5))
        filament = track(2, [(.21, 0, 0)]*3, (.05, .05, .3))
        res = tk.parent_links({"s": sheet, "f": filament})
        self.assertEqual(res["f"]["state"], "indeterminate")

    def test_extra_check_indeterminate_propagates(self):
        sheet = track(1, [(0, 0, 0)]*3, (.1, .5, .5))
        filament = track(2, [(0, 0, 0)]*3, (.05, .05, .3))
        res = tk.parent_links({"s": sheet, "f": filament}, extra=lambda *a: tk.INDETERMINATE)
        self.assertEqual(res["f"]["state"], "indeterminate")

    def test_tied_parents_are_ambiguous(self):
        a = track(1, [(0, 0, 0)]*3, (.1, .5, .5))
        b = track(1, [(0, 0, 0)]*3, (.1, .5, .5))
        b["members"] = [dict(m, center=m["center"] + 1e-13) for m in b["members"]]
        filament = track(2, [(0, 0, 0)]*3, (.05, .05, .3))
        res = tk.parent_links({"a": a, "b": b, "f": filament})
        self.assertEqual(res["f"]["state"], "ambiguous")

    def test_order_invariance(self):
        sheet = track(1, [(0, 0, 0)]*3, (.1, .5, .5))
        f1 = track(2, [(0, 0, 0)]*3, (.05, .05, .3))
        f2 = track(2, [(0, .2, 0)]*3, (.05, .05, .3))
        items = [("s", sheet), ("f1", f1), ("f2", f2)]
        base = tk.parent_links(dict(items))
        for perm in itertools.permutations(items):
            self.assertEqual(tk.parent_links(dict(perm)), base)


if __name__ == "__main__":
    unittest.main()

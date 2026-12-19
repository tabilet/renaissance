import copy
import random
import unittest

import numpy as np

from experiments.stg04_3d.t1 import tracer_leaf as tl

TH = 0.5


def two_level(rank_child=0, rank_sib=0):
    """Root grid [0,8)^3 of unit cells holding a child [2,4)^3 at half width, and a
    level-1 sibling [4,6)^3; both children on chosen ranks."""
    root = tl.Grid(0, (0.0, 0.0, 0.0), 1.0, np.zeros((8, 8, 8)))
    child = tl.link(root, tl.Grid(1, (2.0, 2.0, 2.0), 0.5, np.zeros((4, 4, 4)), rank_child))
    sib = tl.link(root, tl.Grid(1, (4.0, 2.0, 2.0), 0.5, np.zeros((4, 4, 4)), rank_sib))
    return root, child, sib, {0: [root], 1: [child, sib]}


class TracerLeaf(unittest.TestCase):
    def test_covered_parent_cell_never_decides(self):
        root, child, sib, levels = two_level()
        root.phi[2, 2, 2] = 1.0          # stale covered value says affected
        t = [(2.1, 2.1, 2.1), False]
        root.tracers.append(t)
        tl.decide_at_leaves(levels, 0, TH)
        self.assertFalse(t[1])           # the leaf (child) says not
        child.phi[0, 0, 0] = 1.0
        tl.decide_at_leaves(levels, 0, TH)
        self.assertTrue(t[1])

    def test_ghost_zone_never_decides(self):
        # a tracer pushed out of the child's active region is decided on the sibling
        # that holds it, whatever the child's edge cell (its ghost source) says
        root, child, sib, levels = two_level()
        child.phi[3, :, :] = 1.0
        t = [(4.05, 2.1, 2.1), False]
        child.tracers.append(t)
        tl.decide_at_leaves(levels, 1, TH)
        self.assertFalse(t[1])
        sib.phi[0, 0, 0] = 1.0
        tl.decide_at_leaves(levels, 1, TH)
        self.assertTrue(t[1])

    def test_moved_to_another_rank_is_queried(self):
        root, child, sib, levels = two_level(rank_child=0, rank_sib=1)
        sib.phi[0, 0, 0] = 1.0
        t = [(4.05, 2.1, 2.1), False]
        child.tracers.append(t)
        self.assertEqual(tl.decide_at_leaves(levels, 1, TH, n_ranks=2), 1)
        self.assertTrue(t[1])

    def test_leaf_coarser_than_rebuild_level_waits(self):
        root, child, sib, levels = two_level()
        root.phi[:] = 1.0
        t = [(7.5, 7.5, 7.5), False]      # left both level-1 grids; root is its leaf
        child.tracers.append(t)
        tl.decide_at_leaves(levels, 1, TH)
        self.assertFalse(t[1])            # level 1's rebuild does not touch the root
        tl.decide_at_leaves(levels, 0, TH)
        self.assertTrue(t[1])             # the level-0 rebuild decides it

    def test_unresolved_root_lookup_is_an_error(self):
        root, child, sib, levels = two_level()
        root.tracers.append([(9.5, 1.0, 1.0), False])   # unwrapped and no domain given
        with self.assertRaises(tl.UnresolvedTracer):
            tl.decide_at_leaves(levels, 0, TH)

    def seam(self, marked, rank_child=0):
        """Dots' fifth review: a tracer on the root grid pushed past x = 8 to x = 8 + e, whose
        wrapped destination x = e lies in a fine child [0,2)^3 that this level-0 rebuild
        derefines, under a clean parent cell; the push leaves the position unwrapped."""
        root = tl.Grid(0, (0.0, 0.0, 0.0), 1.0, np.zeros((8, 8, 8)))
        old = tl.link(root, tl.Grid(1, (0.0, 0.0, 0.0), 0.5, np.zeros((4, 4, 4)), rank_child))
        old.phi[0, 1, 1] = 1.0 if marked else 0.0
        t = [(8.1, 0.6, 0.6), False]
        root.tracers.append(t)
        levels = {0: [root], 1: [old]}
        queries = tl.decide_at_leaves(levels, 0, TH, n_ranks=2 if rank_child else None,
                                      domain=((0.0,) * 3, (8.0,) * 3))
        self.assertEqual(t[0], (8.1, 0.6, 0.6))          # the stored position is unchanged
        return t[1], queries

    def test_periodic_seam_marked_and_clean_destinations(self):
        self.assertEqual(self.seam(marked=True), (True, 0))
        self.assertEqual(self.seam(marked=False), (False, 0))
        # the old leaf on another rank: decided there, by one query
        self.assertEqual(self.seam(marked=True, rank_child=1), (True, 1))
        self.assertEqual(self.seam(marked=False, rank_child=1), (False, 1))
        # without the wrap the old leaf is missed, which is the case Dots found
        root = tl.Grid(0, (0.0,) * 3, 1.0, np.zeros((8, 8, 8)))
        self.assertIsNone(tl.leaf(root, 0, (8.1, 0.6, 0.6), {0: [root]}))

    def test_right_face_maps_to_left(self):
        d = ((0.0,) * 3, (8.0,) * 3)
        self.assertEqual(tl.wrap((8.0, -0.5, 3.0), d), (0.0, 7.5, 3.0))

    def test_decisions_do_not_depend_on_rank_layout(self):
        rng = random.Random(7)
        for trial in range(40):
            root, child, sib, levels = two_level()
            grand = tl.link(child, tl.Grid(2, (2.5, 2.5, 2.5), 0.25, np.zeros((4, 4, 4))))
            # a fine grid on the seam's far side, reached only through the wrap
            edge = tl.link(root, tl.Grid(1, (0.0, 0.0, 0.0), 0.5, np.zeros((4, 4, 4))))
            levels[1].append(edge)
            levels[2] = [grand]
            grids = [root, child, sib, grand, edge]
            dom = ((0.0,) * 3, (8.0,) * 3)
            nprng = np.random.default_rng(trial)
            for g in grids:
                g.phi = nprng.random(g.phi.shape)
                for _ in range(6):
                    # pushed positions may leave the own grid, by up to a root cell
                    lo, hi = g.left, g.right()
                    g.tracers.append([tuple(rng.uniform(l - 1.0, h + 1.0) for l, h in zip(lo, hi)),
                                      False])
            serial = copy.deepcopy(levels)
            tl.decide_at_leaves(serial, 0, TH, domain=dom)
            for g in grids:
                g.rank = rng.randrange(3)
            tl.decide_at_leaves(levels, 0, TH, n_ranks=3, domain=dom)
            flags = lambda lv: [t[1] for lev in sorted(lv) for g in lv[lev] for t in g.tracers]
            self.assertEqual(flags(serial), flags(levels))
            # and each flag is the finest holding grid's own cell
            for g in grids:
                for raw, flag in g.tracers:
                    pos = tl.wrap(raw, dom)
                    holders = [h for h in grids if h.holds(pos)]
                    if holders:
                        finest = max(holders, key=lambda h: h.level)
                        self.assertEqual(flag, finest.affected_at(pos, TH))
                    else:
                        self.assertFalse(flag)


if __name__ == "__main__":
    unittest.main()

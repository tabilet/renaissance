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

    def test_decisions_do_not_depend_on_rank_layout(self):
        rng = random.Random(7)
        for trial in range(40):
            root, child, sib, levels = two_level()
            grand = tl.link(child, tl.Grid(2, (2.5, 2.5, 2.5), 0.25, np.zeros((4, 4, 4))))
            levels[2] = [grand]
            grids = [root, child, sib, grand]
            nprng = np.random.default_rng(trial)
            for g in grids:
                g.phi = nprng.random(g.phi.shape)
                for _ in range(6):
                    # pushed positions may leave the own grid, by up to a root cell
                    lo, hi = g.left, g.right()
                    g.tracers.append([tuple(rng.uniform(l - 1.0, h + 1.0) for l, h in zip(lo, hi)),
                                      False])
            serial = copy.deepcopy(levels)
            tl.decide_at_leaves(serial, 0, TH)
            for g in grids:
                g.rank = rng.randrange(3)
            tl.decide_at_leaves(levels, 0, TH, n_ranks=3)
            flags = lambda lv: [t[1] for lev in sorted(lv) for g in lv[lev] for t in g.tracers]
            self.assertEqual(flags(serial), flags(levels))
            # and each flag is the finest holding grid's own cell
            for g in grids:
                for pos, flag in g.tracers:
                    holders = [h for h in grids if h.holds(pos)]
                    if holders:
                        finest = max(holders, key=lambda h: h.level)
                        self.assertEqual(flag, finest.affected_at(pos, TH))
                    else:
                        self.assertFalse(flag)


if __name__ == "__main__":
    unittest.main()

"""A model of the patch's tracer rule (FloorHistoryLeaves.C), for synthetic tests.

Dots 0e0ce31 blocker 1: a moved tracer is decided on the synchronized leaf that holds it
after the push, which may be another grid on another rank, and never from a covered parent
cell or an interpolated ghost zone. The model mirrors the C code: climb from the tracer's
own grid to the first ancestor (not above the rebuild level) whose active region holds it,
else search the grids at that level, then descend through children. A tracer with no such
grid is left for the coarser rebuild. Decisions for leaves owned by another rank go out as
queries and the answers come back; the result must not depend on how grids sit on ranks.
"""
from dataclasses import dataclass, field

import numpy as np


@dataclass(eq=False)
class Grid:
    level: int
    left: tuple            # active-region left edge
    width: float           # cell width
    phi: np.ndarray        # phi/rho per active cell (the patch's FloorColour / Density)
    rank: int = 0
    parent: "Grid" = None
    children: list = field(default_factory=list)
    tracers: list = field(default_factory=list)   # [position tuple, flag]

    def right(self):
        return tuple(l + n * self.width for l, n in zip(self.left, self.phi.shape))

    def holds(self, pos):
        # PointInGrid: the active region, left edge in, right edge out
        return all(l <= x < r for l, x, r in zip(self.left, pos, self.right()))

    def affected_at(self, pos, threshold):
        if not self.holds(pos):
            return None
        idx = tuple(min(int((x - l) / self.width), n - 1)
                    for x, l, n in zip(pos, self.left, self.phi.shape))
        return bool(self.phi[idx] >= threshold)


def link(parent, child):
    child.parent = parent
    parent.children.append(child)
    return child


def leaf(own, root_level, pos, levels):
    h = own
    while h is not None and not h.holds(pos):
        if h.level == root_level:
            h = None
            break
        h = h.parent
    if h is None:
        h = next((g for g in levels.get(root_level, []) if g.holds(pos)), None)
        if h is None:
            return None
    moved = True
    while moved:
        moved = False
        for c in h.children:
            if c.holds(pos):
                h, moved = c, True
                break
    return h


def decide_at_leaves(levels, root_level, threshold, n_ranks=None):
    """Set the sticky flag on tracers of grids at levels >= root_level. With n_ranks, each
    rank decides its own grids' tracers and queries the owners of remote leaves, as the
    MPI_Alltoallv exchange does; returns the number of queries sent."""
    grids = [g for lev in sorted(levels) if lev >= root_level for g in levels[lev]]
    ranks = range(n_ranks) if n_ranks else [None]
    queries = {}
    for me in ranks:
        for g in grids:
            if me is not None and g.rank != me:
                continue
            for t in g.tracers:
                lf = leaf(g, root_level, t[0], levels)
                if lf is None:
                    continue
                if me is None or lf.rank == me:
                    if lf.affected_at(t[0], threshold):
                        t[1] = True
                else:
                    queries.setdefault(lf.rank, []).append((lf, t))
    # each owner answers from its own leaf only
    for owner, qs in queries.items():
        for lf, t in qs:
            assert lf.rank == owner
            if lf.affected_at(t[0], threshold):
                t[1] = True
    return sum(len(q) for q in queries.values())

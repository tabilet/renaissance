"""The reference's own AMR hierarchy (Paper II collection specification at e6313cc, test 1; Dots'
review of 5a58605, item 3), written apart from the reducer's leaves.

Top-down: each refined cell's parent is the cell one width-doubling coarser whose cube holds the
child's centre, found by comparing cube bounds; a cell with children is covered, a cell with
none is an active leaf. A point is located by starting at its root cell and descending into
the child whose cube holds it until a cell has no children. Two active leaves are face
neighbours when, along one axis, their periodic centre separation is exactly half the sum of
their widths and, along both others, strictly less: a shared face of positive area, never an
edge or a corner. Regions are grown breadth-first over that relation."""
from collections import deque

import numpy as np


def _nearest(d, box):
    return d - box * np.floor(d / box + 0.5)


class Hierarchy:
    def __init__(self, gas, box, shape):
        self.box = float(box)
        self.shape = tuple(int(x) for x in shape)
        self.n_root = int(np.prod(shape))
        self.pos = np.asarray(gas["pos"], float)
        self.w = np.asarray(gas["width"], float)
        self.w0 = self.box / self.shape[0]
        self.period = np.array(self.shape, float) * self.w0    # periodic length per axis
        tol = 1e-9 * self.w0
        # the root grid, complete and in C order, checked here on its own
        lattice = (np.indices(self.shape).reshape(3, -1).T + 0.5) * self.w0
        if len(self.w) < self.n_root or not np.allclose(self.w[:self.n_root], self.w0, rtol=0, atol=tol) \
                or not np.allclose(self.pos[:self.n_root], lattice, rtol=0, atol=tol):
            raise ValueError("the root grid is incomplete or not in C order")
        children = {i: [] for i in range(len(self.w))}
        for c in range(self.n_root, len(self.w)):
            cand = np.flatnonzero(np.abs(self.w - 2 * self.w[c]) <= tol)
            inside = cand[np.all(np.abs(self.pos[cand] - self.pos[c]) < self.w[cand, None] / 2, axis=1)]
            if len(inside) != 1:
                raise ValueError(f"cell {c} has {len(inside)} parents")
            children[int(inside[0])].append(c)
        for p, ch in children.items():
            if not ch:
                continue
            if len(ch) != 8:
                raise ValueError(f"cell {p} is refined into {len(ch)} children, not 8")
            # eight distinct octants, each exactly the child's cube: no duplicate, no hole
            off = self.pos[ch] - self.pos[p]
            if not np.allclose(np.abs(off), self.w[p] / 4, rtol=0, atol=tol) \
                    or len({tuple(np.sign(o).astype(int)) for o in off}) != 8:
                raise ValueError(f"cell {p}'s children are not its eight octants")
        self.children = children
        self.leaf = np.array([not children[i] for i in range(len(self.w))])

    def find(self, point):
        """The active leaf whose cube holds the point, by descent from the root; a point on a
        face goes to the upper cell (half-open cubes [lo, hi), compared exactly)."""
        p = np.mod(np.asarray(point, float), self.period)
        n0, n1, n2 = self.shape
        ijk = np.minimum(np.floor(p / self.w0).astype(int), np.array(self.shape) - 1)
        cell = int((ijk[0] * n1 + ijk[1]) * n2 + ijk[2])
        while self.children[cell]:
            nxt = None
            for ch in self.children[cell]:
                lo = self.pos[ch] - self.w[ch] / 2
                if np.all((p >= lo) & (p < lo + self.w[ch])):
                    nxt = ch
                    break
            if nxt is None:
                raise ValueError("a point falls between a cell's children")
            cell = nxt
        return cell

    def neighbours(self, a, b):
        d = np.abs(_nearest(self.pos[b] - self.pos[a], self.period))
        half = (self.w[a] + self.w[b]) / 2
        tol = 1e-9 * self.w0
        touch = np.abs(d - half) <= tol
        overlap = d < half - tol
        return int(touch.sum()) == 1 and int(overlap.sum()) == 2

    def regions(self, mask):
        """Breadth-first regions of the masked leaves: labels over all cells and their count,
        numbered in order of each region's smallest cell index."""
        cells = [int(c) for c in np.flatnonzero(np.asarray(mask, bool) & self.leaf)]
        lab = np.zeros(len(self.w), int)
        nxt = 0
        for s in cells:
            if lab[s]:
                continue
            nxt += 1
            lab[s] = nxt
            q = deque([s])
            while q:
                a = q.popleft()
                for b in cells:
                    if not lab[b] and self.neighbours(a, b):
                        lab[b] = nxt
                        q.append(b)
        return lab, nxt

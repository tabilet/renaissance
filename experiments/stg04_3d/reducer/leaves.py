"""The reducer's active AMR leaves (Paper II collection specification at e6313cc, test 1; Dots'
review of 5a58605, item 3).

A dump holds every cell of every grid, covered parents included, as native Enzo dumps do: the
root grid first (Snapshot.grid_shape, C order), then refined cells, each a factor-of-two child
of a coarser cell. A cell is an active leaf when no finer cell covers it; masks, component
membership, tracer states, gas sums and gravity inputs use active leaves only, so no volume is
counted twice.

The reducer works bottom-up: each cell's refinement depth comes from its width, its integer
locator (depth, i, j, k) from its position, and a refined cell marks its parent covered. A point
is found by trying each depth from the finest down. Components are face-connected: two active
leaves join when they share a face of positive area, across levels and across the periodic box
faces; touching along an edge or at a corner does not join. Each leaf looks across each of its
six faces at the face centre: a neighbour that is as coarse or coarser is found there, and a
finer neighbour finds this leaf from its own side, so every positive-area contact is seen.
(The reference does this its own way, top-down from the root.)"""
import numpy as np


class Leaves:
    def __init__(self, gas, box, shape):
        self.box = float(box)
        self.shape = np.asarray(shape, int)
        self.n_root = int(np.prod(self.shape))
        w0 = self.box / self.shape[0]
        self.extent = self.shape * w0          # the periodic length along each axis
        width = np.asarray(gas["width"], float)
        pos = np.asarray(gas["pos"], float)
        ratio = w0 / width
        depth = np.rint(np.log2(ratio)).astype(int)
        if not np.allclose(2.0 ** depth, ratio, rtol=1e-9) or (depth < 0).any():
            raise ValueError("a cell's width is not the root width over a power of two")
        if (depth[:self.n_root] != 0).any() or (depth[self.n_root:] == 0).any():
            raise ValueError("the root grid's cells must come first, refined cells after")
        self.depth = depth
        n_at = self.shape[None, :] * (2 ** depth)[:, None]
        ijk = np.rint(pos / width[:, None] - 0.5).astype(np.int64)
        if not np.allclose((ijk + 0.5) * width[:, None], pos, rtol=0, atol=1e-9 * w0) \
                or ((ijk < 0) | (ijk >= n_at)).any():
            raise ValueError("a cell is not centred on its level's lattice inside the box")
        self.ijk = ijk
        self.where = {}
        for i, (d, (a, b, c)) in enumerate(zip(depth.tolist(), ijk.tolist())):
            key = (d, a, b, c)
            if key in self.where:
                raise ValueError(f"two cells at locator {key}")
            self.where[key] = i
        covered = np.zeros(len(width), bool)
        n_children = np.zeros(len(width), int)
        for i in np.flatnonzero(depth > 0):
            d = int(depth[i])
            parent = (d - 1, *(int(x) // 2 for x in ijk[i]))
            p = self.where.get(parent)
            if p is None:
                raise ValueError(f"refined cell {i} has no parent cell")
            covered[p] = True
            n_children[p] += 1
        if (n_children[covered] != 8).any():
            raise ValueError("a refined cell does not have all eight children")
        # the root grid complete and in C order (the adapter's cell indices assume it)
        root_ijk = ijk[:self.n_root]
        if not np.array_equal(root_ijk, np.indices(tuple(self.shape)).reshape(3, -1).T):
            raise ValueError("the root grid is incomplete or not in C order")
        self.active = ~covered
        self.max_depth = int(depth.max()) if len(depth) else 0
        self.w0 = w0

    def locator(self, i):
        """A stable leaf locator: (depth, i, j, k) on that depth's lattice."""
        return (int(self.depth[i]), *(int(x) for x in self.ijk[i]))

    def leaf_of(self, points):
        """The active leaf containing each point (periodic), finest depth first. A point on a
        cell face belongs to the cell on its upper side (the lattice floor convention)."""
        pts = np.mod(np.atleast_2d(np.asarray(points, float)), self.extent)
        out = np.full(len(pts), -1, int)
        for d in range(self.max_depth, -1, -1):
            n = self.shape * 2 ** d
            w = self.w0 / 2 ** d
            idx = np.floor(pts / w).astype(np.int64) % n
            for k in np.flatnonzero(out < 0):
                c = self.where.get((d, *(int(x) for x in idx[k])))
                if c is not None and self.active[c]:
                    out[k] = c
        if (out < 0).any():
            raise ValueError("a point lies in no active leaf")
        return out

    def components(self, mask):
        """Face-connected components of the masked active leaves: labels over all cells (0
        outside the mask or not active), numbered from 1 in order of each component's smallest
        cell index, and their count."""
        m = np.asarray(mask, bool) & self.active
        cells = np.flatnonzero(m)
        parent = {int(c): int(c) for c in cells}

        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a
        pos = None
        for c in cells:
            w = self.w0 / 2 ** int(self.depth[c])
            ctr = (self.ijk[c] + 0.5) * w
            eps = 1e-6 * self.w0 / 2 ** self.max_depth
            for ax in range(3):
                for s in (-1, 1):
                    p = ctr.copy()
                    p[ax] += s * (w / 2 + eps)
                    nb = int(self.leaf_of(p)[0])
                    if nb != c and m[nb]:
                        a, b = find(int(c)), find(nb)
                        if a != b:
                            parent[max(a, b)] = min(a, b)
        roots = sorted({find(int(c)) for c in cells})
        number = {r: k + 1 for k, r in enumerate(roots)}
        lab = np.zeros(len(m), int)
        for c in cells:
            lab[c] = number[find(int(c))]
        return lab, len(roots)

"""The reference's own halo finding: FoF grown by breadth-first search over a sorted sweep in
x (a different algorithm from the reducer's cell list and union-find), its own shrinking
sphere, and R_200 by bisection on the enclosed mean density."""
from collections import deque

import numpy as np

from experiments.stg04_3d.reference import const


def fof_bfs(pos, box, b=0.2, min_members=32):
    pos = np.mod(np.asarray(pos, float).reshape(-1, 3), box)
    n = len(pos)
    if n == 0:                       # no dark matter: no groups
        return []
    ll = b * (box ** 3 / n) ** (1 / 3)
    # neighbours by sweeping in x over three copies (periodic images in x), then checking
    # the full periodic distance
    x = pos[:, 0]
    order = np.argsort(x)
    xs = x[order]
    ext_x = np.concatenate([xs - box, xs, xs + box])
    ext_i = np.concatenate([order, order, order])
    seen = np.zeros(n, bool)
    groups = []
    for s in range(n):
        if seen[s]:
            continue
        seen[s] = True
        comp, q = [s], deque([s])
        while q:
            i = q.popleft()
            lo = np.searchsorted(ext_x, pos[i, 0] - ll, "left")
            hi = np.searchsorted(ext_x, pos[i, 0] + ll, "right")
            cand = np.unique(ext_i[lo:hi])
            cand = cand[~seen[cand]]
            if len(cand) == 0:
                continue
            d = pos[cand] - pos[i]
            d = d - box * np.round(d / box)
            near = cand[(d * d).sum(1) < ll * ll]
            seen[near] = True
            comp.extend(near.tolist())
            q.extend(near.tolist())
        if len(comp) >= min_members:
            groups.append(sorted(comp))
    return groups


def peak(pos, mass, shrink=0.975, keep=20):
    p, m = np.asarray(pos, float), np.asarray(mass, float)
    centre = (p * m[:, None]).sum(0) / m.sum()
    radius = float(np.max(np.linalg.norm(p - centre, axis=1)))
    while True:
        sel = np.linalg.norm(p - centre, axis=1) <= radius
        if np.count_nonzero(sel) < keep:
            return centre
        centre = (p[sel] * m[sel, None]).sum(0) / m[sel].sum()
        radius = radius * shrink


def r200_bisect(centre, pos, mass, rho_mean, delta=200.0, iters=200):
    r = np.linalg.norm(np.asarray(pos, float) - centre, axis=1)
    m = np.asarray(mass, float)
    target = delta * rho_mean

    def excess(R):
        return m[r <= R].sum() / (4 / 3 * np.pi * R ** 3) - target
    hi = float(r.max())
    if excess(hi) >= 0:
        # no element beyond: solve M / (4/3 pi R^3) = target for the total mass
        return float((m.sum() / (target * 4 / 3 * np.pi)) ** (1 / 3)), float(m.sum())
    # the outermost radius where the density is still at least the target: search down
    # from the outside for the last particle radius with excess >= 0
    rs = np.sort(r)
    cm = np.cumsum(m[np.argsort(r)])
    with np.errstate(divide="ignore", invalid="ignore"):
        good = np.flatnonzero((rs > 0) & (cm / (4 / 3 * np.pi * rs ** 3) >= target))
    if len(good) == 0:
        return float("nan"), float("nan")
    lo = float(rs[good[-1]])
    nxt = rs[rs > lo]
    up = float(nxt[0]) if len(nxt) else hi
    for _ in range(iters):
        mid = 0.5 * (lo + up)
        if excess(mid) >= 0:
            lo = mid
        else:
            up = mid
    return lo, float(m[r <= lo].sum())

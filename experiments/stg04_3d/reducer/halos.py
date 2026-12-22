"""Halos and units (plan section 6.1 item 1): FoF on DM with linking length 0.2 of the mean
interparticle separation, the DM density peak by a shrinking sphere, R_200 by spherical
overdensity around it, and FoF completeness against an analytic mass function."""
import numpy as np

MIN_MEMBERS = 32
B_LINK = 0.2
COMPLETENESS_SHORTFALL = 0.2


def _find(parent, i):
    while parent[i] != i:
        parent[i] = parent[parent[i]]
        i = parent[i]
    return i


def fof(pos, box, b=B_LINK, n_mean=None, min_members=MIN_MEMBERS):
    """Periodic friends-of-friends by a cell list and union-find. Returns group labels,
    0, 1, 2, ... by decreasing size, and -1 for particles in groups below min_members."""
    pos = np.asarray(pos, float).reshape(-1, 3) % box
    n = len(pos)
    if n == 0:                       # no dark matter (the T1 pancake, OmegaCDM = 0): no groups
        return np.zeros(0, int)
    if n_mean is None:
        n_mean = n / box ** 3
    ll = b * n_mean ** (-1 / 3)
    ncell = max(1, min(int(box // ll), 256))
    size = box / ncell
    cid = np.floor(pos / size).astype(int) % ncell
    flat = (cid[:, 0] * ncell + cid[:, 1]) * ncell + cid[:, 2]
    cells = {}
    for i, f in enumerate(flat.tolist()):
        cells.setdefault(f, []).append(i)
    cells = {f: np.array(v) for f, v in cells.items()}
    parent = np.arange(n)
    offsets = [(i, j, k) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)]
    for c, a in cells.items():
        ci = np.array([c // (ncell * ncell), (c // ncell) % ncell, c % ncell])
        seen = set()
        for off in offsets:
            nb = (ci + off) % ncell
            d = int((nb[0] * ncell + nb[1]) * ncell + nb[2])
            if d < c or d in seen or d not in cells:
                continue
            seen.add(d)
            bb = cells[d]
            dx = pos[a][:, None, :] - pos[bb][None, :, :]
            dx -= box * np.round(dx / box)
            close = np.argwhere((dx ** 2).sum(-1) < ll * ll)
            for i, j in close:
                ra, rb = _find(parent, a[i]), _find(parent, bb[j])
                if ra != rb:
                    parent[max(ra, rb)] = min(ra, rb)
    roots = np.array([_find(parent, i) for i in range(n)])
    uniq, inv, counts = np.unique(roots, return_inverse=True, return_counts=True)
    labels = np.full(n, -1)
    rank = 0
    for g in np.argsort(-counts, kind="stable"):
        if counts[g] < min_members:
            continue
        labels[inv == g] = rank
        rank += 1
    return labels


def shrinking_sphere(pos, mass, start=None, factor=0.975, min_count=20):
    """DM density peak: shrink a sphere about the centre of mass of the particles inside by
    2.5% per step until fewer than min_count remain."""
    pos, mass = np.asarray(pos, float), np.asarray(mass, float)
    c = np.average(pos, axis=0, weights=mass) if start is None else np.asarray(start, float)
    r = np.sqrt(((pos - c) ** 2).sum(1)).max()
    while True:
        inside = ((pos - c) ** 2).sum(1) <= r * r
        if inside.sum() < min_count:
            return c
        c = np.average(pos[inside], axis=0, weights=mass[inside])
        r *= factor


def r200(centre, pos, mass, rho_mean, overdensity=200.0):
    """The outermost radius within which the mean enclosed total density is 200 rho_mean,
    interpolated between particles. Returns (R_200, M_200); (nan, nan) if never reached."""
    r = np.sqrt(((np.asarray(pos, float) - centre) ** 2).sum(1))
    o = np.argsort(r)
    r, m = r[o], np.cumsum(np.asarray(mass, float)[o])
    with np.errstate(divide="ignore"):
        dens = m / (4 / 3 * np.pi * r ** 3)
    target = overdensity * rho_mean
    above = np.flatnonzero(dens >= target)
    if len(above) == 0:
        return float("nan"), float("nan")
    i = above[-1]
    if i == len(r) - 1:
        # still above the target at the outermost element: the enclosed mass is constant
        # beyond it, so R_200 is where that mass reaches the target density
        return float((3 * m[i] / (4 * np.pi * target)) ** (1 / 3)), float(m[i])
    # between particle i (above) and i + 1 (below): enclosed mass m[i] is constant there
    rr = (3 * m[i] / (4 * np.pi * target)) ** (1 / 3)
    rr = min(max(rr, r[i]), r[i + 1])
    return float(rr), float(m[i])


def completeness_limit(masses, expected_counts, edges):
    """Scanning mass bins from the top down, the upper edge of the first bin whose FoF count
    is more than 20% below the analytic expectation; None if none falls short."""
    counts, _ = np.histogram(masses, edges)
    for i in range(len(counts) - 1, -1, -1):
        if expected_counts[i] > 0 and counts[i] < (1 - COMPLETENESS_SHORTFALL) * expected_counts[i]:
            return float(edges[i + 1])
    return None

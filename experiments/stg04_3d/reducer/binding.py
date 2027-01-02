"""Binding proxy (plan section 6.1 item 2): the isolated self-potential energy of the mass
within R_200 with the frozen softening, kinetic plus thermal energy, 2K/|W| and E, the
surface term, and a bootstrap.

Softening, frozen: point masses; a pair is softened with a Plummer length equal to the
larger of the two elements' widths; each gas cell adds its own cube self-energy
-0.941 G m^2 / dx. Direct summation up to TREE_LIMIT elements, a Barnes-Hut tree above.
"""
import numpy as np

from experiments.stg04_3d.reducer import constants as c

TREE_LIMIT = 20_000
THETA = 0.5          # provisional; frozen in T1 so the tree matches direct summation to 0.5%


def _cube_terms(mass, width, is_cell):
    m, w = np.asarray(mass, float), np.asarray(width, float)
    return float(np.sum(c.CUBE_SELF_ENERGY * c.G * m[is_cell] ** 2 / w[is_cell]))


def self_energy_direct(pos, mass, width, is_cell, block=2048):
    pos, m, w = np.asarray(pos, float), np.asarray(mass, float), np.asarray(width, float)
    n = len(m)
    total = 0.0
    for a in range(0, n, block):
        pa, ma, wa = pos[a:a + block], m[a:a + block], w[a:a + block]
        d2 = ((pa[:, None, :] - pos[None, :, :]) ** 2).sum(-1)
        eps = np.maximum(wa[:, None], w[None, :])
        inv = 1 / np.sqrt(d2 + eps ** 2)
        idx = np.arange(a, a + len(ma))
        inv[np.arange(len(ma)), idx] = 0.0               # no self-pair
        total += float((ma[:, None] * m[None, :] * inv).sum())
    return -0.5 * c.G * total + _cube_terms(m, w, np.asarray(is_cell, bool))


class _Node:
    __slots__ = ("centre", "half", "mass", "com", "wmax", "children", "index")


def _build(pos, m, w, idx, centre, half, leaf=8):
    node = _Node()
    node.centre, node.half = centre, half
    node.mass = float(m[idx].sum())
    node.com = (pos[idx] * m[idx, None]).sum(0) / node.mass
    node.wmax = float(w[idx].max())
    if len(idx) <= leaf or half < 1e-12:
        node.children, node.index = None, idx
        return node
    node.index = None
    octant = ((pos[idx] > centre) * np.array([4, 2, 1])).sum(1)
    node.children = []
    for o in range(8):
        sub = idx[octant == o]
        if len(sub):
            off = np.array([(o >> 2) & 1, (o >> 1) & 1, o & 1]) * 2 - 1
            node.children.append(_build(pos, m, w, sub, centre + off * half / 2, half / 2, leaf))
    return node


def _potential(node, p, wp, i, pos, m, w, theta):
    d = node.com - p
    r2 = float(d @ d)
    if node.children is None:
        idx = node.index[node.index != i]
        if len(idx) == 0:
            return 0.0
        dd = ((pos[idx] - p) ** 2).sum(1)
        eps = np.maximum(w[idx], wp)
        return float(-(m[idx] / np.sqrt(dd + eps ** 2)).sum())
    if (2 * node.half) ** 2 < theta * theta * r2:
        eps = max(node.wmax, wp)
        return -node.mass / np.sqrt(r2 + eps ** 2)
    return sum(_potential(ch, p, wp, i, pos, m, w, theta) for ch in node.children)


def self_energy_tree(pos, mass, width, is_cell, theta=THETA):
    pos, m, w = np.asarray(pos, float), np.asarray(mass, float), np.asarray(width, float)
    lo, hi = pos.min(0), pos.max(0)
    centre, half = (lo + hi) / 2, float((hi - lo).max()) / 2 + 1e-9
    root = _build(pos, m, w, np.arange(len(m)), centre, half)
    phi = np.array([_potential(root, pos[i], w[i], i, pos, m, w, theta) for i in range(len(m))])
    return 0.5 * c.G * float((m * phi).sum()) + _cube_terms(m, w, np.asarray(is_cell, bool))


def self_energy(pos, mass, width, is_cell, tree_limit=TREE_LIMIT, theta=THETA):
    if len(mass) <= tree_limit:
        return self_energy_direct(pos, mass, width, is_cell)
    return self_energy_tree(pos, mass, width, is_cell, theta)


def kinetic(vel, mass, T=None, is_cell=None):
    """Kinetic energy in the centre-of-mass frame plus gas thermal energy, Msun (km/s)^2."""
    v, m = np.asarray(vel, float), np.asarray(mass, float)
    vc = np.average(v, axis=0, weights=m)
    k = 0.5 * float((m * ((v - vc) ** 2).sum(1)).sum())
    if T is not None:
        cell = np.asarray(is_cell, bool)
        k += float((m[cell] * c.thermal_specific_energy(np.asarray(T, float)[cell])).sum())
    return k


def surface_term(pos, vel, mass, T, is_cell, centre, R, shell=0.1):
    """4 pi R^3 P at R, with P the thermal plus radial kinetic pressure of the mass in a shell
    of fractional thickness `shell` about R (reported separately, not in E)."""
    pos, v, m = np.asarray(pos, float), np.asarray(vel, float), np.asarray(mass, float)
    d = pos - centre
    r = np.sqrt((d ** 2).sum(1))
    sel = np.abs(r - R) < shell * R / 2
    if not sel.any():
        return 0.0
    vol = 4 * np.pi * R ** 2 * shell * R
    vr = (v[sel] * d[sel]).sum(1) / r[sel]
    kin = float((m[sel] * vr ** 2).sum()) / vol
    cell = np.asarray(is_cell, bool)[sel]
    th = float((m[sel][cell] * (2 / 3) * c.thermal_specific_energy(np.asarray(T, float)[sel][cell])).sum()) / vol
    return 4 * np.pi * R ** 3 * (kin + th)


def binding(pos, vel, mass, width, is_cell, T, n_boot=0, rng=None):
    """W_self, K, the proxy 2K/|W| and E = K + W, with a bootstrap standard error of the proxy."""
    W = self_energy(pos, mass, width, is_cell)
    K = kinetic(vel, mass, T, is_cell)
    out = {"W": W, "K": K, "proxy": 2 * K / abs(W), "E": K + W}
    if n_boot:
        rng = rng or np.random.default_rng(0)
        n = len(mass)
        vals = []
        for _ in range(n_boot):
            i = rng.integers(0, n, n)
            Wb = self_energy(np.asarray(pos)[i], np.asarray(mass)[i], np.asarray(width)[i],
                             np.asarray(is_cell)[i])
            Kb = kinetic(np.asarray(vel)[i], np.asarray(mass)[i], np.asarray(T)[i], np.asarray(is_cell)[i])
            vals.append(2 * Kb / abs(Wb))
        out["proxy_se"] = float(np.std(vals, ddof=1))
    return out

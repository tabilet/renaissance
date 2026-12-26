"""The reference's own self-energy (direct summation and a separately written tree), kinetic
and thermal energy, and surface term, with the frozen softening."""
import numpy as np

from experiments.stg04_3d.reference import const


def cube_part(m, w, cell):
    return const.CUBE_FACTOR * const.GRAV * float(np.sum(np.where(cell, m * m / w, 0.0)))


def direct(pos, m, w, cell):
    pos, m, w = np.asarray(pos, float), np.asarray(m, float), np.asarray(w, float)
    total = 0.0
    for i in range(len(m) - 1):
        d = pos[i + 1:] - pos[i]
        e = np.maximum(w[i + 1:], w[i])
        total += m[i] * float((m[i + 1:] / np.sqrt((d * d).sum(1) + e * e)).sum())
    return -const.GRAV * total + cube_part(m, w, np.asarray(cell, bool))


def tree(pos, m, w, cell, theta=0.5, leaf=16):
    """An iterative octree with explicit stacks, monopole cells, pair softening by the
    larger of the element's width and the cell's largest width."""
    pos, m, w = np.asarray(pos, float), np.asarray(m, float), np.asarray(w, float)
    lo, hi = pos.min(0), pos.max(0)
    nodes = []          # (centre, size, mass, com, wmax, children list, members or None)

    def make(idx, centre, size):
        mm = m[idx].sum()
        com = (pos[idx] * m[idx, None]).sum(0) / mm
        rec = [centre, size, mm, com, w[idx].max(), [], None]
        nodes.append(rec)
        me = len(nodes) - 1
        stack.append((me, idx))
        return me
    stack = []
    make(np.arange(len(m)), (lo + hi) / 2, float((hi - lo).max()) + 1e-9)
    while stack:
        me, idx = stack.pop()
        rec = nodes[me]
        if len(idx) <= leaf or rec[1] < 1e-12:
            rec[6] = idx
            continue
        bits = (pos[idx] >= rec[0]).astype(int)
        code = bits[:, 0] * 4 + bits[:, 1] * 2 + bits[:, 2]
        for o in range(8):
            sub = idx[code == o]
            if len(sub):
                sign = np.array([(o >> 2) & 1, (o >> 1) & 1, o & 1]) * 2 - 1
                rec[5].append(make(sub, rec[0] + sign * rec[1] / 4, rec[1] / 2))
    pot = np.zeros(len(m))
    for i in range(len(m)):
        acc, todo = 0.0, [0]
        while todo:
            nd = nodes[todo.pop()]
            d = nd[3] - pos[i]
            dist2 = float(d @ d)
            if nd[6] is not None:
                j = nd[6][nd[6] != i]
                if len(j):
                    dd = pos[j] - pos[i]
                    e = np.maximum(w[j], w[i])
                    acc -= float((m[j] / np.sqrt((dd * dd).sum(1) + e * e)).sum())
            elif nd[1] * nd[1] < theta * theta * dist2:
                e = max(nd[4], w[i])
                acc -= nd[2] / np.sqrt(dist2 + e * e)
            else:
                todo.extend(nd[5])
        pot[i] = acc
    return 0.5 * const.GRAV * float((m * pot).sum()) + cube_part(m, w, np.asarray(cell, bool))


def self_energy(pos, m, w, cell, limit=20_000):
    return direct(pos, m, w, cell) if len(m) <= limit else tree(pos, m, w, cell)


def kinetic_thermal(vel, m, T, cell):
    v, m = np.asarray(vel, float), np.asarray(m, float)
    vcm = (v * m[:, None]).sum(0) / m.sum()
    kin = 0.5 * float((m * np.einsum("ij,ij->i", v - vcm, v - vcm)).sum())
    th = float((np.where(cell, m * const.u_thermal(np.asarray(T, float)), 0.0)).sum())
    return kin + th


def surface(pos, vel, m, T, cell, centre, R, frac=0.1):
    d = np.asarray(pos, float) - centre
    r = np.linalg.norm(d, axis=1)
    s = np.abs(r - R) < 0.5 * frac * R
    if not np.any(s):
        return 0.0
    vr = np.einsum("ij,ij->i", np.asarray(vel, float)[s], d[s]) / r[s]
    vol = 4 * np.pi * R * R * frac * R
    p_kin = float((np.asarray(m)[s] * vr * vr).sum()) / vol
    p_th = float(np.where(np.asarray(cell)[s], np.asarray(m)[s] * (2 / 3) * const.u_thermal(np.asarray(T)[s]), 0).sum()) / vol
    return 4 * np.pi * R ** 3 * (p_kin + p_th)

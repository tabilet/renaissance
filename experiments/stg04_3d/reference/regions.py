"""The reference's own masks and cores: connected regions by breadth-first flood fill (the
reducer uses label propagation), member tracers, and core quantities."""
from collections import deque

import numpy as np

from experiments.stg04_3d.reference import const, energy


def flood(mask, periodic=True):
    """Breadth-first 6-connected regions; periodic: neighbours wrap across the box faces."""
    mask = np.asarray(mask, bool)
    lab = np.zeros(mask.shape, int)
    nxt = 0
    for start in zip(*np.nonzero(mask)):
        if lab[start]:
            continue
        nxt += 1
        lab[start] = nxt
        q = deque([start])
        while q:
            cell = q.popleft()
            for ax in range(mask.ndim):
                for step in (-1, 1):
                    nb = list(cell)
                    nb[ax] += step
                    if periodic:
                        nb[ax] %= mask.shape[ax]
                    if 0 <= nb[ax] < mask.shape[ax]:
                        nb = tuple(nb)
                        if mask[nb] and not lab[nb]:
                            lab[nb] = nxt
                            q.append(nb)
    return lab, nxt


def h2_fraction(rho_h2, rho):
    return np.asarray(rho_h2, float) / (2.0 * const.X_H * np.asarray(rho, float))


def region_quantities(sel, gas, nH, T, z, flagged, phi_c=None, finest_level=8):
    if phi_c is None:
        raise ValueError("phi_c comes from T1's frozen record; there is no default")
    p = np.asarray(gas["pos"], float)[sel]
    v = np.asarray(gas["vel"], float)[sel]
    m = np.asarray(gas["mass"], float)[sel]
    w = np.asarray(gas["width"], float)[sel]
    centre = p[int(np.argmax(nH[sel]))]
    vb = (v * m[:, None]).sum(0) / m.sum()
    d = p - centre
    r = np.linalg.norm(d, axis=1)
    vr = np.einsum("ij,ij->i", v - vb, d) / np.where(r == 0, 1, r) + const.h_of_z(z) * r
    srt = np.argsort(r)
    cum = np.cumsum(m[srt])
    r_half = float(r[srt][np.argmax(cum >= 0.5 * m.sum())])
    return {"mass": float(m.sum()), "n_cells": int(sel.sum()), "r_half": r_half, "centre": centre.tolist(),
            "contraction": float((m * vr).sum() / m.sum()),
            "E_thermal": float((m * const.u_thermal(T[sel])).sum()),
            "W_gas": energy.direct(p, m, w, np.ones(len(m), bool)),
            "floor": bool(flagged or (np.asarray(gas["phi"], float)[sel] >= phi_c).any()),
            "finest": bool((np.asarray(gas["level"])[sel] >= finest_level).any())}

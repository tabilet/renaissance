"""Masks, cores and members (plan sections 6.1 item 5, 6.3, 6.4, 6.6 items 5 and 7).

Works on a uniform grid of cells (the finest level resampled, or a test grid). Cores are the
6-connected regions of the E1 mask; labelled cores are the 6-connected regions of the label
mask, so a component that only partly passes 400 K gives one labelled core per separate
400 K region (T1's linking case (a)).

The cuts are frozen by plan section 5.1 and are all inclusive:
E1 is n_H >= 1e2, T <= 500 K, x_H2 >= 1e-4; the label is n_H >= 1e2, T <= 400 K,
x_H2 >= 1e-4, so every labelled cell is in E1 (Dots, 0054989 item 1).
"""
import numpy as np

from experiments.stg04_3d.reducer import binding, constants as c

N_MIN = 1e2
X_MIN = 1e-4
T_E1 = 500.0
T_LABEL = 400.0


def x_h2(rho_h2, rho):
    """x_H2 = rho_H2 / (2 X rho), the H2 number fraction per hydrogen nucleus."""
    return np.asarray(rho_h2, float) / (2 * c.X_HYDROGEN * np.asarray(rho, float))


def e1_mask(nH, T, xh2, n_min=N_MIN, x_min=X_MIN, t_max=T_E1):
    """M13's cold cuts, inclusive (plan 5.1)."""
    return (np.asarray(nH) >= n_min) & (np.asarray(T) <= t_max) & (np.asarray(xh2) >= x_min)


def label_mask(nH, T, xh2, n_min=N_MIN, x_min=X_MIN, t_max=T_LABEL):
    """The cooled label: E1's density and abundance cuts with T <= 400 K, inclusive."""
    return (np.asarray(nH) >= n_min) & (np.asarray(T) <= t_max) & (np.asarray(xh2) >= x_min)


def label_components(mask, periodic=True):
    """6-connected components by label propagation: every masked cell starts with its own
    label and takes the smallest label among its masked neighbours until nothing changes.
    periodic: the grid is the whole periodic box, so cells across a face are neighbours
    (Dots, 0054989 item 8). Returns labels (0 outside, 1..n inside, numbered by first cell
    in C order) and n."""
    mask = np.asarray(mask, bool)
    lab = np.where(mask, np.arange(1, mask.size + 1).reshape(mask.shape), 0)
    big = mask.size + 1
    while True:
        cur = np.where(mask, lab, big)
        new = cur.copy()
        for ax in range(mask.ndim):
            for sh in (1, -1):
                nb = np.roll(cur, sh, axis=ax)
                if not periodic:
                    # cells rolled across the edge are not neighbours
                    edge = [slice(None)] * mask.ndim
                    edge[ax] = 0 if sh == 1 else -1
                    nb[tuple(edge)] = big
                new = np.minimum(new, nb)
        new = np.where(mask, new, big)
        if np.array_equal(new, cur):
            break
        lab = np.where(mask, new, 0)
    uniq = np.unique(lab[mask])
    remap = np.zeros(lab.max() + 1, int)
    remap[uniq] = np.arange(1, len(uniq) + 1)
    return remap[lab], len(uniq)


def cores_and_labels(nH, T, xh2, n_min=N_MIN, x_min=X_MIN, t_e1=T_E1, t_label=T_LABEL):
    e1 = e1_mask(nH, T, xh2, n_min, x_min, t_e1)
    cores, n_cores = label_components(e1)
    labelled, n_lab = label_components(label_mask(nH, T, xh2, n_min, x_min, t_label))
    return cores, n_cores, labelled, n_lab


def members(labels, tracer_cells, tracer_ids):
    """Each region's member tracer IDs: the tracers in its cells (tracer_cells: flat cell
    index per tracer)."""
    flat = labels.reshape(-1)
    out = {}
    for tid, cell in zip(tracer_ids, tracer_cells):
        l = int(flat[cell])
        if l:
            out.setdefault(l, []).append(int(tid))
    return {k: sorted(v) for k, v in out.items()}


def core_state(region, cell_pos, cell_vel, cell_mass, cell_width, nH, T, xh2, xe, level, phi,
               z, labelled=None, flagged_members=False, phi_other=None, level_max=8, phi_c=None):
    """The quantities of section 6.6 item 5 for one region (boolean mask over cells)."""
    if phi_c is None:
        raise ValueError("phi_c comes from T1's frozen record; there is no default")
    sel = np.asarray(region, bool).reshape(-1)
    p = np.asarray(cell_pos, float)[sel]
    v = np.asarray(cell_vel, float)[sel]
    m = np.asarray(cell_mass, float)[sel]
    w = np.asarray(cell_width, float)[sel]
    n = np.asarray(nH, float).reshape(-1)[sel]
    peak = int(np.argmax(n))
    centre = p[peak]
    vb = np.average(v, axis=0, weights=m)
    d = p - centre
    r = np.sqrt((d ** 2).sum(1))
    rhat = d / np.where(r > 0, r, 1)[:, None]
    vr = ((v - vb) * rhat).sum(1) + c.hubble(z) * r
    o = np.argsort(r)
    half = r[o][np.searchsorted(np.cumsum(m[o]), m.sum() / 2)]
    out = {"mass": float(m.sum()), "n_cells": int(sel.sum()), "centre": centre.tolist(),
           "bulk_v": vb.tolist(), "r_mw": float(np.average(r, weights=m)), "r_half": float(half),
           "contraction": float(np.average(vr, weights=m)),
           "E_thermal": float((m * c.thermal_specific_energy(np.asarray(T, float).reshape(-1)[sel])).sum()),
           "E_kinetic": 0.5 * float((m * ((v - vb) ** 2).sum(1)).sum()),
           "W_gas": binding.self_energy_direct(p, m, w, np.ones(len(m), bool)),
           "labelled": bool(labelled is not None and np.asarray(labelled).reshape(-1)[sel].any()),
           "finest": bool((np.asarray(level).reshape(-1)[sel] >= level_max).any()),
           "floor": bool(flagged_members or (np.asarray(phi, float).reshape(-1)[sel] >= phi_c).any())}
    for k, arr in (("nH", nH), ("T", T), ("xH2", xh2), ("xe", xe)):
        a = np.asarray(arr, float).reshape(-1)[sel]
        out[k + "_mw"] = float(np.average(a, weights=m))
        out[k + "_peak"] = float(a[peak])
    if phi_other is not None:
        out["E_external"] = float((m * phi_other(p)).sum())
    return out

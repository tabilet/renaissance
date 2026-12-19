"""Gas with no detectable progenitor (plan section 6.4). A stand-in for yt's clump finder on a
uniform grid: connected regions above a frozen overdensity, with gas mass at least
3 x 10^4 Msun; those outside every resolved halo's R_200 with f_g > 0.6 are the SIGO
candidates. The production reducer uses yt's finder, with the same selection after it."""
import numpy as np

from experiments.stg04_3d.reducer.cores import label_components

MIN_GAS_MSUN = 3e4
F_GAS_SIGO = 0.6


def find(rho, cell_mass, cell_pos, overdensity_cut):
    lab, n = label_components(np.asarray(rho) >= overdensity_cut)
    flat, m, p = lab.reshape(-1), np.asarray(cell_mass).reshape(-1), np.asarray(cell_pos).reshape(-1, 3)
    out = []
    for k in range(1, n + 1):
        sel = flat == k
        if m[sel].sum() >= MIN_GAS_MSUN:
            out.append({"label": k, "gas_mass": float(m[sel].sum()),
                        "centre": np.average(p[sel], axis=0, weights=m[sel]).tolist(),
                        "cells": np.flatnonzero(sel)})
    return out


def sigo(clump, dm_pos, dm_mass, halo_centres, halo_r200, cell_width):
    """Outside every R_200, and f_g > 0.6 with the DM within the clump's extent."""
    cen = np.asarray(clump["centre"])
    for hc, R in zip(halo_centres, halo_r200):
        if np.sqrt(((cen - hc) ** 2).sum()) <= R:
            return False, 0
    ext = (len(clump["cells"]) * cell_width ** 3 * 3 / (4 * np.pi)) ** (1 / 3)
    inside = np.sqrt(((np.asarray(dm_pos) - cen) ** 2).sum(1)) <= ext
    dm = float(np.asarray(dm_mass)[inside].sum())
    fg = clump["gas_mass"] / (clump["gas_mass"] + dm)
    return fg > F_GAS_SIGO, int(inside.sum())

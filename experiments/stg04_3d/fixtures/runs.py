"""Synthetic runs for the rebuild and full-cadence tests (Dots, 0054989 items 2, 4 and 6).

sequence(): the plan's 30-dump fixture. Two hosts with the same particles at every dump, so
links follow DM shares: host A (the cooler) at the box centre, growing slowly so R_200 moves,
and host B (a noncooler) that drifts across the periodic box face. Host A starts unbound and crosses the
proxy threshold near dump 11; its E1 component appears at dump 9 and its two labelled regions at
dump 22 (after the z = 18 decision, before z = 16). Host B is a noncooler until one labelled
block forms at its centre at the last dump, z = 15: past the primary horizon.
Decision dumps at z = 22 and z = 18, the primary horizon at z = 16 and A's at z = 15.
Tracers carry masses, so core mass recovery is measured, not assumed. Gas carries the nine
species; host A's centre is resolved by 512 fine AMR cells after the grid's entries, falling
inward, so the 20 pc aperture is populated and its supply nonzero (Dots, b31a858 item 5)."""
import math

import numpy as np

from experiments.stg04_3d.fixtures import analytic as A
from experiments.stg04_3d.readers.hdf5 import Snapshot, cell_index

Z_MARKS = (22.0, 18.0, 16.0, 15.0)
KEPT_Z = Z_MARKS              # the fixture's kept dumps (the plan keeps z = 22, 20, 18, 17, 16, 15)


def redshifts(n=30, z0=24.0, z1=15.0):
    zs = list(np.linspace(z0, z1, n))
    for zm in Z_MARKS:
        zs[int(np.argmin([abs(z - zm) for z in zs]))] = zm
    return [float(z) for z in zs]


def _sphere_unit(rng, n):
    u = rng.random(n) ** (1 / 3)
    d = rng.normal(size=(n, 3))
    d /= np.linalg.norm(d, axis=1)[:, None]
    return d * u[:, None]


def snapshot(i, z, t, seed=0, box=2.0, grid=20, e1_from=9, label_from=22, cool=True,
             b_drift=0.02, b_late_core=29, fine=True):
    rng = np.random.default_rng(seed)            # the same draws at every dump: fixed particles
    nA, nB, n_bg = 1500, 1000, 500
    RsA = 0.15 * (1 + 0.003 * i)                 # host A grows: R_200 moves, v_s != 0
    RsB = 0.12
    cA = np.full(3, box / 2)
    cB = np.array([(box - 0.1 + b_drift * i) % box, 0.5, 0.5])   # B crosses x = box at dump 5
    sA = max(8.0 - 0.3 * i, 2.0)                 # A starts unbound and crosses the proxy threshold
    sB = max(6.0 - 0.15 * i, 2.0)
    m_p = 400 * A.rho_mean(22.0) * 4 / 3 * math.pi * 0.2 ** 3 / nA
    uA, uB = _sphere_unit(rng, nA), _sphere_unit(rng, nB)
    bg = rng.random((n_bg, 3)) * box
    vA, vB = rng.normal(0, 1.0, (nA, 3)) * sA, rng.normal(0, 1.0, (nB, 3)) * sB
    vbg = rng.normal(0, 5.0, (n_bg, 3))
    # host A's central cusp (last in the arrays, so the host keys stay 1000 and 2500): it pins
    # the DM peak to the fine cells at A's centre
    n_cusp = 200 if fine else 0
    uc = _sphere_unit(np.random.default_rng([seed, 3]), n_cusp)
    vc = np.random.default_rng([seed, 4]).normal(0, 1.0, (n_cusp, 3)) * 0.3 * sA
    pos = np.vstack([cA + uA * RsA, cB + uB * RsB, bg, cA + uc * 0.008]) % box
    vel = np.vstack([vA, vB + [3.0, 0, 0], vbg, vc])
    n = len(pos)
    mass = np.concatenate([np.full(nA, m_p), np.full(nB, m_p * 0.5), np.full(n_bg, m_p * 1e-3),
                           np.full(n_cusp, m_p * 0.1)])
    dm = {"pos": pos, "vel": vel, "mass": mass, "id": np.arange(n) + 1000, "width": np.full(n, box / grid)}
    w = box / grid
    idx = np.indices((grid,) * 3).reshape(3, -1).T
    gpos = (idx + 0.5) * w
    ng = len(gpos)
    nH, T, xh2 = np.full(ng, 1.0), np.full(ng, 1000.0), np.full(ng, 1e-6)
    blk = (idx[:, 0] >= 8) & (idx[:, 0] < 12) & (idx[:, 1] >= 9) & (idx[:, 1] < 11) & \
          (idx[:, 2] >= 9) & (idx[:, 2] < 11)
    cold = blk & ((idx[:, 0] == 8) | (idx[:, 0] == 11))
    if cool and i >= e1_from:
        nH[blk], xh2[blk], T[blk] = 300.0, 1e-3, 450.0       # E1, not the label
        nH[(idx[:, 0] == 10) & (idx[:, 1] == 10) & (idx[:, 2] == 10)] = 400.0
        if i >= label_from:
            T[cold] = 300.0                                    # two labelled regions
    # host B's only cold gas: one labelled block at its centre at dump b_late_core (z = 15)
    bc = np.floor(cB / w).astype(int)
    bblk = (idx[:, 0] == bc[0]) & (np.abs(idx[:, 1] - bc[1]) <= 1) & (np.abs(idx[:, 2] - bc[2]) <= 1)
    if i == b_late_core:
        nH[bblk], xh2[bblk], T[bblk] = 300.0, 1e-3, 300.0
    gmass = np.full(ng, 1e-3 * m_p) * nH
    grng = np.random.default_rng([seed, 1])
    gas = {"pos": gpos, "vel": grng.normal(0, 1.0, (ng, 3)), "mass": gmass, "width": np.full(ng, w),
           "T": T, "nH": nH, "xH2": xh2, "xe": np.full(ng, 1e-4), "level": np.full(ng, 5),
           "phi": np.zeros(ng), "potential": np.zeros(ng), "species": A.species(xh2, np.full(ng, 1e-4))}
    if fine:
        # host A's centre resolved by nested AMR refinement, four levels around the root-grid
        # vertex at its centre: a populated 20 pc aperture with inflow, covered parents kept
        gas = A.refine_at_vertex(gas, cA, w, levels=4)
    trng = np.random.default_rng([seed, 2])
    n_tr, n_blk, n_b = 300, 120, 40
    tp = trng.random((n_tr, 3)) * box
    tp[:n_blk] = gpos[blk][trng.integers(0, blk.sum(), n_blk)] + trng.uniform(-w / 3, w / 3, (n_blk, 3))
    # B's tracers move with B, inside its central cells
    tp[n_blk:n_blk + n_b] = (gpos[bblk][trng.integers(0, bblk.sum(), n_b)] +
                             trng.uniform(-w / 3, w / 3, (n_b, 3))) % box
    root_cells = cell_index(tp, box, (grid,) * 3)
    cells = A.deepest_cell(tp, gas)              # the adapter's leaf for each tracer
    # tracer masses: each group's labelled mass shared by its own tracers, so recovery is
    # near 1 once its gas is cold
    tm = np.full(n_tr, 1e-3 * m_p)
    in_cold = np.isin(root_cells[:n_blk], np.flatnonzero(cold))
    tm[:n_blk] = 1e-3 * m_p * 300.0 * cold.sum() / max(in_cold.sum(), 1)
    tm[n_blk:n_blk + n_b] = 1e-3 * m_p * 300.0 * bblk.sum() / n_b
    trc = {"id": np.arange(n_tr) + 10**6, "pos": tp, "flag": np.zeros(n_tr, int), "cell": cells, "mass": tm}
    return Snapshot(z, t, box, dm, gas, trc, (grid,) * 3, cycle=1000 + i, kept=z in KEPT_Z,
                    run=A.RUN.identity())


def sequence(n=30, seed=0, **kw):
    zs = redshifts(n)
    return [snapshot(i, z, 130.0 + 1.1 * i, seed, **kw) for i, z in enumerate(zs)]


def reduce_run(snaps, fn):
    """Each dump's records from one path, with that path's own previous records for its
    backward differences."""
    out, prev = [], None
    for s in snaps:
        rec = fn(s, prev=prev)
        out.append({"t": s.t_myr, "z": s.z, "cycle": s.cycle, "box": s.box, "records": rec})
        prev = dict(rec)
        prev["_t"] = s.t_myr
    return out

"""Synthetic fixtures with answers derived by hand, for both the reducer and the reference
pass (Dots, a0f8f7a item 2). Neither path imports this module; only tests do. Every expected
value below is written from the formula in its docstring, never from either code path."""
import math

import numpy as np

from experiments.stg04_3d.readers.hdf5 import Snapshot, cell_index

G = 4.300917270e-6          # kpc (km/s)^2 / Msun, written here independently
KMS_KPC_MYR = 1.022712165e-3


def uniform_sphere(rng, n, R, centre=(0, 0, 0)):
    u = rng.random(n) ** (1 / 3) * R
    d = rng.normal(size=(n, 3))
    d /= np.linalg.norm(d, axis=1)[:, None]
    return np.asarray(centre) + d * u[:, None]


def sphere_W_expected(M, R, n):
    """Point masses m = M/n uniform in a sphere: E[W] = -G m^2 n(n-1)/2 <1/r>, <1/r> = 6/(5R),
    so -(3/5) G M^2 (1 - 1/n) / R."""
    return -0.6 * G * M * M * (1 - 1 / n) / R


def plummer(rng, n, a):
    """Plummer positions by inverse transform: r = a / sqrt(X^(-2/3) - 1)."""
    X = rng.random(n) * 0.999
    r = a / np.sqrt(X ** (-2 / 3) - 1)
    d = rng.normal(size=(n, 3))
    d /= np.linalg.norm(d, axis=1)[:, None]
    return d * r[:, None]


def plummer_W(M, a):
    """W = -3 pi G M^2 / (32 a) (the 0.999 cut removes a tiny outer mass; tolerance covers it)."""
    return -3 * math.pi * G * M * M / (32 * a)


def potential_uniform_sphere(M, R, r):
    """Inside a uniform sphere: -G M (3 R^2 - r^2) / (2 R^3); outside -G M / r."""
    return np.where(r <= R, -G * M * (3 * R * R - r * r) / (2 * R ** 3), -G * M / np.maximum(r, 1e-30))


def rho_mean(z):
    """Mean matter density, Msun per proper kpc^3: Omega_m 3 H0^2 / (8 pi G) (1 + z)^3 with
    H0 = 0.0674 km/s/kpc and Omega_m = 0.3153."""
    return 0.3153 * 3 * 0.0674 ** 2 / (8 * math.pi * G) * (1 + z) ** 3


def hubble(z):
    return 0.0674 * math.sqrt(0.3153 * (1 + z) ** 3 + 0.6847)


SPECIES = ("HI", "HII", "HeI", "HeII", "HeIII", "HM", "H2I", "H2II", "De")


def species(xH2, xe):
    """The nine-species network's mass fractions (Enzo MultiSpecies 2, without deuterium), from
    the fixture's H2 and electron fractions: hydrogen 0.76, helium 0.24 by mass."""
    xH2, xe = np.asarray(xH2, float), np.asarray(xe, float)
    n = len(xH2)
    out = {"H2I": xH2, "H2II": 1e-3 * xH2, "HM": np.full(n, 1e-9), "HII": xe * 0.76,
           "HeI": np.full(n, 0.24), "HeII": np.zeros(n), "HeIII": np.zeros(n), "De": xe}
    out["HI"] = 0.76 - out["HII"] - out["H2I"] - out["H2II"] - out["HM"]
    return {k: out[k] for k in SPECIES}


# The provenance the synthetic fixtures run under: a T1 stage B record in the schema t1/run.py
# writes, with an explicit threshold that is not the old 0.5 placeholder, and a production run
# manifest linked to it. Its tracer normalization is chosen so the fixtures' labelled cores
# recover between 0.5 and 2 (each tracer represents 0.05 m_p); the tracers' native particle
# masses are deliberately not that weight.
import json as _json
from experiments.stg04_3d.readers import floor as _F

T1_RECORD = {"step": "stageB", "attempt_id": "t1-synthetic-attempt", "attempt_sha256": "1" * 64,
             "inputs": {"x_h2": 4e-10, "camb_path": "/synthetic/camb", "camb_sha256": "2" * 64},
             "completed": True, "binding": {"patches": {"stg04-floor-history.diff": "3" * 64},
                                            "binaries": {"patched": "b" * 64, "unpatched": "4" * 64},
                                            "commit": "5" * 40},
             "phi_c": 0.25, "patch_accepted": True}
T1_BYTES = _json.dumps(T1_RECORD, indent=1).encode()
PROVENANCE = _F.from_t1_bytes(T1_BYTES, __import__("hashlib").sha256(T1_BYTES).hexdigest())
RUN = None          # set below, once rho_mean is defined
RUN_BYTES = None


def fine_block(centre, side=0.04, n=8, nH=300.0, T=600.0, infall=5.0, m_per_nH=1.0):
    """A block of n^3 fine AMR cells of side `side` (proper kpc) around `centre`, resolving a
    20 pc aperture, with gas falling radially inward at `infall` km/s so the aperture's
    supply is nonzero. They sit after the uniform grid's entries (Snapshot.n_grid); masks use
    the grid only. m_per_nH: cell mass per unit nH."""
    w = side / n
    idx = np.indices((n,) * 3).reshape(3, -1).T
    pos = np.asarray(centre, float) - side / 2 + (idx + 0.5) * w
    d = pos - centre
    r = np.linalg.norm(d, axis=1)
    vel = -infall * d / r[:, None]
    k = len(pos)
    xh2, xe = np.full(k, 1e-4), np.full(k, 1e-4)
    return {"pos": pos, "vel": vel, "mass": np.full(k, m_per_nH * nH), "width": np.full(k, w),
            "T": np.full(k, T), "nH": np.full(k, nH), "xH2": xh2, "xe": xe, "level": np.full(k, 9),
            "phi": np.zeros(k), "potential": np.zeros(k), "species": species(xh2, xe)}


def refine_at_vertex(gas, vertex, root_w, levels=4, infall=5.0):
    """Nested factor-of-two refinement around a root-grid vertex, as Enzo's AMR would hold it:
    at each depth the eight cells touching the vertex are refined into eight children each,
    the parents kept (covered, holding the restriction of their children) and the children
    appended after every existing cell. A child inherits its parent's thermochemistry and floor
    scalar and an eighth of its mass, so masks and masses are unchanged by the refinement;
    children fall radially toward the vertex at `infall` km/s, so an aperture there has supply.
    Levels count up from the parent's level."""
    out = {k: ({n: np.asarray(a, float).copy() for n, a in v.items()} if k == "species" else np.asarray(v).copy())
           for k, v in gas.items()}
    v0 = np.asarray(vertex, float)
    w = root_w
    for _ in range(levels):
        pos = out["pos"]
        parents = np.flatnonzero(np.all(np.isclose(np.abs(pos - v0), w / 2, rtol=0, atol=1e-9 * root_w), axis=1)
                                 & np.isclose(out["width"], w, rtol=1e-9))
        if len(parents) != 8:
            raise ValueError(f"{len(parents)} cells touch the vertex at width {w}")
        off = (np.indices((2, 2, 2)).reshape(3, -1).T - 0.5) * (w / 2)
        new = {k: [] for k in out if k != "species"}
        sp = {n: [] for n in out.get("species", {})}
        for p in parents:
            cp = out["pos"][p] + off
            d = cp - v0
            r = np.linalg.norm(d, axis=1)
            for k in new:
                a = out[k][p]
                if k == "pos":
                    new[k].append(cp)
                elif k == "vel":
                    new[k].append(-infall * d / r[:, None])
                elif k == "mass":
                    new[k].append(np.full(8, a / 8))
                elif k == "width":
                    new[k].append(np.full(8, w / 2))
                elif k == "level":
                    new[k].append(np.full(8, a + 1))
                else:
                    new[k].append(np.repeat(np.asarray(a)[None], 8, axis=0))
            for n in sp:
                sp[n].append(np.full(8, out["species"][n][p]))
        for k in new:
            out[k] = np.concatenate([out[k], np.concatenate(new[k])])
        for n in sp:
            out["species"][n] = np.concatenate([out["species"][n], np.concatenate(sp[n])])
        w = w / 2
    return out


def deepest_cell(points, gas):
    """The fixture's own leaf index for each point: the smallest cell whose cube holds it (the
    adapter's lookup, here by brute force)."""
    pos, wid = np.asarray(gas["pos"], float), np.asarray(gas["width"], float)
    out = []
    for p in np.atleast_2d(np.asarray(points, float)):
        lo = pos - wid[:, None] / 2
        inside = np.all((p >= lo) & (p < lo + wid[:, None]), axis=1)
        idx = np.flatnonzero(inside)
        out.append(int(idx[np.argmin(wid[idx])]))
    return np.array(out, int)


def append_cells(gas, extra):
    """The grid gas followed by extra (fine) cells, species included."""
    out = {}
    for k, v in gas.items():
        if k == "species":
            out[k] = {n: np.concatenate([v[n], extra["species"][n]]) for n in v}
        else:
            out[k] = np.concatenate([np.asarray(v), np.asarray(extra[k])])
    return out


def snapshot(seed=0, z=22.0, n_halo=1500, n_bg=500, box=2.0, grid=20, n_tr=300, v_shift=(0, 0, 0), bridge_T=450.0):
    """One halo (a uniform DM sphere of radius 0.2 kpc at 400 rho_mean, so R_200 = 2^(1/3)
    times 0.2 kpc for the DM alone) in a sparse background, a gas grid with one E1 component
    holding two separate cold (<= 400 K) regions, and tracers."""
    rng = np.random.default_rng(seed)
    c = np.full(3, box / 2)
    Rs = 0.2
    m_p = 400 * rho_mean(z) * 4 / 3 * math.pi * Rs ** 3 / n_halo
    pos = np.vstack([uniform_sphere(rng, n_halo, Rs, c), rng.random((n_bg, 3)) * box])
    vel = np.vstack([rng.normal(0, 2.0, (n_halo, 3)), rng.normal(0, 5.0, (n_bg, 3))]) + v_shift
    n = len(pos)
    dm = {"pos": pos, "vel": vel, "mass": np.concatenate([np.full(n_halo, m_p), np.full(n_bg, m_p * 1e-3)]),
          "id": np.arange(n) + 1000, "width": np.full(n, box / grid)}
    w = box / grid
    idx = np.indices((grid,) * 3).reshape(3, -1).T
    gpos = (idx + 0.5) * w
    ng = len(gpos)
    nH = np.full(ng, 1.0)
    T = np.full(ng, 1000.0)
    xh2 = np.full(ng, 1e-6)
    # an E1 component: a 4 x 2 x 2 block at the centre
    blk = (idx[:, 0] >= 8) & (idx[:, 0] < 12) & (idx[:, 1] >= 9) & (idx[:, 1] < 11) & \
          (idx[:, 2] >= 9) & (idx[:, 2] < 11)
    nH[blk], xh2[blk] = 300.0, 1e-3
    nH[(idx[:, 0] == 10) & (idx[:, 1] == 10) & (idx[:, 2] == 10)] = 400.0     # the peak
    # two cold regions inside it, joined by a 450 K bridge at x = 9..10: the bridge passes
    # E1 (T <= 500 K) but not the label (T <= 400 K), so the block is one core holding two
    # labelled cores (plan 5.1; Dots, 0054989 item 1). bridge_T > 500 splits E1 instead.
    cold = blk & ((idx[:, 0] == 8) | (idx[:, 0] == 11))
    T[blk] = bridge_T
    T[cold] = 300.0
    rho = nH * 1.67262192e-24 / 0.76
    mass = np.full(ng, 1e-3 * m_p) * nH
    gas = {"pos": gpos, "vel": rng.normal(0, 1.0, (ng, 3)) + v_shift, "mass": mass,
           "width": np.full(ng, w), "T": T, "nH": nH, "xH2": xh2, "xe": np.full(ng, 1e-4),
           "level": np.where(blk, 8, 5), "phi": np.zeros(ng), "potential": np.zeros(ng),
           "species": species(xh2, np.full(ng, 1e-4))}
    tp = rng.random((n_tr, 3)) * box
    tp[:40] = gpos[blk][rng.integers(0, blk.sum(), 40)] + rng.uniform(-w / 3, w / 3, (40, 3))
    trc = {"id": np.arange(n_tr) + 10**6, "pos": tp, "flag": np.zeros(n_tr, int),
           "cell": cell_index(tp, box, (grid,) * 3)}
    trc["flag"][0] = 1
    return Snapshot(z, 135.0, box, dm, gas, trc, (grid,) * 3, run=RUN.identity())


def _run():
    m_p = 400 * rho_mean(22.0) * 4 / 3 * math.pi * 0.2 ** 3 / 1500
    return _F.Run("t2-synthetic-run", PROVENANCE.build_sha256, "6" * 64, PROVENANCE.t1_record_sha256,
                  PROVENANCE.t1_attempt_id, 300 * 0.05 * m_p, 300)


RUN = _run().check(PROVENANCE)
RUN_BYTES = _json.dumps({k: getattr(RUN, k) for k in RUN.__dataclass_fields__}).encode()
LAUNCH = _F.Launch(PROVENANCE.t1_record_sha256, __import__("hashlib").sha256(RUN_BYTES).hexdigest())

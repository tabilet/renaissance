"""Plan §5.2 velocity diagnostics, on development scenes here.

Each diagnostic changes only the velocity field, keeps R4's frozen candidate
list, recomputes R5's velocity block and scores R5 with the frozen fit. None of
them is a gate.

- zero: v = 0 inside the mask;
- shuffle: velocity of scene i given to scene j of the same kind, a derangement,
  20 repeats;
- rotation: each vector turned to an independent uniformly random direction,
  keeping its magnitude, 20 repeats;
- divergence removed: an approximate cell-centred projection. The face
  fluxes (mean of the two cells) are projected exactly by a finite-volume
  Neumann solve on the valid cells: dphi/dn = v.n on the mask boundary makes
  the corrected boundary flux zero, so only interior faces enter the
  Laplacian, and the solve stops at a relative residual below 1e-8. R5 is
  scored on the cell field v minus the face gradient of phi averaged to cells
  (one-sided at the boundary); averaging back to faces does not recover the
  projected fluxes exactly, so the divergence of that returned cell field,
  boundary flux included, is reported separately as `cell_divergence_ratio`
  (Dots finding 5). Nonconvergence is flagged, never hidden.
"""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import cg

from experiments.m10 import scenes
from experiments.s4 import methods as me
from experiments.s4 import pipeline as pl
from experiments.s4 import scoring as sc

REPEATS = 20
RESIDUAL = 1e-8


def _support(scene):
    d = np.asarray(scene["density"])
    return np.asarray(scene.get("valid_mask", np.ones(d.shape, dtype=bool)), dtype=bool)


def zero(v, m):
    return np.where(m[None, ..., None], 0., v)


def rotate(v, rng):
    mag = np.linalg.norm(v, axis=-1, keepdims=True)
    d = rng.normal(size=v.shape)
    return d/np.linalg.norm(d, axis=-1, keepdims=True)*mag


def derangement(n, rng):
    if n < 2:
        raise ValueError("a derangement needs two or more scenes")
    while True:
        p = rng.permutation(n)
        if (p != np.arange(n)).all():
            return p


def remove_divergence(v, m, dx):
    """One epoch: v (n, n, n, 3) on valid cells m; returns (v - grad phi, info)."""
    idx = -np.ones(m.shape, dtype=np.int64)
    idx[m] = np.arange(m.sum())
    rows, cols, vals = [], [], []
    b = np.zeros(int(m.sum()))
    for k in range(3):
        a = [slice(None)]*3
        c = [slice(None)]*3
        a[k] = slice(0, -1)
        c[k] = slice(1, None)
        a, c = tuple(a), tuple(c)
        both = m[a] & m[c]
        i, j = idx[a][both], idx[c][both]
        uf = (v[a][..., k][both] + v[c][..., k][both])/2
        # Flux leaves i and enters j.
        np.add.at(b, i, uf/dx)
        np.add.at(b, j, -uf/dx)
        w = np.full(len(i), 1/dx**2)
        rows += [i, j, i, j]
        cols += [i, j, j, i]
        vals += [w, w, -w, -w]
    n = len(b)
    L = coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))),
                   shape=(n, n)).tocsr()
    b -= b.mean()   # solvability of the pure Neumann problem
    phi, status = cg(L, -b, rtol=RESIDUAL, atol=0., maxiter=20*n)
    residual = float(np.linalg.norm(L@phi + b)/max(np.linalg.norm(b), 1e-300))
    full = np.zeros(m.shape)
    full[m] = phi
    grad = np.zeros(v.shape)
    for k in range(3):
        a = [slice(None)]*3
        c = [slice(None)]*3
        a[k] = slice(0, -1)
        c[k] = slice(1, None)
        a, c = tuple(a), tuple(c)
        both = m[a] & m[c]
        g = np.where(both, (full[c] - full[a])/dx, 0.)
        # Average the face gradients to cells (each cell's two faces; one at the boundary).
        num = np.zeros(m.shape)
        cnt = np.zeros(m.shape)
        num[a] += g
        cnt[a] += both
        num[c] += g
        cnt[c] += both
        grad[..., k] = np.where(cnt > 0, num/np.maximum(cnt, 1), 0.)
    out = np.where(m[..., None], v - grad, v)
    # Face divergence after correction, relative to before.
    after = np.zeros(n)
    for k in range(3):
        a = [slice(None)]*3
        c = [slice(None)]*3
        a[k] = slice(0, -1)
        c[k] = slice(1, None)
        a, c = tuple(a), tuple(c)
        both = m[a] & m[c]
        i, j = idx[a][both], idx[c][both]
        uf = (v[a][..., k][both] + v[c][..., k][both])/2 - (full[c][both] - full[a][both])/dx
        np.add.at(after, i, uf/dx)
        np.add.at(after, j, -uf/dx)
    before = cell_divergence(v, m, dx)
    after_cell = cell_divergence(out, m, dx)
    return out, dict(cg_status=int(status), converged=bool(status == 0 and residual < RESIDUAL),
                     residual=residual,
                     cell_divergence_ratio=float(np.linalg.norm(after_cell)
                                                 / max(np.linalg.norm(before), 1e-300)),
                     cell_divergence_before=float(np.linalg.norm(before)),
                     cell_divergence_after=float(np.linalg.norm(after_cell)),
                     face_divergence_after=float(np.linalg.norm(after - after.mean())
                                                 / max(np.linalg.norm(b), 1e-300)))


def cell_divergence(v, m, dx):
    """Finite-volume divergence of a cell field on the valid cells.

    Interior faces carry the mean of the two cells; a face on the mask
    boundary (or the grid edge) carries the boundary cell's normal velocity.
    """
    div = np.zeros(m.shape)
    for k in range(3):
        vk = np.where(m, v[..., k], 0.)
        pad_v = np.pad(vk, [(1, 1) if i == k else (0, 0) for i in range(3)])
        pad_m = np.pad(m, [(1, 1) if i == k else (0, 0) for i in range(3)])
        lo = [slice(None)]*3
        hi = [slice(None)]*3
        lo[k] = slice(0, -1)
        hi[k] = slice(1, None)
        a_v, b_v = pad_v[tuple(lo)], pad_v[tuple(hi)]
        a_m, b_m = pad_m[tuple(lo)], pad_m[tuple(hi)]
        # Face flux along +k between cells a (lower) and b (upper).
        flux = np.where(a_m & b_m, (a_v + b_v)/2, np.where(a_m, a_v, np.where(b_m, b_v, 0.)))
        up = [slice(None)]*3
        dn = [slice(None)]*3
        up[k] = slice(1, None)
        dn[k] = slice(0, -1)
        div += (flux[tuple(up)] - flux[tuple(dn)])/dx
    return div[m]


def solenoidal(scene):
    p = np.asarray(scene["positions"], dtype=float)
    dx = float(p[1] - p[0])
    m = _support(scene)
    v = np.asarray(scene["velocity"], dtype=float)
    out, info = [], []
    for e in range(len(v)):
        w, i = remove_divergence(v[e], m, dx)
        out.append(w)
        info.append(i)
    return np.asarray(out), info


def _velocity_record(obs, frozen, velocity):
    block = pl.velocity_block(dict(obs, velocity=velocity), frozen)
    eligible = [c for c in frozen if c["state"] == "eligible"]
    return np.array([[np.nan if block[c["key"]][f] is None else block[c["key"]][f]
                      for f in pl.VELOCITY_FEATURES] for c in eligible],
                    dtype=float).reshape(len(eligible), len(pl.VELOCITY_FEATURES))


def scene_variants(kind, seed, standard, donors, *, seed_rng, n=40):
    """Velocity-feature arrays per diagnostic for one scene.

    `donors` lists, per shuffle repeat, the same-kind scene seed whose velocity
    this scene receives (a derangement chosen across the set by the caller).
    """
    obs = me._observed(scenes.create_scene(kind, seed, n))
    frozen = pl.shared(obs, standard)
    v = np.asarray(obs["velocity"], dtype=float)
    m = _support(obs)
    rng = np.random.default_rng([seed_rng, seed])
    sol, info = solenoidal(obs)
    cache = {}
    shuffle = []
    for d in donors:
        if d not in cache:
            cache[d] = _velocity_record(obs, frozen, np.asarray(
                scenes.create_scene(kind, d, n)["velocity"], dtype=float))
        shuffle.append(cache[d])
    return dict(kind=kind, seed=seed,
                zero=_velocity_record(obs, frozen, zero(v, m)),
                divergence_removed=_velocity_record(obs, frozen, sol),
                divergence_info=info,
                rotation=[_velocity_record(obs, frozen, rotate(v, rng)) for _ in range(REPEATS)],
                shuffle=shuffle)


def largest_ratio(variants):
    """Where the returned-cell divergence ratio is largest: scene, epoch and both
    norms, to tell a small denominator from a large residual (Dots, 080eafa)."""
    best = None
    for v in variants:
        for e, i in enumerate(v["divergence_info"]):
            if best is None or i["cell_divergence_ratio"] > best["ratio"]:
                best = dict(kind=v["kind"], seed=v["seed"], epoch=e, ratio=i["cell_divergence_ratio"],
                            before_norm=i.get("cell_divergence_before"),
                            after_norm=i.get("cell_divergence_after"))
    return best


def solve_summary(variants):
    """The divergence-removed solves of a scene set, as reported beside the diagnostics."""
    infos = [i for v in variants for i in v["divergence_info"]]
    return dict(label="approximate cell-centred projection (amendment 1, section 2)",
                max_residual=max(i["residual"] for i in infos),
                max_face_divergence_after=max(i["face_divergence_after"] for i in infos),
                cell_divergence_ratio_max=max(i["cell_divergence_ratio"] for i in infos),
                cell_divergence_ratio_median=float(np.median([i["cell_divergence_ratio"] for i in infos])),
                at_max_ratio=largest_ratio(variants),
                nonconverged=[(v["seed"], e) for v in variants
                              for e, i in enumerate(v["divergence_info"]) if not i["converged"]])


def donor_table(seeds, rng):
    """Per repeat, a within-kind derangement: {seed: [donor seed per repeat]}."""
    out = {s: [] for _, s in seeds}
    for kind in dict.fromkeys(k for k, _ in seeds):
        group = [s for k, s in seeds if k == kind]
        for _ in range(REPEATS):
            p = derangement(len(group), rng)
            for s, j in zip(group, p):
                out[s].append(group[j])
    return out


def r5_with(records, fit, velocities):
    out = []
    for r, vel in zip(records, velocities):
        s, flagged = me.score(dict(r, velocity=vel), fit, "R5")
        out.append(me.scene_of(r, s, flagged))
    return out


def averaged_bootstrap(r4, variants, budget, draws, seed, alpha=.05):
    """Paired R5-variant minus R4, averaged over repeats inside each draw."""
    rng = np.random.default_rng(seed)
    kinds = [s.kind for s in r4]
    L, U = [], []
    for _ in range(draws):
        idx = sc.draw_indices(kinds, rng)
        rows = [sc.paired_draw(r4, r5, budget, idx) for r5 in variants]
        L.append(np.mean([x["L"] for x in rows]))
        U.append(np.mean([x["U"] for x in rows]))
    return dict(L=float(np.quantile(L, alpha/2)), U=float(np.quantile(U, 1 - alpha/2)), draws=draws)

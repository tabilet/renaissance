"""Revised flow detector: the archived M10 detector with S4-02 and S4-01 applied.

Changes from `experiments.m10.detect`, and nothing else:
- S4-02: velocity gradients, samples and face fluxes use the masked operators
  of `masked.py`; inputs may hold NaN or infinities outside the support. Every
  flux test is three-state, and an indeterminate candidate is kept but marked
  unassessable (never selectable).
- S4-01: tracks come from the exact assignment of `tracks.py`; ambiguous
  tracks are kept as unassessable first-epoch entries; parent links are tested
  at every epoch and boundary factor, including the parent flux at each epoch.
- Output IDs follow the canonical first-epoch key, so they do not depend on
  the order in which candidates are found.

The tracked object is a pattern ("pattern link"), not traced gas.
"""
from dataclasses import dataclass, asdict

import numpy as np
from scipy.ndimage import binary_closing, find_objects, label

from experiments.m10.detect import Config as ArchivedConfig, _frame_fit, _parent_basis
from experiments.s4 import masked as mk
from experiments.s4 import tracks as tk


@dataclass(frozen=True)
class FlowConfig(ArchivedConfig):
    w_min: float = mk.W_MIN
    parent_boundary_factors: tuple = (.85, 1., 1.15)


def read_scene(scene):
    """Grid, epochs and per-epoch support masks. Invalid samples are allowed."""
    p = np.asarray(scene["positions"], dtype=float)
    t = np.asarray(scene["times"], dtype=float)
    v = np.asarray(scene["velocity"], dtype=float)
    d = np.asarray(scene["density"], dtype=float)
    rho = np.asarray(scene.get("density_frames", np.broadcast_to(d, (len(t), *d.shape))),
                     dtype=float)
    if p.ndim != 1 or len(p) < 12 or not np.isfinite(p).all():
        raise ValueError("expected a uniform proper-coordinate grid with >=12 samples per axis")
    dp = np.diff(p)
    if not np.allclose(dp, dp[0]) or dp[0] <= 0:
        raise ValueError("expected uniform increasing coordinate axis")
    if d.shape != (len(p),)*3 or v.shape != (len(t), *d.shape, 3) or rho.shape != (len(t), *d.shape):
        raise ValueError("density or velocity shape does not match epochs/grid")
    if t.ndim != 1 or len(t) < 2 or not np.isfinite(t).all() or np.any(np.diff(t) <= 0):
        raise ValueError("need at least two increasing epochs")
    H = np.broadcast_to(np.asarray(scene.get("hubble_rate", 0.), dtype=float), t.shape)
    if not np.isfinite(H).all():
        raise ValueError("invalid Hubble rate")
    valid = scene.get("valid_mask")
    m = np.stack([mk.support(r, w, valid=valid, positive=(r,)) for r, w in zip(rho, v)])
    return p, float(dp[0]), t, v, rho, H, m


def _fill(a, m):
    """Zero-fill outside support so that no NaN reaches later arithmetic."""
    return np.where(m if a.ndim == m.ndim else m[..., None], a, 0.)


def _strain(v, m, dx, scale, H, cfg):
    J, ok = mk.velocity_gradient(v, m, dx, scale, H, cfg.w_min)
    J = np.where(ok[..., None, None], J, 0.)
    S, A = (J + J.swapaxes(-2, -1))/2, (J - J.swapaxes(-2, -1))/2
    return S, A, ok


def _candidates(p, dx, rho, v, m, H, cfg):
    found = []
    structure = np.ones((3, 3, 3), dtype=bool)
    xyz = np.stack(np.meshgrid(p, p, p, indexing="ij"), axis=-1)
    min_count = max(8, int(cfg.min_support_volume/dx**3))
    rho0 = _fill(rho, m)
    mean_density = rho[m].mean()
    for scale in cfg.scales:
        S, A, ok = _strain(v, m, dx, scale, H, cfg)
        vals, vecs = np.linalg.eigh(S)
        active = vals < -cfg.contraction_floor
        rank = active.sum(axis=-1)
        contraction = -np.minimum(vals, 0).sum(axis=-1)
        admissible = ok & (np.maximum(vals[..., -1], 0.) < cfg.expanding_fraction*contraction)
        admissible &= np.sqrt(np.sum(A*A, axis=(-2, -1))) <= cfg.vorticity_fraction*contraction
        admissible[:2] = admissible[-2:] = False
        admissible[:, :2] = admissible[:, -2:] = False
        admissible[:, :, :2] = admissible[:, :, -2:] = False
        for count in (1, 2, 3):
            core = (rank == count) & admissible
            cc, _ = label(binary_closing(core, structure=structure) | core, structure=structure)
            for n, box in enumerate(find_objects(cc), 1):
                if box is None:
                    continue
                use = (cc[box] == n) & core[box]
                if np.count_nonzero(use) < min_count:
                    continue
                indices = tuple(q + b.start for q, b in zip(np.nonzero(use), box))
                pts = np.column_stack([p[q] for q in indices])
                mean = S[indices].mean(axis=0)
                eig, basis = np.linalg.eigh(mean)
                if eig[count - 1] >= -.70*cfg.contraction_floor:
                    continue
                local = vecs[indices][..., :count]
                overlaps = np.einsum('ab,nac->nbc', basis[:, :count], local)
                coherence = np.mean(np.sum(overlaps**2, axis=(1, 2))/count)
                if coherence < cfg.gradient_coherence:
                    continue
                coord = pts@basis
                lo, hi = np.percentile(coord, [4, 96], axis=0)
                center = ((hi + lo)/2)@basis.T
                widths = np.maximum((hi - lo)/2, 1.5*dx)
                if count < 3 and np.min(widths[count:]) < cfg.elongated_axis_ratio*np.max(widths[:count]):
                    continue
                frame, fok = mk.sample(v, m, center[None], p, dx)
                frame = frame[0] + H*center
                density_mean = float(rho0[indices].mean())
                if fok[0]:
                    face = mk.surface(rho, v, m, p, dx, center, basis, widths, frame, H,
                                      cfg.flux_face_grid)
                    state = mk.flux_verdict(face, eig, widths, count, density_mean,
                                            flux_floor_fraction=cfg.flux_floor_fraction,
                                            outgoing_fraction=cfg.outgoing_fraction)
                else:
                    state = mk.INDETERMINATE
                if state == mk.FAIL:
                    continue
                rank_mask = np.zeros(rank.shape, dtype=bool)
                rank_mask[indices] = True
                coordinates = (xyz - center)@basis
                mask = rank_mask.copy() if count == 3 else ((coordinates/widths)**2).sum(axis=-1) <= 1
                found.append(dict(
                    axis_count=count, center=center, axes=basis, halfwidths=widths,
                    scale=float(scale), scales=[float(scale)], mask=mask, rank_mask=rank_mask,
                    component_volume=float(len(pts)*dx**3),
                    aperture_density_contrast=float(rho0[mask & m].mean()/mean_density - 1.)
                    if (mask & m).any() else float("nan"),
                    eigenvalues=eig, strain=mean, coherence=float(coherence),
                    frame_velocity=frame if fok[0] else np.full(3, np.nan), state=state,
                    strength=float(-eig[count - 1]), density_mean=density_mean))
    return _deduplicate(found, cfg)


def _deduplicate(candidates, cfg):
    # Archived order and rule; the representative keeps its own state.
    candidates.sort(key=lambda o: (-o["strength"], o["scale"], *o["center"]))
    distinct = []
    for obj in candidates:
        siblings = [o for o in distinct if o["axis_count"] == obj["axis_count"]
                    and tk.orientation(o["axes"], obj["axes"], obj["axis_count"]) >= cfg.time_orientation]
        dup = next((o for o in siblings if
                    np.count_nonzero(o["mask"] & obj["mask"])
                    / max(1, np.count_nonzero(o["mask"] | obj["mask"])) >= cfg.duplicate_iou), None)
        if dup is None:
            distinct.append(obj)
        else:
            dup["scales"] = sorted(set(dup["scales"] + obj["scales"]))
    return distinct


def _tracked_state(track, p, dx, rho, v, m, H, t, cfg):
    motion = _frame_fit(track, t)
    faces, states = [], [a["state"] for a in track]
    for a, d, w, mm, h in zip(track, rho, v, m, H):
        face = mk.surface(d, w, mm, p, dx, a["center"], a["axes"], a["halfwidths"], motion, h,
                          cfg.flux_face_grid)
        faces.append(face)
        states.append(mk.flux_verdict(face, a["eigenvalues"], a["halfwidths"], a["axis_count"],
                                      a["density_mean"], flux_floor_fraction=cfg.flux_floor_fraction,
                                      outgoing_fraction=cfg.outgoing_fraction))
    return mk.kleene_and(states), motion, faces


def _parent_flux_state(child_track, parent_track, parent_motion, factor, p, dx, rho, v, m, H, cfg):
    """Three-state archived `_parent_flux`, at every epoch, child widths x factor."""
    states = []
    xyz_axis = p
    for child, pobj, d, w, mm, h in zip(child_track, parent_track, rho, v, m, H):
        basis = _parent_basis(pobj, child)
        if basis is None:
            return mk.FAIL
        ix = np.nonzero(child["rank_mask"])
        pts = np.column_stack([xyz_axis[q] for q in ix])
        projected = (pts - child["center"])@basis
        widths = np.maximum(np.percentile(np.abs(projected), 92, axis=0), 1.5*dx)*factor
        face = mk.surface(d, w, mm, p, dx, child["center"], basis, widths, parent_motion, h,
                          cfg.flux_face_grid)
        axis = pobj["axis_count"]
        compression = -basis[:, axis]@child["strain"]@basis[:, axis]
        if compression < .70*cfg.contraction_floor:
            return mk.FAIL
        if not (face["coverage"][axis] >= 1.).all():
            states.append(mk.INDETERMINATE)
            continue
        minimum = cfg.flux_floor_fraction*compression*(4*np.prod(widths))*child["density_mean"]
        states.append(mk.PASS if np.min(face["signed"][axis]) >= minimum else mk.FAIL)
    return mk.kleene_and(states)


def detect(scene, config=FlowConfig()):
    """Persistent candidates with three-state verdicts and per-epoch parent links."""
    p, dx, t, v, rho, H, m = read_scene(scene)
    by_epoch = [_candidates(p, dx, d, w, mm, h, config) for d, w, mm, h in zip(rho, v, m, H)]
    result = tk.assign(by_epoch, dx)
    keyed = {tk.object_key(e, o): o for e, objs in enumerate(by_epoch) for o in objs}
    xyz = np.stack(np.meshgrid(p, p, p, indexing="ij"), axis=-1)
    output, members = [], {}
    for first in sorted(result.by_first):
        tr = result.by_first[first]
        if tr["state"] == "ambiguous":
            obj = dict(keyed[first], state="ambiguous", persistence=None,
                       ambiguous_alternatives=len(tr.get("alternatives", [])))
            output.append(obj)
            continue
        if tr["persistence"] != len(t):
            continue
        chain = [keyed[k] for k in tr["members"]]
        state, motion, faces = _tracked_state(chain, p, dx, rho, v, m, H, t, config)
        if state == mk.FAIL:
            continue
        obj = dict(chain[0])
        obj.update(state=state, persistence=len(chain), tracked_frame_velocity=motion,
                   epoch_centers=np.array([a["center"] for a in chain]),
                   face_flux_tracked=np.array([f["signed"] for f in faces]),
                   face_coverage_tracked=np.array([f["coverage"] for f in faces]))
        output.append(obj)
        members[len(output) - 1] = chain
    for i, obj in enumerate(output):
        obj["id"] = i
        obj["parent_id"] = None
        obj["parent_state"] = None
    linkable = {i: dict(axis_count=output[i]["axis_count"], members=[
        dict(center=a["center"], axes=a["axes"], halfwidths=a["halfwidths"], points=xyz[a["mask"]])
        for a in chain]) for i, chain in members.items()}

    def extra(cid, pid, factor):
        if output[cid]["state"] != mk.PASS or output[pid]["state"] != mk.PASS:
            return mk.INDETERMINATE
        return _parent_flux_state(members[cid], members[pid], output[pid]["tracked_frame_velocity"],
                                  factor, p, dx, rho, v, m, H, config)
    rules = tk.TrackRules(parent_overlap=config.parent_overlap,
                          parent_orientation=config.parent_orientation,
                          parent_extent_slack=config.parent_extent_slack,
                          boundary_factors=config.parent_boundary_factors)
    links = tk.parent_links(linkable, rules, extra)
    for cid, link in links.items():
        output[cid]["parent_state"] = link["state"]
        output[cid]["parent_id"] = link["parent"] if link["state"] == "linked" else None
    return output


def selectable(obj):
    return obj.get("state") == mk.PASS


def describe(config=FlowConfig()):
    return asdict(config)

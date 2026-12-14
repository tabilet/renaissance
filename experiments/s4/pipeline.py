"""S4-03: the shared velocity-free pipeline (R4) and R5's velocity block.

Shared stages (plan §4.1), each run once per scene, reading no velocity:
1. density-Hessian proposals per early epoch at scales 0.045, 0.075, 0.115,
   on the masked derivatives of S4-02;
2. preliminary deduplication per epoch: order by the standardized single-epoch
   density rank, the largest-magnitude eigenvalue of the candidate's mean
   Hessian at its own scale (ties by scale, then centre); merge same axis
   count, orientation >= 0.72 and mask IoU >= 0.23;
3. exact tracking (S4-01) of every deduplicated proposal; a candidate is a
   track named by its first-epoch member; ambiguous tracks are kept, labelled
   and never selectable;
4. all-epoch eligibility: the shape lies inside the support and its density
   features are defined (W >= w_min) at every early epoch;
5. features (shape, density, temporal, exploratory tide proxy);
6. a frozen candidate list.

R5's velocity block is computed afterwards on that frozen list. Missing velocity
features give u = 0 and a flag; nothing is ever removed for missing velocity.

Interpretations recorded for review:
- the Hessian at a scale is the central difference of the masked Gaussian
  gradient, valid where the gradient is defined at the point and both
  neighbours along each axis; eigenvalues are scale-normalized (scale^2 x);
- where a track has no member at an epoch, its region there is its last
  member's footprint (for eligibility and temporal features);
- a partial or single-epoch track is a candidate (persistence < 1 is a
  feature), as the plan makes every first-epoch proposal a track.
"""
from dataclasses import asdict, dataclass

import numpy as np
from scipy.ndimage import binary_closing, find_objects, label

from experiments.m10.evaluate import _tide_proxy
from experiments.s4 import masked as mk
from experiments.s4 import tracks as tk

R4_FEATURES = ("density", "hessian_strength", "rank1", "rank2", "rank3", "log_volume",
               "anisotropy", "growth", "centroid_speed", "persistence", "tide")
SHAPE_ONLY = ("density", "hessian_strength", "rank1", "rank2", "rank3", "log_volume", "anisotropy")
VELOCITY_FEATURES = ("flux_net", "contraction", "frame_speed")


@dataclass(frozen=True)
class PipelineConfig:
    scales: tuple = (.045, .075, .115)
    hessian_floor: float = .10        # scale-normalized |eigenvalue| for an active axis
    expanding_fraction: float = .40
    min_support_volume: float = .003
    coherence: float = .70
    elongated_axis_ratio: float = 1.55
    duplicate_iou: float = .23
    duplicate_orientation: float = .72
    w_min: float = mk.W_MIN
    face_grid: int = 7


def density_input(scene):
    """Grid, epochs, densities and density-only supports. Velocity is not read."""
    p = np.asarray(scene["positions"], dtype=float)
    t = np.asarray(scene["times"], dtype=float)
    d = np.asarray(scene["density"], dtype=float)
    rho = np.asarray(scene.get("density_frames", np.broadcast_to(d, (len(t), *d.shape))), dtype=float)
    valid = scene.get("valid_mask")
    m = np.stack([mk.support(r, valid=valid, positive=(r,)) for r in rho])
    return p, float(p[1] - p[0]), t, rho, m


def hessian(rho, m, dx, scale, w_min):
    d = mk.MaskedDerivative(m, scale/dx, w_min)
    g = d.gradient(rho, dx)
    ok = d.ok.copy()
    H = np.zeros((*m.shape, 3, 3))
    okH = ok.copy()
    for k in range(3):
        fwd = np.roll(g, -1, axis=k)
        bwd = np.roll(g, 1, axis=k)
        okk = np.roll(ok, -1, axis=k) & np.roll(ok, 1, axis=k)
        edge = [slice(None)]*3
        edge[k] = 0
        okk[tuple(edge)] = False
        edge[k] = -1
        okk[tuple(edge)] = False
        okH &= okk
        H[..., :, k] = (fwd - bwd)/(2*dx)
    H = np.where(okH[..., None, None], (H + H.swapaxes(-1, -2))/2, 0.)
    return H*scale**2, okH


def proposals(rho, m, p, dx, cfg):
    """Density-Hessian candidates at one epoch, across scales (stage 1)."""
    found = []
    structure = np.ones((3, 3, 3), dtype=bool)
    xyz = np.stack(np.meshgrid(p, p, p, indexing="ij"), axis=-1)
    min_count = max(8, int(cfg.min_support_volume/dx**3))
    for scale in cfg.scales:
        H, ok = hessian(rho, m, dx, scale, cfg.w_min)
        vals, vecs = np.linalg.eigh(H)
        rank = (vals < -cfg.hessian_floor).sum(axis=-1)
        negative = -np.minimum(vals, 0).sum(axis=-1)
        admissible = ok & (np.maximum(vals[..., -1], 0.) < cfg.expanding_fraction*negative)
        for count in (1, 2, 3):
            core = (rank == count) & admissible
            cc, _ = label(binary_closing(core, structure=structure) | core, structure=structure)
            for n, box in enumerate(find_objects(cc), 1):
                if box is None:
                    continue
                use = (cc[box] == n) & core[box]
                if np.count_nonzero(use) < min_count:
                    continue
                idx = tuple(q + b.start for q, b in zip(np.nonzero(use), box))
                pts = np.column_stack([p[q] for q in idx])
                mean = H[idx].mean(axis=0)
                eig, basis = np.linalg.eigh(mean)
                if eig[count - 1] >= -.70*cfg.hessian_floor:
                    continue
                local = vecs[idx][..., :count]
                overlaps = np.einsum('ab,nac->nbc', basis[:, :count], local)
                coherence = np.mean(np.sum(overlaps**2, axis=(1, 2))/count)
                if coherence < cfg.coherence:
                    continue
                coord = pts@basis
                lo, hi = np.percentile(coord, [4, 96], axis=0)
                center = ((hi + lo)/2)@basis.T
                widths = np.maximum((hi - lo)/2, 1.5*dx)
                if count < 3 and np.min(widths[count:]) < cfg.elongated_axis_ratio*np.max(widths[:count]):
                    continue
                rank_mask = np.zeros(m.shape, dtype=bool)
                rank_mask[idx] = True
                local_c = (xyz - center)@basis
                mask = rank_mask.copy() if count == 3 else ((local_c/widths)**2).sum(axis=-1) <= 1
                found.append(dict(axis_count=count, center=center, axes=basis, halfwidths=widths,
                                  scale=float(scale), scales=[float(scale)], mask=mask,
                                  eigenvalues=eig, strength=float(-eig[count - 1]),
                                  rank_strength=float(np.max(np.abs(eig))),
                                  coherence=float(coherence)))
    return found


def deduplicate(cands, standard, cfg):
    """Stage 2: standardized single-epoch rank, then the detector merge rule.

    The rank statistic is `rank_strength` (plan §4.1: the largest-magnitude
    Hessian eigenvalue); `strength`, the weakest active eigenvalue, stays the
    axis gate and the hessian_strength feature.
    """
    def z(c):
        mu, sd = standard.get(str(c["scale"]), (0., 1.))
        return (c["rank_strength"] - mu)/sd
    order = sorted(cands, key=lambda c: (-z(c), c["scale"], *c["center"]))
    kept = []
    for c in order:
        c["rank_z"] = float(z(c))
        dup = None
        for k in kept:
            if k["axis_count"] != c["axis_count"]:
                continue
            if tk.orientation(k["axes"], c["axes"], c["axis_count"]) < cfg.duplicate_orientation:
                continue
            inter = np.count_nonzero(k["mask"] & c["mask"])
            if inter/max(1, np.count_nonzero(k["mask"] | c["mask"])) >= cfg.duplicate_iou:
                dup = k
                break
        if dup is None:
            kept.append(c)
        else:
            dup["scales"] = sorted(set(dup["scales"] + c["scales"]))
    return kept


def _region(members, t):
    """Footprint at epoch t: the member's if present, else the last earlier member's."""
    last = None
    for i in range(t + 1):
        if i < len(members) and members[i] is not None:
            last = members[i]
    return last


def shared(scene, standard=None, cfg=PipelineConfig(), collect=None):
    """Stages 1 to 6; returns the frozen candidate list for one scene.

    `collect`, if a dict, receives the raw stage-2 rank statistic per scale
    (used to fit the stage-2 standardization on development scenes).
    """
    standard = standard or {}
    p, dx, t, rho, m = density_input(scene)
    raw = [proposals(r, mm, p, dx, cfg) for r, mm in zip(rho, m)]
    if collect is not None:
        for c in (c for epoch in raw for c in epoch):
            collect.setdefault(str(c["scale"]), []).append(c["rank_strength"])
    by_epoch = [deduplicate(list(c), standard, cfg) for c in raw]
    result = tk.assign(by_epoch, dx)
    keyed = {tk.object_key(e, o): o for e, objs in enumerate(by_epoch) for o in objs}
    smooth = {}
    xyz = np.stack(np.meshgrid(p, p, p, indexing="ij"), axis=-1)
    tide = _tide_proxy(np.where(m[0], rho[0], 0.), m[0])
    mean_rho = [float(r[mm].mean()) for r, mm in zip(rho, m)]
    T = len(t)
    out = []
    for first in sorted(result.by_first):
        tr = result.by_first[first]
        head = keyed[first]
        cand = dict(key=first, axis_count=head["axis_count"], center=head["center"],
                    axes=head["axes"], halfwidths=head["halfwidths"], scale=head["scale"],
                    mask=head["mask"], state=None, features=None, first_frame=None)
        if tr["state"] == "ambiguous":
            cand["state"] = "ambiguous"
            out.append(cand)
            continue
        members = [None]*T
        for k in tr["members"]:
            members[k[0]] = keyed[k]
        cand["members"] = [None if a is None else dict(center=a["center"], axes=a["axes"],
                                                       halfwidths=a["halfwidths"], mask=a["mask"])
                           for a in members]
        regions = [_region(members, e)["mask"] for e in range(T)]
        defined = True
        values, centroids = [], []
        shape = dict(hessian_strength=head["strength"],
                     rank1=float(head["axis_count"] == 1), rank2=float(head["axis_count"] == 2),
                     rank3=float(head["axis_count"] == 3),
                     log_volume=float(np.log(np.prod(head["halfwidths"]))),
                     anisotropy=float(np.log(np.max(head["halfwidths"])/np.min(head["halfwidths"]))))
        for e in range(T):
            key = (e, head["scale"])
            if key not in smooth:
                smooth[key] = mk.masked_smooth(rho[e], m[e], head["scale"]/dx, cfg.w_min)
            s, ok = smooth[key]
            reg = regions[e]
            if not reg.any() or not ok[reg].all():
                defined = False
                break
            values.append(float(s[reg].mean()))
            if e == 0:
                # First-frame shape features (control R2 reads only these).
                cand["first_frame"] = dict(shape, density=values[0]/mean_rho[0] - 1.)
            w = s[reg]
            centroids.append((xyz[reg]*w[:, None]).sum(axis=0)/w.sum())
        if not defined:
            cand["state"] = "ineligible"
            out.append(cand)
            continue
        persistence = len(tr["members"])
        x = t - t.mean()
        cen = np.array(centroids)
        speed = float(np.linalg.norm((x[:, None]*(cen - cen.mean(0))).sum(0)/np.dot(x, x)))
        growth = float(np.polyfit(t, np.log(np.maximum(values, 1e-300)), 1)[0])
        gi = tuple(int(np.argmin(np.abs(p - c))) for c in head["center"])
        f = dict(cand["first_frame"], growth=growth, centroid_speed=speed,
                 persistence=persistence/T, tide=float(tide[gi]))
        cand.update(state="eligible", features=f, persistence=persistence)
        out.append(cand)
    return out


def first_frame(scene, standard=None, cfg=PipelineConfig()):
    """Control R2: candidates, eligibility and features from the first epoch alone.

    Reads only the first density frame (and the validity mask): later frames,
    tracking and velocity cannot change this list (Dots finding 4).
    """
    standard = standard or {}
    p = np.asarray(scene["positions"], dtype=float)
    dx = float(p[1] - p[0])
    frames = scene.get("density_frames")
    rho = np.asarray(frames[0] if frames is not None else scene["density"], dtype=float)
    m = mk.support(rho, valid=scene.get("valid_mask"), positive=(rho,))
    cands = deduplicate(proposals(rho, m, p, dx, cfg), standard, cfg)
    mean_rho = float(rho[m].mean())
    out = []
    for c in sorted(cands, key=lambda c: tk.object_key(0, c)):
        s, ok = mk.masked_smooth(rho, m, c["scale"]/dx, cfg.w_min)
        reg = c["mask"]
        row = dict(key=tk.object_key(0, c), axis_count=c["axis_count"], mask=reg, features=None,
                   state="ineligible")
        if reg.any() and ok[reg].all():
            row["state"] = "eligible"
            row["features"] = dict(
                density=float(s[reg].mean())/mean_rho - 1., hessian_strength=c["strength"],
                rank1=float(c["axis_count"] == 1), rank2=float(c["axis_count"] == 2),
                rank3=float(c["axis_count"] == 3),
                log_volume=float(np.log(np.prod(c["halfwidths"]))),
                anisotropy=float(np.log(np.max(c["halfwidths"])/np.min(c["halfwidths"]))))
        out.append(row)
    return out


def _fit_motion(cand, t):
    pts = [(tt, mbr["center"]) for tt, mbr in zip(t, cand["members"]) if mbr is not None]
    if len(pts) < 2:
        return None
    tt = np.array([a for a, _ in pts])
    cc = np.array([b for _, b in pts])
    x = tt - tt.mean()
    return (x[:, None]*(cc - cc.mean(0))).sum(0)/np.dot(x, x)


FRAMES = ("fitted", "zero", "true")


def velocity_block(scene, frozen, cfg=PipelineConfig(), *, frame_mode="fitted", drift=None,
                   boundary_factor=1.):
    """R5's raw velocity features on the frozen list; None where not measurable.

    The primary configuration (plan §6.3) is the fitted moving frame and boundary
    factor 1. The sensitivity grid changes only these: `frame_mode` "zero" uses a
    frame at rest and "true" the known synthetic drift `drift` (for the face flux
    and as the reference of the frame speed); `boundary_factor` scales the
    half-widths of the faces over which the flux is measured.
    """
    if frame_mode not in FRAMES:
        raise ValueError(frame_mode)
    if frame_mode == "true" and drift is None:
        raise ValueError("the true-drift frame needs the drift")
    p, dx, t, rho, m_rho = density_input(scene)
    v = np.asarray(scene["velocity"], dtype=float)
    H = np.broadcast_to(np.asarray(scene.get("hubble_rate", 0.), dtype=float), t.shape)
    m = np.stack([mm & np.isfinite(w).all(axis=-1) for mm, w in zip(m_rho, v)])
    grads = {}
    out = {}
    for cand in frozen:
        if cand["state"] != "eligible":
            continue
        motion = _fit_motion(cand, t)
        if frame_mode == "zero":
            motion = np.zeros(3)
        elif frame_mode == "true":
            motion = np.asarray(drift, dtype=float)
        feats = dict(flux_net=None, contraction=None, frame_speed=None)
        # Face flux: net inflow rate over all six faces, mean over member epochs.
        rates = []
        for e, mbr in enumerate(cand["members"]):
            if mbr is None:
                continue
            frame = motion
            if frame is None:
                s, ok = mk.sample(v[e], m[e], mbr["center"][None], p, dx)
                if not ok[0]:
                    rates = None
                    break
                frame = s[0]
            widths = mbr["halfwidths"] if boundary_factor == 1. else \
                np.asarray(mbr["halfwidths"])*boundary_factor
            face = mk.surface(rho[e], v[e], m[e], p, dx, mbr["center"], mbr["axes"],
                              widths, frame, H[e], cfg.face_grid)
            dens, okd = mk.sample(rho[e], m[e], mbr["center"][None], p, dx)
            if not (face["coverage"] >= 1).all() or not okd[0]:
                rates = None
                break
            rates.append(float(face["signed"].sum()/(dens[0]*8*np.prod(widths))))
        if rates:
            feats["flux_net"] = float(np.mean(rates))
        # Contraction along the shape's compressed axes, first epoch, candidate scale.
        key = (0, cand["scale"])
        if key not in grads:
            grads[key] = mk.velocity_gradient(v[0], m[0], dx, cand["scale"], H[0], cfg.w_min)
        J, ok = grads[key]
        reg = cand["mask"]
        if reg.any() and ok[reg].all():
            S = J[reg].mean(axis=0)
            S = (S + S.T)/2
            a = cand["axes"][:, :cand["axis_count"]]
            feats["contraction"] = float(-np.mean([a[:, i]@S@a[:, i] for i in range(a.shape[1])]))
        # Frame velocity relative to the pattern motion.
        if motion is not None and reg.any() and m[0][reg].all():
            feats["frame_speed"] = float(np.linalg.norm(v[0][reg].mean(axis=0) - motion))
        out[cand["key"]] = feats
    return out


def describe(cfg=PipelineConfig()):
    return asdict(cfg)

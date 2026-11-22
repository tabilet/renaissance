"""Velocity-first M10 geometry, moving-face flux and nesting detector.

Input metadata used: proper-coordinate grid, density/velocity samples, epochs,
and optional Hubble rate for peculiar velocity inputs. Truth and analytic
pattern-motion fields are never read. Objects are Eulerian, not tracked gas.
"""
from dataclasses import dataclass
from itertools import product

import numpy as np
from scipy.ndimage import (binary_closing, find_objects, gaussian_filter, label,
                           map_coordinates)


@dataclass(frozen=True)
class Config:
    # Gaussian standard deviations, in input length units, not aperture radii.
    scales: tuple = (.045, .075, .115)
    contraction_floor: float = .28
    expanding_fraction: float = .40
    vorticity_fraction: float = 1.20
    min_support_volume: float = .003
    gradient_coherence: float = .70
    flux_floor_fraction: float = .18
    outgoing_fraction: float = .50
    duplicate_iou: float = .23
    time_center_fraction: float = .40
    time_orientation: float = .72
    parent_overlap: float = .18
    parent_orientation: float = .65
    parent_extent_slack: float = .12
    flux_face_grid: int = 7
    elongated_axis_ratio: float = 1.55
    boundary_factors: tuple = (.85, 1.15)
    minimum_face_coverage: float = .70


def proper_gradient(v, dx, scale, hubble=0.):
    """Gaussian derivative of input velocities in proper spatial coordinates."""
    width = scale / dx
    grad = np.empty((*v.shape[:-1], 3, 3))
    for i, j in product(range(3), repeat=2):
        order = [0, 0, 0]
        order[j] = 1
        grad[..., i, j] = gaussian_filter(v[..., i], width, order=order, mode="nearest")/dx
    grad += hubble*np.eye(3)
    return grad


def _input(scene):
    p = np.asarray(scene["positions"], dtype=float)
    t = np.asarray(scene["times"], dtype=float)
    v = np.asarray(scene["velocity"], dtype=float)
    d = np.asarray(scene["density"], dtype=float)
    rho = np.asarray(scene.get("density_frames", np.broadcast_to(d, (len(t), *d.shape))), dtype=float)
    if p.ndim != 1 or len(p) < 12 or not np.isfinite(p).all():
        raise ValueError("expected a uniform proper-coordinate grid with ≥12 samples per axis")
    dp = np.diff(p)
    if not np.allclose(dp, dp[0]) or dp[0] <= 0:
        raise ValueError("expected uniform increasing coordinate axis")
    if d.shape != (len(p),)*3 or v.shape != (len(t), *d.shape, 3) or rho.shape != (len(t), *d.shape):
        raise ValueError("density or velocity shape does not match epochs/grid")
    if t.ndim != 1 or len(t) < 2 or not np.isfinite(t).all() or np.any(np.diff(t) <= 0):
        raise ValueError("need at least two increasing epochs")
    if np.any(rho <= 0) or not np.isfinite(rho).all() or not np.isfinite(v).all():
        raise ValueError("invalid density or velocity samples")
    H = np.broadcast_to(np.asarray(scene.get("hubble_rate", 0.), dtype=float), t.shape)
    if not np.isfinite(H).all():
        raise ValueError("invalid Hubble rate")
    return p, float(dp[0]), t, v, rho, H


def _sample(field, flat, p, dx):
    index = ((flat-p[0])/dx).T
    if field.ndim == 3:
        return map_coordinates(field, index, order=1, mode="nearest", prefilter=False)
    return np.stack([_sample(field[..., i], flat, p, dx) for i in range(3)], axis=-1)


def _surface(rho, vel, p, dx, center, basis, widths, frame, H, config):
    """Signed face mass flux on an oriented rigid local aperture."""
    s = np.linspace(-1, 1, 2*config.flux_face_grid+1)[1::2]
    a, b = np.meshgrid(s, s, indexing="ij")
    signed, positive, negative = np.empty((3, 2)), np.empty((3, 2)), np.empty((3, 2))
    for i in range(3):
        tangent = [j for j in range(3) if j != i]
        da, db = (widths[j] for j in tangent)
        face_area_element = 4*da*db / a.size
        plane = center + (a[..., None]*da*basis[:, tangent[0]]
                          + b[..., None]*db*basis[:, tangent[1]]).reshape(-1, 3)
        for side, sign in enumerate((-1, 1)):
            xyz = plane + sign*widths[i]*basis[:, i]
            valid = np.all((xyz >= p[0]) & (xyz <= p[-1]), axis=1)
            if valid.mean() < config.minimum_face_coverage:
                signed[i, side] = positive[i, side] = negative[i, side] = np.nan
                continue
            xyz = xyz[valid]
            dv = _sample(vel, xyz, p, dx) + H*xyz - frame
            flux = -sign*(dv@basis[:, i])*_sample(rho, xyz, p, dx)*face_area_element
            signed[i, side] = flux.sum()
            positive[i, side] = np.maximum(flux, 0.).sum()
            negative[i, side] = np.maximum(-flux, 0.).sum()
    return signed, positive, negative


def _frame_at(center, v, p, dx, H):
    return _sample(v, center[None], p, dx)[0] + H*center


def _orientation(b1, b2, count):
    # Smallest singular value is the cosine of the largest principal angle.
    return float(np.linalg.svd(b1[:, :count].T@b2[:, :count], compute_uv=False)[-1])


def _iou(a, b):
    return float(np.count_nonzero(a & b)/max(1, np.count_nonzero(a | b)))


def _candidates(p, dx, rho, v, H, config):
    all_candidates = []
    structure = np.ones((3,3,3), dtype=bool)
    xyz = np.stack(np.meshgrid(p, p, p, indexing="ij"), axis=-1)
    min_count = max(8, int(config.min_support_volume/dx**3))
    for scale in config.scales:
        J = proper_gradient(v, dx, scale, H)
        S, A = (J+J.swapaxes(-2, -1))/2, (J-J.swapaxes(-2, -1))/2
        vals, vecs = np.linalg.eigh(S)
        active = vals < -config.contraction_floor
        rank = active.sum(axis=-1)
        contraction = -np.minimum(vals, 0).sum(axis=-1)
        admissible = (np.maximum(vals[..., -1], 0.) < config.expanding_fraction*contraction)
        admissible &= (np.sqrt(np.sum(A*A, axis=(-2, -1))) <= config.vorticity_fraction*contraction)
        admissible[:2] = admissible[-2:] = False
        admissible[:, :2] = admissible[:, -2:] = False
        admissible[:, :, :2] = admissible[:, :, -2:] = False
        for count in (1, 2, 3):
            core = (rank == count) & admissible
            # Only fill one-voxel digital gaps; do not use higher-rank voxels
            # to make a weak parent pass the exclusive-support gate.
            cc, _ = label(binary_closing(core, structure=structure) | core, structure=structure)
            for n, box in enumerate(find_objects(cc), 1):
                if box is None:
                    continue
                use = (cc[box] == n) & core[box]
                if np.count_nonzero(use) < min_count:
                    continue
                indices = tuple(q+b.start for q, b in zip(np.nonzero(use), box))
                pts = np.column_stack([p[q] for q in indices])
                mean = S[indices].mean(axis=0)
                eig, basis = np.linalg.eigh(mean)
                if eig[count-1] >= -.70*config.contraction_floor:
                    continue
                local = vecs[indices][..., :count]
                overlaps = np.einsum('ab,nac->nbc', basis[:, :count], local)
                coherence = np.mean(np.sum(overlaps**2, axis=(1,2))/count)
                if coherence < config.gradient_coherence:
                    continue
                coord = pts@basis
                lo, hi = np.percentile(coord, [4, 96], axis=0)
                center = ((hi+lo)/2) @ basis.T
                widths = np.maximum((hi-lo)/2, 1.5*dx)
                if count < 3 and np.min(widths[count:]) < config.elongated_axis_ratio*np.max(widths[:count]):
                    continue
                # A centroid of an annular parent can be inside a child, which
                # is legitimate. Aperture faces measure the parent edges.
                frame = _frame_at(center, v, p, dx, H)
                face, inward, outward = _surface(rho, v, p, dx, center, basis, widths, frame, H, config)
                if not _passes_flux(face, inward, outward, eig, widths, count, rho[indices].mean(), config):
                    continue
                rank_mask = np.zeros(rank.shape, dtype=bool)
                rank_mask[indices] = True
                # The measured ellipsoidal footprint may contain authentic
                # higher-rank inner structure. Keep support (minimum local
                # rank evidence) and footprint distinct.
                coordinates = (xyz-center)@basis
                mask = rank_mask.copy() if count == 3 else ((coordinates/widths)**2).sum(axis=-1) <= 1
                all_candidates.append(dict(
                    axis_count=count, center=center, axes=basis, halfwidths=widths, scale=float(scale),
                    scales=[float(scale)], mask=mask, rank_mask=rank_mask,
                    component_volume=float(len(pts)*dx**3),
                    aperture_density_contrast=float(rho[mask].mean()/rho.mean()-1.),
                    eigenvalues=eig, strain=mean, coherence=float(coherence), frame_velocity=frame,
                    strength=float(-eig[count-1]), density_mean=float(rho[indices].mean()),
                ))
    return _deduplicate(all_candidates, config)


def _passes_flux(face, inward, outward, eig, widths, count, density, config):
    if not np.isfinite(face[:count]).all():
        return False
    area = 4*np.prod(widths)/widths
    expected = config.flux_floor_fraction * np.abs(eig[:count])*widths[:count]*area[:count]*density
    # Both opposing active faces must converge; the boundary need not have
    # equal opposite-side rates or be closed in each tangential direction.
    if np.any(face[:count] < expected[:, None]):
        return False
    incoming = np.nansum(inward)
    return bool(np.nansum(outward) <= config.outgoing_fraction*incoming)


def _deduplicate(candidates, config):
    # Stronger compression first, deterministic tie-break on scale and center.
    candidates.sort(key=lambda o: (-o["strength"], o["scale"], *o["center"]))
    distinct = []
    for obj in candidates:
        siblings = [o for o in distinct if o["axis_count"] == obj["axis_count"]
                    and _orientation(o["axes"], obj["axes"], obj["axis_count"]) >= config.time_orientation]
        duplicate = next((o for o in siblings if _iou(o["mask"], obj["mask"]) >= config.duplicate_iou), None)
        if duplicate is None:
            distinct.append(obj)
        else:
            duplicate["scales"] = sorted(set(duplicate["scales"] + obj["scales"]))
    return distinct


def _tracks(by_time, config, dx):
    tracks = []
    used = [set() for _ in by_time]
    for key, first in enumerate(by_time[0]):
        track = [first]
        for t in range(1, len(by_time)):
            prev = track[-1]
            scores = []
            for i, obj in enumerate(by_time[t]):
                if i in used[t] or obj["axis_count"] != prev["axis_count"]:
                    continue
                c = obj["axis_count"]
                distance = np.linalg.norm(obj["center"]-prev["center"])
                allowable = np.maximum(3*dx, config.time_center_fraction*np.linalg.norm(prev["halfwidths"]))
                orient = _orientation(obj["axes"], prev["axes"], c)
                if distance <= allowable and orient >= config.time_orientation:
                    scores.append((distance/allowable + 1-orient, i))
            if not scores:
                break
            i = min(scores)[1]
            track.append(by_time[t][i])
        if len(track) == len(by_time):
            # Claim only fully supported tracks; shorter associations cannot
            # consume the detection belonging to a later persistent track.
            for t, obj in enumerate(track[1:], 1):
                used[t].add(next(i for i, a in enumerate(by_time[t]) if a is obj))
            tracks.append(track)
    return tracks


def _frame_fit(track, time):
    centers = np.array([o["center"] for o in track])
    x = time-time.mean()
    return np.sum(x[:, None]*(centers-centers.mean(axis=0)), axis=0)/np.dot(x, x)


def _parent_basis(parent, child):
    if parent["axis_count"] == 2:
        return parent["axes"]  # last axis is the parent filament spine
    normal = parent["axes"][:, 0]
    spine = child["axes"][:, 2]
    spine = spine - (spine@normal)*normal
    if np.linalg.norm(spine) < 1e-10:
        return None
    spine /= np.linalg.norm(spine)
    cross_spine = np.cross(normal, spine)
    return np.column_stack((normal, cross_spine, spine))


def _parent_flux(parent, child_track, parent_track, p, dx, rho, velocity, H, config):
    """Audit the added contraction axis in the translating parent frame."""
    rows, bounds = [], []
    for child, pobj, d, flow, h in zip(child_track, parent_track, rho, velocity, H):
        basis = _parent_basis(pobj, child)
        if basis is None:
            return None
        ix = np.nonzero(child["rank_mask"])
        pts = np.column_stack([p[q] for q in ix])
        projected = (pts-child["center"]) @ basis
        widths = np.maximum(np.percentile(np.abs(projected), 92, axis=0), 1.5*dx)
        frame = parent["tracked_frame_velocity"]
        faces, _, _ = _surface(d, flow, p, dx, child["center"], basis, widths, frame, h, config)
        axis = parent["axis_count"]
        directional_compression = -basis[:, axis]@child["strain"]@basis[:, axis]
        if directional_compression < .70*config.contraction_floor or not np.isfinite(faces[axis]).all():
            return None
        minimum = (config.flux_floor_fraction * directional_compression*
                   (4*np.prod(widths))*child["density_mean"])
        if np.min(faces[axis]) < minimum:
            return None
        rows.append(faces)
        bounds.append(dict(basis=basis, halfwidths=widths, minimum_added_axis_flux=float(minimum)))
    return np.array(rows), bounds


def _attach_parent(candidates, tracks, xyz, p, dx, rho, velocity, H, config):
    for child in candidates:
        child["parent_id"] = None
        child["face_flux_parent"] = None
        child["parent_added_axis"] = None
        child["parent_flux_bounds"] = None
        ranked = []
        for parent in candidates:
            if parent["axis_count"]+1 != child["axis_count"]:
                continue
            c = parent["axis_count"]
            ap = parent["axes"][:, :c]
            ac = child["axes"][:, :c+1]
            share = np.linalg.svd(ap.T@ac, compute_uv=False)[-1]
            if share < config.parent_orientation:
                continue
            child_points = xyz[child["mask"]]
            coords = (child_points-parent["center"])@parent["axes"]
            enclosed = np.mean(np.all(np.abs(coords) <= parent["halfwidths"] + config.parent_extent_slack, axis=1))
            center_dist = np.abs((child["center"]-parent["center"])@parent["axes"])
            if enclosed < config.parent_overlap or np.any(center_dist > parent["halfwidths"]+config.parent_extent_slack):
                continue
            measurements = _parent_flux(parent, tracks[child["id"]], tracks[parent["id"]],
                                        p, dx, rho, velocity, H, config)
            if measurements is not None:
                ranked.append((float(enclosed*share), parent["id"], measurements))
        if ranked:
            _, ident, measurement = max(ranked, key=lambda x: (x[0], -x[1]))
            child["parent_id"] = ident
            child["parent_added_axis"] = candidates[ident]["axis_count"]
            child["face_flux_parent"], child["parent_flux_bounds"] = measurement


def detect(scene, config=Config()):
    """Return persistent candidates with initial masks, diagnostics and parent IDs."""
    p, dx, t, v, rho, H = _input(scene)
    by_epoch = [_candidates(p, dx, d, flow, h, config) for d, flow, h in zip(rho, v, H)]
    tracks = []
    output = []
    xyz = np.stack(np.meshgrid(p,p,p,indexing="ij"), axis=-1)
    for tr in _tracks(by_epoch, config, dx):
        obj = dict(tr[0])
        motion = _frame_fit(tr, t)
        flux = [_surface(d, flow, p, dx, a["center"], a["axes"], a["halfwidths"], motion, h, config)
                for a,d,flow,h in zip(tr,rho,v,H)]
        if not all(_passes_flux(*face, a["eigenvalues"], a["halfwidths"], a["axis_count"],
                                a["density_mean"], config) for face, a in zip(flux,tr)):
            continue
        obj["id"] = len(output)
        obj["epoch_centers"] = np.array([f["center"] for f in tr])
        obj["persistence"] = len(tr)
        obj["tracked_frame_velocity"] = motion
        obj["face_flux_local"] = np.array([
            _surface(d, flow, p, dx, a["center"], a["axes"], a["halfwidths"], a["frame_velocity"], h, config)[0]
            for a,d,flow,h in zip(tr,rho,v,H)
        ])
        obj["face_flux_tracked"] = np.array([face[0] for face in flux])
        obj["gross_inflow_tracked"] = np.array([face[1] for face in flux])
        obj["gross_outflow_tracked"] = np.array([face[2] for face in flux])
        obj["face_flux_fixed_frame"] = np.array([
            _surface(d, flow, p, dx, a["center"], a["axes"], a["halfwidths"], np.zeros(3), h, config)[0]
            for a,d,flow,h in zip(tr,rho,v,H)
        ])
        obj["boundary_factors"] = list(config.boundary_factors)
        obj["face_flux_width_variants"] = np.array([
            [_surface(d, flow, p, dx, a["center"], a["axes"], a["halfwidths"]*factor, motion, h, config)[0]
             for a,d,flow,h in zip(tr,rho,v,H)]
            for factor in obj["boundary_factors"]
        ])
        output.append(obj)
        tracks.append(tr)
    _attach_parent(output, tracks, xyz, p, dx, rho, v, H, config)
    return output

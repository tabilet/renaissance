"""Blinded synthetic M10 comparison; freeze exact settings before holdout.

The synthetic generator supplies both fields and truth to this runner; only
input arrays and axes are passed to detectors. Holdout seed membership is
hashed before evaluation, and holdout scores are never used to tune a model.
"""

import argparse
from dataclasses import asdict
import hashlib
import inspect
import json
from pathlib import Path

import numpy as np
from scipy.ndimage import maximum_filter
from scipy.optimize import linear_sum_assignment
from scipy.signal import fftconvolve

IOU_MIN = .25
DUPLICATE_IOU = .60
NESTED_FRACTION = .80
NESTED_MAX_SIZE_RATIO = .60
CONTRAST_RANK = .90
DEV_QUANTILES = (.90, .95, .975, .99, .995, .999)
MAX_BASE_CANDIDATES = 30
HOLDOUT_REPS = 3
KINDS = ("nested", "sheet_only", "disconnected_crossing", "shear", "throughflow",
         "filament", "knot", "density_peak", "transient")


def checksum(blob):
    return hashlib.sha256(blob).hexdigest()


def file_hash(path):
    return checksum(Path(path).read_bytes())


def _strict_dataset(scene):
    """Keep truth and explicit generator identities out of the detector input."""
    allowed = ("positions", "density", "density_frames", "velocity", "times", "valid_mask", "hubble_rate")
    return {name: np.array(scene[name], copy=True) for name in allowed if name in scene}


def iou(a, b):
    union = np.count_nonzero(a | b)
    return float(np.count_nonzero(a & b) / union) if union else 0.


def _pull_rank(candidate):
    # Baseline spheres carry "score"; native flow candidates carry "strength".
    value = candidate.get("score", candidate.get("strength", 0.))
    if not np.isscalar(value) or not np.isfinite(value):
        return 0.
    return float(value)


def deduplicate(candidates, support):
    """Suppress same-topology repetitions; preserve distinct nested morphology."""
    normalized = []
    for i, candidate in enumerate(candidates):
        mask = np.asarray(candidate["mask"], dtype=bool)
        if mask.shape != support.shape:
            raise ValueError("candidate mask shape differs from common support")
        mask = mask & support
        if not mask.any():
            continue
        center = np.array(candidate["center"], dtype=float)
        if center.shape != (3,) or not np.isfinite(center).all():
            raise ValueError("candidate must have a finite Cartesian center")
        normalized.append({**candidate, "id": str(candidate.get("id", i)),
                           "mask": mask, "center": center})
    if len({row["id"] for row in normalized}) != len(normalized):
        raise ValueError("candidate IDs must be unique within a scene")
    kept = []
    aliases = {}
    # Ties keep input order: detector strength order or the baseline's own
    # (rank, radius, center) order, never the text order of IDs ("10" < "2").
    order = {id(c): i for i, c in enumerate(normalized)}
    for item in sorted(normalized, key=lambda c: (-_pull_rank(c), order[id(c)])):
        matches = [k for k in kept if item.get("axis_count") == k.get("axis_count")
                   and iou(item["mask"], k["mask"]) >= DUPLICATE_IOU]
        if matches:
            aliases[item["id"]] = matches[0]["id"]
        else:
            kept.append(item)
    return kept, aliases


def pair_masks(candidates, objects):
    """Maximize valid match count first, and one-to-one overlap second."""
    n, m = len(candidates), len(objects)
    if not n or not m:
        return []
    values = np.asarray([[iou(a["mask"], b["mask"]) for b in objects] for a in candidates])
    eligible = values >= IOU_MIN
    reward = values + (max(n, m) + 1) * eligible
    rows, cols = linear_sum_assignment(-reward)
    return [(int(i), int(j), float(values[i, j])) for i, j in zip(rows, cols) if eligible[i, j]]


def _edges(candidates, aliases, *, infer=False):
    """Read explicit edges or infer strict nonduplicate containment for spheres."""
    valid = {c["id"]: c for c in candidates}
    areas = {key: np.count_nonzero(c["mask"]) for key, c in valid.items()}
    edges = set()
    for child, c in valid.items():
        parent = c.get("parent_id")
        if parent is not None:
            wanted = aliases.get(str(parent), str(parent))
            if wanted != child and wanted in valid:
                edges.add((wanted, child))
        elif infer:
            enclosing = [(areas[a], a) for a, p in valid.items() if a != child
                         and areas[child] <= NESTED_MAX_SIZE_RATIO * areas[a]
                         and np.count_nonzero(c["mask"] & p["mask"]) >= NESTED_FRACTION * areas[child]]
            if enclosing:
                edges.add((min(enclosing)[1], child))
    return edges


def truth_objects(scene, support):
    truth = []
    for obj in scene["truth"]["objects"]:
        if obj.get("detect", True):
            mask = np.asarray(obj["mask"], dtype=bool)
            if mask.shape != support.shape:
                raise ValueError("truth mask shape differs from common support")
            mask = mask & support
            if not mask.any():
                raise ValueError(f"empty truth after support crop: {obj['id']}")
            truth.append({**obj, "id": str(obj["id"]), "mask": mask})
    return truth


def _closest_same_axis(truth, candidates):
    peers = [c for c in candidates if c.get("axis_count") == truth.get("axis_count")]
    center = np.asarray(truth["center"])
    distances = [float(np.linalg.norm(c["center"]-center)) for c in peers]
    if not peers:
        return {"truth": truth["id"], "closest_same_axis": None}
    i = int(np.argmin(distances))
    return {"truth": truth["id"], "closest_same_axis": peers[i]["id"],
            "center_distance_scene_units": distances[i],
            "iou": iou(truth["mask"], peers[i]["mask"])}


def _nesting_motion(candidates, edges):
    """Preserve the actual newly inflowing axis flux for each detector edge."""
    out = []
    by_id = {item["id"]: item for item in candidates}
    for parent, child in sorted(edges):
        item = by_id[child]
        faces = item.get("face_flux_parent")
        axis = item.get("parent_added_axis")
        if faces is None or axis is None:
            continue
        flux = np.asarray(faces, dtype=float)[:, int(axis), :]
        out.append({"parent": parent, "child": child,
                    "added_axis_role": ("in_sheet_cross_spine" if axis == 1 else "along_parent_spine"),
                    "added_axis": int(axis),
                    "two_face_inward_flux_by_epoch": flux.tolist(),
                    "both_faces_inward_all_epochs": bool(np.all(flux > 0.))})
    return out


def score(candidates, objects, support, *, bank=None, infer_edges=False):
    raw = len(candidates)
    unique, aliases = deduplicate(candidates, support)
    matched = pair_masks(unique, objects)
    true_edges = {(str(b["parent_id"]), str(b["id"])) for b in objects if b.get("parent_id") is not None}
    pred_edges = _edges(unique, aliases, infer=infer_edges)
    pairing = {unique[i]["id"]: objects[j]["id"] for i, j, _ in matched}
    found_edges = {(pairing[a], pairing[b]) for a, b in pred_edges
                   if a in pairing and b in pairing and (pairing[a], pairing[b]) in true_edges}
    true_edge_count = sum(a in pairing and b in pairing and (pairing[a], pairing[b]) in true_edges
                          for a, b in pred_edges)
    match_records = [{ "predicted": unique[i]["id"], "truth": objects[j]["id"], "iou": overlap,
                       "predicted_axes": unique[i].get("axis_count"),
                       "truth_axes": objects[j].get("axis_count"),
                       "center_distance_scene_units": float(np.linalg.norm(
                           unique[i]["center"]-np.asarray(objects[j]["center"])))}
                     for i, j, overlap in matched]
    out = {
        "truth": len(objects), "raw_candidates": raw, "unique_candidates": len(unique),
        "scale_duplicates_suppressed": len(aliases), "tp": len(matched),
        "fp": len(unique) - len(matched), "fn": len(objects) - len(matched),
        "matches": match_records,
        "unmatched_candidates": sorted(c["id"] for c in unique if c["id"] not in pairing),
        "unmatched_truth": sorted(o["id"] for o in objects if o["id"] not in pairing.values()),
        "truth_nesting_edges": sorted(true_edges), "predicted_nesting_edges": sorted(pred_edges),
        "tp_nesting": true_edge_count, "fp_nesting": len(pred_edges) - true_edge_count,
        "fn_nesting": len(true_edges - found_edges),
        "geometric_nesting_motion": _nesting_motion(unique, pred_edges),
        "nearest_same_axis_for_missed_truth": [
            _closest_same_axis(o, unique) for o in objects if o["id"] not in pairing.values()],
    }
    if bank:
        out["matched_density_profile"] = [
            {"predicted": unique[i]["id"], "truth": objects[j]["id"],
             **bank.contrast(unique[i]["mask"], unique[i]["center"])}
            for i, j, _ in matched]
        out["truth_matched_density_profile"] = [
            {"truth": objects[j]["id"], **bank.contrast(objects[j]["mask"], objects[j]["center"])}
            for _, j, _ in matched]
        out["all_candidate_density_profile"] = [
            {"predicted": c["id"], **bank.contrast(c["mask"], c["center"])} for c in unique]
    return out


def _sphere(radius):
    i = np.arange(-radius, radius + 1, dtype=int)
    return i[:, None, None]**2 + i[None, :, None]**2 + i[None, None, :]**2 <= radius**2


class ApertureBank:
    """Same common mask and discrete spherical footprints for both baselines."""
    def __init__(self, dtype_field, axis, support):
        self.density = np.asarray(dtype_field, dtype=float)
        self.axis = np.asarray(axis, dtype=float)
        self.support = np.asarray(support, dtype=bool)
        self.dx = float(self.axis[1] - self.axis[0])
        self.cache = {}
        if (self.density.shape != self.support.shape or len(self.axis) != self.support.shape[0]
                or not self.support.any() or self.dx <= 0
                or not np.allclose(np.diff(self.axis), self.dx)):
            raise ValueError("common support must lie on a uniform grid")
        if not np.isfinite(self.density[self.support]).all():
            raise ValueError("nonfinite density within common support")

    def mean(self, radius):
        if radius not in self.cache:
            kernel = _sphere(radius).astype(float)
            size = int(kernel.sum())
            area = fftconvolve(self.support.astype(float), kernel, mode="same")
            mass = fftconvolve(np.where(self.support, self.density, 0.), kernel, mode="same")
            valid = self.support & (area >= size - .1)
            avg = np.full(area.shape, np.nan)
            avg[valid] = mass[valid] / size
            self.cache[radius] = (avg, valid)
        return self.cache[radius]

    def mask(self, center, radius):
        offsets = np.arange(len(self.axis), dtype=int)
        i, j, k = (offsets - c for c in center)
        return ((i[:, None, None]**2 + j[None, :, None]**2 + k[None, None, :]**2
                 <= radius**2) & self.support)

    def contrast(self, mask, center):
        # Equivalent-volume discrete spherical radius, separate from the true
        # anisotropic footprint. Densities are the scene's supplied contrast.
        radius = max(1, round((3 * np.count_nonzero(mask) / (4 * np.pi)) ** (1/3)))
        centers = tuple(int(np.argmin(np.abs(self.axis - value))) for value in center)
        avg, valid = self.mean(radius)
        eligible = avg[valid]
        rank = (float(np.mean(eligible <= avg[centers])) if valid[centers] and len(eligible)
                else None)
        return {"footprint_mean_delta": float(np.mean(self.density[mask])),
                "footprint_max_cell_delta": float(np.max(self.density[mask])),
                "equal_volume_radius_cells": int(radius),
                "equal_volume_radius_scene_units": float(radius * self.dx),
                "equal_volume_sphere_mean_delta": float(avg[centers]) if valid[centers] else None,
                "equal_volume_sphere_rank": rank,
                "high_contrast_top_decile": rank >= CONTRAST_RANK if rank is not None else None,
                "absolute_spherical_delta_ge_1": bool(avg[centers] >= 1.) if valid[centers] else None}


def _tide_proxy(density, support):
    """Density-only periodic inverse-Poisson Hessian scalar; not physical tides.

    Rank by the largest local eigenvalue, then apply the same spherical
    aperture family as the plain density comparator.
    """
    n = density.shape[0]
    axis = 2*np.pi*np.fft.fftfreq(n)
    mesh = np.meshgrid(axis, axis, axis, indexing="ij", sparse=True)
    k2 = sum(k**2 for k in mesh)
    d = np.fft.fftn(np.where(support, density - np.mean(density[support]), 0.))
    d[0, 0, 0] = 0
    if n % 2 == 0:
        d[n//2, :, :] = d[:, n//2, :] = d[:, :, n//2] = 0.
    field = np.empty((n, n, n, 3, 3))
    for i in range(3):
        for j in range(3):
            phase = mesh[i]*mesh[j] / np.where(k2 > 0, k2, 1.)
            field[..., i, j] = np.fft.ifftn(phase*d).real
    return np.linalg.eigvalsh(field)[..., -1]


def candidates_spherical(bank, *, radii, quantile):
    trials = []
    for radius in radii:
        avg, valid = bank.mean(radius)
        values = avg[valid]
        if not len(values):
            continue
        rank_values = np.sort(values)
        eligible = np.where(valid, avg, -np.inf)
        local = maximum_filter(eligible, size=2*max(1, radius//2)+1, mode="constant", cval=-np.inf)
        level = max(0., float(np.quantile(values, quantile)))
        for p in np.argwhere(valid & (eligible == local) & (eligible > level)):
            rank = np.searchsorted(rank_values, avg[tuple(p)], side="right") / len(rank_values)
            trials.append((float(rank), int(radius), tuple(map(int, p))))
    trials.sort(key=lambda x: (-x[0], x[1], x[2]))
    return [{"id": f"s{i}", "center": [bank.axis[j] for j in p], "axis_count": None,
             "score": rank, "parent_id": None, "mask": bank.mask(p, radius)}
            for i, (rank, radius, p) in enumerate(trials[:MAX_BASE_CANDIDATES])]


def _input_banks(scene):
    density, axis = np.asarray(scene["density"]) - 1., np.asarray(scene["positions"])
    support = np.asarray(scene.get("valid_mask", np.ones_like(density)), dtype=bool)
    return support, ApertureBank(density, axis, support), ApertureBank(_tide_proxy(density, support),
                                                                    axis, support)


def _summary(reports):
    keys = ("truth", "raw_candidates", "unique_candidates", "scale_duplicates_suppressed", "tp",
            "fp", "fn", "tp_nesting", "fp_nesting", "fn_nesting")
    result = {key: int(sum(r[key] for r in reports)) for key in keys}
    tp, fp, fn = (result[k] for k in ("tp", "fp", "fn"))
    result["precision"] = tp/(tp+fp) if tp+fp else None
    result["recall"] = tp/(tp+fn) if tp+fn else None
    result["f1"] = 2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None
    ms = [m for r in reports for m in r["matches"]]
    result["mean_match_iou"] = float(np.mean([m["iou"] for m in ms])) if ms else None
    axes = [m for m in ms if m["predicted_axes"] is not None and m["truth_axes"] is not None]
    result["matched_exact_axes"] = sum(m["predicted_axes"] == m["truth_axes"] for m in axes)
    result["matched_classified_axes"] = len(axes)
    for profiles in ("matched_density_profile", "truth_matched_density_profile",
                     "all_candidate_density_profile"):
        ds = [d for r in reports for d in r.get(profiles, [])]
        valid = [d for d in ds if d["high_contrast_top_decile"] is not None]
        result[profiles] = {
            "eligible_for_rank": len(valid),
            "top_decile_count": sum(d["high_contrast_top_decile"] for d in valid),
            "absolute_spherical_delta_ge_1_count": sum(d["absolute_spherical_delta_ge_1"] for d in valid),
            "median_footprint_mean_delta": (float(np.median([d["footprint_mean_delta"] for d in ds]))
                                             if ds else None),
            "median_footprint_max_cell_delta": (float(np.median([d["footprint_max_cell_delta"] for d in ds]))
                                                 if ds else None),
            "median_equal_volume_sphere_mean_delta": (
                float(np.median([d["equal_volume_sphere_mean_delta"] for d in valid]))
                if valid else None),
        }
    return result


def tune_baselines(dev_scenes, radii):
    rec = {n: {q: [] for q in DEV_QUANTILES} for n in ("density_spheres", "local_tide_spheres")}
    for scene in dev_scenes:
        support, density, tide = _input_banks(scene)
        objects = truth_objects(scene, support)
        for name, bank in zip(rec, (density, tide)):
            for q in DEV_QUANTILES:
                got = candidates_spherical(bank, radii=radii, quantile=q)
                rec[name][q].append(score(got, objects, support))
    choices = {}
    for name, by_q in rec.items():
        scores = {q: _summary(rows) for q, rows in by_q.items()}
        winner = max(scores, key=lambda q: ((scores[q]["f1"] or 0), q))
        choices[name] = {"quantile": winner,
                         "development": {str(q): {m: s[m] for m in ("tp", "fp", "fn", "f1")}
                                         for q, s in scores.items()}}
    return choices


def scene_score(scene, config, detect, *, radii, baseline_settings):
    """Detector only receives fields. Truth is inspected after returning predictions."""
    support, density, tide = _input_banks(scene)
    native = detect(_strict_dataset(scene), config=config)
    objects = truth_objects(scene, support)
    output = {"flow": score(native, objects, support, bank=density)}
    truth_profiles = {o["id"]: {"axis_count": o["axis_count"],
                               **density.contrast(o["mask"], o["center"])} for o in objects}
    for name, comparison in (("density_spheres", density), ("local_tide_spheres", tide)):
        pred = candidates_spherical(comparison, radii=radii, quantile=baseline_settings[name]["quantile"])
        output[name] = score(pred, objects, support, bank=density, infer_edges=True)
    return output, truth_profiles


def _paired_by_truth(rows):
    methods = ("flow", "density_spheres", "local_tide_spheres")
    by_rank = {name: {"truth_objects": 0, "truth_top_decile": 0, "truth_delta_ge_1": 0,
                      "shared_flow_density": 0, "flow_only": 0, "density_only": 0,
                      "by_method": {m: {"recovered_truth": 0, "axis_exact_recovered_truth": 0,
                                         "recovered_truth_top_decile": 0,
                                         "recovered_truth_delta_ge_1": 0,
                                         "axis_exact_top_decile": 0, "axis_exact_delta_ge_1": 0}
                                    for m in methods}}
               for name in ("1", "2", "3")}
    per_object = []
    for scene in rows:
        hits = {m: {x["truth"]: x for x in scene["methods"][m]["matches"]} for m in methods}
        for ident, profile in scene["truth"].items():
            record = by_rank[str(profile["axis_count"])]
            record["truth_objects"] += 1
            high = bool(profile["high_contrast_top_decile"])
            absolute = bool(profile["absolute_spherical_delta_ge_1"])
            record["truth_top_decile"] += high
            record["truth_delta_ge_1"] += absolute
            flow = ident in hits["flow"]
            density = ident in hits["density_spheres"]
            record["shared_flow_density"] += flow and density
            record["flow_only"] += flow and not density
            record["density_only"] += density and not flow
            for method, matches in hits.items():
                if ident in matches:
                    row = record["by_method"][method]
                    row["recovered_truth"] += 1
                    exact = matches[ident]["predicted_axes"] == profile["axis_count"]
                    row["axis_exact_recovered_truth"] += exact
                    row["recovered_truth_top_decile"] += high
                    row["recovered_truth_delta_ge_1"] += absolute
                    row["axis_exact_top_decile"] += exact and high
                    row["axis_exact_delta_ge_1"] += exact and absolute
            per_object.append({"kind": scene["kind"], "seed": scene["seed"], "truth_id": ident,
                               "truth_profile": profile,
                               "matched_by": {m: hits[m].get(ident) for m in methods}})
    return {"comparison_density_support": "the same truth-object center and equal-volume aperture",
            "by_truth_axis_count": by_rank, "objects": per_object}


def _selected_null(path):
    result = json.loads(Path(path).read_text())
    rows = [r for z in result.values() for r in z["runs"]]
    return {
        "bank": "M09 single-source adiabatic density-to-flow 3D null; separate control",
        "source_sha256": file_hash(path),
        "n_realizations_at_reported_redshifts": len(rows),
        "max_full_volume_Theta_b_fractional_rms": max(
            r["full_volume"]["Theta_b_fourier"]["rms_over_reference"] for r in rows),
        "blind_fixture_contains_independently_imposed_velocity": True,
        "comparison": ("No transfer-ratio score is assigned on independently imposed-velocity "
                       "fixtures; the M09 operator assumes a common source which these do not have."),
    }


def _bindings():
    # Adapt these imports to the generator and detector final module names.
    from experiments.m10 import detect, scenes
    return detect, scenes


def prepare(args):
    detector, scenes = _bindings()
    config = detector.Config()
    dev = list(scenes.dev_scenes())
    dx = float(dev[0]["positions"][1] - dev[0]["positions"][0])
    radii = tuple(args.radius_cells or sorted(set(max(1, round(np.sqrt(5.) * s / dx))
                                                for s in config.scales)))
    choices = tune_baselines(dev, radii)
    seed_bindings = json.loads(args.holdout.read_text())
    if set(seed_bindings) != set(KINDS) or any(len(xs) != HOLDOUT_REPS for xs in seed_bindings.values()):
        raise ValueError("holdout manifest must be balanced by declared taxonomy")
    flat = [s for xs in seed_bindings.values() for s in xs]
    if len(set(flat)) != len(flat) or set(flat) & set(range(7100, 7109)):
        raise ValueError("holdout must use unique, independently reserved seeds")
    freeze = {
        "holdout_seed_manifest_sha256": file_hash(args.holdout),
        "source_sha256": {Path(path).name: file_hash(path) for path in
                          (inspect.getfile(detector), inspect.getfile(scenes), __file__)},
        "flow_config": asdict(config),
        "matched_iou_minimum": IOU_MIN,
        "duplicate_iou_same_axis_count": DUPLICATE_IOU,
        "nest_min_containment": NESTED_FRACTION,
        "nest_max_child_parent_size_ratio": NESTED_MAX_SIZE_RATIO,
        "contrast_definition": (
            "delta=scene density ratio minus one; report top decile of valid same-scene equal-volume "
            "spherical mean and absolute delta>=1 separately among true matches; neither is collapse"),
        "baseline_radii_cells": radii, "baseline_max_candidates": MAX_BASE_CANDIDATES,
        "baseline_radius_rule": ("explicit" if args.radius_cells else
                                  "R=sqrt(5)*Gaussian sigma (match per-axis variance), nearest grid radius"),
        "tide_caveat": ("Exploratory periodic inverse-Poisson Hessian proxy in a nonperiodic synthetic "
                        "scene; boundary-sensitive and not a calibrated physical tidal comparator."),
        "baseline_setting_selection": "development object-count F1, ties favor higher quantile",
        "baseline_settings": choices,
        "taxonomy": list(KINDS), "heldout_scenes_per_kind": HOLDOUT_REPS,
        "geometry": "common scene lattice/support; geometric overlap and exact categories",
        "retuning_after_holdout": False,
    }
    # Don't quietly overwrite the original predeclared protocol.
    with args.freeze.open("x", encoding="utf-8") as h:
        h.write(json.dumps(freeze, indent=2, sort_keys=True, allow_nan=False) + "\n")


def evaluate(args):
    detector, scenes = _bindings()
    protocol = json.loads(args.freeze.read_text())
    if file_hash(args.holdout) != protocol["holdout_seed_manifest_sha256"]:
        raise ValueError("holdout manifest changed after freeze")
    for path in (inspect.getfile(detector), inspect.getfile(scenes), __file__):
        if file_hash(path) != protocol["source_sha256"][Path(path).name]:
            raise ValueError(f"source drift since freeze: {Path(path).name}")
    config = detector.Config(**protocol["flow_config"])
    seeds = json.loads(args.holdout.read_text())
    by_scene = []
    for kind in KINDS:
        for seed in seeds[kind]:
            item = scenes.create_scene(kind, seed=seed)
            report, truth_profiles = scene_score(item, config, detector.detect,
                                                 radii=protocol["baseline_radii_cells"],
                                                 baseline_settings=protocol["baseline_settings"])
            by_scene.append({"kind": kind, "seed": seed, "methods": report, "truth": truth_profiles})
    names = by_scene[0]["methods"].keys()
    result = {
        "protocol_sha256": file_hash(args.freeze),
        "heldout_n_scenes": len(by_scene), "tide_caveat": protocol["tide_caveat"],
        "pooled": {n: _summary([s["methods"][n] for s in by_scene]) for n in names},
        "by_kind": {k: {n: _summary([s["methods"][n] for s in by_scene if s["kind"] == k])
                        for n in names} for k in KINDS},
        "m09_full_volume_control": _selected_null(args.null),
        "paired_by_truth": _paired_by_truth(by_scene),
        "scenes": by_scene,
        "interpretation": "Only synthetic fixtures and a separate mathematical null; no real simulation or sky validation.",
    }
    with args.output.open("x", encoding="utf-8") as out:
        out.write(json.dumps(result, indent=2, allow_nan=False) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    freeze = sub.add_parser("freeze")
    blind = sub.add_parser("evaluate")
    for call in (freeze, blind):
        call.add_argument("--holdout", type=Path, required=True)
        call.add_argument("--freeze", type=Path, required=True)
    freeze.add_argument("--radius-cells", type=int, nargs="+")
    blind.add_argument("--null", type=Path, required=True)
    blind.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    (prepare if args.action == "freeze" else evaluate)(args)


if __name__ == "__main__":
    main()

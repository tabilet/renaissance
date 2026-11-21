"""Synthetic fixtures, detector and independent held-out scoring for M01."""

import argparse
import json
import platform
from pathlib import Path

import numpy as np
import scipy
from scipy import ndimage as ndi

ROOT = Path(__file__).parent
EDGE = 4
GRID = np.moveaxis(np.indices((56,)*3, dtype=float), 0, -1)
KINDS = ("sheet", "throughflow", "null", "shear", "compact", "asymmetric_sheet")


def fixture(kind, seed, peaks=0):
    """Length in cells, velocity in arbitrary units; truth available to scorer only."""
    rng = np.random.default_rng(seed)
    center = 27.5 + rng.uniform(-5, 5, 3)
    basis, _ = np.linalg.qr(rng.normal(size=(3, 3)))
    normal = basis[:, 0]
    p = (GRID - center) @ basis
    axes = rng.uniform([7, 12, 10], [10, 16, 14])
    r = np.linalg.norm(p / axes, axis=-1)
    # Smooth shoulder with finite support. The extent to recover is r <= 1.
    t = np.clip((r - .72) / .48, 0, 1)
    env = 1 - t * t * (3 - 2*t)
    amp = rng.uniform(.82, 1.28)
    bulk = rng.uniform(-1.2, 1.2, 3) if kind != "null" else np.zeros(3)
    noise = rng.uniform(0, .04)
    vel = rng.normal(0, noise, GRID.shape) + bulk
    if kind in ("sheet", "asymmetric_sheet"):
        inflow = -amp * np.tanh(p[..., 0] / 2.0) * env
        if kind == "asymmetric_sheet":
            inflow *= np.where(p[..., 0] > 0, .45, 1.)
            vel += (.30 * np.sin(2*np.pi * GRID[..., 1]/56))[..., None] * basis[:, 1]
        vel += inflow[..., None] * normal
    elif kind == "throughflow":
        # Includes a one-way localized speed enhancement, with no velocity reversal
        # relative to the underlying bulk flow.
        vel += (amp * env)[..., None] * normal
    elif kind == "shear":
        vel += (amp * np.tanh(p[..., 1] / 2.0) * env)[..., None] * normal
    elif kind == "compact":
        v = GRID - center
        vel -= (amp * env / np.sqrt(4 + (v*v).sum(-1)))[..., None] * v
    elif kind != "null":
        raise ValueError(kind)
    rho = np.ones(GRID.shape[:-1])
    for offset in ([-4, -4, 0], [4, 4, 0], [0, 0, 7])[:peaks]:
        rho += .025 * np.exp(-np.sum((p - offset)**2, axis=-1) / 5.)
    return rho, vel, {"center": center, "normal": normal, "mask": r <= 1}


def detect(rho, vel, cfg):
    """Return labeled candidate masks and fitted geometry from observed fields only."""
    if rho.shape != vel.shape[:-1] or vel.ndim != 4 or vel.shape[-1] != 3:
        raise ValueError("Expected 3D density and collocated three-component velocity")
    # Density is deliberately unused by this velocity-only baseline.
    bulk = np.median(vel.reshape(-1, 3), axis=0)
    v = ndi.gaussian_filter(vel - bulk, (cfg["smooth"],)*3 + (0,))
    grad = np.stack(np.gradient(v, axis=(0, 1, 2)), axis=-1)
    strain = .5 * (grad + np.swapaxes(grad, -1, -2))
    ev = np.linalg.eigvalsh(strain)
    c = -ev[..., 0]
    seed = ((c >= cfg["compression"]) &
            (np.abs(ev[..., 1]) <= cfg["transverse"]*c) &
            (np.abs(ev[..., 2]) <= cfg["transverse"]*c))
    for axis in range(3):
        seed.swapaxes(0, axis)[:EDGE] = False
        seed.swapaxes(0, axis)[-EDGE:] = False
    labels, n = ndi.label(seed)
    coords = np.moveaxis(np.indices(seed.shape, dtype=float), 0, -1)
    result = []
    for i, loc in enumerate(ndi.find_objects(labels, n), 1):
        if loc is None or np.count_nonzero(labels[loc] == i) < cfg["min_seed"]:
            continue
        sl = tuple(slice(max(0, s.start - cfg["pad"]), min(seed.shape[j], s.stop + cfg["pad"])) for j, s in enumerate(loc))
        core = labels[sl] == i
        weight = c[sl][core]
        origin = np.average(coords[sl][core], axis=0, weights=weight)
        _, vec = np.linalg.eigh(np.average(strain[sl][core], axis=0, weights=weight))
        axis = vec[:, 0]
        signed = (coords[sl] - origin) @ axis
        normal_speed = v[sl] @ axis
        cutoff = cfg["speed_fraction"] * np.quantile(np.abs(normal_speed), .98)
        positive = (signed > .5) & (normal_speed < -cutoff)
        negative = (signed < -.5) & (normal_speed > cutoff)
        lobes, _ = ndi.label(core | positive | negative)
        ix = np.argmax(np.bincount(lobes[core])[1:]) + 1
        obj = lobes == ix
        a, b = np.count_nonzero(obj & positive), np.count_nonzero(obj & negative)
        if min(a, b) < cfg["min_lobe"] or min(a, b)/max(a, b) < cfg["balance"]:
            continue
        mask = np.zeros(seed.shape, dtype=bool)
        mask[sl] = obj
        result.append({"center": origin, "normal": axis, "mask": mask})
    return result


def geometry(pred, truth):
    iou = (pred["mask"] & truth["mask"]).sum() / (pred["mask"] | truth["mask"]).sum()
    angle = np.degrees(np.arccos(np.clip(abs(pred["normal"] @ truth["normal"]), 0, 1)))
    offset = np.linalg.norm(pred["center"] - truth["center"])
    return {"iou": float(iou), "angle_deg": float(angle), "offset_cells": float(offset)}


def evaluate(cfg, split):
    design = cfg["splits"][split]
    rows = []
    for k, kind in enumerate(KINDS):
        for i in range(design["per_kind"]):
            seed = design["base_seed"] + 1000*k + i
            peaks = (0, 1, 3)[i % 3]
            rho, vel, truth = fixture(kind, seed, peaks)
            candidates = detect(rho, vel, cfg["detector"])
            metrics = [geometry(x, truth) for x in candidates] if kind in ("sheet", "asymmetric_sheet") else []
            best = max(metrics, key=lambda x: x["iou"], default=None)
            gate = cfg["gate"]
            recovered = (best is not None and best["iou"] >= gate["min_iou"] and
                         best["angle_deg"] <= gate["max_angle_deg"] and
                         best["offset_cells"] <= gate["max_offset_cells"])
            rows.append({"kind": kind, "seed": seed, "injected_peaks": peaks,
                         "detections": len(candidates), "recovered": recovered, "best": best})
    sheet = [r for r in rows if r["kind"] == "sheet"]
    rates = {k: sum(r["detections"] > 0 for r in rows if r["kind"] == k)/design["per_kind"]
             for k in KINDS if k not in ("sheet", "asymmetric_sheet")}
    recovery = sum(r["recovered"] for r in sheet)/len(sheet)
    stress = [r for r in rows if r["kind"] == "asymmetric_sheet"]
    stress_recovery = sum(r["recovered"] for r in stress)/len(stress)
    duplicates = sum(max(0, r["detections"] - 1) for r in sheet)
    gate_pass = (recovery >= cfg["gate"]["min_recovery_rate"] and
                 all(rates[k] <= cfg["gate"]["max_control_rate"] for k in cfg["gate"]["controls"]) and
                 duplicates <= cfg["gate"]["max_extra_sheet_detections"])
    return {"split": split, "versions": {"python": platform.python_version(), "numpy": np.__version__,
                                        "scipy": scipy.__version__},
            "config_snapshot": cfg, "gate_pass": gate_pass, "recovery_rate": recovery,
            "control_rates": rates, "stress_recovery_rate": stress_recovery,
            "extra_sheet_detections": duplicates, "cases": rows}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--split", choices=("development", "heldout"), default="development")
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    cfg = json.loads((ROOT / "protocol.json").read_text())
    result = evaluate(cfg, args.split)
    args.out.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k not in ("cases", "config_snapshot")}, indent=2))


if __name__ == "__main__":
    main()

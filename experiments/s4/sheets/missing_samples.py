"""Where the missing face samples of sheet flux boxes are, by epoch (Dots finding 5).

Development scenes only. Part 1: the revised flow on tuning set 0 sheets, every
tracked-state face evaluation of the best-overlap sheet detection. Part 2: the
shared pipeline on tuning set 4, every sheet-matched eligible candidate whose
flux_net is missing. Each invalid quadrature point is classed as outside the
grid (stencil index beyond 0..n-1) or inside but masked.
"""
import inspect
from itertools import product

import numpy as np

from experiments.m10 import scenes, evaluate as ev
from experiments.s4 import flow, masked as mk, methods as me, pipeline as pl, holdout as ho, scoring as sc

_surface = mk.surface
CALLS = []


def classify(points, m, p, dx):
    idx = (np.atleast_2d(points) - p[0])/dx
    n = m.shape[0]
    inside = np.all((idx >= 0) & (idx <= n - 1), axis=1)
    base = np.clip(np.floor(idx).astype(int), 0, n - 2)
    supported = np.ones(len(idx), bool)
    for corner in product((0, 1), repeat=3):
        c = base + np.array(corner)
        supported &= m[c[:, 0], c[:, 1], c[:, 2]]
    return int((~inside).sum()), int((inside & ~supported).sum())


def face_points(center, basis, widths, face_grid):
    s = np.linspace(-1, 1, 2*face_grid + 1)[1::2]
    a, b = np.meshgrid(s, s, indexing="ij")
    out = {}
    for i in range(3):
        t = [j for j in range(3) if j != i]
        plane = center + (a[..., None]*widths[t[0]]*basis[:, t[0]]
                          + b[..., None]*widths[t[1]]*basis[:, t[1]]).reshape(-1, 3)
        for side, sign in enumerate((-1, 1)):
            out[(i, side)] = plane + sign*widths[i]*basis[:, i]
    return out


def spy(rho, vel, m, p, dx, center, basis, widths, frame, hubble, face_grid=7):
    res = _surface(rho, vel, m, p, dx, center, basis, widths, frame, hubble, face_grid)
    caller = inspect.stack()[1].function
    if (res["coverage"] < 1).any():
        miss = {k: classify(v, m, p, dx) for k, v in face_points(center, basis, widths, face_grid).items()
                if res["coverage"][k] < 1}
        CALLS.append(dict(caller=caller, center=np.asarray(center, float).copy(), miss=miss))
    else:
        CALLS.append(dict(caller=caller, center=np.asarray(center, float).copy(), miss={}))
    return res


def summarise(miss):
    out = sum(a for a, _ in miss.values())
    masked = sum(b for _, b in miss.values())
    faces = sorted(f"axis{i}{'-+'[s]}" for i, s in miss)
    return out, masked, faces


def part1():
    print("Part 1: revised flow, tuning set 0, best-overlap sheet detection")
    mk.surface = spy
    try:
        for kind, seed in me.scene_seeds("tuning", 0, 8):
            if kind not in ("sheet_only", "nested"):
                continue
            CALLS.clear()
            scene = scenes.create_scene(kind, seed)
            obs = ev._strict_dataset(scene)
            det = flow.detect(obs)
            truth = [o for o in ev.truth_objects(scene, np.ones_like(scene["density"], bool))
                     if o["id"] == "sheet"][0]
            best = max(det, key=lambda o: ev.iou(o["mask"], truth["mask"]))
            rows = []
            for e, c in enumerate(best["epoch_centers"]):
                hits = [k for k in CALLS if k["caller"] == "_tracked_state" and np.allclose(k["center"], c)]
                if hits:
                    rows.append((e,) + summarise(hits[-1]["miss"]))
            print(kind, seed, best["state"], rows, flush=True)
    finally:
        mk.surface = _surface


def part2():
    print("Part 2: shared pipeline, tuning set 4, sheet-matched candidates with missing flux_net")
    fit = me.Fit.from_json(ho.FIT.read_text())
    for kind, seed in me.scene_seeds("tuning", 4, 30):
        if kind not in ("sheet_only", "nested"):
            continue
        scene = scenes.create_scene(kind, seed)
        obs = me._observed(scene)
        support = np.asarray(obs.get("valid_mask", np.ones_like(obs["density"])), bool)
        truth = ev.truth_objects(scene, support)
        sheet = [t for t in truth if t["id"] == "sheet"][0]
        frozen = pl.shared(obs, fit.standard)
        vel = pl.velocity_block(obs, frozen)
        p, dx, t, rho, m_rho = pl.density_input(obs)
        v = np.asarray(obs["velocity"], float)
        for c in frozen:
            if c["state"] != "eligible" or vel[c["key"]]["flux_net"] is not None:
                continue
            iou = ev.iou(c["mask"], sheet["mask"])
            if iou < sc.IOU_MIN:
                continue
            rows = []
            for e, mbr in enumerate(c["members"]):
                if mbr is None:
                    continue
                mm = m_rho[e] & np.isfinite(v[e]).all(axis=-1)
                face = _surface(rho[e], v[e], mm, p, dx, mbr["center"], mbr["axes"], mbr["halfwidths"],
                                np.zeros(3), 0., pl.PipelineConfig().face_grid)
                miss = {k: classify(pts, mm, p, dx)
                        for k, pts in face_points(mbr["center"], mbr["axes"], mbr["halfwidths"],
                                                  pl.PipelineConfig().face_grid).items()
                        if face["coverage"][k] < 1}
                rows.append((e,) + summarise(miss))
            print(kind, seed, "axes", c["axis_count"], "iou", round(iou, 2), rows, flush=True)


if __name__ == "__main__":
    part1()
    part2()

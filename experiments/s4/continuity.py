"""Plan §5.4: continuity check of the revised code on the archived 27-scene M10 holdout.

This is a continuity check, not a holdout and not archive reproduction (§2.2 is
separate and is run by `archive.py`). It uses the archived seed manifest and the
archived detector settings, with nothing retuned, and the frozen S4 fit
(`dev/fit.json`) for the rungs. The 27 archived scenes stay apart from the 54
scenes of the S4 holdout. Dots' acceptance of the holdout result (1140f7c)
asked for:

- per-scene gains, losses and undecided cases, at comparable budgets:
  * revised flow against archived flow, both unbudgeted (each keeps every
    selectable detection, as archived), scored by the archived evaluator;
  * rungs R0 to R5 and flow at one global budget, B = round(mean development R4
    selections per scene x 27), the §6.2 rule, unchanged;
- each of the six archived true links traced by epoch and by parent and child
  identity, with the containment and orientation checks, the parent-flux
  verdict, the decision, and the reason for any miss or ambiguity;
- extra links listed separately;
- the invariants (§4.1 identity, R4 velocity invariance) rerun here.

A link is a "pattern link": the same pattern persists inside its parent pattern
over the epochs. It is not a claim that gas moved from parent to child; these
snapshots carry no tracers.

Run from the repository root:

    python -m experiments.s4.continuity --out experiments/s4/continuity/continuity-result.json --workers 4
"""
import argparse
import hashlib
import json
import multiprocessing as mp
import time
from dataclasses import asdict
from pathlib import Path

import numpy as np

from experiments.m10 import evaluate as ev
from experiments.m10 import scenes
from experiments.m10.detect import Config as ArchivedConfig
from experiments.s4 import calibrate as cb
from experiments.s4 import flow
from experiments.s4 import holdout as ho
from experiments.s4 import masked as mk
from experiments.s4 import methods as me
from experiments.s4 import tracks as tk

ROOT = Path(__file__).resolve().parents[2]
M10 = ROOT/"experiments"/"m10"
SEEDS = M10/"holdout-seeds.json"
PROTOCOL = M10/"holdout-protocol.json"
RESULTS = M10/"holdout-results.json"
LABEL = "S4 §5.4 continuity check on the archived M10 holdout (not a holdout, not reproduction)"
TRANSPORT = ("A link is a pattern link: the child pattern stays inside its parent pattern, oriented "
             "with it, at every epoch. It is not evidence that gas moved from parent to child.")


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def archived_scenes():
    """The 27 archived (kind, seed) pairs, after checking the manifest and settings."""
    protocol = json.loads(PROTOCOL.read_text())
    if _sha(SEEDS) != protocol["holdout_seed_manifest_sha256"]:
        raise ValueError("archived seed manifest differs from the archived protocol")
    archived = json.loads(json.dumps(asdict(ArchivedConfig())))
    if archived != protocol["flow_config"]:
        raise ValueError("archived detector settings differ from the archived protocol")
    revised = json.loads(json.dumps(asdict(flow.FlowConfig())))
    if any(revised[k] != v for k, v in protocol["flow_config"].items()):
        raise ValueError("revised flow settings differ from the archived settings")
    seeds = json.loads(SEEDS.read_text())
    return [(k, int(s)) for k in ev.KINDS for s in seeds[k]]


# ------------------------------------------------------------------ revised flow, traced

def _support(scene):
    return np.asarray(scene.get("valid_mask", np.ones_like(scene["density"])), dtype=bool)


def _detect_traced(obs):
    """flow.detect, unchanged, with its parent-link inputs captured for tracing."""
    captured = {}
    original = tk.parent_links

    def spy(tracks, rules=tk.TrackRules(), extra=None):
        out = original(tracks, rules, extra)
        captured.update(tracks=tracks, rules=rules, extra=extra, links=out)
        return out
    tk.parent_links = spy
    try:
        detected = flow.detect(obs)
    finally:
        tk.parent_links = original
    return detected, captured


def _flux_by_epoch(cap, cid, pid, factor):
    """The parent-flux verdict at each epoch, from the detector's own check."""
    calls = []
    original = flow._parent_flux_state

    def spy(child, parent, motion, f, p, dx, rho, v, m, H, cfg):
        whole = original(child, parent, motion, f, p, dx, rho, v, m, H, cfg)
        per = [original(child[e:e + 1], parent[e:e + 1], motion, f, p, dx, rho[e:e + 1], v[e:e + 1],
                        m[e:e + 1], H[e:e + 1], cfg) for e in range(len(child))]
        calls.append(dict(whole=whole, per_epoch=per))
        return whole
    flow._parent_flux_state = spy
    try:
        verdict = cap["extra"](cid, pid, factor)
    finally:
        flow._parent_flux_state = original
    return dict(verdict=verdict, per_epoch=calls[0]["per_epoch"] if calls else None,
                note=None if calls else "flux not evaluated: a track is not a passing detection")


def _geometry_by_epoch(child, par, factor, rules):
    """Containment and orientation at every epoch, as `tracks._parent_test` computes them."""
    rows = []
    count = par["axis_count"]
    for e, (c, p) in enumerate(zip(child["members"], par["members"])):
        if c is None or p is None:
            rows.append(dict(epoch=e, present=False))
            continue
        share = float(np.linalg.svd(np.asarray(p["axes"])[:, :count].T
                                    @ np.asarray(c["axes"])[:, :count + 1], compute_uv=False)[-1])
        reach = np.asarray(p["halfwidths"])*factor + rules.parent_extent_slack
        coords = (np.asarray(c["points"]) - p["center"])@np.asarray(p["axes"])
        enclosed = float(np.mean(np.all(np.abs(coords) <= reach, axis=1))) if len(coords) else 0.
        centre = np.abs((np.asarray(c["center"]) - p["center"])@np.asarray(p["axes"]))
        rows.append(dict(epoch=e, present=True,
                         orientation_share=share, orientation_pass=share >= rules.parent_orientation,
                         enclosed_fraction=enclosed, enclosed_pass=enclosed >= rules.parent_overlap,
                         centre_over_reach=float(np.max(centre/reach)),
                         centre_pass=bool(np.all(centre <= reach))))
    return rows


def trace_link(cap, cid, pid):
    """One parent-child pair: per factor and epoch, geometry and flux; the detector's decision."""
    rules = cap["rules"]
    child, par = cap["tracks"][cid], cap["tracks"][pid]
    factors = {}
    for f in rules.boundary_factors:
        verdict, score = tk._parent_test(child, par, f, rules)
        flux = _flux_by_epoch(cap, cid, pid, f) if verdict == tk.PASS else None
        factors[str(f)] = dict(geometry_verdict=verdict, geometry_score=score,
                               geometry_by_epoch=_geometry_by_epoch(child, par, f, rules),
                               flux=flux,
                               verdict=flux["verdict"] if flux else verdict)
    return dict(child=cid, parent=pid, by_factor=factors, decision=cap["links"].get(cid))


def _reason(link, pair):
    """Plain reason for a true link that is not linked."""
    if link is None:
        return "child or parent truth has no persistent detection"
    state = link["state"]
    if state == "linked":
        return None
    if state == "none":
        return "no candidate parent passed at any boundary factor"
    if state == "ambiguous":
        return f"parents tied on score: {link['candidates']}"
    if pair is None:
        return f"{state}: candidates {link['candidates']}"
    verdicts = {f: v["verdict"] for f, v in pair["by_factor"].items()}
    geometry = {f: v["geometry_verdict"] for f, v in pair["by_factor"].items()}
    notes = sorted({v["flux"]["note"] for v in pair["by_factor"].values() if v["flux"] and v["flux"]["note"]})
    if set(geometry.values()) == {tk.PASS} and notes:
        return (f"{state}: containment and orientation pass at every epoch and factor; "
                f"the parent flux is not assessed ({notes[0]})")
    return f"{state}: verdicts by boundary factor {verdicts}, geometry {geometry}"


def revised_flow(kind, seed):
    """Revised flow on one archived scene: evaluator score, undecided cases, link traces."""
    scene = scenes.create_scene(kind, seed=seed)
    obs = ev._strict_dataset(scene)
    detected, cap = _detect_traced(obs)
    support = _support(scene)
    objects = ev.truth_objects(scene, support)

    def as_candidate(o):
        return dict(o, id=str(o["id"]),
                    parent_id=None if o["parent_id"] is None else str(o["parent_id"]))
    selectable = [as_candidate(o) for o in detected if flow.selectable(o)]
    report = ev.score(selectable, objects, support)
    pairing = {m["predicted"]: m["truth"] for m in report["matches"]}
    truth_of = {o["id"]: o for o in objects}

    def best_truth(o):
        if not objects:
            return None, 0.
        vals = [ev.iou(o["mask"], t["mask"]) for t in objects]
        j = int(np.argmax(vals))
        return objects[j]["id"], float(vals[j])
    undecided = []
    for o in detected:
        if flow.selectable(o):
            continue
        tid, overlap = best_truth(o)
        cov = o.get("face_coverage_tracked")
        undecided.append(dict(id=int(o["id"]), state=o["state"], axis_count=int(o["axis_count"]),
                              best_truth=tid if overlap >= ev.IOU_MIN else None, best_iou=overlap,
                              face_coverage_min_by_axis=(None if cov is None else
                                                         np.min(np.asarray(cov, dtype=float).reshape(
                                                             len(cov), 3, -1), axis=(0, 2)).tolist())))

    # Detection that stands for each truth object: the matched selectable one, or
    # else the best-overlapping detection in any state.
    stands_for = {t: int(p) for p, t in pairing.items()}
    for t in truth_of:
        if t in stands_for:
            continue
        cands = [(ev.iou(o["mask"], truth_of[t]["mask"]), int(o["id"])) for o in detected]
        cands = [c for c in cands if c[0] >= ev.IOU_MIN]
        if cands:
            stands_for[t] = max(cands)[1]
    links = []
    for ptruth, ctruth in report["truth_nesting_edges"]:
        cid, pid = stands_for.get(ctruth), stands_for.get(ptruth)
        decision = cap["links"].get(cid) if cid is not None else None
        pair = (trace_link(cap, cid, pid) if cid in cap.get("tracks", {}) and pid in cap.get("tracks", {})
                else None)
        links.append(dict(parent_truth=ptruth, child_truth=ctruth, child_detection=cid,
                          parent_detection=pid,
                          child_state=None if cid is None else detected[cid]["state"],
                          parent_state=None if pid is None else detected[pid]["state"],
                          decision=decision, recovered=bool(decision and decision["state"] == "linked"
                                                            and decision["parent"] == pid),
                          reason=_reason(decision, pair), trace=pair))
    true_edges = {(a, b) for a, b in report["truth_nesting_edges"]}
    truth_for = {d: t for t, d in stands_for.items()}
    extra = []
    for cid, link in sorted(cap.get("links", {}).items()):
        if link["state"] == "none":
            continue
        ct = truth_for.get(cid)
        parents = [link["parent"]] if link["state"] == "linked" else link["candidates"]
        if any((truth_for.get(p), ct) in true_edges for p in parents):
            continue  # one of the true links traced above, linked or undecided
        extra.append(dict(child=cid, child_truth=ct, state=link["state"], parent=link["parent"],
                          parent_truth=truth_for.get(link["parent"]), candidates=link["candidates"],
                          candidate_truths=[truth_for.get(p) for p in link["candidates"]]))
    flow_report = {k: report[k] for k in ("truth", "raw_candidates", "unique_candidates",
                                          "scale_duplicates_suppressed", "tp", "fp", "fn",
                                          "matches", "unmatched_candidates", "unmatched_truth",
                                          "truth_nesting_edges", "predicted_nesting_edges",
                                          "tp_nesting", "fp_nesting", "fn_nesting")}
    return dict(kind=kind, seed=seed, flow=flow_report,
                states={s: sum(o["state"] == s for o in detected)
                        for s in (mk.PASS, mk.INDETERMINATE, "ambiguous")},
                undecided=undecided, links=links, extra_links=extra)


# ------------------------------------------------------------------ jobs

def _job(task):
    name, kind, seed, standard = task
    if name == "flow":
        return revised_flow(kind, seed)
    if name == "record":
        return me.process(kind, seed, standard, controls=True)
    if name == "invariance":
        return me.r4_invariance(kind, seed, standard)
    raise ValueError(name)


def _map(tasks, workers):
    if workers <= 1:
        return [_job(t) for t in tasks]
    with mp.Pool(workers) as pool:
        return pool.map(_job, tasks, chunksize=1)


def _archived_flow(results):
    by = {}
    for s in results["scenes"]:
        f = s["methods"]["flow"]
        by[(s["kind"], int(s["seed"]))] = dict(
            found=sorted(m["truth"] for m in f["matches"]), tp=f["tp"], fp=f["fp"],
            raw=f["raw_candidates"], predicted_edges=f["predicted_nesting_edges"],
            tp_nesting=f["tp_nesting"], spheres={n: dict(tp=s["methods"][n]["tp"], fp=s["methods"][n]["fp"])
                                                 for n in ("density_spheres", "local_tide_spheres")})
    return by


def _per_scene_rungs(records, fit, budget):
    """Per-scene found identities at the global budget, over every legal tie choice."""
    out = {}
    for rung in ("R0", "R1", "R2", "R3", "R4", "R5", "flow"):
        x = me.rung_scenes(records, fit, rung)
        sel = ho.sc.select(x, budget)
        g, p = me.identities(records, x, sel)
        for r, f, t in zip(records, sel.fixed, sel.tied):
            key = f"{r['kind']}:{r['seed']}"
            row = out.setdefault(key, {})
            mine = lambda ids: sorted(i.split(":", 2)[2] for i in ids if i.startswith(key + ":"))
            row[rung] = dict(guaranteed=mine(g), possible=mine(p), spend=len(f) + len(t))
    return out


def run(out, workers=1):
    t0 = time.time()
    pairs = archived_scenes()
    fit = me.Fit.from_json(ho.FIT.read_text())
    budget = fit.budget(len(pairs))
    tasks = ([("flow", k, s, None) for k, s in pairs] + [("record", k, s, fit.standard) for k, s in pairs]
             + [("invariance", k, s, fit.standard) for k, s in pairs])
    done = _map(tasks, workers)
    n = len(pairs)
    flows, records, invariance = done[:n], done[n:2*n], done[2*n:]
    archived = _archived_flow(json.loads(RESULTS.read_text()))

    scenes_out, totals = [], dict(archived=0, revised=0, gains=0, losses=0, undecided_losses=0)
    for (kind, seed), fl in zip(pairs, flows):
        a = archived[(kind, seed)]
        now = sorted(m["truth"] for m in fl["flow"]["matches"])
        gains, losses = sorted(set(now) - set(a["found"])), sorted(set(a["found"]) - set(now))
        undecided_truth = {u["best_truth"] for u in fl["undecided"] if u["best_truth"]}
        totals["archived"] += len(a["found"])
        totals["revised"] += len(now)
        totals["gains"] += len(gains)
        totals["losses"] += len(losses)
        totals["undecided_losses"] += len(set(losses) & undecided_truth)
        scenes_out.append(dict(kind=kind, seed=seed, archived_flow=a, revised_flow=fl["flow"],
                               revised_states=fl["states"], gains=gains, losses=losses,
                               losses_now_undecided=sorted(set(losses) & undecided_truth),
                               undecided=fl["undecided"]))
    links = [dict(kind=fl["kind"], seed=fl["seed"], **lk) for fl in flows for lk in fl["links"]]
    extra = [dict(kind=fl["kind"], seed=fl["seed"], **x) for fl in flows for x in fl["extra_links"]]
    result = dict(
        label=LABEL, created=cb._now(), env=cb._env(), seconds=None,
        archived=dict(seeds=str(SEEDS.relative_to(ROOT)), seeds_sha256=_sha(SEEDS),
                      protocol_sha256=_sha(PROTOCOL), results_sha256=_sha(RESULTS),
                      settings="archived flow settings, unchanged; frozen S4 fit (dev/fit.json), not retuned"),
        fit_sha256=_sha(ho.FIT),
        flow_continuity=dict(
            reading="revised against archived flow, both unbudgeted, scored by the archived evaluator",
            truth=sum(f["flow"]["truth"] for f in flows), **totals,
            fp_archived=sum(a["fp"] for a in archived.values()),
            fp_revised=sum(f["flow"]["fp"] for f in flows),
            predicted_links_archived=sum(len(a["predicted_edges"]) for a in archived.values()),
            predicted_links_revised=sum(len(f["flow"]["predicted_nesting_edges"]) for f in flows),
            states=dict((s, sum(f["states"][s] for f in flows)) for s in flows[0]["states"])),
        true_links=dict(count=len(links), recovered=sum(lk["recovered"] for lk in links),
                        transport=TRANSPORT, links=links),
        extra_links=extra,
        rungs=dict(budget=budget, rule="B = round(mean development R4 selections per scene x 27), §6.2",
                   summary=ho.rung_report(records, fit, budget),
                   per_scene=_per_scene_rungs(records, fit, budget)),
        checks=dict(identity=me.identity_check(records, fit, budget),
                    r4_invariance=dict(passed=all(all(v.values()) for v in invariance),
                                       failed=[dict(kind=k, seed=s, result=v)
                                               for (k, s), v in zip(pairs, invariance)
                                               if not all(v.values())])),
        scenes=scenes_out,
        interpretation="Continuity of the revised code with the archived benchmark only; "
                       "identical counts are not required for closure (Dots, 1140f7c).")
    result["seconds"] = time.time() - t0
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("x") as h:
        h.write(json.dumps(result, indent=1, sort_keys=True, default=_json) + "\n")
    return result


def _json(o):
    if isinstance(o, np.generic):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, (set, frozenset, tuple)):
        return list(o)
    raise TypeError(type(o))


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--out", required=True)
    a.add_argument("--workers", type=int, default=1)
    args = a.parse_args(argv)
    r = run(args.out, args.workers)
    fc, tl = r["flow_continuity"], r["true_links"]
    print(f"flow: archived {fc['archived']}/{fc['truth']}, revised {fc['revised']}/{fc['truth']}, "
          f"gains {fc['gains']}, losses {fc['losses']}; true links {tl['recovered']}/{tl['count']}; "
          f"extra links {len(r['extra_links'])}; checks identity {r['checks']['identity']['passed']}, "
          f"invariance {r['checks']['r4_invariance']['passed']}; {r['seconds']:.0f} s")


if __name__ == "__main__":
    main()

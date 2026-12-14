"""Plan §4.2, M11 velocity-free arm (Dots finding 6a).

The archived M11 nested score is a linked rank-1 -> 2 -> 3 chain from the M10
detector, read once per geometry from one development scene, times a sheet
e-fold ratio computed from each case's own inputs (a mass-dependent surface
density, the sheet dimensions, the residence time and the seed fraction).
The chain depends on velocity through strain proposals and parent flux.

This arm replaces only the geometry readout:
- proposals, deduplication, tracking and all-epoch eligibility are the S4
  shared density pipeline (`pipeline.shared`), which reads no velocity;
- parent links are the S4-01 rules (`tracks.parent_links`: containment and
  orientation at every epoch, complete co-present tracks) with no flux term;
- whether a sheet (rank 1) and a filament (rank 2) are present is read from
  the eligible density-only tracks.
Every case keeps its own sheet inputs, so `experiments.m11.cases` recomputes
the e-fold ratio per case exactly as archived.

A chain is "present" when some rank-3 track links to a rank-2 track that links
to a rank-1 track. Tied parents (several passing with equal scores) still give
a chain when every tied choice completes it. When no chain is certain but an
indeterminate link, or a tie only some of whose choices complete it, could
give one, the chain is "indeterminate": the score is reported as bounds
[0, ratio] and the pass as undecided, never as a pass or a fail.

The revised scores go in a new file (m11-density-arm.json). The archived
fixed-threshold check and m11-budget.json stay as recorded.
"""
import argparse
import hashlib
import json
from pathlib import Path
from unittest import mock

import numpy as np

from experiments.m10.scenes import DEVELOPMENT_SEEDS, create_scene
from experiments.m11 import cases
from experiments.s4 import m11_budget
from experiments.s4 import methods as me
from experiments.s4 import pipeline as pl
from experiments.s4 import tracks as tk

KIND = {"nested": "nested", "independent_knot": "knot",
        "sheet_only": "sheet_only", "disconnected_tracks": "disconnected_crossing"}
FIT = Path(__file__).with_name("dev")/"fit.json"


def linkable(cands, positions):
    """Eligible shared-pipeline tracks in the form `tracks.parent_links` takes."""
    p = np.asarray(positions, dtype=float)
    xyz = np.stack(np.meshgrid(p, p, p, indexing="ij"), axis=-1)
    out = {}
    for i, c in enumerate(cands):
        if c["state"] != "eligible":
            continue
        out[i] = dict(axis_count=c["axis_count"], members=[
            None if a is None else dict(center=a["center"], axes=a["axes"],
                                        halfwidths=a["halfwidths"], points=xyz[a["mask"]])
            for a in c["members"]])
    return out


def chains(tracks, links):
    """(chains, chain state) from per-track parent links.

    A "linked" parent is certain. An "ambiguous" link means several parents
    pass the S4-01 test with tied scores: a parent exists, only which one is
    open, so a chain is certain when every tied parent completes it. An
    "indeterminate" link may or may not pass, so it can only make a chain
    possible. Each chain is [sheet, filament, knot], where a tied position
    lists its alternatives.
    """
    def step(cid, want):
        """('yes' | 'maybe' | 'no', parents of rank `want` that may apply)."""
        link = links.get(cid) or dict(state="none", candidates=[])
        cands = [p for p in link.get("candidates", []) if tracks[p]["axis_count"] == want]
        if link["state"] == "linked" and tracks[link["parent"]]["axis_count"] == want:
            return "yes", [link["parent"]]
        if link["state"] == "ambiguous" and cands:
            return ("yes" if len(cands) == len(link["candidates"]) else "maybe"), cands
        if link["state"] == "indeterminate" and cands:
            return "maybe", cands
        return "no", []

    found, open_ = [], False
    for k in sorted(tracks):
        if tracks[k]["axis_count"] != 3:
            continue
        sure, fils = step(k, 2)
        results = {f: step(f, 1) for f in fils}
        states = [r[0] for r in results.values()]
        if sure == "yes" and states and all(x == "yes" for x in states):
            sheets = sorted({s for _, ss in results.values() for s in ss})
            found.append([sheets[0] if len(sheets) == 1 else sheets,
                          fils[0] if len(fils) == 1 else fils, k])
        elif any(x in ("yes", "maybe") for x in states):
            open_ = True
    state = "present" if found else ("indeterminate" if open_ else "absent")
    return found, state


def density_readout(geometry, standard):
    kind = KIND[geometry]
    seed = DEVELOPMENT_SEEDS[kind]
    scene = create_scene(kind, seed)
    observed = {k: v for k, v in scene.items() if k not in ("truth", "pattern_velocity")}
    cands = pl.shared(observed, standard)
    tracks = linkable(cands, observed["positions"])
    links = tk.parent_links(tracks, tk.TrackRules(), extra=None)
    found, state = chains(tracks, links)
    return dict(scene_kind=kind, scene_seed=seed, arm="density-only (S4 shared pipeline, no flux)",
                ranks=[t["axis_count"] for t in tracks.values()], chains=found, chain_state=state,
                link_states={str(k): v["state"] for k, v in links.items()},
                parent_edges=[], tracks=dict(eligible=len(tracks), all=len(cands)))


def case_records(standard):
    """M11's case factorial with the density-only geometry readout."""
    readouts = {g: density_readout(g, standard) for g in cases.GEOMETRIES}
    with mock.patch.object(cases, "geometry_readout", lambda g: readouts[g]):
        rows = cases.candidates()
    for r in rows:
        n = r["early_nested"]
        st = n["geometry"]["chain_state"]
        ratio = (n["sheet_model"]["e_folds_available"]/n["sheet_model"]["required_e_folds"]
                 if n["sheet_model"] is not None else 0.)
        n["chain_state"] = st
        if st == "indeterminate":
            n.update(score=None, score_bounds=[0., ratio], **{"pass": None})
        else:
            n["score_bounds"] = [n["score"], n["score"]]
        n["definition"] = ("density-only linked rank-1→2→3 chain (S4 pipeline, S4-01 parent rules, "
                           "no flux) plus the case's own finite sheet e-fold screen")
    return readouts, rows


def report(standard, archived_records):
    readouts, rows = case_records(standard)
    archived = {r["id"]: r["early_nested"] for r in archived_records}
    table = [dict(id=r["id"], geometry=r["geometry_case"], archived_score=archived[r["id"]]["score"],
                  archived_pass=archived[r["id"]]["pass"], density_chain=r["early_nested"]["chain_state"],
                  density_score=r["early_nested"]["score"], density_bounds=r["early_nested"]["score_bounds"],
                  density_pass=r["early_nested"]["pass"])
             for r in rows]
    decided = all(r["early_nested"]["pass"] is not None for r in rows)
    return dict(
        scope="M11 velocity-free arm (plan §4.2): chain from the density-only detection, "
              "sheet e-fold recomputed per case. The archived fixed-threshold check is unchanged.",
        readouts=readouts, cases=table,
        budget=m11_budget.report(rows) if decided else
        "not computed: some chains are indeterminate, so the scores are bounds",
        changed=[t["id"] for t in table if t["density_pass"] != t["archived_pass"]])


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--fit", type=Path, default=FIT, help="development fit (stage-2 standardization)")
    p.add_argument("--archive", type=Path, default=m11_budget.ARCHIVE)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args(argv)
    fit = me.Fit.from_json(a.fit.read_text())
    res = report(fit.standard, json.loads(a.archive.read_text())["case_records"])
    res.update(fit_digest=fit.digest(), archive_sha256=hashlib.sha256(a.archive.read_bytes()).hexdigest())
    a.out.write_text(json.dumps(res, indent=1, allow_nan=False, default=_plain) + "\n")
    print(json.dumps(dict(readouts={g: {k: v[k] for k in ("chain_state", "ranks", "chains")}
                                    for g, v in res["readouts"].items()},
                          changed=len(res["changed"])), default=_plain))
    return 0


def _plain(x):
    if isinstance(x, (np.floating, np.integer, np.bool_)):
        return x.item()
    if isinstance(x, np.ndarray):
        return x.tolist()
    raise TypeError(type(x))


if __name__ == "__main__":
    raise SystemExit(main())

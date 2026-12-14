"""Development-only diagnostic on spent tuning set 5: which truth objects
R5 and the closed R5s candidates (V1, V2) recover at the same global budget,
and where each method spends its selections.

Set 5 was used to fit and choose (plan 286d12d, result 660f6ed, stop
confirmed by Dots in 3ade19c). Nothing here can validate a revision; set 6
stays unopened.

Usage: set5_identities.py SET5.pkl CHOICE.json > set5_identities.txt
"""
import collections
import json
import pickle
import sys
from pathlib import Path

import numpy as np

from experiments.s4 import methods as me, scoring as sc
from experiments.s4.sheets import r5s

NULL_KINDS = ("density_peak", "shear", "throughflow", "transient")


def method_scenes(recs, fit, choice):
    out = {"R4": me.rung_scenes(recs, fit, "R4"), "R5": me.rung_scenes(recs, fit, "R5")}
    for name in ("V1", "V2"):
        p = r5s.Params(**choice["candidates"][name]["params"])
        out[name] = r5s.scenes_for(recs, p, fit)
    return out


def truth_class(ident):
    kind, _, tid = ident.split(":")
    return f"{kind}/{tid}"


def picks(recs, scenes_, sel):
    """Selections by scene kind and by axis count (fixed picks; ties listed apart)."""
    by_kind, by_ac, by_kind_ac = collections.Counter(), collections.Counter(), collections.Counter()
    for r, s, f in zip(recs, scenes_, sel.fixed):
        for i in f:
            by_kind[r["kind"]] += 1
            by_ac[s.axis_counts[i]] += 1
            by_kind_ac[(r["kind"], s.axis_counts[i])] += 1
    return by_kind, by_ac, by_kind_ac


def matched_rank(rec, scene, ident, cutoff):
    """Best score among candidates matching the truth object, relative to the cutoff."""
    tid = ident.split(":")[2]
    j = rec["truth_ids"].index(tid)
    ok = np.nonzero(scene.cand_truth_iou[:, j] >= sc.IOU_MIN)[0]
    if not len(ok):
        return None, None
    i = ok[np.argmax(scene.scores[ok])]
    return float(scene.scores[i] - cutoff), int(scene.axis_counts[i])


def main(set5, choice_path):
    recs = pickle.loads(Path(set5).read_bytes())
    choice = json.loads(Path(choice_path).read_text())
    fit = r5s.frozen_fit()
    B = r5s.budget(fit, len(recs))
    ms = method_scenes(recs, fit, choice)
    sels = {k: sc.select(v, B) for k, v in ms.items()}
    ids = {k: me.identities(recs, ms[k], sels[k]) for k in ms}
    truth = sorted(f"{r['kind']}:{r['seed']}:{t}" for r in recs for t in r["truth_ids"])

    print("Development-only diagnostic on spent tuning set 5 (270 scenes).")
    print(f"Budget B = {B}. Tied candidates at the cutoff: "
          + ", ".join(f"{k} {sum(map(len, s.tied))}" for k, s in sels.items()))
    print()
    print("Recovered truth objects by class (guaranteed under every tie choice):")
    classes = sorted({truth_class(t) for t in truth})
    print(f"{'class':32s} {'n':>3s} " + " ".join(f"{k:>4s}" for k in ms))
    for c in classes:
        n = sum(truth_class(t) == c for t in truth)
        print(f"{c:32s} {n:3d} " + " ".join(f"{sum(truth_class(t) == c for t in ids[k][0]):4d}" for k in ms))
    print(f"{'total':32s} {len(truth):3d} " + " ".join(f"{len(ids[k][0]):4d}" for k in ms))
    for k in ms:
        assert ids[k][0] == ids[k][1], f"{k}: tie discretion"

    def diff(a, b):
        gain = ids[a][0] - ids[b][0]
        loss = ids[b][0] - ids[a][0]
        print()
        print(f"{a} against {b}: {len(gain)} gained, {len(loss)} lost, net {len(gain) - len(loss):+d}")
        cg = collections.Counter(map(truth_class, gain))
        cl = collections.Counter(map(truth_class, loss))
        for c in classes:
            if cg[c] or cl[c]:
                print(f"  {c:32s} +{cg[c]:<3d} -{cl[c]:<3d} net {cg[c] - cl[c]:+d}")
        return gain, loss

    gain, loss = diff("V2", "R5")
    diff("V1", "R5")
    diff("V2", "V1")
    diff("V2", "R4")

    print()
    print("Where the budget goes (fixed picks by scene kind):")
    pk = {k: picks(recs, ms[k], sels[k]) for k in ms}
    kinds = sorted({r["kind"] for r in recs})
    print(f"{'scene kind':24s} " + " ".join(f"{k:>4s}" for k in ms))
    for kd in kinds:
        print(f"{kd:24s} " + " ".join(f"{pk[k][0][kd]:4d}" for k in ms))
    print(f"{'null kinds (no truth)':24s} " + " ".join(f"{sum(pk[k][0][x] for x in NULL_KINDS):4d}" for k in ms))
    print()
    print("Fixed picks by candidate axis count:")
    for ac in (1, 2, 3):
        print(f"  axis count {ac}: " + " ".join(f"{k} {pk[k][1][ac]}" for k in ms))
    print()
    print("Picks by scene kind and axis count, R5 -> V2 (changed cells only):")
    for kd in kinds:
        for ac in (1, 2, 3):
            a, b = pk["R5"][2][(kd, ac)], pk["V2"][2][(kd, ac)]
            if a != b:
                print(f"  {kd:24s} ac={ac}: {a:3d} -> {b:3d} ({b - a:+d})")

    print()
    print("Objects V2 lost against R5: best matching candidate, score minus cutoff")
    by = {r["kind"] + ":" + str(r["seed"]): (r, i) for i, r in enumerate(recs)}
    for t in sorted(loss):
        k, s, _ = t.split(":")
        r, i = by[f"{k}:{s}"]
        m5 = matched_rank(r, ms["R5"][i], t, sels["R5"].cutoff)
        m2 = matched_rank(r, ms["V2"][i], t, sels["V2"].cutoff)
        print(f"  {t:36s} R5 {m5[0]:+.3f} (ac {m5[1]})  V2 {m2[0]:+.3f} (ac {m2[1]})")


if __name__ == "__main__":
    main(*sys.argv[1:3])

"""R5s, the shape-aware velocity score of the accepted sheet plan (§3.2, §3.3).

Three candidates, each fitted once on tuning set 5 and locked:

- V1: flux_net divided by the candidate's own density-derived axis count;
  only that feature's moments are refitted on set 5 (finite values pooled
  over all eligible candidates); contraction and frame speed keep the frozen
  moments; frozen velocity weights.
- V2: each velocity feature standardised within axis count (1, 2, 3) with
  set-5 moments; an empty group, or a non-finite or zero spread, falls back
  to the pooled set-5 moments; frozen velocity weights.
- V3: V1's moments, velocity weights from `methods.tune_velocity` unchanged
  (32 settings, seed 4405, worst-tie total recovery at the set-5 budget).

All keep the frozen R4 part of the score, the missing-feature flag and the
neutral (zero) contribution of a missing feature. A pooled moment that is not
finite, or a zero pooled spread, stops the fit.

Usage:
  r5s.py records MANIFEST OUT.pkl        process a manifest's scenes
  r5s.py choose SET5.pkl OUT.json        fit V1 to V3, apply the §3.3 rule
  r5s.py veto CHOICE.json SET6.pkl OUT.json   one look on set 6
"""
import hashlib
import json
import pickle
import sys
import time
from dataclasses import dataclass, asdict, replace
from pathlib import Path

import numpy as np

from experiments.s4 import holdout as ho, methods as me, pipeline as pl, scoring as sc

FEATURES = pl.VELOCITY_FEATURES
FLUX = FEATURES.index("flux_net")
MARGIN_COUNT = 2          # 2 of 30 sheet_only scenes (§3.3 condition 3)
ORDER = ("V1", "V2", "V3")


class Stop(Exception):
    pass


def frozen_fit():
    return me.Fit.from_json(ho.FIT.read_text())


def budget(fit, n):
    return int(round(fit.mean_selections["R4"]*n))


def transformed(rec, name):
    """The velocity block as the candidate sees it (V1 and V3 divide flux by axis count)."""
    v = np.array(rec["velocity"], dtype=float).reshape(len(rec["keys"]), len(FEATURES))
    if name in ("V1", "V3") and len(v):
        v[:, FLUX] = v[:, FLUX]/np.asarray(rec["axis_counts"], dtype=float)
    return v


def _pooled(x):
    mu, sd = np.nanmean(x, axis=0), np.nanstd(x, axis=0)
    if not (np.isfinite(mu).all() and np.isfinite(sd).all() and (sd > 0).all()):
        raise Stop("pooled velocity moments not finite or zero spread")
    return mu, sd


@dataclass
class Params:
    name: str
    mu: dict          # axis count (str) -> list, or "all" -> list
    sd: dict
    weights: dict

    def moments(self, ac):
        key = str(int(ac)) if str(int(ac)) in self.mu else "all"
        return np.asarray(self.mu[key]), np.asarray(self.sd[key])


def fit_params(records, name, fit):
    allv = np.concatenate([transformed(r, name) for r in records if len(r["keys"])])
    if name in ("V1", "V3"):
        mu, sd = np.array(fit.velocity_mu, float), np.array(fit.velocity_sd, float)
        pmu, psd = _pooled(allv[:, [FLUX]])
        mu[FLUX], sd[FLUX] = pmu[0], psd[0]
        p = Params(name, {"all": mu.tolist()}, {"all": sd.tolist()}, dict(fit.velocity_weights))
        if name == "V3":
            w, rep = me.tune_velocity([dict(r, velocity=transformed(r, name)) for r in records],
                                      replace(fit, velocity_mu=mu.tolist(), velocity_sd=sd.tolist()),
                                      budget(fit, len(records)))
            p.weights = {k: float(v) for k, v in w.items()}
        return p
    if name == "V2":
        pmu, psd = _pooled(allv)
        acs = np.concatenate([np.asarray(r["axis_counts"]) for r in records if len(r["keys"])])
        mu, sd = {"all": pmu.tolist()}, {"all": psd.tolist()}
        for ac in (1, 2, 3):
            x = allv[acs == ac]
            with np.errstate(all="ignore"):
                m = np.nanmean(x, axis=0) if len(x) else np.full(len(FEATURES), np.nan)
                s = np.nanstd(x, axis=0) if len(x) else np.full(len(FEATURES), np.nan)
            bad = ~(np.isfinite(m) & np.isfinite(s) & (s > 0))
            mu[str(ac)] = np.where(bad, pmu, m).tolist()
            sd[str(ac)] = np.where(bad, psd, s).tolist()
        return Params(name, mu, sd, dict(fit.velocity_weights))
    raise ValueError(name)


def score(rec, params, fit, weights=None):
    """R4 part plus the standardised velocity block; missing features are flagged and neutral."""
    base = me.zfeatures(rec, fit)@me._wvec(fit.weights["R4"])
    v = transformed(rec, params.name)
    if not len(v):
        return base, np.zeros(0, dtype=bool)
    u = np.empty_like(v)
    for i, ac in enumerate(rec["axis_counts"]):
        mu, sd = params.moments(ac)
        u[i] = (v[i] - mu)/sd
    flagged = ~np.isfinite(u).all(axis=1)
    u = np.where(np.isfinite(u), u, 0.)
    w = params.weights if weights is None else weights
    return base + u@np.array([w.get(f, 0.) for f in FEATURES], float), flagged


def scenes_for(records, params, fit, weights=None):
    out = []
    for r in records:
        s, flagged = score(r, params, fit, weights)
        out.append(me.scene_of(r, s, flagged))
    return out


def counts(records, copies, B):
    """Worst/best tie bounds, total and sheet_only, at one global selection."""
    sel = sc.select(copies, B)
    w = [1. if r["kind"] == "sheet_only" else 0. for r in records]
    return dict(total=list(map(float, sc.bounds(copies, sel))), sheet_only=list(map(float, sc.bounds(copies, sel, w))),
                spend=int(sel.spend), flagged_share=sc.flagged_share(copies, sel),
                n_sheet_only=int(sum(w)))


def references(records, fit):
    B = budget(fit, len(records))
    return dict(B=B, R4=counts(records, me.rung_scenes(records, fit, "R4"), B),
                R5=counts(records, me.rung_scenes(records, fit, "R5"), B))


def qualifies(c, ref):
    """§3.3: all three jointly, worst-case ties (lower against upper)."""
    r4, r5 = ref["R4"], ref["R5"]
    checks = dict(
        total_at_least_R5=c["total"][0] >= r5["total"][1],
        sheet_above_R5=c["sheet_only"][0] > r5["sheet_only"][1],
        sheet_within_margin_of_R4=c["sheet_only"][0] >= r4["sheet_only"][1] - MARGIN_COUNT)
    return all(checks.values()), checks


def zero_weight_identity(records, params, fit):
    """R5s with zero velocity weights must score exactly as R4."""
    zero = dict.fromkeys(FEATURES, 0.)
    for r in records:
        s, _ = score(r, params, fit, zero)
        if not np.array_equal(s, me.score(r, fit, "R4")):
            return False
    return True


def choose(records, fit):
    ref = references(records, fit)
    out = dict(budget=ref["B"], references=ref, candidates={})
    for name in ORDER:
        try:
            p = fit_params(records, name, fit)
        except Stop as e:
            out["candidates"][name] = dict(stopped=str(e))
            continue
        c = counts(records, scenes_for(records, p, fit), ref["B"])
        ok, checks = qualifies(c, ref)
        out["candidates"][name] = dict(params=asdict(p), counts=c, qualifies=ok, checks=checks,
                                       zero_weight_identity=zero_weight_identity(records, p, fit))
    q = [n for n in ORDER if out["candidates"][n].get("qualifies")]
    # Highest total lower bound; ties to V1, then V2, then V3.
    out["chosen"] = max(q, key=lambda n: (out["candidates"][n]["counts"]["total"][0], -ORDER.index(n))) if q else None
    return out


def veto(choice, records, fit):
    name = choice["chosen"]
    if name is None:
        raise Stop("no candidate qualified on set 5")
    p = Params(**choice["candidates"][name]["params"])
    ref = references(records, fit)
    c = counts(records, scenes_for(records, p, fit), ref["B"])
    ok, checks = qualifies(c, ref)
    return dict(chosen=name, budget=ref["B"], references=ref, counts=c, passes=ok, checks=checks,
                zero_weight_identity=zero_weight_identity(records, p, fit))


def _records(manifest, out):
    fit = frozen_fit()
    m = json.loads(Path(manifest).read_text())
    recs, t0 = [], time.time()
    for kind, seed in m["scenes"]:
        recs.append(me.process(kind, seed, fit.standard))
    Path(out).write_bytes(pickle.dumps(recs))
    print(f"{len(recs)} scenes in {time.time() - t0:.0f} s")


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "records":
        _records(sys.argv[2], sys.argv[3])
    elif cmd == "choose":
        recs = pickle.loads(Path(sys.argv[2]).read_bytes())
        res = choose(recs, frozen_fit())
        res["records_sha256"] = _sha(sys.argv[2])
        Path(sys.argv[3]).write_text(json.dumps(res, indent=1) + "\n")
        print(json.dumps({k: res[k] for k in ("budget", "chosen")}))
    elif cmd == "veto":
        choice = json.loads(Path(sys.argv[2]).read_text())
        recs = pickle.loads(Path(sys.argv[3]).read_bytes())
        res = veto(choice, recs, frozen_fit())
        res["records_sha256"] = _sha(sys.argv[3])
        Path(sys.argv[4]).write_text(json.dumps(res, indent=1) + "\n")
        print(json.dumps({k: res[k] for k in ("chosen", "passes", "checks")}))
    else:
        raise SystemExit(__doc__)

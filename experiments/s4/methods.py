"""S4-03 on development scenes: scene records, the development fit, rungs R0 to R5.

Nothing here reads a holdout seed. Development scene sets come from four seed
spaces, disjoint from each other, from the archived development seeds
(7100-7108) and from the archived holdout seeds (about 1.0e9 to 1.9e9):

    seed = base + set * 10_000 + kind_index * 1_000 + j     (j < 1_000)

A scene is processed once into a compact record (features, velocity features,
mask overlaps with truth and with each other); everything after that, the fit,
calibration and precision, works on records.

Interpretations recorded for review (plan §4.1, §4.2, §6.2):
- the dev operating point selects, per scene, candidates whose score lies above
  the dev score quantile q; q runs over 0.00, 0.01, ..., 0.99 and maximizes dev
  F1 (fp counted after the evaluator duplicate rule); ties take the higher q;
- ranking across scenes uses raw scores, under pre-run amendment 1
  (`docs/drafts/s4-amendment-1.md`): the frozen plan ranks on the development
  percentile transform, an empirical CDF that is a step function, so distinct
  unseen scores in one bin (or above the development maximum) would tie. Raw
  scores keep those apart. Noisy calibration copies are ranked by their raw
  noisy score. The empirical quantile is kept for the F1 operating point q
  and for B (Dots finding 2);
- R4 tries 32 weight settings: setting 0 is the declared prior, settings 1-31
  are N(0, 1) draws (seeded) scaled to the prior's norm; the best dev F1 wins,
  ties to the lower index;
- R5 tries 32 velocity settings with R4 frozen: setting 0 is v = 0, settings
  1-31 are N(0, 1) draws (seeded) scaled to R4's weight norm; the objective is
  dev recovery (lower tie bound) at R4's dev selection count as one global
  budget; ties to the lower index, so v = 0 wins unless velocity helps on dev;
- controls: R0 spheres on the first frame (archived radii and quantile);
  R1 the same spheres on the mean density over early epochs (no tide); both
  rank across scenes by the aperture mean density, because the archived
  within-scene percentile saturates at 1.0 and ties most candidates;
  R2 its own first-epoch-only candidate list (proposals, eligibility and
  shape features from the first frame alone, `pipeline.first_frame`); R3
  R4's candidates scored on shape and temporal features without tide. R2 and
  R3 are tuned exactly as R4 (32 settings, the prior restricted to their
  features); R2's features are standardized on its own list.
"""
from dataclasses import dataclass
import hashlib
from itertools import combinations
import math
import json

import numpy as np
from scipy.optimize import linear_sum_assignment

from experiments.m10 import evaluate as ev
from experiments.m10 import scenes
from experiments.s4 import flow
from experiments.s4 import pipeline as pl
from experiments.s4 import scoring as sc

SEED_BASE = dict(tuning=100_000_000, calibration=200_000_000, precision=300_000_000,
                 sigma=400_000_000)
SETTINGS = 32
SEARCH_SEED = dict(R4=4_401, R5=4_405, R2=4_402, R3=4_403)
Q_GRID = tuple(i/100 for i in range(100))
PRIOR = dict(density=1., hessian_strength=1., persistence=1., growth=.5)
R2_FEATURES = pl.SHAPE_ONLY
R3_FEATURES = tuple(f for f in pl.R4_FEATURES if f != "tide")
SPHERE_RADII = (2, 3, 5)
SPHERE_QUANTILE = .999
SUBSETS = dict(S1=("nested",), S2=("sheet_only", "filament"))


def scene_seeds(space, set_index, per_kind):
    if not 0 <= per_kind < 1000 or set_index < 0:
        raise ValueError("per_kind must be below 1000 and set_index non-negative")
    base = SEED_BASE[space] + set_index*10_000
    return [(kind, base + ki*1000 + j) for ki, kind in enumerate(scenes.KINDS) for j in range(per_kind)]


def _observed(scene):
    return {k: v for k, v in scene.items() if k not in ("truth", "pattern_velocity")}


def _iou(a, b):
    return sc._iou_matrix(a, b)


def _overlaps(masks, truth_masks):
    return dict(cand_truth_iou=_iou(masks, truth_masks).astype(np.float32),
                cand_cand_iou=_iou(masks, masks).astype(np.float32))


def _spheres(density, axis, support):
    """Archived sphere candidates; the score for global ranking is the aperture mean.

    The archived score is a within-scene percentile, which saturates at 1.0 for
    many local maxima, so it cannot rank across scenes (most candidates tie).
    The aperture mean density at the candidate centre and radius is the
    quantity that percentile ranks, and it is comparable across scenes.
    """
    bank = ev.ApertureBank(density, axis, support)
    out = []
    for c in ev.candidates_spherical(bank, radii=list(SPHERE_RADII), quantile=SPHERE_QUANTILE):
        centre = tuple(int(np.argmin(np.abs(axis - v))) for v in c["center"])
        radius = next(r for r in SPHERE_RADII
                      if np.array_equal(bank.mask(centre, r), c["mask"]))
        avg, _ = bank.mean(radius)
        out.append(dict(c, score=float(avg[centre]), archived_rank=c["score"]))
    # Revised ranking (accepted by Dots, 0358e25): global rank by aperture mean
    # density contrast; the archived within-scene rank is kept beside it.
    return out


def process(kind, seed, standard, *, controls=False, n=40, cfg=pl.PipelineConfig(), sensitivity=False):
    """One scene as a compact record.

    `cfg` changes the shared pipeline (the alternative scale set of the
    sensitivity grid); `sensitivity` adds R5's velocity block under the other
    moving frames and boundary factors, on the same frozen list.
    """
    scene = scenes.create_scene(kind, seed, n)
    obs = _observed(scene)
    support = np.asarray(obs.get("valid_mask", np.ones_like(obs["density"])), dtype=bool)
    truth = ev.truth_objects(scene, support)
    truth_masks = [t["mask"] for t in truth]
    frozen = pl.shared(obs, standard, cfg)
    vel = pl.velocity_block(obs, frozen, cfg)
    eligible = [c for c in frozen if c["state"] == "eligible"]

    def varray(block):
        return np.array([[np.nan if block[c["key"]][f] is None else block[c["key"]][f]
                          for f in pl.VELOCITY_FEATURES] for c in eligible],
                        dtype=float).reshape(len(eligible), len(pl.VELOCITY_FEATURES))
    rec = dict(kind=kind, seed=int(seed), n_truth=len(truth), truth_ids=[t["id"] for t in truth],
               counts=dict(eligible=len(eligible),
                           ineligible=sum(c["state"] == "ineligible" for c in frozen),
                           ambiguous=sum(c["state"] == "ambiguous" for c in frozen)),
               keys=[repr(c["key"]) for c in eligible],
               axis_counts=[int(c["axis_count"]) for c in eligible],
               features=np.array([[c["features"][f] for f in pl.R4_FEATURES] for c in eligible],
                                 dtype=float).reshape(len(eligible), len(pl.R4_FEATURES)),
               velocity=varray(vel),
               **_overlaps([c["mask"] for c in eligible], truth_masks))
    if sensitivity:
        drift = np.asarray(scene["pattern_velocity"], dtype=float)
        rec["velocity_sensitivity"] = {
            name: varray(pl.velocity_block(obs, frozen, cfg, **kw)) for name, kw in (
                ("frame_zero", dict(frame_mode="zero")),
                ("frame_true", dict(frame_mode="true", drift=drift)),
                ("boundary_0.85", dict(boundary_factor=.85)),
                ("boundary_1.15", dict(boundary_factor=1.15)))}
    first = pl.first_frame(obs, standard, cfg)
    r2 = [c for c in first if c["state"] == "eligible"]
    rec["r2"] = dict(counts=dict(eligible=len(r2), ineligible=sum(c["state"] == "ineligible" for c in first)),
                     axis_counts=[int(c["axis_count"]) for c in r2],
                     features=np.array([[c["features"][f] for f in R2_FEATURES] for c in r2],
                                       dtype=float).reshape(len(r2), len(R2_FEATURES)),
                     **_overlaps([c["mask"] for c in r2], truth_masks))
    if controls:
        axis = np.asarray(obs["positions"], dtype=float)
        frames = np.asarray(obs.get("density_frames", [obs["density"]]), dtype=float)
        rec["controls"] = {}
        for name, dens in (("R0", frames[0] - 1.), ("R1", frames.mean(axis=0) - 1.)):
            cands = _spheres(dens, axis, support)
            rec["controls"][name] = dict(scores=np.array([c["score"] for c in cands], dtype=float),
                                         archived_rank=np.array([c["archived_rank"] for c in cands],
                                                                dtype=float),
                                         axis_counts=[0]*len(cands),
                                         **_overlaps([c["mask"] for c in cands], truth_masks))
        detected = flow.detect(obs)
        found = [o for o in detected if flow.selectable(o)]
        rec["controls"]["flow"] = dict(scores=np.array([o["strength"] for o in found], dtype=float),
                                       axis_counts=[int(o["axis_count"]) for o in found],
                                       ids=[o["id"] for o in found],
                                       **_overlaps([o["mask"] for o in found], truth_masks))
        rec["controls"]["flow_counts"] = dict(
            selectable=len(found),
            indeterminate=sum(o.get("state") == "indeterminate" for o in detected),
            ambiguous=sum(o.get("state") == "ambiguous" for o in detected))
    return rec


# ---------------------------------------------------------------- the fit

def fit_standard(collected):
    """Stage-2 standardization: per scale (mean, SD) of raw proposal strengths."""
    out = {}
    for scale, vals in sorted(collected.items()):
        v = np.asarray(vals, dtype=float)
        sd = float(v.std())
        out[scale] = (float(v.mean()), sd if sd > 0 else 1.)
    return out


def collect_strengths(seeds, n=40, cfg=pl.PipelineConfig()):
    got = {}
    for kind, seed in seeds:
        pl.shared(_observed(scenes.create_scene(kind, seed, n)), {}, cfg, collect=got)
    return got


def _moments(x):
    mu = np.nanmean(x, axis=0) if len(x) else np.zeros(x.shape[1])
    sd = np.nanstd(x, axis=0) if len(x) else np.ones(x.shape[1])
    mu = np.where(np.isfinite(mu), mu, 0.)
    sd = np.where(np.isfinite(sd) & (sd > 0), sd, 1.)
    return mu, sd


@dataclass
class Fit:
    standard: dict
    feature_mu: list
    feature_sd: list
    r2_mu: list
    r2_sd: list
    velocity_mu: list
    velocity_sd: list
    weights: dict          # rung -> {feature: weight} (R2, R3, R4)
    velocity_weights: dict  # feature -> weight (R5)
    q: dict                # rung -> threshold
    dev_scores: dict       # rung -> sorted dev scores (percentile transform)
    mean_selections: dict  # rung -> selections per dev scene at q
    report: dict

    def to_json(self):
        return json.dumps(self.__dict__, sort_keys=True, indent=1, default=float)

    @classmethod
    def from_json(cls, text):
        d = json.loads(text)
        d["standard"] = {k: tuple(v) for k, v in d["standard"].items()}
        return cls(**d)

    def digest(self):
        return hashlib.sha256(self.to_json().encode()).hexdigest()

    def budget(self, n_scenes, rung="R4"):
        """§6.2: B = round(mean dev selections per scene at q x scenes)."""
        return int(round(self.mean_selections[rung]*n_scenes))

    def percentile(self, s, rung):
        dev = np.asarray(self.dev_scores[rung])
        return np.searchsorted(dev, s, side="right")/len(dev)


def zfeatures(rec, fit):
    return (rec["features"] - np.asarray(fit.feature_mu))/np.asarray(fit.feature_sd)


def ufeatures(rec, fit):
    u = (rec["velocity"] - np.asarray(fit.velocity_mu))/np.asarray(fit.velocity_sd)
    flagged = ~np.isfinite(u).all(axis=1) if len(u) else np.zeros(0, dtype=bool)
    return np.where(np.isfinite(u), u, 0.), flagged


def _wvec(weights, features=pl.R4_FEATURES):
    return np.array([weights.get(f, 0.) for f in features], dtype=float)


def z2features(rec, fit):
    return (rec["r2"]["features"] - np.asarray(fit.r2_mu))/np.asarray(fit.r2_sd)


def score(rec, fit, rung, *, velocity_weights=None, weights=None):
    """Raw score of a rung on a record's candidates; R5 also returns flags."""
    if rung == "R2":
        return z2features(rec, fit)@_wvec(weights or fit.weights["R2"], R2_FEATURES)
    if weights is not None:
        return zfeatures(rec, fit)@_wvec(weights)
    if rung in ("R3", "R4"):
        return zfeatures(rec, fit)@_wvec(fit.weights[rung])
    if rung == "R5":
        vw = fit.velocity_weights if velocity_weights is None else velocity_weights
        u, flagged = ufeatures(rec, fit)
        v = np.array([vw.get(f, 0.) for f in pl.VELOCITY_FEATURES], dtype=float)
        return zfeatures(rec, fit)@_wvec(fit.weights["R4"]) + u@v, flagged
    raise ValueError(rung)


def scene_of(rec, scores, flagged=None, control=None):
    src = rec if control is None else (rec["r2"] if control == "R2" else rec["controls"][control])
    return sc.Scene(kind=rec["kind"], scores=scores, axis_counts=list(src["axis_counts"]),
                    cand_truth_iou=src["cand_truth_iou"], cand_cand_iou=src["cand_cand_iou"],
                    n_truth=rec["n_truth"], flagged=flagged, label=f"{rec['kind']}:{rec['seed']}")


def threshold_f1(scenes_, dev_sorted, q):
    """Dev F1 when each scene selects candidates above the dev score quantile q."""
    dev = np.asarray(dev_sorted)
    tp = fp = n = sel = 0
    for s in scenes_:
        pct = np.searchsorted(dev, s.scores, side="right")/len(dev)
        chosen = np.nonzero(pct > q)[0]
        kept = s.kept(chosen)
        found = s.matched(chosen)
        tp += found
        fp += len(kept) - found
        n += s.n_truth
        sel += len(chosen)
    fn = n - tp
    f1 = 2*tp/(2*tp + fp + fn) if 2*tp + fp + fn else 0.
    return f1, sel/len(scenes_), tp


def operating_point(scenes_):
    dev = np.sort(np.concatenate([s.scores for s in scenes_]))
    best = None
    for q in Q_GRID:
        f1, mean_sel, tp = threshold_f1(scenes_, dev, q)
        if best is None or f1 >= best[0]:   # ties favour the higher q
            best = (f1, q, mean_sel, tp)
    return dict(f1=best[0], q=best[1], mean_selections=best[2], tp=best[3], dev_sorted=dev.tolist())


def _settings(features, prior, seed):
    rng = np.random.default_rng(seed)
    p = np.array([prior.get(f, 0.) for f in features], dtype=float)
    norm = np.linalg.norm(p) or 1.
    out = [dict(zip(features, p))]
    for _ in range(SETTINGS - 1):
        d = rng.normal(size=len(features))
        out.append(dict(zip(features, d/np.linalg.norm(d)*norm)))
    return out


def tune_linear(records, base, rung, features):
    trial = []
    for i, w in enumerate(_settings(features, PRIOR, SEARCH_SEED[rung])):
        z = [score(r, base, rung, weights=w) for r in records]
        ctl = "R2" if rung == "R2" else None
        op = operating_point([scene_of(r, s, control=ctl) for r, s in zip(records, z)])
        trial.append((op["f1"], -i, w, op))
    f1, negi, w, op = max(trial, key=lambda t: (t[0], t[1]))
    return w, op, dict(setting=-negi, f1=f1, tried=[t[0] for t in sorted(trial, key=lambda t: -t[1])])


def tune_velocity(records, base, budget):
    norm = np.linalg.norm(_wvec(base.weights["R4"])) or 1.
    rng = np.random.default_rng(SEARCH_SEED["R5"])
    settings = [dict.fromkeys(pl.VELOCITY_FEATURES, 0.)]
    for _ in range(SETTINGS - 1):
        d = rng.normal(size=len(pl.VELOCITY_FEATURES))
        settings.append(dict(zip(pl.VELOCITY_FEATURES, d/np.linalg.norm(d)*norm)))
    trial = []
    for i, v in enumerate(settings):
        copies = []
        for r in records:
            s, flagged = score(r, base, "R5", velocity_weights=v)
            copies.append(scene_of(r, s, flagged))
        sel = sc.select(copies, budget)
        lo, hi = sc.bounds(copies, sel)
        trial.append((lo, -i, v, (lo, hi), sc.flagged_share(copies, sel)))
    lo, negi, v, b, share = max(trial, key=lambda t: (t[0], t[1]))
    return v, dict(setting=-negi, dev_bounds=b, flagged_share=share,
                   tried=[t[3] for t in sorted(trial, key=lambda t: -t[1])])


def fit(records, standard):
    """The full development fit on processed tuning records (plan §4.1, §6.2)."""
    feats = np.concatenate([r["features"] for r in records])
    vel = np.concatenate([r["velocity"] for r in records])
    fmu, fsd = _moments(feats)
    vmu, vsd = _moments(vel)
    r2mu, r2sd = _moments(np.concatenate([r["r2"]["features"] for r in records]))
    base = Fit(standard=standard, feature_mu=fmu.tolist(), feature_sd=fsd.tolist(),
               r2_mu=r2mu.tolist(), r2_sd=r2sd.tolist(),
               velocity_mu=vmu.tolist(), velocity_sd=vsd.tolist(), weights={}, velocity_weights={},
               q={}, dev_scores={}, mean_selections={}, report={})
    report = {}
    for rung, features in (("R4", pl.R4_FEATURES), ("R2", R2_FEATURES), ("R3", R3_FEATURES)):
        w, op, rep = tune_linear(records, base, rung, features)
        base.weights[rung] = {k: float(x) for k, x in w.items()}
        base.q[rung] = op["q"]
        base.dev_scores[rung] = op["dev_sorted"]
        base.mean_selections[rung] = op["mean_selections"]
        report[rung] = dict(rep, q=op["q"], dev_f1=op["f1"], dev_tp=op["tp"],
                            mean_selections=op["mean_selections"])
    dev_budget = int(round(base.mean_selections["R4"]*len(records)))
    v, rep = tune_velocity(records, base, dev_budget)
    base.velocity_weights = {k: float(x) for k, x in v.items()}
    r5 = [score(r, base, "R5")[0] for r in records]
    base.dev_scores["R5"] = np.sort(np.concatenate(r5)).tolist()
    base.q["R5"] = base.q["R4"]
    base.mean_selections["R5"] = base.mean_selections["R4"]
    r4 = [scene_of(r, score(r, base, "R4")) for r in records]
    sel = sc.select(r4, dev_budget)
    report["R5"] = dict(rep, dev_budget=dev_budget, r4_dev_bounds=sc.bounds(r4, sel))
    eligible = [r["counts"]["eligible"] for r in records]
    report["headroom"] = dict(
        eligible_per_scene=float(np.mean(eligible)),
        selections_per_scene=base.mean_selections["R4"],
        reranking_limited=bool(np.mean(eligible) < 2*base.mean_selections["R4"]),
        abstentions=dict(ineligible=sum(r["counts"]["ineligible"] for r in records),
                         ambiguous=sum(r["counts"]["ambiguous"] for r in records)),
        flagged_candidates=int(sum(ufeatures(r, base)[1].sum() for r in records)),
        candidates=int(sum(eligible)))
    report["budget"] = {"54": base.budget(54), "108": base.budget(108)}
    report["tuning_scenes"] = len(records)
    base.report = report
    return base


# ---------------------------------------------------------------- checks

def identity_check(records, fit_, budget):
    """§4.1 exact identity: R5 with v = 0 and R4's transform against R4, coupled."""
    zero = dict.fromkeys(pl.VELOCITY_FEATURES, 0.)
    a = [scene_of(r, score(r, fit_, "R4")) for r in records]
    b = [scene_of(r, score(r, fit_, "R5", velocity_weights=zero)[0]) for r in records]
    same_scores = all(np.array_equal(x.scores, y.scores) for x, y in zip(a, b))
    sa, sb = sc.select(a, budget), sc.select(b, budget)
    same_groups = (sa.fixed == sb.fixed and sa.tied == sb.tied and sa.free == sb.free
                   and sa.cutoff == sb.cutoff)
    # Coupled: one tie choice applied to both (each tied group taken in index order).
    rng = np.random.default_rng(0)
    coupled = []
    for _ in range(20):
        pick = [list(t) for t in sa.tied]
        flat = [(i, k) for i, t in enumerate(pick) for k in t]
        chosen = set(map(tuple, rng.permutation(flat)[:sa.free].tolist())) if flat else set()
        ya = sum(s.matched(list(f) + [k for (i, k) in chosen if i == j])
                 for j, (s, f) in enumerate(zip(a, sa.fixed)))
        yb = sum(s.matched(list(f) + [k for (i, k) in chosen if i == j])
                 for j, (s, f) in enumerate(zip(b, sb.fixed)))
        coupled.append(ya - yb)
    ok = same_scores and same_groups and all(d == 0 for d in coupled) and \
        sc.bounds(a, sa) == sc.bounds(b, sb)
    return dict(passed=bool(ok), same_scores=same_scores, same_tie_groups=same_groups,
                coupled_differences=coupled, bounds=(sc.bounds(a, sa), sc.bounds(b, sb)))


def r4_invariance(kind, seed, standard, n=40):
    """§4.1 R4 invariance on one scene: random, NaN and infinite velocity."""
    obs = _observed(scenes.create_scene(kind, seed, n))
    def view(o):
        return [(repr(c["key"]), c["state"], None if c["features"] is None else
                 tuple(c["features"][f] for f in pl.R4_FEATURES)) for c in pl.shared(o, standard)]
    base = view(obs)
    rng = np.random.default_rng(seed)
    shape = np.shape(obs["velocity"])
    variants = dict(random=rng.normal(scale=3., size=shape), nan=np.full(shape, np.nan),
                    inf=np.full(shape, np.inf))
    return {k: view(dict(obs, velocity=v)) == base for k, v in variants.items()}


# ---------------------------------------------------------------- reports

def rung_scenes(records, fit_, rung):
    if rung in ("R0", "R1", "flow"):
        return [scene_of(r, r["controls"][rung]["scores"], control=rung) for r in records]
    if rung == "R5":
        out = []
        for r in records:
            s, flagged = score(r, fit_, "R5")
            out.append(scene_of(r, s, flagged))
        return out
    if rung == "R2":
        return [scene_of(r, score(r, fit_, "R2"), control="R2") for r in records]
    return [scene_of(r, score(r, fit_, rung)) for r in records]


def rung_summary(records, fit_, budget, rungs=("R0", "R1", "R2", "R3", "R4", "R5", "flow")):
    """Recovery bounds, spend, and gains and losses against R4 at one global budget.

    Identities are given over every legal tie choice at the cutoff: `guaranteed`
    are found under every choice, `possible` under at least one. A gain is
    guaranteed when the rung finds it for certain and R4 cannot; it is possible
    when the rung can find it and R4 does not for certain (Dots finding 6).
    """
    out = {}
    r4 = rung_scenes(records, fit_, "R4")
    g4, p4 = identities(records, r4, sc.select(r4, budget))
    for rung in rungs:
        if rung in ("R0", "R1", "flow") and "controls" not in records[0]:
            continue
        x = rung_scenes(records, fit_, rung)
        s = sc.select(x, budget)
        lo, hi = sc.bounds(x, s)
        g, p = identities(records, x, s)
        out[rung] = dict(found=(lo, hi), spend=s.spend, budget=budget,
                         truth=int(sum(r["n_truth"] for r in records)),
                         flagged_share=sc.flagged_share(x, s) if rung == "R5" else None,
                         tied_at_cutoff=int(sum(map(len, s.tied))),
                         gains_vs_R4=dict(guaranteed=sorted(g - p4), possible=sorted(p - g4)),
                         losses_vs_R4=dict(guaranteed=sorted(g4 - p), possible=sorted(p4 - g)))
        if rung in ("R0", "R1"):
            # The archived within-scene percentile, kept for comparison: its tie size.
            arch = [scene_of(r, r["controls"][rung]["archived_rank"], control=rung) for r in records]
            sa = sc.select(arch, budget)
            out[rung]["archived_rank_ranking"] = dict(found=sc.bounds(arch, sa),
                                                      tied_at_cutoff=int(sum(map(len, sa.tied))),
                                                      free_slots=sa.free)
    return out


def _matched_ids(rec, scene, chosen):
    kept = scene.kept(chosen)
    if not kept or not scene.n_truth:
        return frozenset()
    sub = scene.cand_truth_iou[kept]
    ok = sub >= sc.IOU_MIN
    rr, cc = linear_sum_assignment(-(sub + (max(sub.shape) + 1)*ok))
    return frozenset(f"{rec['kind']}:{rec['seed']}:{rec['truth_ids'][j]}" for i, j in zip(rr, cc) if ok[i, j])


def identities(records, scenes_, sel):
    """(guaranteed, possible) truth identities over every legal tie choice."""
    guaranteed, possible = set(), set()
    tied_total = sum(map(len, sel.tied))
    for r, s, f, t in zip(records, scenes_, sel.fixed, sel.tied):
        if not t:
            ids = _matched_ids(r, s, f)
            guaranteed |= ids
            possible |= ids
            continue
        lo = max(0, sel.free - (tied_total - len(t)))
        hi = min(sel.free, len(t))
        sets = []
        for j in range(lo, hi + 1):
            if math.comb(len(t), j) > sc.SUBSET_LIMIT:
                raise OverflowError(f"{s.label}: {len(t)} tied candidates")
            sets += [_matched_ids(r, s, list(f) + list(c)) for c in combinations(t, j)]
        guaranteed |= frozenset.intersection(*sets)
        possible |= frozenset.union(*sets)
    return guaranteed, possible

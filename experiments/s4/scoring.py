"""Plan §6.2 and §6.3: one holdout-wide budget, exact tie bounds, bootstrap, verdicts.

A method's selections: every selectable candidate from every scene is ranked
together by score; the top B are selected. Candidates tied at the cutoff can be
chosen in several ways, and two tied detections can compete for one truth
object, so each method's best and worst recovery is found exactly: per scene,
every subset of its tied candidates is matched afresh (archived one-to-one
matching after the evaluator's duplicate rule), and a knapsack over scenes
gives the extremes for the number of free slots. Scenes are independent, so
this is exact.

In a bootstrap draw each copy of a scene is a separate scene.
"""
from dataclasses import dataclass, field
from itertools import combinations
import math

import numpy as np
from scipy.optimize import linear_sum_assignment

IOU_MIN = .25        # archived truth matching
DUPLICATE_IOU = .60  # archived evaluator duplicate rule (same axis count)
SUBSET_LIMIT = 200_000


def _iou_matrix(a, b):
    fa = np.array([x.ravel() for x in a], dtype=np.float32) if len(a) else np.zeros((0, 1), np.float32)
    fb = np.array([x.ravel() for x in b], dtype=np.float32) if len(b) else np.zeros((0, 1), np.float32)
    if not len(a) or not len(b):
        return np.zeros((len(a), len(b)))
    inter = fa@fb.T
    union = fa.sum(1)[:, None] + fb.sum(1)[None, :] - inter
    return np.where(union > 0, inter/np.maximum(union, 1), 0.)


@dataclass
class Scene:
    """One scored scene: selectable candidates of one method and the truth."""
    kind: str
    scores: np.ndarray          # selectable candidates' scores
    axis_counts: list
    cand_truth_iou: np.ndarray  # (n_cand, n_truth)
    cand_cand_iou: np.ndarray   # (n_cand, n_cand)
    n_truth: int
    flagged: np.ndarray = None  # R5 candidates with missing velocity
    label: str = ""
    _cache: dict = field(default_factory=dict, repr=False)

    def __post_init__(self):
        self.scores = np.asarray(self.scores, dtype=float)
        self.order = np.argsort(-self.scores, kind="stable")
        self.flagged = (np.zeros(len(self.scores), dtype=bool) if self.flagged is None
                        else np.asarray(self.flagged, dtype=bool))

    def kept(self, chosen):
        """Evaluator duplicate rule: higher score kept; equal scores keep the
        lower index. The pair's outcome is the same either way (same axis
        count, the kept one is matched in its place)."""
        ordered = sorted({int(i) for i in chosen}, key=lambda i: (-self.scores[i], i))
        kept = []
        for i in ordered:
            if any(self.axis_counts[k] == self.axis_counts[i] and self.cand_cand_iou[i, k] >= DUPLICATE_IOU
                   for k in kept):
                continue
            kept.append(i)
        return kept

    def matched(self, chosen):
        """Truth objects recovered by a set of candidate indices."""
        key = frozenset(int(i) for i in chosen)
        if key in self._cache:
            return self._cache[key]
        kept = self.kept(key)
        if not kept or not self.n_truth:
            value = 0
        else:
            sub = self.cand_truth_iou[kept]
            eligible = sub >= IOU_MIN
            reward = sub + (max(sub.shape) + 1)*eligible
            r, c = linear_sum_assignment(-reward)
            value = int(eligible[r, c].sum())
        self._cache[key] = value
        return value


def scene_from(kind, candidates, truth_masks, scores, flagged=None, label=""):
    """Build a Scene from candidate dicts (with `mask`, `axis_count`) and truth masks."""
    masks = [c["mask"] for c in candidates]
    return Scene(kind=kind, scores=np.asarray(scores, dtype=float),
                 axis_counts=[c["axis_count"] for c in candidates],
                 cand_truth_iou=_iou_matrix(masks, truth_masks),
                 cand_cand_iou=_iou_matrix(masks, masks), n_truth=len(truth_masks),
                 flagged=None if flagged is None else np.asarray(flagged, dtype=bool), label=label)


@dataclass
class Selection:
    budget: int
    spend: int
    cutoff: float
    fixed: list      # per copy: indices selected for certain
    tied: list       # per copy: indices tied at the cutoff
    free: int


def select(copies, budget):
    """Global top-`budget` with the tied group at the cutoff left open."""
    allscores = np.concatenate([s.scores for s in copies]) if copies else np.zeros(0)
    n = len(allscores)
    if budget <= 0 or n == 0:
        return Selection(budget, 0, math.inf, [[] for _ in copies], [[] for _ in copies], 0)
    if n <= budget:
        return Selection(budget, n, -math.inf, [list(range(len(s.scores))) for s in copies],
                         [[] for _ in copies], 0)
    cutoff = np.partition(allscores, n - budget)[n - budget]
    fixed = [list(np.nonzero(s.scores > cutoff)[0]) for s in copies]
    tied = [list(np.nonzero(s.scores == cutoff)[0]) for s in copies]
    nfixed = sum(map(len, fixed))
    free = budget - nfixed
    if free == sum(map(len, tied)):
        fixed = [f + t for f, t in zip(fixed, tied)]
        tied = [[] for _ in copies]
        free = 0
    return Selection(budget, budget, float(cutoff), fixed, tied, free)


def _scene_table(scene, fixed, tied, jmax):
    """For j = 0..jmax tied picks: (min, max) recovered truth objects."""
    out = []
    for j in range(min(jmax, len(tied)) + 1):
        if math.comb(len(tied), j) > SUBSET_LIMIT:
            raise OverflowError(f"{scene.label}: {len(tied)} tied candidates")
        vals = [scene.matched(list(fixed) + list(c)) for c in combinations(tied, j)]
        out.append((min(vals), max(vals)))
    return out


def bounds(copies, sel, weights=None):
    """Exact (min, max) of sum_c w_c x recovered_c over every allowed tie choice."""
    weights = [1.]*len(copies) if weights is None else weights
    base_lo = base_hi = 0.
    tables = []
    for s, f, t, w in zip(copies, sel.fixed, sel.tied, weights):
        if not t:
            v = w*s.matched(f)
            base_lo += v
            base_hi += v
            continue
        tab = _scene_table(s, f, t, sel.free)
        tables.append([(min(w*a, w*b), max(w*a, w*b)) for a, b in tab])
    if not tables:
        return base_lo, base_hi
    # Knapsack over scenes: exactly sel.free tied picks in total.
    inf = math.inf
    lo = {0: 0.}
    hi = {0: 0.}
    for tab in tables:
        nlo, nhi = {}, {}
        for k in lo:
            for j, (a, b) in enumerate(tab):
                if k + j > sel.free:
                    break
                nlo[k + j] = min(nlo.get(k + j, inf), lo[k] + a)
                nhi[k + j] = max(nhi.get(k + j, -inf), hi[k] + b)
        lo, hi = nlo, nhi
    return base_lo + lo[sel.free], base_hi + hi[sel.free]


def flagged_share(copies, sel):
    """Largest share of flagged selections over every legal tie choice."""
    if sel.spend == 0:
        return None
    fixed = sum(int(s.flagged[f].sum()) for s, f in zip(copies, sel.fixed) if len(f))
    tied = sum(int(s.flagged[t].sum()) for s, t in zip(copies, sel.tied) if len(t))
    return (fixed + min(sel.free, tied))/sel.spend


def target(n_truth):
    return max(3, math.ceil(.10*n_truth))


def draw_indices(kinds, rng):
    """Within-kind resampling with replacement; keeps the scene mix."""
    kinds = np.asarray(kinds)
    out = []
    for k in sorted(set(kinds.tolist())):
        idx = np.nonzero(kinds == k)[0]
        out.extend(rng.choice(idx, size=len(idx), replace=True).tolist())
    return out


def paired_draw(r4, r5, budget, idx, subsets=None):
    """Net-gain bounds (worst R5 - best R4, best R5 - worst R4) for one draw."""
    a = [r4[i] for i in idx]
    b = [r5[i] for i in idx]
    sa, sb = select(a, budget), select(b, budget)
    a_lo, a_hi = bounds(a, sa)
    b_lo, b_hi = bounds(b, sb)
    out = dict(L=b_lo - a_hi, U=b_hi - a_lo, r4=(a_lo, a_hi), r5=(b_lo, b_hi),
               spend=(sa.spend, sb.spend), flagged=flagged_share(b, sb))
    for name, members in (subsets or {}).items():
        inS = [r4[i].kind in members for i in idx]
        nS = sum(r4[i].n_truth for i, m in zip(idx, inS) if m)
        nC = sum(r4[i].n_truth for i, m in zip(idx, inS) if not m)
        if not nS or not nC:
            out[name] = None
            continue
        # Integer weights, divided once at the end, so equal rates give an
        # exact zero contrast (Dots finding 7).
        wS = [1 if m else 0 for m in inS]
        wD = [nC if m else -nS for m in inS]
        wC = [0. if m else 1. for m in inS]
        gS = (bounds(b, sb, wS)[0] - bounds(a, sa, wS)[1])/nS
        dD = (bounds(b, sb, wD)[0] - bounds(a, sa, wD)[1])/(nS*nC)
        uC = bounds(b, sb, wC)[1] - bounds(a, sa, wC)[0]
        lC = bounds(b, sb, wC)[0] - bounds(a, sa, wC)[1]
        w1 = [1. if m else 0. for m in inS]
        uS = bounds(b, sb, w1)[1] - bounds(a, sa, w1)[0]
        lS = bounds(b, sb, w1)[0] - bounds(a, sa, w1)[1]
        out[name] = dict(min_gS=gS, min_delta=dD, U_C=uC, L_C=lC, U_S=uS, L_S=lS, N_S=nS, N_C=nC)
    return out


def bootstrap(r4, r5, budget, draws, seed, subsets=None, alpha=.05):
    """Within-kind paired bootstrap; percentile interval [L, U] covering ties."""
    rng = np.random.default_rng(seed)
    kinds = [s.kind for s in r4]
    rows = [paired_draw(r4, r5, budget, draw_indices(kinds, rng), subsets) for _ in range(draws)]
    L = float(np.quantile([r["L"] for r in rows], alpha/2))
    U = float(np.quantile([r["U"] for r in rows], 1 - alpha/2))
    result = dict(L=L, U=U, draws=draws, seed=seed)
    for name in (subsets or {}):
        vals = [r[name] for r in rows if r[name] is not None]
        if not vals:
            result[name] = None
            continue
        result[name] = dict(
            p_gain=float(np.mean([v["min_gS"] <= 0 for v in vals])),
            p_delta=float(np.mean([v["min_delta"] <= 0 for v in vals])),
            U_C=float(np.quantile([v["U_C"] for v in vals], 1 - alpha/2)),
            L_C=float(np.quantile([v["L_C"] for v in vals], alpha/2)),
            U_S=float(np.quantile([v["U_S"] for v in vals], 1 - alpha/2)),
            L_S=float(np.quantile([v["L_S"] for v in vals], alpha/2)),
            used_draws=len(vals))
        result[name]["p"] = max(result[name]["p_gain"], result[name]["p_delta"])
    return result


def holm(pvalues, level=.025):
    """Holm step-down; returns {name: rejected}."""
    names = sorted(pvalues, key=lambda k: pvalues[k])
    m = len(names)
    out = {k: False for k in names}
    for i, k in enumerate(names):
        if pvalues[k] <= level/(m - i):
            out[k] = True
        else:
            break
    return out


ROWS = {0: "benchmark only", 1: "failed checks", 2: "harm", 3: "worthwhile gain",
        4: "positive gain below or uncertain against the target",
        5: "no worthwhile gain, near zero", 6: "inconclusive"}


def verdict(L, U, T, *, benchmark_only=False, failed_checks=False):
    """First applicable row of plan §6.3."""
    if benchmark_only:
        return 0, ROWS[0]
    if failed_checks:
        return 1, ROWS[1]
    if U < 0:
        return 2, ROWS[2]
    if L >= T:
        return 3, ROWS[3]
    if 0 < L < T:
        return 4, ROWS[4] + (" (below target)" if U < T else "")
    if L <= 0 <= U and L > -T and U < T:
        return 5, ROWS[5]
    return 6, ROWS[6]


FLAG_LIMIT = .10


def observed_checks(r4, r5, budget):
    """Spend and the worst-tie flagged share on the full (not resampled) set."""
    s4, s5 = select(r4, budget), select(r5, budget)
    return dict(spend=(s4.spend, s5.spend), flagged_share=flagged_share(r5, s5))


def final_verdict(L, U, T, *, spend, flagged_share, calibration_passed, precision_meets,
                  checks_passed):
    """§6.3 with every precondition wired in; returns (row, label, reasons)."""
    reasons = []
    if not calibration_passed:
        reasons.append("no nondegenerate calibration passed at the size used")
    if not precision_meets:
        reasons.append("precision rule: median half-width above the target")
    benchmark = bool(reasons)
    failed = []
    if not checks_passed:
        failed.append("an identity, invariance or reproduction check failed")
    if min(spend) == 0:
        failed.append("a method spent nothing")
    if flagged_share is None or flagged_share > FLAG_LIMIT:
        failed.append("more than 10% of R5's selections flagged at the worst tie choice"
                      if flagged_share is not None else "R5 flagged share undefined")
    row, label = verdict(L, U, T, benchmark_only=benchmark, failed_checks=bool(failed))
    return row, label, reasons + failed


def subset_report(pooled_row, boot, holm_rejected, *, T_C, T_S, calibrated, precise):
    """§6.3 subset status, with precision and calibration taking precedence.

    `boot[name]` holds L_S, U_S, U_C from the bootstrap; `calibrated` is whether
    the subset tests passed calibration; `precise[name]` whether the subset's
    median half-width met its own target.
    """
    out = {}
    for name, b in boot.items():
        if b is None:
            out[name] = dict(status="exploratory", reason="subset or complement empty in draws")
            continue
        own = verdict(b["L_S"], b["U_S"], T_S[name])[0]
        if not calibrated or not precise.get(name, False):
            out[name] = dict(status="exploratory", own_row=own,
                             reason="subset failed the precision rule or subset calibration")
        elif not holm_rejected.get(name, False):
            out[name] = dict(status="exploratory", own_row=own, reason="no formal pass")
        elif (b["U_C"] < T_C[name] and pooled_row in (4, 5, 6) and own not in (0, 1, 2)):
            out[name] = dict(status="confined to S", own_row=own,
                             note="the complement excludes a gain of T_C or larger; smaller "
                                  "gains in the complement remain possible")
        else:
            out[name] = dict(status="larger gain in S", own_row=own)
    if pooled_row in (0, 1):
        for v in out.values():
            v["status"] = "exploratory"
            v["reason"] = "pooled verdict is benchmark only or failed checks"
    return out

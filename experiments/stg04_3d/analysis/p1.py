"""P1: tracer-recovery outcome, ranking, K, gains, families, test and interval.

Carries plan section 5.1 (draft 11, accepted in 49563f1) from "Outcome" to
"Imprecision". Pure NumPy. Every rule cites the clause it carries; the
traceability table (TRACEABILITY.md) maps clauses to functions and tests.
"""
from dataclasses import dataclass, field, replace
from math import factorial, prod

import numpy as np

from experiments.stg04_3d.common.keys import unit_hash

POSITIVE, UNKNOWN, NEGATIVE = 1, 0, -1

# Frozen now (plan section 5.1)
MIN_LINKED_TRACERS = 10          # section 6.3 rules
RECOVERY_FACTOR = 2.0            # section 6.3: mass recovery outside a factor of 2
MIN_SAMPLES_PROVISIONAL = 3      # eligibility; provisional, frozen from T2
MIN_GAIN = 3                     # K rule and decision rule
ALPHA = 0.05
N_PERMUTATIONS = 10_000
MIN_DISTINCT_PERMUTATIONS = 1_000
N_BOOTSTRAP = 2_000
MAX_DISCARD_FRACTION = 0.05
STOP_FLOOR = 10
MIN_FAMILIES = 20
FALLBACK_MIN_POSITIVES = 10      # Weights: fewer than 10 assessable positives
MIN_STRATUM = 5


# ---------------------------------------------------------------- outcome rule

@dataclass(frozen=True)
class LabelledCore:
    """One labelled core seen in the outcome window (after the decision date, to z = 16).

    tracer_units: the decision-date unit of each linked tracer, None for a tracer
    outside every R_200. recovery: tracer count x mean tracer mass / AMR gas mass.
    descendant_of: units whose descendant's R_200 holds the core (used only when
    the core has no linked tracers).
    """
    tracer_units: tuple
    recovery: float = 1.0
    unresolved_crossing: bool = False
    descendant_of: tuple = ()


def core_status(core):
    """'assessable' with its top unit, or 'ambiguous', 'unassessable', 'unresolved'.

    Section 6.3: at least 10 linked tracers; strict majority of the top unit;
    exactly half or a tie is ambiguous; recovery outside a factor of 2 is
    unassessable. Section 6.2: a core first seen in floor-affected gas is an
    unresolved crossing, unknown for P1.
    """
    if core.unresolved_crossing:
        return "unresolved", None
    n = len(core.tracer_units)
    if n < MIN_LINKED_TRACERS:
        return "unassessable", None
    if not (1.0 / RECOVERY_FACTOR <= core.recovery <= RECOVERY_FACTOR):
        return "unassessable", None
    counts = {}
    for u in core.tracer_units:
        if u is not None:
            counts[u] = counts.get(u, 0) + 1
    if not counts:
        return "ambiguous", None
    top = max(counts.values())
    leaders = [u for u, c in counts.items() if c == top]
    if len(leaders) == 1 and 2 * top > n:
        return "assessable", leaders[0]
    return "ambiguous", None


def unit_outcomes(unit_ids, cores, lost_before_outcome=()):
    """Section 5.1 "Outcome: recovery by a horizon", in its stated order.

    positive; otherwise unknown through an ambiguous, unassessable or unresolved
    core that draws a tracer from the unit (or, with no tracers, lies in its
    descendant's R_200); otherwise unknown if lost before the outcome; otherwise
    negative.
    """
    status = {u: None for u in unit_ids}
    statuses = [core_status(c) for c in cores]
    for (kind, top), c in zip(statuses, cores):
        if kind == "assessable" and top in status:
            status[top] = POSITIVE
    for (kind, _), c in zip(statuses, cores):
        if kind == "assessable":
            continue
        touched = set(u for u in c.tracer_units if u is not None) if c.tracer_units else set(c.descendant_of)
        for u in touched:
            if u in status and status[u] is None:
                status[u] = UNKNOWN
    lost = set(lost_before_outcome)
    for u in unit_ids:
        if status[u] is None:
            status[u] = UNKNOWN if u in lost else NEGATIVE
    return status


# ----------------------------------------------------------------- eligibility

@dataclass(frozen=True)
class Eligibility:
    already_cooled: bool      # cumulative ancestry (S-O2) up to the decision date
    left_censored: bool       # proxy already at or below threshold (crossed) at first detection
    n_samples: int            # valid flux samples before min(first crossing, decision date)
    valid_features: bool


def eligible(e, min_samples=MIN_SAMPLES_PROVISIONAL):
    """Section 5.1 "P1 eligibility, one rule for every arm"."""
    return (not e.already_cooled) and (not e.left_censored) and e.n_samples >= min_samples \
        and e.valid_features


def exclusion_reasons(e, min_samples=MIN_SAMPLES_PROVISIONAL):
    out = []
    if e.already_cooled:
        out.append("already cooled")
    if e.left_censored:
        out.append("left-censored")
    if e.n_samples < min_samples:
        out.append("too few samples")
    if not e.valid_features:
        out.append("invalid features")
    return out


# -------------------------------------------------------------------- universe

@dataclass
class Universe:
    """Units of one P1 universe (or a pre-exclusion set when eligible is not yet applied)."""
    ids: np.ndarray           # unit IDs (any hashable, stored as object or int)
    family: np.ndarray        # family label per unit
    logmass: np.ndarray       # log10 halo mass at the decision date
    H: np.ndarray             # (n, pH) baseline features
    F: np.ndarray             # (n, pF) pre-crossing flux features
    B: np.ndarray             # (n, pB) offset and R5 value
    outcome: np.ndarray       # POSITIVE, UNKNOWN or NEGATIVE
    copy: np.ndarray = None   # bootstrap copy index, for distinct tie-breaks

    def __post_init__(self):
        if self.copy is None:
            self.copy = np.zeros(len(self.ids), dtype=int)

    def __len__(self):
        return len(self.ids)

    def take(self, idx):
        idx = np.asarray(idx, dtype=int)
        return Universe(self.ids[idx], self.family[idx], self.logmass[idx], self.H[idx],
                        self.F[idx], self.B[idx], self.outcome[idx], self.copy[idx])

    def features(self, arm):
        """Arms: 'H' baseline, 'HF' (P1a's richer arm), 'HFB' (P1b's richer arm)."""
        parts = {"H": [self.H], "HF": [self.H, self.F], "HFB": [self.H, self.F, self.B]}[arm]
        return np.hstack(parts)

    @property
    def n_positive(self):
        return int(np.sum(self.outcome == POSITIVE))

    def n_families(self):
        return len(np.unique(self.family))


CONTRASTS = {"P1a": ("H", "HF"), "P1b": ("HF", "HFB")}


# --------------------------------------------------------------------- scoring

@dataclass(frozen=True)
class ArmModel:
    """A frozen combination for one arm: standardization and weights, or the fallback."""
    kind: str                       # "fitted" or "fallback"
    mean: np.ndarray = None
    scale: np.ndarray = None
    weights: np.ndarray = None
    signs: np.ndarray = None        # fallback: frozen orientation of each feature

    def score(self, X):
        if self.kind == "fallback":
            n, p = X.shape
            ranks = np.empty_like(X, dtype=float)
            for j in range(p):
                order = np.argsort(self.signs[j] * X[:, j], kind="stable")
                r = np.empty(n)
                r[order] = np.arange(n)
                # equal values share their mean rank
                vals = self.signs[j] * X[:, j]
                for v in np.unique(vals):
                    m = vals == v
                    if m.sum() > 1:
                        r[m] = r[m].mean()
                ranks[:, j] = r / max(n - 1, 1)
            return ranks.mean(axis=1)
        return ((X - self.mean) / self.scale) @ self.weights


def fallback_model(p, signs=None):
    """Mean of rank-normalized features with equal weights (frozen now)."""
    return ArmModel("fallback", signs=np.ones(p) if signs is None else np.asarray(signs, float))


def fit_logistic(X, y, ridge=1.0, iters=100, tol=1e-10):
    """Ridge-penalized logistic regression by IRLS; y in {0, 1}. Provisional combination form.

    The combination form is an amendment item (section 5.1, "In the blind amendment").
    """
    mean = X.mean(axis=0)
    scale = X.std(axis=0)
    scale[scale == 0] = 1.0
    Z = np.hstack([np.ones((len(X), 1)), (X - mean) / scale])
    beta = np.zeros(Z.shape[1])
    pen = np.full(Z.shape[1], ridge)
    pen[0] = 0.0
    for _ in range(iters):
        eta = np.clip(Z @ beta, -30, 30)
        mu = 1 / (1 + np.exp(-eta))
        w = mu * (1 - mu) + 1e-12
        g = Z.T @ (y - mu) - pen * beta
        Hm = (Z * w[:, None]).T @ Z + np.diag(pen)
        step = np.linalg.solve(Hm, g)
        beta += step
        if np.max(np.abs(step)) < tol:
            break
    return ArmModel("fitted", mean=mean, scale=scale, weights=beta[1:])


def fit_arm(dev, arm, signs=None):
    """Section 5.1 "Weights": fitted on development data, or the fixed fallback below
    10 assessable positives. Unknowns are left out of the fit."""
    X = dev.features(arm)
    if dev.n_positive < FALLBACK_MIN_POSITIVES:
        return fallback_model(X.shape[1], signs)
    known = dev.outcome != UNKNOWN
    return fit_logistic(X[known], (dev.outcome[known] == POSITIVE).astype(float))


def top_k(universe, model, arm, K, X=None):
    """Locked top K: highest scores first, ties broken outcome-blind by a hash of the unit ID
    (and its bootstrap copy). Returns positions into the universe."""
    X = universe.features(arm) if X is None else X
    s = model.score(X)
    tie = np.array([unit_hash((i, c) if c else i) for i, c in zip(universe.ids, universe.copy)],
                   dtype=np.uint64)
    order = np.lexsort((tie, -s))
    return order[:K]


# ----------------------------------------------------------------------- gains

def gains(outcome, top_rich, top_base):
    """Section 5.1 "Gain and its bounds". Unknowns in both top K cancel."""
    rich, base = set(top_rich.tolist()), set(top_base.tolist())
    pos = lambda S: sum(outcome[i] == POSITIVE for i in S)
    unk = lambda S: sum(outcome[i] == UNKNOWN for i in S)
    g0 = pos(rich) - pos(base)
    gl = g0 - unk(base - rich)
    gu = g0 + unk(rich - base)
    return g0, gl, gu


# ------------------------------------------------------------------------ K rule

@dataclass(frozen=True)
class KChoice:
    K: int                 # 0 when no feasible K
    feasible: bool
    expected_positives: float
    expected_baseline_hits: float


def choose_k(dev, base_model, holdout_factor=8, min_gain=MIN_GAIN):
    """Section 5.1 "K, by a feasibility rule on T2".

    Expected positives = development positive fraction x holdout unit count.
    Expected baseline hits at K = holdout_factor x development baseline hits at the
    same fraction K/N, interpolated linearly on the development cumulative hit curve.
    K is the smallest value with min(K, E_pos) - E_hits >= 3 and K <= N/2.
    """
    n_dev = len(dev)
    if n_dev == 0:
        return KChoice(0, False, 0.0, 0.0)
    N = holdout_factor * n_dev
    e_pos = dev.n_positive / n_dev * N
    order = top_k(dev, base_model, "H", n_dev)
    cum = np.concatenate([[0], np.cumsum(dev.outcome[order] == POSITIVE)])
    for K in range(1, N // 2 + 1):
        f = K / N * n_dev
        hits = holdout_factor * np.interp(f, np.arange(n_dev + 1), cum)
        if min(K, e_pos) - hits >= min_gain:
            return KChoice(K, True, e_pos, float(hits))
    return KChoice(0, False, e_pos, float("nan"))


# -------------------------------------------------------- families and strata

def families_from_links(ids, links):
    """Families: units joined by merger links at any dump (union-find)."""
    parent = {i: i for i in ids}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for a, b in links:
        if a in parent and b in parent:
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[max(ra, rb, key=str)] = min(ra, rb, key=str)
    roots = {}
    return np.array([roots.setdefault(find(i), len(roots)) for i in ids])


def stratum_cuts(logmass, min_count=MIN_STRATUM):
    """Quartiles of the development universe, frozen; a stratum with fewer than 5 units
    is merged with its neighbour (the smaller one, or the only one at an edge). An empty
    universe has no cuts (one stratum)."""
    if len(logmass) == 0:
        return np.array([])
    cuts = list(np.quantile(logmass, [0.25, 0.5, 0.75]))
    while cuts:
        counts = np.bincount(np.searchsorted(cuts, logmass, side="right"), minlength=len(cuts) + 1)
        small = [i for i, c in enumerate(counts) if c < min_count]
        if not small:
            break
        i = small[0]
        if i == 0:
            cuts.pop(0)
        elif i == len(counts) - 1:
            cuts.pop(-1)
        else:
            cuts.pop(i - 1 if counts[i - 1] <= counts[i + 1] else i)
    return np.array(cuts)


def strata(logmass, cuts):
    return np.searchsorted(cuts, logmass, side="right")


def signatures(universe, cuts):
    """Family -> (size, strata in mass order); members listed in mass order."""
    st = strata(universe.logmass, cuts)
    out = {}
    for f in np.unique(universe.family):
        members = np.flatnonzero(universe.family == f)
        members = members[np.lexsort((universe.ids[members].astype(str), universe.logmass[members]))]
        out[f] = ((len(members), tuple(st[members].tolist())), members)
    return out


# ----------------------------------------------------------- permutation test

@dataclass(frozen=True)
class Residualizer:
    """Linear fit of an arm's added features on its other features, frozen on T2."""
    coef: np.ndarray      # (p_other + 1, p_added), intercept first

    def fitted(self, other):
        return np.hstack([np.ones((len(other), 1)), other]) @ self.coef


def fit_residualizer(dev, contrast):
    base, rich = CONTRASTS[contrast]
    other, added = split_added(dev, contrast)
    Z = np.hstack([np.ones((len(other), 1)), other])
    coef, *_ = np.linalg.lstsq(Z, added, rcond=None)
    return Residualizer(coef)


def split_added(u, contrast):
    base, rich = CONTRASTS[contrast]
    return u.features(base), (u.F if contrast == "P1a" else u.B)


def n_distinct_permutations(sig):
    groups = {}
    for f, (s, _) in sig.items():
        groups[s] = groups.get(s, 0) + 1
    return prod(factorial(n) for n in groups.values())


@dataclass(frozen=True)
class TestResult:
    g0: int
    gl: int
    gu: int
    p: float
    found: bool
    unevaluable: bool


def permutation_test(hold, contrast, models, residualizer, K, cuts, rng,
                     n_draws=N_PERMUTATIONS, min_distinct=MIN_DISTINCT_PERMUTATIONS):
    """Section 5.1 "The test: a whole-family permutation null on the holdout"."""
    base, rich = CONTRASTS[contrast]
    tb = top_k(hold, models[base], base, K)
    g0, gl, gu = gains(hold.outcome, top_k(hold, models[rich], rich, K), tb)
    sig = signatures(hold, cuts)
    if n_distinct_permutations(sig) < min_distinct:
        return TestResult(g0, gl, gu, float("nan"), False, True)
    other, added = split_added(hold, contrast)
    fit = residualizer.fitted(other)
    resid = added - fit
    groups = {}
    for f, (s, members) in sig.items():
        groups.setdefault(s, []).append(members)
    count = 0
    for _ in range(n_draws):
        new = resid.copy()
        for fams in groups.values():
            if len(fams) < 2:
                continue
            perm = rng.permutation(len(fams))
            for dst, src in zip(fams, (fams[j] for j in perm)):
                new[dst] = resid[src]
        Xr = np.hstack([other, fit + new])
        gl_d = gains(hold.outcome, top_k(hold, models[rich], rich, K, Xr), tb)[1]
        count += gl_d >= gl
    p = (1 + count) / (1 + n_draws)
    return TestResult(g0, gl, gu, p, gl >= MIN_GAIN and p <= ALPHA, False)


# ------------------------------------------------------------------- interval

@dataclass(frozen=True)
class Interval:
    stable: bool
    discarded: float
    g0: tuple = None
    gl: tuple = None
    gu: tuple = None


def bootstrap_interval(hold, contrast, models, K, rng, n_boot=N_BOOTSTRAP,
                       max_discard=MAX_DISCARD_FRACTION):
    """Section 5.1 "Interval, for precision": whole-family resamples, both arms reranked
    with frozen weights at the same K; a resample under 2K units is discarded."""
    base, rich = CONTRASTS[contrast]
    fams = [np.flatnonzero(hold.family == f) for f in np.unique(hold.family)]
    vals, discarded = [], 0
    for _ in range(n_boot):
        pick = rng.integers(0, len(fams), len(fams))
        idx = np.concatenate([fams[j] for j in pick])
        copy = np.concatenate([np.full(len(fams[j]), c + 1) for c, j in enumerate(pick)])
        fam = np.concatenate([np.full(len(fams[j]), c) for c, j in enumerate(pick)])
        u = hold.take(idx)
        u.copy, u.family = copy, fam
        if len(u) < 2 * K:
            discarded += 1
            continue
        vals.append(gains(u.outcome, top_k(u, models[rich], rich, K), top_k(u, models[base], base, K)))
    frac = discarded / n_boot
    if frac > max_discard or not vals:
        return Interval(False, frac)
    v = np.array(vals, dtype=float)
    q = lambda j: (float(np.percentile(v[:, j], 5)), float(np.percentile(v[:, j], 95)))
    return Interval(True, frac, q(0), q(1), q(2))


# ------------------------------------------------------------ holdout decision

@dataclass
class FrozenModel:
    """Everything frozen from development data before the holdout is opened."""
    models: dict               # arm -> ArmModel
    residualizers: dict        # contrast -> Residualizer
    cuts: np.ndarray
    k: KChoice
    descriptive: str = None    # set on the real T2 path when P1 can only be descriptive


def freeze(dev, signs=None):
    """Rerun the development pipeline: weights (or fallback), residualizing fits, strata, K.
    This is the mock study's development step; the fallback weights below 10 positives
    are part of it. The real T2 entry point is freeze_t2."""
    sg = {} if signs is None else signs
    models = {arm: fit_arm(dev, arm, sg.get(arm)) for arm in ("H", "HF", "HFB")}
    if len(dev) == 0:
        return FrozenModel(models, {}, np.array([]), KChoice(0, False, 0.0, 0.0))
    res = {c: fit_residualizer(dev, c) for c in CONTRASTS}
    return FrozenModel(models, res, stratum_cuts(dev.logmass), choose_k(dev, models["H"]))


T2_TOO_FEW_POSITIVES = "fewer than 10 assessable positives in T2: descriptive, Peter told before launch"


def freeze_t2(dev, signs=None):
    """Section 5.1 "Too few positives": on the real T2, fewer than 10 assessable positives
    means no generator is trusted and P1 is descriptive. The frozen pieces are still
    recorded, but evaluate_holdout scores nothing."""
    fm = freeze(dev, signs)
    if dev.n_positive < FALLBACK_MIN_POSITIVES:
        fm.descriptive = T2_TOO_FEW_POSITIVES
    return fm


def conditional_generator_test(*args, **kwargs):
    """Section 5.1 "If the permutation test fails": null data sets drawn from the fitted
    clustered model for the added features given the baseline and the family, checked on
    1,000 fresh mocks per scenario with new seeds and the pilot coefficients kept; if
    that also fails, P1 is descriptive. Pending: written once the permutation test's own
    calibration has run on T2 (phase F); until then a failed permutation calibration
    leaves P1 descriptive."""
    raise NotImplementedError("conditional generator: pending (prep plan section 3.9)")


@dataclass
class HoldoutResult:
    status: str                       # "scored", or the reason it is not
    p1a: TestResult = None            # raw test diagnostics, kept whatever the final claim
    p1b: TestResult = None
    p1b_state: str = "not tested"     # "tested", "unevaluable", "descriptive" (no P1a claim)
    interval_p1a: Interval = None
    interval_p1b: Interval = None
    imprecise: bool = False           # P1a's G0 interval wider than the positives
    imprecise_p1b: bool = False
    p1a_claim: bool = False           # final: found and not imprecise
    p1b_claim: bool = False
    n_positive: int = 0
    n_families: int = 0

    @property
    def evaluable_p1a(self):
        """Section 5.1 "Evaluability": the pipeline reached a decision for P1a."""
        return self.status == "scored" and self.p1a is not None and not self.p1a.unevaluable


def evaluate_holdout(hold, fm, rng, n_perm=N_PERMUTATIONS, n_boot=N_BOOTSTRAP,
                     min_distinct=MIN_DISTINCT_PERMUTATIONS):
    """Scores one holdout universe (eligibility already applied) under a frozen model."""
    r = HoldoutResult("scored", n_positive=hold.n_positive, n_families=hold.n_families())
    if fm.descriptive:
        r.status = "descriptive"
        return r
    if not fm.k.feasible:
        r.status = "no feasible K"
        return r
    K = fm.k.K
    if len(hold) < 2 * K:
        r.status = "small holdout"
        return r
    if hold.n_positive < STOP_FLOOR:
        r.status = "below stop floor"
        return r
    if r.n_families < MIN_FAMILIES:
        r.status = "too few families"
        return r
    r.p1a = permutation_test(hold, "P1a", fm.models, fm.residualizers["P1a"], K, fm.cuts, rng,
                             n_perm, min_distinct)
    if r.p1a.unevaluable:
        return r
    r.interval_p1a = bootstrap_interval(hold, "P1a", fm.models, K, rng, n_boot)
    # "Imprecision takes precedence ... whatever the test says": decided before the gate.
    r.imprecise = is_imprecise(r.interval_p1a, r.n_positive)
    r.p1a_claim = r.p1a.found and not r.imprecise
    if not r.p1a_claim:
        r.p1b_state = "descriptive"
        return r
    r.p1b = permutation_test(hold, "P1b", fm.models, fm.residualizers["P1b"], K, fm.cuts, rng,
                             n_perm, min_distinct)
    r.p1b_state = "tested" if not r.p1b.unevaluable else "unevaluable"
    if not r.p1b.unevaluable:
        r.interval_p1b = bootstrap_interval(hold, "P1b", fm.models, K, rng, n_boot)
        r.imprecise_p1b = is_imprecise(r.interval_p1b, r.n_positive)
        r.p1b_claim = r.p1b.found and not r.imprecise_p1b
    return r


def is_imprecise(interval, n_positive):
    """Section 5.1 "Imprecision takes precedence": the G0 interval is wider than the
    number of positives."""
    return interval is not None and interval.stable and (interval.g0[1] - interval.g0[0]) > n_positive

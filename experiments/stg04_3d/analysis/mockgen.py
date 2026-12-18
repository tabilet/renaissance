"""Mock generator (plan section 5.1, "Mock study on T2, before launch").

Resamples whole pre-exclusion families of T2, with each unit's baseline features H
and its eligibility record drawn together, applies the frozen eligibility rule
inside the mock, and draws fluxes F, the offset and R5 value B and the outcome
under one of the four scenarios. Pure NumPy.
"""
from dataclasses import dataclass, field

import numpy as np

from experiments.stg04_3d.analysis import p1, refit

JITTER_FRACTION = 0.10          # 10% of each feature's T2 spread
MIN_FAMILIES_FOR_RESAMPLING = 20
FALLBACK_BETWEEN_FRACTION = 0.25
MIN_UNKNOWNS_FOR_LOGIT = 5


@dataclass
class Source:
    """T2's pre-exclusion units at the decision date (development data only)."""
    ids: np.ndarray
    family: np.ndarray
    H: np.ndarray                 # column 0 is log10 halo mass
    n_samples: np.ndarray
    left_censored: np.ndarray
    already_cooled: np.ndarray
    valid: np.ndarray

    @property
    def n_families(self):
        return len(np.unique(self.family))

    def eligible_mask(self, min_samples=p1.MIN_SAMPLES_PROVISIONAL):
        return (~self.already_cooled) & (~self.left_censored) & (self.n_samples >= min_samples) \
            & self.valid


@dataclass
class Laws:
    """Frozen laws for one scenario family (fitted on T2 in the real study)."""
    A_F: np.ndarray               # (1 + pH, pF): F given H
    sd_eF: float
    sd_uF: float                  # family effect on F
    C_H: np.ndarray               # (1 + pH, pB): B_H
    C_F: np.ndarray               # (pF, pB): B_F from F's part not predicted by H
    sd_eperp: float
    sd_uperp: float               # family effect on B_perp
    alpha_pos: float
    beta_pos: np.ndarray          # (pH,)
    alpha_unk: float
    beta_unk: np.ndarray
    re_pos: float                 # family effect z ~ N(0, 1): scale on the positive contrast
    re_unk: float                 # and on the unknown contrast (refit's a_pos, a_unk)
    constant_unknown: float = None  # set when T2 has fewer than 5 unknowns
    merge_lambda: float = None    # small-T2 family law: sizes 1 + Poisson(lambda), from EPS
    between_var: np.ndarray = None  # small-T2 family offset variance per H feature, measured
    dir_F: np.ndarray = None      # effect direction in F's residual space
    dir_B: np.ndarray = None      # effect direction in B_perp space
    origin: str = "synthetic"     # "synthetic" (tests only) or "T2"; T2 laws allow no fallbacks
    flags: tuple = ()             # e.g. the frozen between-family variance fallback, used by T2


@dataclass(frozen=True)
class Effects:
    """Effect coefficients on the positive-against-negative logit only."""
    on_F: float = 0.0             # (b), (c)
    on_Bperp: float = 0.0         # (c), (d)
    zero_BF: bool = False         # (d): B_F set to zero

    @staticmethod
    def scenario(name, cF=0.0, cB=0.0):
        return {"a": Effects(), "b": Effects(on_F=cF), "c": Effects(on_F=cF, on_Bperp=cB),
                "d": Effects(on_Bperp=cB, zero_BF=True)}[name]


@dataclass
class Draw:
    pre_exclusion_units: int
    small_t2_law: bool
    universe: p1.Universe
    Bperp: np.ndarray = field(repr=False, default=None)
    Fresid: np.ndarray = field(repr=False, default=None)


def _families(src, n_units, rng):
    """Whole pre-exclusion families, resampled with replacement until n_units are reached."""
    labels = np.unique(src.family)
    members = [np.flatnonzero(src.family == f) for f in labels]
    rows, fam = [], []
    c = 0
    while sum(len(r) for r in rows) < n_units:
        j = rng.integers(len(labels))
        rows.append(members[j])
        fam.append(np.full(len(members[j]), c))
        c += 1
    return np.concatenate(rows), np.concatenate(fam)


def _small_law(src, laws, n_units, rng):
    """Fewer than 20 pre-exclusion families: sizes 1 + Poisson(lambda); units draw H and
    eligibility together from T2's units with a shared family offset."""
    rows, fam, offs = [], [], []
    if laws.merge_lambda is None:
        raise ValueError("small-T2 law needs merge_lambda (the EPS merger rate)")
    var = laws.between_var
    if var is None:
        if laws.origin != "synthetic":
            raise ValueError("T2 laws need the measured between-family variance")
        var = FALLBACK_BETWEEN_FRACTION * src.H.var(axis=0)
    c = 0
    while sum(len(r) for r in rows) < n_units:
        size = 1 + rng.poisson(laws.merge_lambda)
        rows.append(rng.integers(0, len(src.ids), size))
        fam.append(np.full(size, c))
        offs.append(np.tile(rng.normal(0.0, np.sqrt(var)), (size, 1)))
        c += 1
    return np.concatenate(rows), np.concatenate(fam), np.vstack(offs)


def draw(src, laws, effects, n_units, rng, min_samples=p1.MIN_SAMPLES_PROVISIONAL):
    """One mock data set of about n_units pre-exclusion units; returns P1's universe."""
    small = src.n_families < MIN_FAMILIES_FOR_RESAMPLING
    if small:
        rows, fam, off = _small_law(src, laws, n_units, rng)
    else:
        rows, fam = _families(src, n_units, rng)
        off = 0.0
    n = len(rows)
    spread = src.H.std(axis=0)
    H = src.H[rows] + off + rng.normal(0.0, 1.0, (n, src.H.shape[1])) * JITTER_FRACTION * spread
    nfam = int(fam.max()) + 1
    Z = np.hstack([np.ones((n, 1)), H])
    pF, pB = laws.A_F.shape[1], laws.C_H.shape[1]
    Fresid = rng.normal(0, laws.sd_uF, (nfam, pF))[fam] + rng.normal(0, laws.sd_eF, (n, pF))
    F = Z @ laws.A_F + Fresid
    # B_perp is drawn independently of F's residual draws and of u_F (joint independence),
    # and u_F, u_perp independently of u_out.
    Bperp = rng.normal(0, laws.sd_uperp, (nfam, pB))[fam] + rng.normal(0, laws.sd_eperp, (n, pB))
    BF = 0.0 if effects.zero_BF else Fresid @ laws.C_F
    B = Z @ laws.C_H + BF + Bperp
    z_out = rng.normal(0, 1, nfam)[fam]
    if laws.origin != "synthetic" and (laws.dir_F is None or laws.dir_B is None):
        raise ValueError("T2 laws need explicit effect directions")
    dF = laws.dir_F if laws.dir_F is not None else np.ones(pF) / np.sqrt(pF)
    dB = laws.dir_B if laws.dir_B is not None else np.ones(pB) / np.sqrt(pB)
    sF = np.sqrt(laws.sd_uF ** 2 + laws.sd_eF ** 2) or 1.0
    sB = np.sqrt(laws.sd_uperp ** 2 + laws.sd_eperp ** 2) or 1.0
    Hc = H - src.H.mean(axis=0)
    extra = effects.on_F * (Fresid @ dF) / sF + effects.on_Bperp * (Bperp @ dB) / sB
    p_pos, p_unk = outcome_probabilities(laws, Hc, z_out, extra)
    u = rng.random(n)
    outcome = np.where(u < p_pos, p1.POSITIVE, np.where(u < p_pos + p_unk, p1.UNKNOWN, p1.NEGATIVE))
    keep = (~src.already_cooled[rows]) & (~src.left_censored[rows]) \
        & (src.n_samples[rows] >= min_samples) & src.valid[rows]
    ids = np.arange(n)
    uni = p1.Universe(ids[keep], fam[keep], H[keep, 0], H[keep], F[keep], B[keep], outcome[keep])
    return Draw(n, small, uni, Bperp[keep], Fresid[keep])


def synthetic_source(rng, n_families=60, mean_size=1.4, pH=3):
    """A synthetic T2 for tests: families, log mass in column 0, and eligibility records."""
    sizes = 1 + rng.poisson(mean_size - 1, n_families)
    fam = np.repeat(np.arange(n_families), sizes)
    n = len(fam)
    H = np.column_stack([rng.normal(6.0, 0.4, n)] + [rng.normal(0, 1, n) for _ in range(pH - 1)])
    return Source(np.arange(n), fam, H, rng.integers(1, 12, n), rng.random(n) < 0.05,
                  rng.random(n) < 0.05, rng.random(n) > 0.02)


def default_laws(pH=3, pF=2, pB=2, alpha_pos=-1.5, alpha_unk=-2.0):
    """Synthetic laws for tests only; the real study builds its laws with t2_laws."""
    return Laws(merge_lambda=0.3, A_F=np.vstack([np.zeros(pF), 0.3 * np.ones((pH, pF))]), sd_eF=1.0, sd_uF=0.3,
                C_H=np.vstack([np.zeros(pB), 0.2 * np.ones((pH, pB))]), C_F=0.3 * np.eye(pF, pB),
                sd_eperp=1.0, sd_uperp=0.3, alpha_pos=alpha_pos, beta_pos=np.r_[0.8, np.zeros(pH - 1)],
                alpha_unk=alpha_unk, beta_unk=np.zeros(pH), re_pos=0.4, re_unk=0.2)


# ----------------------------------------------------- the fitted outcome law

_TO_REFIT = {p1.NEGATIVE: refit.NEG, p1.POSITIVE: refit.POS, p1.UNKNOWN: refit.UNK}


def encode_outcome(outcome):
    """P1's codes (negative -1, positive 1, unknown 0) to refit's (0, 1, 2). Any other
    value is an error, so an unknown can never be read as a negative."""
    o = np.asarray(outcome)
    bad = ~np.isin(o, list(_TO_REFIT))
    if bad.any():
        raise ValueError(f"unexpected outcome codes: {np.unique(o[bad])}")
    out = np.empty(o.shape, int)
    for k, v in _TO_REFIT.items():
        out[o == k] = v
    return out


def outcome_probabilities(laws, Hc, z_out, extra_pos=0.0):
    """(p_pos, p_unk) per unit from the laws at centred features Hc and family effects z."""
    eta_pos = laws.alpha_pos + Hc @ laws.beta_pos + laws.re_pos * z_out + extra_pos
    if laws.constant_unknown is not None:
        p_unk = np.full(len(Hc), laws.constant_unknown)
        return (1 - p_unk) / (1 + np.exp(-np.clip(eta_pos, -500, 500))), p_unk
    eta_unk = laws.alpha_unk + Hc @ laws.beta_unk + laws.re_unk * z_out
    m = np.maximum(0.0, np.maximum(eta_pos, eta_unk))
    e0, ep, eu = np.exp(-m), np.exp(eta_pos - m), np.exp(eta_unk - m)
    tot = e0 + ep + eu
    return ep / tot, eu / tot


def fit_outcome_law(universe, order=refit.AGHQ_ORDER):
    """Fit refit's law on a P1 universe: outcomes encoded, H as stored, families as given."""
    return refit.fit(universe.H, encode_outcome(universe.outcome), universe.family, order)


class UnusableLaw(ValueError):
    """The fitted law cannot drive the generator; the caller records P1's calibration
    as not demonstrated (descriptive), it does not substitute a law."""


def outcome_law(fit, H_mean):
    """The one conversion from a refit.Fit (on uncentred H) to the outcome fields of Laws
    (on H centred at H_mean, as draw() uses). Intercepts absorb the centring; the two
    family-effect scales pass through; sparse and constant fits keep their constant
    unknown probability. Raises UnusableLaw for an absent category the law needs, and
    ValueError if any field is not finite."""
    H_mean = np.asarray(H_mean, float)
    p = len(H_mean)
    if fit.kind == "constant":
        f = fit.fractions
        if f[refit.NEG] <= 0:
            raise UnusableLaw("constant fit with no negatives: the reference class is absent")
        if f[refit.POS] <= 0:
            raise UnusableLaw("constant fit with no positives")
        a_pos = float(np.log(f[refit.POS] / f[refit.NEG]))
        if fit.constant_unknown is not None:
            a_unk = 0.0
        elif f[refit.UNK] <= 0:
            raise UnusableLaw("constant fit with no unknowns and no constant unknown probability")
        else:
            a_unk = float(np.log(f[refit.UNK] / f[refit.NEG]))
        out = dict(alpha_pos=a_pos, beta_pos=np.zeros(p), alpha_unk=a_unk, beta_unk=np.zeros(p),
                   re_pos=0.0, re_unk=0.0, constant_unknown=fit.constant_unknown)
    else:
        a_pos = fit.b_pos[0] + H_mean @ fit.b_pos[1:]
        if fit.kind == "binary+constant":
            a_unk, b_unk, r_unk = 0.0, np.zeros(p), 0.0
        else:
            a_unk, b_unk, r_unk = fit.b_unk[0] + H_mean @ fit.b_unk[1:], fit.b_unk[1:], fit.a_unk
        out = dict(alpha_pos=float(a_pos), beta_pos=np.array(fit.b_pos[1:], float),
                   alpha_unk=float(a_unk), beta_unk=np.array(b_unk, float), re_pos=float(fit.a_pos),
                   re_unk=float(r_unk), constant_unknown=fit.constant_unknown)
    vals = [out["alpha_pos"], out["alpha_unk"], out["re_pos"], out["re_unk"],
            *out["beta_pos"], *out["beta_unk"]]
    if out["constant_unknown"] is not None:
        vals.append(out["constant_unknown"])
    if not np.all(np.isfinite(vals)):
        raise ValueError(f"non-finite outcome law from a {fit.kind} fit: {out}")
    return out


BETWEEN_VAR_FALLBACK = "fallback"


def t2_laws(feature_laws, fit, src, merge_lambda, between_var, dir_F, dir_B):
    """Laws for the real study: feature laws fitted on T2 (dict of A_F, sd_eF, sd_uF, C_H,
    C_F, sd_eperp, sd_uperp), the fitted outcome law, and every value draw() would
    otherwise default, given explicitly. No synthetic default reaches this path.

    between_var is T2's measured between-family variance per H feature, or, when T2 cannot
    estimate it, BETWEEN_VAR_FALLBACK: the plan's frozen 0.25 of the total variance (§5.1),
    which is then computed here and flagged in Laws.flags."""
    flags = []
    if isinstance(between_var, str):
        if between_var != BETWEEN_VAR_FALLBACK:
            raise ValueError(f"unknown between_var option {between_var!r}")
        between_var = FALLBACK_BETWEEN_FRACTION * src.H.var(axis=0)
        flags.append("between-family variance: frozen 0.25 of total variance (not estimable on T2)")
    for name, v in (("merge_lambda", merge_lambda), ("between_var", between_var),
                    ("dir_F", dir_F), ("dir_B", dir_B)):
        if v is None or not np.all(np.isfinite(np.atleast_1d(v))):
            raise ValueError(f"T2 laws need a finite {name}")
    return Laws(**feature_laws, **outcome_law(fit, src.H.mean(axis=0)),
                merge_lambda=float(merge_lambda), between_var=np.asarray(between_var, float),
                dir_F=np.asarray(dir_F, float), dir_B=np.asarray(dir_B, float), origin="T2",
                flags=tuple(flags) + tuple(f"outcome fit: {f}" for f in fit.flags))

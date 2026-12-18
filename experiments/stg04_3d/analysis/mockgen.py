"""Mock generator (plan section 5.1, "Mock study on T2, before launch").

Resamples whole pre-exclusion families of T2, with each unit's baseline features H
and its eligibility record drawn together, applies the frozen eligibility rule
inside the mock, and draws fluxes F, the offset and R5 value B and the outcome
under one of the four scenarios. Pure NumPy.
"""
from dataclasses import dataclass, field

import numpy as np

from experiments.stg04_3d.analysis import p1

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
    loading_unk: float            # u_out's loading on the unknown contrast
    sd_uout: float
    constant_unknown: float = None  # set when T2 has fewer than 5 unknowns
    merge_lambda: float = 0.3     # small-T2 family law: sizes 1 + Poisson(lambda)
    between_var: np.ndarray = None  # small-T2 family offset variance per H feature
    dir_F: np.ndarray = None      # effect direction in F's residual space
    dir_B: np.ndarray = None      # effect direction in B_perp space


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
    var = laws.between_var
    if var is None:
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
    u_out = rng.normal(0, laws.sd_uout, nfam)[fam]
    dF = laws.dir_F if laws.dir_F is not None else np.ones(pF) / np.sqrt(pF)
    dB = laws.dir_B if laws.dir_B is not None else np.ones(pB) / np.sqrt(pB)
    sF = np.sqrt(laws.sd_uF ** 2 + laws.sd_eF ** 2) or 1.0
    sB = np.sqrt(laws.sd_uperp ** 2 + laws.sd_eperp ** 2) or 1.0
    Hc = H - src.H.mean(axis=0)
    eta_pos = laws.alpha_pos + Hc @ laws.beta_pos + u_out \
        + effects.on_F * (Fresid @ dF) / sF + effects.on_Bperp * (Bperp @ dB) / sB
    u = rng.random(n)
    if laws.constant_unknown is not None:
        p_unk = np.full(n, laws.constant_unknown)
        p_pos = (1 - p_unk) / (1 + np.exp(-eta_pos))
    else:
        eta_unk = laws.alpha_unk + Hc @ laws.beta_unk + laws.loading_unk * u_out
        m = np.maximum(0.0, np.maximum(eta_pos, eta_unk))
        e0, ep, eu = np.exp(-m), np.exp(eta_pos - m), np.exp(eta_unk - m)
        tot = e0 + ep + eu
        p_pos, p_unk = ep / tot, eu / tot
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
    return Laws(A_F=np.vstack([np.zeros(pF), 0.3 * np.ones((pH, pF))]), sd_eF=1.0, sd_uF=0.3,
                C_H=np.vstack([np.zeros(pB), 0.2 * np.ones((pH, pB))]), C_F=0.3 * np.eye(pF, pB),
                sd_eperp=1.0, sd_uperp=0.3, alpha_pos=alpha_pos, beta_pos=np.r_[0.8, np.zeros(pH - 1)],
                alpha_unk=alpha_unk, beta_unk=np.zeros(pH), loading_unk=0.5, sd_uout=0.4)

"""Outcome law for the mock study: a multinomial logit with one family random effect.

Plan section 5.1 ("Outcomes") names the model and leaves the fitting method to the
blind amendment. This module is the candidate, revised after Dots' review of draft 2
(28354b6 item 2), with its rules stated before any T2 outcome is seen:

- Method. The marginal likelihood is integrated by adaptive Gauss-Hermite quadrature
  of order AGHQ_ORDER, centred on each family's mode with the curvature there, for
  every fit and every value of s. There is no switch between methods: Laplace is the
  order-1 case and is kept only as a diagnostic. Plain (non-adaptive) Gauss-Hermite of
  high order is the reference in the tests.
- Codes. Categories are NEG, POS, UNK = 0, 1, 2 here. P1 codes outcomes as -1, 1, 0;
  convert with mockgen.encode_outcome, never by passing P1's array directly.
- Identifiability. Negative is the reference; a common shift of all three logits
  cancels, so only the two contrasts are modelled: eta_pos = x b_pos + u_f,
  eta_unk = x b_unk + l u_f, u_f ~ N(0, s^2). The positive loading is fixed at 1; l is
  free only while s > 0, and is reported as 0 when s = 0.
- Inner mode. Newton's method per family, at most INNER_MAX_ITER steps, each capped at
  INNER_MAX_STEP; converged when every step is below INNER_TOL. A likelihood evaluated
  at an unconverged mode is treated as failed (+inf to the optimizer), and a fit whose
  final mode is unconverged counts as not converged.
- Failure against boundary. A random-effects fit that does not converge is a failure:
  it is flagged and retried with RIDGE_STRONG, never replaced silently by the
  fixed-effects fit. A converged random-effects fit with s below S_MIN, or with no
  likelihood gain over the fixed-effects fit, is the variance boundary: the
  fixed-effects fit is used and flagged "variance at boundary".
- Sparse categories. Fewer than 5 unknowns: the unknown probability is the observed
  fraction, constant, and a binary logit with the random effect is fitted to positive
  against negative (plan section 5.1).
- Separation. A ridge RIDGE on the slopes (not intercepts); a fit with any
  |coefficient| above SEPARATION_LIMIT, or a fitted probability below 1e-8 for an
  observed outcome, is flagged "separation" and refit with RIDGE_STRONG.
- Convergence. BFGS with numerical gradients; converged when the gradient's max-norm
  is below GRAD_TOL within MAX_ITER iterations. If both ridges fail, the constant
  model (observed category fractions, no random effect) is used and flagged.
"""
from dataclasses import dataclass

import numpy as np

S_MIN = 1e-2
BOUNDARY_GAIN = 0.0
RIDGE = 1e-2
RIDGE_STRONG = 1.0
SEPARATION_LIMIT = 15.0
GRAD_TOL = 1e-4
MAX_ITER = 400
AGHQ_ORDER = 15
GH_ORDER = 80
MIN_UNKNOWNS = 5
INNER_MAX_ITER = 100
INNER_MAX_STEP = 5.0
INNER_TOL = 1e-10

NEG, POS, UNK = 0, 1, 2


@dataclass
class Fit:
    kind: str                 # "multinomial", "binary+constant", "constant"
    b_pos: np.ndarray = None  # intercept first, on H as supplied (not centred)
    b_unk: np.ndarray = None
    sigma: float = 0.0
    loading: float = 0.0
    constant_unknown: float = None
    fractions: tuple = None   # (neg, pos, unk); among non-unknowns when constant_unknown is set
    loglik: float = float("nan")
    flags: tuple = ()
    converged: bool = True
    method: str = "adaptive Gauss-Hermite"


class InnerModeError(ArithmeticError):
    """A family's mode did not converge."""


# ------------------------------------------------------------ likelihood parts

def _logp(eta_pos, eta_unk, y, binary):
    """Log probability of each unit's category given the linear predictors."""
    if binary:
        return np.where(y == POS, -np.logaddexp(0, -eta_pos), -np.logaddexp(0, eta_pos))
    m = np.maximum(0.0, np.maximum(eta_pos, eta_unk))
    lse = m + np.log(np.exp(-m) + np.exp(eta_pos - m) + np.exp(eta_unk - m))
    num = np.where(y == POS, eta_pos, np.where(y == UNK, eta_unk, 0.0))
    return num - lse


def _score_curv(ep, eu, y, lw, binary):
    """Per unit: d/du log p(y | u) and -d2/du2 log p(y | u)."""
    if binary:
        pp = 1 / (1 + np.exp(-np.clip(ep, -500, 500)))
        return (y == POS) - pp, pp * (1 - pp)
    m = np.maximum(0.0, np.maximum(ep, eu))
    e0, e1, e2 = np.exp(-m), np.exp(ep - m), np.exp(eu - m)
    t = e0 + e1 + e2
    pp, pu = e1 / t, e2 / t
    mean = pp + lw * pu
    return ((y == POS) - pp) + lw * ((y == UNK) - pu), pp + lw ** 2 * pu - mean ** 2


def family_modes(xp, xu, y, fam, nf, sigma, loading, binary):
    """Newton per family on log p(y | u) + log N(u; 0, s^2). Returns (u, h, converged)."""
    u = np.zeros(nf)
    converged = False
    for _ in range(INNER_MAX_ITER):
        g_unit, h_unit = _score_curv(xp + u[fam], xu + loading * u[fam], y, loading, binary)
        g = np.bincount(fam, g_unit, nf) - u / sigma ** 2
        h = np.bincount(fam, h_unit, nf) + 1 / sigma ** 2
        step = np.clip(g / h, -INNER_MAX_STEP, INNER_MAX_STEP)
        u += step
        if np.max(np.abs(step)) < INNER_TOL:
            converged = True
            break
    _, h_unit = _score_curv(xp + u[fam], xu + loading * u[fam], y, loading, binary)
    h = np.bincount(fam, h_unit, nf) + 1 / sigma ** 2
    return u, h, converged


def marginal_loglik(X, y, fam, b_pos, b_unk, sigma, loading, binary=False, order=AGHQ_ORDER,
                    strict=True):
    """Sum over families of log int prod p(y | u) N(u; 0, s^2) du by adaptive Gauss-Hermite
    of the given order (order 1 is the Laplace approximation). strict: raise InnerModeError
    if any family's mode did not converge."""
    nf = int(fam.max()) + 1
    xp = X @ b_pos
    xu = X @ b_unk if not binary else np.zeros(len(y))
    if sigma <= 0:
        return float(np.sum(_logp(xp, xu, y, binary)))
    uh, h, ok = family_modes(xp, xu, y, fam, nf, sigma, loading, binary)
    if strict and not ok:
        raise InnerModeError("family mode not converged")
    nodes, weights = np.polynomial.hermite.hermgauss(order)
    scale = np.sqrt(2.0 / h)
    terms = np.empty((order, nf))
    for k, x in enumerate(nodes):
        uk = uh + scale * x
        lp = np.bincount(fam, _logp(xp + uk[fam], xu + loading * uk[fam], y, binary), nf)
        prior = -uk ** 2 / (2 * sigma ** 2) - 0.5 * np.log(2 * np.pi * sigma ** 2)
        terms[k] = np.log(weights[k]) + x ** 2 + lp + prior
    mx = terms.max(axis=0)
    return float(np.sum(mx + np.log(np.exp(terms - mx).sum(axis=0)) + np.log(scale)))


def laplace_loglik(X, y, fam, b_pos, b_unk, sigma, loading, binary=False):
    """Laplace approximation (adaptive quadrature of order 1); a diagnostic only."""
    return marginal_loglik(X, y, fam, b_pos, b_unk, sigma, loading, binary, order=1, strict=False)


def quadrature_loglik(X, y, fam, b_pos, b_unk, sigma, loading, binary=False, order=GH_ORDER):
    """Plain (non-adaptive) Gauss-Hermite on the prior: the tests' reference."""
    nf = int(fam.max()) + 1
    xp = X @ b_pos
    xu = X @ b_unk if not binary else np.zeros(len(y))
    if sigma <= 0:
        return float(np.sum(_logp(xp, xu, y, binary)))
    nodes, weights = np.polynomial.hermite.hermgauss(order)
    total = np.empty((order, nf))
    for k, x in enumerate(nodes):
        uk = np.sqrt(2) * sigma * x
        total[k] = np.bincount(fam, _logp(xp + uk, xu + loading * uk, y, binary), nf)
    a = total + np.log(weights)[:, None] - 0.5 * np.log(np.pi)
    mx = a.max(axis=0)
    return float(np.sum(mx + np.log(np.exp(a - mx).sum(axis=0))))


def predict(fit, H, u=0.0):
    """Category probabilities (neg, pos, unk) at features H (as supplied to fit) and
    family effect u. For fits with constant_unknown, the unknown probability is that
    constant."""
    H = np.atleast_2d(np.asarray(H, float))
    n = len(H)
    if fit.kind == "constant":
        f = fit.fractions
        if fit.constant_unknown is not None:
            q = fit.constant_unknown
            pos = (1 - q) * f[POS] / (f[NEG] + f[POS])
            return np.column_stack([np.full(n, 1 - q - pos), np.full(n, pos), np.full(n, q)])
        return np.tile(np.array(f, float), (n, 1))
    X = np.hstack([np.ones((n, 1)), H])
    ep = X @ fit.b_pos + u
    if fit.kind == "binary+constant":
        q = fit.constant_unknown
        pos = (1 - q) / (1 + np.exp(-ep))
        return np.column_stack([1 - q - pos, pos, np.full(n, q)])
    eu = X @ fit.b_unk + (fit.loading * u if fit.sigma > 0 else 0.0)
    e = np.exp(np.column_stack([np.zeros(n), ep, eu]))
    return e / e.sum(axis=1, keepdims=True)


# -------------------------------------------------------------------- optimizer

def _bfgs(f, x0, max_iter=MAX_ITER, gtol=GRAD_TOL, h=1e-5):
    def grad(x):
        g = np.empty_like(x)
        for i in range(len(x)):
            e = np.zeros_like(x)
            e[i] = h
            g[i] = (f(x + e) - f(x - e)) / (2 * h)
        return g
    x = np.asarray(x0, float)
    fx = f(x)
    if not np.isfinite(fx):
        return x, fx, False
    g = grad(x)
    if not np.all(np.isfinite(g)):
        return x, fx, False
    Hinv = np.eye(len(x))
    for _ in range(max_iter):
        if np.max(np.abs(g)) < gtol:
            return x, fx, True
        d = -Hinv @ g
        if g @ d >= 0:
            Hinv = np.eye(len(x))
            d = -g
        t = 1.0
        while t > 1e-12:
            xn = x + t * d
            fn = f(xn)
            if np.isfinite(fn) and fn <= fx + 1e-4 * t * (g @ d):
                break
            t *= 0.5
        else:
            return x, fx, False
        gn = grad(xn)
        if not np.all(np.isfinite(gn)):
            return xn, fn, False
        s, yv = xn - x, gn - g
        sy = s @ yv
        if sy > 1e-12:
            rho = 1 / sy
            I = np.eye(len(x))
            Hinv = (I - rho * np.outer(s, yv)) @ Hinv @ (I - rho * np.outer(yv, s)) + rho * np.outer(s, s)
        x, fx, g = xn, fn, gn
    return x, fx, np.max(np.abs(g)) < gtol


# ------------------------------------------------------------------------- fit

def _design(H):
    return np.hstack([np.ones((len(H), 1)), H])


def _fit_once(X, y, fam, binary, ridge, with_re, order=AGHQ_ORDER):
    p = X.shape[1]

    def unpack(th):
        bp = th[:p]
        bu = th[p:2 * p] if not binary else np.zeros(p)
        k = p if binary else 2 * p
        s = np.exp(th[k]) if with_re else 0.0
        l = th[k + 1] if (with_re and not binary) else 1.0
        return bp, bu, s, l

    def nll(th):
        bp, bu, s, l = unpack(th)
        pen = 0.5 * ridge * (np.sum(bp[1:] ** 2) + np.sum(bu[1:] ** 2))
        try:
            return -marginal_loglik(X, y, fam, bp, bu, s, l, binary, order) + pen
        except InnerModeError:
            return np.inf

    n_b = p if binary else 2 * p
    th0 = np.zeros(n_b + ((1 if binary else 2) if with_re else 0))
    if with_re:
        th0[n_b] = np.log(0.5)
        if not binary:
            th0[n_b + 1] = 1.0
    th, fval, ok = _bfgs(nll, th0)
    bp, bu, s, l = unpack(th)
    return bp, bu, s, l, -fval, bool(ok and np.isfinite(fval))


def _separated(X, y, bp, bu, binary):
    if np.max(np.abs(np.r_[bp, bu])) > SEPARATION_LIMIT:
        return True
    lp = _logp(X @ bp, X @ bu if not binary else np.zeros(len(y)), y, binary)
    return bool(np.min(lp) < np.log(1e-8))


def fit(H, y, fam, order=AGHQ_ORDER):
    """Fit the outcome law on T2 under the rules in the module docstring. y uses this
    module's codes (NEG, POS, UNK = 0, 1, 2)."""
    X = _design(np.asarray(H, float))
    y = np.asarray(y)
    if not np.all(np.isin(y, (NEG, POS, UNK))):
        raise ValueError("outcomes must be coded NEG, POS, UNK = 0, 1, 2")
    fam = np.unique(np.asarray(fam), return_inverse=True)[1]
    flags = []
    n_unk = int(np.sum(y == UNK))
    binary = n_unk < MIN_UNKNOWNS
    const_unk = None
    if binary:
        const_unk = n_unk / len(y)
        flags.append("sparse unknowns: constant unknown probability")
        keep = y != UNK
        X, y, fam = X[keep], y[keep], np.unique(fam[keep], return_inverse=True)[1]
    fractions = tuple(float(np.mean(y == c)) for c in (NEG, POS, UNK))
    for ridge in (RIDGE, RIDGE_STRONG):
        bp, bu, s, l, ll_re, ok_re = _fit_once(X, y, fam, binary, ridge, True, order)
        if not ok_re:
            flags.append(f"random-effects fit not converged (ridge {ridge:g})")
            continue
        bp0, bu0, _, _, ll_fe, ok_fe = _fit_once(X, y, fam, binary, ridge, False, order)
        if s < S_MIN or not (ll_re - ll_fe) > BOUNDARY_GAIN:
            if not ok_fe:
                flags.append(f"fixed-effects fit not converged (ridge {ridge:g})")
                continue
            flags.append("variance at boundary: s = 0")
            bp, bu, s, l, ll = bp0, bu0, 0.0, 0.0, ll_fe
        else:
            ll = ll_re
            if binary:
                l = 0.0
        if _separated(X, y, bp, bu, binary):
            flags.append("separation")
            continue
        kind = "binary+constant" if binary else "multinomial"
        return Fit(kind, bp, None if binary else bu, s, l, const_unk, fractions, ll, tuple(flags), True)
    flags.append("constant model")
    return Fit("constant", fractions=fractions, constant_unknown=const_unk, flags=tuple(flags),
               converged=False)

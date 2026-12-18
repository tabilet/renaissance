"""Outcome law for the mock study: a multinomial logit with one family random effect.

Plan section 5.1 ("Outcomes") names the model and leaves the fitting method to the
blind amendment. This module is the candidate Dots reviewed (a0f8f7a item 5), with
its rules stated before any T2 outcome is seen:

- Identifiability. Categories negative (reference), positive and unknown. A common
  shift of all three logits cancels, so only the two contrasts against negative are
  modelled: eta_pos = x b_pos + u_f, eta_unk = x b_unk + l u_f, u_f ~ N(0, s^2). The
  loading on the positive contrast is fixed at 1; l is free only while s > 0.
- Variance boundary. s = exp(log_s). If the fitted s is below S_MIN, or the
  Laplace log likelihood with the random effect is not above the fixed-effect fit's
  by at least BOUNDARY_GAIN, the fixed-effect fit (s = 0, l undefined) is used.
- Sparse categories. Fewer than 5 unknowns: the unknown probability is the
  observed fraction, constant, and a binary logit with the random effect is fitted
  to positive against negative (plan section 5.1).
- Separation. A ridge penalty RIDGE on the slopes (not intercepts) keeps estimates
  finite; a fit with any |coefficient| above SEPARATION_LIMIT, or a fitted category
  probability below 1e-8 for an observed outcome, is flagged "separation" and refit
  with RIDGE_STRONG.
- Convergence. BFGS with numerical gradients; converged when the gradient's
  max-norm is below GRAD_TOL within MAX_ITER iterations. Failing twice (with
  RIDGE, then RIDGE_STRONG), the constant model (observed category fractions, no
  random effect) is used and flagged.
- Check. For one random effect, the Laplace log likelihood is compared with
  Gauss-Hermite quadrature of order GH_ORDER on synthetic fixtures (tests).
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
GH_ORDER = 80
MIN_UNKNOWNS = 5

NEG, POS, UNK = 0, 1, 2


@dataclass
class Fit:
    kind: str                 # "multinomial", "binary+constant", "constant"
    b_pos: np.ndarray = None  # intercept first
    b_unk: np.ndarray = None
    sigma: float = 0.0
    loading: float = float("nan")
    constant_unknown: float = None
    fractions: tuple = None
    loglik: float = float("nan")
    flags: tuple = ()
    converged: bool = True


# ------------------------------------------------------------ likelihood parts

def _logp(eta_pos, eta_unk, y, binary):
    """Log probability of each unit's category given the linear predictors."""
    if binary:
        # positive against negative only
        return np.where(y == POS, -np.logaddexp(0, -eta_pos), -np.logaddexp(0, eta_pos))
    m = np.maximum(0.0, np.maximum(eta_pos, eta_unk))
    lse = m + np.log(np.exp(-m) + np.exp(eta_pos - m) + np.exp(eta_unk - m))
    num = np.where(y == POS, eta_pos, np.where(y == UNK, eta_unk, 0.0))
    return num - lse


def laplace_loglik(X, y, fam, b_pos, b_unk, sigma, loading, binary=False, iters=50):
    """Sum over families of the Laplace approximation to log int prod p(y|u) N(u; 0, s^2) du."""
    nf = int(fam.max()) + 1
    xp = X @ b_pos
    xu = X @ b_unk if not binary else np.zeros(len(y))
    if sigma <= 0:
        return float(np.sum(_logp(xp, xu, y, binary)))
    u = np.zeros(nf)
    lw = loading
    for _ in range(iters):
        ep, eu = xp + u[fam], xu + lw * u[fam]
        if binary:
            pp = 1 / (1 + np.exp(-np.clip(ep, -500, 500)))
            g_unit = (y == POS) - pp
            h_unit = pp * (1 - pp)
        else:
            m = np.maximum(0.0, np.maximum(ep, eu))
            e0, e1, e2 = np.exp(-m), np.exp(ep - m), np.exp(eu - m)
            t = e0 + e1 + e2
            pp, pu = e1 / t, e2 / t
            # d/du log p = (1[y=pos] - pp) + l (1[y=unk] - pu)
            g_unit = ((y == POS) - pp) + lw * ((y == UNK) - pu)
            # -d2/du2 log p = Var of (1, l) score under the category distribution
            mean = pp + lw * pu
            h_unit = pp + lw ** 2 * pu - mean ** 2
        g = np.bincount(fam, g_unit, nf) - u / sigma ** 2
        h = np.bincount(fam, h_unit, nf) + 1 / sigma ** 2
        step = g / h
        u += step
        if np.max(np.abs(step)) < 1e-10:
            break
    ep, eu = xp + u[fam], xu + lw * u[fam]
    lp = np.bincount(fam, _logp(ep, eu, y, binary), nf)
    # recompute curvature at the mode
    if binary:
        pp = 1 / (1 + np.exp(-np.clip(ep, -500, 500)))
        h_unit = pp * (1 - pp)
    else:
        m = np.maximum(0.0, np.maximum(ep, eu))
        e0, e1, e2 = np.exp(-m), np.exp(ep - m), np.exp(eu - m)
        t = e0 + e1 + e2
        pp, pu = e1 / t, e2 / t
        mean = pp + lw * pu
        h_unit = pp + lw ** 2 * pu - mean ** 2
    h = np.bincount(fam, h_unit, nf) + 1 / sigma ** 2
    g_mode = lp - u ** 2 / (2 * sigma ** 2) - 0.5 * np.log(2 * np.pi * sigma ** 2)
    return float(np.sum(g_mode + 0.5 * np.log(2 * np.pi) - 0.5 * np.log(h)))


def quadrature_loglik(X, y, fam, b_pos, b_unk, sigma, loading, binary=False, order=GH_ORDER):
    """Same marginal likelihood by Gauss-Hermite quadrature (for checking only)."""
    nf = int(fam.max()) + 1
    xp = X @ b_pos
    xu = X @ b_unk if not binary else np.zeros(len(y))
    if sigma <= 0:
        return float(np.sum(_logp(xp, xu, y, binary)))
    nodes, weights = np.polynomial.hermite.hermgauss(order)
    total = np.full((order, nf), 0.0)
    for k, x in enumerate(nodes):
        uk = np.sqrt(2) * sigma * x
        total[k] = np.bincount(fam, _logp(xp + uk, xu + loading * uk, y, binary), nf)
    lw = np.log(weights)[:, None] - 0.5 * np.log(np.pi)
    a = total + lw
    mx = a.max(axis=0)
    return float(np.sum(mx + np.log(np.exp(a - mx).sum(axis=0))))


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
    fx, g = f(x), grad(x)
    Hinv = np.eye(len(x))
    for it in range(max_iter):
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


def _fit_once(X, y, fam, binary, ridge, with_re):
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
        return -laplace_loglik(X, y, fam, bp, bu, s, l, binary) + pen

    n_b = p if binary else 2 * p
    th0 = np.zeros(n_b + ((1 if binary else 2) if with_re else 0))
    if with_re:
        th0[n_b] = np.log(0.5)
        if not binary:
            th0[n_b + 1] = 1.0
    th, fval, ok = _bfgs(nll, th0)
    bp, bu, s, l = unpack(th)
    return bp, bu, s, l, -fval, ok


def _separated(X, y, bp, bu, binary):
    if np.max(np.abs(np.r_[bp, bu])) > SEPARATION_LIMIT:
        return True
    lp = _logp(X @ bp, X @ bu if not binary else np.zeros(len(y)), y, binary)
    return bool(np.min(lp) < np.log(1e-8))


def fit(H, y, fam):
    """Fit the outcome law on T2 under the rules in the module docstring."""
    X = _design(np.asarray(H, float))
    y = np.asarray(y)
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
        bp, bu, s, l, ll_re, ok_re = _fit_once(X, y, fam, binary, ridge, True)
        bp0, bu0, _, _, ll_fe, ok_fe = _fit_once(X, y, fam, binary, ridge, False)
        use_re = ok_re and s >= S_MIN and (ll_re - ll_fe) > BOUNDARY_GAIN
        if not use_re:
            if ok_re and s < S_MIN:
                flags.append("variance at boundary: s = 0")
            bp, bu, s, l, ll, ok = bp0, bu0, 0.0, float("nan"), ll_fe, ok_fe
        else:
            ll, ok = ll_re, ok_re
        sep = _separated(X, y, bp, bu, binary)
        if ok and not sep:
            kind = "binary+constant" if binary else "multinomial"
            return Fit(kind, bp, None if binary else bu, s, l, const_unk, fractions, ll, tuple(flags), True)
        flags.append("separation" if sep else "not converged")
    flags.append("constant model")
    return Fit("constant", fractions=fractions, constant_unknown=const_unk, flags=tuple(flags),
               converged=False)

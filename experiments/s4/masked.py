"""S4-02: validity masks, masked derivatives, masked sampling and three-state flux.

Masking comes before arithmetic. A support mask m is True only where every
input value is valid and finite. Filters see a zero-filled copy f~ (selected,
never multiplied, so 0 x NaN cannot occur) and the weight m itself, with zero
fill at the grid edge. Exterior values therefore cannot reach any output.

Normalized convolution at a Gaussian scale:
    N = G*f~, W = G*m, field = N/W,
    d field = (dN W - N dW)/W^2,
and both are NaN where W < w_min (a fraction of the interior kernel weight,
which is 1 for SciPy's normalized kernel) or where m is False.
"""
from itertools import product

import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates

W_MIN = .90
PASS, FAIL, INDETERMINATE = "pass", "fail", "indeterminate"


def support(*fields, valid=None, positive=()):
    """True where every field (scalar or trailing-3-vector) is finite.

    `positive` lists fields that must also be > 0 (density). `valid` is an
    optional externally supplied validity mask.
    """
    shape = np.shape(fields[0])[:3]
    m = np.ones(shape, dtype=bool) if valid is None else np.array(valid, dtype=bool, copy=True)
    for f in fields:
        a = np.asarray(f, dtype=float)
        ok = np.isfinite(a)
        if a.ndim == 4:
            ok = ok.all(axis=-1)
        m &= ok
    for f in positive:
        a = np.asarray(f, dtype=float)
        with np.errstate(invalid="ignore"):
            m &= np.where(np.isfinite(a), a, -1.) > 0
    return m


def _filled(f, m):
    return np.where(m, f, 0.)


def masked_smooth(f, m, sigma, w_min=W_MIN):
    """Normalized Gaussian smoothing of a scalar field; NaN where undefined."""
    ft = _filled(np.asarray(f, dtype=float), m)
    w = gaussian_filter(m.astype(float), sigma, mode="constant", cval=0.)
    n = gaussian_filter(ft, sigma, mode="constant", cval=0.)
    out = np.full(ft.shape, np.nan)
    ok = m & (w >= w_min)
    out[ok] = n[ok]/w[ok]
    return out, ok


class MaskedDerivative:
    """Gaussian derivatives of masked fields on one support and scale."""

    def __init__(self, m, sigma, w_min=W_MIN):
        self.m = np.asarray(m, dtype=bool)
        self.sigma = sigma
        mf = self.m.astype(float)
        self.w = gaussian_filter(mf, sigma, mode="constant", cval=0.)
        self.dw = []
        for j in range(3):
            order = [0, 0, 0]
            order[j] = 1
            self.dw.append(gaussian_filter(mf, sigma, order=order, mode="constant", cval=0.))
        self.ok = self.m & (self.w >= w_min)

    def gradient(self, f, dx):
        """d f / d x_j for j = 0, 1, 2, stacked on a trailing axis; NaN where undefined."""
        ft = _filled(np.asarray(f, dtype=float), self.m)
        n = gaussian_filter(ft, self.sigma, mode="constant", cval=0.)
        out = np.full((*ft.shape, 3), np.nan)
        w = self.w[self.ok]
        for j in range(3):
            order = [0, 0, 0]
            order[j] = 1
            dn = gaussian_filter(ft, self.sigma, order=order, mode="constant", cval=0.)
            out[..., j][self.ok] = (dn[self.ok]*w - n[self.ok]*self.dw[j][self.ok])/w**2/dx
        return out


def velocity_gradient(v, m, dx, scale, hubble=0., w_min=W_MIN):
    """Masked J[..., i, j] = d v_i / d x_j at Gaussian scale (input length units)."""
    d = MaskedDerivative(m, scale/dx, w_min)
    grad = np.empty((*m.shape, 3, 3))
    for i in range(3):
        grad[..., i, :] = d.gradient(np.asarray(v)[..., i], dx)
    grad += hubble*np.eye(3)
    return grad, d.ok


def sample(field, m, points, p, dx):
    """Linear interpolation; valid only where all 8 stencil corners are in support.

    Returns (values, valid). Invalid values are NaN.
    """
    field = np.asarray(field, dtype=float)
    pts = np.atleast_2d(np.asarray(points, dtype=float))
    n = m.shape[0]
    idx = (pts - p[0])/dx
    inside = np.all((idx >= 0) & (idx <= n - 1), axis=1)
    base = np.clip(np.floor(idx).astype(int), 0, n - 2)
    valid = inside.copy()
    for corner in product((0, 1), repeat=3):
        c = base + np.array(corner)
        valid &= m[c[:, 0], c[:, 1], c[:, 2]]
    coords = np.clip(idx, 0, n - 1).T
    if field.ndim == 3:
        vals = map_coordinates(_filled(field, m), coords, order=1, mode="nearest", prefilter=False)
    else:
        filled = np.where(m[..., None], field, 0.)
        vals = np.stack([map_coordinates(filled[..., i], coords, order=1, mode="nearest",
                                         prefilter=False) for i in range(field.shape[-1])], axis=-1)
    vals = np.where(valid if vals.ndim == 1 else valid[:, None], vals, np.nan)
    return vals, valid


def surface(rho, vel, m, p, dx, center, basis, widths, frame, hubble, face_grid=7):
    """Signed face mass flux on an oriented box, with each face's valid coverage.

    Same quadrature as the archived `_surface`. A face's sums are NaN unless
    every quadrature point is valid (coverage 1); no partial face is summed.
    """
    s = np.linspace(-1, 1, 2*face_grid + 1)[1::2]
    a, b = np.meshgrid(s, s, indexing="ij")
    signed, positive, negative = (np.full((3, 2), np.nan) for _ in range(3))
    coverage = np.zeros((3, 2))
    for i in range(3):
        tangent = [j for j in range(3) if j != i]
        da, db = (widths[j] for j in tangent)
        element = 4*da*db/a.size
        plane = center + (a[..., None]*da*basis[:, tangent[0]]
                          + b[..., None]*db*basis[:, tangent[1]]).reshape(-1, 3)
        for side, sign in enumerate((-1, 1)):
            xyz = plane + sign*widths[i]*basis[:, i]
            v, okv = sample(vel, m, xyz, p, dx)
            d, okd = sample(rho, m, xyz, p, dx)
            ok = okv & okd
            coverage[i, side] = ok.mean()
            if not ok.all():
                continue
            dv = v + hubble*xyz - frame
            flux = -sign*(dv@basis[:, i])*d*element
            signed[i, side] = flux.sum()
            positive[i, side] = np.maximum(flux, 0.).sum()
            negative[i, side] = np.maximum(-flux, 0.).sum()
    return dict(signed=signed, inward=positive, outward=negative, coverage=coverage)


def kleene_and(states):
    states = list(states)
    if FAIL in states:
        return FAIL
    if INDETERMINATE in states:
        return INDETERMINATE
    return PASS


def flux_verdict(face, eig, widths, count, density, *, flux_floor_fraction=.18,
                 outgoing_fraction=.50):
    """Three-state version of the archived `_passes_flux`.

    Two parts, combined with three-valued AND:
    - active-face floor: each active face (axis < count) needs signed inflow at
      least the expected floor; a complete active face below it is a definite
      fail; an incomplete active face is indeterminate;
    - budget: total outflow at most `outgoing_fraction` of total inflow over all
      six faces. Every face is required, so any incomplete face makes the
      budget indeterminate. No coverage threshold makes a partial face count.
    """
    widths = np.asarray(widths, dtype=float)
    complete = face["coverage"] >= 1.
    area = 4*np.prod(widths)/widths
    expected = flux_floor_fraction*np.abs(eig[:count])*widths[:count]*area[:count]*density
    floor = []
    for i in range(count):
        for side in range(2):
            if not complete[i, side]:
                floor.append(INDETERMINATE)
            else:
                floor.append(PASS if face["signed"][i, side] >= expected[i] else FAIL)
    if complete.all():
        budget = PASS if face["outward"].sum() <= outgoing_fraction*face["inward"].sum() else FAIL
    else:
        budget = INDETERMINATE
    return kleene_and(floor + [budget])

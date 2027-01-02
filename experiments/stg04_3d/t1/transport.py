"""Floor test 4's transport control (source notes §42; Peter's 13:10 UTC choice, Dots' 07:47
and 08:38 UTC specification). A marked slab of conserved cell averages translates at a uniform
velocity across a periodic box with no floor source. For every leaf cell and sample time the
exact cell average is known, so the censoring rule can be scored against an exact answer:

- f: the cell's volume fraction inside the translated slab (periodic, exact overlap);
- exact marked mass f*rho_in*V and unmarked mass (1 - f)*rho_out*V;
- exact phi = f*rho_in / (f*rho_in + (1 - f)*rho_out), a mass fraction.

For each grid value c, at each sample time t > 0, with N = t / t_cross crossings:
- over(c): exact unmarked mass in cells the numerical phi censors (phi >= c) and the exact phi
  would keep, over the exact unmarked total, per crossing;
- miss(c): exact marked mass in cells the exact phi censors and the numerical phi keeps, over
  the exact marked total, per crossing;
- baseline(c): exact unmarked mass that the exact phi itself censors, over the unmarked total
  (not per crossing: it is geometry, reported apart and never subtracted).

Nothing here is a gate: which numbers gate, and how cases combine, is Peter's to approve."""

import math

import numpy as np


def slab_fraction(lo, hi, s0, s1, left, width):
    """Fraction of each [lo, hi) inside the periodic slab [s0, s1) on a circle of `width`
    starting at `left`; s1 may pass the right face; the slab is shorter than the box."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    if not (width > 0 and s1 > s0 and s1 - s0 < width):
        raise ValueError("the slab must be shorter than the box and of positive length")
    # bring the slab's start into [left, left + width)
    s0w = left + ((s0 - left) % width)
    s1w = s0w + (s1 - s0)
    tot = np.zeros_like(lo)
    for k in (-1, 0, 1):
        tot += np.clip(np.minimum(hi, s1w + k*width) - np.maximum(lo, s0w + k*width), 0, None)
    f = tot / (hi - lo)
    return np.clip(f, 0.0, 1.0)


def exact_cells(leaf, t, spec):
    """Exact f, marked and unmarked mass and phi for each leaf cell at time t. `spec` holds
    axis, slab (s0, s1) at t = 0, rho_in, rho_out, velocity (along the axis), left, width."""
    ax = "xyz"[spec["axis"]]
    vol = np.asarray(leaf["volume"], float)
    dx = np.cbrt(vol)
    c = np.asarray(leaf[ax], float)
    shift = spec["velocity"] * t
    f = slab_fraction(c - dx/2, c + dx/2, spec["slab"][0] + shift, spec["slab"][1] + shift,
                      spec["left"], spec["width"])
    m_in = f * spec["rho_in"] * vol
    m_out = (1 - f) * spec["rho_out"] * vol
    return {"f": f, "marked": m_in, "unmarked": m_out, "phi": m_in / (m_in + m_out)}


def score(dump, spec, grid, t_cross):
    """over, miss and baseline (see the module note) for one sample, for every c in `grid`;
    with the numerical sample's own mass check and phi bounds, reported, not clipped."""
    t = float(dump["time"])
    if not (t > 0 and t_cross > 0):
        raise ValueError("a sample must lie after the start, with a positive crossing time")
    leaf = dump["leaf"]
    phi = np.asarray(leaf["phi"], float)
    mass = np.asarray(leaf["mass"], float)
    vol = np.asarray(leaf["volume"], float)
    if not (phi.shape == mass.shape == vol.shape and phi.size > 0):
        raise ValueError("the leaf arrays are empty or of different lengths")
    if not (np.all(np.isfinite(phi)) and np.all(np.isfinite(mass)) and np.all(mass > 0)):
        raise ValueError("a leaf mass or phi is not finite and positive")
    # geometry (Dots' 13:27 UTC review): finite positive volumes that tile the box exactly,
    # every cell centre inside it
    if not (np.all(np.isfinite(vol)) and np.all(vol > 0)):
        raise ValueError("a leaf volume is not finite and positive")
    box = spec.get("box")
    if box is not None:
        if not math.isclose(float(vol.sum()), box[0]*box[1]*box[2], rel_tol=1e-12):
            raise ValueError("the leaf cells do not tile the box")
        for k, a in enumerate("xyz"):
            c = np.asarray(leaf[a], float)
            if not (np.all(np.isfinite(c)) and np.all(c > 0) and np.all(c < box[k])):
                raise ValueError(f"a leaf cell centre lies outside the box along {a}")
    ex = exact_cells(leaf, t, spec)
    n = t / t_cross
    U, M = float(ex["unmarked"].sum()), float(ex["marked"].sum())
    if not (U > 0 and M > 0 and math.isfinite(U) and math.isfinite(M)):
        raise ValueError("the exact marked or unmarked total is not positive")
    marked_num = float(np.sum(mass * phi))
    rows = []
    for c in grid:
        num, exa = phi >= c, ex["phi"] >= c
        rows.append({"c": float(c),
                     "over": float(ex["unmarked"][num & ~exa].sum()) / U / n,
                     "miss": float(ex["marked"][exa & ~num].sum()) / M / n,
                     "baseline": float(ex["unmarked"][exa].sum()) / U})
    return {"time": t, "crossings": n, "U": U, "M": M,
            "mass_rel": float(mass.sum()) / (U + M) - 1.0,
            "marked_rel": marked_num / M - 1.0,
            "phi_in_bounds": bool(np.all(phi >= 0) and np.all(phi <= 1)),
            "phi_min": float(phi.min()), "phi_max": float(phi.max()), "rows": rows}

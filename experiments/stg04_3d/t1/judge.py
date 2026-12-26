"""Judging scripts for T1's floor-patch, tracer and streaming tests (plan section 4, T1; prep
plan §3.4). Each takes the quantities read from the test outputs and returns (passed, value).
They are tested here on synthetic outputs that pass and that fail; T1 runs them on Enzo's."""
import numpy as np

MISSED_MASS_LIMIT = 0.01
PANCAKE_TOL_CELLS = 0.1
STREAMING_TOL = 0.01


def floor_acts(pressure, own_pressure, phi, tracer_flag_in_cells):
    """Test 1: the floor raises the pressure in some cells, and phi = 1 and the flag are set there."""
    raised = np.asarray(pressure) > np.asarray(own_pressure)
    ok = raised.any() and bool(np.all(np.asarray(phi)[raised] == 1)) and \
        bool(np.all(np.asarray(tracer_flag_in_cells)[raised]))
    return ok, int(raised.sum())


def no_floor_control(phi, tracer_flags):
    """Test 2: with the floor off, phi stays 0 and no tracer is flagged."""
    return bool(np.all(np.asarray(phi) == 0) and not np.any(tracer_flags)), float(np.max(phi))


def unchanged_hydro(patched, unpatched, rtol=1e-12):
    """Test 3: density, velocity and energy identical to round-off."""
    worst = max(float(np.max(np.abs(patched[k] - unpatched[k]) / (np.abs(unpatched[k]) + 1e-300)))
                for k in unpatched)
    return worst <= rtol, worst


def phi_mass_conserved(phi_mass_series, rtol=1e-12):
    """Tests 4 and 5: phi's total mass conserved to round-off."""
    s = np.asarray(phi_mass_series, float)
    worst = float(np.max(np.abs(s / s[0] - 1)))
    return worst <= rtol, worst


def leakage(phi, cell_mass, from_unflagged, phi_c, crossing_times):
    """Test 4: mass with phi >= phi_c that came from unflagged gas, per crossing time."""
    m = np.asarray(cell_mass)[(np.asarray(phi) >= phi_c) & np.asarray(from_unflagged)].sum()
    return float(m) / crossing_times


def identical(a, b):
    """Tests 6 and 7 (MPI ranks, restart): phi and flags identical."""
    same = all(np.array_equal(a[k], b[k]) for k in a)
    return same, None


def shared_face_conservation(leaf_mass_series, clipped_added, phi_leaf, rtol=1e-12,
                             flushed_removed=None):
    """Tests 4 to 6, the coarse-fine and three-level shared-face cases (Dots b3ca2cb item 1,
    5521021 item 3, 2acd7d6 item 2): with the floor off, a mixed pulse crossing the faces keeps
    its leaf sum of rho*phi*dV once the mass added by zero clipping is taken out, adds no more
    than rtol by clipping, and keeps 0 <= phi <= 1 on every leaf cell of every judged state.

    `leaf_mass_series` and `phi_leaf` have one entry per judged state, each phi entry the
    nonempty leaf (active, uncovered) cells of that state. `clipped_added` is the cumulative
    mass added by the zero bounds since the baseline, measured independently on active,
    uncovered cells: it starts at 0 and never decreases. Without that record (None) the check
    is unverified and returns (None, ...), which no acceptance rule counts as a pass."""
    s = np.asarray(leaf_mass_series, float)
    if s.ndim != 1 or s.size < 2 or not np.all(np.isfinite(s)) or not (s[0] > 0):
        raise ValueError("a finite leaf-mass series of at least two states, the first positive")
    states = list(phi_leaf)
    if len(states) != s.size:
        raise ValueError("one set of leaf phi samples per judged state")
    phis = [np.ravel(np.asarray(p, float)) for p in states]
    if any(p.size == 0 for p in phis):
        raise ValueError("a judged state has no leaf samples")
    if any(not np.all(np.isfinite(p)) for p in phis):
        raise ValueError("leaf phi samples must be finite")
    bounded = all(bool(np.all((p >= 0) & (p <= 1))) for p in phis)
    if clipped_added is None:
        return None, {"verified": False, "bounded": bounded}
    c = np.asarray(clipped_added, float)
    if c.shape != s.shape or not np.all(np.isfinite(c)) or c[0] != 0 or np.any(np.diff(c) < 0):
        raise ValueError("clipping must be a cumulative record from 0, never decreasing")
    # the floor patch's flush of 0 < phi < 1e-20 (source notes §42) removes mass, measured
    # independently on the same cells as a cumulative record; it is put back before the drift
    # is taken, and its own size is held to rtol like the clipping's
    if flushed_removed is None:
        f = np.zeros_like(s)
    else:
        f = np.asarray(flushed_removed, float)
        if f.shape != s.shape or not np.all(np.isfinite(f)) or f[0] != 0 or np.any(np.diff(f) < 0):
            raise ValueError("the flush must be a cumulative record from 0, never decreasing")
    drift = float(np.max(np.abs((s - c + f) / s[0] - 1)))
    clip = float(c[-1] / s[0])
    flush = float(f[-1] / s[0])
    return (drift <= rtol and clip <= rtol and flush <= rtol and bounded), {
        "verified": True, "drift": drift, "clipped": clip, "flushed": flush, "bounded": bounded}


def crossing_flags(expected, without_extra, with_extra, after_reload, clean_control):
    """Test 7 with Dots 5521021 item 1 and 2acd7d6 item 1: at the crossing dump itself, the
    flagged tracer IDs equal the independently expected set, which must not be empty, in the
    run without an extra output, in the run with one (a wall-time restart or terminal step on
    the crossing included), and after reloading the dump, read before any verification write;
    and the clean control flags nothing. Agreement alone is not enough: three equal wrong
    sets fail."""
    e = frozenset(int(i) for i in expected)
    if not e:
        raise ValueError("the expected flagged set must name the crossing tracers")
    runs = {"without_extra": without_extra, "with_extra": with_extra, "after_reload": after_reload}
    got = {k: frozenset(int(i) for i in v) for k, v in runs.items()}
    clean = frozenset(int(i) for i in clean_control)
    detail = {k: {"missing": sorted(e - v), "extra": sorted(v - e)} for k, v in got.items()}
    detail["clean_control"] = sorted(clean)
    return all(v == e for v in got.values()) and not clean, detail


def pulse_traced(flags_after):
    """Test 8: tracers in the pulsed gas still flagged at the next output."""
    return bool(np.all(flags_after)), int(np.sum(~np.asarray(flags_after, bool)))


def affected_mass_from_colour(colour, cell_mass):
    """The floored material in each cell from an independently advected pulse colour: a passive
    scalar set to 1 on the floored gas at the pulse and 0 everywhere else, so colour x cell mass
    is the floored material a cell holds after mixing, whatever pristine gas has joined it."""
    c, m = np.asarray(colour, float), np.asarray(cell_mass, float)
    if np.any((c < 0) | (c > 1 + 1e-12)):
        raise ValueError("pulse colour outside [0, 1]")
    return c * m


COLOUR_RECOVERY_RTOL = 0.01


def colour_recovered(affected_mass, floored_mass, rtol=COLOUR_RECOVERY_RTOL):
    """Dots, b31a858 item 7: before the missed fraction is accepted, the pulse colour's total
    (colour x cell mass, summed) must recover the mass floored at the pulse within rtol, so a
    colour lost to advection or outflow cannot pass as material that was never missed."""
    total = float(np.asarray(affected_mass, float).sum())
    if floored_mass <= 0 or not np.isfinite(floored_mass):
        raise ValueError("floored mass must be positive")
    return abs(total - floored_mass) <= rtol * floored_mass, total / floored_mass


def missed_affected_mass(floored_mass, affected_mass, phi_after, has_flagged_tracer, phi_c):
    """Test 9 (Dots, 0054989 item 7): the floored material that at the next output sits in
    cells with phi < phi_c and no flagged tracer, as a fraction of the mass floored; passes at
    most 1%, inclusive. affected_mass is the floored material per cell (from
    affected_mass_from_colour or another tracked contribution), never the whole cell mass,
    so gas that never met the floor cannot count."""
    a = np.asarray(affected_mass, float)
    if floored_mass <= 0 or not np.isfinite(floored_mass):
        raise ValueError("floored mass must be positive")
    if np.any(a < 0) or a.sum() > floored_mass * (1 + 1e-9):
        raise ValueError("affected mass is negative or exceeds the mass floored")
    recovered, _ = colour_recovered(a, floored_mass)
    miss = a[(np.asarray(phi_after) < phi_c) & ~np.asarray(has_flagged_tracer, bool)].sum()
    frac = float(miss) / floored_mass
    return recovered and frac <= MISSED_MASS_LIMIT, frac


def _is_bool(x):
    return isinstance(x, (bool, np.bool_))


def patch_accepted(results_1_to_8, test_9):
    """The patch is used only if tests 1 to 8 each pass and test 9 passes: test_9 is the
    (passed, missed fraction) pair that missed_affected_mass returns, so its own pass flag,
    which carries the pulse colour's recovery, is required as well as a fraction of at most 1%
    (Dots, acf95f1 item 5). results_1_to_8 must be exactly eight booleans: an empty list, a
    (passed, value) pair or any other value is refused rather than read as truthy."""
    r = list(results_1_to_8)
    if len(r) != 8 or not all(_is_bool(x) for x in r):
        raise ValueError("tests 1 to 8 need eight explicit pass/fail booleans")
    if not (isinstance(test_9, tuple) and len(test_9) == 2 and _is_bool(test_9[0])):
        raise ValueError("test 9 needs its (passed, missed fraction) pair")
    ok9, frac = test_9
    if not np.isfinite(frac):
        raise ValueError("missed fraction is not finite")
    return all(bool(x) for x in r) and bool(ok9) and frac <= MISSED_MASS_LIMIT


def zeldovich_positions(q, a, a_cross, k):
    """Analytic pancake: x = q - (a / a_cross) sin(k q) / k, before the caustic (a < a_cross)."""
    return q - (a / a_cross) * np.sin(k * q) / k


def pancake(tracer_x, analytic_x, finest_cell):
    worst = float(np.max(np.abs(np.asarray(tracer_x) - np.asarray(analytic_x)))) / finest_cell
    return worst <= PANCAKE_TOL_CELLS, worst


def periodic_crossing(ids_before, ids_after):
    """No tracer lost or duplicated."""
    a, b = np.asarray(ids_before), np.asarray(ids_after)
    ok = len(np.unique(b)) == len(b) and set(a.tolist()) == set(b.tolist())
    return ok, len(b) - len(np.unique(b))


def streaming_decay(offsets, a_values):
    """The v_bc offset falls as 1/a within 1%, measured from the first sample over at least
    two later ones with a growing (a final row alone compares with itself: Dots ebd2125
    fourth review, item 2)."""
    o, a = np.asarray(offsets, float), np.asarray(a_values, float)
    if o.size < 3 or a.size != o.size or np.any(np.diff(a) <= 0) or not np.all(np.isfinite(o)) \
            or o[0] == 0:
        return False, float("inf")
    pred = o[0] * a[0] / a
    worst = float(np.max(np.abs(o / pred - 1)))
    return worst <= STREAMING_TOL, worst

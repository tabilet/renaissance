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


def shared_face_conservation(leaf_mass_series, clipped_added, phi_leaf, rtol=1e-12):
    """Tests 4 to 6, the coarse-fine and three-level shared-face cases (Dots b3ca2cb item 1,
    5521021 item 3): with the floor off, a mixed pulse crossing the faces keeps its leaf sum of
    rho*phi*dV once the mass added by zero clipping is taken out, adds no more than rtol by
    clipping, and keeps 0 <= phi <= 1 on every leaf cell. Returns (passed, worst values)."""
    s = np.asarray(leaf_mass_series, float)
    c = np.asarray(clipped_added, float)
    if s.ndim != 1 or s.shape != c.shape or s.size < 2 or not (s[0] > 0):
        raise ValueError("a leaf-mass series and its clipping series of the same length")
    if not (np.all(np.isfinite(s)) and np.all(np.isfinite(c)) and np.all(c >= 0)):
        raise ValueError("leaf masses and clipping must be finite, clipping non-negative")
    drift = float(np.max(np.abs((s - c) / s[0] - 1)))
    clip = float(np.max(c) / s[0])
    phi = np.concatenate([np.ravel(np.asarray(p, float)) for p in phi_leaf])
    bounded = bool(np.all((phi >= 0) & (phi <= 1)))
    return (drift <= rtol and clip <= rtol and bounded), {"drift": drift, "clipped": clip,
                                                          "bounded": bounded}


def flags_independent_of_output(without_extra, with_extra, after_reload):
    """Test 7 with Dots 5521021 item 1: the same crossing run without and with an extra output
    (a wall-time restart on the crossing included) ends with the same flagged tracer IDs, read
    before any verification write, and a reload of the dump gives that set again."""
    a, b, r = (frozenset(int(i) for i in x) for x in (without_extra, with_extra, after_reload))
    return (a == b == r), {"only_without": sorted(a - b), "only_with": sorted(b - a),
                           "lost_on_reload": sorted(b - r), "gained_on_reload": sorted(r - b)}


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
    """The v_bc offset falls as 1/a within 1%."""
    o, a = np.asarray(offsets, float), np.asarray(a_values, float)
    pred = o[0] * a[0] / a
    worst = float(np.max(np.abs(o / pred - 1)))
    return worst <= STREAMING_TOL, worst

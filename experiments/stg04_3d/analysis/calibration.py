"""Mock-study calibration rules (plan section 5.1, "Mock study on T2, before launch").

Decision logic only, on counts and summaries, so every boundary Dots asked to keep
(49563f1, a0f8f7a) is a plain unit test. The simulation that produces the counts
is in mockstudy.py.
"""
from dataclasses import dataclass, field

import numpy as np

from experiments.stg04_3d.analysis.binom import cutoff

GRID_VALUES = 12
PILOT_PAIRS = 200
USABLE_MIN = 100                 # a grid value is usable if at least 100 of its 200 pairs are
INFEASIBLE_MAX_FRACTION = 0.20   # more than 20% of usable pairs infeasible -> infeasible
TARGETS = {"small": 3.0, "large": 6.0}
SCORED_MOCKS = 1_000
P1A_FALSE_CLAIM_MAX = 66         # of 1,000, in (a) and (d)
MIN_TESTED = 200                 # P1b: n at least 200 at a feasible size
EVALUABLE_MIN = 0.80
COVERAGE_CENTRE, COVERAGE_HALF_WIDTH = 0.90, 0.03
UNSTABLE_MAX = 0.10

CALIBRATED = "calibrated"
NOT_REACHED = "target not reached"
UNCALIBRATED = "uncalibrated"


@dataclass(frozen=True)
class GridValue:
    """Pilot results at one coefficient value.

    increments: the achieved increment in G0 for each usable pair.
    infeasible: for each usable pair, whether its K cannot hold the target.
    """
    coef: float
    n_pairs: int
    increments: tuple = ()
    infeasible: tuple = ()
    pairs: tuple = ()          # every pair's full record (mockstudy.PairResult), usable or not

    @property
    def n_usable(self):
        return len(self.increments)

    @property
    def usable(self):
        return self.n_usable >= USABLE_MIN

    @property
    def mean(self):
        return float(np.mean(self.increments)) if self.increments else float("nan")


@dataclass(frozen=True)
class Cell:
    """One scenario at one size."""
    scenario: str
    size: str
    status: str                       # CALIBRATED, NOT_REACHED or UNCALIBRATED
    coef: tuple = ()                  # chosen coefficients (P1a's, then P1b's where used)
    achieved: tuple = ()              # achieved mean increments, same order
    n_usable: int = 0
    infeasible_fraction: float = float("nan")
    marks: tuple = ()                 # e.g. "P1a coefficient from (b)", "(b) target not reached"

    @property
    def infeasible(self):
        return self.status != UNCALIBRATED and self.infeasible_fraction > INFEASIBLE_MAX_FRACTION

    @property
    def feasible(self):
        """Section 5.1 "Feasible size": calibrated or target not reached, and neither
        uncalibrated nor infeasible."""
        return self.status in (CALIBRATED, NOT_REACHED) and not self.infeasible

    @property
    def draws_scored_mocks(self):
        return self.status != UNCALIBRATED


def choose(values, target):
    """Choice and fallback over one pilot grid.

    Returns (status, chosen GridValue or None). Smallest usable value whose mean
    reaches the target -> calibrated; otherwise the usable value with the greatest
    mean, smallest coefficient on ties -> target not reached; no usable value ->
    uncalibrated.
    """
    usable = sorted((v for v in values if v.usable), key=lambda v: v.coef)
    if not usable:
        return UNCALIBRATED, None
    for v in usable:
        if v.mean >= target:
            return CALIBRATED, v
    best = max(v.mean for v in usable)
    return NOT_REACHED, min((v for v in usable if v.mean == best), key=lambda v: v.coef)


def infeasible_fraction(flags):
    flags = list(flags)
    return float(np.mean(flags)) if flags else float("nan")


def single_cell(scenario, size, values, target):
    """(b) at a size (P1a's coefficient), or (d) (P1b's, with B_F = 0)."""
    status, v = choose(values, target)
    if v is None:
        return Cell(scenario, size, UNCALIBRATED)
    return Cell(scenario, size, status, (v.coef,), (v.mean,), v.n_usable,
                infeasible_fraction(v.infeasible))


@dataclass(frozen=True)
class Recheck:
    """(c)'s joint recheck: fresh pairs at (c)'s chosen coefficients."""
    n_pairs: int
    p1a_increments: tuple        # per usable pair
    p1b_increments: tuple        # per usable pair
    infeasible_joint: tuple      # per usable pair: room over H cannot hold both targets
    pairs: tuple = ()            # every pair's full record

    @property
    def n_usable(self):
        return len(self.p1a_increments)


def cell_c(size, b_cell, p1b_values, recheck, target):
    """(c) at a size, dependent on (b) at the same size.

    (b) uncalibrated -> (c) uncalibrated. Otherwise P1a's coefficient is (b)'s,
    P1b's is searched with it held, and the joint recheck decides: fewer than 100
    usable of its 200 pairs -> uncalibrated; either achieved increment short of its
    target -> target not reached; (b)'s mark carries over; joint infeasibility over
    the recheck's usable pairs. Both stages are kept (Dots, 28354b6 item 4): a (c) grid
    that only reached its fallback stays "target not reached" even if the recheck's
    increments reach both targets, and the grid stage's mean is recorded in the marks.
    """
    marks = ["P1a coefficient from (b)"]
    if b_cell.status == UNCALIBRATED:
        return Cell("c", size, UNCALIBRATED, marks=tuple(marks + ["(b) uncalibrated"]))
    status, v = choose(p1b_values, target)
    if v is None:
        return Cell("c", size, UNCALIBRATED, marks=tuple(marks))
    if recheck is None or recheck.n_usable < USABLE_MIN:
        return Cell("c", size, UNCALIBRATED, (b_cell.coef[0], v.coef), marks=tuple(
            marks + ["joint recheck below 100 usable pairs"]))
    a_mean = float(np.mean(recheck.p1a_increments))
    b_mean = float(np.mean(recheck.p1b_increments))
    reached = a_mean >= target and b_mean >= target
    if b_cell.status == NOT_REACHED:
        marks.append("(b) target not reached")
    marks.append(f"(c) grid: {status}, mean {v.mean:.3g} at {v.coef:.3g}")
    if not reached:
        marks.append("joint recheck: target not reached")
    final = CALIBRATED if (reached and b_cell.status == CALIBRATED and status == CALIBRATED) \
        else NOT_REACHED
    return Cell("c", size, final, (b_cell.coef[0], v.coef), (a_mean, b_mean), recheck.n_usable,
                infeasible_fraction(recheck.infeasible_joint), tuple(marks))


# ------------------------------------------------------------- checks per cell

@dataclass(frozen=True)
class CellResults:
    """What the scored mocks of one cell produced."""
    n_mocks: int
    n_evaluable: int
    p1a_found: int                      # final claims (found, not imprecise), over all mocks
    p1b_reaching_gate: int = 0          # P1a claimed
    p1b_tested: int = 0                 # P1b produced a p-value
    p1b_stable: int = 0                 # tested with a stable P1b interval
    p1b_found: int = 0                  # final claims, over the tested mocks
    coverage: dict = None               # quantity -> fraction covered; None if unavailable
    p1b_coverage: dict = None
    unstable_fraction: float = 0.0
    p1b_unstable_fraction: float = 0.0
    p1a_found_raw: int = 0              # the test alone, before imprecision (diagnostic)
    p1b_found_raw: int = 0


def coverage_ok(cov, unstable):
    """90% +/- 3 points for each of G0, G_L, G_U; more than 10% unstable fails."""
    if cov is None or any(cov.get(q) is None for q in ("g0", "gl", "gu")):
        return None
    if unstable > UNSTABLE_MAX:
        return False
    return all(abs(cov[q] - COVERAGE_CENTRE) <= COVERAGE_HALF_WIDTH + 1e-12 for q in ("g0", "gl", "gu"))


def evaluable_ok(r):
    return r.n_mocks > 0 and r.n_evaluable / r.n_mocks >= EVALUABLE_MIN


@dataclass(frozen=True)
class P1bVerdict:
    calibrated: bool
    reason: str


def p1b_calibration(cells, results):
    """Section 5.1 "P1b's opportunities, separately per feasible size" and "Infeasible cells".

    cells, results: dicts keyed by (scenario, size). P1b calibration requires at least
    one feasible size in each of (b) and (c), and all required checks must pass at
    every feasible size in each: n at least 200, the false-claim check (in (b)) and
    coverage over tested mocks with stable intervals (in (b) and (c)). An infeasible
    (b) cell whose false claims exceed c(n) vetoes; one within c(n) adds nothing and
    never substitutes for coverage.
    """
    sizes = sorted({s for (sc, s) in cells if sc in ("b", "c")})
    feas = {sc: [s for s in sizes if (sc, s) in cells and cells[(sc, s)].feasible] for sc in "bc"}
    # veto from infeasible (b) cells, checked whatever else holds
    for s in sizes:
        c = cells.get(("b", s))
        if c is not None and c.infeasible and ("b", s) in results:
            r = results[("b", s)]
            if r.p1b_tested and r.p1b_found > cutoff(r.p1b_tested):
                return P1bVerdict(False, f"veto: false claims in infeasible (b) at {s}")
    if not feas["b"]:
        return P1bVerdict(False, "descriptive: no feasible size in (b)")
    if not feas["c"]:
        return P1bVerdict(False, "descriptive: no feasible size in (c)")
    for sc in "bc":
        for s in feas[sc]:
            r = results.get((sc, s))
            if r is None:
                return P1bVerdict(False, f"descriptive: no results for ({sc}) at {s}")
            if r.p1b_tested < MIN_TESTED:
                return P1bVerdict(False, f"not demonstrated: n = {r.p1b_tested} in ({sc}) at {s}")
            if sc == "b" and r.p1b_found > cutoff(r.p1b_tested):
                return P1bVerdict(False, f"not demonstrated: false claims in (b) at {s}")
            ok = coverage_ok(r.p1b_coverage, r.p1b_unstable_fraction)
            if ok is None:
                return P1bVerdict(False, f"descriptive: coverage unavailable in ({sc}) at {s}")
            if not ok:
                return P1bVerdict(False, f"not demonstrated: coverage in ({sc}) at {s}")
    return P1bVerdict(True, "calibrated")


@dataclass(frozen=True)
class P1aVerdict:
    usable: bool
    reasons: tuple
    false_claim_basis: str


def p1a_calibration(cells, results):
    """P1a's checks: false claims at most 66 of 1,000 in (a) and (d), over all mocks
    (on (a) alone, marked, if (d) is uncalibrated); evaluability at least 80% in
    every cell that draws mocks; coverage in every cell that draws mocks and is not
    infeasible."""
    reasons = []
    d = cells.get(("d", "large"))
    basis = "(a) and (d)" if d is not None and d.draws_scored_mocks else "(a) alone"
    for key in [("a", "single")] + ([("d", "large")] if basis == "(a) and (d)" else []):
        r = results.get(key)
        if r is None or r.p1a_found > P1A_FALSE_CLAIM_MAX * r.n_mocks / SCORED_MOCKS:
            reasons.append(f"false claims in {key[0]}")
    for key, c in cells.items():
        if not c.draws_scored_mocks:
            continue
        r = results.get(key)
        if r is None or not evaluable_ok(r):
            reasons.append(f"evaluability in {key}")
            continue
        if c.infeasible:
            continue
        ok = coverage_ok(r.coverage, r.unstable_fraction)
        if ok is not True:
            reasons.append(f"coverage in {key}")
    return P1aVerdict(not reasons, tuple(reasons), basis)


def room(K, expected_positives, expected_comparison_hits):
    """The most the richer arm can gain at K: min(K, expected positives) minus the
    comparison arm's expected hits."""
    return min(K, expected_positives) - expected_comparison_hits


def pair_infeasible(K, expected_positives, expected_comparison_hits, targets):
    """A pilot pair is infeasible when its room cannot hold the target, or in (c) both
    targets together (targets is one target, or a pair summed for the joint check)."""
    need = sum(targets) if isinstance(targets, (tuple, list)) else targets
    return room(K, expected_positives, expected_comparison_hits) < need


PERMUTATION_FAILURE_PREFIX = "false claims"


def rescuable_by_generator(p1a):
    """True when P1a's calibration failed only on the permutation test's false-claim
    checks. Coverage and evaluability failures are not permutation results, and the
    conditional generator cannot clear them (section 5.1; Dots, 396161f item 1)."""
    return bool(p1a.reasons) and all(r.startswith(PERMUTATION_FAILURE_PREFIX) for r in p1a.reasons)


def main_run_modes(p1a, p1b, conditional_generator_passed=False, t2_floor_met=True):
    """What the main run may claim, from the calibration verdicts (section 5.1).

    - Below T2's floor of 10 assessable positives, everything is descriptive.
    - P1a is claimable if its calibration passed, or if it failed only on the permutation
      test's false claims and the conditional generator then passed its own check on fresh
      mocks with the pilot coefficients kept. A coverage or evaluability failure is never
      rescued, with or without the generator.
    - The conditional generator is pending (p1.conditional_generator_test), so today any
      failed calibration gives the descriptive stop, and Peter is told before launch.
    - P1b is claimable only behind a claimable P1a and its own calibration; at run time
      P1b is still opened only behind an actual P1a claim (p1.evaluate_holdout)."""
    if not t2_floor_met:
        return {"P1a": "descriptive", "P1b": "descriptive"}
    a_ok = p1a.usable or (conditional_generator_passed and rescuable_by_generator(p1a))
    modes = {"P1a": "claimable" if a_ok else "descriptive"}
    modes["P1b"] = "claimable" if a_ok and p1b.calibrated else "descriptive"
    return modes

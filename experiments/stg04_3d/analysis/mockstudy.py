"""Mock study orchestration (plan section 5.1): pilots, the joint recheck, scored mocks
and coverage targets. The decision rules are in calibration.py.

Every random stream comes from one root seed and a role key, so pilot pairs, recheck
pairs, scored mocks and target holdouts never share draws (Dots, a0f8f7a item 1).
All sizes are parameters; the plan's values are the defaults in Config.
"""
from dataclasses import dataclass, field

import numpy as np

from experiments.stg04_3d.analysis import calibration as cal, mockgen, p1

ROLES = {"pilot": 1, "recheck": 2, "scored": 3, "target": 4, "test": 5, "pilot_target": 6,
         "recheck_target": 7}
SCENARIO_CODE = {"a": 1, "b": 2, "c": 3, "d": 4}
SIZE_CODE = {"single": 0, "small": 1, "large": 2}
CONTRAST_CODE = {"P1a": 1, "P1b": 2}


def stream(root, role, *keys):
    """A generator for one role and key tuple; distinct roles never share a spawn key."""
    return np.random.default_rng(np.random.SeedSequence(root, spawn_key=(ROLES[role],) + tuple(keys)))


@dataclass
class Config:
    root_seed: int = 20261218
    grid: tuple = tuple(np.linspace(0.0, 3.3, cal.GRID_VALUES))   # frozen grid, 12 values from 0
    pilot_pairs: int = cal.PILOT_PAIRS
    pilot_holdouts: int = 500
    scored_mocks: int = cal.SCORED_MOCKS
    target_holdouts: int = 2_000
    n_permutations: int = p1.N_PERMUTATIONS
    n_bootstrap: int = p1.N_BOOTSTRAP
    min_distinct: int = p1.MIN_DISTINCT_PERMUTATIONS
    holdout_factor: int = 8
    max_target_discard: float = 0.05
    max_redraw_factor: int = 20


# ------------------------------------------------------------- fresh holdouts

def fresh_holdouts(src, laws, effects, n_units, K, n, rng, max_factor=20):
    """n fresh holdouts conditioned on the size restriction only: a holdout whose P1
    universe has fewer than 2K units is discarded and redrawn. No other condition
    (stop floor, families, permutation, decision) is applied. Returns (holdouts,
    discarded fraction); holdouts is None if n could not be accepted."""
    acc, tried = [], 0
    while len(acc) < n and tried < max_factor * n:
        tried += 1
        u = mockgen.draw(src, laws, effects, n_units, rng).universe
        if len(u) >= 2 * K:
            acc.append(u)
    disc = (tried - len(acc)) / tried if tried else 0.0
    return (acc if len(acc) == n else None), disc


def contrast_gains(u, fm, contrast):
    base, rich = p1.CONTRASTS[contrast]
    K = fm.k.K
    return p1.gains(u.outcome, p1.top_k(u, fm.models[rich], rich, K),
                    p1.top_k(u, fm.models[base], base, K))


def arm_hits(u, fm, arm):
    return int(np.sum(u.outcome[p1.top_k(u, fm.models[arm], arm, fm.k.K)] == p1.POSITIVE))


# ----------------------------------------------------------------- pilot pairs

@dataclass(frozen=True)
class PairResult:
    usable: bool
    increment: float = float("nan")          # contrast's own increment in expected G0
    increment_p1a: float = float("nan")      # recorded for the joint recheck
    expected_positives: float = float("nan")
    comparison_hits: float = float("nan")    # the contrast's comparison arm
    baseline_hits: float = float("nan")      # arm H, for (c)'s joint room
    K: int = 0


def pilot_pair(src, laws, effects, contrast, cfg, rng_dev, rng_hold):
    n_dev = len(src.ids)
    dev = mockgen.draw(src, laws, effects, n_dev, rng_dev).universe
    fm = p1.freeze(dev)
    if not fm.k.feasible:
        return PairResult(False)
    holds, _ = fresh_holdouts(src, laws, effects, cfg.holdout_factor * n_dev, fm.k.K,
                              cfg.pilot_holdouts, rng_hold, cfg.max_redraw_factor)
    if holds is None:
        return PairResult(False, K=fm.k.K)
    g_c = np.mean([contrast_gains(u, fm, contrast)[0] for u in holds])
    g_a = np.mean([contrast_gains(u, fm, "P1a")[0] for u in holds])
    comp = p1.CONTRASTS[contrast][0]
    return PairResult(True, float(g_c), float(g_a), float(np.mean([u.n_positive for u in holds])),
                      float(np.mean([arm_hits(u, fm, comp) for u in holds])),
                      float(np.mean([arm_hits(u, fm, "H") for u in holds])), fm.k.K)


def grid_value(src, laws, scenario, size, contrast, coef, held, cfg, vi):
    """All pilot pairs at one grid value. held: P1a's coefficient held fixed in (c)."""
    target = cal.TARGETS[size]
    eff = _effects(scenario, contrast, coef, held)
    incs, infs = [], []
    for j in range(cfg.pilot_pairs):
        keys = (SCENARIO_CODE[scenario], SIZE_CODE[size], CONTRAST_CODE[contrast], vi, j)
        r = pilot_pair(src, laws, eff, contrast, cfg, stream(cfg.root_seed, "pilot", *keys),
                       stream(cfg.root_seed, "pilot_target", *keys))
        if r.usable:
            incs.append(r.increment)
            infs.append(cal.pair_infeasible(r.K, r.expected_positives, r.comparison_hits, target))
    return cal.GridValue(coef, cfg.pilot_pairs, tuple(incs), tuple(infs))


def _effects(scenario, contrast, coef, held):
    if scenario == "b":
        return mockgen.Effects.scenario("b", cF=coef)
    if scenario == "c":
        return mockgen.Effects.scenario("c", cF=held, cB=coef)
    if scenario == "d":
        return mockgen.Effects.scenario("d", cB=coef)
    return mockgen.Effects()


def recheck(src, laws, size, cF, cB, cfg):
    """(c)'s joint recheck: fresh pairs at the chosen coefficients, both increments and the
    joint room over H."""
    target = cal.TARGETS[size]
    eff = mockgen.Effects.scenario("c", cF=cF, cB=cB)
    a, b, inf = [], [], []
    for j in range(cfg.pilot_pairs):
        keys = (SIZE_CODE[size], j)
        r = pilot_pair(src, laws, eff, "P1b", cfg, stream(cfg.root_seed, "recheck", *keys),
                       stream(cfg.root_seed, "recheck_target", *keys))
        if r.usable:
            a.append(r.increment_p1a)
            b.append(r.increment)
            inf.append(cal.pair_infeasible(r.K, r.expected_positives, r.baseline_hits,
                                           (target, target)))
    return cal.Recheck(cfg.pilot_pairs, tuple(a), tuple(b), tuple(inf))


def calibrate(src, laws, cfg):
    """Pilot every cell and freeze its coefficients and status before any scored mock."""
    cells = {("a", "single"): cal.Cell("a", "single", cal.CALIBRATED)}
    for size in ("small", "large"):
        vals = [grid_value(src, laws, "b", size, "P1a", c, None, cfg, i) for i, c in enumerate(cfg.grid)]
        b = cal.single_cell("b", size, vals, cal.TARGETS[size])
        cells[("b", size)] = b
        if b.status == cal.UNCALIBRATED:
            cells[("c", size)] = cal.cell_c(size, b, [], None, cal.TARGETS[size])
            continue
        vals_c = [grid_value(src, laws, "c", size, "P1b", c, b.coef[0], cfg, i)
                  for i, c in enumerate(cfg.grid)]
        status, v = cal.choose(vals_c, cal.TARGETS[size])
        rc = recheck(src, laws, size, b.coef[0], v.coef, cfg) if v is not None else None
        cells[("c", size)] = cal.cell_c(size, b, vals_c, rc, cal.TARGETS[size])
    vals_d = [grid_value(src, laws, "d", "large", "P1b", c, None, cfg, i) for i, c in enumerate(cfg.grid)]
    cells[("d", "large")] = cal.single_cell("d", "large", vals_d, cal.TARGETS["large"])
    return cells


# ----------------------------------------------------------------- scored mocks

@dataclass
class MockOutcome:
    result: p1.HoldoutResult
    covered: dict = None          # P1a: quantity -> covered
    covered_p1b: dict = None
    stable: bool = False
    stable_p1b: bool = False


def _targets(src, laws, effects, fm, contrast, n_units, cfg, rng):
    holds, disc = fresh_holdouts(src, laws, effects, n_units, fm.k.K, cfg.target_holdouts, rng,
                                 cfg.max_redraw_factor)
    if holds is None or disc > cfg.max_target_discard:
        return None
    g = np.array([contrast_gains(u, fm, contrast) for u in holds], float)
    return dict(zip(("g0", "gl", "gu"), g.mean(axis=0)))


def _covers(iv, tgt):
    return {q: getattr(iv, q)[0] <= tgt[q] <= getattr(iv, q)[1] for q in ("g0", "gl", "gu")}


def scored_mock(src, laws, effects, cfg, keys):
    """One independent pair: a development set the size of T2 and a holdout of 8 times
    that, both from pre-exclusion families, with the whole frozen pipeline rerun."""
    n_dev = len(src.ids)
    rng = stream(cfg.root_seed, "scored", *keys)
    dev = mockgen.draw(src, laws, effects, n_dev, rng).universe
    hold = mockgen.draw(src, laws, effects, cfg.holdout_factor * n_dev, rng).universe
    fm = p1.freeze(dev)
    res = p1.evaluate_holdout(hold, fm, stream(cfg.root_seed, "test", *keys), cfg.n_permutations,
                              cfg.n_bootstrap, cfg.min_distinct)
    out = MockOutcome(res)
    trng = stream(cfg.root_seed, "target", *keys)
    if res.evaluable_p1a and res.interval_p1a is not None and res.interval_p1a.stable:
        tgt = _targets(src, laws, effects, fm, "P1a", cfg.holdout_factor * n_dev, cfg, trng)
        if tgt is not None:
            out.covered, out.stable = _covers(res.interval_p1a, tgt), True
    if res.p1b_state == "tested" and res.interval_p1b is not None and res.interval_p1b.stable:
        tgt = _targets(src, laws, effects, fm, "P1b", cfg.holdout_factor * n_dev, cfg, trng)
        if tgt is not None:
            out.covered_p1b, out.stable_p1b = _covers(res.interval_p1b, tgt), True
    return out


def run_cell(src, laws, cell, cfg):
    """Scored mocks for one calibrated or "target not reached" cell; none if uncalibrated."""
    if not cell.draws_scored_mocks:
        return None
    if cell.scenario == "a":
        eff = mockgen.Effects()
    elif cell.scenario == "b":
        eff = mockgen.Effects.scenario("b", cF=cell.coef[0])
    elif cell.scenario == "c":
        eff = mockgen.Effects.scenario("c", cF=cell.coef[0], cB=cell.coef[1])
    else:
        eff = mockgen.Effects.scenario("d", cB=cell.coef[0])
    outs = [scored_mock(src, laws, eff, cfg, (SCENARIO_CODE[cell.scenario], SIZE_CODE[cell.size], m))
            for m in range(cfg.scored_mocks)]
    return summarize(outs)


def summarize(outs):
    n = len(outs)
    ev = [o for o in outs if o.result.evaluable_p1a]
    stab = [o for o in ev if o.stable]
    tested = [o for o in outs if o.result.p1b_state == "tested"]
    stab_b = [o for o in tested if o.stable_p1b]
    cov = lambda xs, key: ({q: float(np.mean([getattr(o, key)[q] for o in xs])) for q in ("g0", "gl", "gu")}
                           if xs else None)
    return cal.CellResults(
        n_mocks=n, n_evaluable=len(ev),
        p1a_found=sum(bool(o.result.p1a and o.result.p1a.found) for o in outs),
        p1b_reaching_gate=sum(bool(o.result.p1a and o.result.p1a.found) for o in outs),
        p1b_tested=len(tested), p1b_stable=len(stab_b),
        p1b_found=sum(bool(o.result.p1b.found) for o in tested),
        coverage=cov(stab, "covered"), p1b_coverage=cov(stab_b, "covered_p1b"),
        unstable_fraction=(1 - len(stab) / len(ev)) if ev else 1.0,
        p1b_unstable_fraction=(1 - len(stab_b) / len(tested)) if tested else 1.0)

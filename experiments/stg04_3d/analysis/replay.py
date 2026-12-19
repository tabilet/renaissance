"""V1's replay harness (plan section 6.6, "V1, the collapse rule against the run"), with both
modes, an interface for the count design's collapse rule, and comparison with measured
brackets. The rule is not frozen yet, so V1 stays deferred; the tests use a toy rule.

A rule is a callable rule(state, supply, dt_myr) -> (new_state, events), with events a set
drawn from {"E1", "E2"}. state starts from the unit's aperture record at first detection.
A supply predictor is a callable predict(state_at_decision, t) -> supply per Myr.
"""
from dataclasses import dataclass, field


@dataclass
class Unit:
    uid: object
    times: list                         # dump times from first detection, Myr
    aperture0: dict                     # aperture record at first detection
    supply: list                        # measured supply through the aperture per interval
    measured: dict = field(default_factory=dict)   # endpoint -> bracket (lower_t, upper_t)
    left_censored: dict = field(default_factory=dict)  # endpoint -> bool
    covered_to: float = None            # last time the unit's record covers (lost or gaps after)


def run(unit, rule, mode, decision_t=None, predict=None):
    """Forecast: measured supply up to the decision date, then the model's own prediction from
    the state at that date. Conditional replay: measured supply to the end (not a prediction).
    Returns {endpoint: first time the rule reports it, or None}; a unit left-censored for an
    endpoint is counted but its timing is not forecast ("left-censored")."""
    if mode not in ("forecast", "replay"):
        raise ValueError(mode)
    if mode == "forecast" and (decision_t is None or predict is None):
        raise ValueError("a forecast needs the decision date and a supply predictor")
    if mode == "forecast" and not any(abs(t - decision_t) <= 1e-9 for t in unit.times):
        # an interval straddling the decision would use measured supply across it (Dots,
        # 0054989 item 6): the decision must be a sampled boundary
        raise ValueError("the decision date is not a sampled dump of this unit")
    state = dict(unit.aperture0)
    first = {}
    at_decision = None
    for i in range(len(unit.times) - 1):
        t0, t1 = unit.times[i], unit.times[i + 1]
        if mode == "forecast" and t0 >= decision_t:
            if at_decision is None:
                at_decision = dict(state)
            s = predict(at_decision, t0)
        else:
            s = unit.supply[i]
        state, events = rule(state, s, t1 - t0)
        for e in events:
            first.setdefault(e, t1)
    out = {}
    for e in ("E1", "E2"):
        out[e] = "left-censored" if unit.left_censored.get(e) else first.get(e)
    return out


def compare_to_brackets(unit, predicted):
    """Per endpoint: 'left-censored', 'no event observed' (noncooler with no prediction),
    'inside' (predicted time within the measured bracket), 'early', 'late', 'missed',
    'spurious', or 'unknown coverage': a prediction after the unit's record stops (lost or
    beyond the last covered dump) is neither confirmed nor spurious (Dots, 0054989 item 6)."""
    out = {}
    for e, p in predicted.items():
        if p == "left-censored":
            out[e] = "left-censored"
            continue
        br = unit.measured.get(e)
        if br is None or br[1] is None:
            if p is None:
                out[e] = "no event observed"
            elif unit.covered_to is not None and p > unit.covered_to:
                out[e] = "unknown coverage"
            else:
                out[e] = "spurious"
        elif p is None:
            out[e] = "missed"
        elif br[0] is not None and p <= br[0]:
            out[e] = "early"
        elif p > br[1]:
            out[e] = "late"
        else:
            out[e] = "inside"
    return out


def toy_rule(threshold_e1, threshold_e2):
    """A toy collapse rule for the harness's tests: the aperture mass grows by the supply;
    E1 when it passes threshold_e1, E2 when it passes threshold_e2."""
    def rule(state, supply, dt):
        m = state["mass"] + supply * dt
        ev = set()
        if m >= threshold_e1:
            ev.add("E1")
        if m >= threshold_e2:
            ev.add("E2")
        return dict(state, mass=m), ev
    return rule

"""The choice rule (plan section 4, "Choice rule, in order"), with every exit that returns to
Peter."""
import math
from dataclasses import dataclass

ORDER = (("i", "A"), ("i", "B"), ("ii", "A"), ("ii", "B"), ("iii", "A"), ("iii", "B"),
         ("iv", "A"), ("iv", "B"))
MAX_DAYS = 7.0
MAX_MEMORY_FRACTION = 0.70
SUPPORT_MIN = 10
GIVES_UP = {"ii": "histories before z = 22 and the secondary z = 22 decision",
            "iii": "events visible only at 1.1 Myr",
            "iv": "histories before z = 22, the secondary decision and events visible only at 1.1 Myr"}


@dataclass
class Candidate:
    combination: str
    option: str
    coverage_ok: bool
    feasible_k: bool
    mock_study_ok: bool
    histories_ok: bool
    disk_ok: bool
    memory_v16_gb: float
    days_v16_s_high: float
    positives_z16: int = None     # this combination's own subsampled T2 support by z = 16


@dataclass
class Decision:
    action: str            # "launch", "launch on Peter's yes", "return to Peter"
    candidate: tuple = None
    notes: tuple = ()


def _number(x):
    try:
        return x is not None and not isinstance(x, bool) and math.isfinite(float(x))
    except (TypeError, ValueError):
        return False


def choose(t2_reached_z, candidates, ram_gb):
    """candidates: {(combination, option): Candidate}, only those T2 can forecast. The
    support check uses the chosen candidate's own subsampled count of distinct assessable
    positives by z = 16 (Dots, 0054989 item 9); a candidate with a missing or non-finite
    budget, memory or support is dropped, never read as passing."""
    if not _number(ram_gb) or ram_gb <= 0:
        raise ValueError("RAM must be a positive finite number")
    if not _number(t2_reached_z):
        raise ValueError("T2's last redshift must be a finite number")
    notes = []
    if t2_reached_z > 16.0:
        return Decision("return to Peter", None, ("T2 did not reach z = 16",))
    usable = {}
    for key in ORDER:
        c = candidates.get(key)
        if c is None:
            continue
        if (c.combination, c.option) != key:
            raise ValueError(f"candidate filed under {key} is {(c.combination, c.option)}")
        if key[1] == "A" and t2_reached_z > 15.0:
            continue                           # A only if T2 reached z = 15
        if not all(x is True for x in (c.coverage_ok, c.feasible_k, c.mock_study_ok,
                                       c.histories_ok, c.disk_ok)):
            continue
        bad = [n for n, v in (("memory", c.memory_v16_gb), ("days", c.days_v16_s_high),
                              ("support", c.positives_z16)) if not _number(v) or float(v) < 0]
        if bad:
            notes.append(f"({key[0]}){key[1]} dropped: missing, non-finite or negative {', '.join(bad)}")
            continue
        if c.memory_v16_gb > MAX_MEMORY_FRACTION * ram_gb:
            continue
        usable[key] = c
    for key in ORDER:
        c = usable.get(key)
        if c is not None and c.days_v16_s_high <= MAX_DAYS:
            needs_yes = False
            if c.positives_z16 * 8 < SUPPORT_MIN:
                needs_yes = True
                notes.append(f"support check for ({key[0]}){key[1]}: its distinct assessable "
                             "positives by z = 16 times 8 is below 10; the run is likely to close "
                             "unscored; Peter decides")
            if key[0] != "i":
                needs_yes = True
                notes.append(f"choice ({key[0]}){key[1]} gives up {GIVES_UP[key[0]]}")
            return Decision("launch on Peter's yes" if needs_yes else "launch", key, tuple(notes))
    notes.append("no candidate remains: stop for Peter, or launch with V1 or P1 explicitly deferred")
    return Decision("return to Peter", None, tuple(notes))

"""The choice rule (plan section 4, "Choice rule, in order"), with every exit that returns to
Peter."""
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


@dataclass
class Decision:
    action: str            # "launch", "launch on Peter's yes", "return to Peter"
    candidate: tuple = None
    notes: tuple = ()


def choose(t2_reached_z, candidates, ram_gb, t2_positives_z16):
    """candidates: {(combination, option): Candidate}, only those T2 can forecast."""
    notes = []
    if t2_reached_z > 16.0:
        return Decision("return to Peter", None, ("T2 did not reach z = 16",))
    if t2_positives_z16 * 8 < SUPPORT_MIN:
        notes.append("support check: T2's distinct assessable positives by z = 16 times 8 is below "
                     "10; the run is likely to close unscored; Peter decides")
    usable = {}
    for key in ORDER:
        c = candidates.get(key)
        if c is None:
            continue
        if key[1] == "A" and t2_reached_z > 15.0:
            continue                           # A only if T2 reached z = 15
        if not (c.coverage_ok and c.feasible_k and c.mock_study_ok and c.histories_ok and c.disk_ok):
            continue
        if c.memory_v16_gb > MAX_MEMORY_FRACTION * ram_gb:
            continue
        usable[key] = c
    for key in ORDER:
        c = usable.get(key)
        if c is not None and c.days_v16_s_high <= MAX_DAYS:
            if key[0] != "i":
                notes.append(f"choice ({key[0]}){key[1]} gives up {GIVES_UP[key[0]]}")
                return Decision("launch on Peter's yes", key, tuple(notes))
            if notes:
                return Decision("launch on Peter's yes", key, tuple(notes))
            return Decision("launch", key, tuple(notes))
    notes.append("no candidate remains: stop for Peter, or launch with V1 or P1 explicitly deferred")
    return Decision("return to Peter", None, tuple(notes))

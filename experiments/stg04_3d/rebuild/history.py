"""Histories rebuilt from records: event brackets (plan section 6.5), occupation fractions (S-O1 to S-O3),
ledger with the hazard rules (S-R1, S-R2, S-R5, S-R8, S-M1 to S-M6, S-R3; section 6.1 item 5).
Each endpoint (E1, the cooled label, E2) is run separately (S-M6)."""
import math
from dataclasses import dataclass, field

UNAVAILABLE = "unavailable"


def bracket(states):
    """states: per sampled dump, True (state present), False (absent) or None (missed or
    failed dump). Returns the first-seen bracket with the four kinds of missing information:
    {"lower": index of the last dump without, "upper": first dump with, "left_censored",
    "widened" (a gap inside the bracket), "right_censored", "coverage": (first, last, gaps)}."""
    seen = [i for i, s in enumerate(states) if s is not None]
    gaps = [i for i, s in enumerate(states) if s is None]
    cov = (seen[0], seen[-1], gaps) if seen else (None, None, gaps)
    out = {"lower": None, "upper": None, "left_censored": False, "widened": False,
           "right_censored": False, "coverage": cov}
    if not seen:
        out["right_censored"] = True
        return out
    for i in seen:
        if states[i]:
            out["upper"] = i
            break
    if out["upper"] is None:
        out["right_censored"] = True          # "no event observed" over the coverage
        return out
    if out["upper"] == seen[0]:
        out["left_censored"] = True
        return out
    lower = max(i for i in seen if i < out["upper"])
    out["lower"] = lower
    out["widened"] = any(lower < g < out["upper"] for g in gaps)
    return out


def occupation(current, ancestry_first_event_t, t_now, window_myr):
    """S-O1 (current occupation, this dump alone), S-O2 (cumulative ancestry) and S-O3 (first
    event within the window), each over all eligible hosts; each is its own fraction."""
    n = len(current)
    if n == 0:
        return {"S-O1": UNAVAILABLE, "S-O2": UNAVAILABLE, "S-O3": UNAVAILABLE}
    anc = [t is not None and t <= t_now for t in ancestry_first_event_t]
    rec = [t is not None and t_now - window_myr < t <= t_now for t in ancestry_first_event_t]
    return {"S-O1": sum(map(bool, current)) / n, "S-O2": sum(anc) / n, "S-O3": sum(rec) / n}


# ---------------------------------------------------------------- merger rules

AT_RISK, USED_UP, UNKNOWN = "at risk", "used up", "unknown"


def descendant_status(parent_statuses):
    """S-M1 to S-M3: a parent with a known earlier event uses up the endpoint for the
    descendant (a known success outranks unknown ancestry); otherwise any parent of unknown
    ancestry or unresolved event makes the descendant unknown, never at risk; otherwise at risk.
    (S-M4: with all parents at risk, at most one new event is counted, on the continuing main.)"""
    if USED_UP in parent_statuses:
        return USED_UP
    if UNKNOWN in parent_statuses:
        return UNKNOWN
    return AT_RISK


# --------------------------------------------------------------- cohort ledger

@dataclass
class Fate:
    """What happened to one member of A by the interval's end."""
    kind: str               # "event", "merger", "linked" (still at risk, observed), "loss"
    reason: str = ""        # loss reason, or the descendant's status after a merger
    unresolved_order: bool = False   # S-M5: event and merger in the same interval


LOSS_REASONS = ("lost link", "missed dump", "failed centre", "left region", "below mass floor")


@dataclass
class Interval:
    roster: dict                     # host -> Fate, for A fixed at the start (S-R1)
    entrants: int = 0
    dt_myr: float = 1.1
    volume: float = 1.0              # comoving volume for S-R3
    entrant_events: int = 0


def ledger(iv):
    """S-R1, S-R2, S-R5, S-R8 and S-R3 for one interval. Unresolved order (S-M5) is carried
    both ways as two assignments."""
    def one(assign_event):
        A = list(iv.roster)
        C = [h for h in A if iv.roster[h].kind != "loss"]
        events = sum(1 for h in C if iv.roster[h].kind == "event"
                     or (iv.roster[h].unresolved_order and assign_event))
        mergers = {}
        for h in C:
            f = iv.roster[h]
            if f.kind == "merger" and not (f.unresolved_order and assign_event):
                mergers[f.reason] = mergers.get(f.reason, 0) + 1
        losses = {}
        for h in A:
            f = iv.roster[h]
            if f.kind == "loss":
                losses[f.reason] = losses.get(f.reason, 0) + 1
        out = {"A": len(A), "C": len(C), "entrants": iv.entrants, "events": events,
               "mergers": mergers, "losses": losses, "dt_myr": iv.dt_myr}
        out["h"] = events / len(C) if C else UNAVAILABLE                     # S-R2, S-R8
        out["censoring"] = sum(losses.values()) / len(A) if A else UNAVAILABLE  # S-R5, S-R8
        h = out["h"]
        out["rate_per_myr"] = (-math.log(1 - h) / iv.dt_myr
                               if h != UNAVAILABLE and h < 1 else None)
        out["site_rate"] = (events + iv.entrant_events) / (iv.volume * iv.dt_myr)  # S-R3
        out["fates"] = {h: (iv.roster[h].kind, iv.roster[h].reason) for h in A}
        return out
    if any(f.unresolved_order for f in iv.roster.values()):
        return {"assignments": [one(False), one(True)]}
    return one(False)

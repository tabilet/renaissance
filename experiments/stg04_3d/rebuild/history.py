"""Histories rebuilt from records: event brackets (plan section 6.5), occupation fractions (S-O1 to S-O3),
ledger with the hazard rules (S-R1, S-R2, S-R5, S-R8, S-M1 to S-M6, S-R3; section 6.1 item 5).
Each endpoint (E1, the cooled label, E2) is run separately (S-M6)."""
import itertools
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
    alternatives: dict = None        # an uncertain success time (S-M2): {assignment: Fate}
    source: str = ""                 # what the assignment is about: hosts with one source move together


LOSS_REASONS = ("lost link", "missed dump", "failed centre", "left region", "below mass floor",
                "floor censored")
MAX_UNRESOLVED = 12                  # 2^12 assignments at most in one interval


@dataclass
class Interval:
    roster: dict                     # host -> Fate, for A fixed at the start (S-R1)
    entrants: int = 0
    dt_myr: float = 1.1
    volume: float = 1.0              # comoving volume for S-R3
    entrant_events: int = 0
    observed_sites: int = None       # first sites observed in the interval, each counted once


def merger_fates(parents, main, event_observed):
    """S-M1 to S-M5 for one shared descendant (Dots, 0054989 item 6). parents: {host: status}
    for every parent; main: the continuing main progenitor (largest DM share). Returns
    {host: Fate} for the parents that are at risk (members of A).
    - a parent with a known earlier event uses the endpoint up (S-M1, S-M2): every at-risk
      parent ends in a merger whose descendant is used up, and no new event is counted;
    - otherwise a parent of unknown ancestry makes the descendant unknown (S-M3);
    - otherwise all parents are at risk: at most one newly observed event is counted, on the
      continuing main (S-M4), carried both ways as an unresolved order with the merger
      (S-M5); every other parent ends in a merger."""
    status = descendant_status(list(parents.values()))
    out = {}
    for h, st in parents.items():
        if st != AT_RISK:
            continue
        if status == USED_UP:
            out[h] = Fate("merger", "descendant used up")
        elif status == UNKNOWN:
            out[h] = Fate("merger", "descendant unknown")
        elif h == main and event_observed:
            out[h] = Fate("merger", "descendant used up", unresolved_order=True)
        else:
            out[h] = Fate("merger", "descendant used up" if event_observed else "descendant at risk")
    return out


def after_uncertain_success(feasible_times, t):
    """S-M2 with an uncertain success time: from the latest time in the feasible set onward the
    endpoint is used up for the descendants; before it, each feasible time is an assignment."""
    F = sorted(feasible_times)
    if not F:
        raise ValueError("an uncertain success needs at least one feasible time")
    if t >= F[-1]:
        return USED_UP
    return {"assignments": {tf: (USED_UP if tf <= t else AT_RISK) for tf in F}}


def _pairs(key, fate, host):
    """A fate's alternative key as (source, option) pairs: a tuple of pairs, or a plain option
    under the fate's own source (or the host itself)."""
    if isinstance(key, tuple) and all(isinstance(x, tuple) and len(x) == 2 for x in key):
        return key
    return ((fate.source or repr(host), key),)


def ledger(iv):
    """S-R1, S-R2, S-R5, S-R8 and S-R3 for one interval. Each unresolved order (S-M5) is carried
    both ways, independently, and each uncertain success time (S-M2, after_uncertain_success)
    through each of its assignments: the product of all of them is reported. Under each one a
    host counted as an event reads as an event in the reported fates, never as a merger.
    confirmed_events leaves out every event whose order or time is unresolved. The volumetric
    site rate counts each observed first site once, whatever the assignment (Dots, b31a858
    item 4)."""
    unresolved = sorted((h for h, f in iv.roster.items() if f.unresolved_order), key=repr)
    uncertain = sorted((h for h, f in iv.roster.items() if f.alternatives), key=repr)
    # each source (an uncertain parent) has its options; a host's alternatives are keyed by the
    # (source, option) pairs it depends on, so hosts fed by one parent read one choice of it
    sources = {}
    for h in uncertain:
        for key in iv.roster[h].alternatives:
            for src, opt in _pairs(key, iv.roster[h], h):
                sources.setdefault(src, set()).add(opt)
    sources = {k: sorted(v) for k, v in sources.items()}
    n_assign = 2 ** len(unresolved) * math.prod(len(v) for v in sources.values())
    if n_assign > 2 ** MAX_UNRESOLVED:
        raise ValueError(f"{n_assign} assignments in one interval")

    def chosen(h, src):
        f = iv.roster[h]
        if not f.alternatives:
            return f
        for key, alt in f.alternatives.items():
            if all(src[s_] == o for s_, o in _pairs(key, f, h)):
                return alt
        raise ValueError(f"no alternative of {h!r} matches the chosen sources")

    def fate(h, assign):
        f = chosen(h, assign["_sources"])
        if f.unresolved_order and assign.get(h):
            return Fate("event", "", True)
        return f

    confirmed = sum(1 for h, f in iv.roster.items()
                    if f.kind == "event" and not f.unresolved_order and not f.alternatives)

    def one(assign):
        A = list(iv.roster)
        F = {h: fate(h, assign) for h in A}
        C = [h for h in A if F[h].kind != "loss"]
        events = sum(1 for h in C if F[h].kind == "event")
        mergers, losses = {}, {}
        for h in C:
            if F[h].kind == "merger":
                mergers[F[h].reason] = mergers.get(F[h].reason, 0) + 1
        for h in A:
            if F[h].kind == "loss":
                losses[F[h].reason] = losses.get(F[h].reason, 0) + 1
        out = {"A": len(A), "C": len(C), "entrants": iv.entrants, "events": events,
               "confirmed_events": confirmed, "mergers": mergers, "losses": losses, "dt_myr": iv.dt_myr}
        out["h"] = events / len(C) if C else UNAVAILABLE                     # S-R2, S-R8
        out["censoring"] = sum(losses.values()) / len(A) if A else UNAVAILABLE  # S-R5, S-R8
        h = out["h"]
        out["rate_per_myr"] = (-math.log(1 - h) / iv.dt_myr
                               if h != UNAVAILABLE and h < 1 else None)
        sites = iv.observed_sites if iv.observed_sites is not None else events + iv.entrant_events
        out["site_rate"] = sites / (iv.volume * iv.dt_myr)                   # S-R3
        out["fates"] = {h: (F[h].kind, F[h].reason) for h in A}
        out["assignment"] = {k: v for k, v in assign.items() if k != "_sources"}
        out["assignment"].update(assign["_sources"])
        return out
    if not unresolved and not uncertain:
        return one({"_sources": {}})
    # each choice of uncertain success times first, shared by every host with that source; then
    # the S-M5 orders left unresolved under that choice, its own included (Dots, acf95f1 item 2)
    out = []
    for combo in itertools.product(*[[(src, k) for k in opts] for src, opts in sorted(sources.items())]):
        src = dict(combo)
        open_ = sorted((h for h in iv.roster if chosen(h, src).unresolved_order), key=repr)
        for bits in itertools.product((False, True), repeat=len(open_)):
            a = dict(zip(open_, bits))
            a["_sources"] = src
            out.append(one(a))
    if len(out) > 2 ** MAX_UNRESOLVED:
        raise ValueError(f"{len(out)} assignments in one interval")
    return {"assignments": out, "unresolved": unresolved, "uncertain": uncertain}

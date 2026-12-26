"""From what `t1/collect.py` reads to each T1 verdict (plan section 4, T1). Every function takes
plain dicts (a dump is {"time", "cycle", "redshift", "grids", "leaf", "tracers", "t1diag"?}) and
returns a record: the verdict (True, False, or None for unverified), the values the judge
compared, and why. `t1/judge.py` decides; this module only gathers its inputs, so a verdict is
never computed twice in two ways.

Choices made here, for Dots' review with the T1 run sheet:
- Floor test 1 and the traced pulse (test 8) are judged from the diagnostic build's floor event
  log (Dots 739e160 item 4): FloorHistoryMark appends, each time the floor acts, the grid's time
  and cell width, the cells it acted on, phi / rho after marking, and every tracer in a cell it
  acted on (t1floor_events.<rank>.txt). An event at grid time t is part of the step that starts
  at t, so it is judged against the dumps with time > t: every exposed tracer must be flagged in
  each of them. The pressure ratio in the dump (floor above twice the gas's own pressure) is kept
  only as a reported candidate count, not as the verdict.
- Two runs compared field by field must both have succeeded and written the same scheduled
  samples, at least two, through their last dump; a common first cycle alone is not enough.
- The periodic flow is judged from each tracer's own displacement, unwrapped interval by
  interval (each under half the box), against the bulk velocity times the time, and every
  tracer must have crossed the seam.
- Conservation (tests 4 to 6) uses the diagnostic build's clipping record from the first judged
  dump, so the record starts at 0 there.
- Leakage is reported for a grid of phi_c values; freezing phi_c from it is a decision the
  run sheet names, not a rule coded here."""
import math

import numpy as np

from experiments.stg04_3d.inputs import streaming
from experiments.stg04_3d.t1 import judge

PHI_C_GRID = (1e-4, 3e-4, 1e-3, 3e-3, 1e-2)
# The phi_c rule (Peter, 2026-12-20 17:37 UTC: "Approve with 1%"; requests draft, Request 4,
# decision 3): test 4's crossing time, L_x / dU of the mixing_leakage fixture, and the budget.
PHI_C_T_CROSS = 1.0
PHI_C_BUDGET = 0.01
PHI_C_MASS_DRIFT = 0.01
RAISED_MARGIN = 2.0
POSITION_DECIMALS = 12


def _rec(verdict, why, **values):
    return {"verdict": None if verdict is None else bool(verdict), "why": why, **values}


def _cell_flags(dump):
    """Per leaf cell: whether it holds any tracer, and whether every tracer it holds is flagged."""
    leaf, tr = dump["leaf"], dump["tracers"]
    key = {(int(g), int(i)): n for n, (g, i) in enumerate(zip(leaf["grid"], leaf["index"]))}
    held = np.zeros(len(leaf["grid"]), bool)
    all_flagged = np.ones(len(leaf["grid"]), bool)
    any_flagged = np.zeros(len(leaf["grid"]), bool)
    for g, c, f in zip(tr["grid"], tr["cell"], tr["flag"]):
        n = key.get((int(g), int(c)))
        if n is None:
            continue
        held[n] = True
        all_flagged[n] &= bool(f)
        any_flagged[n] |= bool(f)
    return held, all_flagged, any_flagged


def floor_pressure(rho, dx, gamma, G, K, a=1.0):
    """Enzo's floor, C (gamma - 1) rho^2 with C from Grid_SetMinimumSupport.C:48-51."""
    C = G / (4 * math.pi) / (math.pi * gamma * (gamma - 1)) / a * K * dx ** 2
    return C * (gamma - 1) * np.asarray(rho) ** 2


def _scan_floor_events(run_dir, ranks, on_event):
    """The checks of `read_floor_events`, rank by rank and line by line, handing each finished
    event (its tracers as one sorted int64 array) to `on_event` and keeping none: the rescaled
    collapse's log holds 125,788 events and about 50 million TRACER lines (source notes §41,
    §42). Returns each rank's last CHECK time and its CHECK sequence."""
    import os
    last_checks, sequences = [], []
    for r in range(ranks):
        path = os.path.join(run_dir, f"t1floor_events.{r:04d}.txt")
        if not os.path.exists(path):
            raise ValueError(f"rank {r} wrote no floor event log")
        n_ev = n_tr = 0
        cur, owed, checks, ids = None, 0, [], []
        t_lo = t_hi = None                # this interval's earliest and latest event times
        with open(path) as f:
            for ln in f:
                parts = ln.split()
                if not parts:
                    continue
                kind = parts[0]
                if owed and kind != "TRACER":
                    raise ValueError(f"{path}: an EVENT's tracer list is truncated")
                if kind == "EVENT" and len(parts) == 9 and math.isfinite(float(parts[1])):
                    cur = {"time": float(parts[1]), "dx": float(parts[2]), "n_all": int(parts[3]),
                           "n_active": int(parts[4]), "mass_active": float(parts[5]),
                           "phi_min": float(parts[6]), "n_nonfinite": int(parts[7]),
                           "tracers": _NO_IDS, "rank": r}
                    owed = int(parts[8])
                    ids = []
                    if not (0 <= cur["n_active"] <= cur["n_all"]
                            and 0 <= cur["n_nonfinite"] <= cur["n_all"]
                            and cur["n_all"] > 0 and owed >= 0 and math.isfinite(cur["dx"])
                            and cur["dx"] > 0):
                        raise ValueError(f"{path}: an EVENT with impossible counts: {' '.join(parts)}")
                    n_ev += 1
                    t_lo = cur["time"] if t_lo is None else min(t_lo, cur["time"])
                    t_hi = cur["time"] if t_hi is None else max(t_hi, cur["time"])
                    if owed == 0:
                        on_event(cur)
                elif kind == "TRACER" and len(parts) == 3 and cur is not None and owed > 0 \
                        and float(parts[1]) == cur["time"]:
                    ids.append(int(parts[2]))
                    owed -= 1
                    n_tr += 1
                    if owed == 0:
                        arr = np.asarray(ids, np.int64)
                        u = np.unique(arr)
                        if len(u) != len(arr):
                            raise ValueError(f"{path}: an EVENT at {cur['time']!r} lists a tracer "
                                             f"more than once")
                        cur["tracers"] = u
                        ids = []
                        on_event(cur)
                elif kind == "CHECK" and len(parts) == 5:
                    if (int(parts[3]), int(parts[4])) != (n_ev, n_tr):
                        raise ValueError(f"{path}: CHECK at {parts[1]} counts {parts[3]} events and "
                                         f"{parts[4]} tracers, the log holds {n_ev} and {n_tr}")
                    c, tm = int(parts[2]), float(parts[1])
                    if not math.isfinite(tm):
                        raise ValueError(f"{path}: CHECK at cycle {c} has time {parts[1]}")
                    # each event lies in its own interval: not after this CHECK, not before the
                    # one before it (equal times allowed; Dots' 05:41 UTC review, item 7)
                    # 1e-13 relative: logs before §42 print EVENT times with 14 digits
                    eps = 1e-13 * max(1.0, abs(tm))
                    if t_hi is not None and t_hi > tm + eps:
                        raise ValueError(f"{path}: an EVENT at {t_hi!r} comes before the CHECK at {tm!r}")
                    if t_lo is not None and checks and t_lo < checks[-1][1] - eps:
                        raise ValueError(f"{path}: an EVENT at {t_lo!r} comes after the CHECK at "
                                         f"{checks[-1][1]!r}")
                    t_lo = t_hi = None
                    if checks and checks[-1][0] == c:
                        if (n_ev, n_tr) != (0, 0):
                            raise ValueError(f"{path}: a second CHECK at cycle {c} counts lines")
                        if tm != checks[-1][1]:
                            raise ValueError(f"{path}: two CHECKs at cycle {c} with times "
                                             f"{checks[-1][1]} and {tm}")
                    else:
                        checks.append((c, tm))
                    n_ev = n_tr = 0
                else:
                    raise ValueError(f"{path}: malformed event line {' '.join(parts)!r}")
        if owed:
            raise ValueError(f"{path}: the last EVENT's tracer list is truncated")
        if not checks:
            raise ValueError(f"{path}: no CHECK line")
        if n_ev or n_tr:
            raise ValueError(f"{path}: {n_ev} events after the last CHECK (an unclosed tail)")
        last_checks.append(checks[-1][1])
        sequences.append((r, checks))
    return last_checks, sequences


def _match_checks(sequences, dumps, time_rtol):
    want = [(int(d["cycle"]), float(d["time"])) for d in dumps]
    if any(not math.isfinite(tm) for _, tm in want):
        raise ValueError("a judged sample has a non-finite time")
    if not want:
        raise ValueError("no judged samples to match the event logs against")
    for r, checks in sequences:
        if [c for c, _ in checks] != [c for c, _ in want] or any(
                abs(a - b) > time_rtol * max(1.0, abs(b))
                for (_, a), (_, b) in zip(checks, want)):
            raise ValueError(f"rank {r}'s CHECKs at cycles {[c for c, _ in checks]} do not "
                             f"match the samples at {[c for c, _ in want]}")
    return want[-1][1]


def read_floor_events(run_dir, ranks, dumps=None, time_rtol=1e-9):
    """The diagnostic build's floor event log over all ranks: a list of events, each {"time",
    "dx", "n_all", "n_active", "mass_active", "phi_min" (the least finite phi / rho),
    "n_nonfinite" (acted cells whose phi / rho is not finite), "tracers": set of IDs, "rank"}, in time
    order, and the last CHECK time common to every rank. Every rank 0 .. ranks-1 must have a
    file with at least one CHECK line (written at each dump, events or none); the EVENT and
    TRACER lines between two CHECKs must number what the later CHECK says; each EVENT must be
    followed by exactly the TRACER lines it declares, at its own time; a malformed, missing or
    truncated log raises (Dots 739e160 second review, item 2). Events after a rank's last CHECK
    (an unclosed tail) raise. With `dumps`, the judged samples, every rank's CHECK sequence,
    empty ranks included, must match those samples' cycles and times one for one through the
    last (a second CHECK on one cycle, from a coincident dump, must count nothing and is merged),
    and the time returned is the last sample's (Dots ebd2125 third review, item 3)."""
    events = []
    last_checks, sequences = _scan_floor_events(run_dir, ranks, events.append)
    if dumps is not None:
        until = _match_checks(sequences, dumps, time_rtol)
        return sorted(events, key=lambda e: e["time"]), until
    return sorted(events, key=lambda e: e["time"]), min(last_checks)


def _valid_event(e):
    """The floor's own action, apart from its marking: it acted (the patch's Acted, floored
    pressure above the unfloored) on active cells with finite, positive mass."""
    return e["n_active"] > 0 and e["mass_active"] > 0 and math.isfinite(e["mass_active"])


def _zero_active(e):
    """An event none of whose acted cells is an active cell that no subgrid covers (the
    diagnostic build counts n_active on those): ghost zones or covered cells, which the next
    boundary exchange or projection overwrites. A third of the rescaled collapse's finest-level
    events are of this kind (source notes §41). Its marking is still checked (Dots' 20:32 UTC
    review item 6)."""
    return e.get("n_active", 1) == 0 and e.get("mass_active", 1) == 0


def valid_events(events):
    """The floor's own action over a series: at least one event on active uncovered cells,
    each event either valid (such cells, finite positive mass) or with none of them and no
    mass on them."""
    return (any(_valid_event(e) for e in events)
            and all(_valid_event(e) or _zero_active(e) for e in events))


def _marked(e):
    """The patch marked every acted cell: no non-finite phi / rho, and the least finite one is
    1 to round-off."""
    return e.get("n_nonfinite", 0) == 0 and math.isfinite(e["phi_min"]) and e["phi_min"] >= 1 - 1e-12


_NO_IDS = np.zeros(0, np.int64)


def _ids(x):
    """An event's tracer IDs as a sorted int64 array, from the reader's array or a set."""
    if isinstance(x, np.ndarray):
        return x
    return np.asarray(sorted(x), np.int64)


def exposed_ids(events):
    """Every tracer any of the events reached, as a sorted int64 array."""
    arrs = [_ids(e["tracers"]) for e in events]
    arrs = [a for a in arrs if len(a)]
    return np.unique(np.concatenate(arrs)) if arrs else _NO_IDS


def _flagged_ids(d):
    tr = d["tracers"]
    return set(np.asarray(tr["id"])[np.asarray(tr["flag"], bool)].tolist())


def exposed_flagged_after(events, dumps, checked_until=None):
    """Every event that reached tracers has a dump after its step began, and each of its tracers
    is flagged in every such dump. An event after the last dump (or after the logs' last common
    CHECK) has no later evidence and fails. Returns (ok, details).

    The same test as event by event, done by intervals: the events whose first later dump is the
    k-th reached the union of their tracers, and every dump from the k-th on must flag that union
    (the rescaled collapse logs 125,000 events and 50 million tracer entries). On a miss, the
    events are gone through one by one for the report."""
    later_dumps = [d for d in dumps if checked_until is None or d["time"] <= checked_until]
    times = np.asarray([d["time"] for d in later_dumps], float)
    flagged = []
    for d in later_dumps:
        tr = d["tracers"]
        flagged.append(np.unique(np.asarray(tr["id"], np.int64)[np.asarray(tr["flag"], bool)]))
    groups = [[] for _ in later_dumps]
    uncovered, checked = [], 0
    for e in events:
        ids = _ids(e["tracers"])
        if not len(ids):
            continue
        k = int(np.searchsorted(times, e["time"], side="right"))   # first dump after the event
        if k == len(later_dumps):
            uncovered.append(e["time"])
            continue
        checked += len(later_dumps) - k
        groups[k].append(ids)
    need, missed = _NO_IDS, False
    for j, g in enumerate(groups):
        if g:
            need = np.union1d(need, np.unique(np.concatenate(g)))
        if len(need) and not np.all(np.isin(need, flagged[j], assume_unique=True)):
            missed = True
            break
    misses = []
    if missed:
        for e in events:
            ids = _ids(e["tracers"])
            if not len(ids):
                continue
            for j, d in enumerate(later_dumps):
                if d["time"] > e["time"]:
                    lost = np.setdiff1d(ids, flagged[j], assume_unique=True)
                    if len(lost):
                        misses.append({"event_time": e["time"], "dump_cycle": d["cycle"],
                                       "unflagged": lost[:20].tolist()})
            if len(misses) >= 10:
                break
    return not misses and not uncovered, {"checks": checked, "misses": misses[:10],
                                          "events_without_a_later_dump": uncovered[:10]}


def floor_event_summary(run_dir, ranks, dumps, finest_dx, time_rtol=1e-9, examples=10):
    """Floor test 1's evidence from the event log in one streaming pass, keeping no event: the
    same structural checks as `read_floor_events` (every rank, every CHECK against the judged
    samples), then for the finest-level events their counts, validity and marking, their first
    distinct times on active cells, and for each tracer the earliest event that reached it. A
    tracer reached at its earliest event must be flagged in every later judged dump, which is
    the event-by-event condition (a later exposure asks for a subset of those dumps); an
    exposure after the last dump has no later evidence (Dots' 20:32 UTC review item 5)."""
    times = np.asarray([float(d["time"]) for d in dumps], float)
    if len(times) == 0 or not np.all(np.isfinite(times)) or np.any(np.diff(times) <= 0):
        raise ValueError("the judged samples must be finite and strictly advancing in time")
    S = {"events_all": 0, "events": 0, "zero_active": 0, "valid_active": 0, "invalid": 0,
         "unmarked": 0, "invalid_examples": [], "unmarked_examples": [], "checks": 0,
         "uncovered": 0, "uncovered_examples": [], "max_traced_time": None}
    first = {}
    active_times = set()

    def on_event(e):
        S["events_all"] += 1
        if not (finest_dx is None or math.isclose(e["dx"], finest_dx, rel_tol=1e-6)):
            return
        S["events"] += 1
        if _valid_event(e):
            S["valid_active"] += 1
            active_times.add(e["time"])
        elif _zero_active(e):
            S["zero_active"] += 1
        else:
            S["invalid"] += 1
            if len(S["invalid_examples"]) < examples:
                S["invalid_examples"].append({k: e[k] for k in ("time", "rank", "n_active", "mass_active")})
        if not _marked(e):
            S["unmarked"] += 1
            if len(S["unmarked_examples"]) < examples:
                S["unmarked_examples"].append({k: e[k] for k in ("time", "rank", "phi_min", "n_nonfinite")})
        ids = e["tracers"]
        if len(ids):
            k = int(np.searchsorted(times, e["time"], side="right"))
            S["checks"] += (len(times) - k) * 1
            if k == len(times):
                S["uncovered"] += 1
                if len(S["uncovered_examples"]) < examples:
                    S["uncovered_examples"].append(e["time"])
            t = e["time"]
            S["max_traced_time"] = t if S["max_traced_time"] is None else max(S["max_traced_time"], t)
            for i in ids.tolist():
                if t < first.get(i, math.inf):
                    first[i] = t

    _, sequences = _scan_floor_events(run_dir, ranks, on_event)
    S["checked_until"] = _match_checks(sequences, dumps, time_rtol)
    S["first_exposure"] = (np.fromiter(first.keys(), np.int64, len(first)),
                           np.fromiter(first.values(), float, len(first)))
    S["active_times"] = sorted(active_times)[:20]
    return S


def _flagged_by_first_exposure(S, dumps, examples=10):
    ids, t_first = S["first_exposure"]
    misses = []
    for d in dumps:
        need = ids[t_first < float(d["time"])]
        if not len(need):
            continue
        tr = d["tracers"]
        fl = np.unique(np.asarray(tr["id"], np.int64)[np.asarray(tr["flag"], bool)])
        lost = need[~np.isin(need, fl)]
        if len(lost) and len(misses) < examples:
            misses.append({"dump_cycle": d["cycle"], "unflagged": np.sort(lost)[:20].tolist(),
                           "n_unflagged": int(len(lost))})
    return misses


def floor_acts_from_summary(dumps, gamma, G, K, max_level, S):
    """Floor test 1 from `floor_event_summary`: the same verdicts and records as `floor_acts`
    with the events."""
    candidates = floor_candidates(dumps, gamma, G, K, max_level)
    if not S["events"]:
        return _rec(False, "the floor never acted on the finest level", events=S["events_all"],
                    candidates=candidates,
                    floor_physics=_rec(False, "the floor never acted on the finest level"),
                    marking=_rec(None, "nothing to mark"))
    valid = S["valid_active"] > 0 and S["invalid"] == 0
    phi_ok = S["unmarked"] == 0
    n_exposed = len(S["first_exposure"][0])
    misses = _flagged_by_first_exposure(S, dumps) if n_exposed else []
    flag_ok = not misses and not S["uncovered"]
    detail = {"checks": S["checks"], "misses": misses,
              "events_without_a_later_dump": S["uncovered_examples"]}
    ok = valid and phi_ok and bool(n_exposed) and flag_ok and detail["checks"] > 0
    why = ("phi = rho wherever the floor acted, and every tracer it reached flagged afterwards"
           if ok else "an event lacks active cells, mass or a finite ratio" if not valid else
           "no tracer was reached" if not n_exposed else
           "phi was not set where the floor acted" if not phi_ok else
           "an exposure has no later dump" if detail["events_without_a_later_dump"] else
           "no dump after an event" if not detail["checks"] else "a reached tracer was not flagged")
    times = S["active_times"] or [None]
    physics = _rec(valid, "the floor acted on valid finest-level cells" if valid else
                   "an event lacks active cells, mass or a finite ratio")
    mark_ok = phi_ok and bool(n_exposed) and flag_ok and detail["checks"] > 0
    marking = _rec(mark_ok if valid else None, why if valid else "the floor's action is invalid")
    return _rec(ok, why, events=S["events"], zero_active_events=S["zero_active"],
                exposed_tracers=n_exposed, first_time=times[0], event_times=times, **detail,
                invalid_examples=S["invalid_examples"], unmarked_examples=S["unmarked_examples"],
                candidates=candidates, floor_physics=physics, marking=marking)


def floor_acts(dumps, gamma, G, K, max_level, events=None, finest_dx=None, checked_until=None):
    """Floor test 1 from the event log: the floor acted on the finest level on active cells
    with positive mass, set phi = rho in every cell it acted on, reached tracers, and every
    exposure is followed by a dump in which each of its tracers is flagged. Without the log
    the test is unverified."""
    candidates = floor_candidates(dumps, gamma, G, K, max_level)
    if events is None:
        return _rec(None, "unverified: no floor event log", candidates=candidates,
                    floor_physics=_rec(None, "unverified: no floor event log"),
                    marking=_rec(None, "unverified: no floor event log"))
    fine = [e for e in events if finest_dx is None or math.isclose(e["dx"], finest_dx, rel_tol=1e-6)]
    if not fine:
        return _rec(False, "the floor never acted on the finest level", events=len(events),
                    candidates=candidates,
                    floor_physics=_rec(False, "the floor never acted on the finest level"),
                    marking=_rec(None, "nothing to mark"))
    valid = valid_events(fine)
    zero_active = sum(1 for e in fine if _zero_active(e))
    phi_ok = all(_marked(e) for e in fine)
    exposed = exposed_ids(fine)
    flag_ok, detail = exposed_flagged_after(fine, dumps, checked_until)
    ok = valid and phi_ok and bool(len(exposed)) and flag_ok and detail["checks"] > 0
    why = ("phi = rho wherever the floor acted, and every tracer it reached flagged afterwards"
           if ok else "an event lacks active cells, mass or a finite ratio" if not valid else
           "no tracer was reached" if not len(exposed) else
           "phi was not set where the floor acted" if not phi_ok else
           "an exposure has no later dump" if detail["events_without_a_later_dump"] else
           "no dump after an event" if not detail["checks"] else "a reached tracer was not flagged")
    # the first times the floor acted on active finest-level cells (zero-active events excluded):
    # stage B's pulse window starts at the first of them
    times = sorted({e["time"] for e in fine if _valid_event(e)})[:20] or [None]
    # the floor's own action (it raised the pressure on active finest-level cells with positive
    # mass and a finite ratio) apart from the patch's marking of it (phi and the tracer flags)
    physics = _rec(valid, "the floor acted on valid finest-level cells" if valid else
                   "an event lacks active cells, mass or a finite ratio")
    mark_ok = phi_ok and bool(len(exposed)) and flag_ok and detail["checks"] > 0
    marking = _rec(mark_ok if valid else None, why if valid else "the floor's action is invalid")
    return _rec(ok, why, events=len(fine), zero_active_events=zero_active,
                exposed_tracers=len(exposed), first_time=times[0],
                event_times=times, **detail, candidates=candidates, floor_physics=physics,
                marking=marking)


def floor_candidates(dumps, gamma, G, K, max_level):
    """Reported only: finest-level cells where the floor pressure in the dump is above twice the
    gas's own (a candidate selector, not where the earlier update acted)."""
    per, any_traced = [], False
    for d in dumps:
        leaf = d["leaf"]
        fine = leaf["level"] == max_level
        if not fine.any():
            continue
        dx = np.cbrt(leaf["volume"][fine])
        p_floor = floor_pressure(leaf["Density"][fine], dx, gamma, G, K)
        p_own = (gamma - 1) * leaf["Density"][fine] * leaf["GasEnergy"][fine]
        held, all_flagged, _ = _cell_flags(d)
        ok, n = judge.floor_acts(p_floor, RAISED_MARGIN * p_own, leaf["phi"][fine],
                                 all_flagged[fine])
        raised = p_floor > RAISED_MARGIN * p_own
        traced = int(np.sum(raised & held[fine]))
        any_traced |= traced > 0
        if n:
            per.append({"cycle": d["cycle"], "time": d["time"], "raised": n,
                        "raised_with_tracers": traced, "passed": bool(ok)})
    return per


def no_floor_control(dumps):
    worst, any_flag = 0.0, False
    for d in dumps:
        ok, m = judge.no_floor_control(d["leaf"]["phi"], d["tracers"]["flag"])
        worst = max(worst, m)
        any_flag |= bool(np.any(d["tracers"]["flag"]))
        if not ok:
            return _rec(False, "phi or a flag set with the floor off", cycle=d["cycle"],
                        max_phi=m, any_flag=any_flag)
    return _rec(True, "phi stayed 0 and no tracer was flagged", max_phi=worst, dumps=len(dumps))


def _same_hierarchy(a, b):
    ka = [(g["id"], g["level"], tuple(g["left"]), tuple(g["right"])) for g in a["grids"]]
    kb = [(g["id"], g["level"], tuple(g["left"]), tuple(g["right"])) for g in b["grids"]]
    return ka == kb


MIN_SAMPLES = 2


def _pair(da, db):
    by = {d["cycle"]: d for d in db}
    return [(a, by[a["cycle"]]) for a in da if a["cycle"] in by]


def advancing(dumps):
    """Distinct cycles and times, both strictly increasing."""
    c = [d["cycle"] for d in dumps]
    tt = [d["time"] for d in dumps]
    return all(b > a for a, b in zip(c, c[1:])) and all(b > a for a, b in zip(tt, tt[1:]))


def reaches(dumps, end_time=None, end_cycle=None, end_redshift=None, rtol=1e-9):
    """The last dump is at the run's intended end (any one of time, cycle or redshift given)."""
    if not dumps:
        return False
    last = dumps[-1]
    hits = []
    if end_time is not None:
        hits.append(last["time"] >= end_time * (1 - rtol))
    if end_cycle is not None:
        hits.append(last["cycle"] >= end_cycle)
    if end_redshift is not None:
        hits.append(last["redshift"] <= end_redshift * (1 + rtol) + rtol)
    if not hits:
        raise ValueError("no intended end given")
    return bool(any(hits))


def matched_samples(dumps_a, dumps_b, ok_a=True, ok_b=True, min_samples=MIN_SAMPLES,
                    end=None, time_rtol=1e-12):
    """(pairs, None) when both runs succeeded and wrote the same scheduled samples, at least
    `min_samples`, distinct and advancing, at matched times, through their intended end (`end`,
    keywords for `reaches`); otherwise (None, why)."""
    if not (ok_a and ok_b):
        return None, "a run did not finish successfully"
    ca, cb = [d["cycle"] for d in dumps_a], [d["cycle"] for d in dumps_b]
    if ca != cb:
        return None, f"the runs wrote different samples ({ca[:8]} against {cb[:8]})"
    if len(ca) < min_samples:
        return None, f"only {len(ca)} common samples, {min_samples} needed"
    if not (advancing(dumps_a) and advancing(dumps_b)):
        return None, "samples repeat or do not advance"
    for a, b in zip(dumps_a, dumps_b):
        if abs(a["time"] - b["time"]) > time_rtol * max(1.0, abs(a["time"])):
            return None, f"cycle {a['cycle']} is at different times"
    if end is not None and not (reaches(dumps_a, **end) and reaches(dumps_b, **end)):
        return None, "a run stopped before its intended end"
    return _pair(dumps_a, dumps_b), None


def compare_fields(dumps_a, dumps_b, names, rtol=1e-12, tracers=False, ok_a=True, ok_b=True,
                   end=None):
    """Both runs succeeded and wrote the same scheduled samples (at least two) through their
    last dump; at each, the same hierarchy and the named fields identical to rtol; with tracers,
    the same flagged IDs and positions too."""
    pairs, why = matched_samples(dumps_a, dumps_b, ok_a, ok_b, end=end)
    if pairs is None:
        return _rec(False, why)
    worst = 0.0
    for a, b in pairs:
        if not _same_hierarchy(a, b):
            return _rec(False, "the hierarchies differ", cycle=a["cycle"])
        for side in (a, b):
            for g in side["grids"]:
                gone = [n for n in names if n not in g["fields"]]
                if gone:                      # never a default: a required field is absent
                    return _rec(False, f"a required field is missing: {gone}", cycle=side["cycle"])
        fa = {n: np.concatenate([g["fields"][n].ravel() for g in a["grids"]]) for n in names}
        fb = {n: np.concatenate([g["fields"][n].ravel() for g in b["grids"]]) for n in names}
        ok, w = judge.unchanged_hydro(fa, fb, rtol)
        worst = max(worst, w)
        if not ok:
            return _rec(False, "a field differs beyond round-off", cycle=a["cycle"], worst=w)
        if tracers:
            ta, tb = a["tracers"], b["tracers"]
            if not (np.array_equal(ta["id"], tb["id"]) and np.array_equal(ta["flag"], tb["flag"])
                    and np.array_equal(ta["pos"], tb["pos"])):
                return _rec(False, "tracers differ", cycle=a["cycle"])
    return _rec(True, "identical to round-off at every common cycle", worst=worst,
                cycles=[a["cycle"] for a, _ in pairs])


def _phi_mass(d):
    return float(np.sum(d["leaf"]["Floor_Colour"] * d["leaf"]["volume"]))


def conservation(dumps):
    """Shared-face conservation over the run, with the diagnostic clipping record."""
    series = [_phi_mass(d) for d in dumps]
    if any("t1diag" not in d for d in dumps):
        clip = None
    else:
        c = np.array([d["t1diag"]["T1ClipEuler"] + d["t1diag"]["T1ClipFluxCorrection"]
                      for d in dumps])
        clip = c - c[0]
        fl = np.array([d["t1diag"].get("T1FlushRemoved", 0.0) for d in dumps])
        flush = fl - fl[0]
    ok, detail = judge.shared_face_conservation(series, clip, [d["leaf"]["phi"] for d in dumps],
                                                flushed_removed=None if clip is None else flush)
    raw_ok, raw = judge.phi_mass_conserved(series)
    s0 = series[0]
    raw_series = [float(s / s0 - 1) for s in series]
    adjusted = None if clip is None else [float((s - c + f) / s0 - 1)
                                          for s, c, f in zip(series, clip, flush)]
    return _rec(ok, "leaf rho phi dV kept once clipping is taken out" if ok else
                ("unverified: no clipping record" if ok is None else "phi mass drifted or clipped"),
                detail=detail,
                raw={"conserved": bool(raw_ok), "worst": raw, "series": raw_series},
                clip_adjusted={"residual_series": adjusted,
                               "worst": None if adjusted is None else float(np.max(np.abs(adjusted))),
                               "clip_added": None if clip is None else [float(c / s0) for c in clip],
                               "flush_removed": None if clip is None else [float(f / s0) for f in flush]},
                face_state_clip=[d.get("t1diag", {}).get("T1ClipFaceStates") for d in dumps])


def sticky(dumps):
    """Flags kept: every tracer flagged at one dump is flagged at every later dump."""
    prev = set()
    for d in dumps:
        now = set(d["tracers"]["id"][d["tracers"]["flag"]].tolist())
        if not prev <= now:
            return _rec(False, "a flag was lost", cycle=d["cycle"], lost=sorted(prev - now)[:20])
        prev = now
    return _rec(bool(prev), "flags kept" if prev else "no tracer was ever flagged", final=len(prev))


def leakage(dumps, crossing_time=1.0):
    d = dumps[-1]
    leaf = d["leaf"]
    unflagged_origin = leaf["mass"] * np.clip(1 - leaf["phi"], 0, 1)
    crossings = d["time"] / crossing_time
    if crossings <= 0:
        raise ValueError("leakage needs time past the start")
    vals = {f"{c:g}": judge.leakage(leaf["phi"], unflagged_origin, np.ones_like(leaf["phi"], bool),
                                    c, crossings) for c in PHI_C_GRID}
    total = float(np.sum(leaf["mass"] * leaf["phi"]))
    return _rec(None, "reported for the phi_c decision", per_crossing=vals,
                flagged_mass=total, crossings=crossings)


def derefined(dumps):
    """Evidence that refined gas was derefined: some root-grid cell covered by a finer leaf at
    one dump holds only level-0 leaves at the next."""
    def refined(d):
        lv = d["leaf"]
        root = [g for g in d["grids"] if g["level"] == 0]
        dx0 = root[0]["dx"]
        ijk = np.floor(np.stack([lv["x"], lv["y"], lv["z"]], 1) / dx0).astype(int)
        return set(map(tuple, ijk[lv["level"] > 0].tolist()))
    for a, b in zip(dumps, dumps[1:]):
        gone = refined(a) - refined(b)
        if gone:
            return _rec(True, "refined cells derefined", cycle=b["cycle"], root_cells=len(gone))
    return _rec(False, "no derefinement seen")


def _keyed_phi(d):
    lv = d["leaf"]
    keys = list(zip(lv["level"].tolist(), *(np.round(lv[a], POSITION_DECIMALS).tolist()
                                            for a in "xyz")))
    order = sorted(range(len(keys)), key=keys.__getitem__)
    return [keys[i] for i in order], lv["phi"][order]


def same_phi_and_flags(a, b):
    ka, pa = _keyed_phi(a)
    kb, pb = _keyed_phi(b)
    if ka != kb:
        return _rec(False, "different leaf cells")
    fa = set(a["tracers"]["id"][a["tracers"]["flag"]].tolist())
    fb = set(b["tracers"]["id"][b["tracers"]["flag"]].tolist())
    ok, _ = judge.identical({"phi": pa, "flags": np.array(sorted(fa))},
                            {"phi": pb, "flags": np.array(sorted(fb))})
    return _rec(ok, "phi and flags identical" if ok else "phi or flags differ",
                flagged=len(fa), max_phi_diff=float(np.max(np.abs(pa - pb))) if len(pa) else 0.0)


def mpi_ranks(dumps_1, dumps_8, ok_1=True, ok_8=True, end=None):
    pairs, why = matched_samples(dumps_1, dumps_8, ok_1, ok_8, end=end)
    if pairs is None:
        return _rec(False, why)
    for a, b in pairs:
        r = same_phi_and_flags(a, b)
        if not r["verdict"]:
            r["cycle"] = a["cycle"]
            return r
    return _rec(True, "phi and flags identical on 1 and 8 ranks", cycles=[a["cycle"] for a, _ in pairs])


def restarted(unbroken_final, restarted_final, positions=False):
    if abs(unbroken_final["time"] - restarted_final["time"]) > 1e-12 * max(1.0, unbroken_final["time"]):
        return _rec(False, "the two runs end at different times")
    if positions:
        ta, tb = unbroken_final["tracers"], restarted_final["tracers"]
        ok = np.array_equal(ta["id"], tb["id"]) and np.allclose(ta["pos"], tb["pos"], rtol=0,
                                                                atol=1e-12)
        return _rec(ok, "tracer IDs and positions identical" if ok else "tracers differ",
                    n=len(ta["id"]))
    return same_phi_and_flags(unbroken_final, restarted_final)


def next_output(dumps, t_end):
    later = [d for d in dumps if d["time"] >= t_end]
    if not later:
        raise ValueError("no output after the pulse")
    return min(later, key=lambda d: d["time"])


def outside_window(events, t_start, t_end):
    """Events outside [t_start, t_end): the pulse runs' floor must act only inside it."""
    return sorted(e["time"] for e in events if not (t_start <= e["time"] < t_end))


def pulse_traced(dumps, t_end, events=None, t_start=None):
    """Test 8: the tracers the floor reached during the pulse window, taken from the event log
    (tracked by ID, however their gas has since mixed), are all flagged at the next output
    after the pulse. Without the log the test is unverified."""
    d = next_output(dumps, t_end)
    if events is None:
        return _rec(None, "unverified: no floor event log", cycle=d["cycle"])
    if t_start is not None and outside_window(events, t_start, t_end):
        return _rec(False, "the floor acted outside the pulse window", cycle=d["cycle"],
                    outside=outside_window(events, t_start, t_end)[:10])
    inside = [e for e in events if (t_start is None or e["time"] >= t_start) and e["time"] < t_end]
    exposed = set(exposed_ids(inside).tolist())
    if not exposed:
        return _rec(False, "the pulse reached no tracer", cycle=d["cycle"], events=len(inside))
    tr = d["tracers"]
    present = set(np.asarray(tr["id"]).tolist())
    missing = sorted(exposed - present)
    unflagged = sorted((exposed & present) - _flagged_ids(d))
    ok, n_unflagged = judge.pulse_traced(np.array([i not in unflagged for i in sorted(exposed & present)]))
    ok = ok and not missing
    return _rec(ok, "every tracer the pulse reached is flagged at the next output" if ok else
                "a tracer the pulse reached is missing or unflagged", cycle=d["cycle"],
                tracers=len(exposed), unflagged=unflagged[:20], missing=missing[:20],
                events=len(inside))


def pulse_window_summary(run_dir, ranks, dumps, t_start, t_end, time_rtol=1e-9, examples=10):
    """A pulse leg's event log in one streaming pass, keeping no event (Dots' 05:41 UTC review,
    item 6): the structural checks of `read_floor_events` against the judged samples, the count
    and first examples of events outside [t_start, t_end), and for the events inside it their
    count, validity (`valid_events`), marking (`_marked`) and the union of tracer IDs they
    reached."""
    S = {"outside": 0, "outside_examples": [], "inside": 0, "inside_valid": 0,
         "inside_zero_active": 0, "inside_other": 0, "inside_unmarked": 0}
    chunks = []

    def on_event(e):
        if not (t_start <= e["time"] < t_end):
            S["outside"] += 1
            if len(S["outside_examples"]) < examples:
                S["outside_examples"].append(e["time"])
            return
        S["inside"] += 1
        try:
            kind = "valid" if _valid_event(e) else ("zero_active" if _zero_active(e) else "other")
            marked = _marked(e)
        except KeyError:                           # an event without its counts: not valid
            kind, marked = "other", False
        S[f"inside_{kind}"] += 1
        if not marked:
            S["inside_unmarked"] += 1
        if len(e["tracers"]):
            chunks.append(_ids(e["tracers"]))
            if len(chunks) > 64:                   # keep the union compact as it grows
                chunks[:] = [np.unique(np.concatenate(chunks))]
    _, sequences = _scan_floor_events(run_dir, ranks, on_event)
    S["checked_until"] = _match_checks(sequences, dumps, time_rtol)
    S["exposed"] = np.unique(np.concatenate(chunks)) if chunks else _NO_IDS
    S["outside_examples"].sort()
    return S


def pulse_traced_from_summary(dumps, t_end, S):
    """`pulse_traced` from `pulse_window_summary` (the same verdicts and counts)."""
    d = next_output(dumps, t_end)
    if S["outside"]:
        return _rec(False, "the floor acted outside the pulse window", cycle=d["cycle"],
                    outside=S["outside_examples"])
    exposed = set(S["exposed"].tolist())
    if not exposed:
        return _rec(False, "the pulse reached no tracer", cycle=d["cycle"], events=S["inside"])
    tr = d["tracers"]
    present = set(np.asarray(tr["id"]).tolist())
    missing = sorted(exposed - present)
    unflagged = sorted((exposed & present) - _flagged_ids(d))
    ok, n_unflagged = judge.pulse_traced(np.array([i not in unflagged for i in sorted(exposed & present)]))
    ok = ok and not missing
    return _rec(ok, "every tracer the pulse reached is flagged at the next output" if ok else
                "a tracer the pulse reached is missing or unflagged", cycle=d["cycle"],
                tracers=len(exposed), unflagged=unflagged[:20], missing=missing[:20],
                events=S["inside"])


def pulse_untraced(dumps, t_end, phi_c):
    d = next_output(dumps, t_end)
    leaf = d["leaf"]
    floored = d["t1diag"]["T1ColourMarkedMass"]
    if floored <= 0:
        return _rec(False, "the pulse floored nothing", cycle=d["cycle"])
    affected = judge.affected_mass_from_colour(leaf["colour"], leaf["mass"])
    _, _, any_flagged = _cell_flags(d)
    ok, frac = judge.missed_affected_mass(floored, affected, leaf["phi"], any_flagged, phi_c)
    rec_ok, ratio = judge.colour_recovered(affected, floored)
    return _rec(ok, "missed affected mass within 1%" if ok else "missed mass above 1% or colour not recovered",
                cycle=d["cycle"], missed_fraction=frac, colour_recovery=ratio,
                colour_recovered=bool(rec_ok), floored_mass=floored)


def pancake_positions(dumps, n_zones, z_collapse, offset=0.0, direction=0):
    """Tracer positions against the analytic Zel'dovich displacement in Enzo's own convention
    (Grid_ZeldovichPancakeInitializeGrid.C:132-160): a cell at zone coordinate x has Lagrangian
    q with x = q - A sin(k q) / k, A = (1 + z_c) / (1 + z), k = 2 pi / N, x measured in zones
    from the box centre less the offset. Each tracer's q is found from its first position."""
    k = 2 * math.pi / n_zones
    first = dumps[0]
    ids0 = first["tracers"]["id"]

    def zone(pos):
        return n_zones * np.asarray(pos)[:, direction] - 0.5 * n_zones - offset

    a0 = (1 + z_collapse) / (1 + first["redshift"])
    x0 = zone(first["tracers"]["pos"])
    q = x0.copy()
    for _ in range(100):
        f = q - a0 * np.sin(k * q) / k - x0
        q -= f / (1 - a0 * np.cos(k * q))
    worst, per = 0.0, []
    for d in dumps[1:]:
        if d["redshift"] <= z_collapse:
            continue
        if not np.array_equal(d["tracers"]["id"], ids0):
            return _rec(False, "tracer IDs changed", cycle=d["cycle"])
        a = (1 + z_collapse) / (1 + d["redshift"])
        analytic = judge.zeldovich_positions(q, a, 1.0, k)
        x = zone(d["tracers"]["pos"])
        dx = (x - analytic + 0.5 * n_zones) % n_zones - 0.5 * n_zones
        ok, w = judge.pancake(dx, np.zeros_like(dx), 1.0)
        worst = max(worst, w)
        per.append({"redshift": d["redshift"], "worst_cells": w, "passed": bool(ok)})
    if not per:
        return _rec(False, "no output before the caustic")
    return _rec(all(p["passed"] for p in per), "within 0.1 finest cells before the caustic",
                outputs=per, worst_cells=worst)


def periodic_flow(dumps, velocity=1.0, axis=0, box=1.0, rtol=1e-3):
    """Each tracer's own displacement across the seam: its position along the flow, unwrapped
    between consecutive dumps (each step under half the box), summed and compared with the
    bulk velocity times the elapsed time; every tracer must keep its ID once and cross the seam
    at least once. A stationary tracer fails, whatever its ID."""
    if len(dumps) < 2:
        return _rec(False, "fewer than two dumps")
    first = dumps[0]["tracers"]
    ids = np.asarray(first["id"])
    ok_ids, dup = judge.periodic_crossing(ids, dumps[-1]["tracers"]["id"])
    if not ok_ids or len(ids) == 0:
        return _rec(False, "tracers lost or duplicated" if len(ids) else "no tracers",
                    duplicates=dup)
    for d in dumps:
        di = np.asarray(d["tracers"]["id"])
        if len(np.unique(di)) != len(di) or set(di.tolist()) != set(ids.tolist()):
            return _rec(False, "tracer IDs not unique and complete at a sample", cycle=d["cycle"])
    total = np.zeros(len(ids))
    crossings = np.zeros(len(ids), int)
    prev = np.asarray(first["pos"])[:, axis]
    for a, b in zip(dumps, dumps[1:]):
        tb = b["tracers"]
        order = np.argsort(np.asarray(tb["id"]))
        idx = np.searchsorted(np.asarray(tb["id"])[order], ids)
        if not np.array_equal(np.asarray(tb["id"])[order][idx], ids):
            return _rec(False, "tracer IDs changed", cycle=b["cycle"])
        now = np.asarray(tb["pos"])[order][idx][:, axis]
        expected_step = velocity * (b["time"] - a["time"])
        if abs(expected_step) >= 0.5 * box:
            raise ValueError("dumps too far apart to unwrap: steps must be under half the box")
        raw = now - prev
        step = (raw + 0.5 * box) % box - 0.5 * box
        crossings += (np.abs(raw - step) > 0.5 * box).astype(int)
        total += step
        prev = now
    expected = velocity * (dumps[-1]["time"] - dumps[0]["time"])
    err = float(np.max(np.abs(total - expected)) / max(abs(expected), 1e-300))
    all_crossed = bool(np.all(crossings >= 1))
    ok = err <= rtol and all_crossed
    return _rec(ok, "every tracer moved with the flow and crossed the seam" if ok else
                ("a tracer did not move with the flow" if err > rtol else
                 "a tracer did not cross the seam"), worst_rel_error=err,
                expected_shift=expected, min_crossings=int(crossings.min()), duplicates=dup)


def clamp_counters(dumps_1, dumps_2, ok_1=True, ok_2=True, rtol=1e-12, end=None):
    """The planted two-rank clamping case (Dots 739e160 items 5, second review 5), a diagnostic
    kept apart from the nine frozen tests: on 1 and 2 ranks, the same advancing samples; at
    each, the flux-correction clamps on each side of the corrected face (left and right sites)
    and the number counted on active uncovered cells identical to round-off, the Euler clamps
    too. The independent expectation is that the counted clamps do not depend on how the root
    grid is tiled across ranks. A site that never clamps leaves the case unverified, whatever
    the agreement; Euler clipping alone is not evidence. What a pass shows is rank agreement
    only (Dots ebd2125 third review, item 6): the same wrong coverage mask on both layouts
    would also agree, so the coverage mask itself is not verified here."""
    pairs, why = matched_samples(dumps_1, dumps_2, ok_1, ok_2, end=end)
    if pairs is None:
        return _rec(False, why)
    keys = ("T1ClipEuler", "T1ClipFluxLeft", "T1ClipFluxRight", "T1ClipFluxCounted")
    worst = 0.0
    for a, b in pairs:
        if "t1diag" not in a or "t1diag" not in b:
            return _rec(None, "unverified: no clipping record", cycle=a["cycle"])
        for k in keys:
            x, y = a["t1diag"][k], b["t1diag"][k]
            worst = max(worst, abs(x - y) / max(abs(x), abs(y), 1e-300))
    last1, last2 = pairs[-1][0]["t1diag"], pairs[-1][1]["t1diag"]
    sites = {"left": last1["T1ClipFluxLeft"], "right": last1["T1ClipFluxRight"]}
    if any(v <= 0 for v in sites.values()):
        return _rec(None, "unverified: a reflux site never clamped", sites=sites, worst=worst)
    cons = {"1": conservation(dumps_1), "2": conservation(dumps_2)}
    ok = worst <= rtol
    return _rec(ok, "both reflux sites clamped, identically on 1 and 2 ranks (rank agreement "
                "only; the coverage mask is not checked independently)" if ok else
                "the counters differ by rank", worst=worst, sites=sites,
                shows="rank agreement only", coverage_mask_verified=False,
                counted=last1["T1ClipFluxCounted"],
                excluded={"1": last1["T1ClipFluxExcluded"], "2": last2["T1ClipFluxExcluded"]},
                euler=last1["T1ClipEuler"], conservation=cons)


def streaming_decay(dumps):
    if not dumps or dumps[0]["cycle"] != 0:
        return _rec(False, "the first sample is not the initial state (cycle 0)")
    offs = [float(np.sum(d["leaf"]["x-velocity"] * d["leaf"]["mass"]) / np.sum(d["leaf"]["mass"]))
            for d in dumps]
    a = [1 / (1 + d["redshift"]) for d in dumps]
    ok, w = judge.streaming_decay(offs, a)
    return _rec(ok, "offset falls as 1/a within 1%" if ok else "offset does not fall as 1/a",
                worst=w, offsets=offs, a=a)


def ic_energy(dump):
    lf = dump["leaf"]
    e_int = lf["GasEnergy"]
    ok = streaming.energy_consistent(lf["x-velocity"], lf["y-velocity"], lf["z-velocity"], e_int,
                                     lf["TotalEnergy"])
    mean_vx = float(np.mean(lf["x-velocity"]))
    return _rec(ok, "total = internal + kinetic in every cell" if ok else "energy inconsistent",
                mean_vx_code=mean_vx)


# ------------------------------------------------- step 6: the compiled tracer cases on the build

def leaf_affected(d, phi_c, level=None):
    """Per tracer of a dump: the patch's test on the cell that decides it, Floor_Colour >=
    phi_c * Density (FloorHistoryAffectedAt), on its leaf cell (collect.tracer_cells), or with
    `level` on the cell of the grid at that level holding it. Returns (affected, held, leaf
    level); held is False where no grid holds the tracer."""
    tr = d["tracers"]
    pos = np.asarray(tr["pos"], float).reshape(-1, 3)
    n = len(pos)
    aff, held, lev = np.zeros(n, bool), np.zeros(n, bool), np.full(n, -1)
    for g in sorted(d["grids"], key=lambda g: g["level"]):
        if level is not None and g["level"] != level:
            continue
        inside = np.all((pos >= g["left"]) & (pos < g["right"]), axis=1) & (g["level"] > lev)
        if not inside.any():
            continue
        shape = np.asarray(g["leaf"].shape)
        ijk = np.clip(np.floor((pos[inside] - g["left"]) / g["dx"]).astype(int), 0, shape - 1)
        flat = np.ravel_multi_index(ijk.T, tuple(shape))
        fc = np.asarray(g["fields"]["Floor_Colour"]).ravel()[flat]
        rho = np.asarray(g["fields"]["Density"]).ravel()[flat]
        w = np.nonzero(inside)[0]
        aff[w], held[w], lev[w] = fc >= phi_c * rho, True, g["level"]
    return aff, held, lev


def _judged_dumps(dumps):
    return [d for d in dumps if d["cycle"] > 0]


def tracer_leaf_static(dumps, phi_c):
    """The static case: with no flow phi / rho stays 0 or 1, so after the first cycle every
    tracer's flag equals its leaf cell's verdict, at every judged dump, with the same tracer IDs
    as the cycle-0 baseline. The case must have
    tested something: on every level some tracers flagged and some not, and some tracers whose
    covered root cell passes the test while their leaf cell does not."""
    judged = _judged_dumps(dumps)
    base = [d for d in dumps if d["cycle"] == 0]
    if not judged or not base:
        return _rec(False, "no cycle-0 baseline or no dump after it")
    ids0 = np.asarray(base[0]["tracers"]["id"])
    per = []
    for d in judged:
        if not np.array_equal(np.asarray(d["tracers"]["id"]), ids0):
            return _rec(False, "a tracer is missing or new against cycle 0", cycle=d["cycle"])
        aff, held, lev = leaf_affected(d, phi_c)
        flag = np.asarray(d["tracers"]["flag"], bool)
        if not held.all():
            return _rec(False, "a tracer lies in no grid", cycle=d["cycle"],
                        ids=d["tracers"]["id"][~held][:20].tolist())
        bad = flag != aff
        if bad.any():
            ids = d["tracers"]["id"]
            return _rec(False, "a tracer's flag differs from its leaf cell's verdict",
                        cycle=d["cycle"], wrongly_flagged=ids[bad & flag][:20].tolist(),
                        missed=ids[bad & ~flag][:20].tolist(), n_bad=int(bad.sum()))
        root, _, _ = leaf_affected(d, phi_c, level=0)
        per.append({"cycle": d["cycle"], "n": int(flag.size), "flagged": int(flag.sum()),
                    "levels": {int(L): [int((flag & (lev == L)).sum()), int((~flag & (lev == L)).sum())]
                               for L in np.unique(lev)},
                    "root_in_leaf_out": int((root & ~aff & (lev > 0)).sum()),
                    "root_out_leaf_in": int((~root & aff & (lev > 0)).sum())})
    last = per[-1]
    tested = (len(last["levels"]) >= 3 and all(a > 0 and b > 0 for a, b in last["levels"].values())
              and last["root_in_leaf_out"] > 0)
    if not tested:
        return _rec(False, "the case did not test leaf decisions on every level", samples=per)
    return _rec(True, "every tracer's flag equals its leaf cell's verdict at every judged dump",
                samples=per)


def _box(d):
    roots = [g for g in d["grids"] if g["level"] == 0]
    lo = np.min([g["left"] for g in roots], axis=0)
    hi = np.max([g["right"] for g in roots], axis=0)
    return lo, hi - lo


def _owner(d):
    """Per tracer of a dump: the grid whose own particle records store it, that grid's level,
    the rank that wrote it, and whether it is the leaf grid its position falls in
    (collect.stored_owners against collect.tracer_cells)."""
    by_id = {g["id"]: g for g in d["grids"]}
    tr = d["tracers"]
    gids = np.asarray(tr["stored_grid"])
    lev = np.array([by_id[i]["level"] if i in by_id else -1 for i in gids.tolist()])
    task = np.asarray(tr["stored_task"])
    return gids, lev, task, gids == np.asarray(tr["grid"])


def tracer_leaf_moving(by_ranks, phi_c, oks=None, end=None, velocity=1.0, plane=0.5, rtol=1e-12):
    """The moving case on several rank counts. On each: the cycle-0 baseline and at least two
    later dumps; the same tracer IDs in every dump as at cycle 0; no tracer in a passing leaf
    cell unflagged at any judged dump; flags kept; some tracers flagged after the first judged
    dump. Motion is measured, not predicted: each ID's position, unwrapped across the periodic
    box between adjacent dumps, must have moved, and some flagged tracers must have crossed the
    plane x = 0.5 (mod the box) between adjacent dumps while the grid that stores them changed,
    with its level, and, on more than one rank, the rank that wrote it; such a witness must be
    stored on the leaf grid its position falls in before and after. How many tracers are stored
    off their leaf grid is reported. Across rank counts: the same sample cycles
    and times, and the same flags by ID."""
    oks = oks or {r: True for r in by_ranks}
    out = {}
    for r, dumps in sorted(by_ranks.items()):
        if not oks.get(r, False):
            return _rec(False, f"the run on {r} ranks did not finish successfully")
        if end is not None and not reaches(dumps, **end):
            return _rec(False, f"the run on {r} ranks stopped before its end")
        base = [d for d in dumps if d["cycle"] == 0]
        judged = _judged_dumps(dumps)
        if not base or len(judged) < 2:
            return _rec(False, f"the run on {r} ranks lacks its cycle-0 baseline or two later dumps")
        ids0 = np.asarray(base[0]["tracers"]["id"])
        seq = [base[0]] + judged
        for d in judged:
            if not np.array_equal(np.asarray(d["tracers"]["id"]), ids0):
                return _rec(False, "a tracer is missing or new against cycle 0", ranks=r,
                            cycle=d["cycle"])
            aff, held, _ = leaf_affected(d, phi_c)
            flag = np.asarray(d["tracers"]["flag"], bool)
            if not held.all():
                return _rec(False, "a tracer lies in no grid", ranks=r, cycle=d["cycle"])
            if (aff & ~flag).any():
                return _rec(False, "a tracer in a cell that passes the test is not flagged",
                            ranks=r, cycle=d["cycle"],
                            missed=d["tracers"]["id"][aff & ~flag][:20].tolist())
        s = sticky(judged)
        if not s["verdict"]:
            return dict(s, ranks=r)
        lo, L = _box(base[0])
        x = np.asarray(base[0]["tracers"]["pos"], float).copy()
        moved = np.zeros(len(ids0))
        crossed = moved_leaf = moved_rank = off_leaf = 0
        for a, b in zip(seq, seq[1:]):
            step = np.asarray(b["tracers"]["pos"], float) - np.asarray(a["tracers"]["pos"], float)
            step -= L * np.round(step / L)
            x_new = x + step
            moved += np.abs(step).sum(axis=1)
            cross = np.floor((x[:, 0] - plane) / L[0]) != np.floor((x_new[:, 0] - plane) / L[0])
            ga, la, ta, ca = _owner(a)
            gb, lb, tb, cb = _owner(b)
            fl = np.asarray(b["tracers"]["flag"], bool)
            # a witness is stored on its leaf grid before and after, and that grid changed
            sel = cross & fl & ca & cb & (ga != gb) & (la != lb) & (ga >= 0)
            off_leaf = max(off_leaf, int((~cb).sum()))
            crossed += int((cross & fl).sum())
            moved_leaf += int(sel.sum())
            moved_rank += int((sel & (ta != tb) & (ta >= 0) & (tb >= 0)).sum())
            x = x_new
        first, last = judged[0]["tracers"], judged[-1]["tracers"]
        new = int((np.asarray(last["flag"]) & ~np.asarray(first["flag"])).sum())
        span = judged[-1]["time"] - base[0]["time"]
        out[r] = {"flagged": int(np.asarray(last["flag"]).sum()), "new_after_first": new,
                  "crossed_plane": crossed, "crossed_with_new_leaf": moved_leaf,
                  "crossed_with_new_rank": moved_rank, "stationary": int((moved == 0).sum()),
                  "stored_off_leaf_max": off_leaf,
                  "mean_path": float(moved.mean()), "expected_path": velocity * span}
        if out[r]["stationary"]:
            return _rec(False, "some tracers did not move", ranks=r, values=out[r])
        if new == 0 or moved_leaf == 0 or (r > 1 and moved_rank == 0):
            return _rec(False, "the case did not move flagged tracers across leaf grids"
                        + (" and ranks" if r > 1 else "") + " or flag any after the first "
                        "judged dump", ranks=r, values=out[r])
    rs = sorted(by_ranks)
    ref = [d for d in by_ranks[rs[0]] if d["cycle"] >= 0]
    for r in rs[1:]:
        other = by_ranks[r]
        if [d["cycle"] for d in other] != [d["cycle"] for d in ref]:
            return _rec(False, f"{r} ranks wrote other samples than {rs[0]}")
        for a, b in zip(ref, other):
            if abs(a["time"] - b["time"]) > rtol * max(1.0, abs(a["time"])):
                return _rec(False, f"cycle {a['cycle']} is at different times on {rs[0]} and {r} ranks")
            if not (np.array_equal(a["tracers"]["id"], b["tracers"]["id"])
                    and np.array_equal(a["tracers"]["flag"], b["tracers"]["flag"])):
                return _rec(False, f"flags differ between {rs[0]} and {r} ranks",
                            cycle=a["cycle"])
    return _rec(True, "no tracer missed, flags kept, tracers measured crossing leaf grids and "
                "ranks, and the same flags on every rank count", per_ranks=out)


# ------------------------------------------------------- step 7: the dump model against the build

def dump_model(trace, logged, stop_cpu, targets=(), case="stop", print_rtol=1e-5):
    """Replays driver/enzo_output.dumps_written on the run's own cycles and compares it with
    what Enzo did, event by event. `trace` is collect.enzo_cycles (each cycle bound to its
    top-of-cycle line, with Enzo's own witness of a CPU-time dump); `logged` is [(name, cycle,
    redshift)] from OutputLog with each dump's own redshift; `targets` the configured output
    redshifts by RD number. The redshift dumps are the replay's input: every configured target
    the run passed must have exactly one RD, on the first cycle past it, and no other RD may
    exist. The replay must then predict, with multiplicity and kind, every data dump after cycle
    0: a CPU-time dump exactly where Enzo printed one and logged one DD, a final dump only on the
    last cycle when it wrote nothing else, and the stopping cycle. A cycle whose margin,
    CPUTime + 2 Last - StopCPUTime, is within the printed precision is not decisive: it is
    reported, left out of the comparison, and counts for no coverage. case "stop" needs a
    decisive CPU-time dump before the stopping cycle and one on it; "coincident" a decisive
    CPU-time dump and a redshift dump on the stopping cycle."""
    from collections import Counter
    from experiments.stg04_3d.driver import enzo_output as eo
    cyc = [c for c in trace["cycles"] if c["cycle"] > 0]
    if not cyc:
        return _rec(False, "no cycle after the start")
    last_cycle = cyc[-1]["cycle"]
    rd = Counter(c for n, c, _ in logged if n.startswith("RD"))
    # the redshift inventory
    z_end = min((z for _, c, z in logged if c == last_cycle), default=None)
    if z_end is None:
        return _rec(False, "no dump on the stopping cycle", last_cycle=last_cycle)
    have = Counter(int(n[2:]) for n, _, _ in logged if n.startswith("RD"))
    for i, zt in enumerate(targets):
        want = 1 if zt >= z_end else 0
        if have.get(i, 0) != want:
            return _rec(False, f"target {i} (z = {zt}) has {have.get(i, 0)} redshift dumps, "
                        f"{want} expected", z_end=z_end)
    if any(i >= len(targets) for i in have):
        return _rec(False, "a redshift dump has no configured target")
    for name, cycle, z in logged:
        if name.startswith("RD"):
            zb = trace["z_before"].get(cycle)
            if zb is None or not (zb > targets[int(name[2:])] >= z):
                return _rec(False, f"{name} is not on the first cycle past its target",
                            target=targets[int(name[2:])], z_before=zb, z=z)
    model = [eo.Cycle(cpu_after=c["cpu"], last=c["last"], redshift_targets=rd.get(c["cycle"], 0))
             for c in cyc]
    pred, stop_k = eo.dumps_written(model, stop_cpu)
    close = {c["cycle"] for c in cyc
             if abs(c["cpu"] + 2 * c["last"] - stop_cpu) <= print_rtol * max(stop_cpu, c["cpu"])}
    pred_dd = Counter((cyc[k]["cycle"], kind) for k, kind in pred if kind in ("cpu", "final"))
    dd = Counter(c for n, c, _ in logged if n.startswith("DD") and c > 0)
    fired = {c["cycle"] for c in cyc if c["fired"]}
    got_dd = Counter()
    for c, n in dd.items():
        k = n
        if c in fired:
            got_dd[(c, "cpu")] += 1
            k -= 1
        if k:
            got_dd[(c, "final")] += k
    for (c, kind), n in got_dd.items():
        if kind == "final" and (c != last_cycle or n != 1 or (c, "cpu") in got_dd or rd.get(c)):
            return _rec(False, "a data dump that is neither Enzo's CPU-time dump nor its final "
                        "dump", cycle=c, count=n)
    for c in fired:
        if dd.get(c, 0) < 1:
            return _rec(False, "Enzo printed a CPU-time dump that OutputLog does not list", cycle=c)
    keys = set(pred_dd) | set(got_dd)
    wrong = sorted(k for k in keys if pred_dd.get(k, 0) != got_dd.get(k, 0) and k[0] not in close)
    undecided = sorted(k for k in keys if pred_dd.get(k, 0) != got_dd.get(k, 0) and k[0] in close)
    values = {"predicted": sorted(pred_dd.elements()), "enzo": sorted(got_dd.elements()),
              "redshift_cycles": sorted(rd.elements()), "close_cycles": sorted(close),
              "stop_cycle_predicted": None if stop_k is None else cyc[stop_k]["cycle"],
              "last_cycle": last_cycle, "undecided": undecided}
    if wrong:
        return _rec(False, "the model's data dumps differ from Enzo's", wrong=wrong, **values)
    if stop_k is None or cyc[stop_k]["cycle"] != last_cycle or not trace["stopped_on_cpu"]:
        return _rec(False, "the model's stopping cycle differs from Enzo's", **values)
    decisive = {c for (c, kind) in got_dd if kind == "cpu" and c not in close}
    if case == "stop":
        covered = last_cycle in decisive and any(c < last_cycle for c in decisive)
    else:
        covered = last_cycle in decisive and rd.get(last_cycle, 0) > 0
    if not covered:
        return _rec(False, f"the run did not produce the {case} case decisively", **values)
    return _rec(True, "the model's dumps, their kinds and the stopping cycle agree with Enzo's",
                **values)


def phase_times(trace, ev, logged, run_wall_s):
    """A profile, not judged and not the phase budget: the largest cycle sample (Last), and from
    Evtime the largest level, rebuild and loop times, the loop time less level and rebuild on
    cycles that wrote a dump, and the run's whole wall time. The stopping tail after the last
    sample and the restart read-back are not in it; they are the driver's measurements in T2."""
    lasts = [c["last"] for c in trace["cycles"] if c["cycle"] > 0]
    wrote = {c for _, c, _ in logged}
    writes = [e["loop_s"] - e["level_s"] - e["rebuild_s"] for e in ev if e["cycle"] in wrote]
    return {"last_max_s": max(lasts, default=None),
            "level_max_s": max((e["level_s"] for e in ev), default=None),
            "rebuild_max_s": max((e["rebuild_s"] for e in ev), default=None),
            "loop_max_s": max((e["loop_s"] for e in ev), default=None),
            "write_cycle_extra_max_s": max(writes, default=None), "run_wall_s": run_wall_s}


# -------------------------------------- the CPU-time decision across ranks (source notes §25)

def cpu_predicate(cpu, last, stop):
    """CheckForOutput.C's CPU-time predicate as the patched source writes it, in doubles:
    CPUTime + Last > (1 - Last/Stop) Stop (WroteData is false on every call this problem judges
    after cycle 0, which writes its cycle-0 dump first)."""
    return int(cpu + last > (1.0 - last / stop) * stop)


def _bad_row(x, stop_cpu):
    if x["own"] not in (0, 1) or x["decided"] not in (0, 1):
        return "a result that is not 0 or 1"
    if not all(math.isfinite(x[k]) for k in ("cpu", "last", "stop")):
        return "a time that is not finite"
    if x["last"] < 0:
        return "a negative cycle time"
    if x["stop"] != stop_cpu:
        return f"StopCPUTime {x['stop']!r}, configured {stop_cpu!r}"
    return None


def cpu_dump_split(decisions, logged, ranks, trace, stop_cpu, print_rtol=1e-5):
    """The regression on 8 ranks with deliberately skewed clocks (source notes §25, §26).
    `decisions`: collect.cpu_decisions; `logged`: [(name, cycle)] from OutputLog; `trace`:
    collect.enzo_cycles on the run's log, the root's own record of every call (its -d lines)
    and of the top of every cycle, independent of the decision logs; `stop_cpu` the configured
    StopCPUTime.

    Every row must be well formed (results 0 or 1, finite times, Last >= 0, the configured
    StopCPUTime) and its own result must be what the predicate gives on its logged clock. Every
    rank must log exactly one call at cycle 0 and one at the end of each cycle through the
    stopping cycle, numbered 0, 1, ..., with each clock advancing by that cycle's Last, the same
    number of calls as the root's trace, each with the trace's CPUTime and Last within the
    printed precision, the trace's StopCPUTime the configured one, and the trace's CPU-time
    witness exactly where the root decided to write.
    The run must have stopped on its CPU time limit at the last call: the root's CPUTime below
    StopCPUTime on every earlier cycle and at or above it there, with a decided dump there.
    Every rank must have applied the root's own result on every call; the ranks' own results
    must really have split both ways; and the data dumps after cycle 0 must be exactly one per
    decided call. No real split is a failure of the test, not evidence for the broadcast."""
    rs = sorted(decisions)
    if rs != list(range(ranks)):
        return _rec(False, "a rank's decision log is missing", ranks_logged=rs)
    root = decisions[0]
    cyc = trace.get("cycles") or []
    n = len(cyc)
    if n < 2:
        return _rec(False, "the root's trace has no cycle after the start", trace_calls=n)
    for r in rs:
        rows = decisions[r]
        if len(rows) != n:
            return _rec(False, f"rank {r} logged {len(rows)} calls, the root's trace {n}")
        for k, x in enumerate(rows):
            why = _bad_row(x, stop_cpu)
            if why:
                return _rec(False, f"rank {r}, call {k}: {why}")
            if x["cycle"] != k:
                return _rec(False, f"rank {r}'s calls are not numbered 0, 1, ... (call {k} is "
                            f"cycle {x['cycle']})")
            if k == 0 and x["last"] != 0:
                return _rec(False, f"rank {r}'s cycle-0 call has a cycle time")
            if k and abs(x["cpu"] - rows[k - 1]["cpu"] - x["last"]) > 1e-9 * max(1.0, abs(x["cpu"])):
                return _rec(False, f"rank {r}'s clock at cycle {k} does not advance by its Last")
            if x["own"] != cpu_predicate(x["cpu"], x["last"], x["stop"]):
                return _rec(False, f"rank {r}'s own result at cycle {k} does not follow from its "
                            "logged clock")
            if x["decided"] != root[k]["decided"]:
                return _rec(False, f"rank {r} applied another decision than the root at cycle {k}")
    if any(x["decided"] != x["own"] for x in root):
        return _rec(False, "a decision is not the root's own predicate")

    def near(a, b):
        return abs(a - b) <= print_rtol * max(abs(a), abs(b)) + 1e-12
    for k, (x, c) in enumerate(zip(root, cyc)):
        if not (math.isfinite(c["stop"]) and near(c["stop"], stop_cpu)):
            return _rec(False, f"the root's trace has StopCPUTime {c['stop']!r} at cycle {k}")
        if not (near(x["cpu"], c["cpu"]) and near(x["last"], c["last"])):
            return _rec(False, f"the root's log and its trace differ at cycle {k}",
                        log=(x["cpu"], x["last"]), trace=(c["cpu"], c["last"]))
        if bool(c["fired"]) != bool(x["decided"]):
            return _rec(False, f"the root's CPU-time witness and its decision differ at cycle {k}")
    if not trace.get("stopped_on_cpu"):
        return _rec(False, "the run did not stop on its CPU time limit")
    if any(x["cpu"] >= stop_cpu for x in root[1:-1]) or root[-1]["cpu"] < stop_cpu:
        return _rec(False, "the CPU-time stop is not at the last call",
                    last_cpu=root[-1]["cpu"], stop=stop_cpu)
    if not root[-1]["decided"]:
        return _rec(False, "no CPU-time dump was decided on the stopping cycle")
    root_write = root_no_write = 0
    for i, x in enumerate(root):
        own = [decisions[r][i]["own"] for r in rs]
        if x["own"] and not all(own):
            root_write += 1
        if not x["own"] and any(own):
            root_no_write += 1
    decided = sorted(x["cycle"] for x in root if x["decided"])
    dd = sorted(c for nm, c in logged if nm.startswith("DD") and c > 0)
    values = {"calls": n, "stopping_cycle": n - 1, "decided_cycles": decided, "logged_dd": dd,
              "split_root_writes": root_write, "split_root_does_not": root_no_write}
    if dd != decided or any(c > n - 1 for _, c in logged):
        return _rec(False, "the data dumps are not one per decided call", **values)
    if not (root_write and root_no_write):
        return _rec(False, "inconclusive: the ranks' own results did not split both ways",
                    **values)
    return _rec(True, "every rank applied the root's decision through real splits both ways",
                **values)


def phi_c_rule(dumps, leg_ok, conservation_ok, t_cross=PHI_C_T_CROSS, budget=PHI_C_BUDGET,
               grid=PHI_C_GRID, drift=PHI_C_MASS_DRIFT):
    """The approved rule that freezes phi_c from test 4 (requests draft, Request 4, decision 3).
    On the final leaf cells, for each grid value c, the endpoint leakage fraction per crossing
    l(c) = sum m (1 - phi) [phi >= c] / sum m (1 - phi) / N, with N = (t_final - t_baseline) /
    t_cross between the verified cycle-0 baseline and the verified last dump. Eligible only if
    the leg verified, its first dump is cycle 0, N and the unflagged-origin mass U are finite
    and positive at both ends, every leaf mass is finite and positive and 0 <= phi <= 1 as
    written (no clipping) on both states, test 4's conservation check passed, and U drifted by
    at most `drift` of its baseline value. phi_c is the smallest grid value with l <= budget
    (inclusive); none, or an ineligible test 4, is a stop for Peter before stage B."""
    def stop(why, **v):
        return _rec(False, why, chosen=None, stop_for_peter=True, budget=budget, **v)
    if not leg_ok:
        return stop("test 4's leg did not verify")
    if conservation_ok is not True:
        return stop("test 4's conservation check did not pass")
    if len(dumps) < 2 or dumps[0].get("cycle") != 0:
        return stop("no cycle-0 baseline and a later dump")
    b, e = dumps[0], dumps[-1]
    n = (float(e["time"]) - float(b["time"])) / float(t_cross)
    if not (math.isfinite(n) and n > 0):
        return stop("the elapsed crossings are not finite and positive", crossings=n)
    um = {}
    for name, d in (("baseline", b), ("final", e)):
        m, phi = np.asarray(d["leaf"]["mass"], float), np.asarray(d["leaf"]["phi"], float)
        if m.size == 0 or m.shape != phi.shape:
            return stop(f"the {name} leaf is empty or malformed")
        if not (np.all(np.isfinite(m)) and np.all(m > 0)):
            return stop(f"a {name} leaf mass is not finite and positive")
        if not (np.all(np.isfinite(phi)) and np.all(phi >= 0) and np.all(phi <= 1)):
            return stop(f"a {name} phi is outside [0, 1]")
        um[name] = float(np.sum(m * (1.0 - phi)))
        if not (math.isfinite(um[name]) and um[name] > 0):
            return stop(f"the {name} unflagged-origin mass is not positive", **{f"U_{name}": um[name]})
    rel = abs(um["final"] - um["baseline"]) / um["baseline"]
    values = {"crossings": n, "t_baseline": float(b["time"]), "t_final": float(e["time"]),
              "t_cross": t_cross, "U_baseline": um["baseline"], "U_final": um["final"],
              "U_drift": rel}
    if rel > drift:
        return stop("the unflagged-origin mass drifted", **values)
    m, phi = np.asarray(e["leaf"]["mass"], float), np.asarray(e["leaf"]["phi"], float)
    table = {}
    for c in grid:
        num = float(np.sum((m * (1.0 - phi))[phi >= c]))
        raw = num / um["final"]
        table[f"{c:g}"] = {"numerator": num, "raw_fraction": raw, "per_crossing": raw / n}
    passing = [c for c in sorted(grid) if table[f"{c:g}"]["per_crossing"] <= budget]
    if not passing:
        return stop("no grid value meets the budget", table=table, **values)
    return _rec(True, "phi_c frozen by the approved rule", chosen=passing[0], stop_for_peter=False,
                budget=budget, table=table, **values)

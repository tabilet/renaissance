"""Reader for the floor log, revision 3 (spec §2, draft 8; increment 1: eligible calls and the two
predicates, §2.2 and §2.3). Each rank r writes floor_log.<r:04d>.txt:

    START rank t cycle dual multispecies gamma
                                every start, new or restarted, after the pinned configuration
    CALL rank n level cycle index lx ly lz nx ny nz t dt C nb_a nf_a nbf_a nb_g nf_g nbf_g ndiff
                                every eligible call, raised cells or none; n strictly increasing
                                from 1 within the segment; counts of cells by predicate (branch
                                only, final only, both), active and ghost apart; ndiff cells
                                where the two predicates differ
    DIFF rank n i j k active p_floored p_unfloored rho e p0 pmin b f
                                one per such cell, right after its CALL
    COUNT level cycle site_eligible site_ineligible logged
                                before each CHECK, one per (level, cycle) key seen since the last
                                CHECK, keys in increasing order
    CHECK t cycle ncall ndiff ncount
                                every output, on every rank

A later START must name a CHECK of the segment before it (the restart's output); what that
segment wrote after the CHECK is dropped and counted by type. Anything malformed, missing, out of
order or miscounted raises ValueError: the reader never guesses. The log is accepted only when
every rank has the same START and CHECK history, every CALL's DIFF lines agree with its counts,
and for every key the call site's eligible count equals the logged count and the CALL lines of
the stretch (§2.2: they must agree per key, not only in total)."""
import math
import os

START_N, CALL_N, DIFF_N, COUNT_N, CHECK_N = 6, 21, 14, 5, 5


def _f(s, what, where, pos=False):
    v = float(s)
    if not math.isfinite(v) or (pos and not v > 0):
        raise ValueError(f"{where}: {what} is not {'positive and ' if pos else ''}finite: {s!r}")
    return v


def _i(s, what, where, lo=0):
    if not (s.isdigit() or (s.startswith("-") and s[1:].isdigit())):
        raise ValueError(f"{where}: {what} is not an integer: {s!r}")
    v = int(s)
    if v < lo:
        raise ValueError(f"{where}: {what} is below {lo}: {s!r}")
    return v


def _stretch():
    return {"calls": 0, "diffs": 0, "keys": {}, "cells": [0] * 6}


def _scan_rank(path, rank):
    """One rank's log as a list of segments {"start", "checks": [(t, cycle, stretch)], "tail"}."""
    if not os.path.exists(path):
        raise ValueError(f"{path}: missing")
    segs, seg, st = [], None, None
    call = None                      # the CALL whose DIFF lines are owed: [n, owed, tallies, g?]
    counts = None                    # COUNT lines read since the last CALL or CHECK
    with open(path) as fh:
        for no, ln in enumerate(fh, 1):
            where = f"{path}:{no}"
            if not ln.endswith("\n"):
                raise ValueError(f"{where}: an unterminated line")
            p = ln.split()
            if not p:
                raise ValueError(f"{where}: an empty line")
            kind, a = p[0], p[1:]
            if kind != "DIFF" and call is not None and call[1]:
                raise ValueError(f"{where}: CALL {call[0]} owes {call[1]} DIFF lines")
            if kind != "DIFF" and call is not None:
                if call[2] != call[3]:
                    raise ValueError(f"{where}: CALL {call[0]}'s DIFF lines do not match its counts")
                call = None
            if kind == "START":
                if len(a) != START_N or _i(a[0], "rank", where) != rank:
                    raise ValueError(f"{where}: a malformed START")
                if seg is not None and (st["calls"] or counts):
                    seg["tail_stretch"] = st          # cut after its last CHECK: a tail, counted
                seg = {"start": (_f(a[1], "time", where), _i(a[2], "cycle", where)),
                       "config": tuple(a[3:]), "checks": [], "tail_stretch": None, "n": 0}
                counts = None
                segs.append(seg)
                st = _stretch()
                continue
            if seg is None:
                raise ValueError(f"{where}: {kind} before the first START")
            if kind == "CALL":
                if counts is not None:
                    raise ValueError(f"{where}: a CALL after COUNT lines")
                if len(a) != CALL_N or _i(a[0], "rank", where) != rank:
                    raise ValueError(f"{where}: a malformed CALL")
                n = _i(a[1], "call counter", where, 1)
                if n != seg["n"] + 1:
                    raise ValueError(f"{where}: call counter {n} after {seg['n']}")
                seg["n"] = n
                level, cyc, _ = (_i(a[k], "key", where) for k in (2, 3, 4))
                for k in (5, 6, 7):
                    _f(a[k], "left edge", where)
                for k in (8, 9, 10):
                    _i(a[k], "dimension", where, 1)
                _f(a[11], "time", where)
                _f(a[12], "dt", where, pos=True)
                _f(a[13], "floor coefficient", where, pos=True)
                cells = [_i(a[k], "cell count", where) for k in range(14, 20)]
                nd = _i(a[20], "ndiff", where)
                if nd != cells[0] + cells[1] + cells[3] + cells[4]:
                    raise ValueError(f"{where}: ndiff is not the branch-only and final-only cells")
                want = [cells[0], cells[1], cells[3], cells[4]]
                call = [n, nd, [0, 0, 0, 0], want]
                st["calls"] += 1
                st["diffs"] += nd
                st["keys"][(level, cyc)] = st["keys"].get((level, cyc), 0) + 1
                st["cells"] = [x + y for x, y in zip(st["cells"], cells)]
                continue
            if kind == "DIFF":
                if call is None or not call[1]:
                    raise ValueError(f"{where}: a DIFF owed by no CALL")
                if len(a) != DIFF_N or _i(a[0], "rank", where) != rank or _i(a[1], "call", where) != call[0]:
                    raise ValueError(f"{where}: a malformed DIFF")
                for k in (2, 3, 4):
                    _i(a[k], "index", where)
                act = _i(a[5], "active", where)
                for k in range(6, 12):
                    _f(a[k], "value", where)
                b, f = _i(a[12], "branch", where), _i(a[13], "final", where)
                if act not in (0, 1) or (b, f) not in ((1, 0), (0, 1)):
                    raise ValueError(f"{where}: a DIFF that is not a difference")
                call[2][(0 if b else 1) + (0 if act else 2)] += 1
                call[1] -= 1
                continue
            if kind == "COUNT":
                if len(a) != COUNT_N:
                    raise ValueError(f"{where}: a malformed COUNT")
                key = (_i(a[0], "level", where), _i(a[1], "cycle", where))
                se, si, lg = (_i(a[k], "count", where) for k in (2, 3, 4))
                counts = counts if counts is not None else {}
                if counts and key <= max(counts):
                    raise ValueError(f"{where}: COUNT keys out of order")
                if se != lg:
                    raise ValueError(f"{where}: key {key}: the call site counted {se} eligible calls, "
                                     f"the log {lg}")
                if st["keys"].get(key, 0) != lg:
                    raise ValueError(f"{where}: key {key}: {st['keys'].get(key, 0)} CALL lines, COUNT says {lg}")
                counts[key] = (se, si, lg)
                continue
            if kind == "CHECK":
                if len(a) != CHECK_N:
                    raise ValueError(f"{where}: a malformed CHECK")
                t, cyc = _f(a[0], "time", where), _i(a[1], "cycle", where)
                nc, nd, nk = (_i(a[k], "count", where) for k in (2, 3, 4))
                counts = counts or {}
                if (nc, nd, nk) != (st["calls"], st["diffs"], len(counts)):
                    raise ValueError(f"{where}: CHECK counts {(nc, nd, nk)} are not the stretch's "
                                     f"{(st['calls'], st['diffs'], len(counts))}")
                missing = set(st["keys"]) - set(counts)
                if missing:
                    raise ValueError(f"{where}: keys {sorted(missing)} have CALL lines and no COUNT")
                st["counts"] = counts
                seg["checks"].append((t, cyc, st))
                st, counts = _stretch(), None
                continue
            raise ValueError(f"{where}: an unknown line {kind!r}")
    if call is not None and call[1]:
        raise ValueError(f"{path}: the last CALL owes {call[1]} DIFF lines")
    if not segs:
        raise ValueError(f"{path}: no START")
    # lines after the last segment's last CHECK: an unclosed tail, counted by type
    if st["calls"] or counts:
        segs[-1]["tail_stretch"] = st
    return segs


def _join(segs, path):
    """The selected chain: each later START names a CHECK (time, cycle) of the segment before; what
    that segment wrote after that CHECK is dropped and counted."""
    checks, dropped = list(segs[0]["checks"]), {"checks": 0, "calls": 0}
    for prev, s in zip(segs, segs[1:]):
        at = [k for k, c in enumerate(checks) if (c[0], c[1]) == s["start"]]
        if not at:
            raise ValueError(f"{path}: a START at {s['start']} names no CHECK before it")
        k = at[-1]
        dropped["checks"] += len(checks) - k - 1
        dropped["calls"] += sum(c[2]["calls"] for c in checks[k + 1:])
        if prev["tail_stretch"] is not None:
            dropped["calls"] += prev["tail_stretch"]["calls"]
        checks = checks[:k + 1] + list(s["checks"])
    tail = segs[-1]["tail_stretch"]
    return checks, dropped, (tail["calls"] if tail else 0)


def read_floor_log(run_dir, nranks):
    """The joined, cross-checked log of a run with `nranks` ranks: {"checks": [(t, cycle)], "per
    rank": [...], "cells": totals by class, "calls", "diffs", "dropped", "tail_calls"}."""
    if nranks < 1:
        raise ValueError("a run has at least one rank")
    names = sorted(f for f in os.listdir(run_dir) if f.startswith("floor_log."))
    want = [f"floor_log.{r:04d}.txt" for r in range(nranks)]
    if names != want:
        raise ValueError(f"{run_dir}: the log files are {names}, not {want}")
    ranks = []
    for r in range(nranks):
        path = os.path.join(run_dir, want[r])
        segs = _scan_rank(path, r)
        if segs[0]["start"][1] != 0:
            raise ValueError(f"{path}: the first START is not at cycle 0")
        ranks.append((segs, _join(segs, path)))
    hist = [[(s["start"], s["config"]) for s in segs] for segs, _ in ranks]
    if any(h != hist[0] for h in hist):
        raise ValueError(f"{run_dir}: the ranks' START histories differ")
    chk = [[(c[0], c[1]) for c in j[0]] for _, j in ranks]
    if any(c != chk[0] for c in chk):
        raise ValueError(f"{run_dir}: the ranks' CHECK sequences differ")
    if not chk[0]:
        raise ValueError(f"{run_dir}: no CHECK")
    cells = [0] * 6
    calls = diffs = 0
    for _, (checks, _, _) in ranks:
        for c in checks:
            cells = [x + y for x, y in zip(cells, c[2]["cells"])]
            calls += c[2]["calls"]
            diffs += c[2]["diffs"]
    return {"checks": chk[0], "calls": calls, "diffs": diffs,
            "cells": dict(zip(("branch_active", "final_active", "both_active",
                               "branch_ghost", "final_ghost", "both_ghost"), cells)),
            "dropped": [j[1] for _, j in ranks], "tail_calls": [j[2] for _, j in ranks]}

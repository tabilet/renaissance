"""Reader for the floor log, revision 3 (spec §2, draft 8; increments 1 and 2 of
docs/drafts/stg04-t1-floorlog-rev3-plan.md: eligible calls, the two predicates and the tracer
classes, §2.2 to §2.4). Each rank r writes floor_log.<r:04d>.txt:

    START rank t cycle dual multispecies gamma tiny detail
                                every start, new or restarted, after the pinned configuration
    GRIDS rank level cycle ngrids digest
                                the top of each substep of an eligible level: the level's grid
                                list (SHA-256), checked equal on every rank
    CALL rank n level cycle index lx ly lz nx ny nz ax ay az sx sy sz t dt C
         nb_a nf_a nbf_a nb_g nf_g nbf_g ndiff ntr a_hit a_nonhit g_hit g_held
                                every eligible call, raised cells or none; n strictly increasing
                                from 1 within the segment; left edge, active dimensions,
                                allocation and first active index; counts of cells by predicate
                                (branch only, final only, both), active and ghost apart; ndiff
                                cells where the two differ; the grid's tracers by class
    DIFF rank n i j k active p_floored p_unfloored rho e p0 pmin b f
                                one per such cell, right after its CALL
    TR rank n type id class i j k
                                with detail on (tests and the oracle only): every tracer of the
                                call, class A (active hit), N (active nonhit), H (ghost hit) or
                                G (ghost-held), after the call's DIFF lines
    COUNT level cycle site_eligible site_ineligible logged
                                before each CHECK, one per (level, cycle) key of the stretch
    RAISED_A type id t | RAISED_G type id t | UNRESOLVED type id t
                                then, in that order and each sorted by (type, id): each tracer's
                                earliest active hit, ghost hit and ghost-held call of the stretch
    CHECK t cycle ncall ndiff ncount nraised_a nraised_g nunresolved
                                every output, on every rank
    STRAY rank n type id x y z  a tracer outside its grid's allocation: the run stopped

Every DIFF line is recomputed from its own values (Dots, Jan 2 11:36 UTC, item 2): the branch
inputs give p0 and pmin exactly, in the build's order, the two bits are the two strict
comparisons, the density is positive, the cell is inside the allocation and its active flag is
its position against the active bounds, and no cell appears twice in a call. Cell totals that
cannot fit the grid are refused. A later START must name a CHECK of the segment before it (a
provisional time/cycle join, until increment 5's sealed output keys); what that segment wrote
after the CHECK is dropped and counted. Anything malformed, missing, out of order or miscounted
raises ValueError: the reader never guesses."""
import math
import os
import re

START_N, GRIDS_N, CALL_N, DIFF_N, TR_N, COUNT_N, CHECK_N = 8, 5, 32, 14, 8, 5, 8
TAGS = ("RAISED_A", "RAISED_G", "UNRESOLVED")
CLASSES = "ANHG"
_HEX = re.compile(r"[0-9a-f]{64}\Z")


def _f(s, what, where, pos=False):
    try:
        v = float(s)
    except ValueError:
        raise ValueError(f"{where}: {what} is not a number: {s!r}") from None
    if not math.isfinite(v) or (pos and not v > 0):
        raise ValueError(f"{where}: {what} is not {'positive and ' if pos else ''}finite: {s!r}")
    return v


def _i(s, what, where, lo=0):
    if not re.fullmatch(r"-?\d+", s):
        raise ValueError(f"{where}: {what} is not an integer: {s!r}")
    v = int(s)
    if v < lo:
        raise ValueError(f"{where}: {what} is below {lo}: {s!r}")
    return v


def _inside(ijk, first, act):
    return all(s <= x < s + m for x, s, m in zip(ijk, first, act))


def _stretch():
    return {"calls": 0, "diffs": 0, "keys": {}, "cells": [0] * 6, "tracers": [0] * 4,
            "times": set(), "ids": {k: {} for k in TAGS}, "tag": -1, "grids": []}


class _Call:
    """A CALL whose DIFF and TR lines are being read."""

    def __init__(self, n, geo, cells, tr, C, detail):
        self.n, self.geo, self.C = n, geo, C
        self.owe_diff = cells[0] + cells[1] + cells[3] + cells[4]
        self.want = [cells[0], cells[1], cells[3], cells[4]]
        self.got = [0, 0, 0, 0]
        self.cells_seen = set()
        self.owe_tr = tr[0] if detail else 0
        self.tr_want, self.tr_got, self.ids = list(tr[1:]), [0, 0, 0, 0], set()

    def close(self, where):
        if self.owe_diff:
            raise ValueError(f"{where}: CALL {self.n} owes {self.owe_diff} DIFF lines")
        if self.got != self.want:
            raise ValueError(f"{where}: CALL {self.n}'s DIFF lines do not match its counts")
        if self.owe_tr:
            raise ValueError(f"{where}: CALL {self.n} owes {self.owe_tr} TR lines")


def _scan_rank(path, rank, expect):
    """One rank's log as a list of segments {"start", "config", "checks": [(t, cycle, stretch)]}."""
    if not os.path.exists(path):
        raise ValueError(f"{path}: missing")
    segs, seg, st = [], None, None
    call = None
    counts = None
    grids = {}                       # level -> (cycle, ngrids) of the segment's last GRIDS
    with open(path, newline="") as fh:
        for no, ln in enumerate(fh, 1):
            where = f"{path}:{no}"
            if not ln.endswith("\n") or "\r" in ln:
                raise ValueError(f"{where}: an unterminated or non-Unix line")
            p = ln[:-1].split(" ")
            if any(x == "" for x in p):
                raise ValueError(f"{where}: an empty field or line")
            kind, a = p[0], p[1:]
            if call is not None and kind not in ("DIFF", "TR"):
                call.close(where)
                call = None
            if kind == "START":
                if len(a) != START_N or _i(a[0], "rank", where) != rank:
                    raise ValueError(f"{where}: a malformed START")
                cfg = {"dual": _i(a[3], "DualEnergyFormalism", where),
                       "multispecies": _i(a[4], "MultiSpecies", where),
                       "gamma": _f(a[5], "Gamma", where, pos=True),
                       "tiny": _f(a[6], "tiny_number", where, pos=True),
                       "detail": _i(a[7], "FloorLogDetail", where)}
                if not cfg["gamma"] > 1 or cfg["detail"] not in (0, 1) or cfg["dual"] not in (0, 1):
                    raise ValueError(f"{where}: a START configuration out of range: {cfg}")
                for k, v in (expect or {}).items():
                    if cfg.get(k) != v:
                        raise ValueError(f"{where}: START {k} is {cfg.get(k)!r}, the run's is {v!r}")
                if seg is not None and (st["calls"] or counts or st["tag"] >= 0 or st["grids"]):
                    seg["tail_stretch"] = st          # cut after its last CHECK: a tail, counted
                seg = {"start": (_f(a[1], "time", where), _i(a[2], "cycle", where)),
                       "config": cfg, "checks": [], "tail_stretch": None, "n": 0}
                counts, grids = None, {}
                segs.append(seg)
                st = _stretch()
                continue
            if seg is None:
                raise ValueError(f"{where}: {kind} before the first START")
            cfg = seg["config"]
            if kind == "GRIDS":
                if len(a) != GRIDS_N or _i(a[0], "rank", where) != rank or not _HEX.match(a[4]):
                    raise ValueError(f"{where}: a malformed GRIDS")
                if counts is not None or st["tag"] >= 0:
                    raise ValueError(f"{where}: a GRIDS after the stretch's COUNT lines")
                lv, cy, ng = (_i(a[k], "grids field", where) for k in (1, 2, 3))
                grids[lv] = (cy, ng)
                st["grids"].append((lv, cy, ng, a[4]))
                continue
            if kind == "CALL":
                if counts is not None or st["tag"] >= 0:
                    raise ValueError(f"{where}: a CALL after COUNT lines")
                if len(a) != CALL_N or _i(a[0], "rank", where) != rank:
                    raise ValueError(f"{where}: a malformed CALL")
                n = _i(a[1], "call counter", where, 1)
                if n != seg["n"] + 1:
                    raise ValueError(f"{where}: call counter {n} after {seg['n']}")
                seg["n"] = n
                level, cyc, index = (_i(a[k], "key", where) for k in (2, 3, 4))
                if level not in grids or grids[level][0] != cyc or not index < grids[level][1]:
                    raise ValueError(f"{where}: CALL {n} has no GRIDS line of its level and cycle, "
                                     "or its index is not in that list")
                for k in (5, 6, 7):
                    _f(a[k], "left edge", where)
                act = [_i(a[k], "active dimension", where, 1) for k in (8, 9, 10)]
                alloc = [_i(a[k], "allocation", where, 1) for k in (11, 12, 13)]
                first = [_i(a[k], "first active index", where) for k in (14, 15, 16)]
                if any(s + m > d for s, m, d in zip(first, act, alloc)):
                    raise ValueError(f"{where}: the active region does not fit the allocation")
                t = _f(a[17], "time", where)
                _f(a[18], "dt", where, pos=True)
                C = _f(a[19], "floor coefficient", where, pos=True)
                cells = [_i(a[k], "cell count", where) for k in range(20, 26)]
                na = act[0] * act[1] * act[2]
                if sum(cells[:3]) > na or sum(cells[3:]) > alloc[0] * alloc[1] * alloc[2] - na:
                    raise ValueError(f"{where}: more cells counted than the grid has")
                nd = _i(a[26], "ndiff", where)
                if nd != cells[0] + cells[1] + cells[3] + cells[4]:
                    raise ValueError(f"{where}: ndiff is not the branch-only and final-only cells")
                tr = [_i(a[k], "tracer count", where) for k in range(27, 32)]
                if tr[0] != sum(tr[1:]):
                    raise ValueError(f"{where}: the tracer classes do not add up to the grid's tracers")
                call = _Call(n, (alloc, first, act), cells, tr, C, cfg["detail"])
                st["tracers"] = [x + y for x, y in zip(st["tracers"], tr[1:])]
                st["times"].add(t)
                st["calls"] += 1
                st["diffs"] += nd
                st["keys"][(level, cyc)] = st["keys"].get((level, cyc), 0) + 1
                st["cells"] = [x + y for x, y in zip(st["cells"], cells)]
                continue
            if kind == "DIFF":
                if call is None or not call.owe_diff or sum(call.tr_got):
                    raise ValueError(f"{where}: a DIFF owed by no CALL")
                if len(a) != DIFF_N or _i(a[0], "rank", where) != rank or _i(a[1], "call", where) != call.n:
                    raise ValueError(f"{where}: a malformed DIFF")
                ijk = tuple(_i(a[k], "index", where) for k in (2, 3, 4))
                act = _i(a[5], "active", where)
                pf, pu, rho, e, p0, pmin = (_f(a[k], "value", where) for k in range(6, 12))
                b, f = _i(a[12], "branch", where), _i(a[13], "final", where)
                alloc, first, actd = call.geo
                if any(x >= d for x, d in zip(ijk, alloc)) or ijk in call.cells_seen:
                    raise ValueError(f"{where}: a DIFF cell outside the allocation or twice in a call")
                call.cells_seen.add(ijk)
                if act not in (0, 1) or act != int(_inside(ijk, first, actd)):
                    raise ValueError(f"{where}: a DIFF whose active flag is not its cell's")
                if not rho > 0:
                    raise ValueError(f"{where}: a DIFF with a density that is not positive")
                g = cfg["gamma"]
                q0 = (g - 1.0) * rho * e
                if q0 < cfg["tiny"]:
                    q0 = cfg["tiny"]
                qm = call.C * (g - 1.0) * rho * rho
                if q0 != p0 or qm != pmin:
                    raise ValueError(f"{where}: a DIFF whose p0 or pmin is not its own inputs'")
                if b != int(p0 < pmin) or f != int(pf > pu):
                    raise ValueError(f"{where}: a DIFF whose bits are not its own comparisons")
                if b == f:
                    raise ValueError(f"{where}: a DIFF that is not a difference")
                call.got[(0 if b else 1) + (0 if act else 2)] += 1
                call.owe_diff -= 1
                continue
            if kind == "TR":
                if call is None or call.owe_diff or not call.owe_tr:
                    raise ValueError(f"{where}: a TR line owed by no CALL")
                if len(a) != TR_N or _i(a[0], "rank", where) != rank or _i(a[1], "call", where) != call.n:
                    raise ValueError(f"{where}: a malformed TR")
                key = (_i(a[2], "type", where), _i(a[3], "id", where))
                cls = a[4]
                ijk = tuple(_i(a[k], "index", where) for k in (5, 6, 7))
                alloc, first, actd = call.geo
                if cls not in CLASSES or key in call.ids or any(x >= d for x, d in zip(ijk, alloc)):
                    raise ValueError(f"{where}: a TR line with an unknown class, a repeated tracer "
                                     "or a cell outside the allocation")
                if cls in "AN" and not _inside(ijk, first, actd):
                    raise ValueError(f"{where}: an active class in a ghost cell")
                call.ids.add(key)
                call.tr_got[CLASSES.index(cls)] += 1
                call.owe_tr -= 1
                if not call.owe_tr and call.tr_got != call.tr_want:
                    raise ValueError(f"{where}: CALL {call.n}'s TR lines do not match its tracer classes")
                continue
            if kind in TAGS:
                q = TAGS.index(kind)
                if len(a) != 3 or q < st["tag"]:
                    raise ValueError(f"{where}: a malformed or misplaced {kind}")
                st["tag"] = q
                key = (_i(a[0], "type", where), _i(a[1], "id", where))
                ids = st["ids"][kind]
                if ids and key <= max(ids):
                    raise ValueError(f"{where}: {kind} ids out of order")
                t = _f(a[2], "time", where)
                if t not in st["times"]:
                    raise ValueError(f"{where}: {kind} at a time no CALL of the stretch has")
                ids[key] = t
                continue
            if kind == "COUNT":
                if st["tag"] >= 0:
                    raise ValueError(f"{where}: a COUNT after the tracer lines")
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
                nc, nd, nk, na, ng, nu = (_i(a[k], "count", where) for k in range(2, 8))
                counts = counts or {}
                if (nc, nd, nk) != (st["calls"], st["diffs"], len(counts)):
                    raise ValueError(f"{where}: CHECK counts {(nc, nd, nk)} are not the stretch's "
                                     f"{(st['calls'], st['diffs'], len(counts))}")
                got = tuple(len(st["ids"][k]) for k in TAGS)
                if (na, ng, nu) != got:
                    raise ValueError(f"{where}: CHECK tracer counts {(na, ng, nu)} are not the lines' {got}")
                hits = (st["tracers"][0], st["tracers"][2], st["tracers"][3])
                if any(x > h for x, h in zip(got, hits)):
                    raise ValueError(f"{where}: more distinct tracers than hits in a class")
                missing = set(st["keys"]) - set(counts)
                if missing:
                    raise ValueError(f"{where}: keys {sorted(missing)} have CALL lines and no COUNT")
                st["counts"] = counts
                seg["checks"].append((t, cyc, st))
                st, counts = _stretch(), None
                continue
            if kind == "STRAY":
                raise ValueError(f"{where}: a stray tracer (the run stopped): {ln.strip()}")
            raise ValueError(f"{where}: an unknown line {kind!r}")
    if call is not None:
        call.close(f"{path}: at its end")
    if not segs:
        raise ValueError(f"{path}: no START")
    if st["calls"] or counts or st["tag"] >= 0 or st["grids"]:
        segs[-1]["tail_stretch"] = st
    return segs


def _join(segs, path):
    """The provisional chain: each later START names a CHECK (time, cycle) of the segment before;
    what that segment wrote after that CHECK is dropped and counted."""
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


def read_floor_log(run_dir, nranks, expect=None, production=False):
    """The joined, cross-checked log of a run with `nranks` ranks. `expect` pins START's
    configuration to the run's own values (any of "dual", "multispecies", "gamma", "tiny");
    `production` refuses the per-tracer detail stream. Returns {"checks": [(t, cycle)], "calls",
    "diffs", "cells", "tracers", "first": {tag: {(type, id): t}}, "dropped", "tail_calls"}."""
    if nranks < 1:
        raise ValueError("a run has at least one rank")
    names = sorted(f for f in os.listdir(run_dir) if f.startswith("floor_log."))
    want = [f"floor_log.{r:04d}.txt" for r in range(nranks)]
    if names != want:
        raise ValueError(f"{run_dir}: the log files are {names}, not {want}")
    if production:
        expect = dict(expect or {}, detail=0)
    ranks = []
    for r in range(nranks):
        path = os.path.join(run_dir, want[r])
        segs = _scan_rank(path, r, expect)
        if segs[0]["start"][1] != 0:
            raise ValueError(f"{path}: the first START is not at cycle 0")
        ranks.append((segs, _join(segs, path)))
    hist = [[(s["start"], s["config"]) for s in segs] for segs, _ in ranks]
    if any(h != hist[0] for h in hist):
        raise ValueError(f"{run_dir}: the ranks' START histories differ")
    chk = [[(c[0], c[1]) for c in j[0]] for _, j in ranks]
    if any(c != chk[0] for c in chk):
        raise ValueError(f"{run_dir}: the ranks' CHECK sequences differ")
    grd = [[c[2]["grids"] for c in j[0]] for _, j in ranks]
    if any(g != grd[0] for g in grd):
        raise ValueError(f"{run_dir}: the ranks' GRIDS lines differ")
    if not chk[0]:
        raise ValueError(f"{run_dir}: no CHECK")
    cells, tracers = [0] * 6, [0] * 4
    calls = diffs = 0
    first = {k: {} for k in TAGS}
    for _, (checks, _, _) in ranks:
        for c in checks:
            cells = [x + y for x, y in zip(cells, c[2]["cells"])]
            tracers = [x + y for x, y in zip(tracers, c[2]["tracers"])]
            calls += c[2]["calls"]
            diffs += c[2]["diffs"]
            for k in TAGS:
                for i, t in c[2]["ids"][k].items():
                    if i not in first[k] or t < first[k][i]:
                        first[k][i] = t
    return {"checks": chk[0], "calls": calls, "diffs": diffs,
            "cells": dict(zip(("branch_active", "final_active", "both_active",
                               "branch_ghost", "final_ghost", "both_ghost"), cells)),
            "tracers": dict(zip(("active_hit", "active_nonhit", "ghost_hit", "ghost_held"), tracers)),
            "first": first,
            "dropped": [j[1] for _, j in ranks], "tail_calls": [j[2] for _, j in ranks]}

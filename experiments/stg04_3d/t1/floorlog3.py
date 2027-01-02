"""Reader for the floor log, revision 3 (spec §2, draft 8; increments 1 to 3 of
docs/drafts/stg04-t1-floorlog-rev3-plan.md: eligible calls, the two predicates and the tracer
classes, §2.2 to §2.4, and the coarse-held time window, §2.5). Each rank r writes
floor_log.<r:04d>.txt:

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
    WINDOW rank level cycle t0 t1 nentries nu contained
                                each coarse level step (every level below the finest), once, at
                                the end of its substep before the level's rebuild, on every rank
                                with the step's own interval: the tracers this rank pushed in the
                                step, how many are U for the interval, and whether every finest
                                grid seen lay inside the union (0: all entries are U). The ranks'
                                sequences must agree; each interval lies within its stretch (from
                                START or the previous CHECK to its CHECK) and follows the level's
                                previous step; every (level, cycle) key with coarse hydro calls on
                                any rank has its window
    WINDOW_U rank level cycle type id t0 t1
                                right after its WINDOW, one per U entry
    WINDOW_D rank level cycle nunion nfinest
    WINDOW_B rank level cycle kind lx ly lz rx ry rz
    WINDOW_E rank level cycle type id px py pz qx qy qz fx fy fz
                                with detail on, after the WINDOW_U lines: the domain (kind D),
                                the union (U) and the finest grids seen (F), and every entry's
                                position before and after the push and its finest cell width;
                                the reader recomputes every U entry and the containment from
                                them, exactly
    COUNT level cycle site_eligible site_ineligible logged
                                before each CHECK, one per (level, cycle) key of the stretch
    RAISED_A type id t | RAISED_G type id t | UNRESOLVED type id t
                                then, in that order and each sorted by (type, id): each tracer's
                                earliest active hit, ghost hit and ghost-held call of the stretch
    CHECK t cycle ncall ndiff ncount nraised_a nraised_g nunresolved nwindow nwindow_u
                                every output, on every rank, after every open window is
                                finalized (no entry may be pending at an output)
    STRAY rank n type id x y z  a tracer outside its grid's allocation: the run stopped

The earliest-time lines must agree with the calls (Dots, Jan 2 13:50 UTC, item 1): a class has
lines exactly when some call of the stretch has a tracer of that class, each time is a time of such
a call, and the earliest is the earliest such call; with detail on, each map must equal the one the
TR lines give (A to RAISED_A, H to RAISED_G, G to UNRESOLVED) exactly. Every DIFF line is
recomputed from its own values (Dots, Jan 2 11:36 UTC, item 2): the branch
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

START_N, GRIDS_N, CALL_N, DIFF_N, TR_N, COUNT_N, CHECK_N = 8, 5, 32, 14, 8, 5, 10
WINDOW_N, WINDOW_U_N, WINDOW_D_N, WINDOW_B_N, WINDOW_E_N = 8, 7, 5, 10, 14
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


def _tol(t):
    """The slack for comparing a level's time with the top grid's: 64 times the binary64 epsilon
    times max(1, |t|) (96 local ulps at t = 1.5), because a level's times are sums of its own steps
    and can differ from the top grid's in the last places. It is used only for the windows'
    interval consistency, never for a scientific comparison or tie."""
    return 64 * 2.220446049250313e-16 * max(1.0, abs(t))


def _box_meets(a, b):
    return all(not (a[1][d] < b[0][d] or b[1][d] < a[0][d]) for d in range(3))


def _box_inside(a, b):
    return all(a[0][d] >= b[0][d] and a[1][d] <= b[1][d] for d in range(3))


def _window_oracle(w):
    """The window's U entries and containment, recomputed from its detail lines (§2.5)."""
    (dl, dr), = w["D"]
    width = [dr[d] - dl[d] for d in range(3)]
    ok = int(all(any(_box_inside(f, u) for u in w["U"]) for f in w["F"]))
    uset = set()
    for key, p, q, fine in w["E"]:
        if not ok:
            uset.add(key)
            continue
        lo, hi, fail = [0.0] * 3, [0.0] * 3, False
        for d in range(3):
            if not (math.isfinite(p[d]) and math.isfinite(q[d])) or not abs(q[d] - p[d]) < width[d]:
                fail = True
                break
            lo[d] = math.nextafter(min(p[d], q[d]) - fine[d], -math.inf)
            hi[d] = math.nextafter(max(p[d], q[d]) + fine[d], math.inf)
        if fail:
            uset.add(key)
            continue
        hit = False
        for s in ((x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1)):
            c = ([lo[d] + s[d] * width[d] for d in range(3)], [hi[d] + s[d] * width[d] for d in range(3)])
            if any(c[1][d] < dl[d] or c[0][d] > dr[d] for d in range(3)):
                continue
            if any(_box_meets(c, u) for u in w["U"]):
                hit = True
                break
        if hit:
            uset.add(key)
    return uset, ok


def _stretch():
    return {"calls": 0, "diffs": 0, "keys": {}, "cells": [0] * 6, "tracers": [0] * 4,
            "times": set(), "ids": {k: {} for k in TAGS}, "tag": -1, "grids": [],
            "windows": [], "wu": 0, "window_u": {}, "wsets": {},
            "tr_first": {k: {} for k in TAGS}, "class_times": {k: set() for k in TAGS}}


class _Call:
    """A CALL whose DIFF and TR lines are being read."""

    def __init__(self, n, geo, cells, tr, C, detail, t):
        self.n, self.geo, self.C, self.t = n, geo, C, t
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


def _window_close(win, where):
    """A detailed window's recomputation against its own WINDOW and WINDOW_U lines."""
    uset, ok = _window_oracle(win)
    if ok != win["ok"]:
        raise ValueError(f"{where}: WINDOW {win['key']}: containment {win['ok']}, the oracle's {ok}")
    if uset != win["ids"]:
        raise ValueError(f"{where}: WINDOW {win['key']}: {len(win['ids'])} U entries, the oracle's "
                         f"{len(uset)} ({len(win['ids'] - uset)} not the oracle's, "
                         f"{len(uset - win['ids'])} missed)")
    return None


def _scan_rank(path, rank, expect):
    """One rank's log as a list of segments {"start", "config", "checks": [(t, cycle, stretch)]}."""
    if not os.path.exists(path):
        raise ValueError(f"{path}: missing")
    segs, seg, st = [], None, None
    call = None
    counts = None
    grids = {}                       # level -> (cycle, ngrids) of the segment's last GRIDS
    win = None                       # the WINDOW whose WINDOW_U lines are being read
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
            if win is not None and kind not in win["next"]:
                raise ValueError(f"{where}: WINDOW {win['key']} owes {win['owe']} "
                                 f"{win['next'][0]} lines")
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
                if seg is not None and (st["calls"] or counts or st["tag"] >= 0 or st["grids"]
                                        or st["windows"]):
                    seg["tail_stretch"] = st          # cut after its last CHECK: a tail, counted
                seg = {"start": (_f(a[1], "time", where), _i(a[2], "cycle", where)),
                       "config": cfg, "checks": [], "tail_stretch": None, "n": 0}
                counts, grids = None, {}
                seg["wkeys"], seg["wlast"] = set(), {}
                seg["lower"] = seg["start"][0]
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
                call = _Call(n, (alloc, first, act), cells, tr, C, cfg["detail"], t)
                for q, tag in ((1, "RAISED_A"), (3, "RAISED_G"), (4, "UNRESOLVED")):
                    if tr[q]:
                        st["class_times"][tag].add(t)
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
                if len(cls) != 1 or cls not in CLASSES or key in call.ids or any(
                        x >= d for x, d in zip(ijk, alloc)):
                    raise ValueError(f"{where}: a TR line with an unknown class, a repeated tracer "
                                     "or a cell outside the allocation")
                if cls in "AN" and not _inside(ijk, first, actd):
                    raise ValueError(f"{where}: an active class in a ghost cell")
                call.ids.add(key)
                call.tr_got[CLASSES.index(cls)] += 1
                tag = {"A": "RAISED_A", "H": "RAISED_G", "G": "UNRESOLVED"}.get(cls)
                if tag is not None:
                    m = st["tr_first"][tag]
                    if key not in m or call.t < m[key]:
                        m[key] = call.t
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
            if kind == "WINDOW":
                if counts is not None or st["tag"] >= 0:
                    raise ValueError(f"{where}: a WINDOW after the stretch's COUNT lines")
                if len(a) != WINDOW_N or _i(a[0], "rank", where) != rank:
                    raise ValueError(f"{where}: a malformed WINDOW")
                lv, cy = _i(a[1], "level", where), _i(a[2], "cycle", where)
                t0, t1 = _f(a[3], "t0", where), _f(a[4], "t1", where)
                ne, nu, ok = (_i(a[k], "window count", where) for k in (5, 6, 7))
                if ok not in (0, 1) or nu > ne or (not ok and nu != ne) or not t1 > t0:
                    raise ValueError(f"{where}: a WINDOW whose counts, containment or interval "
                                     "do not hold together")
                if (lv, cy) in seg["wkeys"]:
                    raise ValueError(f"{where}: a second WINDOW for level {lv} cycle {cy}")
                seg["wkeys"].add((lv, cy))
                if t0 < seg["lower"] - _tol(seg["lower"]):
                    raise ValueError(f"{where}: a WINDOW from before its segment's START or the "
                                     "previous CHECK")
                last = seg["wlast"].get(lv)
                if last is not None and not (cy > last[0] and t0 > last[1]
                                             and t0 >= last[2] - _tol(last[2])):
                    raise ValueError(f"{where}: a WINDOW of level {lv} that does not follow the "
                                     f"level's previous step {last}")
                seg["wlast"][lv] = (cy, t0, t1)
                st["windows"].append((lv, cy, ok, a[3], a[4]))
                win = {"key": (lv, cy), "times": (a[3], a[4]), "t0": t0, "owe": nu, "ids": set(),
                       "ne": ne, "ok": ok, "detail": cfg["detail"], "D": [], "U": [], "F": [],
                       "E": [], "ekeys": set()}
                win["next"] = ("WINDOW_U",) if nu else ("WINDOW_D",)
                if not nu and not win["detail"]:
                    win = None
                continue
            if kind == "WINDOW_D":
                if win is None or win["next"] != ("WINDOW_D",) or not win["detail"]:
                    raise ValueError(f"{where}: a WINDOW_D owed by no WINDOW, or without detail")
                if (len(a) != WINDOW_D_N or _i(a[0], "rank", where) != rank
                        or (_i(a[1], "level", where), _i(a[2], "cycle", where)) != win["key"]):
                    raise ValueError(f"{where}: a WINDOW_D that is not its WINDOW's")
                win["want"] = {"D": 1, "U": _i(a[3], "union count", where),
                               "F": _i(a[4], "finest count", where)}
                win["owe"] = 1 + win["want"]["U"] + win["want"]["F"]
                win["next"] = ("WINDOW_B",)
                continue
            if kind == "WINDOW_B":
                if win is None or win["next"] != ("WINDOW_B",):
                    raise ValueError(f"{where}: a WINDOW_B owed by no WINDOW_D")
                if (len(a) != WINDOW_B_N or _i(a[0], "rank", where) != rank
                        or (_i(a[1], "level", where), _i(a[2], "cycle", where)) != win["key"]):
                    raise ValueError(f"{where}: a WINDOW_B that is not its WINDOW's")
                k = a[3]
                order = "DUF"
                want = win["want"]
                if k not in order or len(win[k]) >= want[k] or any(
                        len(win[x]) < want[x] for x in order[:order.index(k)]):
                    raise ValueError(f"{where}: a WINDOW_B of kind {k!r} out of order or too many")
                v = [_f(a[i], "box edge", where) for i in range(4, 10)]
                box = (v[:3], v[3:])
                if any(not box[0][d] <= box[1][d] for d in range(3)):
                    raise ValueError(f"{where}: a WINDOW_B box with an edge reversed")
                win[k].append(box)
                win["owe"] -= 1
                if not win["owe"]:
                    win["owe"] = win["ne"]
                    win["next"] = ("WINDOW_E",)
                    if not win["ne"]:
                        win = _window_close(win, where)
                continue
            if kind == "WINDOW_E":
                if win is None or win["next"] != ("WINDOW_E",):
                    raise ValueError(f"{where}: a WINDOW_E owed by no WINDOW")
                if (len(a) != WINDOW_E_N or _i(a[0], "rank", where) != rank
                        or (_i(a[1], "level", where), _i(a[2], "cycle", where)) != win["key"]):
                    raise ValueError(f"{where}: a WINDOW_E that is not its WINDOW's")
                key = (_i(a[3], "type", where), _i(a[4], "id", where))
                if key in win["ekeys"]:
                    raise ValueError(f"{where}: a tracer twice among one window's entries")
                win["ekeys"].add(key)
                v = [float(a[i]) for i in range(5, 14)]
                fine = v[6:]
                if any(not (math.isfinite(x) and x > 0) for x in fine):
                    raise ValueError(f"{where}: a WINDOW_E whose finest cell width is not positive")
                win["E"].append((key, v[:3], v[3:6], fine))
                win["owe"] -= 1
                if not win["owe"]:
                    win = _window_close(win, where)
                continue
            if kind == "WINDOW_U":
                if win is None or win["next"] != ("WINDOW_U",):
                    raise ValueError(f"{where}: a WINDOW_U owed by no WINDOW")
                if (len(a) != WINDOW_U_N or _i(a[0], "rank", where) != rank
                        or (_i(a[1], "level", where), _i(a[2], "cycle", where)) != win["key"]
                        or (a[5], a[6]) != win["times"]):
                    raise ValueError(f"{where}: a WINDOW_U that is not its WINDOW's")
                key = (_i(a[3], "type", where), _i(a[4], "id", where))
                if key in win["ids"]:
                    raise ValueError(f"{where}: a tracer twice in one window")
                win["ids"].add(key)
                st["wsets"].setdefault(win["key"], set()).add(key)
                if key not in st["window_u"] or win["t0"] < st["window_u"][key]:
                    st["window_u"][key] = win["t0"]
                st["wu"] += 1
                win["owe"] -= 1
                if not win["owe"]:
                    if win["detail"]:
                        win["next"] = ("WINDOW_D",)
                    else:
                        win = None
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
                nc, nd, nk, na, ng, nu, nw, nwu = (_i(a[k], "count", where) for k in range(2, 10))
                if (nw, nwu) != (len(st["windows"]), st["wu"]):
                    raise ValueError(f"{where}: CHECK window counts {(nw, nwu)} are not the lines' "
                                     f"{(len(st['windows']), st['wu'])}")
                if any(float(w[4]) > t + _tol(t) for w in st["windows"]):
                    raise ValueError(f"{where}: a WINDOW that ends after its CHECK")
                seg["lower"] = t
                counts = counts or {}
                if (nc, nd, nk) != (st["calls"], st["diffs"], len(counts)):
                    raise ValueError(f"{where}: CHECK counts {(nc, nd, nk)} are not the stretch's "
                                     f"{(st['calls'], st['diffs'], len(counts))}")
                got = tuple(len(st["ids"][k]) for k in TAGS)
                if (na, ng, nu) != got:
                    raise ValueError(f"{where}: CHECK tracer counts {(na, ng, nu)} are not the lines' {got}")
                for tag in TAGS:
                    ids, times = st["ids"][tag], st["class_times"][tag]
                    if bool(ids) != bool(times):
                        raise ValueError(f"{where}: {tag} lines {'without' if ids else 'missing for'} "
                                         "calls of that class")
                    if any(t not in times for t in ids.values()):
                        raise ValueError(f"{where}: a {tag} time at no call with that class")
                    if ids and min(ids.values()) != min(times):
                        raise ValueError(f"{where}: the earliest {tag} is not the earliest call with "
                                         "that class")
                    if cfg["detail"] and ids != st["tr_first"][tag]:
                        raise ValueError(f"{where}: the {tag} lines are not the detail stream's "
                                         "earliest times")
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
    if win is not None:
        raise ValueError(f"{path}: at its end, WINDOW {win['key']} owes WINDOW_U lines")
    if not segs:
        raise ValueError(f"{path}: no START")
    if st["calls"] or counts or st["tag"] >= 0 or st["grids"] or st["windows"]:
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
    "diffs", "cells", "tracers", "first": {tag: {(type, id): t}}, "window_u": {(type, id): the
    earliest t0 of a window in which it is U}, "window_sets": {(level, cycle): the U tracers of that
    step on all ranks}, "window_seq": [(level, cycle, contained, t0, t1)], "windows" (per rank),
    "uncontained", "dropped", "tail_calls"}."""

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
    wnd = [[c[2]["windows"] for c in j[0]] for _, j in ranks]
    if any(w != wnd[0] for w in wnd):
        raise ValueError(f"{run_dir}: the ranks' WINDOW sequences (level, cycle, containment and "
                         "interval) differ")
    for k, (t, cyc) in enumerate(chk[0]):
        coarse = set()
        for _, j in ranks:
            coarse |= {key for key, c in j[0][k][2].get("counts", {}).items() if c[1] > 0}
        have = {(w[0], w[1]) for w in wnd[0][k]}
        if coarse - have:
            raise ValueError(f"{run_dir}: the CHECK at {(t, cyc)} has coarse hydro calls with no "
                             f"window at keys {sorted(coarse - have)[:5]}")
    if not chk[0]:
        raise ValueError(f"{run_dir}: no CHECK")
    cells, tracers = [0] * 6, [0] * 4
    calls = diffs = 0
    first = {k: {} for k in TAGS}
    window_u, window_sets = {}, {}
    for _, (checks, _, _) in ranks:
        for c in checks:
            for wk, ids in c[2]["wsets"].items():
                window_sets.setdefault(wk, set()).update(ids)
            for i, t in c[2]["window_u"].items():
                if i not in window_u or t < window_u[i]:
                    window_u[i] = t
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
            "first": first, "window_u": window_u,
            "window_sets": {k: frozenset(v) for k, v in window_sets.items()},
            "window_seq": [w[:3] + (float(w[3]), float(w[4])) for c in ranks[0][1][0]
                           for w in c[2]["windows"]],
            "windows": sum(len(c[2]["windows"]) for c in ranks[0][1][0]),
            "uncontained": sum(1 for c in ranks[0][1][0] for w in c[2]["windows"] if not w[2]),
            "dropped": [j[1] for _, j in ranks], "tail_calls": [j[2] for _, j in ranks]}


def compare_windows(a, b):
    """Two runs' windows, as read_floor_log returns them, compared for the restart regression
    (Dots, Jan 2 19:50 UTC, item 1): the same steps with the same intervals and containment, the same
    U tracers in each, and each tracer's earliest U interval the same (ties at t0 included).
    Returns a list of differences, empty when they agree."""
    out = []
    if a["window_seq"] != b["window_seq"]:
        sa, sb = a["window_seq"], b["window_seq"]
        k = next((i for i, (x, y) in enumerate(zip(sa, sb)) if x != y), min(len(sa), len(sb)))
        out.append(f"window sequences differ at {k}: {sa[k:k + 1]} vs {sb[k:k + 1]} "
                   f"({len(sa)} and {len(sb)} windows)")
    for wk in sorted(set(a["window_sets"]) | set(b["window_sets"])):
        x, y = a["window_sets"].get(wk, frozenset()), b["window_sets"].get(wk, frozenset())
        if x != y:
            out.append(f"window {wk}: {len(x - y)} U only in the first, {len(y - x)} only in the second")
    if a["window_u"] != b["window_u"]:
        keys = set(a["window_u"]) | set(b["window_u"])
        diff = [i for i in keys if a["window_u"].get(i) != b["window_u"].get(i)]
        out.append(f"{len(diff)} tracers' earliest U intervals differ")
    return out

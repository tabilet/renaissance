"""Reader for the fallback build's floor log (`enzo-patch/proposed/stg04-floor-log.diff`; the
fallback route, Peter's 2026-12-24 14:15 UTC choice). Each rank r writes floor_log.<r:04d>.txt:

    START t cycle                         every start, new or from a restart dump
    FLOOR t dx nall nact mact ntr nstray ncell
                                          a PPM call where the floor raised some cell; ntr
                                          counts tracers in raised cells (ghosts included),
                                          nstray the grid's tracers outside it
    CELL t x y z active rho p_unf p_fl    ncell of these follow their FLOOR (FloorLogCells)
    RAISED id t_first                     before each dump: each tracer that sat in a raised
                                          active cell since the last dump, sorted by id
    CHECK t cycle nfloor nraised ncell    every dump, on every rank, counts or none

A segment runs from a START to the next START. A later START must name a CHECK of the segment
before it (the restart dump); what that segment wrote after that CHECK is dropped and counted.
Anything malformed, missing, out of order or uncounted raises ValueError: the reader never
guesses. `read_floor_log` returns the CHECK sequence it judged (one per dump, common to all
ranks) and, for each stretch between two CHECKs, the union of raised tracers with their first
time, the FLOOR count and the raised active mass. `first_raised` gives each tracer's first time
over the whole run, the sticky F history of the fallback rules."""
import math
import os

import numpy as np

_EPS = 1e-13


def _f(s, what, path):
    v = float(s)
    if not math.isfinite(v):
        raise ValueError(f"{path}: {what} is not finite: {s!r}")
    return v


def _i(s, what, path, lo=0):
    v = int(s)
    if v < lo:
        raise ValueError(f"{path}: {what} is below {lo}: {s!r}")
    return v


def _new_stretch():
    return {"nfloor": 0, "ncell": 0, "mass_active": 0.0, "hits": 0, "stray": 0, "times": set(),
            "raised": {}, "last_id": None, "t_lo": None, "t_hi": None}


def _scan_rank(path):
    """One rank's log as a list of segments, each {"start": (cycle, t), "checks": [(cycle, t,
    stretch)], "tail": lines after the last CHECK}."""
    if not os.path.exists(path):
        raise ValueError(f"{path}: missing")
    segs = []
    seg = st = None
    cur = None            # the FLOOR whose CELL lines are owed
    owed = 0
    cells_mode = None
    with open(path) as fh:
        for ln in fh:
            p = ln.split()
            if not p:
                continue
            k = p[0]
            if owed and k != "CELL":
                raise ValueError(f"{path}: a FLOOR's CELL lines are cut short")
            if k == "START" and len(p) == 3:
                if seg is not None:
                    seg["tail"] = st["nfloor"] + len(st["raised"])
                segs.append({"start": (_i(p[2], "START cycle", path), _f(p[1], "START time", path)),
                             "checks": [], "tail": 0})
                seg, st = segs[-1], _new_stretch()
            elif seg is None:
                raise ValueError(f"{path}: a line before the first START: {ln.strip()!r}")
            elif k == "FLOOR" and len(p) == 9:
                if st["raised"]:
                    raise ValueError(f"{path}: a FLOOR line after this stretch's RAISED lines")
                t = _f(p[1], "FLOOR time", path)
                dx = _f(p[2], "FLOOR dx", path)
                nall, nact = _i(p[3], "nall", path, 1), _i(p[4], "nact", path)
                mact = _f(p[5], "mact", path)
                ntr, nstray = _i(p[6], "ntr", path), _i(p[7], "nstray", path)
                ncell = _i(p[8], "ncell", path)
                if not (dx > 0 and nact <= nall and mact >= 0 and (mact > 0) == (nact > 0)
                        and ncell in (0, nall)):
                    raise ValueError(f"{path}: a FLOOR with impossible counts: {ln.strip()!r}")
                mode = ncell > 0
                if cells_mode is None:
                    cells_mode = mode
                elif cells_mode != mode:
                    raise ValueError(f"{path}: FLOOR lines with and without CELL lines")
                cur = {"t": t, "nact": nact, "active_seen": 0}
                owed = ncell
                st["nfloor"] += 1
                st["ncell"] += ncell
                st["mass_active"] += mact
                st["hits"] += ntr
                st["stray"] += nstray
                if ntr:
                    st["times"].add(t)
                st["t_lo"] = t if st["t_lo"] is None else min(st["t_lo"], t)
                st["t_hi"] = t if st["t_hi"] is None else max(st["t_hi"], t)
            elif k == "CELL" and len(p) == 9 and owed:
                if _f(p[1], "CELL time", path) != cur["t"]:
                    raise ValueError(f"{path}: a CELL line at another time than its FLOOR")
                for j in (2, 3, 4, 6, 7, 8):
                    _f(p[j], "a CELL value", path)
                act = int(p[5])
                if act not in (0, 1) or not (float(p[6]) > 0 and float(p[7]) < float(p[8])):
                    raise ValueError(f"{path}: an impossible CELL line: {ln.strip()!r}")
                cur["active_seen"] += act
                owed -= 1
                if owed == 0 and cur["active_seen"] != cur["nact"]:
                    raise ValueError(f"{path}: a FLOOR counts {cur['nact']} active cells, its "
                                     f"CELL lines {cur['active_seen']}")
            elif k == "RAISED" and len(p) == 3:
                i = _i(p[1], "tracer id", path)
                t = _f(p[2], "RAISED time", path)
                if st["last_id"] is not None and i <= st["last_id"]:
                    raise ValueError(f"{path}: RAISED ids out of order or repeated at {i}")
                if t not in st["times"]:
                    raise ValueError(f"{path}: tracer {i} raised at {t!r}, a time with no FLOOR "
                                     f"line that counts tracers")
                st["raised"][i] = t
                st["last_id"] = i
            elif k == "CHECK" and len(p) == 6:
                t = _f(p[1], "CHECK time", path)
                c = _i(p[2], "CHECK cycle", path)
                counts = tuple(_i(x, "CHECK count", path) for x in p[3:6])
                have = (st["nfloor"], len(st["raised"]), st["ncell"])
                if counts != have:
                    raise ValueError(f"{path}: CHECK at cycle {c} counts {counts}, the log holds "
                                     f"{have}")
                if st["hits"] and not st["raised"]:
                    raise ValueError(f"{path}: tracer hits but no RAISED line before cycle {c}")
                prev_t = seg["checks"][-1][1] if seg["checks"] else seg["start"][1]
                eps = _EPS * max(1.0, abs(t))
                if st["t_hi"] is not None and st["t_hi"] >= t:
                    raise ValueError(f"{path}: a FLOOR at {st['t_hi']!r} is not before the CHECK "
                                     f"at {t!r}")
                if st["t_lo"] is not None and st["t_lo"] < prev_t - eps:
                    raise ValueError(f"{path}: a FLOOR at {st['t_lo']!r} comes before the CHECK or "
                                     f"START at {prev_t!r}")
                if t < prev_t - eps:
                    raise ValueError(f"{path}: CHECK times go backwards at cycle {c}")
                stretch = {"nfloor": st["nfloor"], "ncell": st["ncell"],
                           "mass_active": st["mass_active"], "hits": st["hits"],
                           "stray": st["stray"], "raised": st["raised"]}
                seg["checks"].append((c, t, stretch))
                st = _new_stretch()
            else:
                raise ValueError(f"{path}: malformed line {ln.strip()!r}")
    if owed:
        raise ValueError(f"{path}: the last FLOOR's CELL lines are cut short")
    if not segs:
        raise ValueError(f"{path}: no START line")
    for s in segs:
        if not s["checks"]:
            raise ValueError(f"{path}: a segment with no CHECK line")
    if st is not None and (st["nfloor"] or st["raised"]):
        segs[-1]["tail"] = st["nfloor"] + len(st["raised"])
    return segs


def _join(segs, path):
    """The segments as one CHECK sequence: each restart replaces what came after its dump."""
    out = list(segs[0]["checks"])
    dropped = segs[0]["tail"]
    for s in segs[1:]:
        c0, t0 = s["start"]
        at = [j for j, (c, t, _) in enumerate(out) if c == c0 and t == t0]
        if len(at) != 1:
            raise ValueError(f"{path}: a restart at cycle {c0}, time {t0!r} names no earlier CHECK")
        j = at[0]
        dropped += sum(x[2]["nfloor"] + len(x[2]["raised"]) for x in out[j + 1:])
        out = out[:j + 1]
        first = s["checks"][0]
        if (first[0], first[1]) == (c0, t0):
            if first[2]["nfloor"] or first[2]["raised"]:
                raise ValueError(f"{path}: the restart's own CHECK at cycle {c0} counts lines")
            rest = s["checks"][1:]
        else:
            rest = s["checks"]
        out += rest
        dropped += s["tail"]
    return out, dropped


def read_floor_log(run_dir, ranks, dumps=None, time_rtol=1e-9):
    """All ranks' logs. Returns {"checks": [(cycle, t)], "stretches": [{"nfloor", "ncell",
    "mass_active", "hits", "stray" (tracers outside their grid at a raise: any is a gap in the
    evidence for that stretch), "raised": {id: t_first}}] (stretch j ends at checks[j]; stretch 0,
    before the first dump, must be empty), "dropped": lines dropped after restarts or after the
    last CHECK, "cells": whether CELL lines were written}. Every rank must hold the same CHECK
    sequence; with `dumps` (each {"cycle", "time"}), it must match them one for one."""
    seqs, dropped = [], 0
    for r in range(ranks):
        path = os.path.join(run_dir, f"floor_log.{r:04d}.txt")
        out, d = _join(_scan_rank(path), path)
        seqs.append(out)
        dropped += d
    ref = [(c, t) for c, t, _ in seqs[0]]
    for r, s in enumerate(seqs):
        if [(c, t) for c, t, _ in s] != ref:
            raise ValueError(f"rank {r}'s CHECKs differ from rank 0's")
    if dumps is not None:
        want = [(int(d["cycle"]), float(d["time"])) for d in dumps]
        if len(want) != len(ref) or any(
                a[0] != b[0] or abs(a[1] - b[1]) > time_rtol * max(1.0, abs(b[1]))
                for a, b in zip(ref, want)):
            raise ValueError(f"the CHECKs at cycles {[c for c, _ in ref]} do not match the dumps "
                             f"at cycles {[c for c, _ in want]}")
    stretches = []
    for j in range(len(ref)):
        u = {"nfloor": 0, "ncell": 0, "mass_active": 0.0, "hits": 0, "stray": 0, "raised": {}}
        for s in seqs:
            x = s[j][2]
            for key in ("nfloor", "ncell", "hits", "stray"):
                u[key] += x[key]
            u["mass_active"] += x["mass_active"]
            for i, t in x["raised"].items():
                if i not in u["raised"] or t < u["raised"][i]:
                    u["raised"][i] = t
        stretches.append(u)
    if stretches[0]["nfloor"]:
        raise ValueError("FLOOR lines before the first dump")
    return {"checks": ref, "stretches": stretches, "dropped": dropped,
            "cells": any(s["ncell"] for s in stretches)}


def first_raised(log):
    """Each tracer's first raise time over the run: {id: t}."""
    out = {}
    for s in log["stretches"]:
        for i, t in s["raised"].items():
            if i not in out or t < out[i]:
                out[i] = t
    return out


def raised_by_dump(log):
    """For each dump j, the sorted int64 array of tracers raised at any time before it."""
    seen, res = set(), []
    for s in log["stretches"]:
        seen.update(s["raised"])
        res.append(np.array(sorted(seen), np.int64))
    return res

"""HS-20 to HS-22, the compiled tracer leaf cases: the diagnostic build's decision record and its
independent check (source notes §35, accepted by Dots at 03:20 UTC on 2026-12-22).

With T1LeafDecisionLog = 1 the diagnostic build appends to t1leaf.<rank>.txt, in the order
things happen on that rank. Every float is a C99 hexadecimal float (%a), read here with
float.fromhex, so nothing is rounded. Lines:

  CALL seq phase level cycle time nranks fsize tsize psize threshold dl0 dl1 dl2 dr0 dr1 dr2
      one per FloorHistoryDecideAtLeaves call; seq counts calls on the rank from 1, and every
      rank makes the same calls in the same order; phase is "rebuild" (at the start of
      RebuildHierarchy(level)) or "output" (EvolveHierarchy's decision after the level-0
      rebuild, before output); fsize, tsize and psize are the byte sizes of the field type, of
      FloorHistoryThreshold and of particle positions; then the threshold and the domain's
      edges.
  GRID seq idx level rank parent l0 l1 l2 r0 r1 r2 dx
      the call's own enumeration of the grids at levels >= its level, active edges as stored,
      parent index or -1 (a parent below the call's level is not enumerated).
  ROSTER seq grid id flag
      from a loop separate from the decision loop: every eligible tracer (tracer type, floor
      attribute on) on this rank's grids in the enumeration, with its flag on entry (0 or 1).
  DECIDE seq id own rx ry rz wx wy wz how leaf query gc gd gh gi gj gk ng flag
      the asker's decision: own grid index, raw and wrapped position, how the leaf was found
      (own, ancestor or search), the leaf index, whether it went out as a query (0 or 1), and,
      when the own grid does not hold the wrapped position but its allocated cells hold the raw
      one, that cell's stored colour and density (else "nan nan"), read and never used, with
      gh = 1 and its signed index (gi, gj, gk) at the raw position from the first active cell
      (else gh = 0 and zeros), and the ghost width ng.
  ANSWER seq id leaf i j k colour density value pc pd
      from the rank owning the leaf: the leaf's active cell index (from 0 at the first active
      cell), its stored colour and density, what FloorHistoryAffectedAt returned (1, 0 or -1),
      and the parent cell's stored pair when the leaf's parent is on this rank (else nan nan).
  WAIT seq id own rx ry rz wx wy wz
      no grid at the call's levels holds the wrapped position (never at level 0).
  FLAGSET seq id x y z level l0 l1 l2 r0 r1 r2 dx i j k colour density covers
      the local check before transport (FloorHistoryFlagTracersOnGrid) set a clear flag: the
      tracer's position, its grid's level and active region, the active cell and its stored
      pair, and the number of COVER lines that follow (the grid's subgrids it checked); seq is
      the rank's last call before it.
  COVER l0 l1 l2 r0 r1 r2
      one subgrid of the FLAGSET's grid.
  POSTGRID seq idx level rank parent l0 l1 l2 r0 r1 r2 dx
      the hierarchy at the end of RebuildHierarchy(level) for the call seq at its start.
  POST seq id x y z flag rank grid
      at the end of that rebuild, for every tracer whose DECIDE in call seq had a raw position
      outside the domain: its stored position after the transfer, flag, owning rank and the
      POSTGRID index of the grid that stores it.
  PLACED id x y z rank level l0 l1 l2 r0 r1 r2
      a tracer that T1TracerPosition created at initialization (HS-22), with the active edges
      of the root tile it was put on.
  CHECK cycle time seq lines
      at each dump, as the event log does: the dump's cycle and time, the rank's last call and
      the number of lines since its previous CHECK.

The oracle here mirrors the floor patch's FloorHistoryLeaves.C and Grid::FloorHistoryAffectedAt
on the recorded tables (half-open active regions; climb to the first holding ancestor not below
the call's level, else search that level, then descend), and t1/tracer_leaf.wrap for the wrap.
Synthetic offline; the compiled evidence comes only from T1's diagnostic runs."""
import math
import os
import re

import numpy as np

from experiments.stg04_3d.t1 import tracer_leaf

FIELDS = {
    "CALL": ("seq", "phase", "level", "cycle", "time", "nranks", "fsize", "tsize", "psize", "threshold",
             "dl0", "dl1", "dl2", "dr0", "dr1", "dr2"),
    "GRID": ("seq", "idx", "level", "rank", "parent", "l0", "l1", "l2", "r0", "r1", "r2", "dx"),
    "ROSTER": ("seq", "grid", "id", "flag"),
    "DECIDE": ("seq", "id", "own", "rx", "ry", "rz", "wx", "wy", "wz", "how", "leaf", "query",
               "gc", "gd", "gh", "gi", "gj", "gk", "ng", "flag"),
    "ANSWER": ("seq", "id", "leaf", "i", "j", "k", "colour", "density", "value", "pc", "pd"),
    "WAIT": ("seq", "id", "own", "rx", "ry", "rz", "wx", "wy", "wz"),
    "FLAGSET": ("seq", "id", "x", "y", "z", "level", "l0", "l1", "l2", "r0", "r1", "r2", "dx", "i", "j", "k",
                "colour", "density", "covers"),
    "COVER": ("l0", "l1", "l2", "r0", "r1", "r2"),
    "POSTGRID": ("seq", "idx", "level", "rank", "parent", "l0", "l1", "l2", "r0", "r1", "r2", "dx"),
    "POST": ("seq", "id", "x", "y", "z", "flag", "rank", "grid"),
    "PLACED": ("id", "x", "y", "z", "rank", "level", "l0", "l1", "l2", "r0", "r1", "r2"),
    "CHECK": ("cycle", "time", "seq", "lines"),
}
INTS = {"seq", "level", "cycle", "nranks", "fsize", "tsize", "psize", "idx", "rank", "parent",
        "grid", "id", "flag", "own", "leaf", "query", "i", "j", "k", "value", "lines", "covers",
        "gh", "gi", "gj", "gk", "ng"}
STRS = {"how", "phase"}
HOW = ("own", "ancestor", "search")
PHASES = ("rebuild", "output")
NAN_OK = {"gc", "gd", "pc", "pd"}


class RecordError(ValueError):
    pass


def _value(name, text):
    if name in STRS:
        return text
    if name in INTS:
        if not re.fullmatch(r"-?\d+", text):
            raise RecordError(f"{name}: not an integer: {text!r}")
        return int(text)
    if text == "nan" and name in NAN_OK:
        return float("nan")
    if not re.fullmatch(r"-?0x[0-9a-f]+(\.[0-9a-f]*)?p[+-]\d+", text):
        raise RecordError(f"{name}: not a C99 hexadecimal float: {text!r}")
    try:
        x = float.fromhex(text)
    except ValueError:
        raise RecordError(f"{name}: not a hexadecimal float: {text!r}")
    if not math.isfinite(x):
        raise RecordError(f"{name}: not finite: {text!r}")
    return x


def parse_lines(lines, rank):
    """One rank's record as a list of dicts, each with its kind, rank and line number."""
    out = []
    for n, line in enumerate(lines, 1):
        parts = line.split()
        if not parts:
            continue
        kind = parts[0]
        if kind not in FIELDS:
            raise RecordError(f"rank {rank} line {n}: unknown line {kind!r}")
        names = FIELDS[kind]
        if len(parts) - 1 != len(names):
            raise RecordError(f"rank {rank} line {n}: {kind} has {len(parts) - 1} fields, not {len(names)}")
        rec = {"kind": kind, "rank": rank, "file_rank": rank, "line": n}   # a rank field overrides "rank"
        try:
            for name, text in zip(names, parts[1:]):
                rec[name] = _value(name, text)
        except RecordError as e:
            raise RecordError(f"rank {rank} line {n}: {e}")
        if kind == "DECIDE" and rec["how"] not in HOW:
            raise RecordError(f"rank {rank} line {n}: how {rec['how']!r}")
        if kind == "CALL" and rec["phase"] not in PHASES:
            raise RecordError(f"rank {rank} line {n}: phase {rec['phase']!r}")
        out.append(rec)
    return out


def read(run_dir, nranks):
    """Every rank's record from run_dir; a missing rank fails."""
    out = {}
    for r in range(nranks):
        p = os.path.join(run_dir, f"t1leaf.{r:04d}.txt")
        if not os.path.exists(p):
            raise RecordError(f"no decision record for rank {r}")
        with open(p) as f:
            out[r] = parse_lines(f.read().splitlines(), r)
    return out


# -- the hierarchy as recorded ------------------------------------------------------------------

def _grid(rec):
    return {"idx": rec["idx"], "level": rec["level"], "rank": rec["rank"], "parent": rec["parent"],
            "left": (rec["l0"], rec["l1"], rec["l2"]), "right": (rec["r0"], rec["r1"], rec["r2"]),
            "dx": rec["dx"]}


def holds(g, pos):
    """PointInGrid: the active region, left edge in, right edge out."""
    return all(l <= x < r for l, x, r in zip(g["left"], pos, g["right"]))


def table_problems(grids, domain):
    """A valid hierarchy: indices 0..n-1, levels nondecreasing in the enumeration, parents one
    level coarser and holding their children, same-level regions disjoint, root tiles covering
    the domain exactly when the call is at level 0."""
    p = []
    if [g["idx"] for g in grids] != list(range(len(grids))):
        return ["grid indices are not 0..n-1 in order"]
    by = {g["idx"]: g for g in grids}
    for g in grids:
        if not all(l < r for l, r in zip(g["left"], g["right"])) or g["dx"] <= 0:
            p.append(f"grid {g['idx']}: empty or reversed region")
        if g["parent"] >= 0:
            q = by.get(g["parent"])
            if q is None or q["level"] != g["level"] - 1:
                p.append(f"grid {g['idx']}: parent {g['parent']} is not one level coarser")
            elif not all(ql <= l and r <= qr for ql, l, r, qr in zip(q["left"], g["left"], g["right"], q["right"])):
                p.append(f"grid {g['idx']}: not inside its parent")
    levels = sorted({g["level"] for g in grids})
    for lev in levels:
        same = [g for g in grids if g["level"] == lev]
        for a in range(len(same)):
            for b in range(a + 1, len(same)):
                x, y = same[a], same[b]
                if all(max(l1, l2) < min(r1, r2) for l1, r1, l2, r2 in zip(x["left"], x["right"], y["left"], y["right"])):
                    p.append(f"grids {x['idx']} and {y['idx']} overlap at level {lev}")
    if levels and levels[0] == 0:
        roots = [g for g in grids if g["level"] == 0]
        vol = sum(np.prod([r - l for l, r in zip(g["left"], g["right"])]) for g in roots)
        dvol = np.prod([r - l for l, r in zip(domain[0], domain[1])])
        inside = all(all(dl <= l and r <= dr for dl, l, r, dr in zip(domain[0], g["left"], g["right"], domain[1]))
                     for g in roots)
        if not inside or abs(vol - dvol) > 1e-12 * dvol:
            p.append("the root tiles do not cover the domain")
    return p


def oracle_leaf(grids, own, level, pos):
    """FloorHistoryLeaf on the recorded table: (leaf index or None, how)."""
    by = {g["idx"]: g for g in grids}
    h, how = by[own], "own"
    while h is not None and not holds(h, pos):
        if h["level"] == level:
            h = None
            break
        h, how = by.get(h["parent"]), "ancestor"
    if h is None:
        how = "search"
        h = next((g for g in grids if g["level"] == level and holds(g, pos)), None)
        if h is None:
            return None, how
    moved = True
    while moved:
        moved = False
        for c in grids:
            if c["parent"] == h["idx"] and holds(c, pos):
                h, moved = c, True
                break
    return h["idx"], how


def cell_index(g, pos):
    """FloorHistoryAffectedAt's index: floor((pos - left) / dx) from the first active cell, or
    None outside the active cells."""
    n = [int(round((r - l) / g["dx"])) for l, r in zip(g["left"], g["right"])]
    ind = [int(math.floor((x - l) / g["dx"])) for x, l in zip(pos, g["left"])]
    return tuple(ind) if all(0 <= i < m for i, m in zip(ind, n)) else None


def ghost_index(g, pos, ng):
    """The signed index of the cell holding pos from g's first active cell, when that cell is
    one of g's allocated ghost cells (inside the ng-wide ghost layer, outside the active
    region); else None."""
    n = [int(round((r - l) / g["dx"])) for l, r in zip(g["left"], g["right"])]
    ind = [int(math.floor((x - l) / g["dx"])) for x, l in zip(pos, g["left"])]
    allocated = all(-ng <= i < m + ng for i, m in zip(ind, n))
    active = all(0 <= i < m for i, m in zip(ind, n))
    return tuple(ind) if allocated and not active else None


def _dtype(nbytes):
    return {4: np.float32, 8: np.float64}.get(nbytes)


def affected(colour, density, threshold, fsize, tsize):
    """The compiled predicate, colour >= threshold * density, in the operands' own types (the
    patch's float fields and float FloorHistoryThreshold); None if any input is not finite."""
    ft, tt = _dtype(fsize), _dtype(tsize)
    if ft is None or tt is None:
        raise RecordError(f"field size {fsize} or threshold size {tsize} is not 4 or 8 bytes")
    if not all(math.isfinite(v) for v in (colour, density, threshold)):
        return None
    wide = np.result_type(ft, tt).type
    c, d, t = ft(colour), ft(density), tt(threshold)
    return bool(wide(c) >= wide(t) * wide(d))


# -- the whole record ---------------------------------------------------------------------------

def _counts(lines):
    """CHECK counts: each CHECK's count equals the lines since the previous CHECK (the CHECK
    itself not counted), and nothing follows the last CHECK."""
    p, n = [], 0
    for rec in lines:
        if rec["kind"] == "CHECK":
            if rec["lines"] != n:
                p.append(f"rank {rec['rank']} line {rec['line']}: CHECK counts {rec['lines']} lines, {n} written")
            n = 0
        else:
            n += 1
    if n:
        p.append(f"rank {lines[-1]['rank']}: {n} lines after the last CHECK (a cut record)")
    return p


def assemble(by_rank):
    """Calls keyed by seq, each with its CALL lines from every rank, its GRID and POSTGRID
    tables (from rank 0; every rank's must be equal), and its ROSTER, DECIDE, ANSWER, WAIT and
    POST lines; FLAGSET lines keyed by the call before them; PLACED and CHECK lines. Returns
    (record, problems)."""
    p = []
    nranks = len(by_rank)
    calls, flagsets, placed, checks = {}, {}, [], {}
    pending = None
    for r, lines in sorted(by_rank.items()):
        if pending is not None:
            p.append("COVER lines missing at the end of a record")
            pending = None
        p += _counts(lines)
        last, nchecks = 0, 0
        for rec in lines:
            k = rec["kind"]
            if pending is not None:
                if k == "COVER":
                    pending["cover_list"].append(((rec["l0"], rec["l1"], rec["l2"]), (rec["r0"], rec["r1"], rec["r2"])))
                    if len(pending["cover_list"]) == pending["covers"]:
                        pending = None
                    continue
                p.append(f"rank {r} line {rec['line']}: {pending['covers'] - len(pending['cover_list'])} COVER "
                         f"lines missing after a FLAGSET")
                pending = None
            if k == "COVER":
                p.append(f"rank {r} line {rec['line']}: a COVER line outside a FLAGSET")
                continue
            if k == "CALL":
                if rec["seq"] != last + 1:
                    p.append(f"rank {r} line {rec['line']}: call {rec['seq']} after call {last}")
                last = rec["seq"]
                c = calls.setdefault(rec["seq"], {"call": {}, "grid": {}, "postgrid": {}, "roster": [],
                                                   "decide": [], "answer": [], "wait": [], "post": []})
                c["call"][r] = rec
            elif k == "PLACED":
                placed.append(rec)
            elif k == "CHECK":
                checks.setdefault(r, []).append(rec)
                nchecks += 1
                if rec["seq"] != last:
                    p.append(f"rank {r} line {rec['line']}: CHECK names call {rec['seq']}, last was {last}")
            elif k == "FLAGSET":
                if rec["seq"] != last:
                    p.append(f"rank {r} line {rec['line']}: FLAGSET names call {rec['seq']}, last was {last}")
                rec["after_checks"] = nchecks           # how many of this rank's CHECKs precede it
                rec["cover_list"] = []
                if rec["covers"] < 0:
                    p.append(f"rank {r} line {rec['line']}: a negative cover count")
                elif rec["covers"]:
                    pending = rec
                flagsets.setdefault(rec["seq"], []).append(rec)
            else:
                if rec["seq"] != last:
                    p.append(f"rank {r} line {rec['line']}: {k} for call {rec['seq']} inside call {last}")
                    continue
                c = calls[last]
                if k in ("GRID", "POSTGRID"):
                    c[k.lower()].setdefault(r, []).append(_grid(rec))
                else:
                    c[k.lower()].append(rec)
    for seq, c in sorted(calls.items()):
        if sorted(c["call"]) != list(range(nranks)):
            p.append(f"call {seq}: CALL lines from ranks {sorted(c['call'])}, not all {nranks}")
            continue
        heads = [{k: v for k, v in rec.items() if k not in ("rank", "file_rank", "line", "kind")}
                 for rec in c["call"].values()]
        if any(h != heads[0] for h in heads):
            p.append(f"call {seq}: the ranks' CALL lines disagree")
        c["head"] = heads[0]
        ids = [x["id"] for x in c["post"]]
        if len(ids) != len(set(ids)):
            p.append(f"call {seq}: a tracer has two POST lines")
        if heads[0]["nranks"] != nranks:
            p.append(f"call {seq}: CALL says {heads[0]['nranks']} ranks, {nranks} records")
        for key in ("grid", "postgrid"):
            tabs = [c[key].get(r) for r in range(nranks)]
            if key == "grid" and tabs[0] is None:
                p.append(f"call {seq}: no GRID table")
            if any(t != tabs[0] for t in tabs):
                p.append(f"call {seq}: the ranks' {key.upper()} tables disagree")
            c[key] = tabs[0]
        if heads[0]["phase"] == "rebuild" and c["postgrid"] is None:
            p.append(f"call {seq}: a rebuild call without its POSTGRID table")
        if heads[0]["phase"] == "output" and (c["postgrid"] is not None or c["post"]):
            p.append(f"call {seq}: an output call with a POSTGRID table or POST lines")
        if c["postgrid"] is not None:
            dom = ((heads[0]["dl0"], heads[0]["dl1"], heads[0]["dl2"]), (heads[0]["dr0"], heads[0]["dr1"], heads[0]["dr2"]))
            p += [f"call {seq}: POSTGRID: {x}" for x in table_problems(c["postgrid"], dom)]
    if pending is not None:
        p.append("COVER lines missing at the end of a record")
    ranks_checks = [[(x["cycle"], x["time"], x["seq"]) for x in checks.get(r, [])] for r in range(nranks)]
    if any(rc != ranks_checks[0] for rc in ranks_checks):
        p.append("the ranks' CHECK lines disagree on the dumps")
    return {"nranks": nranks, "calls": calls, "flagsets": flagsets, "placed": placed,
            "checks": ranks_checks[0] if ranks_checks else []}, p


def decisions(record):
    """The independent check of every call; returns (problems, rows), a row per decided tracer:
    seq, level, id, own and leaf grids, the oracle's agreement, the recomputed verdicts of the
    leaf, the own grid's ghost cell and the parent cell, the query and its ranks, and the flag
    before and after."""
    p, rows = [], []
    for seq, c in sorted(record["calls"].items()):
        h = c.get("head")
        if h is None or c.get("grid") is None:
            continue
        domain = ((h["dl0"], h["dl1"], h["dl2"]), (h["dr0"], h["dr1"], h["dr2"]))
        grids = c["grid"]
        tp = table_problems(grids, domain)
        if tp:
            p += [f"call {seq}: {x}" for x in tp]
            continue
        by = {g["idx"]: g for g in grids}
        roster = {}
        for x in c["roster"]:
            g = by.get(x["grid"])
            if g is None or g["rank"] != x["rank"]:
                p.append(f"call {seq}: tracer {x['id']} listed by rank {x['rank']} on grid {x['grid']} it does not own")
            if x["id"] in roster:
                p.append(f"call {seq}: tracer {x['id']} listed twice in the roster")
            roster[x["id"]] = x
        dec = {}
        for d in c["decide"] + [dict(w, how=None) for w in c["wait"]]:
            if d["id"] in dec:
                p.append(f"call {seq}: tracer {d['id']} decided twice")
            dec[d["id"]] = d
        for i in roster:
            if i not in dec:
                p.append(f"call {seq}: eligible tracer {i} neither decided nor deferred")
        for i in dec:
            if i not in roster:
                p.append(f"call {seq}: tracer {i} decided but not in the roster")
        ans = {}
        for a in c["answer"]:
            if a["id"] in ans:
                p.append(f"call {seq}: tracer {a['id']} answered twice")
            ans[a["id"]] = a
        for i, a in ans.items():
            if i not in dec or dec[i]["how"] is None:
                p.append(f"call {seq}: an ANSWER for tracer {i} without its DECIDE")
        for i, d in sorted(dec.items()):
            if i not in roster:
                continue
            own = by.get(d["own"])
            if own is None or own["idx"] != roster[i]["grid"] or own["rank"] != d["rank"]:
                p.append(f"call {seq}: tracer {i}: own grid {d['own']} is not its roster grid on rank {d['rank']}")
                continue
            raw = (d["rx"], d["ry"], d["rz"])
            wrapped = (d["wx"], d["wy"], d["wz"])
            if tuple(tracer_leaf.wrap(raw, domain)) != wrapped:
                p.append(f"call {seq}: tracer {i}: wrapped position differs from the wrap of the raw one")
                continue
            want, how = oracle_leaf(grids, d["own"], h["level"], wrapped)
            if d["how"] is None:                       # WAIT
                if h["level"] == 0:
                    p.append(f"call {seq}: tracer {i} deferred at level 0")
                elif want is not None:
                    p.append(f"call {seq}: tracer {i} deferred though grid {want} holds it")
                continue
            if want is None:
                p.append(f"call {seq}: tracer {i} decided on grid {d['leaf']}, which the oracle does not find")
                continue
            if (d["leaf"], d["how"]) != (want, how):
                p.append(f"call {seq}: tracer {i}: leaf {d['leaf']} ({d['how']}), oracle {want} ({how})")
                continue
            leaf = by[want]
            if d["query"] != int(leaf["rank"] != own["rank"]):
                p.append(f"call {seq}: tracer {i}: query flag {d['query']} for leaf rank {leaf['rank']}, own {own['rank']}")
            a = ans.get(i)
            if a is None:
                p.append(f"call {seq}: tracer {i}: no ANSWER")
                continue
            if a["leaf"] != want or a["rank"] != leaf["rank"]:
                p.append(f"call {seq}: tracer {i}: answered by rank {a['rank']} for grid {a['leaf']}, "
                         f"the leaf is {want} on rank {leaf['rank']}")
                continue
            idx = cell_index(leaf, wrapped)
            if idx is None or idx != (a["i"], a["j"], a["k"]):
                p.append(f"call {seq}: tracer {i}: cell {(a['i'], a['j'], a['k'])} is not the active cell {idx} holding it")
                continue
            v = affected(a["colour"], a["density"], h["threshold"], h["fsize"], h["tsize"])
            if v is None or a["value"] != int(v):
                p.append(f"call {seq}: tracer {i}: returned {a['value']}, the predicate gives {v}")
                continue
            ghost = affected(d["gc"], d["gd"], h["threshold"], h["fsize"], h["tsize"])
            gidx = None
            if d["gh"] not in (0, 1) or (d["gh"] == 1) != (ghost is not None):
                p.append(f"call {seq}: tracer {i}: ghost flag {d['gh']} against its recorded pair")
                continue
            if d["gh"] == 1:
                gidx = ghost_index(own, raw, d["ng"])
                if holds(own, wrapped) or gidx is None or gidx != (d["gi"], d["gj"], d["gk"]):
                    p.append(f"call {seq}: tracer {i}: ghost cell {(d['gi'], d['gj'], d['gk'])} is not the "
                             f"allocated ghost cell {gidx} at its raw position")
                    continue
            parent = affected(a["pc"], a["pd"], h["threshold"], h["fsize"], h["tsize"])
            if roster[i]["flag"] != d["flag"]:
                p.append(f"call {seq}: tracer {i}: DECIDE flag {d['flag']}, roster flag {roster[i]['flag']}")
            rows.append({"seq": seq, "level": h["level"], "cycle": h["cycle"], "id": i, "own": d["own"],
                         "own_level": own["level"], "own_rank": own["rank"], "leaf": want,
                         "leaf_level": leaf["level"], "leaf_rank": leaf["rank"], "how": how,
                         "query": bool(d["query"]), "raw": raw, "wrapped": wrapped, "verdict": v,
                         "ghost": ghost, "ghost_index": gidx, "parent": parent,
                         "own_holds": holds(own, wrapped), "own_left": own["left"], "own_right": own["right"],
                         "leaf_parent": leaf["parent"],
                         "leaf_parent_level": by[leaf["parent"]]["level"] if leaf["parent"] >= 0 else None,
                         "leaf_parent_right": by[leaf["parent"]]["right"] if leaf["parent"] >= 0 else None,
                         "before": bool(d["flag"]), "after": bool(d["flag"]) or v})
    return p, rows


def _dump_flags(cyc, d):
    """A dump's tracers as {id: flag}, refusing unequal vectors and repeated IDs."""
    ids, flags = list(d["id"]), list(d["flag"])
    if len(ids) != len(flags):
        return None, f"dump at cycle {cyc}: {len(ids)} IDs and {len(flags)} flags"
    ids = [int(i) for i in ids]
    if len(set(ids)) != len(ids):
        return None, f"dump at cycle {cyc}: a tracer ID is repeated"
    return {i: bool(f) for i, f in zip(ids, flags)}, None


def flagset_problems(record, seq, fs, state):
    """One FLAGSET against the hierarchy it was taken on: the next call at or above its grid's
    level (which is the first that could have changed that grid or its subgrids) holds a grid
    with its level and region, whose subgrids there are exactly its COVER lines; the tracer
    lies in that grid's active region and in none of its subgrids, in the recorded active cell,
    whose stored pair passes the predicate; the tracer was clear before it."""
    p = []
    tag = f"FLAGSET after call {seq}: tracer {fs['id']}"
    if fs["id"] not in state:
        return [f"{tag} is not in the cycle-0 dump"]
    if state[fs["id"]]:
        p.append(f"{tag} was already flagged")
    nxt = next((record["calls"][q] for q in sorted(record["calls"]) if q > seq
                and (record["calls"][q].get("head") or {}).get("level", 99) <= fs["level"]), None)
    if nxt is None or nxt.get("grid") is None:
        return p + [f"{tag}: no later call shows the grid it was taken on"]
    left, right = (fs["l0"], fs["l1"], fs["l2"]), (fs["r0"], fs["r1"], fs["r2"])
    g = next((x for x in nxt["grid"] if x["level"] == fs["level"] and x["left"] == left
              and x["right"] == right and x["dx"] == fs["dx"]), None)
    if g is None:
        return p + [f"{tag}: its grid is not in the next call's table"]
    if g["rank"] != fs["file_rank"]:
        p.append(f"{tag}: written by rank {fs['file_rank']}, its grid is on rank {g['rank']}")
    kids = sorted((x["left"], x["right"]) for x in nxt["grid"] if x["parent"] == g["idx"])
    if kids != sorted(fs["cover_list"]):
        p.append(f"{tag}: its covers are not the grid's subgrids")
    pos = (fs["x"], fs["y"], fs["z"])
    if not holds(g, pos) or any(holds({"left": l, "right": r}, pos) for l, r in kids):
        p.append(f"{tag}: not in an active, uncovered cell of its grid")
    elif cell_index(g, pos) != (fs["i"], fs["j"], fs["k"]):
        p.append(f"{tag}: cell {(fs['i'], fs['j'], fs['k'])} is not the cell holding it")
    h = nxt["head"]
    if not affected(fs["colour"], fs["density"], h["threshold"], h["fsize"], h["tsize"]):
        p.append(f"{tag}: the predicate is false there")
    return p


def replay(record, rows, dumps, time_rtol=1e-12):
    """Flags from the cycle-0 dump through every later call and FLAGSET in physical order,
    against every dump. Each dump read has exactly one CHECK (same cycle, time within
    time_rtol) and each CHECK one dump; cycle 0 comes first, and each later CHECK follows a
    fresh output-phase level-0 decision over every tracer (a CHECK sequence strictly above the
    previous one). Calls before the cycle-0 CHECK (the initial rebuilds) are checked by the
    oracle but not replayed. Within a call's slot, events keep their place relative to the
    CHECKs: a FLAGSET that its rank wrote after the k-th CHECK applies after that dump. Every
    roster is checked on entry; every FLAGSET by `flagset_problems`. `dumps` maps cycle to
    {"id", "flag", "time"}. Returns problems."""
    checks = record["checks"]
    cycles = [c for c, _, _ in checks]
    if not checks or cycles[0] != 0:
        return ["the first CHECK is not the cycle-0 dump's"]
    if len(set(cycles)) != len(cycles):
        return ["two CHECK lines for one dump cycle"]
    if set(dumps) != set(cycles):
        return [f"dumps without a CHECK {sorted(set(dumps) - set(cycles))} or CHECKs without a dump "
                f"{sorted(set(cycles) - set(dumps))}"]
    p = []
    for cyc, t, seq in checks:
        dt = dumps[cyc].get("time")
        if not (isinstance(dt, (int, float)) and math.isfinite(dt)) or abs(dt - t) > time_rtol * max(1.0, abs(t)):
            p.append(f"dump at cycle {cyc}: time {dt} is not its CHECK's {t}")
    for (c1, _, s1), (c2, _, s2) in zip(checks, checks[1:]):
        if s2 <= s1:
            p.append(f"dump at cycle {c2}: no decision since the dump at cycle {c1}")
    state, why = _dump_flags(0, dumps[0])
    if why:
        return p + [why]
    s0 = checks[0][2]
    for seq in sorted(q for q in record["flagsets"] if q < s0):
        # set during the initial rebuilds, before the cycle-0 dump: checked, and already in it
        for fs in record["flagsets"][seq]:
            if fs["id"] in state and not state[fs["id"]]:
                p.append(f"FLAGSET after call {seq}, before the cycle-0 dump: tracer {fs['id']} is clear in it")
            p.extend(flagset_problems(record, seq, fs, {**state, fs["id"]: False} if fs["id"] in state else state))
    verdicts = {}
    for r in rows:
        verdicts.setdefault(r["seq"], {})[r["id"]] = r["verdict"]
    order = sorted(set([s0] + [q for q in record["calls"] if q > s0]))
    for seq in order:
        c = record["calls"].get(seq)
        if seq > s0:
            for x in c["roster"]:
                if x["id"] not in state:
                    p.append(f"call {seq}: tracer {x['id']} is not in the cycle-0 dump")
                elif bool(x["flag"]) != state[x["id"]]:
                    p.append(f"call {seq}: tracer {x['id']} enters with flag {x['flag']}, replay gives "
                             f"{int(state[x['id']])}")
            for i, v in verdicts.get(seq, {}).items():
                if v and i in state:
                    state[i] = True
        here = [g for g, (_, _, q) in enumerate(checks) if q == seq]
        fsets = sorted(record["flagsets"].get(seq, []), key=lambda f: f["after_checks"])
        done = set()

        def apply_upto(limit):
            for k, fs in enumerate(fsets):
                if k not in done and fs["after_checks"] <= limit:
                    done.add(k)
                    p.extend(flagset_problems(record, seq, fs, state))
                    if fs["id"] in state:
                        state[fs["id"]] = True
        for g in here:
            cyc = checks[g][0]
            if cyc == 0:
                # events before the cycle-0 dump are already in it
                for k, fs in enumerate(fsets):
                    if fs["after_checks"] <= g:
                        done.add(k)
                        if not state.get(fs["id"]):
                            p.append(f"FLAGSET before the cycle-0 dump: tracer {fs['id']} is clear in it")
                        p.extend(flagset_problems(record, seq, fs, {**state, fs["id"]: False}))
                continue
            apply_upto(g)
            h = (c or {}).get("head") or {}
            if h.get("phase") != "output" or h.get("level") != 0 or {x["id"] for x in c["roster"]} != set(state):
                p.append(f"dump at cycle {cyc}: the last call before it is not the output-phase level-0 "
                         "decision over every tracer")
            got, why = _dump_flags(cyc, dumps[cyc])
            if why:
                p.append(why)
                continue
            if set(got) != set(state):
                p.append(f"dump at cycle {cyc}: tracer IDs differ from the cycle-0 inventory")
                continue
            bad = sorted(i for i in got if got[i] != state[i])
            if bad:
                p.append(f"dump at cycle {cyc}: flags differ from the replay for {bad[:10]}")
        apply_upto(len(checks))
    return p


def dumps_by_cycle(dumps):
    """The dumps read, in a list (as `stages` passes them), keyed by cycle: two dumps at one
    cycle fail rather than one replacing the other. A mapping is taken as already keyed."""
    if isinstance(dumps, dict):
        return dumps, []
    out, p = {}, []
    for d in dumps:
        c = d.get("cycle")
        if c in out:
            p.append(f"two dumps read at cycle {c}")
        out[c] = d
    return out, p


def common(by_rank, dumps):
    """The parts every case needs: the record assembled and checked, every decision checked by
    the oracle, and the flags replayed against the dumps."""
    dumps, p0 = dumps_by_cycle(dumps)
    record, p = assemble(by_rank)
    p = p0 + p
    dp, rows = decisions(record)
    p += dp
    if not p:
        p += replay(record, rows, dumps)
    return record, rows, p


def _rec(verdict, why, **kw):
    return {"verdict": verdict, "why": why, **kw}


# -- HS-20: the ghost-zone source -------------------------------------------------------------------

def staged_crossing(r, seam=0.5, own_level=1, leaf_level=2):
    """HS-20's staged crossing (source notes §35 item 3): a tracer of the level-1 grid whose
    active region starts at the seam, at a raw position (inside the domain, so raw and wrapped
    agree) just left of it, in that grid's first ghost cell to the left (signed x index -1,
    the other two inside its active range), decided on a level-2 leaf whose parent is a level-1
    grid ending at the seam."""
    if not (r["own_level"] == own_level and r["own_left"][0] == seam and r["raw"] == r["wrapped"]
            and r["raw"][0] < seam and r["leaf_level"] == leaf_level and r["leaf_parent_level"] == own_level
            and r["leaf_parent_right"] is not None and r["leaf_parent_right"][0] == seam):
        return False
    g = r["ghost_index"]
    if g is None or g[0] != -1:
        return False
    return all(r["own_left"][d] <= r["raw"][d] < r["own_right"][d] for d in (1, 2))


def ghost_source(runs, ranks=(2, 8), seam=0.5):
    """`runs` maps a rank count to (by_rank records, dumps). Per rank count: every common check,
    and at least one witnessed discordance at the staged crossing (`staged_crossing`: own grid
    not holding the wrapped position, its recorded ghost cell the first one left of the seam,
    affected by the recomputed predicate, the level-2 leaf of the other level-1 grid clean,
    clear before and after), and at least one of those answered by another rank. A rank count
    with none is not tested and fails; a discordance anywhere else does not count."""
    out, problems = {}, []
    for n in ranks:
        if n not in runs:
            problems.append(f"no run on {n} ranks")
            continue
        _, rows, p = common(*runs[n])
        w = [r for r in rows if not r["own_holds"] and r["ghost"] is True and r["verdict"] is False
             and not r["before"] and not r["after"] and staged_crossing(r, seam)]
        out[n] = {"witnesses": len(w), "remote": sum(r["query"] for r in w),
                  "reverse": sum(1 for r in rows if not r["own_holds"] and r["ghost"] is False and r["verdict"])}
        problems += [f"{n} ranks: {x}" for x in p[:20]]
        if not w:
            problems.append(f"{n} ranks: not tested: no decision with an affected own-grid ghost cell and a clean leaf")
        elif not out[n]["remote"]:
            problems.append(f"{n} ranks: not tested: no such decision answered by another rank")
    return _rec(not problems, "; ".join(problems[:5]) or "the leaf, not the own grid's ghost zone, decided every "
                "witnessed tracer", per_ranks=out, problems=problems[:40])


# -- HS-21: the removed-child periodic seam ----------------------------------------------------------

def _is_child(g, child):
    return (g["level"] == child["level"] and tuple(g["left"]) == tuple(child["left"])
            and tuple(g["right"]) == tuple(child["right"]))


def removed_child_seam(runs, child, ranks=(1, 8)):
    """`child` is the tracked level-1 grid ({"level", "left", "right"}). Per rank count: every
    common check; exactly one call removes the child (in its GRID table, absent from its
    POSTGRID, present in every earlier POSTGRID); in that call, crossings (raw x past the right
    face) decided on the child of both kinds: a clean leaf under an affected parent or own-root
    ghost cell, clear after, and an affected leaf, set after; their POST lines show the position
    wrapped by exactly one domain width and the decided flag. On more than one rank at least
    one crossing goes out as a query, on one rank none does."""
    out, problems = {}, []
    for n in ranks:
        if n not in runs:
            problems.append(f"no run on {n} ranks")
            continue
        by_rank, dumps = runs[n]
        record, rows, p = common(by_rank, dumps)
        problems += [f"{n} ranks: {x}" for x in p[:20]]
        rebuilds = [(q, c) for q, c in sorted(record["calls"].items())
                    if (c.get("head") or {}).get("phase") == "rebuild"]
        rem = [q for q, c in rebuilds if c.get("grid") and c.get("postgrid") is not None
               and any(_is_child(g, child) for g in c["grid"]) and not any(_is_child(g, child) for g in c["postgrid"])]
        if len(rem) != 1:
            problems.append(f"{n} ranks: {len(rem)} calls remove the child, not one")
            out[n] = {"removal_calls": rem}
            continue
        s = rem[0]
        made = [q for q, c in rebuilds if q < s and any(_is_child(g, child) for g in c["postgrid"] or [])]
        between = [c for q, c in rebuilds if made and made[0] <= q < s]
        if not made or not all(any(_is_child(g, child) for g in c["postgrid"] or []) for c in between):
            problems.append(f"{n} ranks: the child is not present after every rebuild from its creation to "
                            f"call {s}")
        c = record["calls"][s]
        if c["head"]["level"] != 0:
            problems.append(f"{n} ranks: the child is removed at a level-{c['head']['level']} rebuild")
        roots = sorted({(x["head"]["cycle"], x["head"]["time"]) for x in record["calls"].values()
                        if (x.get("head") or {}).get("phase") == "output"})
        right = c["head"]["dr0"]
        width = right - c["head"]["dl0"]
        cg = next(g for g in c["grid"] if _is_child(g, child))
        cross = [r for r in rows if r["seq"] == s and r["raw"][0] > right and r["leaf"] == cg["idx"]]
        post = {x["id"]: x for x in c["post"]}
        clean = [r for r in cross if r["verdict"] is False and (r["parent"] is True or r["ghost"] is True)
                 and not r["after"]]
        hit = [r for r in cross if r["verdict"] is True and r["after"]]
        pg = {g["idx"]: g for g in c["postgrid"]}
        for r in clean + hit:
            x = post.get(r["id"])
            if x is None:
                problems.append(f"{n} ranks: crossing tracer {r['id']} has no POST line")
                continue
            pos = (x["x"], x["y"], x["z"])
            if x["x"] != r["raw"][0] - width or not (c["head"]["dl0"] <= x["x"] < right) \
                    or (x["y"], x["z"]) != r["raw"][1:] or bool(x["flag"]) != r["after"]:
                problems.append(f"{n} ranks: crossing tracer {r['id']}: after the transfer at {pos} "
                                f"with flag {x['flag']}")
            g = pg.get(x["grid"])
            finest = max((q for q in c["postgrid"] if holds(q, pos)), key=lambda q: q["level"], default=None)
            if g is None or x["rank"] != x["file_rank"] or g["rank"] != x["rank"] or finest is None \
                    or finest["idx"] != g["idx"]:
                problems.append(f"{n} ranks: crossing tracer {r['id']}: stored on grid {x['grid']} by rank "
                                f"{x['rank']}, not the finest rebuilt grid holding it")
        if not clean or not hit:
            problems.append(f"{n} ranks: not tested: {len(clean)} clean-under-affected and {len(hit)} affected "
                            "crossings in the removal call")
        q = sum(r["query"] for r in clean + hit)
        if n > 1 and not q:
            problems.append(f"{n} ranks: not tested: no crossing decision went out as a query")
        if n == 1 and q:
            problems.append("1 rank: a crossing decision went out as a query")
        out[n] = {"removal_call": s, "removal_cycle": c["head"]["cycle"], "removal_time": c["head"]["time"],
                  "root_times": roots[:4], "clean_under_affected": len(clean), "affected": len(hit), "queries": q}
    return _rec(not problems, "; ".join(problems[:5]) or "crossings were decided on the child before the rebuild "
                "that removed it", per_ranks=out, problems=problems[:40])


# -- HS-22: the right face --------------------------------------------------------------------------

def transfer_tile(roots, pos, domain):
    """The root tiles that Enzo's particle transfer gives pos (half-open, a coordinate equal to
    the domain's right edge going to the tile that ends there, as the transfer's index clamp
    does at the pinned commit)."""
    def fits(l, x, r, dr):
        return l <= x < r or (x == dr and r == dr)
    return [g for g in roots if all(fits(l, x, r, dr) for l, x, r, dr in zip(g["left"], pos, g["right"], domain[1]))]


def placement_problems(record, placed, dumps):
    """One PLACED line's custody: it claims level 0; its tile is a root tile of the first call's
    table with the same edges, on the rank that wrote it, and the only tile the transfer gives
    its position; in the cycle-0 dump the tracer is stored on a level-0 grid with those edges,
    written by that rank."""
    p = []
    tag = f"placed tracer {placed['id']}"
    if placed["level"] != 0:
        return [f"{tag}: placed at level {placed['level']}"]
    first = record["calls"].get(min(record["calls"])) if record["calls"] else None
    if not first or not first.get("grid") or not first.get("head"):
        return [f"{tag}: no call records the initial hierarchy"]
    h = first["head"]
    domain = ((h["dl0"], h["dl1"], h["dl2"]), (h["dr0"], h["dr1"], h["dr2"]))
    roots = [g for g in first["grid"] if g["level"] == 0]
    tile = ((placed["l0"], placed["l1"], placed["l2"]), (placed["r0"], placed["r1"], placed["r2"]))
    pos = (placed["x"], placed["y"], placed["z"])
    want = transfer_tile(roots, pos, domain)
    if len(want) != 1:
        return [f"{tag}: the transfer gives {len(want)} root tiles, not one"]
    w = want[0]
    if (w["left"], w["right"]) != tile or w["rank"] != placed["rank"] or placed["rank"] != placed["file_rank"]:
        p.append(f"{tag}: put on tile {tile} by rank {placed['rank']}, the transfer gives {(w['left'], w['right'])} "
                 f"on rank {w['rank']}")
    d0 = dumps.get(0)
    if d0 is None or "stored_grid" not in d0 or "grids" not in d0:
        return p + [f"{tag}: the cycle-0 dump has no stored owners"]
    k = [j for j, x in enumerate(d0["id"]) if int(x) == placed["id"]]
    if len(k) != 1:
        return p + [f"{tag}: held {len(k)} times in the cycle-0 dump"]
    gid, task = int(d0["stored_grid"][k[0]]), int(d0["stored_task"][k[0]])
    g = next((x for x in d0["grids"] if int(x["id"]) == gid), None)
    if g is None or int(g["level"]) != 0 or (tuple(float(v) for v in g["left"]), tuple(float(v) for v in g["right"])) != tile \
            or task != placed["rank"]:
        p.append(f"{tag}: stored in the cycle-0 dump on grid {gid} by rank {task}, not on its tile")
    return p


def right_face(runs, positions, expect, ranks=(1, 2, 8)):
    """`positions` are the configured T1TracerPosition triples and `expect` their leaf verdicts
    (True: affected). Per rank count: every common check; exactly one PLACED line per position
    from one rank, IDs distinct; every level-0 decision of a placed tracer has raw x exactly
    the right face, wrapped x exactly the left face, its leaf at level 1 and the expected
    verdict, and on more than one rank goes out as a query; in every dump after cycle 0 the
    placed tracers are stored at exactly their positions with flags as expected (clear at
    cycle 0)."""
    out, problems = {}, []
    for n in ranks:
        if n not in runs:
            problems.append(f"no run on {n} ranks")
            continue
        by_rank, dumps = runs[n]
        record, rows, p = common(by_rank, dumps)
        problems += [f"{n} ranks: {x}" for x in p[:20]]
        placed = {}
        for x in record["placed"]:
            placed.setdefault((x["x"], x["y"], x["z"]), []).append(x)
        ids = {}
        for pos in positions:
            got = placed.get(tuple(pos), [])
            if len(got) != 1:
                problems.append(f"{n} ranks: {len(got)} tracers placed at {pos}, not one")
            else:
                ids[tuple(pos)] = got[0]["id"]
        if len(set(ids.values())) != len(ids) or len(record["placed"]) != len(positions):
            problems.append(f"{n} ranks: placed tracer IDs are not distinct, or extra tracers were placed")
        if any(x["rank"] != x["file_rank"] for x in record["placed"]):
            problems.append(f"{n} ranks: a PLACED line names another rank than the one that wrote it")
        dmap = dumps_by_cycle(dumps)[0]
        for x in record["placed"]:
            problems += [f"{n} ranks: {q}" for q in placement_problems(record, x, dmap)]
        heads = [c["head"] for c in record["calls"].values() if c.get("head")]
        if not heads:
            problems.append(f"{n} ranks: no call recorded")
            continue
        dl, dr = heads[0]["dl0"], heads[0]["dr0"]
        seen = {}
        for pos, want in zip(positions, expect):
            i = ids.get(tuple(pos))
            if i is None:
                continue
            ds = [r for r in rows if r["id"] == i and r["level"] == 0]
            seen[i] = len(ds)
            if not ds:
                problems.append(f"{n} ranks: not tested: tracer {i} was never decided at level 0")
            for r in ds:
                if r["raw"][0] != dr or r["wrapped"][0] != dl or r["leaf_level"] != 1 or r["verdict"] is not want:
                    problems.append(f"{n} ranks: tracer {i} at call {r['seq']}: raw x {r['raw'][0]}, wrapped "
                                    f"{r['wrapped'][0]}, leaf level {r['leaf_level']}, verdict {r['verdict']}")
                if (n > 1) != r["query"]:
                    problems.append(f"{n} ranks: tracer {i} at call {r['seq']}: query {r['query']} on {n} ranks")
            first = min((r["seq"] for r in ds), default=None)
            for cyc, d in sorted(dumps_by_cycle(dumps)[0].items()):
                k = [j for j, x in enumerate(d["id"]) if int(x) == i]
                if len(k) != 1:
                    problems.append(f"{n} ranks: dump {cyc} holds tracer {i} {len(k)} times")
                    continue
                if tuple(float(v) for v in d["pos"][k[0]]) != tuple(pos):
                    problems.append(f"{n} ranks: dump {cyc}: tracer {i} stored at {tuple(d['pos'][k[0]])}")
                at = [seq for c_, t_, seq in record["checks"] if c_ == cyc]
                decided = bool(at) and first is not None and first <= at[0]
                if bool(d["flag"][k[0]]) != (want and decided):
                    problems.append(f"{n} ranks: dump {cyc}: tracer {i} flag {bool(d['flag'][k[0]])}")
        out[n] = {"placed": ids, "decisions": seen}
    return _rec(not problems, "; ".join(problems[:5]) or "right-face tracers were decided across the seam and "
                "kept in place", per_ranks=out, problems=problems[:40])

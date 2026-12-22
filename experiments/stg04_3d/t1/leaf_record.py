"""HS-20 to HS-22, the compiled tracer leaf cases: the diagnostic build's decision record and its
independent check (source notes §35, accepted by Dots at 03:20 UTC on 2026-12-22).

With T1LeafDecisionLog = 1 the diagnostic build appends to t1leaf.<rank>.txt, in the order
things happen on that rank. Every float is a C99 hexadecimal float (%a), read here with
float.fromhex, so nothing is rounded. Lines:

  CALL seq level cycle time nranks fsize tsize psize threshold dl0 dl1 dl2 dr0 dr1 dr2
      one per FloorHistoryDecideAtLeaves call; seq counts calls on the rank from 1, and every
      rank makes the same calls in the same order; fsize, tsize and psize are the byte sizes of
      the field type, of FloorHistoryThreshold and of particle positions; then the threshold and
      the domain's edges.
  GRID seq idx level rank parent l0 l1 l2 r0 r1 r2 dx
      the call's own enumeration of the grids at levels >= its level, active edges as stored,
      parent index or -1 (a parent below the call's level is not enumerated).
  ROSTER seq grid id flag
      from a loop separate from the decision loop: every eligible tracer (tracer type, floor
      attribute on) on this rank's grids in the enumeration, with its flag on entry (0 or 1).
  DECIDE seq id own rx ry rz wx wy wz how leaf query gc gd flag
      the asker's decision: own grid index, raw and wrapped position, how the leaf was found
      (own, ancestor or search), the leaf index, whether it went out as a query (0 or 1), and,
      when the own grid does not hold the wrapped position but its ghost extent holds the raw
      one, that ghost cell's stored colour and density (else "nan nan"), read and never used.
  ANSWER seq id leaf i j k colour density value pc pd
      from the rank owning the leaf: the leaf's active cell index (from 0 at the first active
      cell), its stored colour and density, what FloorHistoryAffectedAt returned (1, 0 or -1),
      and the parent cell's stored pair when the leaf's parent is on this rank (else nan nan).
  WAIT seq id own rx ry rz wx wy wz
      no grid at the call's levels holds the wrapped position (never at level 0).
  FLAGSET seq id l0 l1 l2 dx i j k colour density
      the local check before transport (FloorHistoryFlagTracersOnGrid) set a clear flag; seq
      is the rank's last call before it.
  POSTGRID seq idx level rank parent l0 l1 l2 r0 r1 r2 dx
      the hierarchy at the end of RebuildHierarchy(level) for the call seq at its start.
  POST seq id x y z flag rank
      at the end of that rebuild, for every tracer whose DECIDE in call seq had a raw position
      outside the domain: its stored position after the transfer, flag and owning rank.
  PLACED id x y z rank level
      a tracer that T1TracerPosition created at initialization (HS-22).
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
    "CALL": ("seq", "level", "cycle", "time", "nranks", "fsize", "tsize", "psize", "threshold",
             "dl0", "dl1", "dl2", "dr0", "dr1", "dr2"),
    "GRID": ("seq", "idx", "level", "rank", "parent", "l0", "l1", "l2", "r0", "r1", "r2", "dx"),
    "ROSTER": ("seq", "grid", "id", "flag"),
    "DECIDE": ("seq", "id", "own", "rx", "ry", "rz", "wx", "wy", "wz", "how", "leaf", "query",
               "gc", "gd", "flag"),
    "ANSWER": ("seq", "id", "leaf", "i", "j", "k", "colour", "density", "value", "pc", "pd"),
    "WAIT": ("seq", "id", "own", "rx", "ry", "rz", "wx", "wy", "wz"),
    "FLAGSET": ("seq", "id", "l0", "l1", "l2", "dx", "i", "j", "k", "colour", "density"),
    "POSTGRID": ("seq", "idx", "level", "rank", "parent", "l0", "l1", "l2", "r0", "r1", "r2", "dx"),
    "POST": ("seq", "id", "x", "y", "z", "flag", "rank"),
    "PLACED": ("id", "x", "y", "z", "rank", "level"),
    "CHECK": ("cycle", "time", "seq", "lines"),
}
INTS = {"seq", "level", "cycle", "nranks", "fsize", "tsize", "psize", "idx", "rank", "parent",
        "grid", "id", "flag", "own", "leaf", "query", "i", "j", "k", "value", "lines"}
STRS = {"how"}
HOW = ("own", "ancestor", "search")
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
        rec = {"kind": kind, "rank": rank, "line": n}
        try:
            for name, text in zip(names, parts[1:]):
                rec[name] = _value(name, text)
        except RecordError as e:
            raise RecordError(f"rank {rank} line {n}: {e}")
        if kind == "DECIDE" and rec["how"] not in HOW:
            raise RecordError(f"rank {rank} line {n}: how {rec['how']!r}")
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
    for r, lines in sorted(by_rank.items()):
        p += _counts(lines)
        last = 0
        for rec in lines:
            k = rec["kind"]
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
                if rec["seq"] != last:
                    p.append(f"rank {r} line {rec['line']}: CHECK names call {rec['seq']}, last was {last}")
            elif k == "FLAGSET":
                if rec["seq"] != last:
                    p.append(f"rank {r} line {rec['line']}: FLAGSET names call {rec['seq']}, last was {last}")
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
        heads = [{k: v for k, v in rec.items() if k not in ("rank", "line", "kind")} for rec in c["call"].values()]
        if any(h != heads[0] for h in heads):
            p.append(f"call {seq}: the ranks' CALL lines disagree")
        c["head"] = heads[0]
        if heads[0]["nranks"] != nranks:
            p.append(f"call {seq}: CALL says {heads[0]['nranks']} ranks, {nranks} records")
        for key in ("grid", "postgrid"):
            tabs = [c[key].get(r) for r in range(nranks)]
            if key == "grid" and tabs[0] is None:
                p.append(f"call {seq}: no GRID table")
            if any(t != tabs[0] for t in tabs):
                p.append(f"call {seq}: the ranks' {key.upper()} tables disagree")
            c[key] = tabs[0]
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
            parent = affected(a["pc"], a["pd"], h["threshold"], h["fsize"], h["tsize"])
            if roster[i]["flag"] != d["flag"]:
                p.append(f"call {seq}: tracer {i}: DECIDE flag {d['flag']}, roster flag {roster[i]['flag']}")
            rows.append({"seq": seq, "level": h["level"], "cycle": h["cycle"], "id": i, "own": d["own"],
                         "own_level": own["level"], "own_rank": own["rank"], "leaf": want,
                         "leaf_level": leaf["level"], "leaf_rank": leaf["rank"], "how": how,
                         "query": bool(d["query"]), "raw": raw, "wrapped": wrapped, "verdict": v,
                         "ghost": ghost, "parent": parent, "own_holds": holds(own, wrapped),
                         "before": bool(d["flag"]), "after": bool(d["flag"]) or v})
    return p, rows


def replay(record, rows, dumps):
    """Flags from the cycle-0 dump, at its CHECK, through every later call and FLAGSET in
    physical order (calls by their common sequence; a FLAGSET after the call its rank made
    last), checked against each roster on entry and each later dump at its CHECK: the dump's
    tracer IDs are those of the cycle-0 dump and of the rosters of the last call before it, and
    its flags the replayed ones. Calls made before the cycle-0 dump (the initial rebuilds) are
    checked by the oracle but not replayed. `dumps` maps cycle to {"id": [...], "flag": [...]}.
    Returns problems."""
    p = []
    if 0 not in dumps:
        return ["no cycle-0 dump to start the replay from"]
    first = [seq for cyc, t, seq in record["checks"] if cyc == 0]
    if len(first) != 1:
        return [f"{len(first)} CHECK lines for the cycle-0 dump, not one"]
    s0 = first[0]
    ids0 = [int(i) for i in dumps[0]["id"]]
    if len(set(ids0)) != len(ids0):
        return ["the cycle-0 dump repeats a tracer ID"]
    state = {i: bool(f) for i, f in zip(ids0, dumps[0]["flag"])}
    verdicts = {}
    for r in rows:
        verdicts.setdefault(r["seq"], {})[r["id"]] = r["verdict"]
    checks = {}
    for cyc, t, seq in record["checks"]:
        if cyc != 0:
            checks.setdefault(seq, []).append(cyc)
    for fs in record["flagsets"].get(s0, []):
        if fs["id"] in state:
            state[fs["id"]] = True
    for seq in sorted(q for q in record["calls"] if q > s0):
        c = record["calls"][seq]
        for x in c["roster"]:
            if x["id"] not in state:
                p.append(f"call {seq}: tracer {x['id']} is not in the cycle-0 dump")
            elif bool(x["flag"]) != state[x["id"]]:
                p.append(f"call {seq}: tracer {x['id']} enters with flag {x['flag']}, replay gives {int(state[x['id']])}")
        for i, v in verdicts.get(seq, {}).items():
            if v and i in state:
                state[i] = True
        for fs in record["flagsets"].get(seq, []):
            if fs["id"] not in state:
                p.append(f"FLAGSET after call {seq}: tracer {fs['id']} is not in the cycle-0 dump")
                continue
            h = c.get("head") or {}
            g = {"left": (fs["l0"], fs["l1"], fs["l2"]), "dx": fs["dx"]}
            if state[fs["id"]]:
                p.append(f"FLAGSET after call {seq}: tracer {fs['id']} was already flagged")
            if h and not affected(fs["colour"], fs["density"], h["threshold"], h["fsize"], h["tsize"]):
                p.append(f"FLAGSET after call {seq}: tracer {fs['id']}: the predicate is false there")
            state[fs["id"]] = True
        for cyc in checks.get(seq, []):
            ros = {x["id"] for x in c["roster"]}
            if c.get("head", {}).get("level") != 0 or ros != set(state):
                p.append(f"dump at cycle {cyc}: the last call before it is not a level-0 decision over every tracer")
            p += _against(cyc, dumps, state)
    return p


def _against(cyc, dumps, state):
    d = dumps.get(cyc)
    if d is None:
        return [f"no dump read for cycle {cyc}"]
    got = {int(i): bool(f) for i, f in zip(d["id"], d["flag"])}
    if set(got) != set(state):
        return [f"dump at cycle {cyc}: tracer IDs differ from the cycle-0 inventory"]
    bad = sorted(i for i in got if got[i] != state[i])
    return [f"dump at cycle {cyc}: flags differ from the replay for {bad[:10]}"] if bad else []


def common(by_rank, dumps):
    """The parts every case needs: the record assembled and checked, every decision checked by
    the oracle, and the flags replayed against the dumps."""
    record, p = assemble(by_rank)
    dp, rows = decisions(record)
    p += dp
    if not p:
        p += replay(record, rows, dumps)
    return record, rows, p


def _rec(verdict, why, **kw):
    return {"verdict": verdict, "why": why, **kw}


# -- HS-20: the ghost-zone source -------------------------------------------------------------------

def ghost_source(runs, ranks=(2, 8)):
    """`runs` maps a rank count to (by_rank records, dumps). Per rank count: every common check,
    and at least one witnessed discordance (own grid not holding the wrapped position, its ghost
    cell affected by the recomputed predicate, the leaf cell clean, clear before and after) and
    at least one answered by another rank. A rank count with none is not tested and fails."""
    out, problems = {}, []
    for n in ranks:
        if n not in runs:
            problems.append(f"no run on {n} ranks")
            continue
        _, rows, p = common(*runs[n])
        w = [r for r in rows if not r["own_holds"] and r["ghost"] is True and r["verdict"] is False
             and not r["before"] and not r["after"]]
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
        rem = [s for s, c in sorted(record["calls"].items()) if c.get("grid") and c.get("postgrid") is not None
               and any(_is_child(g, child) for g in c["grid"]) and not any(_is_child(g, child) for g in c["postgrid"])]
        if len(rem) != 1:
            problems.append(f"{n} ranks: {len(rem)} calls remove the child, not one")
            out[n] = {"removal_calls": rem}
            continue
        s = rem[0]
        earlier = [c for q, c in record["calls"].items() if q < s and c.get("postgrid") is not None]
        if not earlier or not all(any(_is_child(g, child) for g in c["postgrid"]) for c in earlier):
            problems.append(f"{n} ranks: the child is not present after every rebuild before call {s}")
        c = record["calls"][s]
        if c["head"]["level"] != 0:
            problems.append(f"{n} ranks: the child is removed at a level-{c['head']['level']} rebuild")
        right = c["head"]["dr0"]
        width = right - c["head"]["dl0"]
        cg = next(g for g in c["grid"] if _is_child(g, child))
        cross = [r for r in rows if r["seq"] == s and r["raw"][0] > right and r["leaf"] == cg["idx"]]
        post = {x["id"]: x for x in c["post"]}
        clean = [r for r in cross if r["verdict"] is False and (r["parent"] is True or r["ghost"] is True)
                 and not r["after"]]
        hit = [r for r in cross if r["verdict"] is True and r["after"]]
        for r in clean + hit:
            x = post.get(r["id"])
            if x is None:
                problems.append(f"{n} ranks: crossing tracer {r['id']} has no POST line")
            elif x["x"] != r["raw"][0] - width or not (c["head"]["dl0"] <= x["x"] < right) \
                    or (x["y"], x["z"]) != r["raw"][1:] or bool(x["flag"]) != r["after"]:
                problems.append(f"{n} ranks: crossing tracer {r['id']}: after the transfer at {(x['x'], x['y'], x['z'])} "
                                f"with flag {x['flag']}")
        if not clean or not hit:
            problems.append(f"{n} ranks: not tested: {len(clean)} clean-under-affected and {len(hit)} affected "
                            "crossings in the removal call")
        q = sum(r["query"] for r in clean + hit)
        if n > 1 and not q:
            problems.append(f"{n} ranks: not tested: no crossing decision went out as a query")
        if n == 1 and q:
            problems.append("1 rank: a crossing decision went out as a query")
        out[n] = {"removal_call": s, "clean_under_affected": len(clean), "affected": len(hit), "queries": q}
    return _rec(not problems, "; ".join(problems[:5]) or "crossings were decided on the child before the rebuild "
                "that removed it", per_ranks=out, problems=problems[:40])


# -- HS-22: the right face --------------------------------------------------------------------------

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
            for cyc, d in sorted(dumps.items()):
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

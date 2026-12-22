"""The Paper II coverage audit, first spells and raw transitions (Paper II collection
specification, e6313cc, section 2 "Selection" and test 4; Dots' reviews of 727a583). Built from
one path's records and the native expectations (validate.expectations), each dump matched to
its expectation by time and cycle, followed by tracer ID across saves, never by cell index, row
order or rank. Raw density only: the floor-affected decision is kept apart and applied later
(plan section 6.2), never mixed into these diagnostics.

Each ID's history covers every save (the prefix before its first coverage included). A save's
status is one of:
  "in"                        a row in coverage with a finite n_H;
  "invalid density"           a row in coverage whose n_H is missing or not finite (a gap);
  "unknown coverage"          the row's region is "unknown" (an unconverged host aperture);
  "outside partial coverage"  the row meets no recorded term of a partial union (the clump
                              term is not recorded, so this is not a physical "out");
  "outside coverage"          the row meets no term of a complete union;
  "missing save"              the dump has no records (a missed or failed save);
  "lost link"                 the native dump no longer holds an ID it held before;
  "not present"               the native dump has not yet held the ID;
  "corrupt row"               the native dump holds the ID but the records omit it, or the
                              row's region flag is missing or invalid (also a problem).
Every status but "in" is a gap.

The audit is every ID "in" at any save, once: an audit of coverage, not the Paper II
denominator. An ID's first dense sighting is its first "in" save with n_H >= 100 (plan section
5.1's E1 density cut). Its entry is observed only when the save just before is "in" below the
cut; otherwise the ID is left-censored (design section 2) and stays out of the denominator. Its
first spell runs from the first dense sighting: the exit is measured when the next non-dense
save after a run of dense "in" saves is "in" below the cut; any gap first leaves the first
spell's exit unresolved with that gap's reason, even if later saves are dense again (the first
spell could have exited and re-entered in the gap). Raw transitions are listed separately: each
change across the cut between two "in" saves, with any gap between them named. Synthetic: this
is the collector's offline contract, not a native result."""
import math

N_MIN = 1e2
REGION_STATUS = {"in": "in", "unknown": "unknown coverage", "outside_partial": "outside partial coverage",
                 "out": "outside coverage"}


def _rows(rec):
    return {k[1]: v for k, v in rec.items() if isinstance(k, tuple) and k[0] == "tracer"}


def _finite(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _match(run, expected):
    if len(run) != len(expected):
        raise ValueError("one expectation per scheduled dump is needed")
    for i, (d, e) in enumerate(zip(run, expected)):
        for f in ("t", "cycle"):
            if f in e and d.get(f) != e[f]:
                raise ValueError(f"dump {i}: {f} {d.get(f)!r} is not the expectation's {e[f]!r}")


def roster(run, expected):
    _match(run, expected)
    problems, per, ever = [], [], set()
    for i, (d, e) in enumerate(zip(run, expected)):
        rec = d.get("records")
        native = (e.get("inventory") or {}).get("tracer_ids")
        if native is not None and len(set(native)) != len(native):
            problems.append(("P1", f"dump {i}: the native inventory repeats a tracer ID"))
        nat = set(native) if native is not None else None
        rows = _rows(rec) if rec is not None else None
        if rows is not None and nat is not None:
            for t in sorted(nat - set(rows)):
                problems.append(("P1", f"dump {i}: tracer {t} is in the native dump but has no row"))
            for t in sorted(set(rows) - nat):
                problems.append(("P1", f"dump {i}: tracer {t} has a row but is not in the native dump"))
        if rows is not None:
            for t, v in rows.items():
                if v.get("region") not in REGION_STATUS:
                    problems.append(("paper2", f"dump {i}: tracer {t} has no valid region flag"))
                elif v["region"] == "in" and not _finite(v.get("nH")):
                    problems.append(("paper2", f"dump {i}: tracer {t} is in coverage with no finite density"))
        per.append((d.get("t"), rows, nat))
    ids = set()
    for _, rows, nat in per:
        ids |= set(rows or ()) | set(nat or ())
    hist = {}
    for t in sorted(ids):
        h, seen = [], False
        for time, rows, nat in per:
            if rows is None:
                st, nH = "missing save", None
            elif nat is not None and t not in nat:
                st, nH = ("lost link" if seen else "not present"), None
            elif t not in rows or rows[t].get("region") not in REGION_STATUS:
                st, nH = "corrupt row", None
            else:
                v = rows[t]
                st = REGION_STATUS[v["region"]]
                nH = float(v["nH"]) if _finite(v.get("nH")) else None
                if st == "in" and nH is None:
                    st = "invalid density"
            if nat is not None and t in nat:
                seen = True
            h.append((time, st, nH))
        hist[t] = h
    audit = sorted(t for t, h in hist.items() if any(s == "in" for _, s, _ in h))
    entry, spell, trans = {}, {}, {}
    for t in audit:
        entry[t], spell[t] = first_spell(hist[t])
        trans[t] = transitions(hist[t])
    return {"audit": audit, "denominator": sorted(t for t in audit if entry[t]["observed"]),
            "left_censored": {t: entry[t]["reason"] for t in audit if not entry[t]["observed"]
                              and entry[t]["reason"] != "never dense in coverage"},
            "history": hist, "entry": entry, "first_spell": spell, "transitions": trans,
            "problems": problems}


def first_spell(h):
    """(entry, first spell) of one ID's history."""
    j = next((k for k, (_, s, n) in enumerate(h) if s == "in" and n >= N_MIN), None)
    if j is None:
        return {"observed": False, "reason": "never dense in coverage"}, {"result": "never dense in coverage"}
    if j == 0:
        ent = {"observed": False, "reason": "dense at the first save"}
    elif h[j - 1][1] == "in":                  # finite and below the cut, since j is the first dense
        ent = {"observed": True, "bracket": (h[j - 1][0], h[j][0])}
    else:
        ent = {"observed": False, "reason": f"preceded by {h[j - 1][1]}"}
    last = h[j][0]
    for k in range(j + 1, len(h)):
        time, s, n = h[k]
        if s == "in" and n >= N_MIN:
            last = time
        elif s == "in":
            return ent, {"result": "exit", "bracket": (last, time)}
        else:
            nxt = next(((u, "dense" if m >= N_MIN else "below") for u, r, m in h[k + 1:] if r == "in"), None)
            return ent, {"result": "unresolved", "reason": s, "last_dense": last, "next_in": nxt}
    return ent, {"result": "dense at the end", "last_dense": last}


def transitions(h):
    """Each change across the density cut between two "in" saves, with the gaps between them."""
    out, prev, gaps = [], None, []
    for time, s, n in h:
        if s != "in":
            if prev is not None:
                gaps.append(s)
            continue
        if prev is not None and (prev[1] >= N_MIN) != (n >= N_MIN):
            out.append({"kind": "down" if n < N_MIN else "up", "bracket": (prev[0], time), "gaps": gaps})
        prev, gaps = (time, n), []
    return out

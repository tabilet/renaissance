"""The Paper II coverage audit, first spells and raw transitions (Paper II collection
specification, e6313cc, section 2 "Selection" and test 4; Dots' reviews of 727a583). Built from
one path's records and the native expectations (validate.expectations), each dump matched to
its expectation by time and cycle, followed by tracer ID across saves, never by cell index, row
order or rank. Raw density only: the floor-affected decision is kept apart and applied later
(plan section 6.2), never mixed into these diagnostics.

Each ID's history covers every save (the prefix before its first coverage included). A save's
status is one of:
  "in"                        a row in coverage with a finite, nonnegative n_H, at a save whose
                              native inventory is present and holds the ID;
  "invalid density"           a row in coverage whose n_H is missing, not finite or negative
                              (a gap; still counted in the audit);
  "no native inventory"       the expectation has no native inventory (absent, which is not a
                              verified empty inventory), so no row there can qualify;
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

The audit is every ID in coverage at any save ("in" or "invalid density"), once: an audit of
coverage, not the Paper II denominator. An ID's first dense sighting is its first "in" save with n_H >= 100 (plan section
5.1's E1 density cut). Its entry is observed only when the save just before is "in" below the
cut; otherwise the ID is left-censored (design section 2) and stays out of the denominator, and
a later dense sighting never reopens it. An observed entry carries an incomplete-prefix flag
when any save before it is a gap in which a dense sighting in coverage could have been missed
(every status but "in", "outside coverage" and "not present"; "outside partial coverage"
counts, since the unrecorded clump term may hold the ID); the uninterrupted-prefix subset is the
denominator without those. Its
first spell runs from the first dense sighting: the exit is measured when the next non-dense
save after a run of dense "in" saves is "in" below the cut; any gap first leaves the first
spell's exit unresolved with that gap's reason, even if later saves are dense again (the first
spell could have exited and re-entered in the gap). Raw transitions are listed separately: each
change across the cut between two "in" saves, with any gap between them named. Synthetic: this
is the collector's offline contract, not a native result."""
import math

N_MIN = 1e2
PREFIX_OK = ("in", "outside coverage", "not present")
REGION_STATUS = {"in": "in", "unknown": "unknown coverage", "outside_partial": "outside partial coverage",
                 "out": "outside coverage"}


def _rows(rec):
    return {k[1]: v for k, v in rec.items() if isinstance(k, tuple) and k[0] == "tracer"}


def _density(x):
    """A physical number density: finite and nonnegative (zero is valid), else None."""
    ok = isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and x >= 0
    return float(x) if ok else None


def _match(run, expected):
    """The verified schedule: one expectation per dump, each with its time and cycle, equal to
    the dump's, times strictly increasing and no key repeated."""
    if len(run) != len(expected):
        raise ValueError("one expectation per scheduled dump is needed")
    keys = []
    for i, (d, e) in enumerate(zip(run, expected)):
        for f in ("t", "cycle"):
            if f not in e or f not in d:
                raise ValueError(f"dump {i}: no {f} in the schedule")
            if d[f] != e[f]:
                raise ValueError(f"dump {i}: {f} {d[f]!r} is not the expectation's {e[f]!r}")
        keys.append((e["t"], e["cycle"]))
    if len(set(keys)) != len(keys):
        raise ValueError("a schedule key repeats")
    if any(b[0] <= a[0] for a, b in zip(keys, keys[1:])):
        raise ValueError("the schedule's times are not strictly increasing")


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
                elif v["region"] == "in" and _density(v.get("nH")) is None:
                    problems.append(("paper2", f"dump {i}: tracer {t} is in coverage with no valid density"))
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
            elif nat is None:
                st, nH = "no native inventory", None
            elif t not in nat:
                st, nH = ("lost link" if seen else "not present"), None
            elif t not in rows or rows[t].get("region") not in REGION_STATUS:
                st, nH = "corrupt row", None
            else:
                v = rows[t]
                st = REGION_STATUS[v["region"]]
                nH = _density(v.get("nH"))
                if st == "in" and nH is None:
                    st = "invalid density"
            if nat is not None and t in nat:
                seen = True
            h.append((time, st, nH))
        hist[t] = h
    audit = sorted(t for t, h in hist.items() if any(s in ("in", "invalid density") for _, s, _ in h))
    entry, spell, trans = {}, {}, {}
    for t in audit:
        entry[t], spell[t] = first_spell(hist[t])
        trans[t] = transitions(hist[t])
    den = sorted(t for t in audit if entry[t]["observed"])
    return {"audit": audit, "denominator": den,
            "uninterrupted_prefix": [t for t in den if not entry[t]["incomplete_prefix"]],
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
    elif h[j - 1][1] == "in":                  # valid and below the cut, since j is the first dense
        gaps = sorted({s for _, s, _ in h[:j - 1] if s not in PREFIX_OK})
        ent = {"observed": True, "bracket": (h[j - 1][0], h[j][0]), "incomplete_prefix": bool(gaps),
               "prefix_gaps": gaps}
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

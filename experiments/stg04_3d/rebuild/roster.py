"""The Paper II roster and each tracer's coverage history (Paper II collection specification,
e6313cc, section 2 "Selection" and test 4). Built from one path's records and the native
expectations (validate.expectations), followed by tracer ID across saves, never by cell index,
row order or rank.

The roster is every tracer ID that is in plan section 6.6's coverage (its row's region is "in")
at any save, each ID counted once however many coverage terms it meets. The full native ID
audit stays separate (validate checks every expected ID at every save).

At each save from an ID's first coverage on, its status is one of:
  "in"                 its row is in coverage;
  "unknown coverage"   its row's region is "unknown" (an unconverged host aperture nearby);
  "outside coverage"   its row's region is "out";
  "missing save"       the dump has no records (a missed or failed save);
  "lost link"          the native dump no longer holds the ID.
A row that the native dump holds but the records omit, a missing region flag, or a repeated ID
is a problem, never a status: a missing flag cannot stand for "outside".

Dense means n_H >= 100 cm^-3 (plan section 5.1's E1 density cut). A measured downward
crossing is a row in coverage with n_H < 100 (strictly) after a dense row in coverage. A
parcel that leaves coverage while dense stays unresolved unless it is later observed below the
threshold in coverage; then the crossing is bracketed between its last dense row in coverage
and that row, with the gap's reason kept. Lost coverage never makes an exit. Synthetic: this is
the collector's offline contract, not a native result."""
N_MIN = 1e2
STATUSES = ("in", "unknown coverage", "outside coverage", "missing save", "lost link")
REGION_STATUS = {"in": "in", "unknown": "unknown coverage", "out": "outside coverage"}


def _rows(rec):
    return {k[1]: v for k, v in rec.items() if isinstance(k, tuple) and k[0] == "tracer"}


def roster(run, expected):
    """Returns {"qualified": sorted IDs, "history": {id: [(t, status, n_H or None)]},
    "outcome": {id: dict}, "problems": [(claim, text)]}."""
    problems = []
    if len(run) != len(expected):
        raise ValueError("one expectation per scheduled dump is needed")
    first, hist, native_seen = {}, {}, set()
    per = []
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
                elif v["region"] == "in" and t not in first:
                    first[t] = i
        if nat is not None:
            native_seen |= nat
        per.append((d.get("t"), rows, nat))
    for t in sorted(first):
        h = []
        for i, (time, rows, nat) in enumerate(per):
            if i < first[t]:
                continue
            if rows is None:
                h.append((time, "missing save", None))
            elif nat is not None and t not in nat:
                h.append((time, "lost link", None))
            elif t not in rows or rows[t].get("region") not in REGION_STATUS:
                h.append((time, None, None))          # a problem already listed above
            else:
                v = rows[t]
                h.append((time, REGION_STATUS[v["region"]], float(v["nH"]) if "nH" in v else None))
        hist[t] = h
    return {"qualified": sorted(first), "history": hist,
            "outcome": {t: outcome(h) for t, h in hist.items()}, "problems": problems}


def outcome(history):
    """One ID's result from its history: "never dense in coverage", "dense at the end",
    "unresolved" (with the reason coverage was lost while dense), or "exit" (measured, with
    its bracket and any gap's reason). The first exit is the one kept."""
    last_dense, gap = None, None
    for t, status, nH in history:
        if status == "in" and nH is not None:
            if nH >= N_MIN:
                last_dense, gap = t, None
            elif last_dense is not None:
                return {"result": "exit", "bracket": (last_dense, t), "gap": gap}
        elif last_dense is not None and gap is None and status != "in":
            gap = status if status is not None else "corrupt row"
    if last_dense is None:
        return {"result": "never dense in coverage"}
    if gap is not None:
        return {"result": "unresolved", "reason": gap, "last_dense": last_dense}
    return {"result": "dense at the end", "last_dense": last_dense}

"""Local restart qualification with durable compact records (Dots' 06:45 UTC review, item 4).

One pair (an unbroken run and a stopped-and-resumed chain of the same fixture, ranks and
schedule) at a time, inside a disk budget checked before each pair. For each pair it records,
and writes atomically before any raw output is removed: the exact commands and parameter-file
hashes, the binary and initial-condition hashes, every dump's file hashes, cycle, time,
redshift, checkpoint phase and reason, each run's per-cycle (dt, time) schedule as logged, the
stop dump chosen for each restart (selected from the run's own OutputLog and required to be the
phase-1 dump of the cycle it stopped at, never by directory name), the source hashes before the
restart edit, after it and after the restart, writer-reorder and repeated-identity counts per
log, exit codes, and the comparison verdict at every expected point with the committed
comparator (enzo_verify.compare_dumps under a schema frozen from the unbroken run). A point
where the two dumps are of different phases is recorded as a diagnostic, never as a matched
state. The record is checked for coverage (every expected point compared, every run exit 0, no
live writer reorder) before the raw directories are deleted; a record that fails the check
keeps its raw output.

usage: qualify.py BINARY OUT_DIR PAIR [PAIR ...]   (pairs named in PAIRS below)
"""
import glob, hashlib, json, os, re, shutil, subprocess, sys, time
sys.path.insert(0, "/home/claude/renaissance")
import h5py
from experiments.stg04_3d.driver import enzo_verify as ev, enzo_chunk as ec

RUNS = "/tmp/lruns/qual"
REPO = "/home/claude/renaissance"
IC = "/tmp/lruns/cosmo_ic"
COLLAPSE = "/home/claude/renaissance/experiments/stg04_3d/t1/qual/collapse.enzo"
COSMO = "/home/claude/renaissance/experiments/stg04_3d/t1/fixtures_cosmo32.enzo"
RESERVE_GB, PAIR_GB = 6.0, 6.0

def cosmo_skip(n):
    return lambda t: re.sub(r"(?m)^CycleSkipDataDump\s*=.*$", f"CycleSkipDataDump = {n}", t)
PAIRS = {   # arm a is "unbroken", arm b "stopped"; b's edit defaults to a's
    "c8": dict(fixture=COLLAPSE, ranks=8, final=40, stops=[12, 24, 36]),
    "c2": dict(fixture=COLLAPSE, ranks=2, final=40, stops=[37]),
    "c1": dict(fixture=COLLAPSE, ranks=1, final=40, stops=[37]),
    "z8": dict(fixture=COSMO, ranks=8, final=30, stops=[10, 20]),
    "z2": dict(fixture=COSMO, ranks=2, final=30, stops=[17]),
    "z1": dict(fixture=COSMO, ranks=1, final=30, stops=[17]),
    "l2": dict(fixture=COSMO, ranks=2, final=100000, stops=[30, 60, 90], edit=cosmo_skip(10)),
    "late": dict(fixture=COSMO, ranks=2, final=92, stops=[90], edit=cosmo_skip(10)),
    # no ordinary dumps against dumps every 10 cycles, both straight to cycle 92
    "late0": dict(fixture=COSMO, ranks=2, final=92, stops=[], edit=cosmo_skip(1000), edit_b=cosmo_skip(10)),
    "s2": dict(fixture=None, ranks=2, final=None, stops=[97, 100], start="l2"),   # z = 30 -> 25 from l2's end
}

# What each pair must show, fixed before it runs (Dots' 10:01 UTC review, item 3): the cycles
# compared as matched (same phase, must be equal) and as diagnostics (a stop on a scheduled dump
# cycle: phase 1 before the rebuild against phase 0 after it), the cycles only one arm wrote,
# the end cycle (phase 1 in both), and the logged (dt, time) schedule's first, last and count.
def _r(a, b, s):
    return list(range(a, b + 1, s))
EXPECT = {
    "c8": dict(matched=_r(0, 40, 5), diagnostic=[], cuts=[12, 24, 36], end=40, schedule=[0, 39, 40]),
    "c2": dict(matched=_r(0, 40, 5), diagnostic=[], cuts=[37], end=40, schedule=[0, 39, 40]),
    "c1": dict(matched=_r(0, 40, 5), diagnostic=[], cuts=[37], end=40, schedule=[0, 39, 40]),
    "z8": dict(matched=[0, 5, 15, 25, 30], diagnostic=[10, 20], cuts=[], end=30, schedule=[0, 29, 30]),
    "z2": dict(matched=_r(0, 30, 5), diagnostic=[], cuts=[17], end=30, schedule=[0, 29, 30]),
    "z1": dict(matched=_r(0, 30, 5), diagnostic=[], cuts=[17], end=30, schedule=[0, 29, 30]),
    "l2": dict(matched=[0, 10, 20, 40, 50, 70, 80, 95], diagnostic=[30, 60, 90], cuts=[], end=95,
               schedule=[0, 94, 95]),
    "late": dict(matched=_r(0, 80, 10) + [92], diagnostic=[90], cuts=[], end=92, schedule=[0, 91, 92]),
    "late0": dict(matched=[0, 92], diagnostic=[], cuts=_r(10, 90, 10), end=92, schedule=[0, 91, 92]),
    "s2": dict(matched=[104], diagnostic=[100], cuts=[97], end=104, schedule=[95, 103, 9], start=[95, "1"],
               end_redshift=25.0),
}
END_REASON = {"l2": "1", "s2": "1"}     # z = 30 and z = 25 are StopTime stops; the rest stop on StopCycle
FORMAT = 3


def gate(rec):   # legacy scope: summary checks, also for records written before strict_gate
    """Problems with a record against its pair's expectations and the run checks; works on the
    JSON record alone, so it also checks records written before it existed (fields they lack
    are reported in `absent`, never assumed)."""
    E, problems, absent = EXPECT[rec["pair"]], [], []
    pts = rec.get("points", [])
    got = {k: sorted(p["cycle"] for p in pts if p["kind"] == k) for k in ("matched", "diagnostic")}
    for k in ("matched", "diagnostic"):
        if got[k] != sorted(E[k]):
            problems.append(f"{k} cycles {got[k]}, expected {sorted(E[k])}")
    if sorted(rec.get("unpaired_cycles", [])) != sorted(E["cuts"]):
        problems.append(f"cycles in one arm only {rec.get('unpaired_cycles')}, expected {E['cuts']}")
    problems += [f"matched cycle {p['cycle']} differs" for p in pts if p["kind"] == "matched" and not p["equal"]]
    problems += [f"matched cycle {p['cycle']} has phases {p['phases']}" for p in pts
                 if p["kind"] == "matched" and p["phases"][0] != p["phases"][1]]
    for arm in ("unbroken", "stopped"):
        d = rec["dumps"][arm]
        cyc = [x["cycle"] for x in d]
        if len(cyc) != len(set(cyc)):
            problems.append(f"{arm} wrote more than one dump at a cycle: {cyc}")
        if not d or d[-1]["cycle"] != E["end"] or d[-1]["phase"] != "1":
            problems.append(f"{arm} does not end on the phase-1 dump of cycle {E['end']}")
    stops = list(rec.get("stops", []))
    for r, want in zip(rec.get("restarts", []), stops):
        src = next((x for x in rec["dumps"]["stopped"] if x["path"] == r["source"]), None)
        if src is None or src["cycle"] != want or src["phase"] != "1":
            problems.append(f"restart source {r['source']} is not the phase-1 stop of cycle {want}")
        if r.get("grammar"):
            problems.append(f"restart parameters fail the grammar: {r['grammar']}")
        if "sha_after_restart" in r:
            if r["sha_after_restart"] != r["sha_after_edit"]:
                problems.append(f"restart changed its source {r['source']}")
        else:
            absent.append("sha_after_restart (only the unchanged_by_restart flag)")
            if not r.get("unchanged_by_restart"):
                problems.append(f"restart changed its source {r['source']}")
    if len(rec.get("restarts", [])) != len(stops):
        problems.append(f"{len(rec.get('restarts', []))} restarts for {len(stops)} stops")
    sc = rec.get("schedule", {})
    if sc.get("sha256_unbroken") != sc.get("sha256_stopped"):
        problems.append("the two arms' logged schedules differ")
    if [*sc.get("cycles", []), sc.get("n")] != E["schedule"]:
        problems.append(f"schedule covers {sc.get('cycles')} ({sc.get('n')}), expected {E['schedule']}")
    if "unbroken_map" not in sc:
        absent.append("the full schedule maps (digests, range and count only)")
    elif sc["unbroken_map"] != sc["stopped_map"] or sc.get("duplicates"):
        problems.append("the schedule maps differ or a cycle was logged twice with other values")
    runs = [rec.get("unbroken", {}), rec.get("first_leg", {})] + [r["run"] for r in rec.get("restarts", [])]
    problems += [f"exit {r.get('rc')}: {' '.join(r.get('cmd', [])[-2:])}" for r in runs if r.get("rc") != 0]
    for arm, logs in rec.get("counts", {}).items():
        for log, v in logs.items():
            if v["writer_reorders"] or v["repeated_identity"]:
                problems.append(f"{arm}/{log}: writer reorders {v['writer_reorders']}, repeats {v['repeated_identity']}")
    if "start" in E:
        st = rec.get("start_source", {})
        if [st.get("cycle"), st.get("phase")] != E["start"]:
            problems.append(f"start source is cycle {st.get('cycle')} phase {st.get('phase')}, expected {E['start']}")
    for k in ("source_revision", "schema_sha256", "launched"):
        if k not in rec:
            absent.append(k)
    return problems, absent


_HEX64 = re.compile(r"[0-9a-f]{64}")


def _digest(m):
    return hashlib.sha256(json.dumps({int(k): v for k, v in m.items()}, sort_keys=True).encode()).hexdigest()


SOURCE_KEYS = ("path", "cycle", "phase", "reason", "time", "redshift", "files")


def start_source_entry(prior):
    """The dump a z = 30 -> 25 pair starts from: the prior pair's named redshift dump when it
    recorded one, else its unbroken run's last dump; either way taken from the prior record's
    own unbroken inventory (Dots' 12:31 UTC review: one rule, whichever branch)."""
    inv = (prior.get("dumps") or {}).get("unbroken") or []
    want = prior.get("z30_source") or (inv[-1]["path"] if inv else None)
    return next((x for x in inv if x.get("path") == want), None)


# Earlier-format records accepted by Dots and usable as a start source, by their bytes' SHA-256
# (l2: accepted 10:01 UTC, format 1). A format-3 prior must pass strict_gate itself instead.
ACCEPTED_PRIORS = {"l2": "9c8103af4d70f1fc5b80d195cd3a72ae312e7aeb03ed5a082364d912d68f12f1"}
START_Z, START_Z_TOL = 30.0, 1e-9


def start_source_problems(prior, entry_now, binary_sha, start_name, prior_sha=None,
                          accepted=ACCEPTED_PRIORS):
    """Problems binding a start source to the prior pair's accepted end on the same build: the
    prior is an accepted record (its exact bytes, or a format-3 record passing strict_gate), and
    its end is a phase-1 redshift stop (reason 1) at a finite z = 30 within the endpoint
    tolerance (Dots' 12:40 UTC review, item 2)."""
    pr = []
    ref = start_source_entry(prior)
    if prior.get("verdict") != "pass":
        pr.append(f"{start_name}'s record did not pass")
    if prior.get("format") == FORMAT:
        bad = strict_gate(prior, verify_files=False)
        if bad:
            pr.append(f"{start_name}'s record does not pass the strict check: {bad[0]}")
    elif prior_sha is None or accepted.get(start_name) != prior_sha:
        pr.append(f"{start_name}'s record is not the accepted one (its bytes' hash)")
    if ref is None:
        return pr + [f"{start_name}'s record names no start source in its inventory"]
    if ref is not (prior["dumps"]["unbroken"] or [None])[-1]:
        pr.append(f"{start_name}'s start source is not its unbroken run's end dump")
    if ref.get("phase") != "1" or ref.get("cycle") != EXPECT[start_name]["end"]:
        pr.append(f"{start_name}'s start source is not the phase-1 end at cycle {EXPECT[start_name]['end']}")
    if ref.get("reason") != END_REASON.get(start_name):
        pr.append(f"{start_name}'s start source is not a redshift stop (reason {ref.get('reason')!r})")
    try:
        z = float(ref.get("redshift"))
    except (TypeError, ValueError):
        z = float("nan")
    if not (abs(z - START_Z) <= START_Z_TOL):          # also false for NaN and infinities
        pr.append(f"{start_name}'s start source is at z = {ref.get('redshift')}, not 30")
    if prior.get("binary_sha256") != binary_sha:
        pr.append(f"{start_name} was made on another build")
    if entry_now is None or any(entry_now.get(k) != ref.get(k) for k in SOURCE_KEYS):
        pr.append(f"the start source does not match {start_name}'s recorded end dump in "
                  f"{[k for k in SOURCE_KEYS if (entry_now or {}).get(k) != ref.get(k)]}")
    return pr


def planned_logs(name):
    """The leg logs each arm must have, from the plan (PAIRS), never from the record."""
    P = PAIRS[name]
    stops, final = P["stops"], P["final"]
    first = stops[0] if stops else final
    later = (stops[1:] + [final]) if stops else []
    return {"unbroken": ["enzo.log"], "stopped": [f"enzo_{first}.log"] + [f"enzo_{s}.log" for s in later]}


def strict_gate(rec, records_dir=None, verify_files=True):
    """Problems with a new record, checked against the plan and recomputed from the record's own
    inventories rather than its summaries (Dots' 10:46 UTC review, item 3). A record passes only
    if this returns no problems; only then may its raw output be removed."""
    name = rec.get("pair")
    if name not in PAIRS:
        return [f"unknown pair {name!r}"]
    P, E, pr = PAIRS[name], EXPECT[name], []
    stops = P["stops"]
    for k, want in (("ranks", P["ranks"]), ("stops", stops), ("final_stop", P["final"])):
        if rec.get(k) != want:
            pr.append(f"{k} is {rec.get(k)!r}, the plan says {want!r}")
    # inventories
    D = {}
    for arm in ("unbroken", "stopped"):
        inv = rec.get("dumps", {}).get(arm) or []
        if not inv:
            pr.append(f"{arm} has no dump inventory")
        cyc = [x.get("cycle") for x in inv]
        if len(cyc) != len(set(cyc)):
            pr.append(f"{arm} has more than one dump at a cycle")
        for x in inv:
            f = x.get("files") or {}
            base = os.path.basename(x.get("path", ""))
            if not f or base not in f or base + ".hierarchy" not in f or \
                    not all(_HEX64.fullmatch(v or "") for v in f.values()):
                pr.append(f"{arm} dump {x.get('path')} has an incomplete file hash inventory")
        D[arm] = {x.get("cycle"): x for x in inv}
    A, B = D.get("unbroken", {}), D.get("stopped", {})
    common = sorted(set(A) & set(B))
    matched = [c for c in common if A[c]["phase"] == B[c]["phase"]]
    diag = [c for c in common if A[c]["phase"] != B[c]["phase"]]
    if matched != sorted(E["matched"]) or diag != sorted(E["diagnostic"]):
        pr.append(f"from the dumps: matched {matched}, diagnostic {diag}; expected {E['matched']}, {E['diagnostic']}")
    if sorted(set(A) ^ set(B)) != sorted(E["cuts"]):
        pr.append(f"from the dumps: one-arm cycles {sorted(set(A) ^ set(B))}, expected {E['cuts']}")
    pts = {}
    for p in rec.get("points", []):
        if p.get("cycle") in pts:
            pr.append(f"two comparison points at cycle {p.get('cycle')}")
        pts[p.get("cycle")] = p
    if sorted(pts) != common:
        pr.append(f"comparison points at {sorted(pts)}, dumps in common at {common}")
    for c in common:
        p = pts.get(c)
        if p is None:
            continue
        kind = "matched" if c in matched else "diagnostic"
        if p.get("a") != A[c]["path"] or p.get("b") != B[c]["path"] or \
                p.get("phases") != [A[c]["phase"], B[c]["phase"]] or p.get("kind") != kind:
            pr.append(f"comparison point at cycle {c} does not match the dump inventories")
        if kind == "matched" and (p.get("equal") is not True or p.get("differences") != []):
            pr.append(f"matched cycle {c} is not equal")
    for arm, X in (("unbroken", A), ("stopped", B)):
        if not X or max(X) != E["end"] or X[max(X)]["phase"] != "1":
            pr.append(f"{arm} does not end on the phase-1 dump of cycle {E['end']}")
    # dumps against the plan: native file census, phases, reasons, times
    endr = END_REASON.get(name, "2")
    for arm, X in (("unbroken", A), ("stopped", B)):
        for c, x in X.items():
            base = os.path.basename(x.get("path", ""))
            want = {base + s_ for s_ in ("", ".boundary", ".boundary.hdf", ".configure", ".hierarchy", ".memorymap")} \
                | {f"{base}.cpu{r:04d}" for r in range(P["ranks"])}
            if set(x.get("files") or {}) != want:
                pr.append(f"{arm} dump at cycle {c} does not hold the native file set for {P['ranks']} ranks")
            if c == E["end"]:
                ok = x.get("phase") == "1" and x.get("reason") == endr
            elif arm == "stopped" and (c in stops or c in E["diagnostic"]):
                ok = x.get("phase") == "1" and x.get("reason") == "2"
            else:
                ok = x.get("phase") == "0" and x.get("reason") == "0"
            if not ok:
                pr.append(f"{arm} dump at cycle {c} has phase {x.get('phase')} reason {x.get('reason')}, not the planned one")
    for c in common:
        if A[c].get("time") != B[c].get("time"):
            pr.append(f"the two arms' dumps at cycle {c} have different times")
    # schedules, recomputed
    sc = rec.get("schedule", {})
    ma, mb = sc.get("unbroken_map") or {}, sc.get("stopped_map") or {}
    lo, hi, n = E["schedule"]
    want_keys = [str(c) for c in range(lo, hi + 1)]
    for arm, m, dg in (("unbroken", ma, sc.get("sha256_unbroken")), ("stopped", mb, sc.get("sha256_stopped"))):
        if sorted(m, key=int) != want_keys or len(m) != n:
            pr.append(f"{arm} schedule covers {len(m)} cycles, expected {lo}..{hi} ({n})")
        if not m or _digest(m) != dg:
            pr.append(f"{arm} schedule digest does not match its map")
        if not all(isinstance(v, list) and len(v) == 2 and all(re.fullmatch(r"[-+0-9.eE]+", x) for x in v)
                   for v in m.values()):
            pr.append(f"{arm} schedule has malformed entries")
    if ma != mb:
        pr.append("the two arms' schedules differ")
    if sc.get("duplicates_unbroken") != [] or sc.get("duplicates_stopped") != [] or sc.get("only_one_arm") != []:
        pr.append("a cycle was logged twice in an arm, or by one arm only")
    for c in common:
        if c < E["end"] and (mb.get(str(c)) is None or float(mb[str(c)][1]) != float(B[c].get("time", "nan"))):
            pr.append(f"the dump at cycle {c} is not at the logged time of that cycle")
    # logs, from the plan
    logs = planned_logs(name)
    cn = rec.get("counts", {})
    for arm in ("unbroken", "stopped"):
        if sorted(cn.get(arm, {})) != sorted(logs[arm]):
            pr.append(f"{arm} logs {sorted(cn.get(arm, {}))}, planned {logs[arm]}")
        for log, v in cn.get(arm, {}).items():
            if not isinstance(v, dict) or v.get("writer_reorders") != 0 or v.get("repeated_identity") != 0:
                pr.append(f"{arm}/{log}: writer reorders or repeats not zero ({v})")
    # restarts, from the plan
    rs = rec.get("restarts", [])
    later = (stops[1:] + [P["final"]]) if stops else []
    if len(rs) != len(later):
        pr.append(f"{len(rs)} restarts, the plan has {len(later)}")
    for i, (r, nxt) in enumerate(zip(rs, later)):
        src = B.get(stops[i])
        if src is None or r.get("source") != src["path"] or src["phase"] != "1" or src.get("reason") != "2":
            pr.append(f"restart {i + 1} is not from the phase-1 cycle-stop dump of cycle {stops[i]}")
        elif mb.get(str(stops[i])) is None or float(src["time"]) != float(mb[str(stops[i])][1]):
            pr.append(f"restart {i + 1} source time does not match the logged time of cycle {stops[i]}")
        if r.get("edits", {}).get("StopCycle") != str(nxt if nxt is not None else 100000):
            pr.append(f"restart {i + 1} did not set the planned next stop {nxt}")
        ae, ar, be = r.get("sha_after_edit") or {}, r.get("sha_after_restart") or {}, r.get("sha_before_edit") or {}
        if not ae or ae != ar or (src is not None and ae != src["files"]):
            pr.append(f"restart {i + 1}: the source's hashes changed across the restart or differ from the inventory")
        pf = os.path.basename(r.get("source", ""))
        if sorted(be) != sorted(ae) or any(be[k] != ae[k] for k in be if k != pf):
            pr.append(f"restart {i + 1}: the edit changed more than the parameter file")
        if r.get("grammar") != [] or r.get("run", {}).get("rc") != 0:
            pr.append(f"restart {i + 1}: grammar {r.get('grammar')}, exit {r.get('run', {}).get('rc')}")
    for leg in ("unbroken", "first_leg"):
        if rec.get(leg, {}).get("rc") != 0:
            pr.append(f"{leg} exit {rec.get(leg, {}).get('rc')}")
    # bindings, as values
    for k in ("binary_sha256", "schema_sha256"):
        if not _HEX64.fullmatch(rec.get(k) or ""):
            pr.append(f"{k} is not a sha256")
    la = rec.get("launched") or {}
    if sorted(la) != ["stopped_first_leg", "unbroken"] or not all(_HEX64.fullmatch(v or "") for v in la.values()):
        pr.append("launched parameter hashes missing or malformed")
    sr = rec.get("source_revision") or {}
    if not re.fullmatch(r"[0-9a-f]{40}", sr.get("head", "")) or sr.get("uncommitted_experiment_changes") is not False:
        pr.append("source revision missing or not a clean commit")
    if rec.get("format") != FORMAT:
        pr.append(f"record format {rec.get('format')}, not {FORMAT}")
    sch = rec.get("schema")
    if not isinstance(sch, dict) or hashlib.sha256(json.dumps(sch, sort_keys=True).encode()).hexdigest() != rec.get("schema_sha256"):
        pr.append("the frozen schema is not kept, or does not match its hash")
    comp = rec.get("comparator") or {}
    if sorted(comp) != sorted(["experiments/stg04_3d/driver/enzo_verify.py", "experiments/stg04_3d/driver/reload_compare.py",
                               "experiments/stg04_3d/t1/qual/qualify.py"]):
        pr.append("comparator bindings missing")
    if verify_files:
        for path, h in comp.items():
            blob = subprocess.run(["git", "-C", REPO, "show", f"{sr.get('head', '')}:{path}"], capture_output=True).stdout
            if hashlib.sha256(blob).hexdigest() != h:
                pr.append(f"{path} at the recorded revision does not have the recorded hash")
        if P["fixture"] == COSMO or P.get("start"):
            ic = {os.path.basename(f): sha(f) for f in sorted(glob.glob(IC + "/*"))}
            if ic != rec.get("ic_sha256"):
                pr.append("initial-condition hashes differ from the files")
        if not os.path.exists(rec.get("binary", "")) or sha(rec["binary"]) != rec.get("binary_sha256"):
            pr.append("binary hash cannot be recomputed or differs")
        if re.fullmatch(r"[0-9a-f]{40}", sr.get("head", "")) and subprocess.run(
                ["git", "-C", "/home/claude/renaissance", "cat-file", "-e", sr["head"]]).returncode != 0:
            pr.append("source revision is not in the repository")
        if rec.get("fixture"):
            if not os.path.exists(rec["fixture"]) or sha(rec["fixture"]) != rec.get("fixture_sha256"):
                pr.append("fixture hash cannot be recomputed or differs")
    if "start" in E:
        st = rec.get("start_source") or {}
        if [st.get("cycle"), st.get("phase")] != E["start"]:
            pr.append(f"start source is cycle {st.get('cycle')} phase {st.get('phase')}")
        if records_dir is None or not os.path.exists(os.path.join(records_dir, f"{P['start']}.json")):
            pr.append(f"no {P['start']} record to bind the start source to")
        else:
            prior_path = os.path.join(records_dir, f"{P['start']}.json")
            with open(prior_path) as f:
                prior = json.load(f)
            pr += start_source_problems(prior, st, rec.get("binary_sha256"), P["start"], sha(prior_path))
        staged = rec.get("staged") or {}
        pf = os.path.basename(st.get("path", ""))
        for arm in ("unbroken", "stopped"):
            got = staged.get(arm) or {}
            if sorted(got) != sorted(st.get("files") or {}) or any(got[k] != st["files"][k] for k in got if k != pf) \
                    or got.get(pf) != (st.get("files") or {}).get(pf):
                pr.append(f"the {arm} arm was not staged from an exact copy of the start source")
        for arm, X in (("unbroken", A), ("stopped", B)):
            z = X.get(E["end"], {}).get("redshift")
            if z is None or not (abs(float(z) - E["end_redshift"]) <= 1e-9):     # NaN fails too
                pr.append(f"{arm} does not end at z = {E['end_redshift']}")
    # dumps only one arm wrote: each at its own arm's logged time for that cycle
    for arm, X, m in (("unbroken", A, ma), ("stopped", B, mb)):
        for c in sorted(set(X) - set(common)):
            if c < E["end"] and (m.get(str(c)) is None or float(m[str(c)][1]) != float(X[c].get("time", "nan"))):
                pr.append(f"the {arm} dump at cycle {c} is not at its logged time")
    if rec.get("problems"):
        pr.append(f"the record lists problems: {rec['problems'][:3]}")
    return pr


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

def edit_file(p, values):
    """Set parameters in file p: read it whole first, then write (never open for writing while
    the read is still to come, which would empty the file first)."""
    with open(p) as f:
        text = f.read()
    with open(p, "w") as f:
        f.write(ec.set_params(text, values))


def mpi(n, argv, cwd, log):
    env = dict(os.environ, OMPI_ALLOW_RUN_AS_ROOT="1", OMPI_ALLOW_RUN_AS_ROOT_CONFIRM="1")
    cmd = ["mpirun", "--oversubscribe", "-np", str(n)] + argv
    t0 = time.time()
    with open(os.path.join(cwd, log), "w") as f:
        rc = subprocess.call(cmd, cwd=cwd, stdout=f, stderr=subprocess.STDOUT, env=env)
    return {"cmd": cmd, "cwd": cwd, "log": log, "rc": rc, "wall_s": round(time.time() - t0, 1)}

def written(d):
    """Dumps in the order this run directory's OutputLog says they were written."""
    out = []
    if os.path.exists(os.path.join(d, "OutputLog")):
        for line in open(os.path.join(d, "OutputLog")):
            parts = line.split()
            if len(parts) >= 4 and parts[0] == "DATASET":
                out.append(os.path.normpath(os.path.join(d, parts[2])))
    return out

def dump_record(p):
    prm = ec.read_params(p)
    return {"path": os.path.relpath(p, RUNS), "cycle": int(prm["InitialCycleNumber"]),
            "time": prm.get("InitialTime"), "redshift": prm.get("CosmologyCurrentRedshift"),
            "phase": prm.get("Stg04CheckpointPhase"), "reason": prm.get("Stg04CheckpointReason"),
            "files": {os.path.basename(f): sha(f) for f in sorted(ec.dump_files(p))}}

def schedule(d, dups=None):
    """{cycle: [dt, time]} as each leg's log printed it; a cycle logged again by a later leg with
    other values goes to `dups`."""
    out = {}
    for log in sorted(glob.glob(os.path.join(d, "enzo*.log")), key=os.path.getmtime):
        for line in open(log, errors="replace"):
            m = re.match(r"TopGrid dt = (\S+)\s+time = (\S+)\s+cycle = ([0-9]+)", line)
            if m:
                c, v = int(m.group(3)), [m.group(1), m.group(2)]
                if c in out and dups is not None:
                    dups.append([os.path.basename(log), c, out[c], v, "same" if out[c] == v else "different"])
                out[c] = v
    return out

def counts(d):
    out = {}
    for log in sorted(glob.glob(os.path.join(d, "enzo*.log"))):
        t = open(log, errors="replace").read()
        out[os.path.basename(log)] = {"writer_reorders": t.count("STG04: writer reordered"),
                                      "repeated_identity": t.count("appears twice")}
    return out

def stage_fixture(d, fixture, edit, stop):
    os.makedirs(d)
    text = open(fixture).read()
    if edit:
        text = edit(text)
    if stop is not None:
        text = ec.set_params(text, {"StopCycle": str(stop)})
    open(os.path.join(d, "run.enzo"), "w").write(text)
    if fixture == COSMO:
        for f in glob.glob(IC + "/Grid*") + glob.glob(IC + "/Particle*"):
            os.symlink(f, os.path.join(d, os.path.basename(f)))
    return sha(os.path.join(d, "run.enzo"))

def stage_from(d, src):
    """A copy of dump `src` (and the cosmology ICs) in a fresh directory, for a z = 30 -> 25 arm."""
    sd = os.path.join(d, os.path.basename(os.path.dirname(src)))
    os.makedirs(sd)
    for f in ec.dump_files(src):
        shutil.copy(f, sd)
    for f in glob.glob(IC + "/Grid*") + glob.glob(IC + "/Particle*"):
        os.symlink(f, os.path.join(d, os.path.basename(f)))
    return os.path.join(sd, os.path.basename(src))

def restart(d, n, binary, src, stop, rec):
    """Edit the stop dump for the next leg (StopCycle; DataDumpNumber past its own folder, as the
    adapter's staging guard would) and restart from it, recording its hashes around both."""
    before = {os.path.basename(f): sha(f) for f in ec.dump_files(src)}
    text = open(src).read()
    edits = {"StopCycle": str(stop if stop is not None else 100000)}
    m = re.fullmatch(r"DD(\d{4})", os.path.basename(os.path.dirname(src)))
    if m and int(ec.read_params_text(text)["DataDumpNumber"]) <= int(m.group(1)):
        edits["DataDumpNumber"] = str(int(m.group(1)) + 1)
    new = ec.set_params(text, edits)
    gp = ec.grammar_problems(new)
    open(src, "w").write(new)
    edited = {os.path.basename(f): sha(f) for f in ec.dump_files(src)}
    run = mpi(n, [binary, "-r", os.path.relpath(src, d)], d, f"enzo_{stop}.log")
    after = {os.path.basename(f): sha(f) for f in ec.dump_files(src)}
    rec["restarts"].append({"source": os.path.relpath(src, RUNS), "edits": edits, "grammar": gp,
                            "sha_before_edit": before, "sha_after_edit": edited, "sha_after_restart": after,
                            "unchanged_by_restart": after == edited, "run": run})
    return run

def stop_dump(d, cycle):
    """The dump this run wrote last, required to be the phase-1 dump of the cycle it stopped at."""
    w = written(d)
    if not w:
        raise RuntimeError(f"{d} wrote no dump")
    r = dump_record(w[-1])
    if r["cycle"] != cycle or r["phase"] != "1":
        raise RuntimeError(f"{d}: last dump {r['path']} is cycle {r['cycle']} phase {r['phase']}, "
                           f"not the phase-1 stop at cycle {cycle}")
    return w[-1]

def compare(a_dumps, b_dumps, kw, scratch):
    """Every cycle both runs dumped, the last dump of that cycle in each; same phase is a matched
    point and must be equal, a different phase is a diagnostic."""
    A = {}
    for p in a_dumps:
        A[dump_record(p)["cycle"]] = p
    B = {}
    for p in b_dumps:
        B[dump_record(p)["cycle"]] = p
    out = []
    for c in sorted(set(A) & set(B)):
        ra, rb = dump_record(A[c]), dump_record(B[c])
        diffs = ev.compare_dumps(h5py, A[c], B[c], schema_kw=kw, scratch=scratch)
        out.append({"cycle": c, "a": ra["path"], "b": rb["path"], "phases": [ra["phase"], rb["phase"]],
                    "kind": "matched" if ra["phase"] == rb["phase"] else "diagnostic",
                    "equal": not diffs, "differences": diffs[:5]})
    return out, sorted(set(A) ^ set(B))

def disk_free_gb(p):
    s = os.statvfs(p)
    return s.f_bavail * s.f_frsize / 2**30

def atomic_json(obj, path):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=1, sort_keys=True)
        f.flush(); os.fsync(f.fileno())
    os.replace(tmp, path)
    dfd = os.open(os.path.dirname(os.path.abspath(path)), os.O_RDONLY)
    try:
        os.fsync(dfd)
    finally:
        os.close(dfd)
    back = json.load(open(path))
    assert back == json.loads(json.dumps(obj, sort_keys=True)), "record did not read back"
    return sha(path)

def pair(name, binary, out):
    P = PAIRS[name]
    fixture, n, final, stops, start = P["fixture"], P["ranks"], P["final"], P["stops"], P.get("start")
    edit = P.get("edit"); edit_b = P.get("edit_b", edit)
    free = disk_free_gb(RUNS)
    rec = {"pair": name, "binary": binary, "binary_sha256": sha(binary), "ranks": n, "final_stop": final,
           "stops": stops, "fixture": fixture, "fixture_sha256": sha(fixture) if fixture else None,
           "ic_sha256": {os.path.basename(f): sha(f) for f in sorted(glob.glob(IC + "/*"))} if fixture != COLLAPSE else None,   # s2 too
           "comparator": {os.path.relpath(os.path.abspath(f), REPO): sha(f) for f in
                          [ev.__file__, ev.__file__.replace("enzo_verify", "reload_compare"), __file__]},
           "format": FORMAT,
           "disk_free_gb_before": round(free, 1), "restarts": [], "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    if free < RESERVE_GB + PAIR_GB:
        raise SystemExit(f"{name}: {free:.1f} GB free, under the {RESERVE_GB + PAIR_GB} GB budget; not started")
    rev = subprocess.run(["git", "-C", "/home/claude/renaissance", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", "/home/claude/renaissance", "status", "--porcelain", "--untracked-files=no", "experiments"],
                           capture_output=True, text=True).stdout.strip()
    rec["source_revision"] = {"head": rev, "uncommitted_experiment_changes": bool(dirty)}
    rec["expected"] = EXPECT[name]
    root = os.path.join(RUNS, name)
    if os.path.exists(root):          # an earlier pair's raw output is never removed by a rerun
        kept = f"{root}.kept-{time.strftime('%Y%m%dT%H%M%S', time.gmtime())}"
        os.rename(root, kept)
        rec["earlier_output_kept"] = os.path.relpath(kept, RUNS)
    full, chain = os.path.join(root, "unbroken"), os.path.join(root, "stopped")
    if start:
        prior_path = os.path.join(out, f"{start}.json")
        with open(prior_path) as f:
            prior = json.load(f)
        ref = start_source_entry(prior)
        if ref is None:
            raise RuntimeError(f"{start}'s record names no start source")
        src = ref["path"]
        now = dump_record(os.path.join(RUNS, src))
        bad = start_source_problems(prior, now, sha(binary), start, sha(prior_path))
        if bad:                          # before anything is staged, whichever branch named it
            raise RuntimeError("; ".join(bad))
        src_abs = os.path.join(RUNS, src)
        rec["start_source"] = dump_record(src_abs)
        for d in (full, chain):
            os.makedirs(d)
        a = stage_from(full, src_abs); b = stage_from(chain, src_abs)
        rec["staged"] = {arm: {os.path.basename(f): sha(f) for f in sorted(ec.dump_files(p))}
                         for arm, p in (("unbroken", a), ("stopped", b))}   # before any edit
        for arm, got in rec["staged"].items():       # before any edit or launch, not only at read-back
            if got != ref["files"]:
                raise RuntimeError(f"the {arm} arm's staged copy differs from {start}'s end dump")
        for p in (a, b):
            edit_file(p, {"CosmologyFinalRedshift": "25", "StopCycle": "100000"})
        a_launch = sha(a)                # taken before the launch, as Enzo reads it
        rec["unbroken"] = mpi(n, [binary, "-r", os.path.relpath(a, full)], full, "enzo.log")
        edit_file(b, {"StopCycle": str(stops[0])})
        b_launch = sha(b)                # before the first leg, as Enzo reads it
        rec["first_leg"] = mpi(n, [binary, "-r", os.path.relpath(b, chain)], chain, f"enzo_{stops[0]}.log")
        prev = stops[0]
        for s in stops[1:] + [None]:
            restart(chain, n, binary, stop_dump(chain, prev), s, rec); prev = s
        rec["launched"] = {"unbroken": a_launch, "stopped_first_leg": b_launch}
    else:
        first_stop = stops[0] if stops else final
        rec["launched"] = {"unbroken": stage_fixture(full, fixture, edit, final),
                           "stopped_first_leg": stage_fixture(chain, fixture, edit_b, first_stop)}
        rec["unbroken"] = mpi(n, [binary, "run.enzo"], full, "enzo.log")
        rec["first_leg"] = mpi(n, [binary, "run.enzo"], chain, f"enzo_{first_stop}.log")
        prev = first_stop
        for s in stops[1:] + ([final] if stops else []):
            restart(chain, n, binary, stop_dump(chain, prev), s, rec); prev = s
    rec["dumps"] = {"unbroken": [dump_record(p) for p in written(full)],
                    "stopped": [dump_record(p) for p in written(chain)]}
    first = next((p for p in written(full) if dump_record(p)["cycle"] > 0), written(full)[0])
    frozen = json.loads(json.dumps(ev.freeze_schema(h5py, first, "q", "q"), sort_keys=True))
    rec["schema_sha256"] = hashlib.sha256(json.dumps(frozen, sort_keys=True).encode()).hexdigest()
    rec["schema"] = frozen
    kw = ev.load_schema(frozen, "q", "q")
    rec["points"], rec["unpaired_cycles"] = compare(written(full), written(chain), kw, os.path.join(root, "scratch"))
    dups_a, dups = [], []
    sa, sb = schedule(full, dups_a), schedule(chain, dups)
    common = sorted(set(sa) & set(sb))
    rec["schedule"] = {"cycles": [common[0], common[-1]] if common else [], "n": len(common),
                       "mismatch": [c for c in common if sa[c] != sb[c]][:10], "duplicates": dups,
                       "duplicates_unbroken": dups_a, "duplicates_stopped": dups,
                       "only_one_arm": sorted(set(sa) ^ set(sb)),
                       "unbroken_map": {str(k): v for k, v in sorted(sa.items())},
                       "stopped_map": {str(k): v for k, v in sorted(sb.items())},
                       "sha256_unbroken": hashlib.sha256(json.dumps(sa, sort_keys=True).encode()).hexdigest(),
                       "sha256_stopped": hashlib.sha256(json.dumps(sb, sort_keys=True).encode()).hexdigest()}
    rec["counts"] = {"unbroken": counts(full), "stopped": counts(chain)}
    runs = [rec["unbroken"], rec["first_leg"]] + [r["run"] for r in rec["restarts"]]
    end_a, end_b = written(full)[-1], written(chain)[-1]
    problems = []
    problems += [f"exit {r['rc']}: {' '.join(r['cmd'][-2:])}" for r in runs if r["rc"] != 0]
    problems += [f"restart source changed by the restart: {r['source']}" for r in rec["restarts"] if not r["unchanged_by_restart"]]
    problems += [f"grammar: {r['grammar']}" for r in rec["restarts"] if r["grammar"]]
    problems += [f"matched point at cycle {p['cycle']} differs" for p in rec["points"] if p["kind"] == "matched" and not p["equal"]]
    problems += [f"live writer reorder in {k}/{l}" for k in rec["counts"] for l, v in rec["counts"][k].items() if v["writer_reorders"]]
    problems += [f"repeated identity in {k}/{l}" for k in rec["counts"] for l, v in rec["counts"][k].items() if v["repeated_identity"]]
    problems += [f"schedule differs at cycles {rec['schedule']['mismatch']}"] if rec["schedule"]["mismatch"] else []
    ends = [p for p in rec["points"] if p["cycle"] == dump_record(end_a)["cycle"]]
    if dump_record(end_a)["cycle"] != dump_record(end_b)["cycle"] or not ends or ends[0]["kind"] != "matched":
        problems.append("the two runs do not end at one matched point")
    if not [p for p in rec["points"] if p["kind"] == "matched"]:
        problems.append("no matched point compared")
    if rec["schedule"]["only_one_arm"]:
        problems.append(f"cycles logged by one arm only: {rec['schedule']['only_one_arm'][:10]}")
    g, absent = gate(rec)
    rec["problems"] = problems + g
    rec["absent"] = absent
    problems = rec["problems"]
    rec["verdict"] = "pass" if not problems and not absent else "fail"
    if name == "l2":
        rd = [p for p in written(full) if "/RD" in p]
        rec["z30_source"] = os.path.relpath(rd[-1], RUNS) if rd else None   # else the phase-1 end dump
    rec["disk_free_gb_after"] = round(disk_free_gb(RUNS), 1)
    if rec["disk_free_gb_after"] < 1.0:
        rec["problems"].append("under 1 GB free after the pair; the record may not be written safely")
        rec["verdict"] = "fail"
    rec["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    h = atomic_json(rec, os.path.join(out, f"{name}.json"))
    back = json.load(open(os.path.join(out, f"{name}.json")))
    strict = strict_gate(back, out)
    if strict and rec["verdict"] == "pass":
        rec["verdict"], rec["problems"] = "fail", rec["problems"] + strict
        h = atomic_json(rec, os.path.join(out, f"{name}.json"))
    keep = (name == "l2") or rec["verdict"] != "pass" or strict or disk_free_gb(out) < 1.0
    if not keep:                     # only a record that reads back and passes the strict gate
        shutil.rmtree(root)
    print(f"{name}: {rec['verdict']} ({len(rec['points'])} points, "
          f"{sum(p['kind'] == 'matched' for p in rec['points'])} matched) record sha256 {h[:12]}"
          + ("" if not problems else f" problems: {problems[:3]}"), flush=True)

if __name__ == "__main__":
    binary, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True); os.makedirs(RUNS, exist_ok=True)
    for name in sys.argv[3:]:
        pair(name, binary, out)

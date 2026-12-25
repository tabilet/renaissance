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
IC = "/tmp/lruns/cosmo_ic"
COLLAPSE = "/home/claude/renaissance/experiments/stg04_3d/t1/qual/collapse.enzo"
COSMO = "/home/claude/renaissance/experiments/stg04_3d/t1/fixtures_cosmo32.enzo"
RESERVE_GB, PAIR_GB = 6.0, 6.0

def cosmo_skip(n):
    return lambda t: re.sub(r"(?m)^CycleSkipDataDump\s*=.*$", f"CycleSkipDataDump = {n}", t)
PAIRS = {   # name: (fixture, ranks, final StopCycle (None: to the fixture's end), stops, edit, start)
    "c8": (COLLAPSE, 8, 40, [12, 24, 36], None, None),
    "c2": (COLLAPSE, 2, 40, [37], None, None),
    "c1": (COLLAPSE, 1, 40, [37], None, None),
    "z8": (COSMO, 8, 30, [10, 20], None, None),
    "z2": (COSMO, 2, 30, [17], None, None),
    "z1": (COSMO, 1, 30, [17], None, None),
    "l2": (COSMO, 2, 100000, [30, 60, 90], cosmo_skip(10), None),
    "late": (COSMO, 2, 92, [90], cosmo_skip(10), None),
    "s2": (None, 2, None, [97, 100], None, "l2"),     # z = 30 -> 25 from l2's unbroken z = 30 dump
}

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

def schedule(d):
    out = {}
    for log in sorted(glob.glob(os.path.join(d, "enzo*.log"))):
        for line in open(log, errors="replace"):
            m = re.match(r"TopGrid dt = (\S+)\s+time = (\S+)\s+cycle = (\d+)", line)
            if m:
                out[int(m.group(3))] = [m.group(1), m.group(2)]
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
                            "sha_before_edit": before, "sha_after_edit": edited,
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
    back = json.load(open(path))
    assert back == json.loads(json.dumps(obj, sort_keys=True)), "record did not read back"
    return sha(path)

def pair(name, binary, out):
    fixture, n, final, stops, edit, start = PAIRS[name]
    free = disk_free_gb(RUNS)
    rec = {"pair": name, "binary": binary, "binary_sha256": sha(binary), "ranks": n, "final_stop": final,
           "stops": stops, "fixture": fixture, "fixture_sha256": sha(fixture) if fixture else None,
           "ic_sha256": {os.path.basename(f): sha(f) for f in sorted(glob.glob(IC + "/*"))} if fixture != COLLAPSE else None,
           "comparator": {f: sha(f) for f in [ev.__file__, ev.__file__.replace("enzo_verify", "reload_compare"), __file__]},
           "disk_free_gb_before": round(free, 1), "restarts": [], "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    if free < RESERVE_GB + PAIR_GB:
        raise SystemExit(f"{name}: {free:.1f} GB free, under the {RESERVE_GB + PAIR_GB} GB budget; not started")
    root = os.path.join(RUNS, name)
    shutil.rmtree(root, ignore_errors=True)
    full, chain = os.path.join(root, "unbroken"), os.path.join(root, "stopped")
    if start:
        prior = json.load(open(os.path.join(out, f"{start}.json")))
        src = prior.get("z30_source")
        if not src:      # no redshift output: the unbroken run's own phase-1 end-of-run dump at z = 30
            last = prior["dumps"]["unbroken"][-1]
            if last["phase"] != "1":
                raise RuntimeError(f"{start}'s unbroken run did not end on a phase-1 dump")
            src = last["path"]
            if {os.path.basename(f): sha(f) for f in sorted(ec.dump_files(os.path.join(RUNS, src)))} != last["files"]:
                raise RuntimeError(f"{src} no longer matches its recorded hashes")
        src_abs = os.path.join(RUNS, src)
        rec["start_source"] = dump_record(src_abs)
        for d in (full, chain):
            os.makedirs(d)
        a = stage_from(full, src_abs); b = stage_from(chain, src_abs)
        for p in (a, b):
            edit_file(p, {"CosmologyFinalRedshift": "25", "StopCycle": "100000"})
        rec["unbroken"] = mpi(n, [binary, "-r", os.path.relpath(a, full)], full, "enzo.log")
        edit_file(b, {"StopCycle": str(stops[0])})
        rec["first_leg"] = mpi(n, [binary, "-r", os.path.relpath(b, chain)], chain, f"enzo_{stops[0]}.log")
        prev = stops[0]
        for s in stops[1:] + [None]:
            restart(chain, n, binary, stop_dump(chain, prev), s, rec); prev = s
    else:
        rec["param_sha256"] = stage_fixture(full, fixture, edit, final)
        stage_fixture(chain, fixture, edit, stops[0])
        rec["unbroken"] = mpi(n, [binary, "run.enzo"], full, "enzo.log")
        rec["first_leg"] = mpi(n, [binary, "run.enzo"], chain, f"enzo_{stops[0]}.log")
        prev = stops[0]
        for s in stops[1:] + [final]:
            restart(chain, n, binary, stop_dump(chain, prev), s, rec); prev = s
    rec["dumps"] = {"unbroken": [dump_record(p) for p in written(full)],
                    "stopped": [dump_record(p) for p in written(chain)]}
    first = next((p for p in written(full) if dump_record(p)["cycle"] > 0), written(full)[0])
    kw = ev.load_schema(json.loads(json.dumps(ev.freeze_schema(h5py, first, "q", "q"))), "q", "q")
    rec["points"], rec["unpaired_cycles"] = compare(written(full), written(chain), kw, os.path.join(root, "scratch"))
    sa, sb = schedule(full), schedule(chain)
    common = sorted(set(sa) & set(sb))
    rec["schedule"] = {"cycles": [common[0], common[-1]] if common else [], "n": len(common),
                       "mismatch": [c for c in common if sa[c] != sb[c]][:10],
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
    rec["problems"] = problems
    rec["verdict"] = "pass" if not problems else "fail"
    if name == "l2":
        rd = [p for p in written(full) if "/RD" in p]
        rec["z30_source"] = os.path.relpath(rd[-1], RUNS) if rd else None   # else the phase-1 end dump
    rec["disk_free_gb_after"] = round(disk_free_gb(RUNS), 1)
    rec["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    h = atomic_json(rec, os.path.join(out, f"{name}.json"))
    keep = (name == "l2") or rec["verdict"] != "pass"     # l2's z = 30 dump is s2's source
    if not keep:
        shutil.rmtree(root)
    print(f"{name}: {rec['verdict']} ({len(rec['points'])} points, "
          f"{sum(p['kind'] == 'matched' for p in rec['points'])} matched) record sha256 {h[:12]}"
          + ("" if not problems else f" problems: {problems[:3]}"), flush=True)

if __name__ == "__main__":
    binary, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True); os.makedirs(RUNS, exist_ok=True)
    for name in sys.argv[3:]:
        pair(name, binary, out)

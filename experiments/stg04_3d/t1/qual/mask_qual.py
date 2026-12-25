"""Mask witnesses with durable compact records (Dots' 06:45 UTC review, item 4): on the trial
twin of the final build (the particle-order patch plus the STG04_TRIAL_MASKS hashes), each
fixture on 1, 2 and 8 ranks, unbroken against stopped (StopCycle, phase 1) and restarted. At
the restarted run's first time, the unbroken run's loop-rebuild hashes (flagging field and every
baryon field, per grid) must equal the restart's start-up-rebuild hashes as multisets. The
record keeps the raw counts, the flagged-cell totals, a hash of each sorted hash list, the
commands, exit codes and writer-reorder counts, and is written before the raw output is removed.
usage: mask_qual.py TRIAL_BINARY OUT_DIR"""
import collections, glob, hashlib, json, os, re, shutil, subprocess, sys, time
sys.path.insert(0, "/home/claude/renaissance")
from experiments.stg04_3d.driver import enzo_chunk as ec
sys.path.insert(0, os.path.dirname(__file__))
from qualify import sha, atomic_json, edit_file, COLLAPSE, COSMO, IC, disk_free_gb
RUNS = "/tmp/lruns/maskq"
PAT = re.compile(r"STG04MASK (\S+) t=(\S+) L=(\d+) edge=(\S+) dim=(\S+) n=(\d+) h=(\w+)")
CASES = {"collapse": (COLLAPSE, 37, 40), "cosmology": (COSMO, 17, 30)}

def mpi(n, argv, cwd, tag):
    env = dict(os.environ, OMPI_ALLOW_RUN_AS_ROOT="1", OMPI_ALLOW_RUN_AS_ROOT_CONFIRM="1", STG04_TRIAL_MASKS="1")
    cmd = ["mpirun", "--oversubscribe", "-x", "STG04_TRIAL_MASKS", "-np", str(n)] + argv
    with open(os.path.join(cwd, tag + ".out"), "w") as o, open(os.path.join(cwd, tag + ".err"), "w") as e:
        rc = subprocess.call(cmd, cwd=cwd, stdout=o, stderr=e, env=env)
    return {"cmd": cmd, "rc": rc}

def stage(d, fixture, stop):
    os.makedirs(d)
    open(os.path.join(d, "run.enzo"), "w").write(ec.set_params(open(fixture).read(), {"StopCycle": str(stop)}))
    if fixture == COSMO:
        for f in glob.glob(IC + "/Grid*") + glob.glob(IC + "/Particle*"):
            os.symlink(f, os.path.join(d, os.path.basename(f)))

def lines(p, malformed=None):
    """Every STG04MASK line of a log; a line that mentions STG04MASK and does not parse goes to
    `malformed` (Dots' 10:01 UTC review: missing or malformed lines are refused, not skipped)."""
    out = []
    for n, l in enumerate(open(p, errors="replace"), 1):
        if "STG04MASK" not in l:
            continue
        m = PAT.search(l)
        if m:
            out.append(m.groups())
        elif malformed is not None:
            malformed.append([os.path.basename(p), n, l[:120]])
    return out

def summary(c):
    items = sorted((repr(k), v) for k, v in c.items())
    return {"entries": sum(c.values()), "sha256": hashlib.sha256(json.dumps(items).encode()).hexdigest()}

def one(binary, case, n, out):
    fixture, stop, final = CASES[case]
    root = os.path.join(RUNS, f"{case}_{n}")
    if os.path.exists(root):          # never remove an earlier case's raw output on a rerun
        os.rename(root, f"{root}.kept-{time.strftime('%Y%m%dT%H%M%S', time.gmtime())}")
    full, cut = os.path.join(root, "unbroken"), os.path.join(root, "stopped")
    stage(full, fixture, final); stage(cut, fixture, stop)
    rec = {"case": case, "ranks": n, "stop": stop, "final": final, "binary": binary, "binary_sha256": sha(binary),
           "fixture_sha256": sha(fixture), "script_sha256": sha(__file__), "runs": []}
    rec["runs"].append(mpi(n, [binary, "run.enzo"], full, "seg1"))
    rec["runs"].append(mpi(n, [binary, "run.enzo"], cut, "seg1"))
    src = [l.split()[2] for l in open(os.path.join(cut, "OutputLog")) if l.startswith("DATASET")][-1]
    src = os.path.normpath(os.path.join(cut, src))
    prm = ec.read_params(src)
    rec["stop_dump"] = {"path": os.path.relpath(src, RUNS), "cycle": prm["InitialCycleNumber"],
                        "phase": prm.get("Stg04CheckpointPhase"), "reason": prm.get("Stg04CheckpointReason")}
    edits = {"StopCycle": str(final)}
    m = re.fullmatch(r"DD(\d{4})", os.path.basename(os.path.dirname(src)))
    if m and int(prm["DataDumpNumber"]) <= int(m.group(1)):
        edits["DataDumpNumber"] = str(int(m.group(1)) + 1)
    edit_file(src, edits)
    rec["runs"].append(mpi(n, [binary, "-r", os.path.relpath(src, cut)], cut, "seg2"))
    bad_lines = []
    s1 = lines(os.path.join(full, "seg1.err"), bad_lines)
    s2 = lines(os.path.join(cut, "seg2.err"), bad_lines)
    starts = [x[1] for x in s2 if x[0] == "field-start"]
    problems = [f"exit {r['rc']}" for r in rec["runs"] if r["rc"]]
    if bad_lines:
        problems.append(f"{len(bad_lines)} malformed mask lines")
        rec["malformed"] = bad_lines[:20]
    rec["stop_dump"]["time"] = prm.get("InitialTime")
    if rec["stop_dump"]["cycle"] != str(stop) or rec["stop_dump"]["phase"] != "1":
        problems.append("the restart was not from the phase-1 stop dump")
    if not starts:
        problems.append("the restart printed no start-up hashes")
    elif float(starts[0]) != float(prm.get("InitialTime", "nan")):
        problems.append(f"the restart's first hashes are at t={starts[0]}, not the stop dump's time "
                        f"{prm.get('InitialTime')}")
    else:
        T = starts[0]
        pick = lambda s, kinds: collections.Counter(
            (x[0].replace("field-loop", "field").replace("field-start", "field"),) + x[2:]
            for x in s if x[1] == T and x[0] in kinds)
        a, b = pick(s1, ("flag", "field-loop")), pick(s2, ("flag", "field-start"))
        rec["time"] = T
        for k in ("field", "flag"):
            ak = collections.Counter({x: c for x, c in a.items() if x[0] == k})
            bk = collections.Counter({x: c for x, c in b.items() if x[0] == k})
            rec[k] = {"unbroken": summary(ak), "restarted": summary(bk), "equal": ak == bk,
                      "keyed": sorted([list(x), c] for x, c in ak.items()),
                      "keyed_restarted": sorted([list(x), c] for x, c in bk.items())}
            if k == "flag":
                rec[k]["flagged_cells"] = [sum(int(x[4]) * c for x, c in ak.items()),
                                           sum(int(x[4]) * c for x, c in bk.items())]
            if ak != bk or not ak:
                problems.append(f"{k} hashes {'differ' if ak else 'absent'} at t={T}")
        # independent expectation: one level-0 field hash per root tile, and with
        # ParallelRootGridIO 0 and one tile per processor there are as many tiles as ranks
        nf = sum(c for x, c in a.items() if x[0] == "field")
        if nf != n or any(x[1] != "0" for x in a if x[0] == "field"):
            problems.append(f"{nf} level-0 field hashes, expected one per rank ({n})")
        rec["expected"] = {"field_entries": n, "basis": "one root tile per rank, level 0 only",
                           "time": prm.get("InitialTime")}
    rec["writer_reorders"] = {f"{os.path.basename(d)}/{t}": open(os.path.join(d, t + ".err"), errors="replace").read().count("STG04: writer reordered")
                              for d in (full, cut) for t in ("seg1", "seg2") if os.path.exists(os.path.join(d, t + ".err"))}
    problems += [f"writer reorder in {k}" for k, v in rec["writer_reorders"].items() if v]
    rec["problems"], rec["verdict"] = problems, ("pass" if not problems else "fail")
    rec["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    h = atomic_json(rec, os.path.join(out, f"mask_{case}_{n}.json"))
    if rec["verdict"] == "pass":
        shutil.rmtree(root)
    print(f"mask {case} {n}: {rec['verdict']} field {rec.get('field', {}).get('unbroken', {}).get('entries')} "
          f"flag {rec.get('flag', {}).get('flagged_cells')} record {h[:12]} {problems[:2]}", flush=True)

if __name__ == "__main__":
    binary, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True); os.makedirs(RUNS, exist_ok=True)
    for case in ("collapse", "cosmology"):
        for n in (1, 2, 8):
            if disk_free_gb(RUNS) < 8:
                raise SystemExit("under 8 GB free; stopped")
            one(binary, case, n, out)

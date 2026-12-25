"""Mask witnesses with durable records and an independent census (Dots' 06:45, 10:01 and 10:46
UTC reviews). Trial twin of the final build: the final source plus only the STG04_TRIAL_MASKS
hashes (enzo-patch/trial/stg04-trial-masks-on-final.diff). Each fixture on 1, 2 and 8 ranks:
an unbroken run against one stopped at a scheduled dump cycle (StopCycle, so the stop dump is
phase 1, written before the loop rebuild) and restarted. At the stop dump's own time:

- every STG04MASK line must parse in full (tag, time, level, three edges, three dims, count,
  16-hex hash); anything else mentioning STG04MASK is refused;
- the unbroken run's loop rebuild (lines after its field-loop lines at that time) and the
  restart's start-up rebuild (after its field-start lines) must give equal multisets of
  (kind, level, edge, dims, flagged count, hash);
- the flag keys (level, edge, dims) must equal an independent census: every grid at levels
  1..MaximumRefinementLevel-1 in the hierarchy of the unbroken run's scheduled dump at the stop
  cycle (written right after that loop rebuild), plus one level-0 entry per root tile, the root
  tiles being the level-0 field keys, one per rank, whose active cells add up to the top grid;
- the record keeps the keyed lists, the census, the trial binary, fixture, IC and launched
  parameter hashes and the code revision, and is checked from its read-back copy before any
  raw output is removed.
usage: mask_qual.py TRIAL_BINARY OUT_DIR [CASE_RANKS ...]   e.g. collapse_2"""
import collections, glob, hashlib, json, os, re, shutil, subprocess, sys, time
sys.path.insert(0, "/home/claude/renaissance")
from experiments.stg04_3d.driver import enzo_chunk as ec
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from qualify import sha, atomic_json, edit_file, COLLAPSE, COSMO, IC, disk_free_gb
RUNS = "/tmp/lruns/maskq"
FLOAT = r"[-+]?[0-9]+(?:\.[0-9]*)?(?:[eE][-+]?[0-9]+)?"
LINE = re.compile(rf"STG04MASK (flag|field-loop|field-start) t=({FLOAT}) L=([0-9]+) "
                  rf"edge=({FLOAT}),({FLOAT}),({FLOAT}) dim=([0-9]+),([0-9]+),([0-9]+) n=([0-9]+) h=([0-9a-f]{{16}})")
CASES = {"collapse": (COLLAPSE, 35, 40), "cosmology": (COSMO, 15, 30)}   # stops on scheduled dump cycles
NAMES = [f"{c}_{n}" for c in CASES for n in (1, 2, 8)]

def mpi(n, argv, cwd, tag):
    env = dict(os.environ, OMPI_ALLOW_RUN_AS_ROOT="1", OMPI_ALLOW_RUN_AS_ROOT_CONFIRM="1", STG04_TRIAL_MASKS="1")
    cmd = ["mpirun", "--oversubscribe", "-x", "STG04_TRIAL_MASKS", "-np", str(n)] + argv
    with open(os.path.join(cwd, tag + ".out"), "w") as o, open(os.path.join(cwd, tag + ".err"), "w") as e:
        rc = subprocess.call(cmd, cwd=cwd, stdout=o, stderr=e, env=env)
    return {"cmd": cmd, "rc": rc}

def stage(d, fixture, stop):
    os.makedirs(d)
    with open(fixture) as f:
        text = f.read()
    p = os.path.join(d, "run.enzo")
    with open(p, "w") as f:
        f.write(ec.set_params(text, {"StopCycle": str(stop)}))
    if fixture == COSMO:
        for f in glob.glob(IC + "/Grid*") + glob.glob(IC + "/Particle*"):
            os.symlink(f, os.path.join(d, os.path.basename(f)))
    return sha(p)

def parse(path, malformed):
    """[(kind, t, L, edge, dims, n, h)] in file order; malformed lines collected."""
    out = []
    with open(path, errors="replace") as f:
        for i, l in enumerate(f, 1):
            if "STG04MASK" not in l:
                continue
            m = LINE.fullmatch(l.rstrip("\n"))
            if not m:
                malformed.append([os.path.basename(path), i, l[:120]])
                continue
            g = m.groups()
            out.append((g[0], g[1], int(g[2]), tuple(float(x) for x in g[3:6]), tuple(int(x) for x in g[6:9]),
                        int(g[9]), g[10]))
    return out

def at_rebuild(lines, T, start_tag):
    """The rebuild at time T: its start lines, and the flag lines after the first of them."""
    first = next((i for i, x in enumerate(lines) if x[0] == start_tag and float(x[1]) == T), None)
    if first is None:
        return None
    return [x for x in lines[first:] if float(x[1]) == T and x[0] in (start_tag, "flag")]

def hierarchy_grids(path):
    """{grid id: (level, edge, dims)} from a written hierarchy file, levels from its pointers."""
    g, cur, nxt, down = {}, None, {}, {}
    with open(path) as f:
        for l in f:
            if l.startswith("Grid = "):
                cur = int(l.split("=")[1]); g[cur] = {}
            elif l.startswith("GridLeftEdge") and cur is not None:
                g[cur]["edge"] = tuple(float(x) for x in l.split("=")[1].split())
            elif l.startswith("GridDimension") and cur is not None:
                g[cur]["dim"] = tuple(int(x) for x in l.split("=")[1].split())
            m = re.match(r"Pointer: Grid\[([0-9]+)\]->(NextGridThisLevel|NextGridNextLevel) = ([0-9]+)", l)
            if m and int(m.group(3)):
                (nxt if m.group(2) == "NextGridThisLevel" else down)[int(m.group(1))] = int(m.group(3))
    level, todo = {1: 0}, [1]
    while todo:
        i = todo.pop()
        for j, dl in ((nxt.get(i), 0), (down.get(i), 1)):
            if j is not None:
                if j in level:
                    raise ValueError(f"grid {j} reached twice in {path}")
                level[j] = level[i] + dl; todo.append(j)
    if set(level) != set(g):
        raise ValueError(f"{path}: grids {sorted(set(g) - set(level))} not reached")
    return {i: (level[i], g[i]["edge"], g[i]["dim"]) for i in g}

def multiset(xs):
    return sorted([list(k), c] for k, c in collections.Counter(xs).items())

def digest(ms):
    return hashlib.sha256(json.dumps(ms).encode()).hexdigest()

def one(binary, case, n, out):
    fixture, stop, final = CASES[case]
    name = f"{case}_{n}"
    root = os.path.join(RUNS, name)
    if os.path.exists(root):          # never remove an earlier case's raw output on a rerun
        os.rename(root, f"{root}.kept-{time.strftime('%Y%m%dT%H%M%S', time.gmtime())}")
    full, cut = os.path.join(root, "unbroken"), os.path.join(root, "stopped")
    rev = subprocess.run(["git", "-C", "/home/claude/renaissance", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = bool(subprocess.run(["git", "-C", "/home/claude/renaissance", "status", "--porcelain", "--untracked-files=no", "experiments"],
                                capture_output=True, text=True).stdout.strip())
    rec = {"case": case, "ranks": n, "stop": stop, "final": final, "binary": binary, "binary_sha256": sha(binary),
           "fixture": fixture, "fixture_sha256": sha(fixture), "script_sha256": sha(__file__),
           "ic_sha256": {os.path.basename(f): sha(f) for f in sorted(glob.glob(IC + "/*"))} if fixture == COSMO else None,
           "source_revision": {"head": rev, "uncommitted_experiment_changes": dirty}, "runs": []}
    rec["launched"] = {"unbroken": stage(full, fixture, final), "stopped": stage(cut, fixture, stop)}
    rec["runs"].append(mpi(n, [binary, "run.enzo"], full, "seg1"))
    rec["runs"].append(mpi(n, [binary, "run.enzo"], cut, "seg1"))
    problems = []
    src = [l.split()[2] for l in open(os.path.join(cut, "OutputLog")) if l.startswith("DATASET")][-1]
    src = os.path.normpath(os.path.join(cut, src))
    prm = ec.read_params(src)
    rec["stop_dump"] = {"path": os.path.relpath(src, RUNS), "cycle": prm.get("InitialCycleNumber"),
                        "phase": prm.get("Stg04CheckpointPhase"), "reason": prm.get("Stg04CheckpointReason"),
                        "time": prm.get("InitialTime")}
    if prm.get("InitialCycleNumber") != str(stop) or prm.get("Stg04CheckpointPhase") != "1" \
            or prm.get("Stg04CheckpointReason") != "2":
        problems.append("the restart source is not the phase-1 cycle-stop dump of the stop cycle")
    edits = {"StopCycle": str(final)}
    m = re.fullmatch(r"DD([0-9]{4})", os.path.basename(os.path.dirname(src)))
    if m and int(prm["DataDumpNumber"]) <= int(m.group(1)):
        edits["DataDumpNumber"] = str(int(m.group(1)) + 1)
    edit_file(src, edits)
    rec["launched"]["restart"] = sha(src)
    rec["runs"].append(mpi(n, [binary, "-r", os.path.relpath(src, cut)], cut, "seg2"))
    problems += [f"exit {r['rc']}" for r in rec["runs"] if r["rc"]]
    T = float(prm.get("InitialTime", "nan"))
    bad = []
    ua = at_rebuild(parse(os.path.join(full, "seg1.err"), bad), T, "field-loop")
    rb = at_rebuild(parse(os.path.join(cut, "seg2.err"), bad), T, "field-start")
    if bad:
        problems.append(f"{len(bad)} malformed mask lines"); rec["malformed"] = bad[:20]
    if ua is None or rb is None:
        problems.append(f"no rebuild hashes at the stop dump's time {prm.get('InitialTime')}")
        ua, rb = ua or [], rb or []
    norm = lambda xs: [(("field" if x[0] != "flag" else "flag"), x[2], x[3], x[4], x[5], x[6]) for x in xs]
    A, Bm = multiset(norm(ua)), multiset(norm(rb))
    rec["keyed"] = {"unbroken": A, "restarted": Bm, "sha256_unbroken": digest(A), "sha256_restarted": digest(Bm)}
    if A != Bm or not A:
        problems.append("the loop-rebuild and start-up-rebuild hashes differ or are empty")
    # independent census from the unbroken run's scheduled dump at the stop cycle
    sched = [os.path.normpath(os.path.join(full, l.split()[2])) for l in open(os.path.join(full, "OutputLog"))
             if l.startswith("DATASET")]
    sd = next((p for p in sched if ec.read_params(p).get("InitialCycleNumber") == str(stop)), None)
    census = None
    if sd is None or ec.read_params(sd).get("Stg04CheckpointPhase") != "0" or float(ec.read_params(sd)["InitialTime"]) != T:
        problems.append("no phase-0 scheduled dump at the stop cycle and time to take the census from")
    else:
        sp = ec.read_params(sd)
        maxl = int(sp["MaximumRefinementLevel"]); ghost = int(sp.get("NumberOfGhostZones", "3"))
        top = [int(x) for x in sp["TopGridDimensions"].split()]
        grids = hierarchy_grids(sd + ".hierarchy")
        fields = [(x[2], x[3], x[4]) for x in ua if x[0] != "flag"]
        tiles_ok = (len(fields) == n and all(L == 0 for L, _, _ in fields)
                    and sum((d0 - 2 * ghost) * (d1 - 2 * ghost) * (d2 - 2 * ghost) for _, _, (d0, d1, d2) in fields)
                    == top[0] * top[1] * top[2])
        if not tiles_ok:
            problems.append(f"level-0 field keys are not {n} root tiles covering the top grid")
        census = sorted([list(k), c] for k, c in collections.Counter(
            [(L, e, d) for L, e, d in grids.values() if 1 <= L < maxl] + ([] if maxl < 1 else fields)).items())
        flags_a = multiset([(x[2], x[3], x[4]) for x in ua if x[0] == "flag"])
        flags_b = multiset([(x[2], x[3], x[4]) for x in rb if x[0] == "flag"])
        rec["census"] = {"source": os.path.relpath(sd, RUNS), "hierarchy_sha256": sha(sd + ".hierarchy"),
                         "maximum_refinement_level": maxl, "entries": sum(c for _, c in census), "keys": census}
        if flags_a != census or flags_b != census:
            problems.append(f"flag keys do not match the census ({sum(c for _, c in flags_a)} and "
                            f"{sum(c for _, c in flags_b)} against {sum(c for _, c in census)})")
    rec["writer_reorders"] = {f"{os.path.basename(d)}/{t}": open(os.path.join(d, t + ".err"), errors="replace").read().count("STG04: writer reordered")
                              for d in (full, cut) for t in ("seg1", "seg2") if os.path.exists(os.path.join(d, t + ".err"))}
    problems += [f"writer reorder in {k}" for k, v in rec["writer_reorders"].items() if v]
    rec["problems"], rec["verdict"] = problems, ("pass" if not problems else "fail")
    rec["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    path = os.path.join(out, f"mask2_{name}.json")
    h = atomic_json(rec, path)
    with open(path) as f:
        back = json.load(f)
    again = check(back)
    if rec["verdict"] == "pass" and not again and disk_free_gb(out) >= 1.0:
        shutil.rmtree(root)
    print(f"mask {name}: {rec['verdict']} entries {sum(c for _, c in A)} census "
          f"{rec.get('census', {}).get('entries')} record {h[:12]} {(problems + again)[:2]}", flush=True)

def check(r):
    """Problems with a mask record, recomputed from its keyed lists and census."""
    pr = []
    k = r.get("keyed") or {}
    A, B = k.get("unbroken") or [], k.get("restarted") or []
    if not A or A != B or digest(A) != k.get("sha256_unbroken") or digest(B) != k.get("sha256_restarted"):
        pr.append("keyed lists empty, unequal or not matching their digests")
    c = r.get("census") or {}
    keys = c.get("keys") or []
    flags = multiset([tuple(map(lambda v: tuple(v) if isinstance(v, list) else v, x[0][1:4])) for x in A
                      for _ in range(x[1]) if x[0][0] == "flag"])
    norm = lambda ms: sorted([[x[0][0], list(x[0][1]), list(x[0][2])], x[1]] for x in ms)
    if not keys or norm(flags) != norm(keys) or sum(v for _, v in keys) != c.get("entries"):
        pr.append("flag keys do not match the census")
    fields = [x for x in A if x[0][0] == "field"]
    if sum(x[1] for x in fields) != r.get("ranks"):
        pr.append("not one level-0 field hash per rank")
    sd = r.get("stop_dump") or {}
    if sd.get("phase") != "1" or sd.get("reason") != "2" or sd.get("cycle") != str(r.get("stop")):
        pr.append("restart source is not the phase-1 cycle stop")
    for key in ("binary_sha256", "fixture_sha256"):
        if not re.fullmatch(r"[0-9a-f]{64}", r.get(key) or ""):
            pr.append(f"{key} missing")
    if sorted(r.get("launched") or {}) != ["restart", "stopped", "unbroken"]:
        pr.append("launched parameter hashes missing")
    if not re.fullmatch(r"[0-9a-f]{40}", (r.get("source_revision") or {}).get("head", "")) or \
            (r.get("source_revision") or {}).get("uncommitted_experiment_changes") is not False:
        pr.append("source revision missing or not clean")
    if any(x.get("rc") for x in r.get("runs", [])) or len(r.get("runs", [])) != 3:
        pr.append("runs missing or failed")
    if any((r.get("writer_reorders") or {"": 1}).values()) or r.get("malformed") or r.get("problems"):
        pr.append("writer reorders, malformed lines or listed problems")
    return pr

if __name__ == "__main__":
    binary, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True); os.makedirs(RUNS, exist_ok=True)
    for name in (sys.argv[3:] or NAMES):
        case, n = name.rsplit("_", 1)
        if disk_free_gb(RUNS) < 8:
            raise SystemExit("under 8 GB free; stopped")
        one(binary, case, int(n), out)

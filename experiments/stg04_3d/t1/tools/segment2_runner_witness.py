"""Segment2Runner end to end on the real build (Dots' 13:54 UTC review, items 3 and 4): the
32^3 fixture, a fixture schedule z = 30 -> 28 -> 26, the z = 30 source copied byte for byte from
the earlier witness's sealed RD0000. Chunk 2's first launch has StopCPUTime pinned short, so it
stops on CPU time partway; the runner seals that checkpoint, resumes chunk 2 from it with slot 2
still pending, and makes save 2. Every launch goes through chunk_adapter: seal check, permitted
edits only, chunk_problems and staging_problems on the launched copy before Enzo starts. The
verifier here is the file-hash stand-in (labelled): this tests the flow and the state, and the
final RD0002 is compared with the earlier witness's unsplit RD0002 by enzo_verify.compare_dumps
both ways. Writes RECORD atomically.

    segment2_runner_witness.py BINARY EARLIER_WITNESS_ROOT ROOT RECORD"""
import hashlib, json, os, shutil, subprocess, sys, tempfile, time
sys.path.insert(0, "/home/claude/renaissance")
sys.path.insert(0, "/home/claude/renaissance/experiments/stg04_3d/t1/qual")
import h5py
from experiments.stg04_3d.driver import chain, enzo_chunk as ec, enzo_verify as ev, dump_seal as ds
from experiments.stg04_3d.driver import sample_schedule as ss, segment2 as s2
from qualify import atomic_json

binary, earlier, root, record = sys.argv[1:5]
if os.path.exists(root):
    os.rename(root, root + ".kept-" + time.strftime("%Y%m%dT%H%M%S"))
run = os.path.join(root, "run")
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
B = sha(binary)
body = {"format": ss.FORMAT, "run": "witness", "option": "-", "combination": "-",
        "saves": [{"i": 0, "kind": "transition", "k": 0, "t_myr": "-", "z": "30"},
                  {"i": 1, "kind": "transient", "k": 1, "t_myr": "-", "z": "28.000000"},
                  {"i": 2, "kind": "transient", "k": 2, "t_myr": "-", "z": "26.000000"}]}
sched = dict(body, digest=ss._digest(body))
ev_rec = {"binary_sha256": B, "script_sha256": sha(__file__), "schedule": sched,
          "verifier": "file-hash stand-in (flow witness)", "steps": [], "journal": [],
          "source_revision": subprocess.run(["git", "-C", "/home/claude/renaissance", "rev-parse", "HEAD"],
                                            capture_output=True, text=True).stdout.strip()}
src_dir = os.path.join(earlier, "run", "source", "RD0000")
dst_dir = os.path.join(run, "source", "RD0000")
os.makedirs(dst_dir)
for f in sorted(os.listdir(src_dir)):
    shutil.copyfile(os.path.join(src_dir, f), os.path.join(dst_dir, f))
src = os.path.join(dst_dir, "RedshiftOutput0000")
ev_rec["source_files"] = ec.hashes(src)
ev_rec["source_equals_earlier"] = ev_rec["source_files"] == ec.hashes(os.path.join(src_dir, "RedshiftOutput0000"))
d0 = ds.seal(run, src, B, ec.hashes(src))
prm = ec.read_params(src)
launches = []


def adapter_for(i):
    first = not any(l == i for l in launches)
    launches.append(i)
    pinned = 40.0 if (i == 2 and first) else 3000.0

    def execute(argv, cwd, timeout=None, on_start=None):
        p = argv[argv.index("-r") + 1]
        ev_rec["steps"].append({"launch": len(launches), "chunk": i, "stop_cpu_s": pinned,
                                "launched_sha256": sha(os.path.join(cwd, p))})
        return ec.execute_enzo(argv, cwd, timeout=timeout, on_start=on_start)
    return s2.chunk_adapter(run, binary, 2, None, sched, i, B, execute=execute,
                            stop_s_for=lambda k: pinned)


def pause(why):
    raise chain.StopRun(why)


r = s2.Segment2Runner(sched, run, adapter_for, lambda p: ec.hashes(p), lambda p: True, pause,
                      time.time, lambda st: (ev_rec["journal"].append(st), atomic_json(ev_rec, record)))
r.start({"path": os.path.relpath(src, run), "digest": d0, "cycle": int(prm["InitialCycleNumber"]),
         "time": prm["InitialTime"]})
results = []
while len(r.done) < len(sched["saves"]):
    try:
        got = r.step()
    except (chain.Failure, chain.StopRun) as e:
        results.append(f"{type(e).__name__}: {e}")
        break
    results.append({"done": got, "resume": dict(r.resume)})
    print(results[-1], flush=True)
ev_rec["results"] = results
ev_rec["done"] = r.done
final = os.path.join(run, r.done[-1]["path"]) if len(r.done) == 3 else None
if final:
    other = os.path.join(earlier, "run", "attempt-002", "RD0002", "RedshiftOutput0002")
    frozen = json.loads(json.dumps(ev.freeze_schema(h5py, final, "q", "q"), sort_keys=True))
    kw = ev.load_schema(frozen, "q", "q")
    with tempfile.TemporaryDirectory(dir="/tmp") as scratch:
        ab = ev.compare_dumps(h5py, final, other, schema_kw=kw, scratch=scratch)
        ba = ev.compare_dumps(h5py, other, final, schema_kw=kw, scratch=scratch)
    ev_rec["final_vs_unsplit"] = {"equal": not ab, "differences": ab[:10]}
    ev_rec["unsplit_vs_final"] = {"equal": not ba, "differences": ba[:10]}
    ev_rec["final_params"] = {k: ec.read_params(final).get(k) for k in
                              ("InitialCycleNumber", "InitialTime", "StopTime", "CosmologyCurrentRedshift",
                               "Stg04CheckpointPhase", "Stg04CheckpointReason")}
ev_rec["finished"] = True
atomic_json(ev_rec, record)
print(json.dumps({k: ev_rec.get(k) for k in ("final_vs_unsplit", "unsplit_vs_final", "final_params")}))

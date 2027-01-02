"""Two consecutive segment-2 samples through the real adapter on the real build (Dots' 13:20 UTC
review, item 3), on the 32^3 cosmology fixture with a witness schedule z = 30 -> 28 -> 26 (the
fixture's own spacing; the main run's strings are tested offline). Each chunk i stages its
sealed source read-only, asks for output slot i only (sample_schedule), and its RD{i:04d} sample
is checked by dump_problems and sealed from its hashes before the next chunk. Path B splits
chunk 2 at a StopCycle checkpoint, restarts from that sealed DD dump with slot 2 still pending,
and its RD0002 is compared field by field with path A's. Every source hash is recorded before
and after each launch. Local engineering witness only. Writes RECORD atomically.

    segment2_witness.py BINARY ROOT RECORD"""
import glob, hashlib, json, os, subprocess, sys, time
sys.path.insert(0, "/home/claude/renaissance")
sys.path.insert(0, "/home/claude/renaissance/experiments/stg04_3d/t1/qual")
from experiments.stg04_3d.driver import enzo_chunk as ec, enzo_output as eo, dump_seal as ds
from experiments.stg04_3d.driver import sample_schedule as ss
from qualify import atomic_json

binary, root, record = sys.argv[1], sys.argv[2], sys.argv[3]
if os.path.exists(root):
    os.rename(root, root + ".kept-" + time.strftime("%Y%m%dT%H%M%S"))
os.makedirs(root)
here = os.path.dirname(os.path.abspath(__file__))
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
B = sha(binary)
ev = {"binary": binary, "binary_sha256": B, "script_sha256": sha(__file__),
      "source_revision": subprocess.run(["git", "-C", "/home/claude/renaissance", "rev-parse", "HEAD"],
                                        capture_output=True, text=True).stdout.strip(),
      "kind": "local engineering witness, fixture schedule", "steps": []}
body = {"format": ss.FORMAT, "run": "witness", "option": "-", "combination": "-",
        "saves": [{"i": 0, "kind": "transition", "k": 0, "t_myr": "-", "z": "30"},
                  {"i": 1, "kind": "transient", "k": 1, "t_myr": "-", "z": "28.000000"},
                  {"i": 2, "kind": "transient", "k": 2, "t_myr": "-", "z": "26.000000"}]}
sched = dict(body, digest=ss._digest(body))
ev["schedule"] = sched
env_ok = os.environ.get("OMPI_ALLOW_RUN_AS_ROOT") == "1"


def step(name, **kw):
    ev["steps"].append(dict(step=name, **kw))
    atomic_json(ev, record)
    print(name, json.dumps(kw)[:300], flush=True)


# 1. the z = 30 source, made on this build (as adapter_redshift.py does)
run = os.path.join(root, "run")            # one run root: every chunk an attempt in it, every seal in it
g = os.path.join(run, "source")
os.makedirs(g)
fx = open(os.path.join(here, "..", "fixtures_cosmo32.enzo")).read()
open(os.path.join(g, "run.enzo"), "w").write(ec.set_params(fx, {"StopCycle": "100000",
                                                                "CosmologyOutputRedshift[0]": "30"}))
for f in glob.glob("/tmp/lruns/cosmo_ic/Grid*") + glob.glob("/tmp/lruns/cosmo_ic/Particle*"):
    os.symlink(f, os.path.join(g, os.path.basename(f)))
cmd = ["mpirun", "--oversubscribe", "-np", "2", binary, "run.enzo"]
with open(os.path.join(g, "enzo.log"), "w") as f:
    rc = subprocess.call(cmd, cwd=g, stdout=f, stderr=subprocess.STDOUT)
src = os.path.join(g, "RD0000", "RedshiftOutput0000")
prm = ec.read_params(src) if os.path.exists(src) else {}
step("source", rc=rc, cycle=prm.get("InitialCycleNumber"), z=prm.get("CosmologyCurrentRedshift"),
     phase=prm.get("Stg04CheckpointPhase"), reason=prm.get("Stg04CheckpointReason"))
if rc or prm.get("Stg04CheckpointPhase") != "1" or prm.get("Stg04CheckpointReason") != "1":
    raise SystemExit("no phase-1 redshift source")

text = fx + f"\nStopCPUTime = {eo.STOP_PLACEHOLDER}\n"   # the first-chunk text; unused on restarts
OFF = {"CycleSkipDataDump": "1000000000", "dtDataDump": "0"}   # no periodic samples in segment 2


def chunk(tag, i, resume, digest, extra=None, final=True):
    """One launch of chunk i from the sealed resume; returns the ChunkOutput."""
    z = sched["saves"][i]["z"]
    edits = dict(OFF, CosmologyFinalRedshift=z, **{f"CosmologyOutputRedshift[{i}]": z}, **(extra or {}))
    seen = {}

    def execute(argv, cwd, timeout=None, on_start=None):
        p = argv[argv.index("-r") + 1]
        seen["text"] = open(os.path.join(cwd, p)).read()     # the copy Enzo reads, as launched
        return ec.execute_enzo(argv, cwd, timeout=timeout, on_start=on_start)
    a = ec.Segment1Enzo(run, binary, 2, text, None, final_z=float(z),
                        stop_s_for=lambda k: 3000.0, require_seal=True, binary_sha256=B,
                        restart_edits=lambda r: edits, execute=execute)
    bad = a.check_seal(resume, digest)
    before = ec.hashes(resume)
    rec = {"tag": tag, "chunk": i, "resume": os.path.relpath(resume, root), "seal_check": bad,
           "source_sha256_before": before}
    if bad:
        step("launch-refused", **rec)
        raise SystemExit(f"{tag}: seal check failed")
    try:
        out = a.invoke(resume, 3600.0)
        rec["dumps"] = [(c, k, os.path.relpath(q, root)) for c, k, q in out.dumps]
    except Exception as e:
        rec["error"] = f"{type(e).__name__}: {e}"
        out = None
    finally:
        a.close_attempt()
    rec["source_unchanged"] = ec.hashes(resume) == before
    t = seen.get("text")
    rec["launched_sha256"] = hashlib.sha256(t.encode()).hexdigest() if t else None
    rec["launched_problems"] = ss.chunk_problems(sched, i, t) if t else "not launched"
    rec["staging_problems"] = (ss.staging_problems(sched, i, os.path.basename(os.path.dirname(resume)),
                                                   os.path.basename(resume), t) if t else None)
    step("chunk", **rec)
    return out, a


def seal(p):
    return ds.seal(run, p, B, ec.hashes(p))


d0 = seal(src)
src_cycle = int(prm["InitialCycleNumber"])

# path A: chunk 1, then chunk 2, each a sample
out1, _ = chunk("A1", 1, src, d0)
rd1 = next(os.path.join(root, q) for _, _, q in out1.dumps if q.endswith("RD0001/RedshiftOutput0001"))
p1 = ec.read_params(rd1)
step("sample-1", problems=ss.dump_problems(sched, 1, p1, os.path.relpath(rd1, root), src_cycle),
     cycle=p1.get("InitialCycleNumber"), z=p1.get("CosmologyCurrentRedshift"), time=p1.get("InitialTime"))
d1 = seal(rd1)
out2, _ = chunk("A2", 2, rd1, d1)
rd2a = next(os.path.join(root, q) for _, _, q in out2.dumps if q.endswith("RD0002/RedshiftOutput0002"))
p2 = ec.read_params(rd2a)
step("sample-2", problems=ss.dump_problems(sched, 2, p2, os.path.relpath(rd2a, root), int(p1["InitialCycleNumber"])),
     cycle=p2.get("InitialCycleNumber"), z=p2.get("CosmologyCurrentRedshift"), time=p2.get("InitialTime"))

# path B: chunk 2 split at a checkpoint two cycles in, then resumed with slot 2 still pending
stop = int(p1["InitialCycleNumber"]) + 2
outb, _ = chunk("B2a", 2, rd1, d1, extra={"StopCycle": str(stop)})
ck = [os.path.join(root, q) for c, k, q in outb.dumps if c == stop and "/DD" in q]
pk = ec.read_params(ck[0]) if ck else {}
step("checkpoint", path=[os.path.relpath(x, root) for x in ck], phase=pk.get("Stg04CheckpointPhase"),
     reason=pk.get("Stg04CheckpointReason"), slot2=pk.get("CosmologyOutputRedshift[2]"),
     redshift_samples=[q for _, _, q in outb.dumps if "/RD" in q])
dk = seal(ck[0])
outc, _ = chunk("B2b", 2, ck[0], dk, extra={"StopCycle": "100000"})
rd2b = next(os.path.join(root, q) for _, _, q in outc.dumps if q.endswith("RD0002/RedshiftOutput0002"))
p2b = ec.read_params(rd2b)
step("sample-2-after-resume", problems=ss.dump_problems(sched, 2, p2b, os.path.relpath(rd2b, root), stop),
     cycle=p2b.get("InitialCycleNumber"), z=p2b.get("CosmologyCurrentRedshift"), time=p2b.get("InitialTime"))
r = subprocess.run(["/tmp/cm4/venv/bin/python", os.path.join(here, "rcmp2.py"), rd2a, rd2b],
                   capture_output=True, text=True)
step("compare-A-B", result=(r.stdout.strip().splitlines() or ["?"])[-1], rc=r.returncode)
ev["done"] = True
atomic_json(ev, record)

"""Real-adapter save-name collision (spec §7a, Dots' 03:12 and 03:53 UTC reviews): chunk 1 is
stopped by StopCycle = 6 with no regular dump that cycle, so its end-of-run dump keeps its own
DataDumpNumber; chunk 2 restarts from it. The restart must write a new directory, leave every
source file unchanged by hash, and the runner must not promote the zero-step phase-0 dump.
Real build, real adapter, real runner; verification is a stub that accepts every dump (naming
and selection are what is tested, not full qualification). Writes evidence.json in the run
root on every leg, success or failure: commands, source hashes before and after, outcome."""
import os, re, sys, shutil, time
sys.path.insert(0, "/home/claude/renaissance")
import subprocess
from experiments.stg04_3d.driver import enzo_chunk as ec, segment1 as s1, chain, enzo_output as eo
root = sys.argv[1]
record = sys.argv[2] if len(sys.argv) > 2 else os.path.join(root, "evidence.json")   # durable copy
if os.path.exists(root):          # never remove an earlier run's output
    os.rename(root, root + ".kept-" + __import__("time").strftime("%Y%m%dT%H%M%S"))
text = open("/home/claude/renaissance/experiments/stg04_3d/t1/fixtures_cosmo32.enzo").read()
text = re.sub(r"StopCycle\s*=.*", "StopCycle = 6", text)
text = re.sub(r"CycleSkipDataDump\s*=.*", "CycleSkipDataDump = 1000", text)
text += f"\nNumberOfOutputsBeforeExit = 0\nStopCPUTime = {eo.STOP_PLACEHOLDER}\n"
pins = {0: 600.0, 1: 600.0}
def run_enzo(argv, cwd, timeout=None, on_start=None, marker=None):
    log = open(os.path.join(cwd, "enzo.log"), "w")
    return ec.execute_enzo(argv, cwd, timeout=timeout, on_start=on_start, marker=marker)
a = ec.Segment1Enzo(root, sys.argv[3] if len(sys.argv) > 3 else "/tmp/lopt/bin-fb15/enzo", 2, text, None, final_z=15.0,
                    ic_dir="/tmp/lruns/cosmo_ic", stop_s_for=lambda k: pins.get(k))
r = s1.Segment1Runner(invoke=a.invoke, verify=lambda n: True, delete=lambda n: True,
                      gate=lambda: None, pause=lambda why: (_ for _ in ()).throw(chain.StopRun(why)),
                      clock=time.time, charge=lambda s, key=None: None, remaining_s=lambda: 3600.0,
                      reconcile=a.reconcile, close_attempt=a.close_attempt,
                      current_attempt=a.current_attempt, select_endpoint=a.select_endpoint)
import hashlib, json
def hz(p):
    return {os.path.basename(f): hashlib.sha256(open(f,"rb").read()).hexdigest() for f in ec.dump_files(p)}
evidence = {"source_revision": subprocess.run(["git", "-C", "/home/claude/renaissance", "rev-parse", "HEAD"],
                                               capture_output=True, text=True).stdout.strip(),
            "script_sha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest(), "binary": a.binary, "binary_sha256": hashlib.sha256(open(a.binary, "rb").read()).hexdigest(),
            "legs": []}
sys.path.insert(0, "/home/claude/renaissance/experiments/stg04_3d/t1/qual")
from qualify import atomic_json
def save():
    atomic_json(evidence, record)
for leg in (1, 2):
    src = r.resume
    rec = {"leg": leg, "source": src, "source_sha256_before": hz(src) if src else None}
    evidence["legs"].append(rec); save()
    try:
        r._attempt(time.time())
        rec["outcome"] = "ok"
    except chain.Failure as e:
        rec["outcome"] = f"Failure: {e}"
    finally:
        r.close_attempt()
        rec["resume_after"] = r.resume
        if src:
            rec["source_sha256_after"] = hz(src)
            rec["source_unchanged"] = rec["source_sha256_after"] == rec["source_sha256_before"]
        att = sorted(d for d in os.listdir(root) if d.startswith("attempt-"))[-1]
        try:
            rec["attempt"] = json.load(open(os.path.join(root, att, "attempt.json")))
        except (OSError, ValueError) as e:
            rec["attempt"] = f"unreadable: {e}"
        rec["dumps"] = [(d, c, k, os.path.relpath(p, root), ck) for d in sorted(os.listdir(root))
                        if d.startswith("attempt-") for c, k, p, z, ck in ec.dumps_in(os.path.join(root, d), 15.0)]
        save()
    print(f"leg {leg}: {rec['outcome']}; source unchanged: {rec.get('source_unchanged')}")
    for d in sorted(os.listdir(root)):
        if d.startswith("attempt-"):
            for c, k, p, z, ck in ec.dumps_in(os.path.join(root, d), 15.0):
                prm = ec.read_params(p)
                print(f"  {d} cycle {c} {k} phase {prm.get('Stg04CheckpointPhase')} reason {prm.get('Stg04CheckpointReason')} checkpoint {ck}")
evidence["final"] = {"resume": r.resume, "lineage": r.lineage, "held": len(r.held), "evidence": r.evidence}
save()
print("final resume", r.resume, "lineage", r.lineage, "held", len(r.held), "evidence", r.evidence)

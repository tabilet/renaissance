"""Real-adapter redshift transition (Dots' 03:53 UTC review, item 2): restart from a phase-1
z = 30 redshift dump RD0000/RedshiftOutput0000 through the real adapter. (a) A pending
CosmologyOutputRedshift[0], whose slot resolves to the staged RD0000, is refused before
anything is linked or started; (b) with slot 0 consumed and a pending slot 1 at z = 27, Enzo
writes RD0001 and the final dump in new directories and every source file is unchanged by hash.
Real build and adapter; no verification (naming is what is tested). Writes evidence.json."""
import glob, hashlib, json, os, shutil, subprocess, sys, time
sys.path.insert(0, "/home/claude/renaissance")
sys.path.insert(0, "/home/claude/renaissance/experiments/stg04_3d/t1/qual")
from experiments.stg04_3d.driver import enzo_chunk as ec, enzo_output as eo
from qualify import atomic_json
# usage: adapter_redshift.py BINARY ROOT RECORD [SOURCE_RD_DIR]; with no source, the z = 30
# redshift dump is made first with the same binary (cosmology fixture, CosmologyOutputRedshift[0] = 30)
binary, root, record = sys.argv[1], sys.argv[2], sys.argv[3]
if os.path.exists(root):          # never remove an earlier run's output
    os.rename(root, root + ".kept-" + time.strftime("%Y%m%dT%H%M%S"))
os.makedirs(root)
ev = {"binary": binary, "binary_sha256": hashlib.sha256(open(binary, "rb").read()).hexdigest(),
      "script_sha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest(),
      "source_revision": subprocess.run(["git", "-C", "/home/claude/renaissance", "rev-parse", "HEAD"],
                                        capture_output=True, text=True).stdout.strip(), "legs": {}}
if len(sys.argv) > 4:
    src_rd = sys.argv[4]
else:
    g = os.path.join(root, "make-z30")
    os.makedirs(g)
    fx = open(os.path.join(os.path.dirname(__file__), "..", "fixtures_cosmo32.enzo")).read()
    open(os.path.join(g, "run.enzo"), "w").write(ec.set_params(fx, {"StopCycle": "100000",
                                                                    "CosmologyOutputRedshift[0]": "30"}))
    for f in glob.glob("/tmp/lruns/cosmo_ic/Grid*") + glob.glob("/tmp/lruns/cosmo_ic/Particle*"):
        os.symlink(f, os.path.join(g, os.path.basename(f)))
    env = dict(os.environ, OMPI_ALLOW_RUN_AS_ROOT="1", OMPI_ALLOW_RUN_AS_ROOT_CONFIRM="1")
    cmd = ["mpirun", "--oversubscribe", "-np", "2", binary, "run.enzo"]
    with open(os.path.join(g, "enzo.log"), "w") as f:
        rc = subprocess.call(cmd, cwd=g, stdout=f, stderr=subprocess.STDOUT, env=env)
    src_rd = os.path.join(g, "RD0000")
    sp = os.path.join(src_rd, "RedshiftOutput0000")
    prm = ec.read_params(sp) if os.path.exists(sp) else {}
    ev["source_made"] = {"cmd": cmd, "rc": rc, "run_sha256": hashlib.sha256(open(os.path.join(g, "run.enzo"), "rb").read()).hexdigest(),
                         "cycle": prm.get("InitialCycleNumber"), "redshift": prm.get("CosmologyCurrentRedshift"),
                         "phase": prm.get("Stg04CheckpointPhase"), "reason": prm.get("Stg04CheckpointReason")}
    if rc or prm.get("Stg04CheckpointPhase") != "1":
        atomic_json(ev, record)
        raise SystemExit(f"the z = 30 source was not made as a phase-1 redshift dump: {ev['source_made']}")
ev["source_sha256"] = {f: hashlib.sha256(open(os.path.join(src_rd, f), "rb").read()).hexdigest()
                       for f in sorted(os.listdir(src_rd))}
def hz(p):
    return {os.path.basename(f): hashlib.sha256(open(f, "rb").read()).hexdigest() for f in ec.dump_files(p)}
def stage(tag, extra):
    d = os.path.join(root, tag, "RD0000"); os.makedirs(d)
    for f in os.listdir(src_rd):
        shutil.copy(os.path.join(src_rd, f), d)
    p = os.path.join(d, "RedshiftOutput0000")
    text = open(p).read()
    with open(p, "w") as f:
        f.write(ec.set_params(text, dict({"CosmologyFinalRedshift": "25", "StopCycle": "104"}, **extra)))
    return p
text = open(os.path.join(os.path.dirname(__file__), "..", "fixtures_cosmo32.enzo")).read()
text += f"\nStopCPUTime = {eo.STOP_PLACEHOLDER}\n"     # the adapter's own first-chunk text; unused on a restart
for tag, extra in (("pending-slot-0", {"CosmologyOutputRedshift[0]": "27"}),
                   ("pending-slot-1", {"CosmologyOutputRedshift[1]": "27"})):
    p = stage(tag, extra)
    before = hz(p)
    a = ec.Segment1Enzo(os.path.join(root, tag, "run"), binary, 2, text, None, final_z=25.0,
                        stop_s_for=lambda k: 3000.0)
    rec = {"source": p, "source_sha256_before": before}
    try:
        out = a.invoke(p, 3600.0)
        rec["outcome"] = "ran"
        rec["dumps"] = [(c, k, os.path.relpath(q, root)) for c, k, q in out.dumps]
    except Exception as e:
        rec["outcome"] = f"{type(e).__name__}: {e}"
    finally:
        try:
            a.close_attempt()
        except Exception as e:
            rec["close"] = str(e)
    rec["source_sha256_after"] = hz(p)
    rec["source_unchanged"] = rec["source_sha256_after"] == before
    att = os.path.join(root, tag, "run", "attempt-001")
    rec["attempt_files"] = sorted(os.path.relpath(os.path.join(r, f), att) for r, _, fs in os.walk(att)
                                  for f in fs if "." not in f and f != "OutputLog")[:20] if os.path.isdir(att) else []
    try:
        rec["attempt"] = json.load(open(os.path.join(att, "attempt.json")))
    except (OSError, ValueError) as e:
        rec["attempt"] = f"unreadable: {e}"
    ev["legs"][tag] = rec
    atomic_json(ev, record)
    print(tag, rec["outcome"][:160], "| source unchanged:", rec["source_unchanged"], "|", rec.get("dumps", rec["attempt_files"]))

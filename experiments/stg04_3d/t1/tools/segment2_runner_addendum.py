"""What the segment-2 runner witness record left out, read from the retained raw output (Dots'
14:15 UTC review, item 2): every dump's native checkpoint lines and pending slots, full hash maps
after the run (the source's included), each seal's manifest digest and identity, and the
comparator's schema hash for the final comparison. No new simulation.

    segment2_runner_addendum.py RUN_ROOT WITNESS_RECORD OUT"""
import glob, hashlib, json, os, sys
sys.path.insert(0, "/home/claude/renaissance")
sys.path.insert(0, "/home/claude/renaissance/experiments/stg04_3d/t1/qual")
import h5py
from experiments.stg04_3d.driver import enzo_chunk as ec, enzo_verify as ev, dump_seal as ds
from qualify import atomic_json

run, record, out = sys.argv[1:4]
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
w = json.load(open(record))
rec = {"witness_record_sha256": sha(record), "script_sha256": sha(__file__), "dumps": {}}
keys = ("InitialCycleNumber", "InitialTime", "StopTime", "CosmologyCurrentRedshift", "CosmologyFinalRedshift",
        "StopCPUTime", "Stg04CheckpointPhase", "Stg04CheckpointReason")
for p in sorted(glob.glob(os.path.join(run, "*", "*", "*")) + glob.glob(os.path.join(run, "source", "RD0000", "RedshiftOutput0000"))):
    b = os.path.basename(p)
    if "." in b or os.path.basename(os.path.dirname(p))[:2] not in ("DD", "RD") or not os.path.isfile(p):
        continue
    prm = ec.read_params(p)
    rel = os.path.relpath(p, run)
    sp = ds.seal_path(run, p)
    e = {"params": {k: prm.get(k) for k in keys},
         "pending_slots": {k: v for k, v in prm.items() if k.startswith("CosmologyOutputRedshift")},
         "files": ec.hashes(p)}
    if os.path.exists(sp):
        m = json.loads(open(sp, "rb").read())
        e["seal"] = {"manifest_sha256": sha(sp), "path": m["path"], "binary_sha256": m["binary_sha256"],
                     "files_equal_now": {f: v["sha256"] for f, v in m["files"].items()} == e["files"]}
    rec["dumps"][rel] = e
rec["source_unchanged"] = rec["dumps"]["source/RD0000/RedshiftOutput0000"]["files"] == w["source_files"]
final = os.path.join(run, w["done"][-1]["path"])
frozen = json.loads(json.dumps(ev.freeze_schema(h5py, final, "q", "q"), sort_keys=True))
rec["comparator_schema_sha256"] = hashlib.sha256(json.dumps(frozen, sort_keys=True).encode()).hexdigest()
rec["journal_last"] = w["journal"][-1]
atomic_json(rec, out)
print(json.dumps({k: (v["params"]["Stg04CheckpointPhase"], v["params"]["Stg04CheckpointReason"], v["pending_slots"], bool(v.get("seal")))
                  for k, v in rec["dumps"].items()}, indent=1), rec["source_unchanged"])

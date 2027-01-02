"""Strict comparison of the retained segment-2 witness endpoints (Dots' 13:54 UTC review, item 3):
path A's RD0002 against path B's RD0002 under enzo_verify.compare_dumps with a schema frozen from
path A's sample, as qualify.py does. Also records every retained dump's full hash map, the seal
digests and the launched-copy hashes from the witness record. No new simulation.

    segment2_witness_compare.py WITNESS_ROOT WITNESS_RECORD OUT"""
import hashlib, json, os, subprocess, sys, tempfile
sys.path.insert(0, "/home/claude/renaissance")
sys.path.insert(0, "/home/claude/renaissance/experiments/stg04_3d/t1/qual")
import h5py
from experiments.stg04_3d.driver import enzo_chunk as ec, enzo_verify as ev, dump_seal as ds
from qualify import atomic_json

root, record, out = sys.argv[1], sys.argv[2], sys.argv[3]
w = json.load(open(record))
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
run = os.path.join(root, "run")
dumps = {"source": "source/RD0000/RedshiftOutput0000", "A1": "attempt-001/RD0001/RedshiftOutput0001",
         "A2": "attempt-002/RD0002/RedshiftOutput0002", "B2a": "attempt-003/DD0020/DD0020",
         "B2b": "attempt-004/RD0002/RedshiftOutput0002"}
rec = {"witness_record_sha256": sha(record), "binary_sha256": w["binary_sha256"],
       "script_sha256": sha(__file__),
       "source_revision": subprocess.run(["git", "-C", "/home/claude/renaissance", "rev-parse", "HEAD"],
                                         capture_output=True, text=True).stdout.strip(),
       "comparator": {p: sha(os.path.join("/home/claude/renaissance", p)) for p in
                      ("experiments/stg04_3d/driver/enzo_verify.py", "experiments/stg04_3d/driver/reload_compare.py")},
       "dumps": {}, "seals": {}, "launched_sha256": {s["tag"]: s.get("launched_sha256")
                                                     for s in w["steps"] if s["step"] == "chunk"}}
for tag, rel in dumps.items():
    p = os.path.join(run, rel)
    rec["dumps"][tag] = {"path": rel, "files": ec.hashes(p)}
    sp = ds.seal_path(run, p)
    rec["seals"][tag] = sha(sp) if os.path.exists(sp) else None
a, b = os.path.join(run, dumps["A2"]), os.path.join(run, dumps["B2b"])
frozen = json.loads(json.dumps(ev.freeze_schema(h5py, a, "q", "q"), sort_keys=True))
rec["schema_sha256"] = hashlib.sha256(json.dumps(frozen, sort_keys=True).encode()).hexdigest()
kw = ev.load_schema(frozen, "q", "q")
with tempfile.TemporaryDirectory(dir="/tmp") as scratch:
    ab = ev.compare_dumps(h5py, a, b, schema_kw=kw, scratch=scratch)
    ba = ev.compare_dumps(h5py, b, a, schema_kw=kw, scratch=scratch)
rec["A2_vs_B2b"] = {"equal": not ab, "differences": ab[:10]}
rec["B2b_vs_A2"] = {"equal": not ba, "differences": ba[:10]}
rec["files_differing_by_bytes"] = sorted(
    f for f in rec["dumps"]["A2"]["files"] if rec["dumps"]["A2"]["files"][f] != rec["dumps"]["B2b"]["files"].get(f))
atomic_json(rec, out)
print(json.dumps({k: rec[k] for k in ("A2_vs_B2b", "B2b_vs_A2", "files_differing_by_bytes", "seals")}, indent=1)[:2500])

"""Real-adapter redshift transition (Dots' 03:53 UTC review, item 2): restart from a phase-1
z = 30 redshift dump RD0000/RedshiftOutput0000 through the real adapter. (a) A pending
CosmologyOutputRedshift[0], whose slot resolves to the staged RD0000, is refused before
anything is linked or started; (b) with slot 0 consumed and a pending slot 1 at z = 27, Enzo
writes RD0001 and the final dump in new directories and every source file is unchanged by hash.
Real build and adapter; no verification (naming is what is tested). Writes evidence.json."""
import hashlib, json, os, shutil, sys
sys.path.insert(0, "/home/claude/renaissance")
from experiments.stg04_3d.driver import enzo_chunk as ec, enzo_output as eo
src_rd, binary, root = sys.argv[1], sys.argv[2], sys.argv[3]
shutil.rmtree(root, ignore_errors=True); os.makedirs(root)
def hz(p):
    return {os.path.basename(f): hashlib.sha256(open(f, "rb").read()).hexdigest() for f in ec.dump_files(p)}
def stage(tag, extra):
    d = os.path.join(root, tag, "RD0000"); os.makedirs(d)
    for f in os.listdir(src_rd):
        shutil.copy(os.path.join(src_rd, f), d)
    p = os.path.join(d, "RedshiftOutput0000")
    text = open(p).read()
    open(p, "w").write(ec.set_params(text, dict({"CosmologyFinalRedshift": "25", "StopCycle": "104"}, **extra)))
    return p
ev = {"binary": binary, "binary_sha256": hashlib.sha256(open(binary, "rb").read()).hexdigest(), "legs": {}}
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
    json.dump(ev, open(os.path.join(root, "evidence.json"), "w"), indent=1)
    print(tag, rec["outcome"][:160], "| source unchanged:", rec["source_unchanged"], "|", rec.get("dumps", rec["attempt_files"]))

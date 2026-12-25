"""Real-adapter forced failure (spec §7a): chunk 1 stops on StopCPUTime (phase 1); chunk 2 exits
on NumberOfOutputsBeforeExit, so its newest dumps are phase 0. The runner must keep chunk 1's
stop dump as its resume point and fail. Real build, real adapter, real runner; verification is
a stub that accepts every dump (selection is what is tested)."""
import os, re, sys, shutil, time
sys.path.insert(0, "/home/claude/renaissance")
from experiments.stg04_3d.driver import enzo_chunk as ec, segment1 as s1, chain, enzo_output as eo
root = sys.argv[1]; shutil.rmtree(root, ignore_errors=True)
text = open("/home/claude/renaissance/experiments/stg04_3d/t1/fixtures_cosmo32.enzo").read()
text = re.sub(r"StopCycle\s*=.*", "StopCycle = 6", text)
text = re.sub(r"CycleSkipDataDump\s*=.*", "CycleSkipDataDump = 1000", text)
text += f"\nNumberOfOutputsBeforeExit = 0\nStopCPUTime = {eo.STOP_PLACEHOLDER}\n"
pins = {0: 600.0, 1: 600.0}
def run_enzo(argv, cwd, timeout=None, on_start=None, marker=None):
    log = open(os.path.join(cwd, "enzo.log"), "w")
    return ec.execute_enzo(argv, cwd, timeout=timeout, on_start=on_start, marker=marker)
a = ec.Segment1Enzo(root, "/tmp/lopt/bin-fb13/enzo", 2, text, None, final_z=15.0,
                    ic_dir="/tmp/lruns/cosmo_ic", stop_s_for=lambda k: pins.get(k))
r = s1.Segment1Runner(invoke=a.invoke, verify=lambda n: True, delete=lambda n: True,
                      gate=lambda: None, pause=lambda why: (_ for _ in ()).throw(chain.StopRun(why)),
                      clock=time.time, charge=lambda s, key=None: None, remaining_s=lambda: 3600.0,
                      reconcile=a.reconcile, close_attempt=a.close_attempt,
                      current_attempt=a.current_attempt, select_endpoint=a.select_endpoint)
import hashlib
def hz(p):
    return {f: hashlib.sha256(open(f,"rb").read()).hexdigest() for f in ec.dump_files(p)}
for leg in (1, 2):
    before = hz(r.resume) if r.resume else None
    try:
        r._attempt(time.time())
        print(f"leg {leg}: resume {r.resume}")
        if before is not None:
            print("  source dump unchanged:", before == hz(r.lineage[-2]), "new resume distinct:", r.resume != r.lineage[-2])
    except chain.Failure as e:
        print(f"leg {leg}: Failure: {e}")
    finally:
        r.close_attempt()
    for d in sorted(os.listdir(root)):
        if d.startswith("attempt-"):
            for c, k, p, z, ck in ec.dumps_in(os.path.join(root, d), 15.0):
                prm = ec.read_params(p)
                print(f"  {d} cycle {c} {k} phase {prm.get('Stg04CheckpointPhase')} reason {prm.get('Stg04CheckpointReason')} checkpoint {ck}")
print("final resume", r.resume, "lineage", r.lineage, "held", len(r.held), "evidence", r.evidence)

"""The exact segment-2 sample schedule, sealed and checked at every launch and every dump (Dots'
reviews: "exact schedule binding"; plan section 2, common/grid.py).

`sealed(cfg)` turns the run's option and combination into the list of saves, each with its kind,
grid index, age and the exact redshift string the generator writes as that chunk's stop
(CosmologyFinalRedshift and CosmologyOutputRedshift[0]); the list's canonical SHA-256 is the
schedule digest the sealed plan carries. `check_sealed` recomputes it from the generator, so a
schedule edited by hand, or a generator change, is caught before anything launches.

Segment 2 runs one chunk per save after the transition dump, in order. Chunk i starts from the
verified dump of save i - 1 and must stop exactly at save i: its launched parameter text passes
the native grammar, states CosmologyFinalRedshift and CosmologyOutputRedshift[0] equal to save
i's string, byte for byte, holds no other output-redshift slot or name, and keeps every other
output mode off. `next_index` refuses a skipped, repeated or out-of-order save, and
`dump_problems` checks that the dump the chunk wrote is save i: its own redshift equal to the
string within Enzo's printed precision, and a sealed phase-1 redshift stop (reason 1).

After Dots' 13:20 UTC review: save i is written by output slot i (1..499), so its sample is
RD{i:04d}/RedshiftOutput{i:04d} and the next chunk, staged from it, asks only for slot i + 1: the
native staging guard's refusal of a pending slot equal to the staged RD number never fires on the
schedule, and is checked for every chunk (`staging_problems`). Values are compared as the doubles
Enzo parses (a resume dump reprints them with %.17g). A sample is bound to its own stop: its time
equal to its StopTime, its CosmologyFinalRedshift equal to the save's, its redshift within 10^-9,
the slot's directory and name, and a cycle past its source's."""
import hashlib
import json
import re

from experiments.stg04_3d.common import clock, grid
from experiments.stg04_3d.driver import enzo_chunk as ec

FORMAT = 1
SEGMENT1_Z = "30"


SAMPLE_Z_TOL = 1e-9
MAX_SLOT = 499


def _index(sched, i):
    return isinstance(i, int) and not isinstance(i, bool) and 1 <= i < len(sched["saves"]) and i <= MAX_SLOT


def _float(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if x == x and x not in (float("inf"), float("-inf")) else None


def sample_name(i):
    return f"RD{i:04d}", f"RedshiftOutput{i:04d}"


def _z_string(save):
    if save.kind == "transition":
        return SEGMENT1_Z
    return f"{clock.redshift_at_age(save.t_myr):.6f}"   # as generator.chunk writes it


def sealed(cfg):
    saves = grid.schedule(cfg.option, cfg.combination)
    body = {"format": FORMAT, "run": cfg.name, "option": cfg.option, "combination": cfg.combination,
            "saves": [{"i": i, "kind": s.kind, "k": s.k, "t_myr": f"{s.t_myr:.6f}", "z": _z_string(s)}
                      for i, s in enumerate(saves)]}
    return dict(body, digest=_digest(body))


def _digest(body):
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def check_sealed(sched, cfg):
    """Problems with a stored schedule: its digest, and its equality with the generator's now."""
    body = {k: v for k, v in sched.items() if k != "digest"}
    p = []
    if _digest(body) != sched.get("digest"):
        p.append("the schedule's digest does not match its saves")
    if sealed(cfg) != sched:
        p.append("the schedule is not the generator's for this run")
    return p


_SLOT = re.compile(r"^CosmologyOutputRedshift(Name)?\[([0-9]+)\]$")


def chunk_problems(sched, i, text):
    """Problems with launching chunk i (1-based over the saves after the transition) from text."""
    saves = sched["saves"]
    if not _index(sched, i):
        return [f"chunk {i!r} is not one of the schedule's {len(saves) - 1} chunks"]
    p = ec.grammar_problems(text)
    if p:
        return p
    prm = ec.read_params_text(text)
    z = float(saves[i]["z"])
    if _float(prm.get("CosmologyFinalRedshift")) != z:
        p.append(f"CosmologyFinalRedshift {prm.get('CosmologyFinalRedshift')!r} is not save {i}'s {z!r}")
    slots = {k: v for k, v in prm.items() if _SLOT.match(k)}
    key = f"CosmologyOutputRedshift[{i}]"
    if set(slots) != {key} or _float(slots[key]) != z:
        p.append(f"the output-redshift slots {slots} are not exactly slot {i} at {z!r}")
    for k in ec.OUTPUT_MODES_OFF:
        if k in prm and not ec.mode_is_off(k, prm[k]):
            p.append(f"{k} = {prm[k]} would write an output off the schedule")
    # periodic data dumps are off in segment 2 (the generator's 10^9 cycles, or 0); a CPU-time
    # stop still writes its restart dump, which is a restart point and never a sample
    if prm.get("CycleSkipDataDump", "0") not in ("0", "1000000000"):
        p.append(f"CycleSkipDataDump = {prm['CycleSkipDataDump']} would write periodic dumps")
    if "dtDataDump" in prm and not ec.mode_is_off("dtRestartDump", prm["dtDataDump"]):
        p.append(f"dtDataDump = {prm['dtDataDump']} would write periodic dumps")
    return p


def staging_problems(sched, i, resume_dir, name, launched_text):
    """The native staging guard on chunk i's launched copy, staged from resume_dir/name: the
    transition dump or a CPU-time stop for chunk 1, save i - 1's sample or a CPU-time stop of
    chunk i otherwise. The guard must raise nothing and refuse nothing."""
    raised, bad = ec.staging_guard(resume_dir, name, ec.read_params_text(launched_text))
    return bad + ([f"the staging guard would still raise {raised}"] if raised else [])


def segment1_problems(text):
    prm = ec.read_params_text(text)
    p = ec.grammar_problems(text)
    if prm.get("CosmologyFinalRedshift") != SEGMENT1_Z:
        p.append("segment 1 does not stop at the transition redshift 30")
    if any(_SLOT.match(k) for k in prm):
        p.append("segment 1 carries an output-redshift slot")
    return p


def next_index(sched, done):
    """The next chunk, given the saves verified so far in order (0 is the transition dump)."""
    n = len(sched["saves"])
    if done != list(range(len(done))) or not done:
        raise ValueError(f"the verified saves {done} are not 0, 1, 2, ... in order")
    if len(done) >= n:
        raise ValueError("every save is done")
    return len(done)


def dump_problems(sched, i, prm, rel_path, source_cycle, source_time=None):
    """Problems with taking a dump as save i: prm is its parameter file as read, rel_path its
    path under the run root, source_cycle (and source_time, when given) the cycle and time of the
    dump the chunk started from: the sample's must be strictly later."""
    if not _index(sched, i):
        return [f"{i!r} is not one of the schedule's saves after the transition"]
    z = float(sched["saves"][i]["z"])
    p = []
    d, n = sample_name(i)
    parts = rel_path.split("/") if isinstance(rel_path, str) else []
    if len(parts) < 2 or parts[-2:] != [d, n]:
        p.append(f"the sample {rel_path!r} is not slot {i}'s {d}/{n}")
    got = _float(prm.get("CosmologyCurrentRedshift"))
    if got is None or not abs(got - z) <= SAMPLE_Z_TOL:
        p.append(f"the dump's redshift {prm.get('CosmologyCurrentRedshift')} is not save {i}'s {z!r}")
    if _float(prm.get("CosmologyFinalRedshift")) != z:
        p.append("the dump's own stop redshift is not the save's")
    t, stop = _float(prm.get("InitialTime")), _float(prm.get("StopTime"))
    if t is None or stop is None or t != stop:
        p.append(f"the dump's time {prm.get('InitialTime')} is not its stop time {prm.get('StopTime')}")
    if prm.get("Stg04CheckpointPhase", "").strip() != "1" or prm.get("Stg04CheckpointReason", "").strip() != "1":
        p.append("the dump is not a sealed redshift stop (phase 1, reason 1)")
    cyc = prm.get("InitialCycleNumber", "")
    if not (isinstance(source_cycle, int) and re.fullmatch(r"[0-9]+", cyc) and int(cyc) > source_cycle):
        p.append(f"the dump's cycle {cyc!r} is not past its source's {source_cycle!r}")
    if source_time is not None:
        st = _float(source_time)
        if t is None or st is None or not t > st:
            p.append(f"the dump's time {prm.get('InitialTime')} does not follow its source's {source_time}")
    return p

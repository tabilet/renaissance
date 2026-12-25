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
string within Enzo's printed precision, and a sealed phase-1 redshift stop (reason 1)."""
import hashlib
import json
import re

from experiments.stg04_3d.common import clock, grid
from experiments.stg04_3d.driver import enzo_chunk as ec

FORMAT = 1
SEGMENT1_Z = "30"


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
    if not isinstance(i, int) or isinstance(i, bool) or not 1 <= i < len(saves):
        return [f"chunk {i!r} is not one of the schedule's {len(saves) - 1} chunks"]
    p = ec.grammar_problems(text)
    if p:
        return p
    prm = ec.read_params_text(text)
    z = saves[i]["z"]
    if prm.get("CosmologyFinalRedshift") != z:
        p.append(f"CosmologyFinalRedshift {prm.get('CosmologyFinalRedshift')!r} is not save {i}'s {z}")
    slots = {k: v for k, v in prm.items() if _SLOT.match(k)}
    if slots != {"CosmologyOutputRedshift[0]": z}:
        p.append(f"the output-redshift slots {slots} are not exactly slot 0 at {z}")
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


def dump_problems(sched, i, prm):
    """Problems with taking a dump (its parameters as read) as save i."""
    z = sched["saves"][i]["z"]
    p = []
    try:
        got = float(prm.get("CosmologyCurrentRedshift"))
    except (TypeError, ValueError):
        got = float("nan")
    if not ec.same_redshift(got, float(z)):
        p.append(f"the dump's redshift {prm.get('CosmologyCurrentRedshift')} is not save {i}'s {z}")
    if prm.get("Stg04CheckpointPhase", "").strip() != "1" or prm.get("Stg04CheckpointReason", "").strip() != "1":
        p.append("the dump is not a sealed redshift stop (phase 1, reason 1)")
    return p
